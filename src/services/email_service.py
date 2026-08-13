"""Email Service - SMTP Email Sender"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
import sys
from dotenv import load_dotenv

# Ensure console prints don't crash on Windows terminal encoding
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ENV_PATH = os.path.join(_PROJECT_ROOT, "config", ".env")

load_dotenv(_ENV_PATH)
load_dotenv()


class EmailService:
    """Simple SMTP Email Service for Mailtrap, Gmail, or any standard SMTP server"""

    def __init__(self):
        """Initialize with SMTP credentials from config/.env or environment variables"""
        self.sender_email = os.getenv("SENDER_EMAIL", os.getenv("FROM_EMAIL", os.getenv("SMTP_USER", "")))
        self.smtp_username = os.getenv("SMTP_USERNAME", os.getenv("SMTP_USER", ""))
        self.smtp_password = os.getenv("SMTP_PASSWORD", "")
        self.smtp_server = os.getenv("SMTP_SERVER", os.getenv("SMTP_HOST", "sandbox.smtp.mailtrap.io"))
        self.stub_mode = os.getenv("EMAIL_STUB_MODE", "true").lower() == "true"

        raw_port = os.getenv("SMTP_PORT", "2525")
        try:
            self.smtp_port = int(raw_port)
        except (TypeError, ValueError):
            self.smtp_port = 2525

        missing = [
            name for name, val in [
                ("SMTP_USERNAME", self.smtp_username),
                ("SMTP_PASSWORD", self.smtp_password),
            ] if not val
        ]

        if missing or self.stub_mode:
            self.is_configured = False
            print("\n[STUB MODE] Email Service Initialized in Simulation Mode")
            if missing:
                print(f"  Note: Missing SMTP credentials ({', '.join(missing)}). Calls will be simulated.\n")
        else:
            self.is_configured = True
            print(f"\n[LIVE MODE] Email Service Initialized")
            print(f"  From: {self.sender_email or 'Default Sender'}")
            print(f"  Server: {self.smtp_server}:{self.smtp_port}\n")

    def send(self, recipient_email, subject, body):
        """
        Send a single email via SMTP (or simulate if in stub mode)
        """
        if not self.is_configured:
            print(f"📧 [SIMULATED] Sending to {recipient_email}... [STUB SUCCESS]")
            return {
                "success": True,
                "message": f"[SIMULATED] Email to {recipient_email} logged successfully (Stub Mode)",
                "stub_mode": True,
            }

        try:
            message = MIMEMultipart()
            message["Subject"] = subject
            message["From"] = self.sender_email or self.smtp_username
            message["To"] = recipient_email
            message.attach(MIMEText(body, "html"))

            print(f"📧 Sending via SMTP to {recipient_email}...", end=" ")

            server = smtplib.SMTP(self.smtp_server, self.smtp_port, timeout=15)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)
            server.sendmail(self.sender_email or self.smtp_username, recipient_email, message.as_string())
            server.quit()

            print("[OK]")
            return {
                "success": True,
                "message": f"Email sent to {recipient_email}",
                "stub_mode": False,
            }

        except smtplib.SMTPAuthenticationError:
            print("[FAILED]")
            return {
                "success": False,
                "message": "Authentication failed - Check SMTP_USERNAME and SMTP_PASSWORD in config/.env",
            }
        except smtplib.SMTPException as e:
            print("[FAILED]")
            return {
                "success": False,
                "message": f"SMTP Error: {str(e)}",
            }
        except Exception as e:
            print("[FAILED]")
            return {
                "success": False,
                "message": f"Error: {str(e)}",
            }

    def send_batch(self, recipients):
        """Send emails to multiple recipients"""
        results = {"sent": 0, "failed": 0, "details": []}
        print(f"\n📤 Processing batch of {len(recipients)} emails\n")

        for idx, recipient in enumerate(recipients, 1):
            print(f"[{idx}/{len(recipients)}] ", end="")
            result = self.send(
                recipient["email"],
                recipient["subject"],
                recipient["body"]
            )
            if result["success"]:
                results["sent"] += 1
            else:
                results["failed"] += 1

            results["details"].append({
                "email": recipient["email"],
                "status": "Sent" if result["success"] else "Failed",
                "subject": recipient["subject"]
            })

        print(f"\n📊 Batch Summary: {results['sent']} sent, {results['failed']} failed\n")
        return results