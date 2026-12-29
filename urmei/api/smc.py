import json
from dataclasses import asdict
from datetime import date

import frappe
from frappe import _
from frappe.model.workflow import apply_workflow

from urmei.api.common import paginate
from urmei.dto import CreateSMCReqDto, UpdateSMCReqDto


@frappe.whitelist()
def create_social_media_campaign(data: CreateSMCReqDto):
	if not data:
		frappe.throw(_("Data is required"))

	# `data` may arrive in three shapes depending on caller / Frappe version:
	#   - str: multipart form-data field with a JSON-encoded value
	#   - dict: raw JSON body before typing coercion
	#   - CreateSMCReqDto: already coerced
	if isinstance(data, str):
		data = json.loads(data)

	if isinstance(data, dict):
		data = CreateSMCReqDto(**data)

	try:
		campaign_template = frappe.get_doc("Pricing Rule", data.campaign_id)

		influencer_id = frappe.db.get_value("Influencer", {"email": data.influencer_email}, "name")

		if not influencer_id:
			frappe.throw(_("Influencer not found"))

		smc_doc = frappe.get_doc(
			{
				"doctype": "Social Media Campaign",
				"campaign_name": data.title,
				"influencer": influencer_id,
				"pricing_rule": data.campaign_id,
				"custom_description": data.description,
				"hashtag": data.hashtag,
				"valid_from": campaign_template.valid_from,
				"valid_till": campaign_template.valid_upto,
				"custom_campaign_status": "Draft",
			}
		)

		smc_doc.insert()

		files = frappe.request.files.getlist("file")

		video_urls = []
		image_urls = []

		for uploaded_file in files:
			file_doc = frappe.get_doc(
				{
					"doctype": "File",
					"file_name": uploaded_file.filename,
					"content": uploaded_file.read(),
					"is_private": 1,
					"attached_to_doctype": "Social Media Campaign",
					"attached_to_name": smc_doc.name,
				}
			)

			file_doc.insert()

			if uploaded_file.filename.lower().endswith((".mp4", ".mov", ".avi")):
				video_urls.append(file_doc.file_url)

			else:
				image_urls.append(file_doc.file_url)

		smc_doc.video = video_urls[0] if video_urls else ""

		smc_doc.image_1 = image_urls[0] if len(image_urls) > 0 else ""

		smc_doc.image_2 = image_urls[1] if len(image_urls) > 1 else ""

		smc_doc.image_3 = image_urls[2] if len(image_urls) > 2 else ""

		smc_doc.save()

		return {
			"success": True,
			"message": "Campaign created successfully",
			"data": {
				"name": smc_doc.name,
				"video": smc_doc.video,
				"image_1": smc_doc.image_1,
				"image_2": smc_doc.image_2,
				"image_3": smc_doc.image_3,
				"campaign_status": smc_doc.custom_campaign_status,
			},
		}

	except frappe.DoesNotExistError:
		frappe.throw(_("Campaign Template not found"))

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"Create Social Media Campaign Failed",
		)

		raise


@frappe.whitelist()
def update_social_media_campaign(data: UpdateSMCReqDto):
	user = frappe.session.user

	if user == "Guest":
		return {
			"success": False,
			"message": "Authentication required",
		}

	if isinstance(data, str):
		data = frappe.parse_json(data)

	if isinstance(data, UpdateSMCReqDto):
		data = asdict(data)

	smc_name = data.get("smc_name")

	if not smc_name:
		return {
			"success": False,
			"message": "Social Media Campaign name is required",
		}

	try:
		smc_doc = frappe.get_doc("Social Media Campaign", smc_name)

		campaign_id = smc_doc.pricing_rule

		campaign_template = frappe.get_doc("Pricing Rule", campaign_id)

		influencer_id = frappe.db.get_value("Influencer", {"email": data.get("influencer_email")}, "name")

		if not influencer_id:
			return {
				"success": False,
				"message": "Influencer not found",
			}

		smc_doc.campaign_name = data.get("title")
		smc_doc.influencer = influencer_id
		smc_doc.pricing_rule = campaign_id
		smc_doc.custom_description = data.get("description")
		smc_doc.hashtag = data.get("hashtag")
		smc_doc.valid_from = campaign_template.valid_from
		smc_doc.valid_till = campaign_template.valid_upto
		smc_doc.custom_campaign_status = "Artifacts uploaded"
		images = data.get("images", [])
		videos = data.get("videos", [])

		smc_doc.video = videos[0] if videos else ""

		smc_doc.image_1 = images[0] if len(images) > 0 else ""
		smc_doc.image_2 = images[1] if len(images) > 1 else ""
		smc_doc.image_3 = images[2] if len(images) > 2 else ""

		smc_doc.save()

		return {
			"success": True,
			"message": "Campaign updated successfully",
			"data": {
				"name": smc_doc.name,
				"video": smc_doc.video,
				"image_1": smc_doc.image_1,
				"image_2": smc_doc.image_2,
				"image_3": smc_doc.image_3,
				"campaign_status": smc_doc.custom_campaign_status,
			},
		}

	except frappe.DoesNotExistError as e:
		return {
			"success": False,
			"message": str(e),
		}

	except frappe.PermissionError as e:
		return {
			"success": False,
			"message": str(e),
		}

	except Exception as e:
		frappe.log_error(
			frappe.get_traceback(),
			"Update Social Media Campaign Failed",
		)

		return {
			"success": False,
			"message": str(e),
		}


@frappe.whitelist()
def get_campaigns(
	filters: dict | list | str | None = None,
	or_filters: dict | list | str | None = None,
	order_by: str | None = None,
	page: int | str = 1,
	page_size: int | str = 20,
) -> dict:
	result = paginate(
		doctype="Social Media Campaign",
		filters=filters,
		or_filters=or_filters,
		fields=[
			"name",
			"campaign_name",
			"pricing_rule",
			"earned_commission",
			"valid_from",
			"image_1",
			"image_2",
			"image_3",
			"custom_campaign_status",
			"workflow_state",
		],
		order_by=order_by,
		page=page,
		page_size=page_size,
	)

	if not result.get("success"):
		return result

	pricing_rules = {row["pricing_rule"] for row in result["data"] if row.get("pricing_rule")}
	brand_by_rule = {}
	if pricing_rules:
		brand_by_rule = {
			row["name"]: row.get("custom_brand")
			for row in frappe.get_all(
				"Pricing Rule",
				filters={"name": ["in", list(pricing_rules)]},
				fields=["name", "custom_brand"],
			)
		}

	result["data"] = [
		{
			"id": row["name"],
			"clicks": 0,
			"sales": 0,
			"campaign_name": row.get("campaign_name"),
			"brand": brand_by_rule.get(row.get("pricing_rule")),
			"commission": row.get("earned_commission"),
			"campaign_status": row.get("custom_campaign_status"),
			"status": row.get("workflow_state"),
			"image": [img for img in (row.get("image_1"), row.get("image_2"), row.get("image_3")) if img],
		}
		for row in result["data"]
	]

	return result


@frappe.whitelist()
def stop_smc(name: str) -> dict[str, bool | str]:
	try:
		doc = frappe.get_doc("Social Media Campaign", name)
		doc.valid_till = date.today()
		doc.save()
		doc = apply_workflow(doc, "Stop")

		return {"success": True, "message": "Campaigns stopped successfully"}

	except frappe.DoesNotExistError:
		return {
			"success": False,
			"message": "Campaign not found",
		}

	except Exception:
		frappe.log_error(frappe.get_traceback(), "Stop Campaign Failed")

		return {
			"success": False,
			"message": "Failed to stop Campaign",
		}
