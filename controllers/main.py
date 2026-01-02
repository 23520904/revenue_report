from odoo import http
from odoo.http import request

class RevenueDashboardController(http.Controller):

    @http.route('/revenue_report/get_chart_data', type='json', auth='user')
    def get_chart_data(self, period='this_month', start_date=None, end_date=None):
        result = request.env['retail.revenue.report'].get_dashboard_data(
            period=period, 
            start_date=start_date, 
            end_date=end_date
        )
        
        return result