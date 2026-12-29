// File location: /apps/urmei/urmei/urmei/public/js/item.js

frappe.ui.form.on('Item', {
    refresh: function(frm) {
        render_rating_widget(frm);
    },
    after_save: function(frm) {
        render_rating_widget(frm);
    }
});

function render_rating_widget(frm) {

    frm.fields_dict['custom_rating'].$wrapper
        .closest('.form-section')
        .find('.rating-widget-box')
        .remove();

    const rating     = frm.doc.custom_rating || 0;
    const percentage = frm.doc.custom_rating_percentage || 0;
    const count      = frm.doc.custom_review_count || 0;
    const rows       = Array.isArray(frm.doc.custom_review_summary)
                        ? frm.doc.custom_review_summary : [];

    // ── Stars ──
    const starsFilled = Math.round(rating * 5);
    let starsHtml = '';
    for (let i = 1; i <= 5; i++) {
        starsHtml += `<span style="color:${i <= starsFilled ? '#e8a020' : '#ddd'};font-size:20px;">★</span>`;
    }

    // ── Tags from child table ──
    let tagsHtml = '';
    if (rows.length > 0) {
        const sorted = [...rows].sort((a, b) =>
            ((parseInt(b.positive_count) || 0) + (parseInt(b.negative_count) || 0)) -
            ((parseInt(a.positive_count) || 0) + (parseInt(a.negative_count) || 0))
        );

        const tagItems = sorted.map((row, idx) => {
            const keyword = String(row.keyword || '');
            const pos     = parseInt(row.positive_count || 0);
            const neg     = parseInt(row.negative_count || 0);
            const total   = parseInt(row.total_count || 0) || (pos + neg);

            const sep = idx < sorted.length - 1
                ? '<span style="color:#ddd;margin-left:10px;margin-right:6px;font-size:16px;">|</span>'
                : '';

            const posHtml = pos > 0 ? `
                <span style="color:#007185;font-size:14px;font-weight:bold;">↗</span>
                <span style="color:#007185;font-size:13px;font-weight:500;">${keyword}</span>
                <span style="color:#565959;font-size:12px;">(${pos})</span>` : '';

            const negHtml = neg > 0 ? `
                <span style="color:#c40000;font-size:14px;font-weight:bold;">↘</span>
                <span style="color:#c40000;font-size:13px;font-weight:500;">${keyword}</span>
                <span style="color:#565959;font-size:12px;">(${neg})</span>` : '';

            let innerHtml = '';
            if (pos > 0 && neg > 0) {
                innerHtml = `
                    <span style="display:inline-flex;align-items:center;gap:3px;">${posHtml}</span>
                    <span style="color:#bbb;margin:0 5px;font-size:11px;">vs</span>
                    <span style="display:inline-flex;align-items:center;gap:3px;">${negHtml}</span>`;
            } else {
                innerHtml = `${posHtml}${negHtml}`;
            }

            return `
                <span style="display:inline-flex;align-items:center;gap:4px;
                             margin-bottom:8px;white-space:nowrap;">
                    ${innerHtml}
                    <span style="
                        background:#e8e8e8;
                        color:#333;
                        font-size:11px;
                        font-weight:600;
                        border-radius:10px;
                        padding:1px 7px;
                        margin-left:4px;">
                        ${total} total
                    </span>
                    ${sep}
                </span>`;
        }).join('');

        tagsHtml = `
            <div style="margin-top:12px;padding:12px 14px;
                        background:#f0f2f2;border-radius:8px;">
                <div style="font-size:12px;font-weight:700;color:#444;
                            text-transform:uppercase;letter-spacing:.5px;
                            margin-bottom:8px;">
                    Customers Say
                </div>
                <div style="display:flex;flex-wrap:wrap;align-items:center;">
                    ${tagItems}
                </div>
            </div>`;
    }

    // ── No reviews state ──
    if (count === 0) {
        frm.fields_dict['custom_rating'].$wrapper
            .closest('.form-section')
            .prepend(`
                <div class="rating-widget-box" style="
                    margin:0 0 16px 0;padding:14px 16px;
                    border:1px dashed #ddd;border-radius:8px;
                    color:#999;font-size:13px;background:#fafafa;">
                    No reviews yet for this item.
                </div>`);
        return;
    }

    // ── Full widget ──
    const widget = `
    <div class="rating-widget-box" style="
        margin:0 0 16px 0;
        padding:16px;
        border:1px solid #e8e8e8;
        border-radius:8px;
        background:#fff;
        font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">

        <div style="font-size:13px;font-weight:700;color:#555;
                    text-transform:uppercase;letter-spacing:.5px;margin-bottom:10px;">
            Customer Ratings
        </div>

        <div style="display:flex;align-items:center;gap:10px;margin-bottom:2px;">
            <div>${starsHtml}</div>
            <span style="font-size:22px;font-weight:700;color:#0f1111;">
                ${percentage.toFixed(0)}%
            </span>
            <span style="font-size:13px;color:#565959;">
                ${count} review${count !== 1 ? 's' : ''}
            </span>
        </div>

        ${tagsHtml}
    </div>`;

    frm.fields_dict['custom_rating'].$wrapper
        .closest('.form-section')
        .prepend(widget);
}