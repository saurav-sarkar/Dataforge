"""
DFSecure — Email Client
SMTP-based email delivery for notifications.
Uses HTML templates rendered via string formatting (no Jinja2 dependency).
"""
import logging
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from src.core.config import settings

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, html_body: str) -> bool:
    """
    Send an HTML email via SMTP.
    Returns True if sent successfully, False otherwise.
    No-ops if SMTP is not configured.
    """
    if not settings.SMTP_HOST:
        logger.debug("SMTP not configured — skipping email to %s", to_email)
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to_email

    # Plain text fallback
    plain = html_body.replace("<br>", "\n").replace("</p>", "\n")
    # Strip remaining HTML tags for plain text
    import re
    plain = re.sub(r"<[^>]+>", "", plain)

    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        if settings.SMTP_USE_TLS:
            context = ssl.create_default_context()
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                server.starttls(context=context)
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM, to_email, msg.as_string())
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_USER and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.sendmail(settings.SMTP_FROM, to_email, msg.as_string())

        logger.info("Email sent to %s: %s", to_email, subject)
        return True

    except Exception as e:
        logger.warning("Failed to send email to %s: %s", to_email, e)
        return False


# ── Email Template Renderers ───────────────────────────────────────────

WRAPPER = """
<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; background: #1a1a2e; color: #e0e0e0;">
  <div style="border-bottom: 2px solid #3b82f6; padding-bottom: 12px; margin-bottom: 20px;">
    <h2 style="margin: 0; color: #3b82f6;">DFSecure</h2>
    <p style="margin: 4px 0 0; font-size: 12px; color: #888;">Oracle Fusion Security Manager</p>
  </div>
  {content}
  <div style="margin-top: 24px; padding-top: 12px; border-top: 1px solid #333; font-size: 11px; color: #666;">
    This is an automated notification from DataForgeAI DFSecure. Do not reply to this email.
  </div>
</div>
"""


def render_approval_pending(request_type: str, target_summary: str, requester: str, risk_level: str) -> tuple[str, str]:
    """Returns (subject, html_body) for approval pending notification."""
    risk_color = {"HIGH": "#ef4444", "MEDIUM": "#eab308", "LOW": "#22c55e"}.get(risk_level, "#888")
    content = f"""
    <h3 style="color: #eab308; margin: 0 0 12px;">Approval Required</h3>
    <p>A new <strong>{request_type.replace('_', ' ')}</strong> request requires your approval.</p>
    <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
      <tr><td style="padding: 6px 0; color: #888;">Target:</td><td style="padding: 6px 0;">{target_summary}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Requester:</td><td style="padding: 6px 0;">{requester}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Risk Level:</td><td style="padding: 6px 0;"><span style="color: {risk_color}; font-weight: bold;">{risk_level}</span></td></tr>
    </table>
    <p style="font-size: 13px; color: #888;">Log in to DFSecure to review and approve or reject this request.</p>
    """
    subject = f"[DFSecure] Approval Required: {request_type.replace('_', ' ')}"
    return subject, WRAPPER.format(content=content)


def render_approval_decided(request_type: str, target_summary: str, decision: str, decided_by: str, reason: str | None = None) -> tuple[str, str]:
    """Returns (subject, html_body) for approval decided notification."""
    color = "#22c55e" if decision == "APPROVED" else "#ef4444"
    content = f"""
    <h3 style="color: {color}; margin: 0 0 12px;">Request {decision}</h3>
    <p>Your <strong>{request_type.replace('_', ' ')}</strong> request has been <strong style="color: {color};">{decision}</strong>.</p>
    <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
      <tr><td style="padding: 6px 0; color: #888;">Target:</td><td style="padding: 6px 0;">{target_summary}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Decided by:</td><td style="padding: 6px 0;">{decided_by}</td></tr>
      {"<tr><td style='padding: 6px 0; color: #888;'>Reason:</td><td style='padding: 6px 0;'>" + reason + "</td></tr>" if reason else ""}
    </table>
    """
    subject = f"[DFSecure] Request {decision}: {request_type.replace('_', ' ')}"
    return subject, WRAPPER.format(content=content)


def render_expiry_warning(role_code: str, fusion_user: str, days_remaining: int, expiry_action: str) -> tuple[str, str]:
    """Returns (subject, html_body) for role expiry warning notification."""
    content = f"""
    <h3 style="color: #f59e0b; margin: 0 0 12px;">Role Expiring Soon</h3>
    <p>A role assignment is expiring in <strong>{days_remaining} day(s)</strong>.</p>
    <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
      <tr><td style="padding: 6px 0; color: #888;">Role:</td><td style="padding: 6px 0; font-family: monospace;">{role_code}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">User:</td><td style="padding: 6px 0;">{fusion_user}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Action on Expiry:</td><td style="padding: 6px 0;">{expiry_action}</td></tr>
    </table>
    <p style="font-size: 13px; color: #888;">Extend the assignment in DFSecure if continued access is required.</p>
    """
    subject = f"[DFSecure] Role Expiring: {role_code} ({days_remaining}d)"
    return subject, WRAPPER.format(content=content)


def render_sod_violation(rule_name: str, role_a: str, role_b: str, severity: str, user: str) -> tuple[str, str]:
    """Returns (subject, html_body) for SoD violation notification."""
    sev_color = {"HIGH": "#ef4444", "MEDIUM": "#eab308", "LOW": "#3b82f6"}.get(severity, "#888")
    content = f"""
    <h3 style="color: #ef4444; margin: 0 0 12px;">SoD Violation Detected</h3>
    <p>A Segregation of Duties conflict was detected during role assignment.</p>
    <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
      <tr><td style="padding: 6px 0; color: #888;">Rule:</td><td style="padding: 6px 0;">{rule_name}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Conflicting Roles:</td><td style="padding: 6px 0; font-family: monospace;">{role_a} vs {role_b}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Severity:</td><td style="padding: 6px 0;"><span style="color: {sev_color}; font-weight: bold;">{severity}</span></td></tr>
      <tr><td style="padding: 6px 0; color: #888;">User:</td><td style="padding: 6px 0;">{user}</td></tr>
    </table>
    """
    subject = f"[DFSecure] SoD Violation: {rule_name} ({severity})"
    return subject, WRAPPER.format(content=content)


def render_monitoring_alert(alert_type: str, details: str, connection_name: str) -> tuple[str, str]:
    """Returns (subject, html_body) for monitoring alert notification."""
    content = f"""
    <h3 style="color: #ef4444; margin: 0 0 12px;">Monitoring Alert</h3>
    <p>A security monitoring alert was triggered.</p>
    <table style="width: 100%; border-collapse: collapse; margin: 12px 0;">
      <tr><td style="padding: 6px 0; color: #888;">Alert:</td><td style="padding: 6px 0;">{alert_type}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Connection:</td><td style="padding: 6px 0;">{connection_name}</td></tr>
      <tr><td style="padding: 6px 0; color: #888;">Details:</td><td style="padding: 6px 0;">{details}</td></tr>
    </table>
    """
    subject = f"[DFSecure] Alert: {alert_type}"
    return subject, WRAPPER.format(content=content)
