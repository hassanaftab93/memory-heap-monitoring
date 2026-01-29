"""Memory leak scoring and heuristics."""

from typing import Dict, List, Optional


def calculate_leak_score(
    memory_history: List[Dict],
    object_stats_history: List[Dict],
    gc_events: List[Dict],
    detached_nodes: Dict,
    timer_info: Dict,
    closure_info: Dict
) -> Dict:
    """Calculate an overall memory leak score based on multiple heuristics.

    Args:
        memory_history: List of memory metrics over time
        object_stats_history: List of object statistics over time
        gc_events: List of GC events
        detached_nodes: Detached node information
        timer_info: Timer/interval information
        closure_info: Closure leak information

    Returns:
        Dict with leak score (0-100) and breakdown
    """
    score_breakdown = {
        "overall_score": 0,
        "max_score": 100,
        "risk_level": "low",
        "factors": [],
        "recommendations": []
    }

    total_score = 0

    # Factor 1: Memory growth trend (0-25 points)
    trend_score = _score_memory_trend(memory_history)
    total_score += trend_score["score"]
    score_breakdown["factors"].append({
        "name": "Memory Trend",
        "score": trend_score["score"],
        "max": 25,
        "detail": trend_score["detail"]
    })
    if trend_score.get("recommendation"):
        score_breakdown["recommendations"].append(trend_score["recommendation"])

    # Factor 2: GC effectiveness (0-20 points)
    gc_score = _score_gc_effectiveness(memory_history, gc_events)
    total_score += gc_score["score"]
    score_breakdown["factors"].append({
        "name": "GC Effectiveness",
        "score": gc_score["score"],
        "max": 20,
        "detail": gc_score["detail"]
    })
    if gc_score.get("recommendation"):
        score_breakdown["recommendations"].append(gc_score["recommendation"])

    # Factor 3: Object accumulation (0-20 points)
    obj_score = _score_object_accumulation(object_stats_history)
    total_score += obj_score["score"]
    score_breakdown["factors"].append({
        "name": "Object Accumulation",
        "score": obj_score["score"],
        "max": 20,
        "detail": obj_score["detail"]
    })
    if obj_score.get("recommendation"):
        score_breakdown["recommendations"].append(obj_score["recommendation"])

    # Factor 4: Detached DOM nodes (0-15 points)
    detached_score = _score_detached_nodes(detached_nodes)
    total_score += detached_score["score"]
    score_breakdown["factors"].append({
        "name": "Detached Nodes",
        "score": detached_score["score"],
        "max": 15,
        "detail": detached_score["detail"]
    })
    if detached_score.get("recommendation"):
        score_breakdown["recommendations"].append(detached_score["recommendation"])

    # Factor 5: Timer/Interval issues (0-10 points)
    timer_score = _score_timers(timer_info)
    total_score += timer_score["score"]
    score_breakdown["factors"].append({
        "name": "Timer Issues",
        "score": timer_score["score"],
        "max": 10,
        "detail": timer_score["detail"]
    })
    if timer_score.get("recommendation"):
        score_breakdown["recommendations"].append(timer_score["recommendation"])

    # Factor 6: Closure issues (0-10 points)
    closure_score = _score_closures(closure_info)
    total_score += closure_score["score"]
    score_breakdown["factors"].append({
        "name": "Closure Issues",
        "score": closure_score["score"],
        "max": 10,
        "detail": closure_score["detail"]
    })
    if closure_score.get("recommendation"):
        score_breakdown["recommendations"].append(closure_score["recommendation"])

    score_breakdown["overall_score"] = total_score

    # Determine risk level
    if total_score >= 70:
        score_breakdown["risk_level"] = "critical"
    elif total_score >= 50:
        score_breakdown["risk_level"] = "high"
    elif total_score >= 30:
        score_breakdown["risk_level"] = "medium"
    else:
        score_breakdown["risk_level"] = "low"

    return score_breakdown


def _score_memory_trend(memory_history: List[Dict]) -> Dict:
    """Score based on memory growth trend."""
    result = {"score": 0, "detail": ""}

    if len(memory_history) < 5:
        result["detail"] = "Insufficient data"
        return result

    heap_values = [m.get("JSHeapUsedSize_MB", 0) for m in memory_history]
    first_value = heap_values[0]
    last_value = heap_values[-1]

    # Calculate growth
    growth = last_value - first_value
    growth_percent = (growth / first_value * 100) if first_value > 0 else 0

    # Check for monotonic growth
    increasing_count = sum(1 for i in range(1, len(heap_values)) if heap_values[i] > heap_values[i-1])
    increasing_ratio = increasing_count / (len(heap_values) - 1)

    if increasing_ratio > 0.9 and growth > 10:  # 90% increasing, >10MB growth
        result["score"] = 25
        result["detail"] = f"Severe: Memory growing monotonically (+{growth:.1f}MB, {growth_percent:.0f}%)"
        result["recommendation"] = "Critical memory leak detected - investigate immediately"
    elif increasing_ratio > 0.7 and growth > 5:
        result["score"] = 18
        result["detail"] = f"High: Consistent growth (+{growth:.1f}MB)"
        result["recommendation"] = "Likely memory leak - check for uncleaned references"
    elif growth > 20:  # Large absolute growth
        result["score"] = 15
        result["detail"] = f"Moderate: Significant growth (+{growth:.1f}MB)"
        result["recommendation"] = "Monitor for continued growth"
    elif growth > 5:
        result["score"] = 8
        result["detail"] = f"Minor: Some growth (+{growth:.1f}MB)"
    else:
        result["score"] = 0
        result["detail"] = "Stable: No significant growth"

    return result


def _score_gc_effectiveness(memory_history: List[Dict], gc_events: List[Dict]) -> Dict:
    """Score based on GC effectiveness."""
    result = {"score": 0, "detail": ""}

    if len(memory_history) < 5:
        result["detail"] = "Insufficient data"
        return result

    heap_values = [m.get("JSHeapUsedSize_MB", 0) for m in memory_history]

    # Calculate how much GC reclaimed
    total_reclaimed = sum(gc.get("reclaimed_mb", 0) for gc in gc_events)

    # Calculate total allocations (sum of positive changes)
    allocations = sum(
        heap_values[i] - heap_values[i-1]
        for i in range(1, len(heap_values))
        if heap_values[i] > heap_values[i-1]
    )

    if allocations > 0:
        effectiveness = total_reclaimed / allocations
    else:
        effectiveness = 1.0 if total_reclaimed > 0 else 0.5

    if effectiveness < 0.3 and allocations > 10:
        result["score"] = 20
        result["detail"] = f"Poor: GC only reclaiming {effectiveness*100:.0f}% of allocations"
        result["recommendation"] = "Objects are being retained - check for references"
    elif effectiveness < 0.6 and allocations > 5:
        result["score"] = 12
        result["detail"] = f"Fair: GC reclaiming {effectiveness*100:.0f}% of allocations"
    elif len(gc_events) == 0 and allocations > 10:
        result["score"] = 15
        result["detail"] = "Warning: No GC events observed despite allocations"
        result["recommendation"] = "Memory may be accumulating without cleanup"
    else:
        result["score"] = 0
        result["detail"] = f"Good: GC is working effectively ({effectiveness*100:.0f}% reclaimed)"

    return result


def _score_object_accumulation(object_stats_history: List[Dict]) -> Dict:
    """Score based on object type accumulation patterns."""
    result = {"score": 0, "detail": ""}

    if len(object_stats_history) < 2:
        result["detail"] = "Insufficient data"
        return result

    first_stats = object_stats_history[0]
    last_stats = object_stats_history[-1]

    growing_types = []
    for obj_type in last_stats:
        first_count = first_stats.get(obj_type, 0)
        last_count = last_stats.get(obj_type, 0)
        growth = last_count - first_count

        if first_count > 0:
            growth_percent = (growth / first_count) * 100
            if growth > 100 and growth_percent > 20:
                growing_types.append({
                    "type": obj_type,
                    "growth": growth,
                    "percent": growth_percent
                })

    if len(growing_types) >= 3:
        result["score"] = 20
        result["detail"] = f"Multiple object types growing: {', '.join(t['type'] for t in growing_types[:3])}"
        result["recommendation"] = "Check for object creation without cleanup"
    elif len(growing_types) >= 1:
        result["score"] = 10
        worst = max(growing_types, key=lambda x: x["growth"])
        result["detail"] = f"{worst['type']} growing by {worst['growth']} (+{worst['percent']:.0f}%)"
    else:
        result["score"] = 0
        result["detail"] = "Object counts stable"

    return result


def _score_detached_nodes(detached_nodes: Dict) -> Dict:
    """Score based on detached DOM nodes."""
    result = {"score": 0, "detail": ""}

    count = detached_nodes.get("count", 0)

    if count > 50:
        result["score"] = 15
        result["detail"] = f"Critical: {count} detached DOM nodes found"
        result["recommendation"] = "Major DOM leak - remove references to deleted elements"
    elif count > 20:
        result["score"] = 10
        result["detail"] = f"High: {count} detached DOM nodes found"
        result["recommendation"] = "Clean up references to removed DOM elements"
    elif count > 5:
        result["score"] = 5
        result["detail"] = f"Some detached nodes: {count}"
    else:
        result["score"] = 0
        result["detail"] = "No significant detached nodes"

    return result


def _score_timers(timer_info: Dict) -> Dict:
    """Score based on timer/interval issues."""
    result = {"score": 0, "detail": ""}

    leaks = timer_info.get("potential_leaks", [])
    total_intervals = timer_info.get("total_intervals", 0)

    if len(leaks) > 0:
        result["score"] = 10
        result["detail"] = f"Timer accumulation detected: {len(leaks)} potential leaks"
        result["recommendation"] = "Clear intervals/timeouts when no longer needed"
    elif total_intervals > 20:
        result["score"] = 5
        result["detail"] = f"Many active intervals: {total_intervals}"
    else:
        result["score"] = 0
        result["detail"] = "No timer issues detected"

    return result


def _score_closures(closure_info: Dict) -> Dict:
    """Score based on closure issues."""
    result = {"score": 0, "detail": ""}

    leaks = closure_info.get("potential_leaks", [])
    large_closures = len(closure_info.get("large_scope_closures", []))

    high_severity = sum(1 for l in leaks if l.get("severity") == "high")

    if high_severity > 2:
        result["score"] = 10
        result["detail"] = f"{high_severity} high-risk closures detected"
        result["recommendation"] = "Review closures capturing large scopes or DOM references"
    elif len(leaks) > 0:
        result["score"] = 5
        result["detail"] = f"{len(leaks)} potential closure leaks"
    elif large_closures > 5:
        result["score"] = 3
        result["detail"] = f"{large_closures} large closures found"
    else:
        result["score"] = 0
        result["detail"] = "No closure issues detected"

    return result


def get_leak_summary(score_data: Dict) -> str:
    """Generate a human-readable summary of the leak score.

    Args:
        score_data: Output from calculate_leak_score

    Returns:
        Summary string
    """
    score = score_data["overall_score"]
    risk = score_data["risk_level"]

    if risk == "critical":
        return f"🔴 CRITICAL ({score}/100): High probability of memory leaks. Immediate investigation recommended."
    elif risk == "high":
        return f"🟠 HIGH RISK ({score}/100): Likely memory leaks detected. Review recommendations."
    elif risk == "medium":
        return f"🟡 MEDIUM ({score}/100): Some concerning patterns. Monitor closely."
    else:
        return f"🟢 LOW RISK ({score}/100): No significant leak indicators."
