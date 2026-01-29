"""Timer and interval tracking via CDP."""

from typing import List, Dict


def get_active_timers(cdp_session) -> Dict:
    """Get information about active timers and intervals.

    Returns:
        Dict with timer statistics and details
    """
    timer_info = {
        "intervals": [],
        "timeouts": [],
        "animation_frames": [],
        "total_intervals": 0,
        "total_timeouts": 0,
        "total_animation_frames": 0,
        "potential_leaks": [],
    }

    try:
        js_code = """
        (() => {
            const timerInfo = {
                intervals: [],
                timeouts: [],
                animationFrames: [],
                totalIntervals: 0,
                totalTimeouts: 0,
                longRunningIntervals: []
            };

            // Track timer IDs by intercepting - this won't catch existing timers
            // but we can estimate by checking common patterns

            // Check for interval patterns in window
            const checkForTimers = () => {
                const results = [];

                // Look for common timer storage patterns
                const patterns = [
                    'interval', 'timer', 'timeout', 'polling', 'refresh',
                    'update', 'tick', 'heartbeat', 'ping'
                ];

                for (const key of Object.keys(window)) {
                    try {
                        const val = window[key];
                        const keyLower = key.toLowerCase();

                        // Check if it looks like a timer ID (number)
                        if (typeof val === 'number' && val > 0 && val < 100000) {
                            for (const pattern of patterns) {
                                if (keyLower.includes(pattern)) {
                                    results.push({
                                        variable: key,
                                        id: val,
                                        type: keyLower.includes('interval') ? 'interval' : 'timeout'
                                    });
                                    break;
                                }
                            }
                        }

                        // Check for arrays of timer IDs
                        if (Array.isArray(val) && val.length > 0 && val.length < 1000) {
                            if (val.every(v => typeof v === 'number' && v > 0 && v < 100000)) {
                                for (const pattern of patterns) {
                                    if (keyLower.includes(pattern)) {
                                        results.push({
                                            variable: key,
                                            ids: val.slice(0, 20),
                                            count: val.length,
                                            type: 'timer_array'
                                        });
                                        break;
                                    }
                                }
                            }
                        }
                    } catch(e) {}
                }

                return results;
            };

            // Check for requestAnimationFrame patterns
            const checkForRAF = () => {
                const results = [];
                const rafPatterns = ['raf', 'animation', 'frame', 'render', 'draw'];

                for (const key of Object.keys(window)) {
                    try {
                        const keyLower = key.toLowerCase();
                        const val = window[key];

                        if (typeof val === 'number' && val > 0) {
                            for (const pattern of rafPatterns) {
                                if (keyLower.includes(pattern)) {
                                    results.push({variable: key, id: val});
                                    break;
                                }
                            }
                        }
                    } catch(e) {}
                }

                return results;
            };

            timerInfo.intervals = checkForTimers().filter(t => t.type === 'interval');
            timerInfo.timeouts = checkForTimers().filter(t => t.type === 'timeout');
            timerInfo.animationFrames = checkForRAF();

            // Estimate total active timers by checking max timer ID
            // This is a heuristic - not perfectly accurate
            try {
                const testId = setTimeout(() => {}, 0);
                clearTimeout(testId);
                timerInfo.estimatedMaxTimerId = testId;
            } catch(e) {}

            return timerInfo;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True,
            "timeout": 5000
        })

        data = result.get("result", {}).get("value", {})

        timer_info["intervals"] = data.get("intervals", [])
        timer_info["timeouts"] = data.get("timeouts", [])
        timer_info["animation_frames"] = data.get("animationFrames", [])
        timer_info["total_intervals"] = len(data.get("intervals", []))
        timer_info["total_timeouts"] = len(data.get("timeouts", []))
        timer_info["estimated_max_timer_id"] = data.get("estimatedMaxTimerId", 0)

        # Check for potential timer leaks
        for interval in timer_info["intervals"]:
            if interval.get("type") == "timer_array" and interval.get("count", 0) > 10:
                timer_info["potential_leaks"].append({
                    "variable": interval.get("variable"),
                    "count": interval.get("count"),
                    "reason": "Large array of timer IDs - possible accumulation"
                })

    except Exception as e:
        timer_info["error"] = str(e)

    return timer_info


def get_timer_history_analysis(timer_snapshots: List[Dict]) -> Dict:
    """Analyze timer history for leak patterns.

    Args:
        timer_snapshots: List of timer info dicts over time

    Returns:
        Analysis of timer trends
    """
    if len(timer_snapshots) < 2:
        return {"status": "insufficient_data"}

    analysis = {
        "trend": "stable",
        "interval_growth": 0,
        "timeout_growth": 0,
        "warnings": [],
    }

    # Compare first and last snapshots
    first = timer_snapshots[0]
    last = timer_snapshots[-1]

    interval_change = last.get("total_intervals", 0) - first.get("total_intervals", 0)
    timeout_change = last.get("total_timeouts", 0) - first.get("total_timeouts", 0)

    analysis["interval_growth"] = interval_change
    analysis["timeout_growth"] = timeout_change

    # Check for monotonic growth (leak indicator)
    interval_counts = [s.get("total_intervals", 0) for s in timer_snapshots]
    if all(interval_counts[i] <= interval_counts[i+1] for i in range(len(interval_counts)-1)):
        if interval_change > 5:
            analysis["trend"] = "growing"
            analysis["warnings"].append(
                f"Intervals growing monotonically: +{interval_change} over session"
            )

    # Check max timer ID growth
    if "estimated_max_timer_id" in first and "estimated_max_timer_id" in last:
        id_growth = last["estimated_max_timer_id"] - first["estimated_max_timer_id"]
        if id_growth > 1000:
            analysis["warnings"].append(
                f"High timer ID growth ({id_growth}) - many timers created/destroyed"
            )

    return analysis
