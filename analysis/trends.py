"""Memory trend prediction and analysis."""

from typing import Dict, List, Optional, Tuple
import pandas as pd


def predict_memory_trend(memory_history: List[Dict]) -> Dict:
    """Predict future memory usage based on historical data.

    Args:
        memory_history: List of memory metrics over time

    Returns:
        Dict with trend analysis and predictions
    """
    prediction = {
        "trend": "stable",
        "slope_mb_per_second": 0,
        "slope_mb_per_minute": 0,
        "estimated_time_to_threshold": None,
        "confidence": "low",
        "analysis": [],
    }

    if len(memory_history) < 5:
        prediction["analysis"].append("Insufficient data for trend analysis (need 5+ samples)")
        return prediction

    try:
        df = pd.DataFrame(memory_history)

        if "JSHeapUsedSize_MB" not in df.columns or "elapsed_seconds" not in df.columns:
            prediction["analysis"].append("Missing required columns")
            return prediction

        # Calculate linear regression manually
        x = df["elapsed_seconds"].values
        y = df["JSHeapUsedSize_MB"].values

        n = len(x)
        x_mean = sum(x) / n
        y_mean = sum(y) / n

        # Calculate slope and intercept
        numerator = sum((x[i] - x_mean) * (y[i] - y_mean) for i in range(n))
        denominator = sum((x[i] - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            prediction["analysis"].append("Cannot calculate trend (no time variance)")
            return prediction

        slope = numerator / denominator
        intercept = y_mean - slope * x_mean

        # Calculate R-squared for confidence
        y_pred = [slope * x[i] + intercept for i in range(n)]
        ss_res = sum((y[i] - y_pred[i]) ** 2 for i in range(n))
        ss_tot = sum((y[i] - y_mean) ** 2 for i in range(n))
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        prediction["slope_mb_per_second"] = slope
        prediction["slope_mb_per_minute"] = slope * 60
        prediction["r_squared"] = r_squared

        # Determine confidence based on R-squared
        if r_squared > 0.8:
            prediction["confidence"] = "high"
        elif r_squared > 0.5:
            prediction["confidence"] = "medium"
        else:
            prediction["confidence"] = "low"

        # Determine trend
        if slope > 0.01:  # Growing more than 0.01 MB/second
            prediction["trend"] = "growing"
            prediction["analysis"].append(
                f"Memory is growing at ~{slope * 60:.2f} MB/minute"
            )

            # Estimate time to reach thresholds
            current_mb = y[-1]
            thresholds = [100, 256, 512, 1024, 2048]  # MB

            for threshold in thresholds:
                if current_mb < threshold:
                    seconds_to_threshold = (threshold - current_mb) / slope
                    if seconds_to_threshold > 0:
                        minutes = seconds_to_threshold / 60
                        prediction["estimated_time_to_threshold"] = {
                            "threshold_mb": threshold,
                            "seconds": seconds_to_threshold,
                            "minutes": minutes,
                            "formatted": _format_time(seconds_to_threshold)
                        }
                        prediction["analysis"].append(
                            f"At current rate, will reach {threshold}MB in {_format_time(seconds_to_threshold)}"
                        )
                        break

        elif slope < -0.01:  # Shrinking
            prediction["trend"] = "shrinking"
            prediction["analysis"].append(
                f"Memory is decreasing at ~{abs(slope * 60):.2f} MB/minute"
            )
        else:
            prediction["trend"] = "stable"
            prediction["analysis"].append("Memory usage is relatively stable")

        # Analyze volatility
        if len(y) > 2:
            diffs = [abs(y[i] - y[i-1]) for i in range(1, len(y))]
            avg_diff = sum(diffs) / len(diffs)
            max_diff = max(diffs)

            if max_diff > 5:  # >5MB jumps
                prediction["volatility"] = "high"
                prediction["analysis"].append(
                    f"High memory volatility detected (max change: {max_diff:.1f}MB)"
                )
            elif avg_diff > 1:
                prediction["volatility"] = "medium"
            else:
                prediction["volatility"] = "low"

    except Exception as e:
        prediction["error"] = str(e)

    return prediction


def _format_time(seconds: float) -> str:
    """Format seconds into a human-readable string."""
    if seconds < 60:
        return f"{seconds:.0f} seconds"
    elif seconds < 3600:
        return f"{seconds / 60:.1f} minutes"
    else:
        return f"{seconds / 3600:.1f} hours"


def analyze_growth_pattern(memory_history: List[Dict]) -> Dict:
    """Analyze the pattern of memory growth.

    Args:
        memory_history: List of memory metrics over time

    Returns:
        Dict with growth pattern analysis
    """
    pattern = {
        "type": "unknown",
        "characteristics": [],
        "gc_effectiveness": None,
        "leak_probability": "low"
    }

    if len(memory_history) < 10:
        return pattern

    try:
        heap_values = [m.get("JSHeapUsedSize_MB", 0) for m in memory_history]

        # Check for sawtooth pattern (GC working)
        drops = []
        rises = []
        for i in range(1, len(heap_values)):
            diff = heap_values[i] - heap_values[i-1]
            if diff < -0.5:  # Significant drop (likely GC)
                drops.append(abs(diff))
            elif diff > 0.1:
                rises.append(diff)

        if len(drops) > 0 and len(rises) > 0:
            avg_drop = sum(drops) / len(drops)
            avg_rise = sum(rises) / len(rises)
            total_rises = sum(rises)
            total_drops = sum(drops)

            pattern["gc_events"] = len(drops)
            pattern["avg_gc_reclaim_mb"] = avg_drop

            # Calculate GC effectiveness
            if total_rises > 0:
                effectiveness = total_drops / total_rises
                pattern["gc_effectiveness"] = min(effectiveness, 1.0)

                if effectiveness > 0.9:
                    pattern["type"] = "healthy_sawtooth"
                    pattern["characteristics"].append("GC is effectively reclaiming memory")
                    pattern["leak_probability"] = "low"
                elif effectiveness > 0.5:
                    pattern["type"] = "gradual_growth"
                    pattern["characteristics"].append("GC reclaims some memory, but not all")
                    pattern["leak_probability"] = "medium"
                else:
                    pattern["type"] = "sustained_growth"
                    pattern["characteristics"].append("GC is not keeping up with allocations")
                    pattern["leak_probability"] = "high"

        # Check if baseline is increasing
        window_size = min(5, len(heap_values) // 3)
        if window_size > 0:
            first_baseline = min(heap_values[:window_size])
            last_baseline = min(heap_values[-window_size:])

            if last_baseline > first_baseline * 1.2:  # 20% increase in baseline
                pattern["characteristics"].append(
                    f"Baseline memory increased by {((last_baseline/first_baseline) - 1) * 100:.0f}%"
                )
                if pattern["leak_probability"] == "low":
                    pattern["leak_probability"] = "medium"

        # Check for monotonic growth (worst case)
        increasing = all(
            heap_values[i] <= heap_values[i+1]
            for i in range(len(heap_values) - 1)
        )
        if increasing and len(heap_values) > 10:
            pattern["type"] = "monotonic_growth"
            pattern["characteristics"].append("Memory is monotonically increasing (no GC observed)")
            pattern["leak_probability"] = "high"

    except Exception as e:
        pattern["error"] = str(e)

    return pattern


def calculate_memory_statistics(memory_history: List[Dict]) -> Dict:
    """Calculate statistical measures of memory usage.

    Args:
        memory_history: List of memory metrics over time

    Returns:
        Dict with memory statistics
    """
    stats = {
        "min_mb": 0,
        "max_mb": 0,
        "mean_mb": 0,
        "median_mb": 0,
        "std_dev_mb": 0,
        "range_mb": 0,
    }

    if not memory_history:
        return stats

    try:
        heap_values = [m.get("JSHeapUsedSize_MB", 0) for m in memory_history]

        stats["min_mb"] = min(heap_values)
        stats["max_mb"] = max(heap_values)
        stats["mean_mb"] = sum(heap_values) / len(heap_values)
        stats["range_mb"] = stats["max_mb"] - stats["min_mb"]

        # Median
        sorted_values = sorted(heap_values)
        n = len(sorted_values)
        if n % 2 == 0:
            stats["median_mb"] = (sorted_values[n//2 - 1] + sorted_values[n//2]) / 2
        else:
            stats["median_mb"] = sorted_values[n//2]

        # Standard deviation
        variance = sum((v - stats["mean_mb"]) ** 2 for v in heap_values) / len(heap_values)
        stats["std_dev_mb"] = variance ** 0.5

    except Exception as e:
        stats["error"] = str(e)

    return stats
