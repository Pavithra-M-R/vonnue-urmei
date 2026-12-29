import json
from typing import Any

import frappe


@frappe.whitelist()
def paginate(
	doctype: str,
	filters: str | list | dict | None = None,
	fields: str | list[str] | None = None,
	order_by: str | None = None,
	page: int | str = 1,
	page_size: int | str = 20,
	or_filters: str | list | dict | None = None,
) -> dict[str, object]:
	"""
	Generic wrapper for frappe.get_list with pagination metadata.

	Args:
	    doctype: DocType name
	    filters: Dict or list of filters
	    fields: List of fields to fetch
	    order_by: Sort order (e.g., "creation desc")
	    page: Current page number (1-indexed)
	    page_size: Number of records per page
	    or_filters: OR condition filters

	Returns:
	    Dict with data and pagination metadata
	"""

	try:
		if isinstance(filters, str):
			filters = json.loads(filters)

		if isinstance(or_filters, str):
			or_filters = json.loads(or_filters)

		if isinstance(fields, str):
			fields = json.loads(fields)

		page = int(page)
		page_size = int(page_size)

		start = (page - 1) * page_size

		total_count = len(
			frappe.get_list(
				doctype,
				filters=filters,
				or_filters=or_filters,
				limit_page_length=0,
				ignore_permissions=False,
			)
		)

		data = frappe.get_list(
			doctype,
			filters=filters,
			or_filters=or_filters,
			fields=fields or ["name"],
			order_by=order_by or "creation desc",
			start=start,
			page_length=page_size,
			ignore_permissions=False,
		)

		total_pages = (total_count + page_size - 1) // page_size if total_count > 0 else 1

		has_next = page < total_pages
		has_prev = page > 1

		if total_count == 0:
			return {
				"success": True,
				"data": [],
				"pagination": {
					"page": page,
					"page_size": page_size,
					"total_count": total_count,
					"total_pages": total_pages,
					"has_next": False,
					"has_prev": False,
					"start": 0,
					"end": 0,
				},
			}

		return {
			"success": True,
			"data": data,
			"pagination": {
				"page": page,
				"page_size": page_size,
				"total_count": total_count,
				"total_pages": total_pages,
				"has_next": has_next,
				"has_prev": has_prev,
				"start": start + 1 if data else 0,
				"end": start + len(data),
			},
		}

	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Paginate API Error")
		return {"success": False, "error": str(e)}
