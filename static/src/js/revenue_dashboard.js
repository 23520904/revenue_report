/** @odoo-module */
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadBundle } from "@web/core/assets";
import { Component, onWillStart, onMounted, useState, useRef } from "@odoo/owl";

export class RevenueDashboard extends Component {
  setup() {
    this.orm = useService("orm");
    this.action = useService("action");
    this.chartRef = useRef("chart");

    // Khởi tạo state
    this.state = useState({
      period: "this_month",
      date_start: new Date().toISOString().slice(0, 10), // Default today YYYY-MM-DD
      date_end: new Date().toISOString().slice(0, 10),
      kpi: { total_revenue: 0, order_count: 0, avg_order_value: 0 },
      top_products: [],
      top_customers: [],
      period_info: "",
      isLoading: true,
    });

    onWillStart(async () => {
      await loadBundle("web.chartjs_lib");
      await this.fetchData();
    });

    onMounted(() => {
      this.renderChart();
    });
  }

  async fetchData() {
    this.state.isLoading = true;
    try {
      const result = await this.orm.call(
        "retail.revenue.report",
        "get_dashboard_data",
        [],
        {
          period: this.state.period,
          start_date: this.state.date_start,
          end_date: this.state.date_end,
        }
      );

      this.chartData = {
        labels: result.labels,
        values: result.values,
        raw_dates: result.raw_dates,
      };

      Object.assign(this.state, {
        kpi: result.kpi,
        top_products: result.top_products,
        top_customers: result.top_customers,
        period_info: result.period_info,
        isLoading: false,
      });

      if (this.chartInstance) {
        this.renderChart();
      }
    } catch (e) {
      console.error("Error fetching dashboard data", e);
      this.state.isLoading = false;
    }
  }

  renderChart() {
    if (!this.chartRef.el) return;

    if (this.chartInstance) {
      this.chartInstance.destroy();
    }

    const ctx = this.chartRef.el.getContext("2d");
    const self = this;

    this.chartInstance = new Chart(ctx, {
      type: "line",
      data: {
        labels: this.chartData.labels,
        datasets: [
          {
            label: "Doanh thu (VND)",
            data: this.chartData.values,
            borderColor: "#71639e",
            backgroundColor: "rgba(113, 99, 158, 0.2)",
            fill: true,
            tension: 0.3,
            pointRadius: 6,
            pointHoverRadius: 8,
            cursor: "pointer",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        onClick: (e, activeEls) => {
          if (activeEls.length > 0) {
            const index = activeEls[0].index;
            self.onDrillDown(index);
          }
        },
        plugins: {
          legend: { position: "bottom" },
          tooltip: {
            callbacks: {
              label: function (context) {
                return new Intl.NumberFormat("vi-VN", {
                  style: "currency",
                  currency: "VND",
                }).format(context.raw);
              },
            },
          },
        },
        scales: {
          y: { beginAtZero: true },
        },
      },
    });
  }

  onDrillDown(index) {
    const clickedDate = this.chartData.raw_dates[index];

    if (clickedDate) {
      this.action.doAction({
        type: "ir.actions.act_window",
        name: `Chi tiết hóa đơn ngày ${clickedDate}`,
        res_model: "sale.order",
        view_mode: "list,form",
        target: "current",
        domain: [
          ["date_order", ">=", clickedDate + " 00:00:00"],
          ["date_order", "<=", clickedDate + " 23:59:59"],
          ["state", "in", ["sale", "done"]],
        ],
        views: [
          [false, "list"],
          [false, "form"],
        ],
      });
    }
  }

  async setPeriod(period) {
    this.state.period = period;
    if (period !== "custom") {
      await this.fetchData();
    }
  }

  async onDateChange(ev) {
    const { name, value } = ev.target;
    this.state[name] = value;

    if (
      this.state.period === "custom" &&
      this.state.date_start &&
      this.state.date_end
    ) {
      if (new Date(this.state.date_start) > new Date(this.state.date_end)) {
        return;
      }
      await this.fetchData();
    }
  }

  viewOrders() {
    this.action.doAction({
      type: "ir.actions.act_window",
      name: "Đơn hàng trong kỳ",
      res_model: "sale.order",

      views: [
        [false, "list"],
        [false, "form"],
      ],
      domain: [["state", "in", ["sale", "done"]]],
      target: "current",
    });
  }
}

RevenueDashboard.template = "revenue_report.RevenueDashboard";
registry
  .category("actions")
  .add("revenue_report.revenue_dashboard", RevenueDashboard);
