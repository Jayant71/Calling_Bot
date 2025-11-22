from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict

class LoginSchema(BaseModel):
    email: EmailStr
    password: str

class CreateCandidateSchema(BaseModel):
    id: str
    name: Optional[str] = ""
    phone: str
    email: Optional[EmailStr] = None
    language_pref: Optional[str] = "hi"
    city: Optional[str] = "Mumbai"
    source: Optional[str] = "manual"

class OutboundCallSchema(BaseModel):
    candidate_id: str
    from_number: str
    locale: Optional[str] = "hi"
    decision_tree_key: str
    record_consent: bool = True

class ScreeningEvalSchema(BaseModel):
    candidate_id: str
    role_preference: str
    skills: Dict[str, bool]

class BookSlotSchema(BaseModel):
    candidate_id: str
    hr_user_id: int
    slot_start_ist: str
    slot_end_ist: str
    location: Optional[str] = None

class NotificationSchema(BaseModel):
    channels: List[str]
    to: Dict[str, str]
    template_key: str
    params: Dict[str, str]
