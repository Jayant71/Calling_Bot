# app/routes/voice.py
from flask import Blueprint, request, jsonify
from uuid import uuid4
import yaml

from ..orchestrator.fsm import DecisionTree, CallFSM

bp = Blueprint("voice", __name__)

# In-memory dev store for sessions (OK for local MVP)
_SESSIONS = {}  # session_id -> {"fsm": CallFSM}

def _load_tree(key: str):
    with open(f"app/decision_tree/{key}.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

@bp.post("/session")
def start_session():
    """
    Start a voice-like session (no telco). Returns a session_id and first bot prompt.
    Body:
    {
      "decision_tree_key": "jobs_telesales_hi_en",
      "locale": "hi"
    }
    """
    body = request.get_json() or {}
    key = body.get("decision_tree_key", "jobs_telesales_hi_en")
    locale = body.get("locale", "hi")

    tree = DecisionTree(_load_tree(key))
    fsm = CallFSM(tree, locale=locale)

    session_id = str(uuid4())
    _SESSIONS[session_id] = {"fsm": fsm}

    return jsonify({
        "session_id": session_id,
        "bot": fsm.current_prompt(),
        "state": fsm.state
    })

@bp.post("/next")
def next_turn():
    """
    Advance the session with user's reply (text for MVP; your browser can do STT/TTS).
    Body:
    {
      "session_id": "...",
      "user": "haan"
    }
    """
    body = request.get_json() or {}
    sid = body.get("session_id")
    user_text = (body.get("user") or "").strip()

    if not sid or sid not in _SESSIONS:
        return jsonify({"error": "invalid session_id"}), 400

    fsm: CallFSM = _SESSIONS[sid]["fsm"]
    bot = fsm.next(user_text)
    terminal_states = {"CONFIRM_SLOT", "SUGGEST_ALTERNATES", "END_REJECT", "END_POLITE"}

    return jsonify({
        "session_id": sid,
        "user": user_text,
        "bot": bot,
        "state": fsm.state,
        "done": fsm.state in terminal_states
    })
