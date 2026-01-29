"""Entry point for running the application as a module.

Usage:
    python -m heap_monitor

Or with streamlit directly:
    streamlit run src/heap_monitor/app.py
"""

import subprocess
import sys
from pathlib import Path


def main():
    """Run the Streamlit application."""
    app_path = Path(__file__).parent / "app.py"
    subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)])


if __name__ == "__main__":
    main()
