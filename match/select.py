import re
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, Iterable, List, Tuple
from schemas.job import JobModel
from schemas.profile import ProfileModel
from match.embed import EmbeddingEngine

@dataclass(frozen=True)
class BulletRef:
    role_index: int
    bullet_index: int
    text: str
    tags: Tuple[str, ...]

def _months_since(dt: date | None) -> float:
    if dt is None:
        return 0.0
    today = date.today()
    return max(0.0, (today.year - dt.year) * 12 + (today.month - dt.month))

_impact_terms = re.compile(r"(\b\d+(\.\d+)?%|\b\d{2,}k\b|\b\d{2,}\b|\bimprov(ed|e)\b|\bred(uce|uced)\b|\bcut\b|\bincreased?\b)", re.I)

def _impact_signal(text: str) -> float:
    m = _impact_terms.findall(text)
    return min(1.0, len(m) / 3.0)

def _build_alias_map(profile: ProfileModel) -> Dict[str, List[str]]:
    alias_map: Dict[str, List[str]] = {}
    for s in profile.skills:
        alias_map[s] = [s]
    for k, v in profile.aliases.items():
        alias_map.setdefault(k, [k])
        alias_map[k].extend(v or [])
    return {k: [a.lower() for a in set(v)] for k, v in alias_map.items()}

def _bullet_pool(profile: ProfileModel) -> tuple[list[BulletRef], list[str]]:
    pool: List[BulletRef] = []
    texts: List[str] = []
    for ri, role in enumerate(profile.roles + profile.projects):
        for bi, b in enumerate(role.bullets):
            pool.append(BulletRef(ri, bi, b.text, tuple(b.tags)))
            texts.append(b.text)
    return pool, texts

def _tag_hits(tags: Iterable[str], target: str, alias_map: Dict[str, List[str]]) -> bool:
    t = target.lower()
    for tag in tags:
        tt = tag.lower()
        if tt == t:
            return True
        if target in alias_map and tt in alias_map[target]:
            return True
    return False

def select_evidence(
    job: JobModel,
    profile: ProfileModel,
    top_k_per_req: int = 2,
    max_bullets: int = 8,
    w_sim: float = 0.55,
    w_recency: float = 0.20,
    w_impact: float = 0.15,
    w_tag: float = 0.10,
) -> tuple[List[BulletRef], Dict[str, Any]]:
    alias_map = _build_alias_map(profile)
    pool, pool_texts = _bullet_pool(profile)
    engine = EmbeddingEngine()
    engine.fit_corpus(pool_texts)

    def score_bullet(idx: int, req: str) -> float:
        b = pool[idx]
        role = profile.roles[b.role_index] if b.role_index < len(profile.roles) else profile.projects[b.role_index - len(profile.roles)]
        end_dt = role.end or date.today()
        recency = max(0.0, 1.0 - min(_months_since(end_dt), 36.0) / 36.0)
        impact = _impact_signal(b.text)
        sim = dict(engine.top_k([req], k=len(pool))[0]).get(idx, 0.0)
        tag_exact = 1.0 if _tag_hits(b.tags, req, alias_map) else 0.0
        return w_sim * sim + w_recency * recency + w_impact * impact + w_tag * tag_exact

    chosen: List[int] = []
    rationale: Dict[str, Any] = {"must_have": {}, "nice_to_have": {}, "fillers": []}

    for req in job.must_have:
        tag_candidates = [i for i, b in enumerate(pool) if _tag_hits(b.tags, req, alias_map)]
        candidates = tag_candidates if tag_candidates else list(range(len(pool)))
        scored = sorted(((i, score_bullet(i, req)) for i in candidates), key=lambda t: t[1], reverse=True)
        picks = []
        for i, sc in scored:
            if i not in chosen:
                chosen.append(i)
                picks.append({"index": i, "score": round(sc, 4), "text": pool[i].text})
            if len(picks) >= top_k_per_req:
                break
        rationale["must_have"][req] = picks

    for req in job.nice_to_have:
        scored = sorted(((i, score_bullet(i, req)) for i in range(len(pool))), key=lambda t: t[1], reverse=True)
        picks = []
        for i, sc in scored:
            if i not in chosen:
                chosen.append(i)
                picks.append({"index": i, "score": round(sc, 4), "text": pool[i].text})
            if len(picks) >= 1:
                break
        rationale["nice_to_have"][req] = picks

    remaining = max(0, max_bullets - len(chosen))
    if remaining > 0:
        queries = job.keywords or (job.responsibilities[:5] if job.responsibilities else ["software engineering"])
        scored_global: Dict[int, float] = {}
        for q in queries:
            sims = engine.top_k([q], k=min(50, len(pool)))[0]
            for idx, _ in sims:
                sc = score_bullet(idx, q)
                scored_global[idx] = max(scored_global.get(idx, 0.0), sc)
        for idx, sc in sorted(scored_global.items(), key=lambda t: t[1], reverse=True):
            if idx not in chosen:
                chosen.append(idx)
                rationale["fillers"].append({"index": idx, "score": round(sc, 4), "text": pool[idx].text})
            if len(chosen) >= max_bullets:
                break

    selected = [pool[i] for i in chosen[:max_bullets]]
    return selected, rationale
