import frappe
from frappe.utils import add_days, getdate, nowdate


@frappe.whitelist()
def get_item_tab_data(doctype: str, docname: str, tab_name: str):
	meta = frappe.get_meta(doctype)
	doc = frappe.get_doc(doctype, docname)

	current_tab = None
	result = {}

	for field in meta.fields:
		if field.fieldtype == "Tab Break":
			current_tab = field.label

		elif current_tab == tab_name:
			if tab_name not in result:
				result[tab_name] = []

			result[tab_name].append(
				{
					"fieldname": field.fieldname,
					"label": field.label,
					"fieldtype": field.fieldtype,
					"value": doc.get(field.fieldname),
				}
			)

	return result


def invoice_commission_calc_using_scheduler():
	today = getdate()
	items = frappe.get_all(
		"Sales Invoice Item",
		filters={"custom_social_media_campaign": ["is", "set"], "custom_custom_commission_processed": 0},
		fields=["name", "parent"],
	)

	for row in items:
		invoice = frappe.get_doc("Sales Invoice", row.parent)

		if invoice.docstatus != 1 or invoice.status != "Paid":
			continue

		item_doc = frappe.get_doc("Sales Invoice Item", row.name)

		if not item_doc.custom_social_media_campaign:
			continue

		company = frappe.get_doc("Company", invoice.company)
		return_days = company.custom_return_days_limit or 0

		eligible_date = add_days(getdate(invoice.posting_date), return_days)

		if today < eligible_date:
			continue

		if item_doc.custom_total_commission and item_doc.custom_total_commission > 0:
			commission = item_doc.custom_total_commission
		else:
			commission = invoice.custom_total_commission or 0

		if commission <= 0:
			continue

		frappe.db.sql(
			"""
            UPDATE `tabSocial Media Campaign`
            SET earned_commission = IFNULL(earned_commission,0) + %s
            WHERE name = %s
        """,
			(commission, item_doc.custom_social_media_campaign),
		)

		frappe.db.set_value("Sales Invoice Item", row.name, "custom_custom_commission_processed", 1)
