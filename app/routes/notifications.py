from flask import Blueprint, request, jsonify
from ..middleware import auth_required
from ..utils.validators import NotificationSchema
from ..notifications.sms import send_sms
from ..notifications.email import send_email

bp = Blueprint("notifications", __name__)

@bp.post("/send")
@auth_required
def send():
    data = NotificationSchema(**request.get_json())
    sent = {}
    if "sms" in data.channels and data.to.get("phone"):
        msg = (
            f"Hi {data.params.get('name','')}, your interview is on "
            f"{data.params.get('date','')} {data.params.get('time','')} at {data.params.get('address','')}."
            f" HR: {data.params.get('hr_contact','')}"
        )
        sent["sms"] = send_sms(data.to["phone"], msg)

    if "email" in data.channels and data.to.get("email"):
        subject = "Interview Confirmation"
        html = f"<p>Dear {data.params.get('name','Candidate')},</p><p>Your interview is confirmed.</p>"
        sent["email"] = send_email(data.to["email"], subject, html)

    return jsonify({"status": "queued", "sent": sent})
