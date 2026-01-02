# -*- coding: utf-8 -*-
{
    'name': "Retail Revenue Report",
    'summary': "Báo cáo doanh thu và KPI bán lẻ",
    'description': """
        Module báo cáo doanh thu Odoo 19:
        - Dashboard Real-time (OWL)
        - Phân tích Pivot/Graph
        - Quản lý KPI nhân viên
    """,
    'author': "IS336.Q11 Nhóm 11",
    'category': 'Sales/Reporting',
    'version': '1.0',
    'depends': ['base', 'sale_management', 'web'],
    'data': [
        'security/ir.model.access.csv',
        'views/revenue_report_views.xml',
        'views/sales_target_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'revenue_report/static/src/xml/revenue_dashboard.xml',
            'revenue_report/static/src/js/revenue_dashboard.js',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}