"""Network request tracking and correlation with memory."""

from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class NetworkRequest:
    """Represents a network request."""
    request_id: str
    url: str
    method: str
    timestamp: float
    resource_type: str = ""
    response_size: int = 0
    response_time: float = 0
    status: int = 0
    memory_before: float = 0
    memory_after: float = 0
    memory_impact: float = 0


class NetworkTracker:
    """Tracks network requests and correlates with memory usage."""

    def __init__(self):
        self.requests: List[NetworkRequest] = []
        self.pending_requests: Dict[str, NetworkRequest] = {}
        self.total_downloaded: int = 0
        self.request_count: int = 0

    def enable_tracking(self, cdp_session):
        """Enable network tracking via CDP."""
        try:
            cdp_session.send("Network.enable")
        except Exception:
            pass

    def get_network_stats(self, cdp_session) -> Dict:
        """Get current network statistics.

        Returns:
            Dict with network stats and memory correlation
        """
        stats = {
            "total_requests": 0,
            "total_downloaded_bytes": 0,
            "requests_by_type": {},
            "largest_requests": [],
            "recent_requests": [],
            "memory_heavy_requests": [],
        }

        try:
            # Get resource timing data via JavaScript
            js_code = """
            (() => {
                const entries = performance.getEntriesByType('resource');
                const stats = {
                    total: entries.length,
                    totalSize: 0,
                    byType: {},
                    largest: [],
                    recent: []
                };

                entries.forEach(entry => {
                    const size = entry.transferSize || entry.encodedBodySize || 0;
                    stats.totalSize += size;

                    // Group by initiator type
                    const type = entry.initiatorType || 'other';
                    if (!stats.byType[type]) {
                        stats.byType[type] = {count: 0, size: 0};
                    }
                    stats.byType[type].count++;
                    stats.byType[type].size += size;

                    stats.largest.push({
                        url: entry.name.substring(0, 100),
                        size: size,
                        duration: entry.duration,
                        type: type
                    });
                });

                // Sort and limit
                stats.largest.sort((a, b) => b.size - a.size);
                stats.largest = stats.largest.slice(0, 20);

                // Get recent entries
                stats.recent = entries.slice(-10).map(e => ({
                    url: e.name.substring(0, 80),
                    size: e.transferSize || e.encodedBodySize || 0,
                    duration: e.duration,
                    type: e.initiatorType
                }));

                return stats;
            })()
            """

            result = cdp_session.send("Runtime.evaluate", {
                "expression": js_code,
                "returnByValue": True
            })

            data = result.get("result", {}).get("value", {})

            stats["total_requests"] = data.get("total", 0)
            stats["total_downloaded_bytes"] = data.get("totalSize", 0)
            stats["requests_by_type"] = data.get("byType", {})
            stats["largest_requests"] = data.get("largest", [])
            stats["recent_requests"] = data.get("recent", [])

        except Exception as e:
            stats["error"] = str(e)

        return stats

    def correlate_with_memory(
        self,
        network_snapshots: List[Dict],
        memory_snapshots: List[Dict]
    ) -> Dict:
        """Correlate network activity with memory changes.

        Args:
            network_snapshots: List of network stats over time
            memory_snapshots: List of memory metrics over time

        Returns:
            Correlation analysis
        """
        correlation = {
            "high_impact_requests": [],
            "correlation_coefficient": 0,
            "memory_per_request": 0,
            "memory_per_mb_downloaded": 0,
        }

        if len(network_snapshots) < 2 or len(memory_snapshots) < 2:
            return correlation

        try:
            # Calculate memory change per request
            total_requests = network_snapshots[-1].get("total_requests", 0)
            initial_requests = network_snapshots[0].get("total_requests", 0)
            request_delta = total_requests - initial_requests

            total_memory = memory_snapshots[-1].get("JSHeapUsedSize_MB", 0)
            initial_memory = memory_snapshots[0].get("JSHeapUsedSize_MB", 0)
            memory_delta = total_memory - initial_memory

            if request_delta > 0:
                correlation["memory_per_request"] = memory_delta / request_delta

            # Calculate memory per MB downloaded
            total_downloaded = network_snapshots[-1].get("total_downloaded_bytes", 0)
            initial_downloaded = network_snapshots[0].get("total_downloaded_bytes", 0)
            download_delta_mb = (total_downloaded - initial_downloaded) / (1024 * 1024)

            if download_delta_mb > 0:
                correlation["memory_per_mb_downloaded"] = memory_delta / download_delta_mb

            # Find requests that correlate with memory spikes
            # This is a simplified analysis
            for i, net_snap in enumerate(network_snapshots[1:], 1):
                if i < len(memory_snapshots):
                    mem_change = (
                        memory_snapshots[i].get("JSHeapUsedSize_MB", 0) -
                        memory_snapshots[i-1].get("JSHeapUsedSize_MB", 0)
                    )
                    req_change = (
                        net_snap.get("total_requests", 0) -
                        network_snapshots[i-1].get("total_requests", 0)
                    )

                    if mem_change > 1.0 and req_change > 0:  # >1MB memory increase
                        correlation["high_impact_requests"].append({
                            "time_index": i,
                            "memory_increase_mb": mem_change,
                            "requests_made": req_change,
                            "recent": net_snap.get("recent_requests", [])[:3]
                        })

        except Exception as e:
            correlation["error"] = str(e)

        return correlation


def get_xhr_fetch_stats(cdp_session) -> Dict:
    """Get statistics about XHR and Fetch requests."""
    stats = {
        "pending_xhr": 0,
        "pending_fetch": 0,
        "total_xhr_made": 0,
        "total_fetch_made": 0,
    }

    try:
        js_code = """
        (() => {
            const stats = {
                pendingXhr: 0,
                pendingFetch: 0,
                xhrCount: 0,
                fetchCount: 0
            };

            // Check for pending requests in common patterns
            if (window._pendingRequests) {
                stats.pendingXhr = window._pendingRequests.length || 0;
            }

            // Check performance entries for counts
            const entries = performance.getEntriesByType('resource');
            entries.forEach(e => {
                if (e.initiatorType === 'xmlhttprequest') stats.xhrCount++;
                if (e.initiatorType === 'fetch') stats.fetchCount++;
            });

            return stats;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})
        stats["pending_xhr"] = data.get("pendingXhr", 0)
        stats["pending_fetch"] = data.get("pendingFetch", 0)
        stats["total_xhr_made"] = data.get("xhrCount", 0)
        stats["total_fetch_made"] = data.get("fetchCount", 0)

    except Exception:
        pass

    return stats
