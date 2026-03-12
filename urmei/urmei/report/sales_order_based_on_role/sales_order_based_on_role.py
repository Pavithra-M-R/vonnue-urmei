# Copyright (c) 2026, Vonnue and contributors
# For license information, please see license.txt
# Copyright (c) 2026, Vonnue and contributors
# For license information, please see license.txt
import frappe
from frappe import _


def execute(filters=None):
	user = frappe.session.user
	is_admin = user == "Administrator"

	columns = [
		{
			"label": _("Name"),
			"fieldname": "name",
			"fieldtype": "Link",
			"options": "Sales Order",
			"width": 200,
		},
		{
			"label": _("Item Code"),
			"fieldname": "item_code",
			"fieldtype": "Link",
			"options": "Item",
			"width": 150,
		},
		{"label": _("Ordered Qty"), "fieldname": "ordered_qty", "fieldtype": "Float", "width": 150},
		{"label": _("Delivered Qty"), "fieldname": "delivered_qty", "fieldtype": "Float", "width": 150},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 150},
	]

	conditions = ""
	params = {}

	if not is_admin:
		conditions = " AND pu.user = %(user)s"
		params["user"] = user

	query = """
    SELECT
        so.name,
        soi.item_code,
        soi.qty AS ordered_qty,
        soi.delivered_qty,
        soi.amount
    FROM `tabSales Order` so
    JOIN `tabSales Order Item` soi ON so.name = soi.parent
    JOIN `tabItem` i ON i.name = soi.item_code
    JOIN `tabBrand` b ON b.name = i.brand
    LEFT JOIN `tabPortal User` pu ON pu.parent = b.name
    WHERE so.docstatus = 1
    """

	query += conditions

	data = frappe.db.sql(query, params, as_dict=True)

	return columns, data
