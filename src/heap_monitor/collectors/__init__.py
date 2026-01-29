"""CDP data collectors for browser metrics."""

from .performance import get_performance_metrics, get_dom_metrics
from .heap import get_allocation_stats, get_heap_object_stats
from .dom import get_all_event_listeners, get_documents_list, get_detached_nodes
from .snapshots import HeapSnapshotCollector, get_heap_snapshot_summary
from .timers import get_active_timers, get_timer_history_analysis
from .network import NetworkTracker, get_xhr_fetch_stats
from .console import ConsoleTracker, get_performance_warnings

__all__ = [
    # Performance & DOM
    "get_performance_metrics",
    "get_dom_metrics",
    # Heap
    "get_allocation_stats",
    "get_heap_object_stats",
    # DOM inspection
    "get_all_event_listeners",
    "get_documents_list",
    "get_detached_nodes",
    # Snapshots
    "HeapSnapshotCollector",
    "get_heap_snapshot_summary",
    # Timers
    "get_active_timers",
    "get_timer_history_analysis",
    # Network
    "NetworkTracker",
    "get_xhr_fetch_stats",
    # Console
    "ConsoleTracker",
    "get_performance_warnings",
]
