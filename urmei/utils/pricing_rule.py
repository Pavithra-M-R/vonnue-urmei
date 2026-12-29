import frappe


def move_files_to_social_media_folder(doc, method):
	if not doc.custom_social_media_assets:
		return

	pricing_rule_name = doc.name

	for row in doc.custom_social_media_assets:
		if not row.social_media_accounts:
			continue

		folder_name = f"{pricing_rule_name}-{row.social_media_accounts}"

		folder = frappe.db.get_value(
			"File",
			{"file_name": folder_name},
			"name",
		)

		if not folder:
			folder_doc = frappe.get_doc(
				{
					"doctype": "File",
					"file_name": folder_name,
					"is_folder": 1,
					"folder": "Home",
				}
			)

			folder_doc.insert(ignore_permissions=True)
			folder = folder_doc.name

		file_fields = ["image_1", "image_2", "image_3", "asset_4"]

		for field in file_fields:
			file_url = row.get(field)

			if not file_url:
				continue

			file_doc_name = frappe.db.get_value(
				"File",
				{"file_url": file_url},
				"name",
			)

			if not file_doc_name:
				continue

			file_doc = frappe.get_doc("File", file_doc_name)

			file_doc.folder = folder
			file_doc.save(ignore_permissions=True)
