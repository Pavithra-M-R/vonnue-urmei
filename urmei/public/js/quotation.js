frappe.ui.form.on("Quotation", {
	before_save(frm) {
		let items = frm.doc.items || [];
		var sum_of_item_level_commission = 0.0;
		var additional_commission = 0.0;

		for (let i = 0; i < items.length; i++) {
			let row = items[i];
			let commission = 0.0;

			if (row.custom_commission_type === "Percentage" && row.custom_commission_rate) {
				console.log(
					"row.custom_commission_type and rate",
					row.custom_commission_type,
					row.custom_commission_rate
				);
				commission = flt((flt(row.amount) * flt(row.custom_commission_rate)) / 100, 2);
				console.log("item commsion", commission);
				frappe.model.set_value(
					row.doctype,
					row.name,
					"custom_total_commission",
					commission
				);
			} else if (row.custom_commission_type === "Amount" && row.custom_commission_rate) {
				console.log(
					"row.custom_commission_type and rate",
					row.custom_commission_type,
					row.custom_commission_rate
				);
				commission = flt(row.custom_commission_rate, 2);
				frappe.model.set_value(
					row.doctype,
					row.name,
					"custom_total_commission",
					commission
				);
			} else {
				frappe.model.set_value(row.doctype, row.name, "custom_total_commission", 0.0);
			}

			sum_of_item_level_commission += commission;
		}

		if (
			frm.doc.custom_commission_type === "Percentage" &&
			frm.doc.custom_commission_rate &&
			frm.doc.grand_total
		) {
			additional_commission = flt(
				(flt(frm.doc.grand_total) * flt(frm.doc.custom_commission_rate)) / 100,
				2
			);
			frappe.model.set_value(
				frm.doctype,
				frm.doc.name,
				"custom_total_commission",
				additional_commission
			);
		} else if (frm.doc.custom_commission_type === "Amount" && frm.doc.custom_commission_rate) {
			additional_commission = flt(frm.doc.custom_commission_rate, 2);
			frappe.model.set_value(
				frm.doctype,
				frm.doc.name,
				"custom_total_commission",
				additional_commission
			);
		} else {
			additional_commission = 0.0;
			frappe.model.set_value(frm.doctype, frm.doc.name, "custom_total_commission", 0.0);
		}
		frm.refresh_field("items");
		frm.refresh_field("custom_total_commission");
	},
});
