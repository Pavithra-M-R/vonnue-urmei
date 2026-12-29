import hashlib
import hmac
import secrets
import time
from typing import Any

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit

from urmei.constants import USER_OTP_EMAIL_TEMPLATE_ID
from urmei.lib.emailer import Emailer

MAX_ATTEMPTS = 5
OTP_EXPIRY = 600


def generate_otp(length: int = 6) -> str:
	digits = "0123456789"
	return "".join(secrets.choice(digits) for i in range(length))


def hash_otp(otp: str) -> str:
	return hashlib.sha256(otp.encode()).hexdigest()


@frappe.whitelist(allow_guest=True)  # nosemgrep
@rate_limit(limit=5, seconds=60)
def send_otp(email: str) -> dict[str, Any]:
	email = email.strip().lower()
	recipients = [email]
	cache = frappe.cache()

	otp_key = f"otp:{email}"
	time_key = f"otp_time:{email}"

	last_sent_time = cache.get_value(time_key)

	if last_sent_time:
		elapsed = time.time() - float(last_sent_time)
		if elapsed < 60:
			return {
				"success": False,
				"message": f"Please wait {int(60 - elapsed)} seconds before retrying",
			}

	otp = generate_otp()
	hashed_otp = hash_otp(otp)

	user = frappe.get_doc("User", email)
	username = user.full_name

	Emailer().send_html_templated_email(
		USER_OTP_EMAIL_TEMPLATE_ID,
		recipients,
		{
			"otp": otp,
			"username": username,
		},
	)

	cache.set_value(otp_key, hashed_otp, expires_in_sec=OTP_EXPIRY)
	cache.set_value(time_key, time.time(), expires_in_sec=OTP_EXPIRY)

	return {"success": True, "message": "OTP successfully delivered"}


@frappe.whitelist(allow_guest=True)  # nosemgrep
@rate_limit(limit=5, seconds=60)
def verify_otp(email: str, entered_otp: str) -> dict[str, Any]:
	email = email.strip().lower()
	entered_otp = str(entered_otp).strip()

	cache = frappe.cache()

	otp_key = f"otp:{email}"
	time_key = f"otp_time:{email}"
	attempt_key = f"otp_attempts:{email}"

	stored_hashed_otp = cache.get_value(otp_key)

	if not stored_hashed_otp:
		return {"success": False, "message": "OTP expired or not found"}

	attempts = cache.get_value(attempt_key) or 0

	if attempts >= MAX_ATTEMPTS:
		return {
			"success": False,
			"message": "Too many failed attempts. Please request a new OTP",
		}

	entered_hashed_otp = hash_otp(entered_otp)

	if not hmac.compare_digest(entered_hashed_otp, stored_hashed_otp):
		cache.set_value(attempt_key, attempts + 1, expires_in_sec=OTP_EXPIRY)

		return {
			"success": False,
			"message": "Invalid OTP",
		}

	cache.delete_value(otp_key)
	cache.delete_value(time_key)
	cache.delete_value(attempt_key)
	try:
		user = frappe.get_doc("User", email)
		frappe.local.login_manager.login_as(user.name)

	except Exception:
		frappe.log_error(frappe.get_traceback(), "OTP Login Failed")
		return {"success": False, "message": "Login failed. Please try again."}

	return {"success": True, "message": "Login successful"}
