import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, today

DATE_RANGE_OFFSETS = {"7d": 6, "14d": 13, "30d": 29, "90d": 89, "6m": 180, "1y": 364}


def _resolve_date_range(date_range: str | None) -> tuple[object | None, object]:
	"""Return (from_date, to_date) for a named range. from_date is None when no range is given."""
	to_date = getdate(today())

	if not date_range:
		return None, to_date

	if date_range not in DATE_RANGE_OFFSETS:
		frappe.throw(_("Invalid date range"))

	return add_days(to_date, -DATE_RANGE_OFFSETS[date_range]), to_date


def _resolve_influencer() -> str:
	influencer = frappe.db.get_value("Influencer", {"email": frappe.session.user}, "name")

	# A name returned by the DB lookup already proves the row exists, so no extra exists() check.
	if not influencer:
		frappe.throw(_("Influencer does not exist"), frappe.DoesNotExistError)

	return influencer


@frappe.whitelist()
def get_live_activities(date_range: str | None = None) -> dict:
	influencer = _resolve_influencer()
	from_date, to_date = _resolve_date_range(date_range)

	# Single fetch of every campaign for this influencer; the date-ranged and "active"
	# subsets are derived in Python instead of issuing separate queries per subset.
	campaigns = frappe.get_all(
		"Social Media Campaign",
		filters={"influencer": influencer},
		fields=["name", "earned_commission", "workflow_state", "valid_till", "creation"],
	)

	ranged = [c for c in campaigns if from_date is None or from_date <= getdate(c.creation) <= to_date]

	total_earnings = sum(c.earned_commission or 0 for c in ranged)
	total_commission = sum(
		c.earned_commission or 0
		for c in ranged
		if c.workflow_state == "Approved" and c.valid_till and getdate(c.valid_till) >= to_date
	)

	result = {
		"total_campaigns": len(ranged),
		"total_sales": 0,
		"total_commission": total_commission,
		"total_earnings": total_earnings,
		"from_date": str(from_date) if from_date else None,
		"to_date": str(to_date),
	}

	campaign_names = [c.name for c in campaigns]
	if not campaign_names:
		return result

	quotation_ids = list(
		set(
			frappe.get_all(
				"SMC Quotation Table",
				filters={"parent": ["in", campaign_names], "quotation": ["is", "set"]},
				pluck="quotation",
			)
		)
	)
	if not quotation_ids:
		return result

	quotation_filters = {"name": ["in", quotation_ids]}
	if from_date:
		quotation_filters["transaction_date"] = ["between", [from_date, to_date]]

	# Quotation names are unique, so the matching-row count is the count of unique sales.
	result["total_sales"] = frappe.db.count("Quotation", quotation_filters)

	return result


@frappe.whitelist()
def get_recent_activities(
	date_range: str | None = None,
	page: int | str = 1,
	page_size: int | str = 20,
) -> dict:
	"""Chronological activity feed for the logged-in influencer.

	Merges event sources, each filtered by its own timestamp:
	  - "Campaign Created"  -> Social Media Campaign.creation
	  - "Campaign Stopped"  -> Social Media Campaign.valid_till (set when the Stop
	                           workflow action moves the campaign to "Inactive")
	  - "Commission Earned" -> SMC Quotation Table row.creation
	"""
	influencer = _resolve_influencer()
	page = cint(page) or 1
	page_size = cint(page_size) or 20
	from_date, to_date = _resolve_date_range(date_range)

	# All campaigns for the influencer: names link the commission rows, and the in-range
	# subsets produce the "Campaign Created" / "Campaign Stopped" events.
	campaigns = frappe.get_all(
		"Social Media Campaign",
		filters={"influencer": influencer},
		fields=["name", "campaign_name", "creation", "workflow_state", "valid_till"],
	)

	activities = [
		{
			"type": "campaign_created",
			"title": "Campaign Created",
			"amount": None,
			"product": c.campaign_name,
			"timestamp": str(c.creation),
		}
		for c in campaigns
		if from_date is None or from_date <= getdate(c.creation) <= to_date
	]

	# "Inactive" is reachable only via the Stop action, so it marks a manually stopped campaign.
	activities += [
		{
			"type": "campaign_stopped",
			"title": "Campaign Stopped",
			"amount": None,
			"product": c.campaign_name,
			"timestamp": str(c.valid_till),
		}
		for c in campaigns
		if c.workflow_state == "Inactive"
		and c.valid_till
		and (from_date is None or from_date <= getdate(c.valid_till) <= to_date)
	]

	campaign_names = [c.name for c in campaigns]
	if campaign_names:
		commission_filters = {"parent": ["in", campaign_names]}
		if from_date:
			commission_filters["creation"] = ["between", [f"{from_date} 00:00:00", f"{to_date} 23:59:59"]]

		commission_rows = frappe.get_all(
			"SMC Quotation Table",
			filters=commission_filters,
			fields=["commission", "quotation_item", "creation"],
		)

		activities += [
			{
				"type": "commission_earned",
				"title": "Commission Earned",
				"amount": r.commission or 0,
				"product": r.quotation_item,
				"timestamp": str(r.creation),
			}
			for r in commission_rows
		]

	# Newest first. ISO-formatted timestamps sort correctly as strings.
	activities.sort(key=lambda a: a["timestamp"], reverse=True)

	total_items = len(activities)
	start = (page - 1) * page_size
	total_pages = (total_items + page_size - 1) // page_size

	return {
		"data": activities[start : start + page_size],
		"page": page,
		"page_size": page_size,
		"total_items": total_items,
		"has_next": page < total_pages,
		"has_prev": page > 1,
		"from_date": str(from_date) if from_date else None,
		"to_date": str(to_date),
	}
