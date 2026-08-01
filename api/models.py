from pydantic import BaseModel
from typing import List, Optional, Any
from enum import Enum
from datetime import datetime

class ConsensusState(str, Enum):
    PENDING = "pending"
    GENERATING = "generating"
    VALIDATING = "validating"
    ADVERSARIAL_CHECK = "adversarial_check"
    SELECTING = "selecting"
    STORING = "storing"
    COMPLETED = "completed"
    FAILED = "failed"

class GenerateRequest(BaseModel):
    prompt: str
    models: List[str] = ["flux-schnell", "sdxl-turbo", "playground"]
    callback_url: Optional[str] = None

class Candidate(BaseModel):
    model: str
    url: Optional[str] = None
    error: Optional[str] = None
    quality_score: float = 0.0
    diversity_score: float = 0.0
    adversarial_score: float = 0.0
    consensus_score: float = 0.0
    manifest: Optional[Any] = None
    stored_url: Optional[str] = None

class JobResponse(BaseModel):
    job_id: str
    prompt: str
    models: List[str]
    candidates: List[Candidate]
    winner: Optional[Candidate] = None
    state: str
    timestamp: str
    error: Optional[str] = None
