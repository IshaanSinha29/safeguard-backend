"""
Notification Service — replaces n8n workflow
Handles SMS, Email, and WhatsApp alerts on SOS trigger
"""
import os
import smtplib
import httpx
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()


# ── SMS via Fast2SMS ──────────────────────────────────────────

async def send_sms(phones: list[str], message: str) -> list[str]:
    """Send SMS to all contacts via Fast2SMS (free, Indian numbers)"""
    api_key = os.getenv("FAST2SMS_API_KEY", "")
    if not api_key:
        print("[SMS] FAST2SMS_API_KEY not set — skipping")
        return []

    # Strip +91 prefix — Fast2SMS needs 10-digit numbers
    numbers = ",".join(
        p.replace("+91", "").replace("+", "").replace(" ", "").strip()
        for p in phones
    )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://www.fast2sms.com/dev/bulkV2",
                headers={"authorization": api_key},
                params={
                    "route": "q",
                    "message": message,
                    "language": "english",
                    "flash": "0",
                    "numbers": numbers,
                },
            )
            data = resp.json()
            print(f"[SMS] Fast2SMS response: {data}")
            return phones if data.get("return") else []
    except Exception as e:
        print(f"[SMS] Error: {e}")
        return []


# ── Email via Gmail SMTP ──────────────────────────────────────

def send_email(to_emails: list[str], subject: str, body: str) -> list[str]:
    """
    Send email alerts via Gmail SMTP.
    Set GMAIL_USER and GMAIL_APP_PASSWORD in .env
    (Use Gmail App Password, not your real password)
    """
    gmail_user = os.getenv("GMAIL_USER", "")
    gmail_pass = os.getenv("GMAIL_APP_PASSWORD", "")

    if not gmail_user or not gmail_pass:
        print("[Email] GMAIL_USER or GMAIL_APP_PASSWORD not set — skipping")
        return []

    sent_to = []
    for email in to_emails:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"]    = gmail_user
            msg["To"]      = email

            # Plain text version
            msg.attach(MIMEText(body, "plain"))

            # HTML version
            html_body = body.replace("\n", "<br>")
            html = f"""
            <html><body>
              <div style="font-family:Arial;max-width:500px;margin:auto;padding:20px;
                          border:2px solid #e53935;border-radius:12px;">
                <h2 style="color:#e53935;">🚨 Emergency Alert</h2>
                <p style="font-size:16px;">{html_body}</p>
              </div>
            </body></html>
            """
            msg.attach(MIMEText(html, "html"))

            with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
                server.login(gmail_user, gmail_pass)
                server.sendmail(gmail_user, email, msg.as_string())

            print(f"[Email] Sent to {email}")
            sent_to.append(email)
        except Exception as e:
            print(f"[Email] Failed to {email}: {e}")

    return sent_to


# ── WhatsApp via Ultramsg ─────────────────────────────────────

async def send_whatsapp(phones: list[str], message: str) -> list[str]:
    """
    Send WhatsApp messages via Ultramsg (free tier available).
    Set ULTRAMSG_INSTANCE and ULTRAMSG_TOKEN in .env
    Sign up at https://ultramsg.com
    """
    instance = os.getenv("ULTRAMSG_INSTANCE", "")
    token    = os.getenv("ULTRAMSG_TOKEN", "")

    if not instance or not token:
        print("[WhatsApp] ULTRAMSG credentials not set — skipping")
        return []

    sent_to = []
    async with httpx.AsyncClient(timeout=10.0) as client:
        for phone in phones:
            try:
                resp = await client.post(
                    f"https://api.ultramsg.com/{instance}/messages/chat",
                    data={"token": token, "to": phone, "body": message},
                )
                data = resp.json()
                print(f"[WhatsApp] Response for {phone}: {data}")
                if data.get("sent") == "true" or data.get("id"):
                    sent_to.append(phone)
            except Exception as e:
                print(f"[WhatsApp] Error for {phone}: {e}")

    return sent_to


# ── Master Notification Dispatcher ───────────────────────────

async def dispatch_sos_notifications(
    user_name: str,
    contacts: list[dict],   # [{"name": "Mom", "phone": "+91...", "email": "..."}]
    maps_link: str,
    latitude: float,
    longitude: float,
) -> dict:
    """
    Central dispatcher — replicates the n8n workflow.
    Sends SMS + Email + WhatsApp to all emergency contacts.
    Returns a summary of what was sent.
    """
    message = (
        f"🚨 EMERGENCY ALERT 🚨\n"
        f"{user_name} needs help!\n"
        f"Location: {maps_link}\n"
        f"Lat: {latitude:.6f}, Lng: {longitude:.6f}\n"
        f"Open in Maps: {maps_link}"
    )

    subject = f"🚨 SOS Alert from {user_name}"

    phones = [c["phone"] for c in contacts if c.get("phone")]
    emails = [c["email"] for c in contacts if c.get("email")]

    # Run SMS and WhatsApp concurrently
    import asyncio
    sms_task       = send_sms(phones, message)
    whatsapp_task  = send_whatsapp(phones, message)
    sms_sent, wa_sent = await asyncio.gather(sms_task, whatsapp_task)

    # Send emails (sync but fast)
    email_sent = send_email(emails, subject, message) if emails else []

    summary = {
        "sms_sent_to":       sms_sent,
        "whatsapp_sent_to":  wa_sent,
        "email_sent_to":     email_sent,
        "message":           message,
    }
    print(f"[Notifications] Summary: {summary}")
    return summary
