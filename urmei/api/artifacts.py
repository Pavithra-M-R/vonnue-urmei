import os
import tempfile
import zipfile

import frappe
from frappe import _
from frappe.utils.file_manager import get_file_path


@frappe.whitelist()
def download_campaign_assets_zip(smc_name: str):
	if not smc_name:
		frappe.throw(_("smc_name is required"))

	smc_doc = frappe.get_doc("Social Media Campaign", smc_name)

	campaign_template = smc_doc.pricing_rule

	if not campaign_template:
		frappe.throw(_("campaign_template is required"))

	campaign_template_doc = frappe.get_doc("Pricing Rule", campaign_template)

	asset_fields = [
		"custom_image_1",
		"custom_image_2",
		"custom_image_3",
		"custom_attach_video_1",
		"custom_attach_video_2",
	]

	files_to_zip = []

	for fieldname in asset_fields:
		file_url = campaign_template_doc.get(fieldname)

		if not file_url:
			continue

		try:
			file_doc = frappe.get_doc(
				"File",
				{"file_url": file_url},
			)

			file_path = get_file_path(file_doc.file_name)

			if os.path.exists(file_path):
				files_to_zip.append(
					{
						"path": file_path,
						"name": file_doc.file_name,
					}
				)

		except Exception:
			continue

	if not files_to_zip:
		frappe.throw(_("No assets found"))

	zip_filename = f"{campaign_template}_assets.zip"

	zip_path = os.path.join(tempfile.gettempdir(), zip_filename)

	with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
		for file_data in files_to_zip:
			zipf.write(file_data["path"], arcname=file_data["name"])

	with open(zip_path, "rb") as f:  # nosemgrep
		frappe.local.response.filecontent = f.read()

	frappe.local.response.filename = zip_filename
	frappe.local.response.type = "binary"


@frappe.whitelist(methods=["PUT"])
def update_campaign_status(smc_name: str):
	if not smc_name:
		frappe.throw(_("smc_name is required"))

	try:
		smc_doc = frappe.get_doc("Social Media Campaign", smc_name)
		smc_doc.custom_campaign_status = "Artifacts pending"
		smc_doc.save()

		return {
			"success": True,
			"message": _("Campaign status updated successfully"),
		}

	except Exception:
		frappe.log_error(
			frappe.get_traceback(),
			"Update Campaign Status Error",
		)

		return {
			"success": False,
			"message": _("Failed to update campaign status"),
		}
