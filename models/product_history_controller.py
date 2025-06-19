from odoo import http
from odoo.http import request


class ProductHistoryController(http.Controller):

    @http.route(['/my/product_history'], type='http', auth="user", website=True)
    def product_history(self, **kw):
        partner = request.env.user.partner_id

        # Get INVOICE LINES
        invoice_lines = request.env['account.move.line'].sudo().search([
            ('move_id.move_type', '=', 'out_invoice'),
            ('move_id.state', '=', 'posted'),
            ('move_id.partner_id', '=', partner.id),
            ('product_id', '!=', False)
        ])

        # Get REFUND LINES (credit notes)
        refund_lines = request.env['account.move.line'].sudo().search([
            ('move_id.move_type', '=', 'out_refund'),
            ('move_id.state', '=', 'posted'),
            ('move_id.partner_id', '=', partner.id),
            ('product_id', '!=', False)
        ])

        # Prepare refunds indexed by (product_id, original_invoice)
        refund_map = {}
        for line in refund_lines:
            key = (line.product_id.id, line.move_id.reversed_entry_id.id if line.move_id.reversed_entry_id else None)
            refund_map.setdefault(key, 0)
            refund_map[key] += line.quantity

        products = []
        for line in invoice_lines:
            refunded_qty = refund_map.get((line.product_id.id, line.move_id.id), 0)
            net_qty = line.quantity - refunded_qty

            if net_qty <= 0:
                continue  # Skip fully refunded lines

            products.append({
                'name': line.product_id.display_name,
                'image': line.product_id.image_1920.decode() if line.product_id.image_1920 else None,
                'currency_symbol': line.currency_id.symbol,
                'invoice_date': line.move_id.invoice_date or line.move_id.date or line.create_date.date(),
                'price_subtotal': line.price_subtotal,
                'quantity': int(net_qty),
                'order_name': line.move_id.name,
            })

        # Sort by invoice date DESCENDING
        products = sorted(products, key=lambda p: p['invoice_date'], reverse=True)

        return request.render('product_history.product_history_template', {
            'products': products,
        })
