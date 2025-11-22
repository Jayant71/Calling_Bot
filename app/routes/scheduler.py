from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import select, and_
from uuid import uuid4
from datetime import datetime
from ..db import get_db
from ..models import Slot, Interview, HRUser, Candidate
from ..utils.validators import BookSlotSchema
from ..middleware import auth_required

bp = Blueprint("scheduler", __name__)

@bp.get("/slots")
@auth_required
def get_slots():
    hr_user_id = request.args.get("hr_user_id", type=int)
    date_from = request.args.get("from")
    date_to = request.args.get("to")

    db = get_db()
    q = select(Slot).where(Slot.is_active == True)
    if hr_user_id:
        q = q.where(Slot.hr_user_id == hr_user_id)
    # quick range filter
    if date_from and date_to:
        q = q.where(and_(Slot.start_ist >= date_from, Slot.end_ist <= date_to))
    rows = db.execute(q.order_by(Slot.start_ist.asc()).limit(50)).scalars().all()

    return jsonify([{
        "id": s.id, "hr_user_id": s.hr_user_id,
        "start_ist": s.start_ist.isoformat(), "end_ist": s.end_ist.isoformat(),
        "capacity": s.capacity, "buffer_min": s.buffer_min
    } for s in rows])

@bp.post("/book")
@auth_required
def book_slot():
    data = BookSlotSchema(**request.get_json())
    db = get_db()

    cand = db.execute(select(Candidate).where(Candidate.id == data.candidate_id)).scalar_one_or_none()
    if not cand:
        return jsonify({"error": "candidate not found"}), 404

    hr = db.execute(select(HRUser).where(HRUser.id == data.hr_user_id)).scalar_one_or_none()
    if not hr:
        return jsonify({"error": "hr user not found"}), 404

    start_dt = datetime.fromisoformat(data.slot_start_ist)
    end_dt = datetime.fromisoformat(data.slot_end_ist)
    interview_id = str(uuid4())
    location = data.location or current_app.config["DEFAULT_OFFICE_ADDRESS"]

    iv = Interview(
        id=interview_id,
        candidate_id=cand.id,
        call_id="",  # optional link later
        slot_start_ist=start_dt,
        slot_end_ist=end_dt,
        location=location,
        hr_contact_id=hr.id
    )
    db.add(iv); db.commit()

    return jsonify({
        "interview_id": iv.id,
        "status": iv.status.value,
        "calendar_event_id": iv.calendar_event_id
    })
