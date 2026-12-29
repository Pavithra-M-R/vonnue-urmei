import frappe


def validate_social_media_campaign(doc, method=None):
	for item in doc.items:
		if not item.custom_social_media_campaign:
			continue

		workflow_state = frappe.db.get_value(
			"Social Media Campaign",
			item.custom_social_media_campaign,
			"workflow_state",
		)

		if workflow_state == "Inactive":
			frappe.throw(
				f"Row #{item.idx}: Social Media Campaign "
				f"'{item.custom_social_media_campaign}' is Inactive "
				f"and cannot be used in Quotation."
			)


def notify_workflow_change(doc, method=None):
	try:
		if not doc.has_value_changed("workflow_state"):
			return

		if doc.workflow_state not in ["Approved", "Rejected", "Inactive"]:
			return

		if not doc.influencer:
			return

		influencer = frappe.get_doc("Influencer", doc.influencer)

		message = f"Social Media Campaign {doc.name} " f"has been {doc.workflow_state.lower()}."

		frappe.log_error(
			f"Current User: {frappe.session.user}",
			"Notification Debug",
		)

		notification = frappe.get_doc(
			{
				"doctype": "Notification Log",
				"for_user": influencer.email,
				"type": "Alert",
				"document_type": doc.doctype,
				"document_name": doc.name,
				"subject": message,
				"email_content": message,
			}
		)

		notification.insert()

	except frappe.PermissionError as e:
		frappe.throw(
			f"Permission denied while creating Notification Log. "
			f"User: {frappe.session.user}. Error: {e!s}"
		)
