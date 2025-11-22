from flask import Blueprint, request, jsonify, current_app
import hmac, hashlib
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from ..db import get_db
from ..models import Call, CallStatus, Transcript, Candidate
from ..services.bolna_client import BolnaClient
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

bp = Blueprint("webhooks", __name__)

def verify_signature(raw_body: bytes, header_sig: str, secret: str) -> bool:
    # In dev/testing we may want to bypass strict signature checking
    if current_app.config.get("USE_FAKE_PHONE", True) or current_app.config.get("FLASK_ENV") == "development":
        # allow local testing without provider signature
        return True
    mac = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, header_sig or "")

@bp.post("/telephony")
def telephony_webhook():
    raw = request.get_data() or b""
    header_sig = request.headers.get("X-Provider-Signature", "")
    if not verify_signature(raw, header_sig, current_app.config["TELEPHONY_WEBHOOK_SECRET"]):
        return jsonify({"error": "bad signature"}), 401

    event = request.json.get("event")
    # parse provider payloads here and drive the FSM
    return jsonify({"ok": True, "event": event})

@bp.post("/bolna/status")
def bolna_webhook():
    """Handle Bolna call status updates"""
    try:
        data = request.get_json()
        execution_id = data.get('execution_id')
        status = data.get('status')  # completed, failed, etc.
        
        if not execution_id or not status:
            return jsonify({'error': 'Missing execution_id or status'}), 400
        
        db = get_db()
        call = db.execute(
            select(Call).options(joinedload(Call.candidate)).where(Call.bolna_execution_id == execution_id)
        ).scalar_one_or_none()
        
        if not call:
            logger.warning(f"No call found for Bolna execution_id: {execution_id}")
            return jsonify({'error': 'Call not found'}), 404
        
        # Update call status
        if status == 'completed':
            call.status = CallStatus.completed
            
            # Fetch transcript and recording URLs
            try:
                bolna_client = BolnaClient()
                transcript_data = bolna_client.get_transcript_data(execution_id)
                
                # Save transcript and recording URLs to call
                call.transcript_url = transcript_data.get('transcript_url')
                call.recording_url = transcript_data.get('recording_url')
                call.bolna_call_status = 'completed'
                
                # Store transcript text in Transcript table
                transcript_text = transcript_data.get('transcript', '')
                if transcript_text:
                    # Check if transcript already exists
                    existing_transcript = db.execute(
                        select(Transcript).where(Transcript.call_id == call.id)
                    ).scalar_one_or_none()
                    
                    # Get candidate language preference
                    candidate = db.execute(
                        select(Candidate).where(Candidate.id == call.candidate_id)
                    ).scalar_one_or_none()
                    language_pref = candidate.language_pref if candidate else 'hi'
                    
                    if existing_transcript:
                        # Update existing transcript
                        existing_transcript.text = transcript_text
                        existing_transcript.language = language_pref
                    else:
                        # Create new transcript record
                        new_transcript = Transcript(
                            call_id=call.id,
                            text=transcript_text,
                            language=language_pref,
                            storage_url=transcript_data.get('transcript_url')
                        )
                        db.add(new_transcript)
                        call.transcript_id = new_transcript.id
                
                # Update call end time and duration if available
                if transcript_data.get('duration'):
                    call.duration_sec = int(transcript_data.get('duration', 0))
                
                call.ended_at = datetime.utcnow()
                
                logger.info(f"Call {call.id} completed successfully. Transcript saved: {len(transcript_text)} chars")
                
            except Exception as e:
                logger.error(f"Failed to fetch execution details for {execution_id}: {str(e)}")
                
        elif status == 'failed':
            call.status = CallStatus.failed
            call.bolna_call_status = 'failed'
            logger.warning(f"Call {call.id} failed")
            
        elif status == 'ongoing':
            call.status = CallStatus.ongoing
            call.bolna_call_status = 'ongoing'
            
        db.commit()
        
        return jsonify({'status': 'received', 'call_id': call.id})
        
    except Exception as e:
        logger.error(f"Bolna webhook error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
