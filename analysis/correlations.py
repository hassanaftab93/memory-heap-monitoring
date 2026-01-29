"""Correlation analysis between metrics and heap size."""

from typing import List

import pandas as pd


def calculate_correlations(df: pd.DataFrame) -> List[dict]:
    """Calculate correlations between metrics and heap size.

    Args:
        df: DataFrame with metrics history

    Returns:
        List of correlation dicts sorted by absolute correlation value
    """
    correlations = []

    if len(df) < 3:
        return correlations

    heap_col = "JSHeapUsedSize_MB"

    metrics_to_correlate = [
        ("dom_nodes", "DOM Nodes"),
        ("Documents", "Documents"),
        ("Frames", "Frames"),
        ("JSEventListeners", "Event Listeners"),
        ("LayoutObjects", "Layout Objects"),
        ("Nodes", "Nodes"),
    ]

    for col, name in metrics_to_correlate:
        if col in df.columns and df[col].std() > 0:
            corr = df[heap_col].corr(df[col])
            if not pd.isna(corr):
                correlations.append({
                    "metric": name,
                    "correlation": corr,
                    "interpretation": interpret_correlation(corr)
                })

    return sorted(correlations, key=lambda x: abs(x["correlation"]), reverse=True)


def interpret_correlation(corr: float) -> str:
    """Interpret correlation value as human-readable description."""
    if corr > 0.7:
        return "Strong positive - this metric grows with heap"
    elif corr > 0.4:
        return "Moderate positive - somewhat related to heap growth"
    elif corr > 0.1:
        return "Weak positive - minor relationship"
    elif corr > -0.1:
        return "No significant relationship"
    elif corr > -0.4:
        return "Weak negative - slight inverse relationship"
    elif corr > -0.7:
        return "Moderate negative - inversely related"
    else:
        return "Strong negative - grows as heap shrinks"
