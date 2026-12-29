from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.model.workflow import apply_workflow
from frappe.rate_limiter import rate_limit

from urmei.api.common import paginate
from urmei.constants import USER_SIGNUP_EMAIL_TEMPLATE_ID
from urmei.dto import (
	GetInfluencerProfileResDto,
	InfluencerProfileData,
	UpdateInfluencerProfileReqDto,
	UpdateInfluencerProfileResDto,
)
from urmei.lib.emailer import Emailer


# nosemgrep: frappe-semgrep-rules.rules.security.guest-whitelisted-method
@frappe.whitelist(allow_guest=True)
# TODO: change seconds to 3600 after testing
@rate_limit(limit=3, seconds=300)
def create_influencer(data: dict[str, Any]) -> dict[str, Any]:
	"""
	Create a new Influencer
	"""

	if isinstance(data, str):
		data = frappe.parse_json(data)

	username = (data.get("username") or "").strip().lower()
	email = (data.get("email") or "").strip().lower()

	if not username:
		frappe.throw(_("Username is required"), frappe.ValidationError)

	if not email:
		frappe.throw(_("Email is required"), frappe.ValidationError)

	if not frappe.utils.validate_email_address(email):
		frappe.throw(_(f"'{email}' is not a valid email address"), frappe.ValidationError)

	if user_exists_in_system(username, email):
		return {
			"success": False,
			"message": "Username or email is already registered.",
		}

	try:
		doc = frappe.get_doc(
			{
				"doctype": "Influencer",
				"full_name": data.get("full_name"),
				"creator_name": username,
				"email": email,
				"phone": data.get("phone"),
				"dob": data.get("dob"),
				"address_title": data.get("address_title"),
				"address_type": data.get("address_type"),
				"address_line_1": data.get("address_line_1"),
				"address_line_2": data.get("address_line_2"),
				"citytown": data.get("city"),
				"stateprovince": data.get("state"),
				"country": data.get("country"),
				"postal_code": data.get("postal_code"),
				"fax": data.get("fax"),
				"region": data.get("region"),
				"instagram": data.get("instagram"),
				"instagram_followers": data.get("instagram_followers"),
				"meta": data.get("meta"),
				"meta_followers": data.get("meta_followers"),
				"facebook": data.get("facebook"),
				"facebook_followers": data.get("facebook_followers"),
				"douyin": data.get("douyin"),
				"douyin_followers": data.get("douyin_followers"),
			}
		)

		doc.save(ignore_permissions=True)

		if doc.email:
			send_influencer_signup_mail(doc)

		return {
			"success": True,
			"message": "Influencer created successfully. Email sent.",
			"data": doc.name,
		}

	except Exception:
		frappe.log_error(frappe.get_traceback(), "Create Influencer Failed")
		return {
			"success": False,
			"message": _("Something went wrong"),
		}


# nosemgrep: frappe-semgrep-rules.rules.security.guest-whitelisted-method
@frappe.whitelist(allow_guest=True)
def check_username_exists(username: str, email: str) -> dict:
	if not username:
		frappe.throw(_("Username is required."), frappe.ValidationError)

	if not email:
		frappe.throw(_("Email is required"), frappe.ValidationError)

	username = username.strip().lower()
	email = email.strip().lower()

	exists = user_exists_in_system(username, email)

	return {
		"exists": exists,
		"message": "Username or Email is already registered."
		if exists
		else "Username and Email are available.",
	}


# nosemgrep: frappe-semgrep-rules.rules.security.guest-whitelisted-method
@frappe.whitelist(allow_guest=True)
def user_exists_in_system(username: str | None = None, email: str | None = None) -> bool:
	if username and frappe.db.exists("Influencer", {"creator_name": username}):
		return True

	if email and frappe.db.exists("Influencer", {"email": email}):
		return True

	return False


def send_influencer_signup_mail(influencer: Document) -> None:
	Emailer().send_html_templated_email(
		USER_SIGNUP_EMAIL_TEMPLATE_ID,
		[influencer.email],
		{
			"username": influencer.creator_name,
		},
	)


def stop_influencer_campaigns(influencer: str) -> list[str]:
	campaigns = frappe.get_all(
		"Social Media Campaign",
		filters={
			"influencer": influencer,
		},
		fields=["name"],
	)

	campaign_names = []
	today = date.today()

	for row in campaigns:
		try:
			doc = frappe.get_doc(
				"Social Media Campaign",
				row.name,
			)

			doc.valid_till = today
			doc.save()
			doc = apply_workflow(doc, "Stop")
			campaign_names.append(doc.name)

		except Exception:
			frappe.log_error(
				frappe.get_traceback(),
				f"Failed stopping campaign {row.name}",
			)

	return campaign_names


def disable_user(user: str) -> None:
	user_doc = frappe.get_doc(
		"User",
		user,
	)

	user_doc.reload()

	user_doc.enabled = 0
	user_doc.flags.ignore_validate = True

	user_doc.save()


@frappe.whitelist(methods=["POST"])
def delete_influencer_account(
	deletion_reason: str,
	additional_details: str | None = None,
) -> dict:
	user = frappe.session.user

	influencer = frappe.get_value("Influencer", {"email": user}, "name")

	if not influencer:
		return {
			"success": False,
			"message": "Influencer not found",
		}

	if not deletion_reason:
		return {
			"success": False,
			"message": "Deletion reason is required",
		}

	if deletion_reason == "Others" and not additional_details:
		return {
			"success": False,
			"message": "Please specify the reason",
		}

	try:
		influencer_doc = frappe.get_doc("Influencer", influencer)

		influencer_doc.deletion_reason = deletion_reason
		influencer_doc.additional_details = additional_details if deletion_reason == "Others" else ""
		influencer_doc.save()

		campaign_names = stop_influencer_campaigns(influencer)

		# TODO: Change influencer status to inactive/deleted
		disable_user(user)

		return {
			"success": True,
			"message": "Account deleted successfully",
			"inactive_campaigns": campaign_names,
		}

	except Exception:
		frappe.db.rollback()

		frappe.log_error(
			frappe.get_traceback(),
			"Delete Influencer Account Failed",
		)

		return {
			"success": False,
			"message": "Failed to delete account",
		}


@frappe.whitelist()
def get_influencer_profile() -> GetInfluencerProfileResDto:
	user = frappe.session.user

	if user == "Guest":
		return asdict(GetInfluencerProfileResDto(success=False, message="Authentication required"))

	try:
		influencer = frappe.get_doc("Influencer", {"email": user})

		profile_data = InfluencerProfileData(
			name=influencer.name,
			full_name=influencer.full_name,
			username=influencer.creator_name,
			email=influencer.email,
			phone=influencer.phone,
			dob=influencer.dob,
			image=influencer.image,
		)

		return asdict(GetInfluencerProfileResDto(success=True, data=profile_data))

	except frappe.DoesNotExistError as e:
		return asdict(GetInfluencerProfileResDto(success=False, message=str(e)))

	except frappe.PermissionError as e:
		return asdict(GetInfluencerProfileResDto(success=False, message=str(e)))

	except Exception as e:
		frappe.log_error(
			frappe.get_traceback(),
			"Get Influencer Profile Failed",
		)
		return asdict(GetInfluencerProfileResDto(success=False, message=str(e)))


@frappe.whitelist()
def list_influencers(
	brand: str | None = None,
	campaign_template: str | None = None,
	fields: str | list[str] | None = None,
	order_by: str | None = None,
	page: int | str = 1,
	page_size: int | str = 20,
) -> dict[str, object]:
	"""
	Paginated list of influencers, optionally filtered by brand.

	Without `brand`, returns all influencers. With `brand`, restricts the list
	to influencers who endorsed that brand — i.e. who have a Social Media
	Campaign linked to a Pricing Rule (Campaign Template) whose `custom_brand`
	matches. `campaign_template` further narrows to a single template.

	`brand`/`campaign_template` act purely as filters: the response shape is the
	standard `paginate` result regardless of which arguments are supplied.
	"""

	try:
		filters: dict[str, object] = {}

		if brand:
			template_filters: dict[str, str] = {"custom_brand": brand}
			if campaign_template:
				template_filters["name"] = campaign_template

			campaign_templates = frappe.get_all(
				"Pricing Rule",
				filters=template_filters,
				pluck="name",
			)

			influencer_names: list[str] = []
			if campaign_templates:
				influencer_names = frappe.get_all(
					"Social Media Campaign",
					filters={"pricing_rule": ["in", campaign_templates]},
					pluck="influencer",
					distinct=True,
				)
				influencer_names = [name for name in influencer_names if name]

			# An empty list yields an empty page — no influencer endorsed this brand.
			filters["name"] = ["in", influencer_names]

		return paginate(
			doctype="Influencer",
			filters=filters,
			fields=fields,
			order_by=order_by,
			page=page,
			page_size=page_size,
		)

	except Exception as e:
		frappe.log_error(
			frappe.get_traceback(),
			"List Influencers Failed",
		)
		return {"success": False, "error": str(e)}


UPDATABLE_PROFILE_FIELDS = ("full_name", "phone", "dob", "image")


@frappe.whitelist()
def update_influencer_profile(data: UpdateInfluencerProfileReqDto) -> UpdateInfluencerProfileResDto:
	user = frappe.session.user

	if user == "Guest":
		return asdict(UpdateInfluencerProfileResDto(success=False, message="Authentication required"))

	if isinstance(data, str):
		data = frappe.parse_json(data)
	if isinstance(data, UpdateInfluencerProfileReqDto):
		data = asdict(data)

	try:
		influencer = frappe.get_doc("Influencer", {"email": user})

		for field_name in UPDATABLE_PROFILE_FIELDS:
			value = data.get(field_name)
			if value is not None:
				influencer.set(field_name, value)

		influencer.save()

		profile_data = InfluencerProfileData(
			name=influencer.name,
			full_name=influencer.full_name,
			username=influencer.creator_name,
			email=influencer.email,
			phone=influencer.phone,
			dob=influencer.dob,
			image=influencer.image,
		)
		return asdict(UpdateInfluencerProfileResDto(success=True, data=profile_data))

	except frappe.DoesNotExistError as e:
		return asdict(UpdateInfluencerProfileResDto(success=False, message=str(e)))

	except frappe.PermissionError as e:
		return asdict(UpdateInfluencerProfileResDto(success=False, message=str(e)))

	except Exception as e:
		frappe.log_error(
			frappe.get_traceback(),
			"Update Influencer Profile Failed",
		)
		return asdict(UpdateInfluencerProfileResDto(success=False, message=str(e)))
