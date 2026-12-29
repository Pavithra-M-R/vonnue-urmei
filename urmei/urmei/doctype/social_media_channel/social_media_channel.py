# Copyright (c) 2026, Vonnue and contributors
# For license information, please see license.txt
import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_field
from frappe.model.document import Document


class SocialMediaChannel(Document):
	pass


@frappe.whitelist()
def create_social_media_field(doctype: str, label: str) -> dict:
	"""
	Create social media fields (platform + followers)
	in all doctypes that contain `social_media_channel_section`
	"""
	try:
		label = label.strip()
		fieldname = frappe.scrub(label)

		followers_field = f"{fieldname}_followers"
		col_break = f"{fieldname}_cb"
		sec_break = f"{fieldname}_sb"

		created = False

		# Find all doctypes containing social_media_channel_section
		doctypes = frappe.db.sql(
			"""
            SELECT DISTINCT parent
            FROM tabDocField
            WHERE fieldname = 'social_media_channel_section'
              AND fieldtype = 'Section Break'
        """,
			as_dict=True,
		)

		all_doctypes = set([doctype] + [d.parent for d in doctypes])

		for dt in all_doctypes:
			insert_after = (
				"social_media_channel_section"
				if frappe.db.exists("DocField", {"parent": dt, "fieldname": "social_media_channel_section"})
				else None
			)

			# Social media field
			if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": fieldname}):
				create_custom_field(
					dt,
					{
						"label": label,
						"fieldname": fieldname,
						"fieldtype": "Data",
						"insert_after": insert_after,
					},
				)
				created = True

			# Column break
			if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": col_break}):
				create_custom_field(
					dt,
					{
						"fieldname": col_break,
						"fieldtype": "Column Break",
						"insert_after": fieldname,
					},
				)
				created = True

			# Followers field
			if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": followers_field}):
				create_custom_field(
					dt,
					{
						"label": "No. of Followers",
						"fieldname": followers_field,
						"fieldtype": "Data",
						"insert_after": col_break,
						"description": "Examples: 23.3M, 22.1K, 980K",
					},
				)
				created = True

			# Section break after each platform
			if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": sec_break}):
				create_custom_field(
					dt,
					{
						"fieldname": sec_break,
						"fieldtype": "Section Break",
						"insert_after": followers_field,
					},
				)
				created = True

		frappe.clear_cache()

		if created:
			return {
				"status": "created",
				"message": _("Social media field added successfully"),
				"reload": True,
			}

		return {"status": "skipped", "message": _("Social media field already exists"), "reload": False}

	except Exception:
		frappe.log_error(frappe.get_traceback(), "Social Media Bucket Field Creation Failed")
		frappe.throw(_("Failed to create social media fields. Please check the Error Log."))


def create_fields_for_doctype(dt, label):
	"""
	Create social media platform + followers fields with column & section breaks
	in the given doctype, aligned after last existing social media section.
	"""
	try:
		label = label.strip()
		fieldname = frappe.scrub(label)

		followers_field = f"{fieldname}_followers"
		col_break = f"{fieldname}_cb"
		sec_break = f"{fieldname}_sb"

		# Find last section break (custom or standard)
		last_section = frappe.db.sql(
			"""
            SELECT fieldname
            FROM `tabDocField`
            WHERE parent=%s AND fieldtype='Section Break'
            ORDER BY idx DESC
            LIMIT 1
            """,
			(dt,),
			as_list=True,
		)

		last_custom_section = frappe.db.sql(
			"""
            SELECT fieldname
            FROM `tabCustom Field`
            WHERE dt=%s AND fieldtype='Section Break'
            ORDER BY idx DESC
            LIMIT 1
            """,
			(dt,),
			as_list=True,
		)

		if last_custom_section:
			insert_after = last_custom_section[0][0]
		elif last_section:
			insert_after = last_section[0][0]
		else:
			# If no section exists, insert after last field in DocType
			last_field = frappe.db.sql(
				"""
                SELECT fieldname
                FROM `tabDocField`
                WHERE parent=%s
                ORDER BY idx DESC
                LIMIT 1
                """,
				(dt,),
				as_list=True,
			)
			last_custom_field = frappe.db.sql(
				"""
                SELECT fieldname
                FROM `tabCustom Field`
                WHERE dt=%s
                ORDER BY idx DESC
                LIMIT 1
                """,
				(dt,),
				as_list=True,
			)

			if last_custom_field:
				insert_after = last_custom_field[0][0]
			elif last_field:
				insert_after = last_field[0][0]
			else:
				insert_after = None

		# Platform/profile field
		if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": fieldname}):
			create_custom_field(
				dt,
				{"label": label, "fieldname": fieldname, "fieldtype": "Data", "insert_after": insert_after},
			)

		# Column break
		if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": col_break}):
			create_custom_field(
				dt,
				{
					"fieldname": col_break,
					"fieldtype": "Column Break",
					"insert_after": fieldname,
				},
			)

		# Followers field
		if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": followers_field}):
			create_custom_field(
				dt,
				{
					"label": "No. of Followers",
					"fieldname": followers_field,
					"fieldtype": "Data",
					"insert_after": col_break,
					"description": "Examples: 23.3M, 22.1K, 980K",
				},
			)

		# Section break after each platform
		if not frappe.db.exists("Custom Field", {"dt": dt, "fieldname": sec_break}):
			create_custom_field(
				dt,
				{
					"fieldname": sec_break,
					"fieldtype": "Section Break",
					"insert_after": followers_field,
				},
			)

		frappe.clear_cache()
		return {
			"status": "success",
			"message": _("Social media fields added successfully"),
			"reload": True,
		}

	except Exception:
		frappe.log_error(frappe.get_traceback(), "Social Media Bucket Field Creation Failed")
		frappe.throw(_("Failed to create social media fields. Please check the Error Log."))


@frappe.whitelist()
def delete_social_media_field(doctype: str, label: str) -> dict:
	"""
	Delete social media fields (platform + followers)
	from all doctypes that contain `social_media_channel_section`
	"""
	try:
		label = label.strip()
		fieldname = frappe.scrub(label)
		followers_field = f"{fieldname}_followers"
		col_break = f"{fieldname}_cb"
		sec_break = f"{fieldname}_sb"

		deleted = False

		# Find all doctypes containing social_media_channel_section
		doctypes = frappe.db.sql(
			"""
            SELECT DISTINCT parent
            FROM tabDocField
            WHERE fieldname = 'social_media_channel_section'
              AND fieldtype = 'Section Break'
            """,
			as_dict=True,
		)

		all_doctypes = set([doctype] + [d["parent"] for d in doctypes])

		for dt in all_doctypes:
			for fn in [fieldname, followers_field, col_break, sec_break]:
				cf_list = frappe.get_all("Custom Field", filters={"dt": dt, "fieldname": fn}, fields=["name"])
				for c in cf_list:
					frappe.delete_doc("Custom Field", c.name, force=True)
					deleted = True

		frappe.clear_cache()

		if deleted:
			return {
				"status": "deleted",
				"message": _("Social media fields deleted successfully"),
				"reload": True,
			}

		return {"status": "skipped", "message": _("Social media field not found"), "reload": False}

	except Exception:
		frappe.log_error(frappe.get_traceback(), "Social Media Bucket Delete Failed")
		frappe.throw(_("Failed to delete social media fields. Check the Error Log."))


@frappe.whitelist()
def get_social_media_profiles(doctype: str) -> list[str]:
	"""
	Return a list of existing social media field labels for a Doctype
	"""
	try:
		profiles = []

		# Find all doctypes that have social_media_channel_section
		doctypes = frappe.db.sql(
			"""
            SELECT DISTINCT parent
            FROM tabDocField
            WHERE fieldname='social_media_channel_section' AND fieldtype='Section Break'
            """,
			as_dict=True,
		)

		all_doctypes = set([doctype] + [d["parent"] for d in doctypes])

		for dt in all_doctypes:
			fields = frappe.get_all("Custom Field", filters={"dt": dt}, fields=["fieldname", "label"])
			for f in fields:
				if f["fieldname"].endswith("_followers"):
					# Remove "_followers" to get profile label
					profile_name = f["fieldname"][:-10]
					profiles.append(profile_name)

		# Remove duplicates
		profiles = sorted(list(set(profiles)))
		return profiles

	except Exception:
		frappe.log_error(frappe.get_traceback(), "Get Social Media Profiles Failed")
		return []
