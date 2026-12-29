from typing import Any, ClassVar

import frappe
from frappe.email.doctype.email_template.email_template import (
	get_email_template,
)
from frappe.utils.jinja import render_template

from . import Singleton


class Emailer(Singleton):
	def __init__(self) -> None:
		super().__init__()

	def send_html_templated_email(
		self,
		template_name: str,
		recipients: list[str],
		args: dict,
	):
		"""
		Sends email to the given `recepients` using the html template.
		You can provide the variables to the email subject and body in the  `args` dict.

		Throws error if failed to.
		"""
		email_template = get_email_template(template_name, args)
		subject = render_template(email_template.get("subject"), args)  # nosemgrep: frappe-ssti

		frappe.sendmail(
			recipients=recipients,
			subject=subject,
			content=email_template.get("response_html") or email_template.get("message") or " ",
			args=args,
			retry=3,
			delayed=False,
		)
