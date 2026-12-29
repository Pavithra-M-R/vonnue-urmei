import frappe
from frappe import _
from frappe.utils import flt

from urmei.api.common import paginate


def get_item_images(item_code: str):
	try:
		files = frappe.get_all(
			"File",
			filters={
				"attached_to_doctype": "Item",
				"attached_to_name": item_code,
				"is_folder": 0,
			},
			fields=[
				"file_url",
				"file_name",
			],
			order_by="creation asc",
		)

		if not files:
			return []

		images = []

		for file in files:
			if file.file_url:
				images.append(
					{
						"url": file.file_url,
						"alt": file.file_name,
					}
				)

		return images

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"Get Item Images Error",
		)
		return []


def get_item_reviews_and_ratings(item_code: str):
	try:
		reviews = frappe.get_all(
			"Ratings and Review",
			filters={
				"item": item_code,
				"docstatus": 1,
			},
			fields=["rating", "review"],
		)

		rating_breakdown = {
			1: 0,
			2: 0,
			3: 0,
			4: 0,
			5: 0,
		}

		total_score = 0.0
		total_ratings = 0
		reviews_count = 0

		for review in reviews:
			# A "review" is any submitted doc with review text — counted
			# independently of whether a star rating was given.
			if (review.review or "").strip():
				reviews_count += 1

			# Frappe "Rating" fields store a 0-1 fraction; scale to a 0-5 score.
			# Rating is mandatory, so the score is always at least 0.5 star.
			score = flt(review.rating) * 5
			star = min(int(score + 0.5), 5)  # round half up to the nearest star

			rating_breakdown[star] += 1
			total_score += score
			total_ratings += 1

		average_rating = round(total_score / total_ratings, 1) if total_ratings else 0

		return {
			"average_rating": average_rating,
			"total_ratings": total_ratings,
			"reviews_count": reviews_count,
			"rating_breakdown": {
				"5": rating_breakdown[5],
				"4": rating_breakdown[4],
				"3": rating_breakdown[3],
				"2": rating_breakdown[2],
				"1": rating_breakdown[1],
			},
		}

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"Get Item Reviews And Ratings Error",
		)

		return {
			"average_rating": 0,
			"total_ratings": 0,
			"reviews_count": 0,
			"rating_breakdown": {
				"5": 0,
				"4": 0,
				"3": 0,
				"2": 0,
				"1": 0,
			},
		}


@frappe.whitelist()
def get_product_details(product_id: str, campaign_id: str):
	if not campaign_id:
		frappe.throw(_("Campaign ID is required"))

	if not product_id:
		frappe.throw(_("Product ID is required"))

	try:
		campaign = frappe.get_doc("Pricing Rule", campaign_id)

		item = frappe.get_doc("Item", product_id)

		images = get_item_images(item.name)

		if item.image and not any(img["url"] == item.image for img in images):
			images.insert(
				0,
				{
					"url": item.image,
					"alt": item.item_name,
				},
			)

		review_data = get_item_reviews_and_ratings(item.name)

		return {
			"success": True,
			"id": item.name,
			"title": item.item_name,
			"brand": item.brand,
			"category": item.item_group,
			"description": item.description,
			"ingredients": item.custom_ingredients,
			"commission": campaign.custom_commission_rate,
			"price": item.standard_rate,
			"images": images,
			"ratings": {
				"average_rating": review_data["average_rating"],
				"total_ratings": review_data["total_ratings"],
				"rating_breakdown": review_data["rating_breakdown"],
			},
			"reviews_count": review_data["reviews_count"],
		}

	except frappe.DoesNotExistError:
		return {
			"success": False,
			"message": _("Product or campaign not found"),
		}

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"Get Product Details Error",
		)

		return {
			"success": False,
			"message": _("Failed to fetch product details"),
		}


@frappe.whitelist()
def get_product_reviews(product_id: str, page: int | str = 1, page_size: int | str = 10):
	if not product_id:
		frappe.throw(_("Product ID is required"))

	try:
		response = paginate(
			doctype="Ratings and Review",
			filters=[
				["item", "=", product_id],
				["docstatus", "=", 1],
				["review", "!=", ""],
				["review", "is", "set"],
			],
			fields=[
				"name",
				"customer",
				"rating",
				"review",
				"creation",
			],
			order_by="creation desc",
			page=page,
			page_size=page_size,
		)

		if not response.get("success"):
			return response

		review_rows = response.get("data", [])

		customer_names = {row.get("customer") for row in review_rows if row.get("customer")}
		customer_map = {}
		if customer_names:
			customer_map = {
				customer.name: customer
				for customer in frappe.get_all(
					"Customer",
					filters={"name": ["in", list(customer_names)]},
					fields=["name", "customer_name", "image"],
				)
			}

		reviews = []

		for review in review_rows:
			customer = customer_map.get(review.get("customer"))

			reviews.append(
				{
					"id": review.get("name"),
					"user": (customer.customer_name if customer else review.get("customer")),
					"user_image": (customer.image if customer else None),
					"rating": round(
						flt(review.get("rating")) * 5,
						1,
					),
					"review": review.get("review"),
					"date": review.get("creation"),
				}
			)

		return {
			"success": True,
			"reviews": reviews,
			"pagination": response.get("pagination"),
		}

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"Get Product Reviews Error",
		)

		return {
			"success": False,
			"reviews": [],
			"pagination": {},
		}
