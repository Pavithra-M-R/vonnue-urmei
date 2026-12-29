import frappe

ROLE_NAME = "Brand Manager"


def provision_brand_manager_users(doc, method=None):
	"""Triggered on Brand Before Save."""

	# Assign role to users in child table
	for row in doc.get("custom_brand_portal_user", []):
		portal_user = row.user
		if not portal_user:
			continue

		if not frappe.db.exists("User", portal_user):
			frappe.msgprint(f"User {portal_user} not found — skipped.", alert=True)
			continue

		user_doc = frappe.get_doc("User", portal_user)
		existing_roles = [r.role for r in user_doc.get("roles", [])]

		if ROLE_NAME not in existing_roles:
			user_doc.append("roles", {"role": ROLE_NAME})
			user_doc.save(ignore_permissions=True)
			frappe.msgprint(f"Role '{ROLE_NAME}' assigned to {portal_user}", alert=True)
		else:
			frappe.msgprint(f" {portal_user} already has '{ROLE_NAME}' role", alert=True)

	# Create User Permission scoped to this Brand
	for row in doc.get("custom_brand_portal_user", []):
		portal_user = row.user
		if not portal_user:
			continue

		already_has_perm = frappe.db.exists(
			"User Permission",
			{
				"user": portal_user,
				"allow": "Brand",
				"for_value": doc.name,
			},
		)

		if not already_has_perm:
			frappe.get_doc(
				{
					"doctype": "User Permission",
					"user": portal_user,
					"allow": "Brand",
					"for_value": doc.name,
					"apply_to_all_doctypes": 1,
				}
			).insert(ignore_permissions=True)
			frappe.msgprint(f"Brand permission created for {portal_user}", alert=True)
