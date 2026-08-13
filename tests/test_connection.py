"""Test Email Service Connection"""

import sys
import os

# Ensure console prints don't crash on Windows terminal encoding
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

print("\n" + "="*50)
print("TESTING EMAIL SERVICE CONNECTION")
print("="*50)

# Test 1: Import
print("\n[1/4] Importing EmailService...", end=" ")
try:
    from src.services.email_service import EmailService
    print("[OK]")
except Exception as e:
    print(f"[FAIL] {e}")
    sys.exit(1)

# Test 2: Initialize
print("[2/4] Initializing service...", end=" ")
try:
    service = EmailService()
    print("[OK]")
except Exception as e:
    print(f"[FAIL] {e}")
    sys.exit(1)

# Test 3: Send test email
print("[3/4] Sending test email...", end=" ")
result = service.send(
    recipient_email="test@example.com",
    subject="Test Email from SMTP Service",
    body="<html><body><h1>Hello!</h1><p>This is a test email from the SMTP service.</p></body></html>"
)

if result["success"]:
    print("[OK]")
else:
    print(f"[FAIL] {result['message']}")

# Test 4: Show result
print("[4/4] Displaying result...", end=" ")
print("[OK]")

print("\n" + "="*50)
print("TEST COMPLETE")
print("="*50)

if result["success"]:
    print("\n[SUCCESS] Email service is ready and operational!")
    if result.get("stub_mode"):
        print("   Mode: SIMULATION / STUB MODE")
        print("   To send real emails over network: fill in SMTP_USERNAME & SMTP_PASSWORD in config/.env")
    else:
        print("   Mode: LIVE SMTP SENDING")
        print("   Check your Mailtrap / SMTP inbox to see the message!")
else:
    print(f"\n[FAILED] Error: {result['message']}")

print()