"""UI components for the heap memory monitor."""

from .charts import (
    create_monitoring_chart,
    create_sparkline,
    create_gauge_chart,
    create_object_breakdown_chart,
)
from .tabs import render_analysis_tabs
from .styles import CUSTOM_CSS, CHART_THEME, COLORS
from .components import (
    render_header,
    render_metric_card,
    render_health_gauge,
    render_status_badge,
    render_section_header,
    render_info_card,
    render_recommendation,
    render_monitoring_status,
    render_metrics_row,
    render_progress_bar,
    render_trend_indicator,
    render_stat_card,
)

__all__ = [
    # Charts
    "create_monitoring_chart",
    "create_sparkline",
    "create_gauge_chart",
    "create_object_breakdown_chart",
    # Tabs
    "render_analysis_tabs",
    # Styles
    "CUSTOM_CSS",
    "CHART_THEME",
    "COLORS",
    # Components
    "render_header",
    "render_metric_card",
    "render_health_gauge",
    "render_status_badge",
    "render_section_header",
    "render_info_card",
    "render_recommendation",
    "render_monitoring_status",
    "render_metrics_row",
    "render_progress_bar",
    "render_trend_indicator",
    "render_stat_card",
]
