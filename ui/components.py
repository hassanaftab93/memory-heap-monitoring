"""Modern UI components for the heap monitor."""

from typing import Optional, List
import streamlit as st


def render_header():
    """Render the modern app header."""
    st.markdown("""
        <div class="main-header">
            <h1>🔍 Heap Memory Monitor</h1>
            <p>Real-time browser memory analysis and leak detection</p>
        </div>
    """, unsafe_allow_html=True)


def render_metric_card(
    label: str,
    value: str,
    delta: Optional[str] = None,
    delta_type: str = "neutral",
    status: str = "default",
    icon: str = ""
):
    """Render a modern metric card.

    Args:
        label: Metric label
        value: Metric value
        delta: Change value (optional)
        delta_type: "positive", "negative", or "neutral"
        status: "healthy", "warning", "danger", or "default"
        icon: Emoji icon (optional)
    """
    delta_html = ""
    if delta:
        delta_class = delta_type
        arrow = "↑" if delta_type == "positive" else "↓" if delta_type == "negative" else "→"
        delta_html = f'<div class="metric-delta {delta_class}">{arrow} {delta}</div>'

    icon_html = f'<span style="font-size: 1.5rem; margin-right: 0.5rem;">{icon}</span>' if icon else ""

    st.markdown(f"""
        <div class="metric-card {status}">
            <div class="metric-label">{icon_html}{label}</div>
            <div class="metric-value">{value}</div>
            {delta_html}
        </div>
    """, unsafe_allow_html=True)


def render_health_gauge(score: int, risk_level: str):
    """Render a circular health score gauge.

    Args:
        score: Score from 0-100 (higher = more issues)
        risk_level: "low", "medium", "high", or "critical"
    """
    # Invert score for display (0 = bad, 100 = good)
    display_score = 100 - score

    # Determine color based on risk
    colors = {
        "low": "#48bb78",
        "medium": "#ecc94b",
        "high": "#ed8936",
        "critical": "#fc8181"
    }
    color = colors.get(risk_level, "#63b3ed")

    # Status text
    status_text = {
        "low": "HEALTHY",
        "medium": "CAUTION",
        "high": "WARNING",
        "critical": "CRITICAL"
    }
    status = status_text.get(risk_level, "UNKNOWN")

    st.markdown(f"""
        <div class="health-gauge">
            <div class="gauge-circle" style="--score: {display_score}; background: conic-gradient({color} 0deg, {color} {display_score * 3.6}deg, #1a1f2e {display_score * 3.6}deg);">
                <div class="gauge-inner">
                    <div class="gauge-score" style="color: {color}">{score}</div>
                    <div class="gauge-label">LEAK SCORE</div>
                </div>
            </div>
            <div class="status-badge {risk_level}" style="margin-top: 0.5rem;">
                <span>●</span> {status}
            </div>
        </div>
    """, unsafe_allow_html=True)


def render_status_badge(status: str, text: str):
    """Render a status badge.

    Args:
        status: "healthy", "warning", "danger", or "critical"
        text: Badge text
    """
    st.markdown(f"""
        <span class="status-badge {status}">
            <span>●</span> {text}
        </span>
    """, unsafe_allow_html=True)


def render_section_header(title: str, icon: str = ""):
    """Render a section header with icon."""
    st.markdown(f"""
        <div class="section-header">
            <span class="icon">{icon}</span>
            <h3>{title}</h3>
        </div>
    """, unsafe_allow_html=True)


def render_info_card(message: str, card_type: str = "info"):
    """Render an info card.

    Args:
        message: Card message
        card_type: "success", "warning", "error", or "info"
    """
    icons = {
        "success": "✅",
        "warning": "⚠️",
        "error": "❌",
        "info": "ℹ️"
    }
    icon = icons.get(card_type, "ℹ️")

    st.markdown(f"""
        <div class="info-card {card_type}">
            <span style="margin-right: 0.5rem;">{icon}</span>
            {message}
        </div>
    """, unsafe_allow_html=True)


def render_recommendation(text: str, icon: str = "💡"):
    """Render a recommendation card."""
    st.markdown(f"""
        <div class="recommendation">
            <span class="icon">{icon}</span>
            <span class="text">{text}</span>
        </div>
    """, unsafe_allow_html=True)


def render_monitoring_status(is_active: bool, elapsed: float = 0):
    """Render the monitoring status indicator."""
    if is_active:
        st.markdown(f"""
            <div class="monitoring-active">
                Monitoring Active • {elapsed:.1f}s
            </div>
        """, unsafe_allow_html=True)


def render_metrics_row(metrics: List[dict]):
    """Render a row of metric cards.

    Args:
        metrics: List of metric dicts with keys: label, value, delta, delta_type, status, icon
    """
    cols = st.columns(len(metrics))
    for i, metric in enumerate(metrics):
        with cols[i]:
            render_metric_card(
                label=metric.get("label", ""),
                value=metric.get("value", ""),
                delta=metric.get("delta"),
                delta_type=metric.get("delta_type", "neutral"),
                status=metric.get("status", "default"),
                icon=metric.get("icon", "")
            )


def render_progress_bar(value: float, max_value: float, label: str, color: str = "blue"):
    """Render a custom progress bar with label."""
    percentage = (value / max_value * 100) if max_value > 0 else 0

    color_map = {
        "blue": "#63b3ed",
        "green": "#48bb78",
        "yellow": "#ecc94b",
        "red": "#fc8181",
        "purple": "#b794f4"
    }
    bar_color = color_map.get(color, color)

    st.markdown(f"""
        <div style="margin-bottom: 1rem;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">
                <span style="color: #a0aec0; font-size: 0.85rem;">{label}</span>
                <span style="color: #f7fafc; font-size: 0.85rem; font-weight: 600;">{value:.1f}/{max_value:.0f}</span>
            </div>
            <div style="background: #1a1f2e; border-radius: 8px; height: 8px; overflow: hidden;">
                <div style="background: {bar_color}; width: {percentage}%; height: 100%; border-radius: 8px; transition: width 0.3s ease;"></div>
            </div>
        </div>
    """, unsafe_allow_html=True)


def render_trend_indicator(trend: str, value: float):
    """Render a trend indicator with arrow and value."""
    if trend == "growing":
        arrow = "↑"
        color = "#fc8181"
        text = f"+{value:.2f} MB/min"
    elif trend == "shrinking":
        arrow = "↓"
        color = "#48bb78"
        text = f"{value:.2f} MB/min"
    else:
        arrow = "→"
        color = "#a0aec0"
        text = "Stable"

    st.markdown(f"""
        <div style="display: inline-flex; align-items: center; gap: 0.5rem; padding: 0.5rem 1rem; background: rgba(99, 179, 237, 0.1); border-radius: 8px;">
            <span style="color: {color}; font-size: 1.25rem;">{arrow}</span>
            <span style="color: {color}; font-weight: 600;">{text}</span>
        </div>
    """, unsafe_allow_html=True)


def render_stat_card(label: str, value: str, sublabel: str = "", color: str = "blue"):
    """Render a compact stat card."""
    color_map = {
        "blue": "#63b3ed",
        "green": "#48bb78",
        "yellow": "#ecc94b",
        "red": "#fc8181",
        "purple": "#b794f4"
    }
    accent = color_map.get(color, color)

    st.markdown(f"""
        <div style="background: #1e2536; border: 1px solid #2d3748; border-radius: 12px; padding: 1rem; border-left: 3px solid {accent};">
            <div style="color: #718096; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.5px;">{label}</div>
            <div style="color: #f7fafc; font-size: 1.5rem; font-weight: 700; margin: 0.25rem 0;">{value}</div>
            <div style="color: #a0aec0; font-size: 0.8rem;">{sublabel}</div>
        </div>
    """, unsafe_allow_html=True)
