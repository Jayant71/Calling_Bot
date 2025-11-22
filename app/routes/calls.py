from flask import Blueprint, request, jsonify, current_app
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from uuid import uuid4
import yaml
import logging
from ..db import get_db
from ..models import Call, CallDirection, CallStatus, Candidate, Outcome, Transcript
from ..middleware import auth_required
from ..utils.validators import OutboundCallSchema
from ..orchestrator.fsm import DecisionTree, CallFSM
from ..services.bolna_client import BolnaClient

bp = Blueprint("calls", __name__)
logger = logging.getLogger(__name__)

@bp.post("/outbound")
@auth_required
def start_outbound():
    data = OutboundCallSchema(**request.get_json())
    db = get_db()
    cand = db.execute(select(Candidate).where(Candidate.id == data.candidate_id)).scalar_one_or_none()
    if not cand:
        return jsonify({"error": "candidate not found"}), 404

    call_id = str(uuid4())
    call = Call(
        id=call_id,
        candidate_id=cand.id,
        direction=CallDirection.outbound,
        status=CallStatus.init,
        outcome=Outcome.none,
        provider_call_id=None
    )
    db.add(call)
    db.commit()

    # Load decision tree
    path = f"app/decision_tree/{data.decision_tree_key}.yaml"
    with open(path, "r", encoding="utf-8") as f:
        tree = yaml.safe_load(f)
    dt = DecisionTree(tree)
    fsm = CallFSM(dt, locale=data.locale)

    # If USE_FAKE_PHONE is enabled, skip calling an external telephony provider.
    if current_app.config.get("USE_FAKE_PHONE", True):
        # For dev: we simply return the initial prompt and mark call as init.
        # This allows you to use fake/non-existent numbers for testing.
        # Optionally store the "from_number" in audit or print log for debugging.
        print(f"[DEV] Simulated outbound call {call_id} -> {cand.phone} (from: {data.from_number})")
        first_prompt = fsm.current_prompt()
        return jsonify({"call_id": call_id, "prompt": first_prompt, "simulated": True})

    # ---------- Bolna AI Integration ----------
    try:
        # Initialize Bolna client
        bolna_client = BolnaClient()
        
        # Prepare candidate data for AI personalization
        user_data = {
            "candidate_name": cand.name,
            "candidate_phone": cand.phone,
            "preferred_language": cand.language_pref,
            "city": cand.city,
            "role": getattr(data, 'target_role', 'telesales'),
            "decision_tree_key": data.decision_tree_key,
            "locale": data.locale
        }
        
        # Make call via Bolna API
        bolna_response = bolna_client.make_call(cand.phone, user_data)
        
        # Update call record with Bolna execution ID
        call.bolna_execution_id = bolna_response.get('execution_id')
        call.status = CallStatus.ongoing
        call.provider_call_id = bolna_response.get('call_id')
        call.bolna_call_status = 'initiated'
        db.commit()
        
        return jsonify({
            'call_id': call_id,
            'execution_id': call.bolna_execution_id,
            'status': 'initiated',
            'bolna_response': bolna_response
        })
        
    except Exception as e:
        call.status = CallStatus.failed
        call.bolna_call_status = 'failed'
        db.commit()
        return jsonify({'error': f'Bolna call failed: {str(e)}'}), 500

@bp.post("/simulate")
@auth_required
def simulate_call():
    """
    Purely for local testing a call flow without telephony provider.
    Body:
    {
      "decision_tree_key": "jobs_telesales_hi_en",
      "locale": "hi",
      "inputs": ["haan", "telesales", "haan", "haan", "haan"]
    }
    """
    body = request.get_json() or {}
    key = body.get("decision_tree_key", "jobs_telesales_hi_en")
    locale = body.get("locale", "hi")
    inputs = body.get("inputs", [])

    import yaml
    with open(f"app/decision_tree/{key}.yaml", "r", encoding="utf-8") as f:
        tree = yaml.safe_load(f)
    dt = DecisionTree(tree)
    fsm = CallFSM(dt, locale=locale)
    trace = [{"state": "START", "bot": fsm.current_prompt()}]

    for user_input in inputs:
        bot = fsm.next(user_input)
        trace.append({"user": user_input, "bot": bot, "state": fsm.state})

    return jsonify({"trace": trace, "final_state": fsm.state})

@bp.get("")
@auth_required
def list_calls():
    """Get list of calls with transcript information"""
    candidate_id = request.args.get("candidate_id")
    status = request.args.get("status")
    limit = request.args.get("limit", type=int) or 50
    
    db = get_db()
    query = select(Call).options(joinedload(Call.candidate))
    
    if candidate_id:
        query = query.where(Call.candidate_id == candidate_id)
    if status:
        try:
            call_status = CallStatus[status]
            query = query.where(Call.status == call_status)
        except KeyError:
            pass
    
    calls = db.execute(query.order_by(Call.started_at.desc()).limit(limit)).scalars().unique().all()
    
    result = []
    for call in calls:
        # Get transcript if available
        transcript_data = None
        if call.transcript_id:
            transcript = db.execute(
                select(Transcript).where(Transcript.id == call.transcript_id)
            ).scalar_one_or_none()
            if transcript:
                transcript_data = {
                    "id": transcript.id,
                    "text": transcript.text,
                    "language": transcript.language,
                    "summary": transcript.summary,
                    "key_entities": transcript.key_entities
                }
        elif call.bolna_execution_id:
            # Try to fetch transcript from Bolna API if not stored locally
            try:
                bolna_client = BolnaClient()
                transcript_text = bolna_client.get_transcript(call.bolna_execution_id)
                if transcript_text:
                    transcript_data = {
                        "text": transcript_text,
                        "source": "bolna_api"
                    }
            except Exception:
                pass
        
        call_dict = {
            "id": call.id,
            "candidate_id": call.candidate_id,
            "candidate_name": call.candidate.name if call.candidate else None,
            "direction": call.direction.value,
            "status": call.status.value,
            "started_at": call.started_at.isoformat() if call.started_at else None,
            "ended_at": call.ended_at.isoformat() if call.ended_at else None,
            "duration_sec": call.duration_sec,
            "outcome": call.outcome.value,
            "recording_url": call.recording_url,
            "transcript_url": call.transcript_url,
            "bolna_execution_id": call.bolna_execution_id,
            "bolna_call_status": call.bolna_call_status,
            "transcript": transcript_data
        }
        result.append(call_dict)
    
    return jsonify(result)

@bp.get("/<call_id>")
@auth_required
def get_call(call_id: str):
    """Get a single call with full transcript information"""
    db = get_db()
    call = db.execute(
        select(Call).options(joinedload(Call.candidate)).where(Call.id == call_id)
    ).scalar_one_or_none()
    
    if not call:
        return jsonify({"error": "Call not found"}), 404
    
    # Get transcript
    transcript_data = None
    if call.transcript_id:
        transcript = db.execute(
            select(Transcript).where(Transcript.id == call.transcript_id)
        ).scalar_one_or_none()
        if transcript:
            transcript_data = {
                "id": transcript.id,
                "text": transcript.text,
                "redacted_text": transcript.redacted_text,
                "language": transcript.language,
                "summary": transcript.summary,
                "key_entities": transcript.key_entities,
                "storage_url": transcript.storage_url,
                "source": "database"
            }
    elif call.bolna_execution_id:
        # Fetch transcript from Bolna API
        try:
            bolna_client = BolnaClient()
            transcript_text = bolna_client.get_transcript(call.bolna_execution_id)
            transcript_info = bolna_client.get_transcript_data(call.bolna_execution_id)
            
            if transcript_text or transcript_info.get('transcript_url'):
                transcript_data = {
                    "text": transcript_text,
                    "transcript_url": transcript_info.get('transcript_url'),
                    "recording_url": transcript_info.get('recording_url'),
                    "duration": transcript_info.get('duration'),
                    "source": "bolna_api"
                }
        except Exception as e:
            logger.error(f"Failed to fetch transcript for call {call_id}: {str(e)}")
    
    return jsonify({
        "id": call.id,
        "candidate_id": call.candidate_id,
        "candidate": {
            "id": call.candidate.id if call.candidate else None,
            "name": call.candidate.name if call.candidate else None,
            "phone": call.candidate.phone if call.candidate else None,
            "email": call.candidate.email if call.candidate else None
        } if call.candidate else None,
        "direction": call.direction.value,
        "status": call.status.value,
        "started_at": call.started_at.isoformat() if call.started_at else None,
        "ended_at": call.ended_at.isoformat() if call.ended_at else None,
        "duration_sec": call.duration_sec,
        "outcome": call.outcome.value,
        "recording_url": call.recording_url,
        "transcript_url": call.transcript_url,
        "bolna_execution_id": call.bolna_execution_id,
        "bolna_call_status": call.bolna_call_status,
        "transcript": transcript_data
    })
