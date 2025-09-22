from typing import List, Optional, Literal
from pydantic import BaseModel, Field

class JobModel(BaseModel):
    role: str
    company: Optional[str] = None
    location: Optional[str] = None
    seniority: Optional[Literal["Junior", "Mid", "Senior", "Lead", "Principal"]] = None
    must_have: List[str] = Field(default_factory=list)
    nice_to_have: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    raw_text: str
