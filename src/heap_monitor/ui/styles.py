"""Custom CSS styles for modern UI."""

CUSTOM_CSS = """
<style>
/* ===== Global Styles ===== */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

.stApp {
    font-family: 'Inter', sans-serif;
}

/* ===== Dark Theme Colors ===== */
:root {
    --bg-primary: #0f1419;
    --bg-secondary: #1a1f2e;
    --bg-card: #1e2536;
    --bg-card-hover: #252d3f;
    --border-color: #2d3748;
    --text-primary: #f7fafc;
    --text-secondary: #a0aec0;
    --text-muted: #718096;
    --accent-green: #48bb78;
    --accent-yellow: #ecc94b;
    --accent-orange: #ed8936;
    --accent-red: #fc8181;
    --accent-blue: #63b3ed;
    --accent-purple: #b794f4;
    --accent-cyan: #76e4f7;
    --gradient-green: linear-gradient(135deg, #48bb78 0%, #38a169 100%);
    --gradient-yellow: linear-gradient(135deg, #ecc94b 0%, #d69e2e 100%);
    --gradient-red: linear-gradient(135deg, #fc8181 0%, #f56565 100%);
    --gradient-blue: linear-gradient(135deg, #63b3ed 0%, #4299e1 100%);
}

/* ===== Header Styling ===== */
.main-header {
    background: linear-gradient(135deg, #1a1f2e 0%, #2d3748 100%);
    padding: 1.5rem 2rem;
    border-radius: 16px;
    margin-bottom: 1.5rem;
    border: 1px solid var(--border-color);
}

.main-header h1 {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 700;
    background: linear-gradient(135deg, #63b3ed 0%, #b794f4 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.main-header p {
    color: var(--text-secondary);
    margin: 0.5rem 0 0 0;
    font-size: 0.9rem;
}

/* ===== Metric Cards ===== */
.metric-card {
    background: linear-gradient(135deg, var(--bg-card) 0%, var(--bg-secondary) 100%);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 1.25rem;
    transition: all 0.3s ease;
    position: relative;
    overflow: hidden;
}

.metric-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.3);
    border-color: var(--accent-blue);
}

.metric-card::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: var(--gradient-blue);
    border-radius: 16px 16px 0 0;
}

.metric-card.healthy::before { background: var(--gradient-green); }
.metric-card.warning::before { background: var(--gradient-yellow); }
.metric-card.danger::before { background: var(--gradient-red); }

.metric-label {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--text-muted);
    margin-bottom: 0.5rem;
}

.metric-value {
    font-size: 1.75rem;
    font-weight: 700;
    color: var(--text-primary);
    line-height: 1.2;
}

.metric-delta {
    font-size: 0.8rem;
    margin-top: 0.25rem;
}

.metric-delta.positive { color: var(--accent-red); }
.metric-delta.negative { color: var(--accent-green); }
.metric-delta.neutral { color: var(--text-muted); }

/* ===== Health Score Gauge ===== */
.health-gauge {
    background: linear-gradient(135deg, var(--bg-card) 0%, var(--bg-secondary) 100%);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 1.5rem;
    text-align: center;
}

.gauge-circle {
    width: 120px;
    height: 120px;
    border-radius: 50%;
    background: conic-gradient(
        var(--accent-green) 0deg,
        var(--accent-green) calc(var(--score) * 3.6deg),
        var(--bg-secondary) calc(var(--score) * 3.6deg)
    );
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 0 auto 1rem;
    position: relative;
}

.gauge-inner {
    width: 90px;
    height: 90px;
    border-radius: 50%;
    background: var(--bg-card);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
}

.gauge-score {
    font-size: 1.5rem;
    font-weight: 700;
    color: var(--text-primary);
}

.gauge-label {
    font-size: 0.7rem;
    color: var(--text-muted);
    text-transform: uppercase;
}

/* ===== Status Badges ===== */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 1rem;
    border-radius: 9999px;
    font-size: 0.8rem;
    font-weight: 600;
}

.status-badge.healthy {
    background: rgba(72, 187, 120, 0.15);
    color: var(--accent-green);
    border: 1px solid rgba(72, 187, 120, 0.3);
}

.status-badge.warning {
    background: rgba(236, 201, 75, 0.15);
    color: var(--accent-yellow);
    border: 1px solid rgba(236, 201, 75, 0.3);
}

.status-badge.danger {
    background: rgba(252, 129, 129, 0.15);
    color: var(--accent-red);
    border: 1px solid rgba(252, 129, 129, 0.3);
}

.status-badge.critical {
    background: rgba(252, 129, 129, 0.25);
    color: #fff;
    border: 1px solid var(--accent-red);
    animation: pulse 2s infinite;
}

@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.7; }
}

/* ===== Tab Styling ===== */
.stTabs [data-baseweb="tab-list"] {
    background: var(--bg-secondary);
    border-radius: 12px;
    padding: 0.5rem;
    gap: 0.5rem;
    border: 1px solid var(--border-color);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    padding: 0.75rem 1.25rem;
    font-weight: 500;
    color: var(--text-secondary);
    background: transparent;
    border: none;
    transition: all 0.2s ease;
}

.stTabs [data-baseweb="tab"]:hover {
    background: var(--bg-card);
    color: var(--text-primary);
}

.stTabs [aria-selected="true"] {
    background: var(--bg-card) !important;
    color: var(--accent-cyan) !important;
    border: 1px solid var(--accent-cyan) !important;
}

.stTabs [data-baseweb="tab-highlight"] {
    display: none;
}

/* ===== Data Tables ===== */
.stDataFrame {
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid var(--border-color);
}

.stDataFrame [data-testid="stDataFrameResizable"] {
    background: var(--bg-card);
}

/* ===== Expanders ===== */
.streamlit-expanderHeader {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    font-weight: 500;
    transition: all 0.2s ease;
}

.streamlit-expanderHeader:hover {
    background: var(--bg-card-hover);
    border-color: var(--accent-blue);
}

/* ===== Progress Bars ===== */
.stProgress > div > div {
    background: var(--gradient-blue);
    border-radius: 8px;
}

.stProgress > div {
    background: var(--bg-secondary);
    border-radius: 8px;
}

/* ===== Section Headers ===== */
.section-header {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin: 1.5rem 0 1rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid var(--border-color);
}

.section-header h3 {
    margin: 0;
    font-size: 1.1rem;
    font-weight: 600;
    color: var(--text-primary);
}

.section-header .icon {
    font-size: 1.25rem;
}

/* ===== Info Cards ===== */
.info-card {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 1rem;
    margin-bottom: 1rem;
}

.info-card.success {
    border-left: 4px solid var(--accent-green);
    background: rgba(72, 187, 120, 0.05);
}

.info-card.warning {
    border-left: 4px solid var(--accent-yellow);
    background: rgba(236, 201, 75, 0.05);
}

.info-card.error {
    border-left: 4px solid var(--accent-red);
    background: rgba(252, 129, 129, 0.05);
}

.info-card.info {
    border-left: 4px solid var(--accent-blue);
    background: rgba(99, 179, 237, 0.05);
}

/* ===== Monitoring Status ===== */
.monitoring-active {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 1rem;
    background: rgba(72, 187, 120, 0.15);
    border: 1px solid rgba(72, 187, 120, 0.3);
    border-radius: 9999px;
    color: var(--accent-green);
    font-size: 0.85rem;
    font-weight: 500;
}

.monitoring-active::before {
    content: '';
    width: 8px;
    height: 8px;
    background: var(--accent-green);
    border-radius: 50%;
    animation: blink 1.5s infinite;
}

@keyframes blink {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}

/* ===== Sidebar Styling ===== */
[data-testid="stSidebar"] {
    background: var(--bg-secondary);
    border-right: 1px solid var(--border-color);
}

[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    border-radius: 10px;
    font-weight: 600;
    padding: 0.75rem 1rem;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: var(--gradient-blue);
    border: none;
    color: white;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 15px rgba(99, 179, 237, 0.4);
}

/* ===== Chart Container ===== */
.chart-container {
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 1rem;
    margin: 1rem 0;
}

/* ===== Recommendation Cards ===== */
.recommendation {
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    padding: 1rem;
    background: var(--bg-card);
    border: 1px solid var(--border-color);
    border-radius: 12px;
    margin-bottom: 0.75rem;
    transition: all 0.2s ease;
}

.recommendation:hover {
    background: var(--bg-card-hover);
    border-color: var(--accent-purple);
}

.recommendation .icon {
    font-size: 1.25rem;
    color: var(--accent-purple);
}

.recommendation .text {
    color: var(--text-secondary);
    font-size: 0.9rem;
    line-height: 1.5;
}

/* ===== Hide Streamlit Branding ===== */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}

/* ===== Custom Metrics Row ===== */
.metrics-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 1rem;
    margin: 1.5rem 0;
}

/* ===== Sparkline Container ===== */
.sparkline {
    height: 30px;
    margin-top: 0.5rem;
    opacity: 0.7;
}
</style>
"""

CHART_THEME = {
    "paper_bgcolor": "rgba(30, 37, 54, 0)",
    "plot_bgcolor": "rgba(30, 37, 54, 0.5)",
    "font": {"color": "#a0aec0", "family": "Inter, sans-serif"},
    "title": {"font": {"color": "#f7fafc", "size": 16}},
    "xaxis": {
        "gridcolor": "rgba(45, 55, 72, 0.5)",
        "linecolor": "#2d3748",
        "tickfont": {"color": "#718096"},
    },
    "yaxis": {
        "gridcolor": "rgba(45, 55, 72, 0.5)",
        "linecolor": "#2d3748",
        "tickfont": {"color": "#718096"},
    },
    "legend": {
        "bgcolor": "rgba(30, 37, 54, 0.8)",
        "bordercolor": "#2d3748",
        "font": {"color": "#a0aec0"},
    },
}

COLORS = {
    "primary": "#63b3ed",
    "secondary": "#b794f4",
    "success": "#48bb78",
    "warning": "#ecc94b",
    "danger": "#fc8181",
    "info": "#76e4f7",
    "heap_used": "#63b3ed",
    "heap_total": "#4a5568",
    "dom_nodes": "#b794f4",
    "listeners": "#f6ad55",
    "gc_event": "#48bb78",
}
