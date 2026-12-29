frappe.ui.form.on("Social Media Campaign", {
	onload(frm) {
		if (frm.doc.workflow_state !== "Inactive") {
			frm.add_custom_button(__("Create Quotation from Campaigns"), () => {
				frappe.call({
					method: "urmei.urmei.doctype.social_media_campaign.social_media_campaign.create_quotation_from_campaigns",
					args: {
						camp_name: frm.doc.name,
						qty: 1,
					},
					freeze: true,
					freeze_message: __("Creating Quotation..."),
					callback(r) {
						if (r.message && r.message.name) {
							frappe.set_route("Form", "Quotation", r.message.name);
						}
					},
				});
			});
		}
		frappe.call({
			method: "urmei.urmei.doctype.social_media_campaign.social_media_campaign.get_expected_commission",
			args: { campaign: frm.doc.name },
			callback(r) {
				if (r.message !== undefined) {
					frm.set_value("expected_commission", r.message);
				}
			},
		});
		console.log("Refreshing Social Media Campaign form");
		if (!frm.doc.name) return;

		frappe
			.call({
				method: "urmei.urmei.doctype.social_media_campaign.social_media_campaign.get_quotation_items_for_campaign",
				args: {
					smc_name: frm.doc.name,
				},
				freeze: true,
				freeze_message: __("Fetching quotation items..."),
			})
			.then((r) => {
				const records = r.message || [];
				console.log("Fetched quotation items for campaign:", records);
				frm.clear_table("quotation_details_of_smc");
				records.forEach((quot) => {
					let row = frm.add_child("quotation_details_of_smc");
					row.quotation = quot.parent;
					row.quotation_item = quot.item_code;
					row.commission = quot.item_total_commission;
					row.additional_commission = quot.parent_total_commission;
					row.smc = quot.custom_social_media_campaign;
					row.status = quot.status;
				});

				frm.refresh_field("quotation_details_of_smc");
			});
	},
});
