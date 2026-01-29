"""Browser Heap Memory Monitor - Streamlit Application.

A tool for monitoring browser heap memory usage and understanding memory changes.
"""

import threading
from datetime import datetime

import pandas as pd
import streamlit as st

from heap_monitor.core import run_monitoring
from heap_monitor.ui import (
    CUSTOM_CSS,
    render_header,
    render_info_card,
    render_section_header,
)


# Page configuration
st.set_page_config(
    page_title="Heap Memory Monitor",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject custom CSS for modern styling
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_sidebar():
    """Render the modern sidebar configuration options."""
    with st.sidebar:
        st.markdown("""
            <div style="text-align: center; margin-bottom: 1.5rem;">
                <h2 style="color: #f7fafc; margin: 0;">Configuration</h2>
                <p style="color: #718096; font-size: 0.85rem;">Set up your monitoring session</p>
            </div>
        """, unsafe_allow_html=True)

        url = st.text_input(
            "URL to Monitor",
            placeholder="https://example.com",
            help="Enter the full URL of the web application to monitor"
        )

        st.markdown("##### Monitoring Settings")

        duration = st.number_input(
            "Duration (seconds)",
            min_value=0,
            value=60,
            help="How long to monitor. Set to 0 for continuous monitoring."
        )

        interval = st.slider(
            "Sampling Interval (seconds)",
            min_value=0.5,
            max_value=10.0,
            value=1.0,
            step=0.5,
            help="How often to collect memory metrics"
        )

        st.divider()

        col1, col2 = st.columns(2)
        with col1:
            start_button = st.button(
                "▶ Start",
                type="primary",
                use_container_width=True
            )
        with col2:
            stop_button = st.button(
                "⏹ Stop",
                use_container_width=True
            )

        # Show monitoring tips
        st.divider()
        st.markdown("""
            <div style="background: rgba(99, 179, 237, 0.1); border: 1px solid rgba(99, 179, 237, 0.2);
                        border-radius: 8px; padding: 0.75rem; margin-top: 0.5rem;">
                <div style="color: #63b3ed; font-weight: 600; font-size: 0.8rem; margin-bottom: 0.5rem;">
                    💡 Quick Tips
                </div>
                <ul style="color: #a0aec0; font-size: 0.75rem; margin: 0; padding-left: 1rem;">
                    <li>Set duration to 0 for continuous monitoring</li>
                    <li>Lower intervals give more detail but higher CPU</li>
                    <li>Check the Leak Score for quick health assessment</li>
                </ul>
            </div>
        """, unsafe_allow_html=True)

    return url, duration, interval, start_button, stop_button


def render_instructions():
    """Render the modern instructions when idle."""
    st.markdown("""
        <div style="background: linear-gradient(135deg, #1e2536 0%, #2d3748 100%);
                    border: 1px solid #3d4f6f; border-radius: 16px; padding: 2rem; margin: 1rem 0;">
            <h3 style="color: #f7fafc; margin: 0 0 1rem 0;">Getting Started</h3>
            <p style="color: #a0aec0; margin-bottom: 1.5rem;">
                Configure your monitoring session in the sidebar and click Start to begin.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # Feature cards in a grid
    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
            <div class="metric-card">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">📊</div>
                <div style="color: #f7fafc; font-weight: 600; margin-bottom: 0.25rem;">Real-time Monitoring</div>
                <div style="color: #718096; font-size: 0.85rem;">
                    Track heap memory, DOM nodes, and event listeners in real-time
                </div>
            </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
            <div class="metric-card">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">🎯</div>
                <div style="color: #f7fafc; font-weight: 600; margin-bottom: 0.25rem;">Leak Detection</div>
                <div style="color: #718096; font-size: 0.85rem;">
                    Intelligent leak scoring with actionable recommendations
                </div>
            </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
            <div class="metric-card">
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">⚛️</div>
                <div style="color: #f7fafc; font-weight: 600; margin-bottom: 0.25rem;">Framework Support</div>
                <div style="color: #718096; font-size: 0.85rem;">
                    Automatic detection for React, Vue, Angular, and more
                </div>
            </div>
        """, unsafe_allow_html=True)

    # Analysis features
    st.markdown("##### Analysis Features")

    col1, col2 = st.columns(2)

    with col1:
        render_info_card(
            "**Memory Trends** - Predict memory growth with linear regression analysis",
            card_type="info"
        )
        render_info_card(
            "**Object Tracking** - Monitor Arrays, Functions, Promises, and more",
            card_type="info"
        )
        render_info_card(
            "**Timer Analysis** - Detect leaking intervals and timeouts",
            card_type="info"
        )

    with col2:
        render_info_card(
            "**Closure Detection** - Find closures holding large references",
            card_type="info"
        )
        render_info_card(
            "**DOM Analysis** - Track detached nodes and DOM bloat",
            card_type="info"
        )
        render_info_card(
            "**Network Correlation** - Link memory spikes to network activity",
            card_type="info"
        )


def init_session_state():
    """Initialize session state variables."""
    if "monitoring" not in st.session_state:
        st.session_state.monitoring = False
    if "stop_event" not in st.session_state:
        st.session_state.stop_event = None
    if "metrics_history" not in st.session_state:
        st.session_state.metrics_history = []


def main():
    """Main application entry point."""
    init_session_state()

    # Render modern header
    render_header()

    # Render sidebar and get configuration
    url, duration, interval, start_button, stop_button = render_sidebar()

    # Main content area placeholders
    status_placeholder = st.empty()
    chart_placeholder = st.empty()
    metrics_placeholder = st.empty()
    analysis_placeholder = st.empty()

    # Handle start button
    if start_button and url:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        st.session_state.monitoring = True
        st.session_state.stop_event = threading.Event()

        status_placeholder.markdown("""
            <div class="monitoring-active">
                <span style="margin-right: 0.5rem;">⏳</span> Starting browser and loading page...
            </div>
        """, unsafe_allow_html=True)

        results, _, _ = run_monitoring(
            url=url,
            duration_seconds=duration,
            interval_seconds=interval,
            status_placeholder=status_placeholder,
            chart_placeholder=chart_placeholder,
            metrics_placeholder=metrics_placeholder,
            analysis_placeholder=analysis_placeholder,
            stop_event=st.session_state.stop_event
        )

        if results:
            st.session_state.metrics_history = results
            st.session_state.monitoring = False

            st.markdown("""
                <div class="info-card success">
                    <span style="margin-right: 0.5rem;">✅</span>
                    <span>Monitoring completed successfully!</span>
                </div>
            """, unsafe_allow_html=True)

            df = pd.DataFrame(results)
            csv = df.to_csv(index=False)

            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                st.download_button(
                    label="📥 Download Results (CSV)",
                    data=csv,
                    file_name=f"heap_memory_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )

    elif start_button and not url:
        st.markdown("""
            <div class="info-card warning">
                <span style="margin-right: 0.5rem;">⚠️</span>
                <span>Please enter a URL to monitor</span>
            </div>
        """, unsafe_allow_html=True)

    # Handle stop button
    if stop_button and st.session_state.stop_event:
        st.session_state.stop_event.set()
        st.session_state.monitoring = False
        st.markdown("""
            <div class="info-card info">
                <span style="margin-right: 0.5rem;">🛑</span>
                <span>Monitoring stopped</span>
            </div>
        """, unsafe_allow_html=True)

    # Show instructions when idle
    if not st.session_state.monitoring and not st.session_state.metrics_history:
        render_instructions()


if __name__ == "__main__":
    main()
