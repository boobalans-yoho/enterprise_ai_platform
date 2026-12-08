
def draft_email(
    recipient: str,
    subject: str,
    message: str,
) -> dict:
    """Create an email draft. Does not send the email."""

    if not recipient or "@" not in recipient:
        raise ValueError("Valid recipient email is required")

    if not subject.strip():
        raise ValueError("Email subject cannot be empty")

    if not message.strip():
        raise ValueError("Email message cannot be empty")

    return {
        "status": "draft_created",
        "recipient": recipient,
        "subject": subject,
        "body": message,
        "sent": False,
        "message": "Email draft created. Human review required before sending.",
    }
