"""Console message and memory warning collection via CDP."""

from typing import List, Dict
from dataclasses import dataclass
from enum import Enum


class ConsoleLevel(Enum):
    """Console message severity levels."""
    LOG = "log"
    WARNING = "warning"
    ERROR = "error"
    INFO = "info"
    DEBUG = "debug"


@dataclass
class ConsoleMessage:
    """Represents a console message."""
    level: str
    text: str
    timestamp: float
    url: str = ""
    line: int = 0
    column: int = 0
    is_memory_related: bool = False


class ConsoleTracker:
    """Tracks console messages, especially memory-related ones."""

    MEMORY_KEYWORDS = [
        "memory", "heap", "leak", "gc", "garbage",
        "allocation", "oom", "out of memory",
        "maximum call stack", "stack overflow",
        "detached", "retained", "buffer"
    ]

    def __init__(self):
        self.messages: List[ConsoleMessage] = []
        self.memory_warnings: List[ConsoleMessage] = []
        self.error_count: int = 0
        self.warning_count: int = 0

    def get_console_stats(self, cdp_session) -> Dict:
        """Get console statistics and memory-related messages.

        Returns:
            Dict with console stats and memory warnings
        """
        stats = {
            "total_messages": 0,
            "errors": 0,
            "warnings": 0,
            "memory_related": [],
            "recent_errors": [],
            "js_exceptions": [],
        }

        try:
            # Get any console messages stored in window
            js_code = """
            (() => {
                const stats = {
                    memoryRelated: [],
                    recentErrors: [],
                    consoleMemory: null
                };

                // Check console.memory if available
                if (console.memory) {
                    stats.consoleMemory = {
                        jsHeapSizeLimit: console.memory.jsHeapSizeLimit,
                        totalJSHeapSize: console.memory.totalJSHeapSize,
                        usedJSHeapSize: console.memory.usedJSHeapSize
                    };
                }

                // Check for error tracking in common libraries
                if (window.__errorLog) {
                    stats.recentErrors = window.__errorLog.slice(-10);
                }

                // Check window.onerror history if tracked
                if (window._errorHistory) {
                    stats.recentErrors = window._errorHistory.slice(-10);
                }

                return stats;
            })()
            """

            result = cdp_session.send("Runtime.evaluate", {
                "expression": js_code,
                "returnByValue": True
            })

            data = result.get("result", {}).get("value", {})

            if data.get("consoleMemory"):
                mem = data["consoleMemory"]
                usage_percent = (mem["usedJSHeapSize"] / mem["jsHeapSizeLimit"]) * 100
                if usage_percent > 80:
                    stats["memory_related"].append({
                        "type": "high_memory_usage",
                        "message": f"JS heap at {usage_percent:.1f}% of limit",
                        "details": mem
                    })

            stats["recent_errors"] = data.get("recentErrors", [])

        except Exception as e:
            stats["error"] = str(e)

        return stats

    def check_for_memory_warnings(self, cdp_session) -> List[Dict]:
        """Check for memory-specific warnings and issues.

        Returns:
            List of memory warning dicts
        """
        warnings = []

        try:
            js_code = """
            (() => {
                const warnings = [];

                // Check heap usage vs limit
                if (console.memory) {
                    const usage = console.memory.usedJSHeapSize;
                    const limit = console.memory.jsHeapSizeLimit;
                    const percent = (usage / limit) * 100;

                    if (percent > 90) {
                        warnings.push({
                            severity: 'critical',
                            type: 'heap_near_limit',
                            message: `Heap usage critical: ${percent.toFixed(1)}% of limit`,
                            value: percent
                        });
                    } else if (percent > 75) {
                        warnings.push({
                            severity: 'warning',
                            type: 'heap_high',
                            message: `Heap usage high: ${percent.toFixed(1)}% of limit`,
                            value: percent
                        });
                    }
                }

                // Check for large arrays that might indicate leaks
                const checkLargeArrays = () => {
                    const largeArrays = [];
                    for (const key of Object.keys(window)) {
                        try {
                            const val = window[key];
                            if (Array.isArray(val) && val.length > 10000) {
                                largeArrays.push({
                                    variable: key,
                                    length: val.length
                                });
                            }
                        } catch(e) {}
                    }
                    return largeArrays;
                };

                const largeArrays = checkLargeArrays();
                if (largeArrays.length > 0) {
                    warnings.push({
                        severity: 'warning',
                        type: 'large_arrays',
                        message: `Found ${largeArrays.length} large arrays in global scope`,
                        details: largeArrays.slice(0, 5)
                    });
                }

                // Check for potential circular references
                // (simplified - just checks for self-referencing objects)
                const checkCircular = () => {
                    let circularCount = 0;
                    for (const key of Object.keys(window).slice(0, 100)) {
                        try {
                            const val = window[key];
                            if (val && typeof val === 'object' && val[key] === val) {
                                circularCount++;
                            }
                        } catch(e) {}
                    }
                    return circularCount;
                };

                const circularCount = checkCircular();
                if (circularCount > 0) {
                    warnings.push({
                        severity: 'info',
                        type: 'potential_circular',
                        message: `Found ${circularCount} potential circular references`,
                        value: circularCount
                    });
                }

                return warnings;
            })()
            """

            result = cdp_session.send("Runtime.evaluate", {
                "expression": js_code,
                "returnByValue": True
            })

            warnings = result.get("result", {}).get("value", [])

        except Exception as e:
            warnings.append({
                "severity": "error",
                "type": "check_failed",
                "message": f"Failed to check memory warnings: {str(e)}"
            })

        return warnings


def get_performance_warnings(cdp_session) -> List[Dict]:
    """Get performance-related warnings that may indicate memory issues."""
    warnings = []

    try:
        js_code = """
        (() => {
            const warnings = [];

            // Check for long tasks
            if (window.PerformanceObserver) {
                // Can't get historical long tasks, but can check recent performance
            }

            // Check navigation timing for slow loads
            const nav = performance.getEntriesByType('navigation')[0];
            if (nav) {
                const loadTime = nav.loadEventEnd - nav.startTime;
                if (loadTime > 5000) {
                    warnings.push({
                        type: 'slow_load',
                        message: `Page load took ${(loadTime/1000).toFixed(1)}s`,
                        value: loadTime
                    });
                }
            }

            // Check for many reflows/layouts
            const layoutShifts = performance.getEntriesByType('layout-shift');
            if (layoutShifts.length > 10) {
                warnings.push({
                    type: 'layout_shifts',
                    message: `${layoutShifts.length} layout shifts detected`,
                    value: layoutShifts.length
                });
            }

            return warnings;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        warnings = result.get("result", {}).get("value", [])

    except Exception:
        pass

    return warnings
