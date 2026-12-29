import frappe
from frappe.utils import flt


@frappe.whitelist()
def get_campaign_products(
	page: int = 1,
	page_size: int = 10,
	search: str | None = None,
	sort_by: str | None = None,
	sort_order: str = "asc",
	brand: str | None = None,
	category: str | None = None,
	min_rating: float | None = None,
	max_rating: float | None = None,
	min_commission: float | None = None,
	max_commission: float | None = None,
):
	page = int(page)
	page_size = int(page_size)

	min_rating = flt(str(min_rating).strip().rstrip(".")) if min_rating else None
	max_rating = flt(str(max_rating).strip().rstrip(".")) if max_rating else None

	min_commission = flt(str(min_commission).strip().rstrip(".")) if min_commission else None
	max_commission = flt(str(max_commission).strip().rstrip(".")) if max_commission else None

	data = []

	pricing_rules = frappe.get_all(
		"Pricing Rule",
		filters={
			"selling": 1,
			"disable": 0,
		},
		fields=[
			"name",
			"title",
			"custom_commission_type",
			"custom_commission_rate",
		],
	)

	for rule in pricing_rules:
		pricing_rule_doc = frappe.get_doc("Pricing Rule", rule.name)

		for row in pricing_rule_doc.items:
			item_doc = frappe.get_value(
				"Item",
				row.item_code,
				[
					"item_code",
					"item_name",
					"image",
					"brand",
					"item_group",
				],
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

			commission = rule.custom_commission_rate

			if min_commission is not None and commission < min_commission:
				continue

			if max_commission is not None and commission > max_commission:
				continue

			ratings = frappe.get_all(
				"Ratings and Review",
				filters={
					"item": row.item_code,
					"docstatus": 1,
				},
				fields=["rating"],
			)

			avg_rating = 0

			if ratings:
				converted_ratings = []

				for r in ratings:
					actual_rating = flt(r.rating) * 5
					converted_ratings.append(actual_rating)

				avg_rating = flt(
					sum(converted_ratings) / len(converted_ratings),
					1,
				)

			if (min_rating is not None or max_rating is not None) and avg_rating == 0:
				continue

			if min_rating is not None and avg_rating < min_rating:
				continue

			if max_rating is not None and avg_rating > max_rating:
				continue

			data.append(
				{
					"id": item_doc.get("item_code"),
					"title": item_doc.get("item_name"),
					"image": {
						"url": item_doc.get("image"),
						"alt": item_doc.get("item_name"),
					},
					"brand": item_doc.get("brand"),
					"category": item_doc.get("item_group"),
					"rating": avg_rating,
					"commission": commission,
					"campaign": {
						"id": pricing_rule_doc.name,
						"title": pricing_rule_doc.title,
					},
				}
			)

	reverse = str(sort_order).lower() == "desc"

	if sort_by == "commission":
		data = sorted(
			data,
			key=lambda x: x["commission"],
			reverse=reverse,
		)

	elif sort_by == "rating":
		data = sorted(
			data,
			key=lambda x: x["rating"],
			reverse=reverse,
		)

	elif sort_by == "title":
		data = sorted(
			data,
			key=lambda x: x["title"],
			reverse=reverse,
		)

	total_items = len(data)

	start = (page - 1) * page_size
	end = start + page_size

	paginated_data = data[start:end]

	total_pages = (total_items // page_size) + (1 if total_items % page_size else 0)

	return {
		"data": paginated_data,
		"has_next": page < total_pages,
		"has_prev": page > 1,
		"page_size": page_size,
		"page": page,
		"total_items": total_items,
		"total_pages": total_pages,
	}
