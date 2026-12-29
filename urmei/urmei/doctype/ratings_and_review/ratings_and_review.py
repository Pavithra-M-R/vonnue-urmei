import frappe
from frappe import _
from frappe.model.document import Document


class RatingsandReview(Document):
	pass


def validate(doc, method=None):
	if not doc.customer or not doc.item:
		return

	existing = frappe.db.get_value(
		"Ratings and Review",
		{
			"customer": doc.customer,
			"item": doc.item,
			"name": ("!=", doc.name),
		},
		"name",
	)

	if existing:
		frappe.throw(_("This customer has already submitted a review for this item."))


def update_item_rating(doc, method=None):
	item_codes = []

	if doc.item:
		item_codes.append(doc.item)

	if not doc.is_new():
		old_item = frappe.db.get_value("Ratings and Review", doc.name, "item")
		if old_item and old_item != doc.item:
			item_codes.append(old_item)

	for item_code in set(item_codes):
		filters = {"item": item_code}

		if method == "on_trash":
			filters["name"] = ("!=", doc.name)

		reviews = frappe.get_all("Ratings and Review", filters=filters, fields=["rating"])

		review_count = len(reviews)

		if review_count:
			avg_rating = round(sum(r.rating for r in reviews) / review_count, 2)
			rating_percentage = round(avg_rating * 100, 2)
		else:
			avg_rating = 0
			rating_percentage = 0

		frappe.db.set_value(
			"Item",
			item_code,
			{
				"custom_rating": avg_rating,
				"custom_rating_percentage": rating_percentage,
				"custom_review_count": review_count,
			},
			update_modified=False,
		)


KEYWORD_CATEGORIES = {
	"fit": [
		"fit",
		"fitting",
		"size",
		"tight",
		"loose",
		"small",
		"large",
		"big",
		"perfect fit",
		"true to size",
		"runs small",
		"runs large",
		"snug",
		"baggy",
		"narrow",
		"wide",
		"short",
		"long",
	],
	"quality": [
		"quality",
		"durable",
		"sturdy",
		"build",
		"good",
		"bad",
		"poor",
		"excellent",
		"amazing",
		"terrible",
		"worst",
		"best",
		"low quality",
		"high quality",
		"well made",
		"cheap quality",
		"premium",
		"solid",
		"flimsy",
		"weak",
		"strong",
		"nice",
		"awful",
		"horrible",
		"superb",
	],
	"fabric quality": [
		"fabric",
		"cloth",
		"texture",
		"soft",
		"rough",
		"smooth",
		"material",
		"cotton",
		"polyester",
		"linen",
		"silky",
		"scratchy",
		"comfortable",
		"itchy",
		"breathable",
		"thick",
		"thin",
		"lightweight",
		"heavy",
	],
	"style": [
		"style",
		"look",
		"design",
		"color",
		"stylish",
		"colour",
		"appearance",
		"beautiful",
		"ugly",
		"attractive",
		"elegant",
		"modern",
		"classic",
		"trendy",
		"fashionable",
		"plain",
		"fancy",
		"cute",
		"cool",
		"nice looking",
	],
	"value for money": [
		"value",
		"worth",
		"price",
		"cheap",
		"expensive",
		"affordable",
		"overpriced",
		"reasonable",
		"budget",
		"cost",
		"money",
		"costly",
		"good deal",
		"bad deal",
		"pricey",
		"economical",
		"low price",
		"high price",
		"not worth",
		"worth it",
		"waste of money",
	],
	"battery life": [
		"battery",
		"charge",
		"charging",
		"battery life",
		"long battery",
		"short battery",
		"drains fast",
		"lasts long",
		"backup",
		"power",
		"low battery",
		"good battery",
		"bad battery",
		"dies fast",
	],
	"performance": [
		"performance",
		"fast",
		"slow",
		"speed",
		"efficient",
		"powerful",
		"weak",
		"lag",
		"smooth",
		"responsive",
		"works well",
		"not working",
		"excellent performance",
		"poor performance",
		"high performance",
		"low performance",
		"good performance",
		"bad performance",
		"hangs",
	],
	"delivery": [
		"delivery",
		"shipping",
		"packed",
		"dispatch",
		"arrived",
		"packaging",
		"late delivery",
		"fast delivery",
		"quick delivery",
		"slow delivery",
		"damaged",
		"on time",
		"delayed",
		"early",
		"courier",
		"tracking",
		"well packed",
		"poorly packed",
		"broken",
		"safe delivery",
	],
	"durability": [
		"durable",
		"durability",
		"long lasting",
		"lasts",
		"broke",
		"broken",
		"wear and tear",
		"faded",
		"worn out",
		"still working",
		"good condition",
		"damaged after",
		"falls apart",
		"holds up",
		"lasted",
	],
	"customer service": [
		"service",
		"support",
		"customer care",
		"helpful",
		"rude",
		"response",
		"refund",
		"return",
		"exchange",
		"complaint",
		"resolved",
		"ignored",
		"quick response",
		"no response",
		"friendly",
		"unhelpful",
	],
}


def update_item_review_summary(doc, method=None):
	item_code = doc.item
	if not item_code:
		return

	filters = {"item": item_code}
	if method == "on_trash":
		filters["name"] = ("!=", doc.name)

	all_reviews = frappe.get_all("Ratings and Review", filters=filters, fields=["rating", "review"])

	# { "battery life": {"positive": 2, "negative": 1} }
	summary_dict = {}

	for review in all_reviews:
		review_text = (review.review or "").lower().strip()
		is_positive = (review.rating or 0) >= 0.6

		for category, keywords in KEYWORD_CATEGORIES.items():
			for kw in keywords:
				if kw.lower() in review_text:
					if category not in summary_dict:
						summary_dict[category] = {"positive": 0, "negative": 0}
					if is_positive:
						summary_dict[category]["positive"] += 1
					else:
						summary_dict[category]["negative"] += 1
					break  # count category only once per review

	item = frappe.get_doc("Item", item_code)
	item.custom_review_summary = []
	for category, data in sorted(
		summary_dict.items(), key=lambda x: x[1]["positive"] + x[1]["negative"], reverse=True
	):
		item.append(
			"custom_review_summary",
			{
				"keyword": category.title(),
				"positive_count": data["positive"],
				"negative_count": data["negative"],
				"total_count": data["positive"] + data["negative"],
			},
		)

	item.flags.ignore_permissions = True
	item.flags.ignore_version = True
	item.save()
