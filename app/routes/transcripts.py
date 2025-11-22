from flask import Blueprint, request, jsonify
from sqlalchemy import select
from ..db import get_db
from ..models import Transcript, Call
from ..services.bolna_client import BolnaClient

bp = Blueprint("transcripts", __name__)

@bp.get("/<call_id>")
def get_transcript(call_id):
    db = get_db()
    
    # First check if we have a traditional transcript
    t = db.execute(select(Transcript).where(Transcript.call_id == call_id)).scalar_one_or_none()
    if t:
        return jsonify({
            "id": t.id,
            "call_id": t.call_id,
            "text": t.text,
            "redacted_text": t.redacted_text,
            "language": t.language,
            "summary": t.summary,
            "key_entities": t.key_entities,
            "source": "database"
        })
    
    # Check if this is a Bolna call
    call = db.execute(select(Call).where(Call.id == call_id)).scalar_one_or_none()
    if call and call.bolna_execution_id:
        try:
            bolna_client = BolnaClient()
            transcript = bolna_client.get_transcript(call.bolna_execution_id)
            
            return jsonify({
                "call_id": call_id,
                "transcript": transcript,
                "recording_url": call.recording_url,
                "transcript_url": call.transcript_url,
                "source": "bolna"
            })
        except Exception as e:
            return jsonify({"error": f"Failed to fetch Bolna transcript: {str(e)}"}), 500
    
    return jsonify({"error": "Transcript not found"}), 404
