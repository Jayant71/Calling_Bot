from flask import Blueprint, request, jsonify
from sqlalchemy import select
from uuid import uuid4
from ..db import get_db
from ..models import Candidate
from ..middleware import auth_required
from ..utils.validators import CreateCandidateSchema

bp = Blueprint("candidates", __name__)

@bp.post("")
@auth_required
def create_candidate():
    payload = CreateCandidateSchema(**request.get_json())
    db = get_db()
    if not payload.id:
        payload.id = str(uuid4())
    cand = Candidate(
        id=payload.id,
        name=payload.name or "",
        phone=payload.phone,
        email=payload.email,
        language_pref=payload.language_pref,
        city=payload.city,
        source=payload.source
    )
    db.add(cand)
    db.commit()
    return jsonify({"id": cand.id})

@bp.get("")
@auth_required
def list_candidates():
    role = request.args.get("role")
    status = request.args.get("status")
    # For MVP: simple list without filters; you can JOIN screenings later
    db = get_db()
    rows = db.execute(select(Candidate).order_by(Candidate.created_at.desc()).limit(100)).scalars().all()
    return jsonify([
        {"id": c.id, "name": c.name, "phone": c.phone, "email": c.email, "city": c.city, "language_pref": c.language_pref}
        for c in rows
    ])

@bp.get("/<cid>")
@auth_required
def get_candidate(cid):
    db = get_db()
    c = db.execute(select(Candidate).where(Candidate.id == cid)).scalar_one_or_none()
    if not c:
        return jsonify({"error": "not found"}), 404
    return jsonify({"id": c.id, "name": c.name, "phone": c.phone, "email": c.email, "city": c.city})
