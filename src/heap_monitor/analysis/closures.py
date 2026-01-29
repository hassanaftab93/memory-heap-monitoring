"""Closure leak detection and analysis."""

from typing import Dict, List


def detect_closure_leaks(cdp_session) -> Dict:
    """Detect potential memory leaks from closures.

    Returns:
        Dict with closure leak analysis
    """
    closure_info = {
        "total_functions": 0,
        "potential_leaks": [],
        "event_handler_closures": [],
        "timer_closures": [],
        "large_scope_closures": [],
    }

    try:
        js_code = """
        (() => {
            const closureInfo = {
                eventHandlers: [],
                suspiciousPatterns: [],
                functionCount: 0
            };

            // Check for event handlers that might capture large scopes
            const checkElement = (el, path) => {
                // Check for onclick, onload, etc attributes
                const handlers = [];
                const eventProps = Object.keys(el).filter(k => k.startsWith('on'));

                for (const prop of eventProps) {
                    if (typeof el[prop] === 'function') {
                        const fnStr = el[prop].toString().substring(0, 200);
                        handlers.push({
                            event: prop,
                            element: path,
                            preview: fnStr.split('\\n')[0]
                        });
                    }
                }

                return handlers;
            };

            // Check global scope for functions with large closures
            const checkGlobalFunctions = () => {
                const suspicious = [];

                for (const key of Object.keys(window)) {
                    try {
                        const val = window[key];
                        if (typeof val === 'function' && !val.toString().includes('[native code]')) {
                            closureInfo.functionCount++;

                            const fnStr = val.toString();
                            const fnLen = fnStr.length;

                            // Check for patterns that often cause leaks
                            const patterns = {
                                capturesThis: fnStr.includes('this.') && fnStr.includes('=>'),
                                capturesDom: /document\.|getElementById|querySelector/.test(fnStr),
                                capturesLargeData: fnLen > 5000,
                                hasNestedFunctions: (fnStr.match(/function/g) || []).length > 2
                            };

                            if (patterns.capturesDom || patterns.capturesLargeData || patterns.hasNestedFunctions) {
                                suspicious.push({
                                    name: key,
                                    size: fnLen,
                                    patterns: patterns,
                                    preview: fnStr.substring(0, 150)
                                });
                            }
                        }
                    } catch(e) {}
                }

                return suspicious.sort((a, b) => b.size - a.size).slice(0, 15);
            };

            // Check document body handlers
            const docHandlers = checkElement(document.body, 'document.body');
            const docElementHandlers = checkElement(document.documentElement, 'document.documentElement');

            closureInfo.eventHandlers = [...docHandlers, ...docElementHandlers];
            closureInfo.suspiciousPatterns = checkGlobalFunctions();

            return closureInfo;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})

        closure_info["total_functions"] = data.get("functionCount", 0)
        closure_info["event_handler_closures"] = data.get("eventHandlers", [])
        closure_info["large_scope_closures"] = data.get("suspiciousPatterns", [])

        # Analyze for potential leaks
        for fn in closure_info["large_scope_closures"]:
            patterns = fn.get("patterns", {})
            reasons = []

            if patterns.get("capturesDom"):
                reasons.append("Captures DOM references")
            if patterns.get("capturesLargeData"):
                reasons.append("Large function body (may capture large scope)")
            if patterns.get("hasNestedFunctions"):
                reasons.append("Contains nested functions")
            if patterns.get("capturesThis"):
                reasons.append("Arrow function captures 'this'")

            if reasons:
                closure_info["potential_leaks"].append({
                    "function": fn.get("name"),
                    "reasons": reasons,
                    "severity": "high" if len(reasons) > 2 else "medium"
                })

    except Exception as e:
        closure_info["error"] = str(e)

    return closure_info


def analyze_closure_scope(cdp_session, function_object_id: str) -> Dict:
    """Analyze the scope captured by a closure.

    Args:
        cdp_session: CDP session
        function_object_id: Object ID of the function

    Returns:
        Dict with scope analysis
    """
    scope_info = {
        "scope_chain": [],
        "captured_variables": [],
        "total_captured_size": 0
    }

    try:
        # Get function's internal properties including scopes
        result = cdp_session.send("Runtime.getProperties", {
            "objectId": function_object_id,
            "ownProperties": False,
            "accessorPropertiesOnly": False,
            "generatePreview": True
        })

        for prop in result.get("internalProperties", []):
            if prop.get("name") == "[[Scopes]]":
                scopes_id = prop.get("value", {}).get("objectId")
                if scopes_id:
                    # Get scope entries
                    scopes = cdp_session.send("Runtime.getProperties", {
                        "objectId": scopes_id
                    })
                    for scope in scopes.get("result", []):
                        scope_info["scope_chain"].append({
                            "type": scope.get("value", {}).get("className", "unknown"),
                            "description": scope.get("value", {}).get("description", "")
                        })

    except Exception as e:
        scope_info["error"] = str(e)

    return scope_info


def find_leaked_closures(cdp_session) -> List[Dict]:
    """Find closures that are likely causing memory leaks.

    Returns:
        List of leaked closure info
    """
    leaks = []

    try:
        js_code = """
        (() => {
            const leaks = [];

            // Pattern 1: Event listeners storing references to removed elements
            // Pattern 2: Callbacks in setTimeout/setInterval capturing large scopes
            // Pattern 3: Promise callbacks that never resolve

            // Check for cached/memoized functions with stale data
            const checkMemoization = () => {
                const cachePatterns = ['cache', 'memo', 'stored', 'saved'];
                const results = [];

                for (const key of Object.keys(window)) {
                    try {
                        const keyLower = key.toLowerCase();
                        const val = window[key];

                        for (const pattern of cachePatterns) {
                            if (keyLower.includes(pattern)) {
                                if (val instanceof Map || val instanceof WeakMap) {
                                    results.push({
                                        name: key,
                                        type: val.constructor.name,
                                        size: val.size || 'unknown'
                                    });
                                } else if (typeof val === 'object' && val !== null) {
                                    const size = Object.keys(val).length;
                                    if (size > 50) {
                                        results.push({
                                            name: key,
                                            type: 'object',
                                            size: size
                                        });
                                    }
                                }
                                break;
                            }
                        }
                    } catch(e) {}
                }

                return results;
            };

            // Check for subscription-like patterns
            const checkSubscriptions = () => {
                const subPatterns = ['subscriber', 'listener', 'observer', 'callback', 'handler'];
                const results = [];

                for (const key of Object.keys(window)) {
                    try {
                        const keyLower = key.toLowerCase();
                        const val = window[key];

                        for (const pattern of subPatterns) {
                            if (keyLower.includes(pattern)) {
                                if (Array.isArray(val) && val.length > 10) {
                                    results.push({
                                        name: key,
                                        type: 'subscription_array',
                                        count: val.length,
                                        risk: val.length > 100 ? 'high' : 'medium'
                                    });
                                } else if (val instanceof Set && val.size > 10) {
                                    results.push({
                                        name: key,
                                        type: 'subscription_set',
                                        count: val.size,
                                        risk: val.size > 100 ? 'high' : 'medium'
                                    });
                                }
                                break;
                            }
                        }
                    } catch(e) {}
                }

                return results;
            };

            return {
                memoizationLeaks: checkMemoization(),
                subscriptionLeaks: checkSubscriptions()
            };
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})

        for memo in data.get("memoizationLeaks", []):
            leaks.append({
                "type": "memoization_cache",
                "variable": memo.get("name"),
                "size": memo.get("size"),
                "risk": "medium",
                "suggestion": "Check if cache has a size limit or cleanup mechanism"
            })

        for sub in data.get("subscriptionLeaks", []):
            leaks.append({
                "type": "subscription_accumulation",
                "variable": sub.get("name"),
                "count": sub.get("count"),
                "risk": sub.get("risk"),
                "suggestion": "Ensure subscriptions are properly unsubscribed"
            })

    except Exception as e:
        leaks.append({"error": str(e)})

    return leaks
