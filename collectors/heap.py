"""Heap and memory allocation data collection via CDP."""

from typing import Tuple


def get_allocation_stats(cdp_session) -> dict:
    """Get object allocation statistics using heap sampling."""
    allocation_stats = {
        "by_type": {},
        "total_size": 0,
        "total_count": 0
    }

    try:
        profile = cdp_session.send("HeapProfiler.getSamplingProfile")

        def process_node(node, stats):
            for sample in node.get("callFrame", {}).get("children", []):
                process_node(sample, stats)

            self_size = node.get("selfSize", 0)
            if self_size > 0:
                func_name = node.get("callFrame", {}).get("functionName", "(anonymous)")
                if not func_name:
                    func_name = "(anonymous)"

                stats["total_size"] += self_size
                stats["total_count"] += 1

                if func_name not in stats["by_type"]:
                    stats["by_type"][func_name] = {"size": 0, "count": 0}
                stats["by_type"][func_name]["size"] += self_size
                stats["by_type"][func_name]["count"] += 1

            for child in node.get("children", []):
                process_node(child, stats)

        head = profile.get("profile", {}).get("head", {})
        process_node(head, allocation_stats)

    except Exception:
        pass

    return allocation_stats


def get_heap_object_stats(cdp_session) -> Tuple[dict, dict]:
    """Get counts and details of major object types in the heap.

    Returns:
        Tuple of (object_stats, object_details) where:
        - object_stats: dict mapping type name to count
        - object_details: dict mapping type name to list of object details
    """
    object_stats = {}
    object_details = {}

    type_queries = [
        ("Arrays", "Array.prototype"),
        ("Functions", "Function.prototype"),
        ("Promises", "Promise.prototype"),
        ("Maps", "Map.prototype"),
        ("Sets", "Set.prototype"),
        ("WeakMaps", "WeakMap.prototype"),
        ("RegExps", "RegExp.prototype"),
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
                    # Get count
                    len_result = cdp_session.send("Runtime.callFunctionOn", {
                        "objectId": obj_array_id,
                        "functionDeclaration": "function() { return this.length; }",
                        "returnByValue": True
                    })
                    count = len_result.get("result", {}).get("value", 0)
                    object_stats[type_name] = count

                    # Get details for first N objects
                    details = _get_object_details(cdp_session, obj_array_id, type_name)
                    object_details[type_name] = details

                    cdp_session.send("Runtime.releaseObject", {"objectId": obj_array_id})
                cdp_session.send("Runtime.releaseObject", {"objectId": proto_id})
        except Exception:
            pass

    return object_stats, object_details


def _get_object_details(cdp_session, obj_array_id: str, type_name: str) -> list:
    """Get detailed information for objects of a specific type."""
    details = []

    js_functions = {
        "Functions": """function() {
            return this.slice(0, 100).map(fn => {
                try {
                    const name = fn.name || '(anonymous)';
                    const str = fn.toString().substring(0, 100);
                    const isNative = str.includes('[native code]');
                    return {
                        name: name,
                        preview: isNative ? '[native code]' : str.split('\\n')[0].substring(0, 80),
                        isNative: isNative
                    };
                } catch(e) {
                    return { name: '(error)', preview: '', isNative: false };
                }
            });
        }""",
        "Arrays": """function() {
            return this.slice(0, 100).map(arr => {
                try {
                    return {
                        length: arr.length,
                        preview: JSON.stringify(arr.slice(0, 3)).substring(0, 50) + (arr.length > 3 ? '...' : '')
                    };
                } catch(e) {
                    return { length: arr.length || 0, preview: '(error)' };
                }
            });
        }""",
        "Promises": """function() {
            return this.slice(0, 100).map((p, i) => {
                return { index: i, info: 'Promise #' + i };
            });
        }""",
        "Maps": """function() {
            return this.slice(0, 100).map(m => {
                try {
                    const keys = Array.from(m.keys()).slice(0, 5);
                    return {
                        size: m.size,
                        keys: keys.map(k => String(k).substring(0, 20)).join(', ')
                    };
                } catch(e) {
                    return { size: 0, keys: '(error)' };
                }
            });
        }""",
        "Sets": """function() {
            return this.slice(0, 100).map(s => {
                try {
                    const values = Array.from(s).slice(0, 5);
                    return {
                        size: s.size,
                        preview: values.map(v => String(v).substring(0, 20)).join(', ')
                    };
                } catch(e) {
                    return { size: 0, preview: '(error)' };
                }
            });
        }""",
        "RegExps": """function() {
            return this.slice(0, 100).map(r => {
                try {
                    return {
                        pattern: r.source.substring(0, 50),
                        flags: r.flags
                    };
                } catch(e) {
                    return { pattern: '(error)', flags: '' };
                }
            });
        }""",
    }

    # Default function for generic objects
    default_js = """function() {
        return this.slice(0, 100).map(obj => {
            try {
                return {
                    constructor: obj.constructor ? obj.constructor.name : 'Object',
                    keys: Object.keys(obj).slice(0, 5).join(', ')
                };
            } catch(e) {
                return { constructor: '?', keys: '' };
            }
        });
    }"""

    js_function = js_functions.get(type_name, default_js)

    try:
        details_result = cdp_session.send("Runtime.callFunctionOn", {
            "objectId": obj_array_id,
            "functionDeclaration": js_function,
            "returnByValue": True
        })
        details = details_result.get("result", {}).get("value", [])
    except Exception:
        pass

    return details
