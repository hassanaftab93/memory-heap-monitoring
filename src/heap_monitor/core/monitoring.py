"""Main monitoring loop for browser heap memory monitoring."""

import time
from datetime import datetime
from threading import Event
from typing import List, Optional, Tuple

import pandas as pd
import streamlit as st
from playwright.sync_api import sync_playwright

from heap_monitor.collectors import (
    get_performance_metrics,
    get_dom_metrics,
    get_all_event_listeners,
    get_documents_list,
    get_allocation_stats,
    get_heap_object_stats,
    get_detached_nodes,
    get_active_timers,
    get_xhr_fetch_stats,
    HeapSnapshotCollector,
    NetworkTracker,
    ConsoleTracker,
    get_performance_warnings,
)
from heap_monitor.analysis import (
    detect_gc_event,
    analyze_memory_change,
    predict_memory_trend,
    calculate_leak_score,
    detect_closure_leaks,
    get_retainer_info,
    analyze_dom_size,
    detect_framework,
    get_framework_memory_analysis,
)
from heap_monitor.ui import (
    create_monitoring_chart,
    render_analysis_tabs,
    render_metrics_row,
    render_monitoring_status,
    COLORS,
)
from heap_monitor.utils import bytes_to_mb


# Cache for expensive operations (collected less frequently)
_monitoring_cache = {
    "listeners": [],
    "documents": [],
    "allocation_stats": {},
    "object_stats": {},
    "object_details": {},
    "detached_nodes": {},
    # New caches
    "timer_info": {},
    "network_stats": {},
    "closure_info": {},
    "retainer_info": {},
    "dom_analysis": {},
    "framework_info": {},
    "console_warnings": [],
}


def run_monitoring(
    url: str,
    duration_seconds: int,
    interval_seconds: float,
    status_placeholder,
    chart_placeholder,
    metrics_placeholder,
    analysis_placeholder,
    stop_event: Event
) -> Tuple[Optional[List[dict]], Optional[List[dict]], Optional[List[dict]]]:
    """Run the monitoring session with full analysis.

    Args:
        url: URL to monitor
        duration_seconds: How long to monitor (0 for continuous)
        interval_seconds: Sampling interval
        status_placeholder: Streamlit placeholder for status messages
        chart_placeholder: Streamlit placeholder for charts
        metrics_placeholder: Streamlit placeholder for metrics
        analysis_placeholder: Streamlit placeholder for analysis tabs
        stop_event: Threading event to signal stop

    Returns:
        Tuple of (metrics_history, gc_events, all_annotations) or (None, None, None) on error
    """
    metrics_history = []
    gc_events = []
    all_annotations = []
    object_stats_history = []
    timer_history = []
    network_history = []
    prev_raw_metrics = None
    prev_entry = None
    prev_obj_stats = None

    # Initialize trackers
    snapshot_collector = HeapSnapshotCollector()
    network_tracker = NetworkTracker()
    console_tracker = ConsoleTracker()

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()

            # Enable CDP session
            cdp = context.new_cdp_session(page)
            cdp.send("Performance.enable")
            cdp.send("DOM.enable")
            cdp.send("HeapProfiler.enable")
            cdp.send("Runtime.enable")
            cdp.send("Page.enable")
            cdp.send("Network.enable")

            # Start allocation sampling
            cdp.send("HeapProfiler.startSampling", {"samplingInterval": 32768})

            status_placeholder.markdown(f"""
                <div class="monitoring-active">
                    <span style="margin-right: 0.5rem;">🌐</span> Navigating to {url}...
                </div>
            """, unsafe_allow_html=True)
            page.goto(url, wait_until="networkidle", timeout=60000)
            status_placeholder.markdown(f"""
                <div class="info-card success">
                    <span style="margin-right: 0.5rem;">✅</span>
                    Page loaded: {url}
                </div>
            """, unsafe_allow_html=True)

            # Detect framework once at start
            framework_detection = detect_framework(cdp)
            _monitoring_cache["framework_info"] = framework_detection

            start_time = time.time()

            while not stop_event.is_set():
                elapsed = time.time() - start_time
                if duration_seconds > 0 and elapsed >= duration_seconds:
                    break

                # Collect metrics
                metrics_data = _collect_metrics(
                    cdp, elapsed, network_tracker, console_tracker
                )
                perf_metrics = metrics_data["perf_metrics"]
                dom_metrics = metrics_data["dom_metrics"]
                event_listeners = metrics_data["event_listeners"]
                documents = metrics_data["documents"]
                allocation_stats = metrics_data["allocation_stats"]
                object_stats = metrics_data["object_stats"]
                object_details = metrics_data["object_details"]
                detached_nodes = metrics_data["detached_nodes"]
                timer_info = metrics_data["timer_info"]
                network_stats = metrics_data["network_stats"]
                closure_info = metrics_data["closure_info"]
                retainer_info = metrics_data["retainer_info"]
                dom_analysis = metrics_data["dom_analysis"]
                console_warnings = metrics_data["console_warnings"]

                # Detect GC events
                gc_event = detect_gc_event(prev_raw_metrics, perf_metrics)
                if gc_event:
                    gc_event["time"] = elapsed
                    gc_events.append(gc_event)

                prev_raw_metrics = perf_metrics.copy()

                # Build metrics entry
                metrics_entry = _build_metrics_entry(
                    elapsed, perf_metrics, dom_metrics, object_stats
                )

                # Analyze memory changes
                annotations = analyze_memory_change(
                    prev_entry, metrics_entry, prev_obj_stats, object_stats
                )
                all_annotations.extend(annotations)
                prev_entry = metrics_entry.copy()
                prev_obj_stats = object_stats.copy()

                metrics_history.append(metrics_entry)
                object_stats_history.append(object_stats)
                timer_history.append(timer_info)
                network_history.append(network_stats)
                df = pd.DataFrame(metrics_history)

                # Calculate memory trend and leak score (after enough data)
                memory_trend = None
                leak_score = None

                if len(metrics_history) >= 5:
                    memory_trend = predict_memory_trend(metrics_history)

                if len(metrics_history) >= 10:
                    leak_score = calculate_leak_score(
                        memory_history=metrics_history,
                        object_stats_history=object_stats_history,
                        gc_events=gc_events,
                        detached_nodes=detached_nodes,
                        timer_info=timer_info,
                        closure_info=closure_info
                    )

                # Get framework-specific analysis
                framework_info = _monitoring_cache.get("framework_info", {})
                if framework_info.get("framework"):
                    framework_info = get_framework_memory_analysis(
                        cdp, framework_info.get("framework")
                    )

                # Update UI
                _update_ui(
                    df=df,
                    gc_events=gc_events,
                    metrics_entry=metrics_entry,
                    metrics_history=metrics_history,
                    all_annotations=all_annotations,
                    object_stats=object_stats,
                    object_details=object_details,
                    prev_obj_stats=prev_obj_stats,
                    event_listeners=event_listeners,
                    documents=documents,
                    detached_nodes=detached_nodes,
                    allocation_stats=allocation_stats,
                    # New data
                    leak_score=leak_score,
                    memory_trend=memory_trend,
                    timer_info=timer_info,
                    network_stats=network_stats,
                    dom_analysis=dom_analysis,
                    closure_info=closure_info,
                    retainer_info=retainer_info,
                    framework_info=framework_info,
                    console_warnings=console_warnings,
                    # Placeholders
                    chart_placeholder=chart_placeholder,
                    metrics_placeholder=metrics_placeholder,
                    analysis_placeholder=analysis_placeholder,
                )

                time.sleep(interval_seconds)

            # Stop sampling before closing
            cdp.send("HeapProfiler.stopSampling")
            browser.close()

    except Exception as e:
        status_placeholder.markdown(f"""
            <div class="info-card error">
                <span style="margin-right: 0.5rem;">❌</span>
                Error: {str(e)}
            </div>
        """, unsafe_allow_html=True)
        import traceback
        st.code(traceback.format_exc())
        return None, None, None

    return metrics_history, gc_events, all_annotations


def _collect_metrics(
    cdp,
    elapsed: float,
    network_tracker: NetworkTracker,
    console_tracker: ConsoleTracker
) -> dict:
    """Collect all metrics from the browser.

    Expensive operations are collected less frequently (every 5 seconds).
    """
    perf_metrics = get_performance_metrics(cdp)
    dom_metrics = get_dom_metrics(cdp)

    # Collect detailed data less frequently
    if elapsed == 0 or int(elapsed) % 5 == 0:
        event_listeners = get_all_event_listeners(cdp)
        documents = get_documents_list(cdp)
        allocation_stats = get_allocation_stats(cdp)
        object_stats, object_details = get_heap_object_stats(cdp)
        detached_nodes = get_detached_nodes(cdp)

        # New collectors
        timer_info = get_active_timers(cdp)
        network_stats = network_tracker.get_network_stats(cdp)
        closure_info = detect_closure_leaks(cdp)
        retainer_info = get_retainer_info(cdp)
        dom_analysis = analyze_dom_size(cdp)
        console_warnings = console_tracker.check_for_memory_warnings(cdp)

        # Update cache
        _monitoring_cache["listeners"] = event_listeners
        _monitoring_cache["documents"] = documents
        _monitoring_cache["allocation_stats"] = allocation_stats
        _monitoring_cache["object_stats"] = object_stats
        _monitoring_cache["object_details"] = object_details
        _monitoring_cache["detached_nodes"] = detached_nodes
        _monitoring_cache["timer_info"] = timer_info
        _monitoring_cache["network_stats"] = network_stats
        _monitoring_cache["closure_info"] = closure_info
        _monitoring_cache["retainer_info"] = retainer_info
        _monitoring_cache["dom_analysis"] = dom_analysis
        _monitoring_cache["console_warnings"] = console_warnings
    else:
        # Use cached values
        event_listeners = _monitoring_cache["listeners"]
        documents = _monitoring_cache["documents"]
        allocation_stats = _monitoring_cache["allocation_stats"]
        object_stats = _monitoring_cache["object_stats"]
        object_details = _monitoring_cache["object_details"]
        detached_nodes = _monitoring_cache["detached_nodes"]
        timer_info = _monitoring_cache["timer_info"]
        network_stats = _monitoring_cache["network_stats"]
        closure_info = _monitoring_cache["closure_info"]
        retainer_info = _monitoring_cache["retainer_info"]
        dom_analysis = _monitoring_cache["dom_analysis"]
        console_warnings = _monitoring_cache["console_warnings"]

    return {
        "perf_metrics": perf_metrics,
        "dom_metrics": dom_metrics,
        "event_listeners": event_listeners,
        "documents": documents,
        "allocation_stats": allocation_stats,
        "object_stats": object_stats,
        "object_details": object_details,
        "detached_nodes": detached_nodes,
        "timer_info": timer_info,
        "network_stats": network_stats,
        "closure_info": closure_info,
        "retainer_info": retainer_info,
        "dom_analysis": dom_analysis,
        "console_warnings": console_warnings,
    }


def _build_metrics_entry(
    elapsed: float,
    perf_metrics: dict,
    dom_metrics: dict,
    object_stats: dict
) -> dict:
    """Build a metrics entry for the history."""
    metrics_entry = {
        "timestamp": datetime.now(),
        "elapsed_seconds": round(elapsed, 1),
        "JSHeapUsedSize_MB": bytes_to_mb(perf_metrics.get("JSHeapUsedSize", 0)),
        "JSHeapTotalSize_MB": bytes_to_mb(perf_metrics.get("JSHeapTotalSize", 0)),
        "dom_nodes": dom_metrics.get("dom_nodes", 0),
        "Documents": perf_metrics.get("Documents", 0),
        "Frames": perf_metrics.get("Frames", 0),
        "JSEventListeners": perf_metrics.get("JSEventListeners", 0),
        "LayoutObjects": perf_metrics.get("LayoutObjects", 0),
        "Nodes": perf_metrics.get("Nodes", 0),
    }

    # Add object stats to entry
    for obj_type, count in object_stats.items():
        metrics_entry[f"obj_{obj_type}"] = count

    return metrics_entry


def _update_ui(
    df: pd.DataFrame,
    gc_events: List[dict],
    metrics_entry: dict,
    metrics_history: List[dict],
    all_annotations: List[dict],
    object_stats: dict,
    object_details: dict,
    prev_obj_stats: Optional[dict],
    event_listeners: List[dict],
    documents: List[dict],
    detached_nodes: dict,
    allocation_stats: dict,
    # New parameters
    leak_score: Optional[dict],
    memory_trend: Optional[dict],
    timer_info: Optional[dict],
    network_stats: Optional[dict],
    dom_analysis: Optional[dict],
    closure_info: Optional[dict],
    retainer_info: Optional[dict],
    framework_info: Optional[dict],
    console_warnings: Optional[List[dict]],
    # Placeholders
    chart_placeholder,
    metrics_placeholder,
    analysis_placeholder,
):
    """Update all UI components with current data."""
    # Create and display chart with modern styling
    fig = create_monitoring_chart(df, gc_events)
    chart_placeholder.plotly_chart(fig, use_container_width=True)

    # Display current metrics with modern cards
    with metrics_placeholder.container():
        # Calculate deltas
        heap_delta = None
        dom_delta = None
        listener_delta = None

        if len(metrics_history) > 1:
            heap_delta = metrics_entry['JSHeapUsedSize_MB'] - metrics_history[-2]['JSHeapUsedSize_MB']
            dom_delta = metrics_entry['dom_nodes'] - metrics_history[-2]['dom_nodes']
            listener_delta = metrics_entry['JSEventListeners'] - metrics_history[-2]['JSEventListeners']

        heap_usage = (
            (metrics_entry['JSHeapUsedSize_MB'] / metrics_entry['JSHeapTotalSize_MB'] * 100)
            if metrics_entry['JSHeapTotalSize_MB'] > 0 else 0
        )

        # Determine status colors based on values
        heap_status = "warning" if heap_usage > 70 else "healthy" if heap_usage < 50 else "default"
        detached_count = detached_nodes.get("count", 0)
        detached_status = "danger" if detached_count > 5 else "warning" if detached_count > 0 else "healthy"

        # Build metrics for modern display
        col1, col2, col3 = st.columns(3)

        with col1:
            delta_str = f"{heap_delta:+.2f} MB" if heap_delta else None
            delta_type = "positive" if heap_delta and heap_delta > 0 else "negative" if heap_delta and heap_delta < 0 else "neutral"
            st.markdown(f"""
                <div class="metric-card {heap_status}">
                    <div class="metric-label">💾 Used Heap</div>
                    <div class="metric-value">{metrics_entry['JSHeapUsedSize_MB']:.2f} MB</div>
                    {'<div class="metric-delta ' + delta_type + '">' + ('↑ ' if heap_delta and heap_delta > 0 else '↓ ' if heap_delta and heap_delta < 0 else '') + (delta_str or '') + '</div>' if delta_str else ''}
                </div>
            """, unsafe_allow_html=True)

        with col2:
            delta_str = f"{dom_delta:+,}" if dom_delta else None
            delta_type = "positive" if dom_delta and dom_delta > 0 else "negative" if dom_delta and dom_delta < 0 else "neutral"
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">🌳 DOM Nodes</div>
                    <div class="metric-value">{metrics_entry['dom_nodes']:,}</div>
                    {'<div class="metric-delta ' + delta_type + '">' + ('↑ ' if dom_delta and dom_delta > 0 else '↓ ' if dom_delta and dom_delta < 0 else '') + (delta_str or '') + '</div>' if delta_str else ''}
                </div>
            """, unsafe_allow_html=True)

        with col3:
            delta_str = f"{listener_delta:+,}" if listener_delta else None
            delta_type = "positive" if listener_delta and listener_delta > 0 else "negative" if listener_delta and listener_delta < 0 else "neutral"
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">👂 Event Listeners</div>
                    <div class="metric-value">{metrics_entry['JSEventListeners']:,}</div>
                    {'<div class="metric-delta ' + delta_type + '">' + ('↑ ' if listener_delta and listener_delta > 0 else '↓ ' if listener_delta and listener_delta < 0 else '') + (delta_str or '') + '</div>' if delta_str else ''}
                </div>
            """, unsafe_allow_html=True)

        col4, col5, col6 = st.columns(3)

        with col4:
            usage_color = COLORS["danger"] if heap_usage > 80 else COLORS["warning"] if heap_usage > 60 else COLORS["success"]
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">📊 Heap Usage</div>
                    <div class="metric-value" style="color: {usage_color};">{heap_usage:.1f}%</div>
                </div>
            """, unsafe_allow_html=True)

        with col5:
            st.markdown(f"""
                <div class="metric-card {detached_status}">
                    <div class="metric-label">🔗 Detached Nodes</div>
                    <div class="metric-value">{detached_count}</div>
                </div>
            """, unsafe_allow_html=True)

        with col6:
            if leak_score:
                score = leak_score.get("overall_score", 0)
                risk = leak_score.get("risk_level", "?")
                risk_colors = {"critical": COLORS["danger"], "high": "#ed8936", "medium": COLORS["warning"], "low": COLORS["success"]}
                risk_icons = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
                color = risk_colors.get(risk, "#718096")
                icon = risk_icons.get(risk, "⚪")
                st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">🎯 Leak Score</div>
                        <div class="metric-value" style="color: {color};">{icon} {score}/100</div>
                    </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                    <div class="metric-card">
                        <div class="metric-label">🎯 Leak Score</div>
                        <div class="metric-value" style="color: #718096;">Analyzing...</div>
                    </div>
                """, unsafe_allow_html=True)

    # Analysis section
    with analysis_placeholder.container():
        render_analysis_tabs(
            df=df,
            all_annotations=all_annotations,
            object_stats=object_stats,
            object_details=object_details,
            prev_obj_stats=prev_obj_stats,
            gc_events=gc_events,
            event_listeners=event_listeners,
            documents=documents,
            detached_nodes=detached_nodes,
            allocation_stats=allocation_stats,
            metrics_entry=metrics_entry,
            # New data
            leak_score=leak_score,
            memory_trend=memory_trend,
            timer_info=timer_info,
            network_stats=network_stats,
            dom_analysis=dom_analysis,
            closure_info=closure_info,
            retainer_info=retainer_info,
            framework_info=framework_info,
            console_warnings=console_warnings,
        )
