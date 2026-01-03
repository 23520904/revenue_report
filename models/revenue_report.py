from odoo import tools, api, fields, models
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta

class RetailRevenueReport(models.Model):
    _name = "retail.revenue.report"
    _description = "Retail Revenue Analysis"
    _auto = False
    _order = 'date desc'

    date = fields.Datetime('Order Date', readonly=True)
    product_id = fields.Many2one('product.product', 'Product', readonly=True)
    categ_id = fields.Many2one('product.category', 'Category', readonly=True)
    partner_id = fields.Many2one('res.partner', 'Customer', readonly=True)
    user_id = fields.Many2one('res.users', 'Salesperson', readonly=True)
    team_id = fields.Many2one('crm.team', 'Sales Team', readonly=True)
    company_id = fields.Many2one('res.company', 'Company', readonly=True)
    
    revenue = fields.Float('Gross Revenue', readonly=True)
    revenue_net = fields.Float('Net Revenue', readonly=True)
    margin = fields.Float('Margin', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE or REPLACE VIEW %s as (
                SELECT
                    l.id as id,
                    s.date_order as date,
                    l.product_id as product_id,
                    t.categ_id as categ_id,
                    s.partner_id as partner_id,
                    s.user_id as user_id,
                    s.team_id as team_id,
                    s.company_id as company_id,
                    l.price_total as revenue,
                    l.price_subtotal as revenue_net,
                    l.margin as margin
                FROM sale_order_line l
                JOIN sale_order s ON (l.order_id = s.id)
                JOIN product_product p ON (l.product_id = p.id)
                JOIN product_template t ON (p.product_tmpl_id = t.id)
                WHERE s.state IN ('sale', 'done')
            )
        """ % self._table)

    @api.model
    def get_dashboard_data(self, period='this_month', start_date=None, end_date=None):
        today = date.today()
        start_dt = today
        end_dt = today
        

        if period == 'custom' and start_date and end_date:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        elif period == 'last_7_days':
            start_dt = today - timedelta(days=6)
        elif period == 'this_month':
            start_dt = today.replace(day=1)
            end_dt = (start_dt + relativedelta(months=1)) - timedelta(days=1)
        # elif period == 'last_month':
        #     end_dt = today.replace(day=1) - timedelta(days=1)
        #     start_dt = end_dt.replace(day=1)
        elif period == 'this_quarter':
            quarter_start_month = 3 * ((today.month - 1) // 3) + 1
            start_dt = today.replace(month=quarter_start_month, day=1)
            end_dt = (start_dt + relativedelta(months=3)) - timedelta(days=1)
        elif period == 'this_year':
            start_dt = today.replace(month=1, day=1)
            end_dt = today.replace(month=12, day=31)


        s_date = start_dt.strftime('%Y-%m-%d 00:00:00')
        e_date = end_dt.strftime('%Y-%m-%d 23:59:59')
        
        domain = [('date', '>=', s_date), ('date', '<=', e_date)]


        query = """
            SELECT date(date) as day_date, sum(revenue) as total_rev
            FROM retail_revenue_report
            WHERE date >= %s AND date <= %s
            GROUP BY date(date)
            ORDER BY date(date)
        """
        self.env.cr.execute(query, (s_date, e_date))
        query_result = self.env.cr.dictfetchall()
        data_map = {res['day_date']: res['total_rev'] for res in query_result if res['day_date']}

        labels = []
        values = []
        raw_dates = [] 

        curr = start_dt
        while curr <= end_dt:
            labels.append(curr.strftime('%d/%m'))
            values.append(data_map.get(curr, 0))
            raw_dates.append(curr.strftime('%Y-%m-%d'))
            
            curr += timedelta(days=1)


        total_revenue = sum(values)
        
        order_domain = [('date_order', '>=', s_date),
                        ('date_order', '<=', e_date),
                        ('state', 'in', ['sale', 'done'])]
        order_count = self.env['sale.order'].search_count(order_domain)
        avg_order_value = total_revenue / order_count if order_count else 0


        top_products_data = self._read_group(
            domain, 
            groupby=['product_id'], 
            aggregates=['revenue:sum'], 
            order='revenue:sum desc', 
            limit=5
        )
        top_products = [{'name': r[0].display_name, 'revenue': r[1]} for r in top_products_data]

        top_customers_data = self._read_group(
            domain, 
            groupby=['partner_id'], 
            aggregates=['revenue:sum'], 
            order='revenue:sum desc', 
            limit=5
        )
        top_customers = [{'name': r[0].name, 'revenue': r[1]} for r in top_customers_data]

        return {
            'labels': labels,
            'values': values,
            'raw_dates': raw_dates,
            'kpi': {
                'total_revenue': total_revenue, 
                'order_count': order_count, 
                'avg_order_value': avg_order_value
            },
            'top_products': top_products,
            'top_customers': top_customers,
            'period_info': f"{start_dt.strftime('%d/%m/%Y')} - {end_dt.strftime('%d/%m/%Y')}"
        }