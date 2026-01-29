"""Analysis tabs rendering for the Streamlit UI with modern styling."""

from typing import List, Optional, Dict

import pandas as pd
import streamlit as st

from heap_monitor.analysis import (
    calculate_correlations,
    get_leak_summary,
)
from heap_monitor.utils import bytes_to_mb
from .styles import COLORS


def render_analysis_tabs(
    df: pd.DataFrame,
    all_annotations: List[dict],
    object_stats: dict,
    object_details: dict,
    prev_obj_stats: Optional[dict],
    gc_events: List[dict],
    event_listeners: List[dict],
    documents: List[dict],
    detached_nodes: dict,
    allocation_stats: dict,
    metrics_entry: dict,
    # New data parameters
    leak_score: Optional[dict] = None,
    memory_trend: Optional[dict] = None,
    timer_info: Optional[dict] = None,
    network_stats: Optional[dict] = None,
    dom_analysis: Optional[dict] = None,
    closure_info: Optional[dict] = None,
    retainer_info: Optional[dict] = None,
    framework_info: Optional[dict] = None,
    console_warnings: Optional[List[dict]] = None,
    snapshot_comparison: Optional[dict] = None,
):
    """Render the analysis tabs section with modern styling."""
    # Show leak score summary at the top if available
    if leak_score:
        _render_leak_score_header(leak_score)

    # Create tabbed navigation with modern icons
    st.markdown("""
        <div style="color: #718096; font-size: 0.8rem; text-transform: uppercase;
                    letter-spacing: 1px; margin: 1.5rem 0 0.75rem 0; font-weight: 600;">
            Core Analysis
        </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs([
        "🎯 Leak Score",
        "📈 Memory Trends",
        "🔍 Why Changed",
        "📦 Objects",
    ])

    with tab1:
        _render_leak_score_tab(leak_score, memory_trend)

    with tab2:
        _render_memory_trends_tab(df, memory_trend)

    with tab3:
        _render_memory_change_tab(df, all_annotations)

    with tab4:
        _render_object_breakdown_tab(
            object_stats, object_details, prev_obj_stats, allocation_stats
        )

    st.markdown("""
        <div style="color: #718096; font-size: 0.8rem; text-transform: uppercase;
                    letter-spacing: 1px; margin: 1.5rem 0 0.75rem 0; font-weight: 600;">
            Deep Dive
        </div>
    """, unsafe_allow_html=True)

    tab5, tab6, tab7, tab8 = st.tabs([
        "🗑️ GC Events",
        "⏱️ Timers",
        "🌐 Network",
        "🏗️ DOM Size",
    ])

    with tab5:
        _render_gc_events_tab(gc_events)

    with tab6:
        _render_timers_tab(timer_info)

    with tab7:
        _render_network_tab(network_stats)

    with tab8:
        _render_dom_size_tab(dom_analysis)

    st.markdown("""
        <div style="color: #718096; font-size: 0.8rem; text-transform: uppercase;
                    letter-spacing: 1px; margin: 1.5rem 0 0.75rem 0; font-weight: 600;">
            Leak Detection
        </div>
    """, unsafe_allow_html=True)

    tab9, tab10, tab11, tab12 = st.tabs([
        "🔗 Retainers",
        "📎 Closures",
        "⚛️ Framework",
        "⚠️ Warnings",
    ])

    with tab9:
        _render_retainers_tab(retainer_info, detached_nodes)

    with tab10:
        _render_closures_tab(closure_info)

    with tab11:
        _render_framework_tab(framework_info)

    with tab12:
        _render_warnings_tab(console_warnings, event_listeners, documents, metrics_entry)


def _render_leak_score_header(leak_score: dict):
    """Render the modern leak score summary at the top."""
    score = leak_score.get("overall_score", 0)
    risk = leak_score.get("risk_level", "unknown")

    # Color mapping
    colors = {
        "critical": ("#fc8181", "rgba(252, 129, 129, 0.15)"),
        "high": ("#ed8936", "rgba(237, 137, 54, 0.15)"),
        "medium": ("#ecc94b", "rgba(236, 201, 75, 0.15)"),
        "low": ("#48bb78", "rgba(72, 187, 120, 0.15)")
    }
    color, bg = colors.get(risk, ("#63b3ed", "rgba(99, 179, 237, 0.15)"))

    status_text = {
        "critical": "CRITICAL - Immediate action required",
        "high": "WARNING - Likely memory leak detected",
        "medium": "CAUTION - Monitor closely",
        "low": "HEALTHY - No issues detected"
    }

    st.markdown(f"""
        <div style="background: {bg}; border: 1px solid {color}40; border-radius: 12px;
                    padding: 1rem 1.5rem; margin-bottom: 1rem; display: flex;
                    align-items: center; justify-content: space-between;">
            <div>
                <div style="color: {color}; font-weight: 600; font-size: 0.85rem;
                            text-transform: uppercase; letter-spacing: 0.5px;">
                    {status_text.get(risk, "Unknown Status")}
                </div>
                <div style="color: #a0aec0; font-size: 0.8rem; margin-top: 0.25rem;">
                    {get_leak_summary(leak_score)}
                </div>
            </div>
            <div style="text-align: center;">
                <div style="font-size: 2rem; font-weight: 700; color: {color};">{score}</div>
                <div style="color: #718096; font-size: 0.7rem; text-transform: uppercase;">Leak Score</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


def _render_leak_score_tab(leak_score: Optional[dict], memory_trend: Optional[dict]):
    """Render the detailed leak score breakdown with modern styling."""
    if not leak_score:
        _render_empty_state("Leak score will be calculated after collecting more data...")
        return

    # Score factors as progress bars
    factors = leak_score.get("factors", [])
    if factors:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin-bottom: 1rem;">Score Breakdown</div>
        """, unsafe_allow_html=True)

        for factor in factors:
            score = factor.get("score", 0)
            max_score = factor.get("max", 100)
            name = factor.get("name", "Unknown")
            detail = factor.get("detail", "")

            pct = (score / max_score * 100) if max_score > 0 else 0

            # Color based on severity
            if pct > 60:
                bar_color = COLORS["danger"]
            elif pct > 30:
                bar_color = COLORS["warning"]
            else:
                bar_color = COLORS["success"]

            st.markdown(f"""
                <div style="margin-bottom: 1rem;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">
                        <span style="color: #a0aec0; font-size: 0.85rem;">{name}</span>
                        <span style="color: #f7fafc; font-size: 0.85rem; font-weight: 600;">{score}/{max_score}</span>
                    </div>
                    <div style="background: #1a1f2e; border-radius: 8px; height: 8px; overflow: hidden;">
                        <div style="background: {bar_color}; width: {pct}%; height: 100%;
                                    border-radius: 8px; transition: width 0.3s ease;"></div>
                    </div>
                    <div style="color: #718096; font-size: 0.75rem; margin-top: 0.25rem;">{detail}</div>
                </div>
            """, unsafe_allow_html=True)

    # Recommendations
    recommendations = leak_score.get("recommendations", [])
    if recommendations:
        st.markdown("""
            <div style="color: #b794f4; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">
                💡 Recommendations
            </div>
        """, unsafe_allow_html=True)

        for rec in recommendations:
            st.markdown(f"""
                <div class="recommendation">
                    <span class="icon">→</span>
                    <span class="text">{rec}</span>
                </div>
            """, unsafe_allow_html=True)


def _render_memory_trends_tab(df: pd.DataFrame, memory_trend: Optional[dict]):
    """Render memory trend analysis with modern styling."""
    if memory_trend is None:
        memory_trend = {}

    # Trend metrics in cards
    col1, col2, col3 = st.columns(3)

    trend = memory_trend.get("trend", "unknown")
    trend_config = {
        "growing": ("📈", COLORS["danger"], "Growing"),
        "shrinking": ("📉", COLORS["success"], "Shrinking"),
        "stable": ("➡️", COLORS["info"], "Stable"),
    }
    icon, color, label = trend_config.get(trend, ("❓", "#718096", "Unknown"))

    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Trend</div>
                <div class="metric-value" style="color: {color};">{icon} {label}</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        rate = memory_trend.get("slope_mb_per_minute", 0)
        rate_color = COLORS["danger"] if rate > 0.5 else COLORS["success"] if rate < -0.1 else "#a0aec0"
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Growth Rate</div>
                <div class="metric-value" style="color: {rate_color};">{rate:+.2f} MB/min</div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        confidence = memory_trend.get("confidence", "low")
        conf_colors = {"high": COLORS["success"], "medium": COLORS["warning"], "low": "#718096"}
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Confidence</div>
                <div class="metric-value" style="color: {conf_colors.get(confidence, '#718096')};">
                    {confidence.title()}
                </div>
            </div>
        """, unsafe_allow_html=True)

    # Time to threshold prediction
    threshold_info = memory_trend.get("estimated_time_to_threshold")
    if threshold_info:
        st.markdown(f"""
            <div class="info-card warning">
                <span style="margin-right: 0.5rem;">⏰</span>
                At current rate, heap will reach <strong>{threshold_info['threshold_mb']}MB</strong>
                in approximately <strong>{threshold_info['formatted']}</strong>
            </div>
        """, unsafe_allow_html=True)

    # Statistics
    if len(df) > 0 and "JSHeapUsedSize_MB" in df.columns:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Statistics</div>
        """, unsafe_allow_html=True)

        heap_values = df["JSHeapUsedSize_MB"]
        cols = st.columns(4)
        stats = [
            ("Min", f"{heap_values.min():.2f} MB", COLORS["success"]),
            ("Max", f"{heap_values.max():.2f} MB", COLORS["danger"]),
            ("Mean", f"{heap_values.mean():.2f} MB", COLORS["primary"]),
            ("Std Dev", f"{heap_values.std():.2f} MB", COLORS["secondary"]),
        ]

        for col, (label, value, color) in zip(cols, stats):
            with col:
                st.markdown(f"""
                    <div style="background: #1e2536; border-left: 3px solid {color};
                                border-radius: 8px; padding: 0.75rem;">
                        <div style="color: #718096; font-size: 0.7rem; text-transform: uppercase;">{label}</div>
                        <div style="color: #f7fafc; font-size: 1.1rem; font-weight: 600;">{value}</div>
                    </div>
                """, unsafe_allow_html=True)


def _render_memory_change_tab(df: pd.DataFrame, all_annotations: List[dict]):
    """Render the 'Why Memory Changed' tab with modern styling."""
    if all_annotations:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin-bottom: 1rem;">Recent Memory Changes</div>
        """, unsafe_allow_html=True)

        for ann in reversed(all_annotations[-10:]):
            change = ann["heap_change_mb"]
            is_increase = change > 0
            color = COLORS["danger"] if is_increase else COLORS["success"]
            icon = "📈" if is_increase else "📉"

            st.markdown(f"""
                <div style="background: #1e2536; border: 1px solid #2d3748; border-radius: 8px;
                            padding: 0.75rem; margin-bottom: 0.5rem;">
                    <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
                        <span>{icon}</span>
                        <span style="color: {color}; font-weight: 600;">{change:+.2f} MB</span>
                        <span style="color: #718096; font-size: 0.8rem;">at {ann['time']:.1f}s</span>
                    </div>
            """, unsafe_allow_html=True)

            for reason in ann["reasons"]:
                st.markdown(f"""
                    <div style="color: #a0aec0; font-size: 0.85rem; padding-left: 1.5rem;">• {reason}</div>
                """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)
    else:
        _render_empty_state("No significant memory changes detected yet.")

    # Memory leak detection
    if len(df) > 10:
        recent_trend = df["JSHeapUsedSize_MB"].tail(10).diff().mean()
        if recent_trend > 0.1:
            st.markdown(f"""
                <div class="info-card warning">
                    <span style="margin-right: 0.5rem;">⚠️</span>
                    <strong>Potential Memory Leak</strong>: Heap is consistently growing (+{recent_trend:.2f} MB/sample)
                </div>
            """, unsafe_allow_html=True)
        elif recent_trend < -0.1:
            st.markdown(f"""
                <div class="info-card success">
                    <span style="margin-right: 0.5rem;">✅</span>
                    Memory is being released ({recent_trend:.2f} MB/sample)
                </div>
            """, unsafe_allow_html=True)

    # Correlations
    correlations = calculate_correlations(df)
    if correlations:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">
                What correlates with heap size
            </div>
        """, unsafe_allow_html=True)

        for corr in correlations[:5]:
            corr_val = corr["correlation"]
            if corr_val > 0.4:
                color = COLORS["success"]
            elif corr_val > 0:
                color = COLORS["warning"]
            else:
                color = COLORS["danger"]

            st.markdown(f"""
                <div style="display: flex; align-items: center; gap: 0.75rem;
                            padding: 0.5rem 0; border-bottom: 1px solid #2d3748;">
                    <div style="background: {color}; width: 8px; height: 8px; border-radius: 50%;"></div>
                    <div style="flex: 1;">
                        <span style="color: #f7fafc; font-weight: 500;">{corr['metric']}</span>
                        <span style="color: #718096; margin-left: 0.5rem;">{corr['interpretation']}</span>
                    </div>
                    <div style="color: {color}; font-weight: 600;">{corr_val:.2f}</div>
                </div>
            """, unsafe_allow_html=True)


def _render_object_breakdown_tab(
    object_stats: dict,
    object_details: dict,
    prev_obj_stats: Optional[dict],
    allocation_stats: dict
):
    """Render the 'Object Breakdown' tab with modern styling."""
    if object_stats:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin-bottom: 1rem;">Heap Object Counts</div>
        """, unsafe_allow_html=True)

        for obj_type, count in sorted(object_stats.items(), key=lambda x: -x[1]):
            prev_count = prev_obj_stats.get(obj_type, count) if prev_obj_stats else count
            change = count - prev_count

            if change > 0:
                change_str = f"+{change:,}"
                change_color = COLORS["danger"]
            elif change < 0:
                change_str = f"{change:,}"
                change_color = COLORS["success"]
            else:
                change_str = "—"
                change_color = "#718096"

            with st.expander(f"**{obj_type}**: {count:,}"):
                st.markdown(f"""
                    <div style="display: flex; gap: 1rem; margin-bottom: 1rem;">
                        <div style="background: #1a1f2e; padding: 0.5rem 1rem; border-radius: 8px;">
                            <span style="color: #718096; font-size: 0.75rem;">Count</span>
                            <div style="color: #f7fafc; font-weight: 600;">{count:,}</div>
                        </div>
                        <div style="background: #1a1f2e; padding: 0.5rem 1rem; border-radius: 8px;">
                            <span style="color: #718096; font-size: 0.75rem;">Change</span>
                            <div style="color: {change_color}; font-weight: 600;">{change_str}</div>
                        </div>
                    </div>
                """, unsafe_allow_html=True)

                details = object_details.get(obj_type, [])
                _render_object_details(obj_type, details)

        if allocation_stats and allocation_stats.get("by_type"):
            st.markdown("""
                <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">
                    Recent Allocations by Source
                </div>
            """, unsafe_allow_html=True)

            alloc_data = []
            for func_name, stats in sorted(
                allocation_stats["by_type"].items(),
                key=lambda x: -x[1]["size"]
            )[:15]:
                alloc_data.append({
                    "Source": func_name[:50],
                    "Size": f"{bytes_to_mb(stats['size']):.2f} MB",
                    "Count": stats["count"]
                })
            if alloc_data:
                st.dataframe(
                    pd.DataFrame(alloc_data),
                    use_container_width=True,
                    hide_index=True
                )
    else:
        _render_empty_state("Collecting object statistics...")


def _render_object_details(obj_type: str, details: list):
    """Render details for a specific object type."""
    if not details:
        st.caption("No details available")
        return

    if obj_type == "Functions":
        func_data = []
        native_count = 0
        for i, fn in enumerate(details):
            if fn.get("isNative"):
                native_count += 1
            else:
                func_data.append({
                    "#": i + 1,
                    "Name": fn.get("name", "(anonymous)"),
                    "Preview": fn.get("preview", "")[:60]
                })

        if native_count > 0:
            st.caption(f"+ {native_count} native functions (built-in)")

        if func_data:
            st.dataframe(
                pd.DataFrame(func_data[:50]),
                use_container_width=True,
                hide_index=True,
                height=min(300, 35 + len(func_data[:50]) * 35)
            )
            if len(details) > 50:
                st.caption(f"Showing 50 of {len(details)} functions")

    elif obj_type == "Arrays":
        arr_data = [
            {"#": i + 1, "Length": arr.get("length", 0), "Preview": arr.get("preview", "")}
            for i, arr in enumerate(details[:50])
        ]
        if arr_data:
            st.dataframe(
                pd.DataFrame(arr_data),
                use_container_width=True,
                hide_index=True,
                height=min(300, 35 + len(arr_data) * 35)
            )

    elif obj_type == "Promises":
        st.caption(f"{len(details)} promises in memory")
        if len(details) > 20:
            st.warning("High number of promises may indicate unresolved async operations")

    else:
        if details:
            st.dataframe(
                pd.DataFrame(details[:50]),
                use_container_width=True,
                hide_index=True
            )


def _render_gc_events_tab(gc_events: List[dict]):
    """Render the 'GC Events' tab with modern styling."""
    if gc_events:
        col1, col2 = st.columns(2)

        total_reclaimed = sum(gc["reclaimed_mb"] for gc in gc_events)

        with col1:
            st.markdown(f"""
                <div class="metric-card healthy">
                    <div class="metric-label">Total Reclaimed</div>
                    <div class="metric-value">{total_reclaimed:.2f} MB</div>
                </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">GC Cycles</div>
                    <div class="metric-value">{len(gc_events)}</div>
                </div>
            """, unsafe_allow_html=True)

        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Event Log</div>
        """, unsafe_allow_html=True)

        gc_log_data = [
            {
                "#": i + 1,
                "Time (s)": f"{gc['time']:.1f}",
                "Reclaimed (MB)": f"{gc['reclaimed_mb']:.2f}",
            }
            for i, gc in enumerate(gc_events)
        ]

        gc_df = pd.DataFrame(gc_log_data).iloc[::-1].reset_index(drop=True)
        st.dataframe(
            gc_df,
            use_container_width=True,
            hide_index=True,
            height=min(400, 35 + len(gc_events) * 35)
        )
    else:
        _render_empty_state("No garbage collection events detected yet.")


def _render_timers_tab(timer_info: Optional[dict]):
    """Render the 'Timers' tab with modern styling."""
    if not timer_info:
        _render_empty_state("Timer tracking data not available.")
        return

    col1, col2, col3 = st.columns(3)

    with col1:
        intervals = timer_info.get("total_intervals", 0)
        color = COLORS["warning"] if intervals > 10 else COLORS["success"]
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Intervals</div>
                <div class="metric-value" style="color: {color};">{intervals}</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        timeouts = timer_info.get("total_timeouts", 0)
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Timeouts</div>
                <div class="metric-value">{timeouts}</div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        frames = timer_info.get("total_animation_frames", 0)
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Animation Frames</div>
                <div class="metric-value">{frames}</div>
            </div>
        """, unsafe_allow_html=True)

    # Potential leaks
    leaks = timer_info.get("potential_leaks", [])
    if leaks:
        st.markdown(f"""
            <div class="info-card warning">
                <span style="margin-right: 0.5rem;">⚠️</span>
                <strong>{len(leaks)} potential timer leak(s) detected!</strong>
            </div>
        """, unsafe_allow_html=True)

        for leak in leaks:
            st.markdown(f"""
                <div class="recommendation">
                    <span class="icon">⚡</span>
                    <span class="text"><strong>{leak.get('variable')}</strong>: {leak.get('reason')}</span>
                </div>
            """, unsafe_allow_html=True)

    # Timer details
    intervals = timer_info.get("intervals", [])
    if intervals:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Detected Intervals</div>
        """, unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(intervals), use_container_width=True, hide_index=True)


def _render_network_tab(network_stats: Optional[dict]):
    """Render the 'Network' tab with modern styling."""
    if not network_stats:
        _render_empty_state("Network tracking data not available.")
        return

    col1, col2 = st.columns(2)

    with col1:
        total = network_stats.get("total_requests", 0)
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Total Requests</div>
                <div class="metric-value">{total}</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        total_bytes = network_stats.get("total_downloaded_bytes", 0)
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Downloaded</div>
                <div class="metric-value">{total_bytes / (1024*1024):.2f} MB</div>
            </div>
        """, unsafe_allow_html=True)

    # By type
    by_type = network_stats.get("requests_by_type", {})
    if by_type:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Requests by Type</div>
        """, unsafe_allow_html=True)
        type_data = [
            {
                "Type": t,
                "Count": d.get("count", 0),
                "Size (KB)": f"{d.get('size', 0)/1024:.1f}"
            }
            for t, d in by_type.items()
        ]
        st.dataframe(pd.DataFrame(type_data), use_container_width=True, hide_index=True)

    # Largest requests
    largest = network_stats.get("largest_requests", [])
    if largest:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Largest Requests</div>
        """, unsafe_allow_html=True)
        large_data = [
            {
                "URL": r.get("url", "")[:60],
                "Size (KB)": f"{r.get('size', 0)/1024:.1f}",
                "Duration (ms)": f"{r.get('duration', 0):.0f}"
            }
            for r in largest[:10]
        ]
        st.dataframe(pd.DataFrame(large_data), use_container_width=True, hide_index=True)


def _render_dom_size_tab(dom_analysis: Optional[dict]):
    """Render the 'DOM Size' tab with modern styling."""
    if not dom_analysis:
        _render_empty_state("DOM analysis data not available.")
        return

    total_nodes = dom_analysis.get("total_nodes", 0)

    color = COLORS["danger"] if total_nodes > 5000 else COLORS["warning"] if total_nodes > 2000 else COLORS["success"]
    st.markdown(f"""
        <div class="metric-card" style="text-align: center;">
            <div class="metric-label">Total DOM Nodes</div>
            <div class="metric-value" style="color: {color}; font-size: 2.5rem;">{total_nodes:,}</div>
        </div>
    """, unsafe_allow_html=True)

    if total_nodes > 5000:
        st.markdown("""
            <div class="info-card warning">
                <span style="margin-right: 0.5rem;">⚠️</span>
                <strong>Large DOM detected</strong> - consider virtualization or lazy loading
            </div>
        """, unsafe_allow_html=True)

    # By tag
    by_tag = dom_analysis.get("by_tag", {})
    if by_tag:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Nodes by Tag (top 15)</div>
        """, unsafe_allow_html=True)
        tag_data = sorted(by_tag.items(), key=lambda x: -x[1])[:15]
        tag_df = pd.DataFrame([{"Tag": t, "Count": c} for t, c in tag_data])
        st.dataframe(tag_df, use_container_width=True, hide_index=True)

    # Largest subtrees
    subtrees = dom_analysis.get("largest_subtrees", [])
    if subtrees:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Largest Subtrees</div>
        """, unsafe_allow_html=True)
        subtree_data = [
            {"Selector": s.get("selector", "?"), "Nodes": s.get("nodeCount", 0)}
            for s in subtrees[:10]
        ]
        st.dataframe(pd.DataFrame(subtree_data), use_container_width=True, hide_index=True)

    # Recommendations
    recs = dom_analysis.get("recommendations", [])
    if recs:
        st.markdown("""
            <div style="color: #b794f4; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">💡 Recommendations</div>
        """, unsafe_allow_html=True)
        for rec in recs:
            st.markdown(f"""
                <div class="recommendation">
                    <span class="icon">→</span>
                    <span class="text">{rec}</span>
                </div>
            """, unsafe_allow_html=True)


def _render_retainers_tab(retainer_info: Optional[dict], detached_nodes: dict):
    """Render the 'Retainers' tab with modern styling."""
    st.markdown("""
        <div style="color: #f7fafc; font-weight: 600; margin-bottom: 1rem;">Detached DOM Nodes</div>
    """, unsafe_allow_html=True)

    detached_count = detached_nodes.get("count", 0)

    if detached_count > 0:
        st.markdown(f"""
            <div class="info-card error">
                <span style="margin-right: 0.5rem;">⚠️</span>
                Found <strong>{detached_count} detached node(s)</strong> - potential memory leak!
            </div>
        """, unsafe_allow_html=True)

        if detached_nodes.get("details"):
            detached_data = [
                {
                    "Variable": node.get("variable", "?"),
                    "Tag": f"<{node.get('tag', '?')}>",
                    "ID": node.get("id", "-"),
                    "Preview": node.get("innerHTML", "")[:30] + "..."
                }
                for node in detached_nodes["details"]
            ]
            st.dataframe(pd.DataFrame(detached_data), use_container_width=True, hide_index=True)
    else:
        st.markdown("""
            <div class="info-card success">
                <span style="margin-right: 0.5rem;">✅</span>
                No detached nodes detected
            </div>
        """, unsafe_allow_html=True)

    if not retainer_info:
        return

    st.markdown("""
        <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Global Retainers</div>
    """, unsafe_allow_html=True)

    global_retainers = retainer_info.get("global_retainers", [])
    if global_retainers:
        retainer_data = [
            {
                "Variable": r.get("name", "?"),
                "Type": r.get("type", "?"),
                "Size": r.get("size", 0),
                "Retained By": r.get("retainedBy", "?")
            }
            for r in global_retainers[:20]
        ]
        st.dataframe(pd.DataFrame(retainer_data), use_container_width=True, hide_index=True)
    else:
        _render_empty_state("No significant global retainers found")

    # Leak chains
    leak_chains = retainer_info.get("potential_leak_chains", [])
    if leak_chains:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Potential Leak Chains</div>
        """, unsafe_allow_html=True)
        for chain in leak_chains:
            severity = chain.get("severity", "medium")
            color = COLORS["danger"] if severity == "high" else COLORS["warning"]
            st.markdown(f"""
                <div style="background: #1a1f2e; padding: 0.5rem 0.75rem; border-radius: 6px;
                            margin-bottom: 0.5rem; border-left: 3px solid {color};">
                    <code style="color: #a0aec0; font-size: 0.85rem;">{chain.get('chain', '?')}</code>
                </div>
            """, unsafe_allow_html=True)


def _render_closures_tab(closure_info: Optional[dict]):
    """Render the 'Closures' tab with modern styling."""
    if not closure_info:
        _render_empty_state("Closure analysis data not available.")
        return

    total = closure_info.get("total_functions", 0)
    st.markdown(f"""
        <div class="metric-card" style="text-align: center; max-width: 300px;">
            <div class="metric-label">Total Functions Analyzed</div>
            <div class="metric-value">{total}</div>
        </div>
    """, unsafe_allow_html=True)

    # Potential leaks
    leaks = closure_info.get("potential_leaks", [])
    if leaks:
        st.markdown(f"""
            <div class="info-card warning">
                <span style="margin-right: 0.5rem;">⚠️</span>
                <strong>{len(leaks)} potential closure leak(s) detected!</strong>
            </div>
        """, unsafe_allow_html=True)

        for leak in leaks:
            severity = leak.get("severity", "medium")
            color = COLORS["danger"] if severity == "high" else COLORS["warning"]

            st.markdown(f"""
                <div style="background: #1e2536; border: 1px solid #2d3748; border-radius: 8px;
                            padding: 0.75rem; margin-bottom: 0.5rem; border-left: 3px solid {color};">
                    <div style="color: #f7fafc; font-weight: 600; margin-bottom: 0.5rem;">
                        {leak.get('function', '?')}
                    </div>
            """, unsafe_allow_html=True)

            for reason in leak.get("reasons", []):
                st.markdown(f"""
                    <div style="color: #a0aec0; font-size: 0.85rem; padding-left: 0.5rem;">• {reason}</div>
                """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown("""
            <div class="info-card success">
                <span style="margin-right: 0.5rem;">✅</span>
                No closure leaks detected
            </div>
        """, unsafe_allow_html=True)

    # Large scope closures
    large = closure_info.get("large_scope_closures", [])
    if large:
        st.markdown("""
            <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Large Closures</div>
        """, unsafe_allow_html=True)
        large_data = [
            {
                "Function": c.get("name", "?"),
                "Size": c.get("size", 0),
                "Preview": c.get("preview", "")[:50]
            }
            for c in large[:10]
        ]
        st.dataframe(pd.DataFrame(large_data), use_container_width=True, hide_index=True)


def _render_framework_tab(framework_info: Optional[dict]):
    """Render the 'Framework' tab with modern styling."""
    if not framework_info:
        _render_empty_state("Framework detection data not available.")
        return

    framework = framework_info.get("framework")
    if not framework:
        st.markdown("""
            <div class="info-card info">
                <span style="margin-right: 0.5rem;">ℹ️</span>
                No frontend framework detected (vanilla JS or unrecognized framework)
            </div>
        """, unsafe_allow_html=True)
        return

    # Framework badge
    framework_icons = {"React": "⚛️", "Vue": "🟢", "Angular": "🔴", "Svelte": "🟠"}
    icon = framework_icons.get(framework, "📦")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Framework</div>
                <div class="metric-value">{icon} {framework}</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        version = framework_info.get("version", "unknown")
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Version</div>
                <div class="metric-value">{version}</div>
            </div>
        """, unsafe_allow_html=True)

    # Component stats
    component_count = framework_info.get("component_count", 0)
    if component_count > 0:
        color = COLORS["warning"] if component_count > 500 else COLORS["success"]
        st.markdown(f"""
            <div class="metric-card" style="margin-top: 1rem;">
                <div class="metric-label">Components</div>
                <div class="metric-value" style="color: {color};">{component_count}</div>
            </div>
        """, unsafe_allow_html=True)

        by_component = framework_info.get("by_component", {})
        if by_component:
            st.markdown("""
                <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Components by Type</div>
            """, unsafe_allow_html=True)
            comp_data = sorted(by_component.items(), key=lambda x: -x[1])[:20]
            comp_df = pd.DataFrame([{"Component": c, "Count": n} for c, n in comp_data])
            st.dataframe(comp_df, use_container_width=True, hide_index=True)

    # Potential issues
    issues = framework_info.get("potential_leaks", [])
    if issues:
        st.markdown("""
            <div class="info-card warning">
                <span style="margin-right: 0.5rem;">⚠️</span>
                <strong>Potential Issues</strong>
            </div>
        """, unsafe_allow_html=True)
        for issue in issues:
            st.markdown(f"- {issue}")

    # Recommendations
    recs = framework_info.get("recommendations", [])
    if recs:
        st.markdown("""
            <div style="color: #b794f4; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">💡 Recommendations</div>
        """, unsafe_allow_html=True)
        for rec in recs:
            st.markdown(f"""
                <div class="recommendation">
                    <span class="icon">→</span>
                    <span class="text">{rec}</span>
                </div>
            """, unsafe_allow_html=True)


def _render_warnings_tab(
    console_warnings: Optional[List[dict]],
    event_listeners: List[dict],
    documents: List[dict],
    metrics_entry: dict
):
    """Render the 'Warnings' tab with modern styling."""
    st.markdown("""
        <div style="color: #f7fafc; font-weight: 600; margin-bottom: 1rem;">Console Warnings</div>
    """, unsafe_allow_html=True)

    if console_warnings:
        for warning in console_warnings:
            severity = warning.get("severity", "info")
            if severity == "critical":
                st.markdown(f"""
                    <div class="info-card error">
                        <span style="margin-right: 0.5rem;">🔴</span>
                        {warning.get('message', '')}
                    </div>
                """, unsafe_allow_html=True)
            elif severity == "warning":
                st.markdown(f"""
                    <div class="info-card warning">
                        <span style="margin-right: 0.5rem;">🟡</span>
                        {warning.get('message', '')}
                    </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                    <div class="info-card info">
                        <span style="margin-right: 0.5rem;">ℹ️</span>
                        {warning.get('message', '')}
                    </div>
                """, unsafe_allow_html=True)
    else:
        st.markdown("""
            <div class="info-card success">
                <span style="margin-right: 0.5rem;">✅</span>
                No memory warnings detected
            </div>
        """, unsafe_allow_html=True)

    st.markdown("""
        <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Event Listeners</div>
    """, unsafe_allow_html=True)

    total_listeners = metrics_entry.get("JSEventListeners", 0)
    detected_listeners = len(event_listeners)

    col1, col2 = st.columns(2)

    with col1:
        color = COLORS["warning"] if total_listeners > 500 else COLORS["success"]
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Total Listeners</div>
                <div class="metric-value" style="color: {color};">{total_listeners}</div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Detected</div>
                <div class="metric-value">{detected_listeners}</div>
            </div>
        """, unsafe_allow_html=True)

    if event_listeners:
        event_counts = {}
        for listener in event_listeners:
            evt = listener.get("event", "unknown")
            event_counts[evt] = event_counts.get(evt, 0) + 1

        top_events = sorted(event_counts.items(), key=lambda x: -x[1])[:6]

        st.markdown("""
            <div style="color: #718096; font-size: 0.85rem; margin: 1rem 0 0.5rem 0;">By Event Type</div>
        """, unsafe_allow_html=True)

        cols = st.columns(len(top_events))
        for col, (evt, count) in zip(cols, top_events):
            with col:
                st.markdown(f"""
                    <div style="background: #1a1f2e; border-radius: 8px; padding: 0.5rem; text-align: center;">
                        <div style="color: #f7fafc; font-weight: 600;">{count}</div>
                        <div style="color: #718096; font-size: 0.75rem;">{evt}</div>
                    </div>
                """, unsafe_allow_html=True)

    st.markdown("""
        <div style="color: #f7fafc; font-weight: 600; margin: 1.5rem 0 0.75rem 0;">Documents/Frames</div>
    """, unsafe_allow_html=True)

    if documents:
        iframe_count = len([d for d in documents if d.get("type") == "Iframe"])

        st.markdown(f"""
            <div style="color: #a0aec0;">{len(documents)} document(s)/frame(s)</div>
        """, unsafe_allow_html=True)

        if iframe_count > 3:
            st.markdown(f"""
                <div class="info-card warning">
                    <span style="margin-right: 0.5rem;">⚠️</span>
                    {iframe_count} iframes detected - each has its own JS heap
                </div>
            """, unsafe_allow_html=True)
    else:
        _render_empty_state("No documents detected")


def _render_empty_state(message: str):
    """Render an empty state with a message."""
    st.markdown(f"""
        <div style="text-align: center; padding: 2rem; color: #718096;">
            <div style="font-size: 2rem; margin-bottom: 0.5rem;">📭</div>
            <div>{message}</div>
        </div>
    """, unsafe_allow_html=True)
