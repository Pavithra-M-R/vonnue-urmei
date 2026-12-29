import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, get_url, getdate, nowdate


class SocialMediaCampaign(Document):
	def before_save(self):
		self.custom_referral_link = f"/api/resource/Social Media Campaign/{self.name}"


@frappe.whitelist()
def create_quotation_from_campaigns(camp_name: str, qty: float) -> dict:
	campaign = frappe.get_doc("Social Media Campaign", camp_name)

	if campaign.workflow_state == "Inactive":
		frappe.throw(_("Cannot create Quotation for an Inactive Campaign"))

	user = frappe.session.user

	customer_link = frappe.db.get_value(
		"Customer",
		filters={
			"name": frappe.db.get_value("Portal User", {"user": user, "parenttype": "Customer"}, "parent")
		},
		fieldname=["name", "customer_name"],
		as_dict=True,
	)
	quotation = None
	created = False

	if customer_link:
		existing_quotation = frappe.db.sql(
			"""
            SELECT name
            FROM `tabQuotation`
            WHERE quotation_to = 'Customer'
              AND party_name = %s
              AND status = 'Draft'
            ORDER BY modified DESC
            LIMIT 1
        """,
			(customer_link["name"],),
			as_dict=True,
		)

		if existing_quotation:
			quotation = frappe.get_doc("Quotation", existing_quotation[0].name)
		else:
			quotation = frappe.new_doc("Quotation")
			quotation.quotation_to = "Customer"
			quotation.party_name = customer_link["name"]
			quotation.customer_name = customer_link["customer_name"]
			created = True
	else:
		quotation = frappe.new_doc("Quotation")
		quotation.quotation_to = "Customer"
		created = True

	if not (frappe.db.exists("DocType", "Pricing Rule") and campaign.pricing_rule):
		return {"created": False, "message": "No Pricing Rule linked to Campaign"}

	pricing_rule = frappe.get_doc("Pricing Rule", campaign.pricing_rule)
	quotation.company = pricing_rule.company
	quotation.currency = pricing_rule.currency
	# If quotation is existing, ensure selling_price_list is set
	# if not quotation.selling_price_list:
	# if pricing_rule.for_price_list:
	# quotation.selling_price_list = pricing_rule.for_price_list
	# else:
	# quotation.selling_price_list = (
	# frappe.get_value("Company", pricing_rule.company, "default_price_list") or "Standard Selling"
	# )
	for pr_item in pricing_rule.items:
		existing_row = None
		for row in quotation.items:
			if row.custom_social_media_campaign == camp_name and row.item_code == pr_item.item_code:
				existing_row = row
				break

		if existing_row:
			existing_row.qty += qty
		else:
			quotation.append(
				"items",
				{
					"item_code": pr_item.item_code,
					"qty": qty,
					"uom": pr_item.uom,
					"custom_social_media_campaign": camp_name,
					"custom_commission_type": pricing_rule.custom_commission_type,
					"custom_commission_rate": pricing_rule.custom_commission_rate,
					"custom_total_commission": pricing_rule.custom_total_commission,
				},
			)

	if quotation.is_new():
		quotation.insert(ignore_permissions=True)
	else:
		quotation.save(ignore_permissions=True)

	return {"created": created, "name": quotation.name}


@frappe.whitelist()
def get_expected_commission(campaign: str):
	result = frappe.db.sql(
		"""
        SELECT SUM(
                CASE
                    WHEN IFNULL(qi.custom_total_commission, 0) > 0
                        THEN qi.custom_total_commission
                    WHEN IFNULL(q.custom_total_commission, 0) > 0
                        THEN q.custom_total_commission
                    ELSE 0
                END
            ) AS total_expected_commission

        FROM `tabQuotation` q
        JOIN `tabQuotation Item` qi
            ON qi.parent = q.name
        WHERE
            q.status = 'Ordered'
            AND qi.custom_social_media_campaign = %s """,
		(campaign,),
		as_dict=True,
	)
	return result[0].get("total_expected_commission") or 0


@frappe.whitelist()
def get_quotation_items_for_campaign(smc_name: str):
	if not smc_name:
		return []

	records = frappe.db.sql(
		"""
        SELECT
            qi.parent,
            qi.item_code,
            qi.custom_total_commission as item_total_commission,
            q.custom_total_commission as parent_total_commission,
            qi.custom_social_media_campaign,
            q.status
        FROM `tabQuotation Item` qi
        JOIN `tabQuotation` q ON q.name = qi.parent
        WHERE qi.custom_social_media_campaign = %s LIMIT 1000
    """,
		smc_name,
		as_dict=True,
	)

	return records
