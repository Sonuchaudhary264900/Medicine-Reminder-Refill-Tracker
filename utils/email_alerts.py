"""Optional email notifications via smtplib. No-ops silently if MAIL_USERNAME
isn't configured, so the app works fully offline for a demo without email setup."""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from flask import current_app


def _mail_configured():
    return bool(current_app.config.get("MAIL_USERNAME") and current_app.config.get("MAIL_PASSWORD"))


def send_email(to_address, subject, body_html):
    if not _mail_configured():
        current_app.logger.info("Email not configured; skipping send: %s", subject)
        return False

    cfg = current_app.config
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{cfg['MAIL_SENDER_NAME']} <{cfg['MAIL_USERNAME']}>"
    msg["To"] = to_address
    msg.attach(MIMEText(body_html, "html"))

    try:
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"]) as server:
            server.starttls()
            server.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            server.sendmail(cfg["MAIL_USERNAME"], to_address, msg.as_string())
        return True
    except smtplib.SMTPException:
        current_app.logger.exception("Failed to send email to %s", to_address)
        return False


def send_low_stock_alert(user, low_stock_medicines):
    if not low_stock_medicines:
        return False
    rows = "".join(
        f"<li><strong>{m.name}</strong> ({m.family_member.name}): "
        f"{m.current_stock} left, threshold {m.low_stock_threshold}</li>"
        for m in low_stock_medicines
    )
    body = f"<p>The following medicines are running low:</p><ul>{rows}</ul>"
    return send_email(user.email, "MedTracker: Refill needed", body)


def send_daily_summary(user, adherence_percent, doses_taken, doses_total):
    body = (
        f"<p>Today's adherence: <strong>{adherence_percent}%</strong> "
        f"({doses_taken}/{doses_total} doses taken).</p>"
    )
    return send_email(user.email, "MedTracker: Daily summary", body)
