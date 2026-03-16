"""
Email Notification Service

SMTP email delivery for DataForge AI notifications.
Supports two authentication methods:
  - Basic Auth: Username + password (or App Password for O365)
  - OAuth2 (XOAUTH2): Azure AD client_credentials flow via MSAL

Reads all configuration from system_settings (category=notifications).
Logo is embedded via CID (Content-ID) for maximum email client compatibility.
"""

import logging
import smtplib
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone
from html import escape as html_escape
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════════════════
# DataForge AI Logo for Email (600x143) — JPEG
# Source: frontend/public/logos/DataForge-logo2-email.jpg
# Stored at services/assets/dataforge-logo.jpg for email embedding via CID.
# ════════════════════════════════════════════════════════════════════════════
_LOGO_PATH = Path(__file__).parent / "assets" / "dataforge-logo.jpg"


# Severity → visual config for email rendering
_SEVERITY_STYLE = {
    "info":    {"color": "#3B82F6", "bg": "#EFF6FF", "label": "Info",    "icon": "&#8505;"},  # ℹ
    "success": {"color": "#059669", "bg": "#ECFDF5", "label": "Success", "icon": "&#10003;"},  # ✓
    "warning": {"color": "#D97706", "bg": "#FFFBEB", "label": "Warning", "icon": "&#9888;"},   # ⚠
    "error":   {"color": "#DC2626", "bg": "#FEF2F2", "label": "Error",   "icon": "&#10007;"},  # ✗
}

_DEFAULT_SEVERITY = _SEVERITY_STYLE["info"]


class EmailNotificationService:
    """SMTP email service with Basic Auth and OAuth2 XOAUTH2 support."""

    def __init__(self, db: Session):
        self.db = db

    # ════════════════════════════════════════════════════════════════
    # Configuration
    # ════════════════════════════════════════════════════════════════

    def _get_smtp_config(self) -> dict:
        """Read SMTP configuration from system_settings."""
        from services.system_settings_service import get_setting_value

        return {
            "enabled": get_setting_value(self.db, "notifications", "SMTP_ENABLED", "false").lower() == "true",
            "host": get_setting_value(self.db, "notifications", "SMTP_HOST", "smtp.office365.com"),
            "port": int(get_setting_value(self.db, "notifications", "SMTP_PORT", "587")),
            "use_tls": get_setting_value(self.db, "notifications", "SMTP_USE_TLS", "true").lower() == "true",
            "auth_method": get_setting_value(self.db, "notifications", "SMTP_AUTH_METHOD", "oauth2"),
            "username": get_setting_value(self.db, "notifications", "SMTP_USERNAME", ""),
            "password": get_setting_value(self.db, "notifications", "SMTP_PASSWORD", ""),
            "oauth2_tenant_id": get_setting_value(self.db, "notifications", "SMTP_OAUTH2_TENANT_ID", ""),
            "oauth2_client_id": get_setting_value(self.db, "notifications", "SMTP_OAUTH2_CLIENT_ID", ""),
            "oauth2_client_secret": get_setting_value(self.db, "notifications", "SMTP_OAUTH2_CLIENT_SECRET", ""),
            "from_email": get_setting_value(self.db, "notifications", "SMTP_FROM_EMAIL", ""),
            "from_name": get_setting_value(self.db, "notifications", "SMTP_FROM_NAME", "DataForge AI"),
        }

    def is_configured(self) -> bool:
        """Check if SMTP is enabled and has enough configuration to send."""
        cfg = self._get_smtp_config()
        if not cfg["enabled"] or not cfg["host"] or not cfg["username"]:
            return False

        if cfg["auth_method"] == "basic":
            return bool(cfg["password"])
        elif cfg["auth_method"] == "oauth2":
            return bool(cfg["oauth2_tenant_id"] and cfg["oauth2_client_id"] and cfg["oauth2_client_secret"])

        return False

    # ════════════════════════════════════════════════════════════════
    # OAuth2 Token Acquisition
    # ════════════════════════════════════════════════════════════════

    def _get_oauth2_token(self, cfg: dict) -> str:
        """
        Acquire an OAuth2 access token via MSAL client_credentials flow.

        Uses scope https://outlook.office365.com/.default for SMTP XOAUTH2.
        """
        import msal

        authority = f"https://login.microsoftonline.com/{cfg['oauth2_tenant_id']}"
        app = msal.ConfidentialClientApplication(
            cfg["oauth2_client_id"],
            authority=authority,
            client_credential=cfg["oauth2_client_secret"],
        )

        result = app.acquire_token_for_client(
            scopes=["https://outlook.office365.com/.default"]
        )

        if "access_token" not in result:
            error = result.get("error_description", result.get("error", "Unknown MSAL error"))
            raise RuntimeError(f"OAuth2 token acquisition failed: {error}")

        return result["access_token"]

    # ════════════════════════════════════════════════════════════════
    # SMTP Connection
    # ════════════════════════════════════════════════════════════════

    def _smtp_connect(self, cfg: dict = None) -> smtplib.SMTP:
        """
        Create an authenticated SMTP connection.

        For basic auth: uses STARTTLS + login(username, password).
        For oauth2: uses STARTTLS + AUTH XOAUTH2 with bearer token.
        """
        if cfg is None:
            cfg = self._get_smtp_config()

        smtp = smtplib.SMTP(cfg["host"], cfg["port"], timeout=30)
        smtp.ehlo()

        if cfg["use_tls"]:
            smtp.starttls()
            smtp.ehlo()

        if cfg["auth_method"] == "basic":
            smtp.login(cfg["username"], cfg["password"])
        elif cfg["auth_method"] == "oauth2":
            token = self._get_oauth2_token(cfg)
            # Build XOAUTH2 string: "user=<email>\x01auth=Bearer <token>\x01\x01"
            xoauth2_string = f"user={cfg['username']}\x01auth=Bearer {token}\x01\x01"
            xoauth2_bytes = xoauth2_string.encode("utf-8")
            smtp.auth("XOAUTH2", lambda challenge=None: xoauth2_bytes)

        return smtp

    # ════════════════════════════════════════════════════════════════
    # Logo
    # ════════════════════════════════════════════════════════════════

    @staticmethod
    def _get_logo_bytes() -> Optional[bytes]:
        """Load the DataForge AI logo from the assets directory."""
        try:
            return _LOGO_PATH.read_bytes()
        except FileNotFoundError:
            logger.warning("Logo file not found at %s", _LOGO_PATH)
            return None
        except Exception as e:
            logger.warning("Failed to read logo file: %s", e)
            return None

    # ════════════════════════════════════════════════════════════════
    # Sending
    # ════════════════════════════════════════════════════════════════

    def send_email(
        self,
        to: str,
        subject: str,
        html_body: str,
        text_body: str = "",
    ) -> dict:
        """
        Send a single email with embedded logo via CID.

        MIME structure:
          multipart/related
          ├── multipart/alternative
          │   ├── text/plain
          │   └── text/html  (references cid:dataforge-logo)
          └── image/jpeg  (Content-ID: <dataforge-logo>)
        """
        cfg = self._get_smtp_config()
        if not cfg["enabled"]:
            return {"success": False, "error": "SMTP is disabled"}

        from_addr = cfg["from_email"]
        from_name = cfg["from_name"]

        # Outer: multipart/related (holds HTML + inline images)
        msg_root = MIMEMultipart("related")
        msg_root["From"] = f"{from_name} <{from_addr}>" if from_name else from_addr
        msg_root["To"] = to
        msg_root["Subject"] = subject
        msg_root["X-Mailer"] = "DataForge AI Notification Service"

        # Inner: multipart/alternative (text + html)
        msg_alt = MIMEMultipart("alternative")
        msg_root.attach(msg_alt)

        if text_body:
            msg_alt.attach(MIMEText(text_body, "plain", "utf-8"))
        msg_alt.attach(MIMEText(html_body, "html", "utf-8"))

        # Inline logo attachment (CID)
        try:
            logo_data = self._get_logo_bytes()
            if logo_data:
                logo_img = MIMEImage(logo_data, _subtype="jpeg")
                logo_img.add_header("Content-ID", "<dataforge-logo>")
                logo_img.add_header("Content-Disposition", "inline", filename="dataforge-logo.jpg")
                msg_root.attach(logo_img)
        except Exception as e:
            logger.warning("Failed to attach logo: %s", e)

        smtp = None
        try:
            smtp = self._smtp_connect(cfg)
            smtp.sendmail(from_addr, [to], msg_root.as_string())
            logger.info("Email sent to %s — subject: %s", to, subject)
            return {"success": True, "message": f"Email sent to {to}"}
        except smtplib.SMTPAuthenticationError as e:
            logger.error("SMTP authentication failed: %s", e)
            error_detail = e.smtp_error.decode("utf-8", errors="replace") if isinstance(e.smtp_error, bytes) else str(e.smtp_error)
            return {"success": False, "error": f"Authentication failed: {error_detail}"}
        except smtplib.SMTPException as e:
            logger.error("SMTP error sending to %s: %s", to, e)
            return {"success": False, "error": str(e)}
        except Exception as e:
            logger.exception("Unexpected error sending email to %s", to)
            return {"success": False, "error": str(e)}
        finally:
            if smtp:
                try:
                    smtp.quit()
                except Exception:
                    pass

    def test_connection(self) -> dict:
        """Test SMTP connectivity and authentication without sending an email."""
        cfg = self._get_smtp_config()
        if not cfg["enabled"]:
            return {"success": False, "error": "SMTP is disabled in settings"}

        smtp = None
        try:
            smtp = self._smtp_connect(cfg)
            banner = smtp.ehlo_resp.decode("utf-8", errors="replace") if smtp.ehlo_resp else ""
            logger.info("SMTP test connection successful to %s:%s", cfg["host"], cfg["port"])
            return {
                "success": True,
                "message": f"Connected and authenticated to {cfg['host']}:{cfg['port']}",
                "server_banner": banner[:500],
                "auth_method": cfg["auth_method"],
            }
        except smtplib.SMTPAuthenticationError as e:
            error_msg = e.smtp_error.decode("utf-8", errors="replace") if isinstance(e.smtp_error, bytes) else str(e.smtp_error)
            return {"success": False, "error": f"Authentication failed: {error_msg}"}
        except smtplib.SMTPConnectError as e:
            return {"success": False, "error": f"Connection refused: {e}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
        finally:
            if smtp:
                try:
                    smtp.quit()
                except Exception:
                    pass

    # ════════════════════════════════════════════════════════════════
    # Notification Delivery
    # ════════════════════════════════════════════════════════════════

    def deliver_notification(self, notification, user) -> Optional[str]:
        """
        Deliver a notification to a user via email.

        Args:
            notification: Notification ORM instance.
            user: User ORM instance (must have .email).

        Returns:
            "sent" on success, None on skip/failure.
        """
        if not user.email:
            logger.warning("User %s has no email address — skipping email delivery", user.username)
            return None

        subject = notification.title or notification.event_type
        html_body = self._build_html(notification, user)
        text_body = self._build_text(notification)

        result = self.send_email(
            to=user.email,
            subject=f"[DataForge AI] {subject}",
            html_body=html_body,
            text_body=text_body,
        )

        if result.get("success"):
            return "sent"
        else:
            logger.warning(
                "Email delivery failed for notification %s to %s: %s",
                notification.id, user.email, result.get("error"),
            )
            return None

    # ════════════════════════════════════════════════════════════════
    # HTML Email Template
    # ════════════════════════════════════════════════════════════════

    def _build_html(self, notification, user=None) -> str:
        """
        Build a branded HTML email from a notification.

        Layout:
        ┌──────────────────────────────────────┐
        │       [DataForge AI logo]            │  ← white header with CID logo
        ├──────────────────────────────────────┤
        │  ■ SEVERITY BADGE                    │  ← colored severity pill
        │                                      │
        │  Title                               │
        │  Message body text…                  │
        │                                      │
        │  [ View Details ]                    │  ← CTA button (if action_url)
        ├──────────────────────────────────────┤
        │  Timestamp  ·  Event type            │  ← metadata bar
        ├──────────────────────────────────────┤
        │  Footer — automated notice + prefs   │
        └──────────────────────────────────────┘
        """
        sev = _SEVERITY_STYLE.get(notification.severity, _DEFAULT_SEVERITY)
        title = html_escape(notification.title or notification.event_type)
        message = html_escape(notification.message or "")
        action_url = notification.action_url or ""
        event_type = html_escape(notification.event_type or "")
        priority = html_escape(getattr(notification, "priority", "normal") or "normal")
        created = getattr(notification, "created_at", None) or datetime.now(timezone.utc)
        timestamp = created.strftime("%b %d, %Y at %I:%M %p UTC") if created else ""
        greeting = ""
        if user:
            name = getattr(user, "full_name", None) or getattr(user, "username", "")
            if name:
                greeting = f"Hi {html_escape(name)},"

        # Action button
        action_html = ""
        if action_url:
            action_html = f"""
          <tr>
            <td style="padding: 8px 40px 32px;">
              <table cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td style="background-color: {sev['color']}; border-radius: 6px;">
                    <a href="{html_escape(action_url)}"
                       target="_blank"
                       style="display: inline-block; padding: 12px 28px;
                              color: #ffffff; text-decoration: none;
                              font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                              font-size: 14px; font-weight: 600;
                              letter-spacing: 0.02em;">
                      View Details &rarr;
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>"""

        # Priority badge (only for high/urgent)
        priority_html = ""
        if priority in ("high", "urgent"):
            priority_html = f"""
              <span style="display: inline-block; margin-left: 8px; padding: 2px 8px;
                           background-color: #FEE2E2; color: #991B1B;
                           font-size: 11px; font-weight: 600; border-radius: 10px;
                           text-transform: uppercase; letter-spacing: 0.05em;">
                {html_escape(priority)}
              </span>"""

        return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <title>{title}</title>
  <!--[if mso]>
  <noscript><xml>
    <o:OfficeDocumentSettings>
      <o:PixelsPerInch>96</o:PixelsPerInch>
    </o:OfficeDocumentSettings>
  </xml></noscript>
  <![endif]-->
</head>
<body style="margin: 0; padding: 0; background-color: #F1F5F9;
             font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
             -webkit-text-size-adjust: 100%; -ms-text-size-adjust: 100%;">

  <!-- Wrapper -->
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"
         style="background-color: #F1F5F9; padding: 32px 16px;">
    <tr>
      <td align="center">

        <!-- Card -->
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"
               style="max-width: 600px; width: 100%; background-color: #ffffff;
                      border-radius: 12px; overflow: hidden;
                      box-shadow: 0 4px 6px -1px rgba(0,0,0,0.07), 0 2px 4px -2px rgba(0,0,0,0.05);">

          <!-- ===== HEADER: White bar with centered logo ===== -->
          <tr>
            <td style="background-color: #FFFFFF; padding: 28px 40px 20px; border-bottom: 1px solid #E2E8F0;"
                align="center">
              <img src="cid:dataforge-logo" alt="DataForge AI"
                   width="200"
                   style="display: block; border: 0; max-width: 200px; height: auto;" />
            </td>
          </tr>

          <!-- ===== SEVERITY ACCENT BAR ===== -->
          <tr>
            <td style="background-color: {sev['color']}; height: 4px; font-size: 0; line-height: 0;">
              &nbsp;
            </td>
          </tr>

          <!-- ===== SEVERITY BADGE + PRIORITY ===== -->
          <tr>
            <td style="padding: 28px 40px 0;">
              <span style="display: inline-block; padding: 4px 12px;
                           background-color: {sev['bg']}; color: {sev['color']};
                           font-size: 12px; font-weight: 700; border-radius: 12px;
                           text-transform: uppercase; letter-spacing: 0.05em;">
                {sev['icon']}&nbsp; {sev['label']}
              </span>
              {priority_html}
            </td>
          </tr>

          <!-- ===== GREETING ===== -->
          {"" if not greeting else f'''
          <tr>
            <td style="padding: 20px 40px 0;">
              <p style="margin: 0; color: #475569; font-size: 15px; line-height: 1.5;">
                {greeting}
              </p>
            </td>
          </tr>'''}

          <!-- ===== TITLE ===== -->
          <tr>
            <td style="padding: 16px 40px 8px;">
              <h1 style="margin: 0; color: #0F172A; font-size: 22px; font-weight: 700;
                         line-height: 1.3;">
                {title}
              </h1>
            </td>
          </tr>

          <!-- ===== MESSAGE BODY ===== -->
          <tr>
            <td style="padding: 4px 40px 24px;">
              <p style="margin: 0; color: #475569; font-size: 15px; line-height: 1.7;">
                {message}
              </p>
            </td>
          </tr>

          <!-- ===== ACTION BUTTON ===== -->
          {action_html}

          <!-- ===== METADATA BAR ===== -->
          <tr>
            <td style="padding: 16px 40px; background-color: #F8FAFC;
                        border-top: 1px solid #E2E8F0;">
              <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">
                <tr>
                  <td style="color: #94A3B8; font-size: 12px; line-height: 1.4;">
                    {timestamp}
                    {"" if not event_type else f'&nbsp;&middot;&nbsp; <span style="color: #64748B;">{event_type}</span>'}
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- ===== FOOTER ===== -->
          <tr>
            <td style="padding: 20px 40px 24px; border-top: 1px solid #E2E8F0;">
              <p style="margin: 0 0 6px 0; color: #94A3B8; font-size: 12px; line-height: 1.5;">
                This is an automated notification from
                <strong style="color: #64748B;">DataForge AI</strong>.
              </p>
              <p style="margin: 0; color: #94A3B8; font-size: 12px; line-height: 1.5;">
                Manage your notification preferences in
                <span style="color: #64748B;">Settings &rarr; Notifications</span>.
              </p>
            </td>
          </tr>

        </table>
        <!-- /Card -->

        <!-- Below-card branding -->
        <table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"
               style="max-width: 600px; width: 100%;">
          <tr>
            <td align="center" style="padding: 24px 0 16px;">
              <span style="color: #CBD5E1; font-size: 11px;">
                Powered by DataForge AI &mdash; Intelligent Data Conversion &amp; Governance
              </span>
            </td>
          </tr>
        </table>

      </td>
    </tr>
  </table>

</body>
</html>"""

    # ════════════════════════════════════════════════════════════════
    # Plain-Text Fallback
    # ════════════════════════════════════════════════════════════════

    def _build_text(self, notification) -> str:
        """Build a plain-text email body from a notification."""
        sev = _SEVERITY_STYLE.get(notification.severity, _DEFAULT_SEVERITY)
        title = notification.title or notification.event_type
        message = notification.message or ""
        action_url = notification.action_url or ""
        event_type = notification.event_type or ""
        created = getattr(notification, "created_at", None)
        timestamp = created.strftime("%b %d, %Y at %I:%M %p UTC") if created else ""

        lines = [
            "DataForge AI",
            "=" * 50,
            "",
            f"[{sev['label'].upper()}] {title}",
            "-" * 50,
            "",
            message,
        ]

        if action_url:
            lines.extend(["", f"View details: {action_url}"])

        lines.extend([
            "",
            "-" * 50,
        ])

        meta_parts = []
        if timestamp:
            meta_parts.append(timestamp)
        if event_type:
            meta_parts.append(event_type)
        if meta_parts:
            lines.append(" | ".join(meta_parts))

        lines.extend([
            "",
            "---",
            "This is an automated notification from DataForge AI.",
            "Manage preferences in Settings > Notifications.",
        ])

        return "\n".join(lines)
