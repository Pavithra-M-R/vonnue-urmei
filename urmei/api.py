import frappe
from frappe.utils import add_days, flt, getdate, nowdate
import requests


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


@frappe.whitelist(allow_guest=True)  # nosemgrep: frappe-semgrep-rules.rules.security.guest-whitelisted-method
def get_items_from_pricing_rules(
	page: int = 1,
	pageSize: int = 10,
	search: str | None = None,
	sortBy: str | None = None,
	sortOrder: str = "asc",
	brand: str | None = None,
	category: str | None = None,
	minRating: float | None = None,
	maxRating: float | None = None,
	minCommission: float | None = None,
	maxCommission: float | None = None,
):
	page = int(page)
	pageSize = int(pageSize)

	minRating = flt(str(minRating).strip().rstrip(".")) if minRating else None
	maxRating = flt(str(maxRating).strip().rstrip(".")) if maxRating else None

	minCommission = flt(str(minCommission).strip().rstrip(".")) if minCommission else None
	maxCommission = flt(str(maxCommission).strip().rstrip(".")) if maxCommission else None

	data = []

	pricing_rules = frappe.get_all(
		"Pricing Rule",
		filters={"selling": 1, "disable": 0},
		fields=["name", "title", "custom_commission_type", "custom_commission_rate"],
	)

	for rule in pricing_rules:
		pricing_rule_doc = frappe.get_doc("Pricing Rule", rule.name)

		for row in pricing_rule_doc.items:
			item_doc = frappe.get_value(
				"Item",
				row.item_code,
				["item_code", "item_name", "image", "brand", "item_group"],
				as_dict=True,
			)

			if not item_doc:
				continue

			if search:
				search_text = str(search).strip().lower()

				item_name = str(item_doc.get("item_name") or "").strip().lower()

				item_code = str(item_doc.get("item_code") or "").strip().lower()

				if search_text not in item_name and search_text not in item_code:
					continue

			if brand:
				brand_list = [b.strip().lower() for b in brand.split(",") if b]

				item_brand = str(item_doc.get("brand") or "").strip().lower()

				if item_brand not in brand_list:
					continue

			if category:
				category_list = [c.strip().lower() for c in category.split(",") if c]

				item_group = str(item_doc.get("item_group") or "").strip().lower()

				if item_group not in category_list:
					continue

			item_price = frappe.get_all(
				"Item Price", filters={"item_code": row.item_code}, fields=["price_list_rate"], limit=1
			)

			price_list_rate = item_price[0].price_list_rate if item_price else 0

			commission = 0

			if rule.custom_commission_type == "Percentage":
				commission = flt((flt(price_list_rate) * flt(rule.custom_commission_rate)) / 100, 2)

			elif rule.custom_commission_type == "Amount":
				commission = flt(rule.custom_commission_rate, 2)

			if minCommission is not None and commission < minCommission:
				continue

			if maxCommission is not None and commission > maxCommission:
				continue

			ratings = frappe.get_all(
				"Ratings and Review", filters={"item": row.item_code, "docstatus": 1}, fields=["rating"]
			)

			avg_rating = 0

			if ratings:
				converted_ratings = []

				for r in ratings:
					actual_rating = flt(r.rating) * 5

					converted_ratings.append(actual_rating)

				avg_rating = flt(sum(converted_ratings) / len(converted_ratings), 1)

			if (minRating is not None or maxRating is not None) and avg_rating == 0:
				continue

			if minRating is not None and avg_rating < minRating:
				continue

			if maxRating is not None and avg_rating > maxRating:
				continue

			data.append(
				{
					"id": item_doc.get("item_code"),
					"title": item_doc.get("item_name"),
					"image": {"url": item_doc.get("image"), "alt": item_doc.get("item_name")},
					"brand": item_doc.get("brand"),
					# "category": item_doc.get("item_group"),
					"rating": avg_rating,
					"commission": commission,
					"campaign": {"id": pricing_rule_doc.name, "title": pricing_rule_doc.title},
				}
			)

	reverse = str(sortOrder).lower() == "desc"

	if sortBy == "commission":
		data = sorted(data, key=lambda x: x["commission"], reverse=reverse)

	elif sortBy == "rating":
		data = sorted(data, key=lambda x: x["rating"], reverse=reverse)

	elif sortBy == "title":
		data = sorted(data, key=lambda x: x["title"], reverse=reverse)

	totalItems = len(data)

	start = (page - 1) * pageSize
	end = start + pageSize

	paginated_data = data[start:end]

	totalPages = (totalItems // pageSize) + (1 if totalItems % pageSize else 0)

	return {
		"data": paginated_data,
		"hasNextPage": page < totalPages,
		"hasPrevPage": page > 1,
		"pageSize": pageSize,
		"page": page,
		"totalItems": totalItems,
		"totalPages": totalPages,
	}

@frappe.whitelist()
def update_tracking_status(shipment_name):
    """
    Fetches tracking status from mock carrier API and updates the Shipment record.
    """
    # 1. Get the Shipment doc
    shipment = frappe.get_doc("Shipment", shipment_name)

    if not shipment.awb_number:
        frappe.throw("AWB Number is not set on this Shipment.")

    # 2. Call the mock tracking API
    url = f"http://localhost:3001/tracking/{shipment.awb_number}"
    response = requests.get(url)

    if response.status_code != 200:
        frappe.throw(f"Failed to fetch tracking info. Status: {response.status_code}")

    data = response.json()

    # 3. Write the tracking status back onto the Shipment
    frappe.db.set_value("Shipment", shipment_name, "tracking_status", data.get("tracking_status"))
    frappe.db.commit()

    return data