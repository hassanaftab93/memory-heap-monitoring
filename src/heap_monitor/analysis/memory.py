"""Memory change analysis."""

from typing import List, Optional


def analyze_memory_change(
    prev_entry: Optional[dict],
    curr_entry: Optional[dict],
    prev_obj_stats: Optional[dict],
    curr_obj_stats: Optional[dict]
) -> List[dict]:
    """Analyze what caused memory change with detailed breakdown.

    Args:
        prev_entry: Previous metrics entry
        curr_entry: Current metrics entry
        prev_obj_stats: Previous object statistics
        curr_obj_stats: Current object statistics

    Returns:
        List of annotation dicts describing memory changes
    """
    if not prev_entry or not curr_entry:
        return []

    annotations = []
    heap_change = curr_entry.get("JSHeapUsedSize_MB", 0) - prev_entry.get("JSHeapUsedSize_MB", 0)

    if abs(heap_change) > 0.3:
        reasons = []
        details = []

        # Check DOM node change
        dom_change = curr_entry.get("dom_nodes", 0) - prev_entry.get("dom_nodes", 0)
        if abs(dom_change) > 50:
            reasons.append(f"DOM {'+' if dom_change > 0 else ''}{dom_change} nodes")
            details.append(
                f"DOM nodes changed from {prev_entry.get('dom_nodes', 0)} "
                f"to {curr_entry.get('dom_nodes', 0)}"
            )

        # Check event listener change
        listener_change = curr_entry.get("JSEventListeners", 0) - prev_entry.get("JSEventListeners", 0)
        if abs(listener_change) > 5:
            reasons.append(f"Listeners {'+' if listener_change > 0 else ''}{listener_change}")
            details.append(
                f"Event listeners changed from {prev_entry.get('JSEventListeners', 0)} "
                f"to {curr_entry.get('JSEventListeners', 0)}"
            )

        # Check object count changes
        if prev_obj_stats and curr_obj_stats:
            for obj_type in curr_obj_stats:
                prev_count = prev_obj_stats.get(obj_type, 0)
                curr_count = curr_obj_stats.get(obj_type, 0)
                change = curr_count - prev_count
                if abs(change) > 100:
                    reasons.append(f"{obj_type} {'+' if change > 0 else ''}{change}")
                    details.append(f"{obj_type} changed from {prev_count} to {curr_count}")

        # GC detection
        if heap_change < -0.5:
            reasons.append("GC occurred")

        # If no specific reasons found but memory changed
        if not reasons and abs(heap_change) > 0.5:
            reasons.append("Internal allocations")

        if reasons:
            annotations.append({
                "time": curr_entry.get("elapsed_seconds", 0),
                "heap_change_mb": heap_change,
                "reasons": reasons,
                "details": details
            })

    return annotations
