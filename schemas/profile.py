from datetime import date
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

class Bullet(BaseModel):
    text: str
    tags: List[str] = Field(default_factory=list)
    start: Optional[date] = None
    end: Optional[date] = None
    impact_score: Optional[float] = None

class Role(BaseModel):
    company: str
    title: str
    start: date
    end: Optional[date] = None
    bullets: List[Bullet] = Field(default_factory=list)

class ProfileModel(BaseModel):
    basics: Dict[str, Any] = Field(default_factory=dict)
    skills: List[str] = Field(default_factory=list)
    aliases: Dict[str, List[str]] = Field(default_factory=dict)
    roles: List[Role] = Field(default_factory=list)
    projects: List[Role] = Field(default_factory=list)
    education: List[Dict[str, Any]] = Field(default_factory=list)
