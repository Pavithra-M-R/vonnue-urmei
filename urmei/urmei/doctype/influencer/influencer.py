import frappe
from frappe import _
from frappe.model.document import Document

from urmei.constants import INFLUENCER_APPROVAL_EMAIL_TEMPLATE_ID
from urmei.lib.emailer import Emailer


class Influencer(Document):
	def on_update(self):
		if self.workflow_state != "Activated":
			return

		if not self.email:
			frappe.throw(_("Email is required to create a user for this Influencer."))
			return

		# Email already exists
		if frappe.db.exists("User", self.email):
			frappe.msgprint(
				_("User with email <b>{0}</b> already exists. Skipping user creation.").format(self.email),
				alert=True,
				indicator="orange",
			)
			return

		# Mobile already exists
		if self.phone and frappe.db.exists("User", {"mobile_no": self.phone}):
			frappe.throw(
				_(
					"Mobile number <b>{0}</b> is already registered with another account. "
					"Please update the phone number before approving."
				).format(self.phone)
			)
			return

		self.create_influencer_user()
		self.send_approval_email()

	def create_influencer_user(self):
		try:
			name_parts = (self.full_name or "").split(" ", 1)

			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": self.email,
					"first_name": name_parts[0],
					"last_name": name_parts[1] if len(name_parts) > 1 else "",
					"username": self.creator_name or self.email.split("@")[0],
					"mobile_no": self.phone or "",
					"birth_date": self.dob or "",
					"user_type": "Website User",
					"send_welcome_email": 0,
					"enabled": 1,
					"roles": [{"role": "Influencer"}],
				}
			)
			user.insert(ignore_permissions=True)

		except Exception:
			frappe.log_error(frappe.get_traceback(), "Influencer User Creation Error")
			frappe.msgprint(
				_("Could not create user for {0}. Check Error Log.").format(self.email),
				alert=True,
				indicator="red",
			)

	def send_approval_email(self):
		try:
			Emailer().send_html_templated_email(
				INFLUENCER_APPROVAL_EMAIL_TEMPLATE_ID,
				[self.email],
				{
					"username": self.full_name,
					"creator_name": self.creator_name,
				},
			)
			frappe.msgprint(
				_("Influencer approval message delivered"),
				alert=True,
				indicator="green",
			)

		except Exception:
			frappe.log_error(frappe.get_traceback(), "Influencer approval email failed")
			frappe.msgprint(
				_("Influencer approval email not sent"),
				alert=True,
				indicator="red",
			)
