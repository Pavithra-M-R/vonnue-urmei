// Copyright (c) 2026, Vonnue and contributors
// For license information, please see license.txt

frappe.ui.form.on("Social Media Channel", {
	refresh(frm) {
		frm.add_custom_button(__("Add Your Social Media Profile"), () => {
			open_social_media_dialog(frm);
		});

		frm.add_custom_button(__("Delete Social Media Profile"), () => {
			open_delete_social_media_dialog(frm);
		});
	},
});

// Add social media
function open_social_media_dialog(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Add Your Social Media Profile"),
		fields: [
			{
				label: __("Profile Link"),
				fieldname: "profile_link",
				fieldtype: "Data",
				reqd: 1,
				placeholder: __("Write your profile link"),
			},
		],
		primary_action_label: __("Create"),
		primary_action(values) {
			frappe.call({
				method: "urmei.urmei.doctype.social_media_channel.social_media_channel.create_social_media_field",
				args: {
					doctype: frm.doctype,
					label: values.profile_link,
				},
				callback(r) {
					if (r.exc) return;
					if (!r.message) return;

					frappe.msgprint({
						message: r.message.message,
						indicator: r.message.status === "created" ? "green" : "orange",
					});

					if (r.message.reload) {
						setTimeout(() => {
							window.location.reload();
						}, 300);
					} else {
						frm.reload_doc();
					}

					d.hide();
				},
			});
		},
	});

	d.show();
}

// Delete social media
function open_delete_social_media_dialog(frm) {
	// Fetch existing social media fields first
	frappe.call({
		method: "urmei.urmei.doctype.social_media_channel.social_media_channel.get_social_media_profiles",
		args: { doctype: frm.doctype },
		callback(r) {
			if (r.exc || !r.message || !r.message.length) {
				frappe.msgprint(__("No social media profiles found"));
				return;
			}

			const options = r.message; // List of profile labels
			const d = new frappe.ui.Dialog({
				title: __("Delete Social Media Profile"),
				fields: [
					{
						label: __("Select Profile"),
						fieldname: "profile_label",
						fieldtype: "Select",
						reqd: 1,
						options: options,
					},
				],
				primary_action_label: __("Delete"),
				primary_action(values) {
					frappe.call({
						method: "urmei.urmei.doctype.social_media_channel.social_media_channel.delete_social_media_field",
						args: {
							doctype: frm.doctype,
							label: values.profile_label,
						},
						callback(r) {
							if (r.exc || !r.message) return;

							frappe.msgprint({
								message: r.message.message,
								indicator: r.message.status === "deleted" ? "red" : "orange",
							});

							if (r.message.reload) {
								setTimeout(() => {
									window.location.reload();
								}, 300);
							} else {
								frm.reload_doc();
							}

							d.hide();
						},
					});
				},
			});
			d.show();
		},
	});
}
