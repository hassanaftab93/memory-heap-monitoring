"""Memory analysis functions."""

from .gc import detect_gc_event
from .memory import analyze_memory_change
from .correlations import calculate_correlations, interpret_correlation
from .retainers import get_retainer_info, find_detached_dom_retainers
from .closures import detect_closure_leaks, find_leaked_closures
from .trends import predict_memory_trend, analyze_growth_pattern, calculate_memory_statistics
from .leakscore import calculate_leak_score, get_leak_summary
from .domsize import analyze_dom_size, get_dom_memory_estimate, find_dom_bloat_patterns
from .frameworks import (
    detect_framework,
    get_react_component_stats,
    get_vue_component_stats,
    get_framework_memory_analysis,
    track_component_changes,
)

__all__ = [
    # GC
    "detect_gc_event",
    # Memory change
    "analyze_memory_change",
    # Correlations
    "calculate_correlations",
    "interpret_correlation",
    # Retainers
    "get_retainer_info",
    "find_detached_dom_retainers",
    # Closures
    "detect_closure_leaks",
    "find_leaked_closures",
    # Trends
    "predict_memory_trend",
    "analyze_growth_pattern",
    "calculate_memory_statistics",
    # Leak score
    "calculate_leak_score",
    "get_leak_summary",
    # DOM size
    "analyze_dom_size",
    "get_dom_memory_estimate",
    "find_dom_bloat_patterns",
    # Frameworks
    "detect_framework",
    "get_react_component_stats",
    "get_vue_component_stats",
    "get_framework_memory_analysis",
    "track_component_changes",
]
