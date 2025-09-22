import re
from typing import Dict, List, Tuple
from schemas.job import JobModel

DEFAULT_SKILL_LEXICON: Dict[str, List[str]] = {
    "Python": ["python"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "Redis": ["redis"],
    "MongoDB": ["mongodb"],
    "Kafka": ["kafka"],
    "RabbitMQ": ["rabbitmq"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services", "ec2", "s3", "lambda", "rds", "ecs", "eks"],
    "Azure": ["azure", "cosmos db", "function apps", "app services"],
    "GCP": ["gcp", "google cloud"],
    "Terraform": ["terraform", "iac"],
    "Ansible": ["ansible"],
    "CI/CD": ["ci/cd", "continuous integration", "continuous delivery", "github actions", "jenkins", "gitlab ci"],
    "TDD": ["tdd", "test driven development"],
    "PyTest": ["pytest"],
    "Celery": ["celery"],
    "REST": ["rest", "restful"],
    "GraphQL": ["graphql"],
    "Microservices": ["microservices", "micro-service"],
    "Linux": ["linux", "unix"],
    "Git": ["git", "version control"],
    "ETL": ["etl", "data pipeline"],
}

RESP_SECTION_HINTS = ["responsibilities", "what you will do", "what you'll do", "your role", "day-to-day", "duties"]
REQ_SECTION_HINTS = ["requirements", "must have", "must-haves", "what we're looking for", "qualifications"]
NICE_SECTION_HINTS = ["nice to have", "nice-to-have", "bonus", "preferred", "good to have"]
SENIORITY_HINTS = {"junior": "Junior", "graduate": "Junior", "mid": "Mid", "senior": "Senior", "lead": "Lead", "principal": "Principal", "staff": "Principal"}

def _normalize_whitespace(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text.replace("\r", "")).strip()

def _split_lines(text: str) -> List[str]:
    text = text.replace("\u2022", "- ")
    return [ln.strip() for ln in text.split("\n")]

def _extract_bulleted_block(lines: List[str], start_idx: int) -> Tuple[List[str], int]:
    bul, i = [], start_idx
    bullet_re = re.compile(r"^(\-|\*|\u2022|\d+\.)\s+")
    while i < len(lines) and not bullet_re.search(lines[i]):
        i += 1
    while i < len(lines) and bullet_re.search(lines[i]):
        bul.append(bullet_re.sub("", lines[i]).strip())
        i += 1
    return bul, i

def _scan_section(lines: List[str], hints: List[str]) -> List[str]:
    low = [ln.lower() for ln in lines]
    for idx, ln in enumerate(low):
        if any(h in ln for h in hints):
            bullets, _ = _extract_bulleted_block(lines, idx + 1)
            if bullets:
                return bullets
    return []

def parse_job_text(raw_text: str, skill_lexicon: Dict[str, List[str]] = DEFAULT_SKILL_LEXICON) -> JobModel:
    norm = _normalize_whitespace(raw_text)
    lines = _split_lines(norm)
    role = None
    for ln in lines[:5]:
        if 5 <= len(ln) <= 120 and re.search(r"(engineer|developer|architect|scientist|manager)", ln.lower()):
            role = ln.split("—")[0].split("|")[0].strip()
            break
    seniority = None
    for ln in lines[:40]:
        for k, v in SENIORITY_HINTS.items():
            if re.search(rf"\b{k}\b", ln.lower()):
                seniority = v
                break
        if seniority:
            break
    responsibilities = _scan_section(lines, RESP_SECTION_HINTS)
    req_bullets = _scan_section(lines, REQ_SECTION_HINTS)
    nice_bullets = _scan_section(lines, NICE_SECTION_HINTS)
    text_lower = norm.lower()
    def found(term: str) -> bool:
        if "/" in term:
            return term in text_lower
        return re.search(rf"\b{re.escape(term)}\b", text_lower) is not None
    must_have, nice_to_have = [], []
    for skill, aliases in skill_lexicon.items():
        if any(found(a) for a in aliases + [skill.lower()]):
            if req_bullets and any(any(a in b.lower() for a in aliases + [skill.lower()]) for b in req_bullets):
                must_have.append(skill)
            elif nice_bullets and any(any(a in b.lower() for a in aliases + [skill.lower()]) for b in nice_bullets):
                nice_to_have.append(skill)
    keywords = sorted(set(must_have + nice_to_have))
    return JobModel(
        role=role or "Software Engineer",
        company=None,
        location=None,
        seniority=seniority,
        must_have=sorted(set(must_have)),
        nice_to_have=sorted(set(nice_to_have)),
        responsibilities=responsibilities,
        keywords=keywords,
        raw_text=raw_text,
    )
