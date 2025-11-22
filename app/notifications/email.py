def send_email(to_email: str, subject: str, html: str) -> bool:
    """
    Stub for Email. Integrate SendGrid/SES later.
    """
    print(f"[EMAIL] To {to_email}: {subject}\n{html}")
    return True
