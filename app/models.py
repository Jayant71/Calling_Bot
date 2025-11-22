from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, Boolean, Enum, ForeignKey, DateTime, JSON, Text
from datetime import datetime
from typing import Optional
import enum

class Base(DeclarativeBase):
    pass

# ---------- Auth (table-based) ----------
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="hr")  # hr|admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

# ---------- Domain ----------
class CallDirection(enum.Enum):
    outbound = "outbound"
    inbound = "inbound"

class CallStatus(enum.Enum):
    init = "init"
    ongoing = "ongoing"
    completed = "completed"
    failed = "failed"

class Outcome(enum.Enum):
    scheduled = "scheduled"
    rejected = "rejected"
    redirected = "redirected"
    abandoned = "abandoned"
    none = "none"

class Candidate(Base):
    __tablename__ = "candidates"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # uuid str
    name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=True)
    language_pref: Mapped[str] = mapped_column(String(8), default="hi")
    city: Mapped[str] = mapped_column(String(120), default="Mumbai")
    source: Mapped[str] = mapped_column(String(120), default="manual")
    consent_audio_url: Mapped[str] = mapped_column(String(512), nullable=True)
    consent_timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Call(Base):
    __tablename__ = "calls"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # uuid
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.id"))
    direction: Mapped[CallDirection] = mapped_column(Enum(CallDirection), default=CallDirection.outbound)
    provider_call_id: Mapped[str] = mapped_column(String(120), nullable=True)
    status: Mapped[CallStatus] = mapped_column(Enum(CallStatus), default=CallStatus.init)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    duration_sec: Mapped[int] = mapped_column(Integer, default=0)
    recording_url: Mapped[str] = mapped_column(String(512), nullable=True)
    transcript_id: Mapped[int] = mapped_column(ForeignKey("transcripts.id"), nullable=True)
    outcome: Mapped[Outcome] = mapped_column(Enum(Outcome), default=Outcome.none)
    
    # Bolna AI specific fields
    bolna_execution_id: Mapped[str] = mapped_column(String(255), nullable=True)
    bolna_call_status: Mapped[str] = mapped_column(String(50), nullable=True)  
    transcript_url: Mapped[str] = mapped_column(String(500), nullable=True)
    
    # Relationships
    candidate: Mapped[Optional["Candidate"]] = relationship("Candidate")

class Transcript(Base):
    __tablename__ = "transcripts"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.id"))
    text: Mapped[str] = mapped_column(Text)
    redacted_text: Mapped[str] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="hi")
    summary: Mapped[str] = mapped_column(Text, nullable=True)
    key_entities: Mapped[dict] = mapped_column(JSON, default=dict)
    storage_url: Mapped[str] = mapped_column(String(512), nullable=True)

class ScreeningStatus(enum.Enum):
    qualified = "qualified"
    not_qualified = "not_qualified"
    redirect = "redirect"

class Screening(Base):
    __tablename__ = "screenings"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.id"))
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.id"), nullable=True)
    role_preference: Mapped[str] = mapped_column(String(50))
    skills: Mapped[dict] = mapped_column(JSON, default=dict)  # {"english_hindi":true, ...}
    score: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[ScreeningStatus] = mapped_column(Enum(ScreeningStatus), default=ScreeningStatus.not_qualified)
    reason_codes: Mapped[list] = mapped_column(JSON, default=list)

class InterviewStatus(enum.Enum):
    proposed = "proposed"
    confirmed = "confirmed"
    cancelled = "cancelled"
    no_show = "no_show"

class Interview(Base):
    __tablename__ = "interviews"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # uuid
    candidate_id: Mapped[str] = mapped_column(ForeignKey("candidates.id"))
    call_id: Mapped[str] = mapped_column(ForeignKey("calls.id"))
    status: Mapped[InterviewStatus] = mapped_column(Enum(InterviewStatus), default=InterviewStatus.confirmed)
    slot_start_ist: Mapped[datetime] = mapped_column(DateTime)
    slot_end_ist: Mapped[datetime] = mapped_column(DateTime)
    calendar_event_id: Mapped[str] = mapped_column(String(120), nullable=True)
    location: Mapped[str] = mapped_column(String(255))
    hr_contact_id: Mapped[int] = mapped_column(ForeignKey("hr_users.id"))

class HRUser(Base):
    __tablename__ = "hr_users"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(32))
    calendar_provider: Mapped[str] = mapped_column(String(32), default="none")
    oauth_tokens: Mapped[dict] = mapped_column(JSON, default=dict)

class Slot(Base):
    __tablename__ = "slots"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # uuid
    hr_user_id: Mapped[int] = mapped_column(ForeignKey("hr_users.id"))
    start_ist: Mapped[datetime] = mapped_column(DateTime)
    end_ist: Mapped[datetime] = mapped_column(DateTime)
    capacity: Mapped[int] = mapped_column(Integer, default=1)
    buffer_min: Mapped[int] = mapped_column(Integer, default=10)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(50))  # system|hr|bot
    action: Mapped[str] = mapped_column(String(120))
    entity_type: Mapped[str] = mapped_column(String(120))
    entity_id: Mapped[str] = mapped_column(String(120))
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
