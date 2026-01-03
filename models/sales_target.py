from odoo import models, fields, api

class RetailSalesTarget(models.Model):
    _name = "retail.sales.target"
    _description = "Mục tiêu doanh thu (KPI)"
    _inherit = ['mail.thread', 'mail.activity.mixin'] 
    _order = 'date_end desc'

    name = fields.Char(string="Tên KPI", required=True)
    user_id = fields.Many2one('res.users', string="Nhân viên", required=True, default=lambda self: self.env.user)
    team_id = fields.Many2one('crm.team', string="Đội kinh doanh")
    
    date_start = fields.Date(string="Từ ngày", required=True, default=fields.Date.context_today)
    date_end = fields.Date(string="Đến ngày", required=True, default=fields.Date.context_today)
    
    target_amount = fields.Monetary(string="Mục tiêu", currency_field='currency_id', required=True)
    

    current_amount = fields.Monetary(string="Đạt được", compute="_compute_progress", store=True, currency_field='currency_id')
    progress = fields.Float(string="Tiến độ (%)", compute="_compute_progress", store=True)
    state = fields.Selection([
        ('draft', 'Nháp'),
        ('open', 'Đang chạy'),
        ('closed', 'Đã chốt')
    ], string="Trạng thái", default='draft', tracking=True)

    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    note = fields.Text(string="Ghi chú")


    def action_confirm(self):
        for rec in self:
            rec.state = 'open'

    def action_close(self):
        for rec in self:
            rec.state = 'closed'

    def action_reset(self):
        for rec in self:
            rec.state = 'draft'


    @api.depends('user_id', 'date_start', 'date_end', 'target_amount')
    def _compute_progress(self):
        for rec in self:
            if not rec.user_id or not rec.date_start or not rec.date_end:
                rec.current_amount = 0
                rec.progress = 0
                continue


            orders = self.env['sale.order'].search([
                ('user_id', '=', rec.user_id.id),
                ('state', 'in', ['sale', 'done']),
                ('date_order', '>=', rec.date_start),
                ('date_order', '<=', rec.date_end)
            ])
            

            total_achieved = sum(order.amount_total for order in orders)
            rec.current_amount = total_achieved


            if rec.target_amount > 0:
                rec.progress = (total_achieved / rec.target_amount) * 100
            else:
                rec.progress = 0.0


    def action_view_orders(self):
        return {
            'name': f'Đơn hàng của {self.user_id.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'list,form',
            'domain': [
                ('user_id', '=', self.user_id.id),
                ('state', 'in', ['sale', 'done']),
                ('date_order', '>=', self.date_start),
                ('date_order', '<=', self.date_end)
            ],
        }