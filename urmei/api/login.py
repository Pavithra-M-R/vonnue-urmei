from typing import Any

import frappe
from frappe import _
from frappe.utils import validate_email_address


# nosemgrep: frappe-semgrep-rules.rules.security.guest-whitelisted-method
@frappe.whitelist(allow_guest=True)
def verify_email(email: str) -> dict:
	if not email:
		frappe.throw(_("Email address is required."), frappe.ValidationError)

	email = email.strip().lower()

	try:
		validate_email_address(email, throw=True)
	except frappe.ValidationError:
		frappe.throw(_("Invalid email address"), frappe.ValidationError)

	exists = _email_exists_in_system(email)

	return {
		"exists": exists,
		"message": (_("User already exists with this email") if exists else _("Email is available")),
	}


def _email_exists_in_system(email: str) -> bool:
	return bool(frappe.db.exists("User", {"email": email, "enabled": 1}))


@frappe.whitelist()
def logout_user() -> dict[str, bool | str]:
	try:
		frappe.local.login_manager.logout()
		return {"success": True, "message": "Logged out successfully"}
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Logout Failed")
		return {"success": False, "message": "Logout failed"}
