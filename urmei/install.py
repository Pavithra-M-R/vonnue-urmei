import frappe

from urmei.constants import (
	INFLUENCER_APPROVAL_EMAIL_TEMPLATE_ID,
	USER_OTP_EMAIL_TEMPLATE_ID,
	USER_SIGNUP_EMAIL_TEMPLATE_ID,
)

_EMAIL_STYLES = """<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>URMEI Email</title>
  <style>
    body { margin:0; padding:0; }
    img { border:0; display:block; }
  </style>
</head>"""


_EMAIL_BODY_OPEN = """
<body style="background:#F8F8F8; font-family:Arial, Helvetica, sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" border="0">
    <tr>
      <td align="center">

        <table width="680" cellpadding="0" cellspacing="0" border="0" style="background:#EFEBE8; border-radius:10px; overflow:hidden;">
"""

_EMAIL_BODY_CLOSE = """
        </table>

      </td>
    </tr>
  </table>
</body>
"""


_EMAIL_HEADER = """

"""

_EMAIL_CONTENT_OPEN = """
<tr>
  <td style="padding:32px; color:#000000;">
     <p style="margin-bottom:16px;">Hi {{username}},</p>
 """

_EMAIL_CONTENT_CLOSE = """
    <p style="margin-bottom:16px;"><b>Team URMEI</b></p>
    <p style="margin-top:20px; font-size:14px;">
      If you have any questions, just reply to this email.
    </p>
  </td>
</tr>
"""

_EMAIL_FOOTER = """
<!-- Footer -->
<table width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#231f20;border-radius:12px;overflow:hidden;">
    <tr>
        <td align="center" style="padding:40px 20px 30px;">

            <!-- URMEI Background Logo -->
            <img src="{{ frappe.utils.get_url() }}/files//files/Footer_Banner.png" alt="Footer_Logo" width="700" style="display:block;width:100%;max-width:700px;height:125px;opacity:0.08;"/>

            <!-- Social Icons -->
            <table cellpadding="0" cellspacing="0" border="0" align="center" style="margin-top:20px;">
                <tr>

                    <td style="padding:0 10px;">
                        <a href="#" target="_blank">
                            <img src="{{ frappe.utils.get_url() }}/files/Facebook.svg" alt="Facebook" width="50" height="50" style="display:block;border:0;" />
                        </a>
                    </td>

                    <td style="padding:0 10px;">
                        <a href="#" target="_blank">
                            <img src="{{ frappe.utils.get_url() }}/files/Instagram.svg" alt="Instagram" width="50" height="50" style="display:block;border:0;"/>
                        </a>
                    </td>

                    <td style="padding:0 10px;">
                        <a href="#" target="_blank">
                            <img src="{{ frappe.utils.get_url() }}/files/Twitter.svg" alt="Twitter" width="50" height="50" style="display:block;border:0;"/>
                        </a>
                    </td>

                </tr>
            </table>

        </td>
    </tr>
</table>
"""
_EMAIL_BANNER = """
            """


def _build_email_html(body_content, include_banner=False):
	"""Wrap *body_content* in the standard URMEI email layout (Figma design)."""
	parts = [
		_EMAIL_STYLES,
		_EMAIL_BODY_OPEN,
		_EMAIL_HEADER,
	]
	if include_banner:
		parts.append(_EMAIL_BANNER)
	parts.extend(
		[
			_EMAIL_CONTENT_OPEN,
			body_content,
			_EMAIL_CONTENT_CLOSE,
			_EMAIL_FOOTER,
			_EMAIL_BODY_CLOSE,
		]
	)
	return "".join(parts)


def after_install():
	create_email_templates()
	create_brand_manager_role()
	assign_workspace_to_brand_manager()
	create_influencer_role()


def create_email_templates():
	create_login_otp_email_template()
	create_influencer_signup_email_template()
	create_influencer_approval_email_template()


def create_login_otp_email_template():
	"""
	Creates email template for login OTP.
	"""

	if frappe.db.exists("Email Template", USER_OTP_EMAIL_TEMPLATE_ID):
		return

	template = frappe.get_doc(
		{
			"doctype": "Email Template",
			"name": USER_OTP_EMAIL_TEMPLATE_ID,
			"subject": "OTP for log in.",
			"use_html": 1,
			"response_html": _build_email_html(
				"""
              <p style="font-size:18px; font-weight:700; margin-bottom:16px;">
              🎉 Your OTP to login is successfully generated!
              </p>
              <p style="margin-bottom:16px;">
                Your OTP is {{otp}}. It is valid for 10 minutes
              </p>
              <p style="margin-bottom:24px;">We're excited to have you on board..</p>
              """
			),
		}
	)

	template.insert(ignore_permissions=True)
	print(USER_OTP_EMAIL_TEMPLATE_ID, "template created")


def create_influencer_signup_email_template():
	"""
	Creates email template for influencer signup.
	"""
	if frappe.db.exists("Email Template", USER_SIGNUP_EMAIL_TEMPLATE_ID):
		return

	template = frappe.get_doc(
		{
			"doctype": "Email Template",
			"name": USER_SIGNUP_EMAIL_TEMPLATE_ID,
			"subject": "We have received your influencer application",
			"use_html": 1,
			"response_html": _build_email_html(
				"""
                <p style="margin-bottom:16px;">
                Thanks for signing up. 🎉 <br>
                We have successfully received your details and social media profiles
                </p>

                <p style="margin-bottom:16px;">
                Our team is currently reviewing your application to verify your profile and ensure
                it meets our creator guidelines. This usually takes 1-2 business days
                </p>

                <p style="margin-bottom:25px;">
                Once the review is complete, you will receive an email from us with the next steps
                </p>

                <p>
                Thanks for your interest in joining our creator community
                </p>
                """
			),
		}
	)

	template.insert(ignore_permissions=True)

	print(USER_SIGNUP_EMAIL_TEMPLATE_ID, "template created")


def create_influencer_approval_email_template():
	"""
	Creates email template for influencer approval.
	"""

	if frappe.db.exists("Email Template", INFLUENCER_APPROVAL_EMAIL_TEMPLATE_ID):
		return

	template = frappe.get_doc(
		{
			"doctype": "Email Template",
			"name": INFLUENCER_APPROVAL_EMAIL_TEMPLATE_ID,
			"subject": "🎉 Congratulations! You are approved,welcome to URMEI ! ",
			"use_html": 1,
			"response_html": _build_email_html(
				"""
              <p style="font-size:18px; font-weight:700; margin-bottom:16px;">
              🎉 Congratulations! You are approved,welcome to URMEI !
              </p>
              <p style="margin-bottom:16px;">
                You are officially approved and your username {{creator_name}} is all set
              </p>
              <p style="margin-bottom:24px;">Welcome to URMEI, where your content can turn into real ecommerce opportunities.</p>
			  <p style="margin-bottom:24px;">You can now start exploring brand collaborations,managing your content and setting up your creator profile right away</p>
			  <p style="margin-bottom:24px;">We're excited to have you on board..</p>
              """
			),
		}
	)

	template.insert(ignore_permissions=True)
	print(INFLUENCER_APPROVAL_EMAIL_TEMPLATE_ID, "template created")


def create_brand_manager_role():
	"""Creates Brand Manager role on install."""
	if frappe.db.exists("Role", "Brand Manager"):
		print("Role 'Brand Manager' already exists — skipped.")
		return

	frappe.get_doc(
		{
			"doctype": "Role",
			"role_name": "Brand Manager",
			"desk_access": 1,
			"is_custom": 1,
		}
	).insert(ignore_permissions=True)
	print("Role 'Brand Manager' created.")


def assign_workspace_to_brand_manager():
	"""Assigns Brand Portal workspace to Brand Manager role."""
	workspace_name = "Brand Portal"

	if not frappe.db.exists("Workspace", workspace_name):
		print(f"Workspace '{workspace_name}' not found — skipped.")
		return

	ws = frappe.get_doc("Workspace", workspace_name)
	existing_roles = [r.role for r in ws.get("roles", [])]

	if "Brand Manager" not in existing_roles:
		ws.append("roles", {"role": "Brand Manager"})
		ws.save(ignore_permissions=True)
		print(f"'Brand Manager' added to workspace '{workspace_name}'.")
	else:
		print("Brand Manager already on workspace — skipped.")


def create_influencer_role():
	"""Creates Influencer role on install."""
	if frappe.db.exists("Role", "Influencer"):
		print("Role 'Influencer' already exists — skipped.")
		return

	frappe.get_doc(
		{
			"doctype": "Role",
			"role_name": "Influencer",
			"desk_access": 1,
		}
	).insert(ignore_permissions=True)
	print("Role 'Influencer' created.")
