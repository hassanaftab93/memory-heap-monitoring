"""Garbage collection event detection."""

from typing import Optional

from heap_monitor.utils import bytes_to_mb


def detect_gc_event(prev_metrics: Optional[dict], curr_metrics: Optional[dict]) -> Optional[dict]:
    """Detect if a GC event likely occurred between measurements.

    Args:
        prev_metrics: Previous performance metrics
        curr_metrics: Current performance metrics

    Returns:
        Dict with GC event info if detected, None otherwise
    """
    if not prev_metrics or not curr_metrics:
        return None

    prev_used = prev_metrics.get("JSHeapUsedSize", 0)
    curr_used = curr_metrics.get("JSHeapUsedSize", 0)

    drop = prev_used - curr_used
    drop_mb = bytes_to_mb(drop)

    if drop_mb > 0.5:
        return {
            "type": "GC",
            "reclaimed_mb": drop_mb,
            "description": f"GC reclaimed {drop_mb:.2f} MB"
        }
    return None
