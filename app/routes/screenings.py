from flask import Blueprint, request, jsonify
from sqlalchemy import select
from ..db import get_db
from ..models import Screening, ScreeningStatus
from ..utils.validators import ScreeningEvalSchema
from ..middleware import auth_required

bp = Blueprint("screenings", __name__)

@bp.post("/evaluate")
@auth_required
def evaluate():
    data = ScreeningEvalSchema(**request.get_json())
    skills = data.skills
    role = data.role_preference

    status = ScreeningStatus.qualified
    reasons = ["role_match","skills_minimum_met"]
    score = 80

    # Simple rule-set (customize per role)
    if not skills.get("english_hindi", False):
        status = ScreeningStatus.not_qualified; reasons=["lang_missing"]; score=20
    if role != "telesales" and not skills.get("basic_excel", False):
        status = ScreeningStatus.not_qualified; reasons=["excel_missing"]; score=25
    if not skills.get("travel_ok", False):
        status = ScreeningStatus.redirect; reasons=["travel_constraints"]; score=55

    db = get_db()
    s = Screening(candidate_id=data.candidate_id, role_preference=role, skills=skills, status=status, score=score, reason_codes=reasons)
    db.add(s); db.commit()

    return jsonify({"status": s.status.value, "score": s.score, "reason_codes": s.reason_codes, "screening_id": s.id})
