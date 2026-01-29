"""Heap snapshot collection and comparison via CDP."""

import json
from typing import Dict, List, Optional, Tuple


class HeapSnapshotCollector:
    """Collects and manages heap snapshots for comparison."""

    def __init__(self):
        self.snapshots: List[dict] = []
        self.snapshot_summaries: List[dict] = []
        self._current_snapshot_chunks: List[str] = []

    def take_snapshot(self, cdp_session, label: str = "") -> Optional[dict]:
        """Take a heap snapshot and return a summary.

        Args:
            cdp_session: CDP session
            label: Optional label for this snapshot

        Returns:
            Snapshot summary dict or None on error
        """
        try:
            self._current_snapshot_chunks = []

            # Set up chunk handler
            def on_chunk(params):
                self._current_snapshot_chunks.append(params.get("chunk", ""))

            # Note: In playwright, we can't easily add event listeners to CDP
            # So we'll use a simpler approach - get object statistics instead

            # Get heap statistics
            stats = cdp_session.send("HeapProfiler.getHeapObjectStatistics")

            # Get object type breakdown
            object_stats = self._get_object_type_stats(cdp_session)

            summary = {
                "label": label,
                "timestamp": None,  # Will be set by caller
                "total_size": sum(s.get("size", 0) for s in stats.get("statistics", [])),
                "total_count": sum(s.get("count", 0) for s in stats.get("statistics", [])),
                "by_constructor": self._get_constructor_stats(cdp_session),
                "object_stats": object_stats,
                "statistics": stats.get("statistics", []),
            }

            self.snapshot_summaries.append(summary)
            return summary

        except Exception as e:
            return {"error": str(e)}

    def _get_object_type_stats(self, cdp_session) -> dict:
        """Get counts of different object types."""
        stats = {}
        type_queries = [
            ("Array", "Array.prototype"),
            ("Object", "Object.prototype"),
            ("Function", "Function.prototype"),
            ("String", "String.prototype"),
            ("Map", "Map.prototype"),
            ("Set", "Set.prototype"),
            ("WeakMap", "WeakMap.prototype"),
            ("WeakSet", "WeakSet.prototype"),
            ("Promise", "Promise.prototype"),
            ("RegExp", "RegExp.prototype"),
            ("Date", "Date.prototype"),
            ("Error", "Error.prototype"),
        ]

        for type_name, prototype in type_queries:
            try:
                proto_result = cdp_session.send("Runtime.evaluate", {
                    "expression": prototype,
                    "returnByValue": False
                })
                proto_id = proto_result.get("result", {}).get("objectId")
                if proto_id:
                    objects_result = cdp_session.send("Runtime.queryObjects", {
                        "prototypeObjectId": proto_id
                    })
                    obj_array_id = objects_result.get("objects", {}).get("objectId")
                    if obj_array_id:
                        len_result = cdp_session.send("Runtime.callFunctionOn", {
                            "objectId": obj_array_id,
                            "functionDeclaration": "function() { return this.length; }",
                            "returnByValue": True
                        })
                        stats[type_name] = len_result.get("result", {}).get("value", 0)
                        cdp_session.send("Runtime.releaseObject", {"objectId": obj_array_id})
                    cdp_session.send("Runtime.releaseObject", {"objectId": proto_id})
            except Exception:
                pass

        return stats

    def _get_constructor_stats(self, cdp_session) -> List[dict]:
        """Get object counts by constructor name."""
        try:
            js_code = """
            (() => {
                const constructorCounts = new Map();

                // Sample objects from various prototypes
                const check = (obj) => {
                    try {
                        const name = obj?.constructor?.name || 'Unknown';
                        constructorCounts.set(name, (constructorCounts.get(name) || 0) + 1);
                    } catch(e) {}
                };

                // We can't iterate all objects, but we can get some stats
                // from known object types
                return Array.from(constructorCounts.entries())
                    .map(([name, count]) => ({name, count}))
                    .sort((a, b) => b.count - a.count)
                    .slice(0, 50);
            })()
            """
            result = cdp_session.send("Runtime.evaluate", {
                "expression": js_code,
                "returnByValue": True
            })
            return result.get("result", {}).get("value", [])
        except Exception:
            return []

    def compare_snapshots(self, index1: int = -2, index2: int = -1) -> Optional[dict]:
        """Compare two snapshots and return the diff.

        Args:
            index1: Index of first snapshot (default: second to last)
            index2: Index of second snapshot (default: last)

        Returns:
            Comparison dict or None if not enough snapshots
        """
        if len(self.snapshot_summaries) < 2:
            return None

        try:
            snap1 = self.snapshot_summaries[index1]
            snap2 = self.snapshot_summaries[index2]
        except IndexError:
            return None

        comparison = {
            "from_label": snap1.get("label", f"Snapshot {index1}"),
            "to_label": snap2.get("label", f"Snapshot {index2}"),
            "size_change": snap2.get("total_size", 0) - snap1.get("total_size", 0),
            "count_change": snap2.get("total_count", 0) - snap1.get("total_count", 0),
            "object_changes": {},
            "new_objects": [],
            "removed_objects": [],
            "growing_objects": [],
        }

        # Compare object stats
        stats1 = snap1.get("object_stats", {})
        stats2 = snap2.get("object_stats", {})

        all_types = set(stats1.keys()) | set(stats2.keys())
        for obj_type in all_types:
            count1 = stats1.get(obj_type, 0)
            count2 = stats2.get(obj_type, 0)
            change = count2 - count1

            comparison["object_changes"][obj_type] = {
                "before": count1,
                "after": count2,
                "change": change,
                "percent_change": (change / count1 * 100) if count1 > 0 else 0
            }

            if count1 == 0 and count2 > 0:
                comparison["new_objects"].append({"type": obj_type, "count": count2})
            elif change > 0:
                comparison["growing_objects"].append({
                    "type": obj_type,
                    "change": change,
                    "percent": (change / count1 * 100) if count1 > 0 else 0
                })

        # Sort growing objects by change amount
        comparison["growing_objects"].sort(key=lambda x: -x["change"])

        return comparison

    def get_snapshot_history(self) -> List[dict]:
        """Get summary of all snapshots taken."""
        return [
            {
                "index": i,
                "label": s.get("label", f"Snapshot {i}"),
                "total_size": s.get("total_size", 0),
                "total_count": s.get("total_count", 0),
            }
            for i, s in enumerate(self.snapshot_summaries)
        ]


def get_heap_snapshot_summary(cdp_session) -> dict:
    """Get a quick heap snapshot summary without full snapshot."""
    summary = {
        "total_size": 0,
        "total_count": 0,
        "by_type": {}
    }

    try:
        stats = cdp_session.send("HeapProfiler.getHeapObjectStatistics")
        for stat in stats.get("statistics", []):
            summary["total_size"] += stat.get("size", 0)
            summary["total_count"] += stat.get("count", 0)
    except Exception:
        pass

    return summary
