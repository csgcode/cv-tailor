from typing import Any, Dict, List
from schemas.job import JobModel
from schemas.profile import ProfileModel
from match.select import BulletRef

def assemble_json_resume(job: JobModel, profile: ProfileModel, selected: List[BulletRef]) -> Dict[str, Any]:
    profile_skill_order = [s for s in profile.skills]
    must_have = [s for s in job.must_have if s in profile_skill_order]
    remaining = [s for s in profile_skill_order if s not in must_have]
    skills_section = [{"name": s} for s in (must_have + remaining)]
    role_highlights: Dict[int, List[str]] = {}
    for ref in selected:
        role_highlights.setdefault(ref.role_index, []).append(ref.text)
    work_entries, proj_entries = [], []
    for idx, role in enumerate(profile.roles + profile.projects):
        if idx not in role_highlights:
            continue
        entry = {
            "company": role.company,
            "position": role.title,
            "startDate": role.start.isoformat()[:7],
            "highlights": role_highlights[idx],
        }
        if role.end:
            entry["endDate"] = role.end.isoformat()[:7]
        if idx < len(profile.roles):
            work_entries.append(entry)
        else:
            proj_entries.append(entry)
    basics = profile.basics.copy()
    if isinstance(basics.get("location"), str):
        basics["location"] = {"city": basics["location"]}
    return {
        "$schema": "https://raw.githubusercontent.com/jsonresume/resume-schema/v1.0.0/schema.json",
        "basics": basics,
        "skills": skills_section,
        "work": work_entries,
        "projects": proj_entries,
        "education": profile.education,
        "meta": {
            "generatedBy": "cvtool",
            "targetRole": job.role,
            "targetSeniority": job.seniority,
            "targetCompany": job.company,
        },
    }

def build_coverage_report(job: JobModel, selected: List[BulletRef], profile: ProfileModel) -> str:
    alias_map: Dict[str, List[str]] = {}
    for s in profile.skills:
        alias_map[s] = [s.lower()]
    for k, v in profile.aliases.items():
        alias_map.setdefault(k, [k.lower()])
        alias_map[k].extend([a.lower() for a in v or []])
    covered = set()
    for req in job.must_have:
        for ref in selected:
            tags = [t.lower() for t in ref.tags]
            if any(t in alias_map.get(req, []) for t in tags):
                covered.add(req)
                break
    missing = [s for s in job.must_have if s not in covered]
    lines = []
    lines.append("== Coverage Report ==")
    lines.append(f"Role: {job.role}   Seniority: {job.seniority or '-'}")
    lines.append(f"Must-have skills ({len(job.must_have)}): {', '.join(job.must_have) or '-'}")
    lines.append(f"Covered by tags   ({len(covered)}): {', '.join(sorted(covered)) or '-'}")
    lines.append(f"Missing by tags   ({len(missing)}): {', '.join(missing) or '-'}")
    return "\n".join(lines)
