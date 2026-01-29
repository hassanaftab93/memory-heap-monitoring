# Browser Heap Memory Monitor

A comprehensive Python-based tool for monitoring and analyzing browser heap memory usage in real-time. Uses Playwright with Chrome DevTools Protocol (CDP) to detect memory leaks, analyze memory patterns, and provide intelligent recommendations for optimizing JavaScript applications.

## Features

### Real-Time Monitoring
- **Heap Memory Tracking** - Continuously monitors JS heap used/total size
- **DOM Metrics** - Tracks DOM node count, layout objects, frames
- **Event Listeners** - Monitors active event listeners across the page
- **Memory Snapshots** - Collects heap snapshots for deep analysis

### Memory Leak Detection
- **Leak Scoring Algorithm** - Calculates 0-100 risk score based on memory growth trends, GC effectiveness, object accumulation, detached DOM nodes, and closure leaks
- **Risk Levels** - Critical, High, Medium, Low classifications
- **Actionable Recommendations** - Specific suggestions to fix identified issues

### Analysis Capabilities
- **Memory Trends** - Linear regression-based growth prediction
- **Why Changed Analysis** - Detailed breakdown of memory change causes
- **Object Tracking** - Monitors object type counts (Arrays, Functions, Promises, etc.)
- **GC Detection** - Identifies garbage collection events and timing
- **Timer/Interval Leaks** - Detects active handlers not properly cleared
- **Network Correlation** - Links memory spikes to network activity
- **DOM Analysis** - Detached node detection, DOM bloat patterns
- **Closure Detection** - Identifies closures holding large references

### Framework Support
- Auto-detects React, Vue, Angular, Svelte
- Framework-specific component memory analysis
- Version detection

## Installation

### Prerequisites
- Python >= 3.10
- Chromium browser (installed via Playwright)

### Option 1: Local Installation

```bash
# Clone the repository
git clone <repository-url>
cd monitoring

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install package
pip install -e .

# Install Playwright browsers
playwright install chromium
```

### Option 2: Docker

```bash
cd docker
docker-compose up

# Access at http://localhost:8501
```

## Usage

### Run the Application

```bash
# Using entry point
heap-monitor

# Or as Python module
python -m heap_monitor

# Or directly with Streamlit
streamlit run src/heap_monitor/app.py
```

### Web Interface

1. Enter the URL to monitor in the sidebar
2. Configure monitoring duration and sampling interval
3. Click "Start Monitoring"
4. View real-time metrics and analysis in the dashboard

## Project Structure

```
monitoring/
├── src/heap_monitor/           # Main package
│   ├── app.py                  # Streamlit web application
│   ├── collectors/             # CDP data collection modules
│   │   ├── console.py          # Console message tracking
│   │   ├── dom.py              # DOM metrics
│   │   ├── heap.py             # Heap memory stats
│   │   ├── network.py          # Network request tracking
│   │   ├── performance.py      # Performance metrics
│   │   ├── snapshots.py        # Heap snapshots
│   │   └── timers.py           # Timer/interval detection
│   ├── analysis/               # Memory analysis algorithms
│   │   ├── closures.py         # Closure leak detection
│   │   ├── correlations.py     # Metric correlations
│   │   ├── domsize.py          # DOM size analysis
│   │   ├── frameworks.py       # Framework detection
│   │   ├── gc.py               # GC event detection
│   │   ├── leakscore.py        # Leak scoring
│   │   ├── memory.py           # Memory change analysis
│   │   ├── retainers.py        # Retainer path analysis
│   │   └── trends.py           # Trend prediction
│   ├── core/                   # Core monitoring logic
│   │   └── monitoring.py       # Main monitoring loop
│   └── ui/                     # Streamlit UI components
│       ├── charts.py           # Plotly charts
│       ├── components.py       # Reusable components
│       ├── styles.py           # CSS styling
│       └── tabs.py             # Tab sections
├── docker/                     # Docker configuration
│   ├── Dockerfile
│   └── docker-compose.yml
├── tests/                      # Test directory
├── pyproject.toml              # Project configuration
└── requirements.txt            # Dependencies
```

## Architecture

```
Streamlit UI (app.py)
    │
    ▼
User Configuration (URL, duration, interval)
    │
    ▼
core/monitoring.py (Main Loop)
    ├─► collectors/ (Data Gathering via CDP)
    ├─► analysis/ (Processing & Detection)
    └─► ui/ (Visualization)
```

## Dependencies

| Package | Purpose |
|---------|---------|
| streamlit | Web UI framework |
| playwright | Browser automation & CDP |
| pandas | Data analysis |
| plotly | Interactive charts |

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run linter
ruff check src/

# Run type checker
mypy src/

# Run tests
pytest
```

## Configuration

The application can be configured through the Streamlit sidebar:

- **URL** - Target webpage to monitor
- **Duration** - Monitoring duration in seconds
- **Sampling Interval** - Time between metric collections

## Docker

The multi-stage Dockerfile provides:
- Minimal image size with only runtime dependencies
- Non-root user execution for security
- Health checks on Streamlit endpoint
- Resource limits (2 CPU, 2GB RAM)

## License

MIT
