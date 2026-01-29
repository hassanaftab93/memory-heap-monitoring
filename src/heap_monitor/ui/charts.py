"""Chart creation for monitoring visualization with modern styling."""

from typing import List, Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .styles import CHART_THEME, COLORS


def create_monitoring_chart(df: pd.DataFrame, gc_events: List[dict]) -> go.Figure:
    """Create multi-panel monitoring chart with modern styling.

    Args:
        df: DataFrame with metrics history
        gc_events: List of GC event dicts

    Returns:
        Plotly Figure object
    """
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        subplot_titles=("", ""),
        row_heights=[0.6, 0.4]
    )

    # Panel 1: Heap Memory with gradient fill
    fig.add_trace(go.Scatter(
        x=df["elapsed_seconds"],
        y=df["JSHeapUsedSize_MB"],
        mode="lines",
        name="Used Heap",
        line=dict(color=COLORS["heap_used"], width=2.5, shape="spline"),
        fill="tozeroy",
        fillcolor="rgba(99, 179, 237, 0.15)",
        hovertemplate="<b>%{y:.2f} MB</b><extra>Used Heap</extra>"
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df["elapsed_seconds"],
        y=df["JSHeapTotalSize_MB"],
        mode="lines",
        name="Total Heap",
        line=dict(color=COLORS["heap_total"], width=1.5, dash="dot"),
        hovertemplate="<b>%{y:.2f} MB</b><extra>Total Heap</extra>"
    ), row=1, col=1)

    # Add GC event markers as scatter points
    if gc_events:
        gc_times = [gc["time"] for gc in gc_events]
        # Find heap values at GC times
        gc_values = []
        for t in gc_times:
            closest_idx = (df["elapsed_seconds"] - t).abs().idxmin()
            gc_values.append(df.loc[closest_idx, "JSHeapUsedSize_MB"])

        fig.add_trace(go.Scatter(
            x=gc_times,
            y=gc_values,
            mode="markers",
            name="GC Event",
            marker=dict(
                color=COLORS["gc_event"],
                size=12,
                symbol="diamond",
                line=dict(color="white", width=2)
            ),
            hovertemplate="<b>GC Event</b><br>Reclaimed: %{text}<extra></extra>",
            text=[f"{gc['reclaimed_mb']:.1f} MB" for gc in gc_events]
        ), row=1, col=1)

    # Panel 2: DOM Nodes & Event Listeners
    fig.add_trace(go.Scatter(
        x=df["elapsed_seconds"],
        y=df["dom_nodes"],
        mode="lines",
        name="DOM Nodes",
        line=dict(color=COLORS["dom_nodes"], width=2, shape="spline"),
        fill="tozeroy",
        fillcolor="rgba(183, 148, 244, 0.1)",
        yaxis="y3",
        hovertemplate="<b>%{y:,}</b><extra>DOM Nodes</extra>"
    ), row=2, col=1)

    fig.add_trace(go.Scatter(
        x=df["elapsed_seconds"],
        y=df["JSEventListeners"],
        mode="lines",
        name="Listeners",
        line=dict(color=COLORS["listeners"], width=2, shape="spline"),
        yaxis="y4",
        hovertemplate="<b>%{y:,}</b><extra>Event Listeners</extra>"
    ), row=2, col=1)

    # Apply modern theme
    fig.update_layout(
        height=450,
        margin=dict(l=20, r=20, t=40, b=20),
        hovermode="x unified",
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(30, 37, 54, 0.8)",
            bordercolor="#2d3748",
            borderwidth=1,
            font=dict(color="#a0aec0", size=11)
        ),
        paper_bgcolor=CHART_THEME["paper_bgcolor"],
        plot_bgcolor=CHART_THEME["plot_bgcolor"],
        font=CHART_THEME["font"],
    )

    # Update axes styling
    fig.update_xaxes(
        gridcolor="rgba(45, 55, 72, 0.3)",
        linecolor="#2d3748",
        tickfont=dict(color="#718096", size=10),
        title_text="Time (seconds)",
        title_font=dict(color="#a0aec0", size=11),
        row=2, col=1
    )

    fig.update_yaxes(
        gridcolor="rgba(45, 55, 72, 0.3)",
        linecolor="#2d3748",
        tickfont=dict(color="#718096", size=10),
        title_text="Memory (MB)",
        title_font=dict(color="#a0aec0", size=11),
        row=1, col=1
    )

    fig.update_yaxes(
        gridcolor="rgba(45, 55, 72, 0.3)",
        linecolor="#2d3748",
        tickfont=dict(color="#718096", size=10),
        title_text="Count",
        title_font=dict(color="#a0aec0", size=11),
        row=2, col=1
    )

    # Add subtle annotations
    fig.add_annotation(
        text="HEAP MEMORY",
        xref="paper", yref="paper",
        x=0, y=1.0,
        showarrow=False,
        font=dict(color="#718096", size=10),
        xanchor="left"
    )

    fig.add_annotation(
        text="DOM & LISTENERS",
        xref="paper", yref="paper",
        x=0, y=0.38,
        showarrow=False,
        font=dict(color="#718096", size=10),
        xanchor="left"
    )

    return fig


def create_sparkline(values: List[float], color: str = "#63b3ed") -> go.Figure:
    """Create a minimal sparkline chart.

    Args:
        values: List of values to plot
        color: Line color

    Returns:
        Plotly Figure object
    """
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        y=values,
        mode="lines",
        line=dict(color=color, width=1.5, shape="spline"),
        fill="tozeroy",
        fillcolor=f"rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.1)",
        hoverinfo="none"
    ))

    fig.update_layout(
        height=40,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False)
    )

    return fig


def create_gauge_chart(value: float, max_value: float = 100, title: str = "") -> go.Figure:
    """Create a gauge chart for scores/percentages.

    Args:
        value: Current value
        max_value: Maximum value
        title: Chart title

    Returns:
        Plotly Figure object
    """
    # Determine color based on value percentage
    pct = value / max_value
    if pct <= 0.3:
        color = COLORS["success"]
    elif pct <= 0.6:
        color = COLORS["warning"]
    else:
        color = COLORS["danger"]

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title, "font": {"color": "#a0aec0", "size": 12}},
        number={"font": {"color": "#f7fafc", "size": 24}},
        gauge={
            "axis": {
                "range": [0, max_value],
                "tickcolor": "#718096",
                "tickfont": {"color": "#718096", "size": 10}
            },
            "bar": {"color": color},
            "bgcolor": "#1a1f2e",
            "borderwidth": 0,
            "steps": [
                {"range": [0, max_value * 0.3], "color": "rgba(72, 187, 120, 0.2)"},
                {"range": [max_value * 0.3, max_value * 0.6], "color": "rgba(236, 201, 75, 0.2)"},
                {"range": [max_value * 0.6, max_value], "color": "rgba(252, 129, 129, 0.2)"}
            ],
            "threshold": {
                "line": {"color": "#f7fafc", "width": 2},
                "thickness": 0.8,
                "value": value
            }
        }
    ))

    fig.update_layout(
        height=180,
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#a0aec0"}
    )

    return fig


def create_object_breakdown_chart(object_stats: dict) -> go.Figure:
    """Create a horizontal bar chart for object breakdown.

    Args:
        object_stats: Dict mapping object type to count

    Returns:
        Plotly Figure object
    """
    # Sort by count
    sorted_stats = sorted(object_stats.items(), key=lambda x: x[1], reverse=True)[:10]

    types = [s[0] for s in sorted_stats]
    counts = [s[1] for s in sorted_stats]

    # Color gradient
    colors = [
        f"rgba(99, 179, 237, {0.9 - i * 0.07})"
        for i in range(len(types))
    ]

    fig = go.Figure(go.Bar(
        x=counts,
        y=types,
        orientation="h",
        marker=dict(
            color=colors,
            line=dict(color="#2d3748", width=1)
        ),
        hovertemplate="<b>%{y}</b>: %{x:,}<extra></extra>"
    ))

    fig.update_layout(
        height=300,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#a0aec0", "size": 11},
        xaxis=dict(
            gridcolor="rgba(45, 55, 72, 0.3)",
            tickfont=dict(color="#718096")
        ),
        yaxis=dict(
            tickfont=dict(color="#a0aec0"),
            autorange="reversed"
        ),
        bargap=0.3
    )

    return fig
