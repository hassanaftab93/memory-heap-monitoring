"""Retainer chain analysis - find what's keeping objects alive."""

from typing import Dict, List, Optional


def get_retainer_info(cdp_session) -> Dict:
    """Get information about what's retaining objects in memory.

    This uses heuristics since full retainer analysis requires heap snapshots.

    Returns:
        Dict with retainer analysis
    """
    retainer_info = {
        "global_retainers": [],
        "dom_retainers": [],
        "closure_retainers": [],
        "event_retainers": [],
        "potential_leak_chains": [],
    }

    try:
        # Check global variables holding large objects
        js_code = """
        (() => {
            const retainers = {
                globalVars: [],
                domRefs: [],
                closures: [],
                events: []
            };

            // Check global variables for large objects
            for (const key of Object.keys(window)) {
                try {
                    const val = window[key];
                    if (val === null || val === undefined) continue;

                    // Skip built-in properties
                    if (key.startsWith('webkit') || key.startsWith('on')) continue;

                    let size = 0;
                    let type = typeof val;

                    if (Array.isArray(val)) {
                        size = val.length;
                        type = 'Array';
                    } else if (val instanceof Map) {
                        size = val.size;
                        type = 'Map';
                    } else if (val instanceof Set) {
                        size = val.size;
                        type = 'Set';
                    } else if (typeof val === 'object') {
                        size = Object.keys(val).length;
                        type = val.constructor?.name || 'Object';
                    }

                    if (size > 100 || (type === 'Object' && size > 20)) {
                        retainers.globalVars.push({
                            name: key,
                            type: type,
                            size: size,
                            retainedBy: 'window'
                        });
                    }

                    // Check for DOM element references
                    if (val instanceof HTMLElement) {
                        const inDoc = document.contains(val);
                        retainers.domRefs.push({
                            name: key,
                            tag: val.tagName,
                            inDocument: inDoc,
                            isDetached: !inDoc
                        });
                    }

                    // Check for arrays of DOM elements
                    if (Array.isArray(val) && val.length > 0 && val[0] instanceof HTMLElement) {
                        const detachedCount = val.filter(el => !document.contains(el)).length;
                        if (detachedCount > 0) {
                            retainers.domRefs.push({
                                name: key,
                                type: 'Array<HTMLElement>',
                                totalElements: val.length,
                                detachedElements: detachedCount,
                                isLeak: detachedCount > 0
                            });
                        }
                    }
                } catch(e) {}
            }

            // Sort by size
            retainers.globalVars.sort((a, b) => b.size - a.size);
            retainers.globalVars = retainers.globalVars.slice(0, 20);

            return retainers;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})

        retainer_info["global_retainers"] = data.get("globalVars", [])
        retainer_info["dom_retainers"] = data.get("domRefs", [])

        # Identify potential leak chains
        for dom_ref in retainer_info["dom_retainers"]:
            if dom_ref.get("isDetached") or dom_ref.get("isLeak"):
                retainer_info["potential_leak_chains"].append({
                    "chain": f"window.{dom_ref['name']} → detached DOM",
                    "type": "detached_dom",
                    "severity": "high" if dom_ref.get("detachedElements", 1) > 10 else "medium"
                })

    except Exception as e:
        retainer_info["error"] = str(e)

    return retainer_info


def analyze_retainer_chain(cdp_session, object_id: str) -> List[Dict]:
    """Analyze the retainer chain for a specific object.

    Args:
        cdp_session: CDP session
        object_id: Object ID to analyze

    Returns:
        List of retainer chain entries
    """
    chain = []

    try:
        # Get properties of the object
        props = cdp_session.send("Runtime.getProperties", {
            "objectId": object_id,
            "ownProperties": True
        })

        for prop in props.get("result", []):
            if prop.get("value", {}).get("type") == "object":
                chain.append({
                    "name": prop.get("name"),
                    "type": prop.get("value", {}).get("className", "unknown"),
                    "subtype": prop.get("value", {}).get("subtype", "")
                })

    except Exception as e:
        chain.append({"error": str(e)})

    return chain


def find_detached_dom_retainers(cdp_session) -> List[Dict]:
    """Find what's retaining detached DOM nodes.

    Returns:
        List of detached DOM retainer info
    """
    retainers = []

    try:
        js_code = """
        (() => {
            const detachedRetainers = [];

            // Check all global variables for detached DOM references
            for (const key of Object.keys(window)) {
                try {
                    const val = window[key];

                    // Direct element reference
                    if (val instanceof HTMLElement && !document.contains(val)) {
                        detachedRetainers.push({
                            variable: key,
                            type: 'direct',
                            tag: val.tagName.toLowerCase(),
                            id: val.id || null,
                            className: val.className || null,
                            childCount: val.childElementCount,
                            chain: `window.${key}`
                        });
                    }

                    // Array of elements
                    if (Array.isArray(val)) {
                        const detached = val.filter(v => v instanceof HTMLElement && !document.contains(v));
                        if (detached.length > 0) {
                            detachedRetainers.push({
                                variable: key,
                                type: 'array',
                                count: detached.length,
                                totalInArray: val.length,
                                sampleTags: detached.slice(0, 3).map(e => e.tagName.toLowerCase()),
                                chain: `window.${key}[]`
                            });
                        }
                    }

                    // Object with element properties
                    if (val && typeof val === 'object' && !Array.isArray(val) && !(val instanceof HTMLElement)) {
                        for (const propKey of Object.keys(val).slice(0, 50)) {
                            try {
                                const propVal = val[propKey];
                                if (propVal instanceof HTMLElement && !document.contains(propVal)) {
                                    detachedRetainers.push({
                                        variable: key,
                                        property: propKey,
                                        type: 'object_property',
                                        tag: propVal.tagName.toLowerCase(),
                                        chain: `window.${key}.${propKey}`
                                    });
                                }
                            } catch(e) {}
                        }
                    }
                } catch(e) {}
            }

            return detachedRetainers;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        retainers = result.get("result", {}).get("value", [])

    except Exception as e:
        retainers.append({"error": str(e)})

    return retainers
