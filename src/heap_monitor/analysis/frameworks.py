"""Framework-specific component tracking (React, Vue, Angular)."""

from typing import Dict, List, Optional


def detect_framework(cdp_session) -> Dict:
    """Detect which frontend framework is being used.

    Returns:
        Dict with framework detection results
    """
    detection = {
        "framework": None,
        "version": None,
        "details": {}
    }

    try:
        js_code = """
        (() => {
            const result = {
                framework: null,
                version: null,
                details: {}
            };

            // Check for React
            if (window.React || window.__REACT_DEVTOOLS_GLOBAL_HOOK__) {
                result.framework = 'React';
                result.version = window.React?.version || 'unknown';

                // Check for React 18+ createRoot
                if (document.querySelector('[data-reactroot]') || document.querySelector('#root')?._reactRootContainer) {
                    result.details.hasRoot = true;
                }

                // Check for React DevTools
                result.details.devToolsInstalled = !!window.__REACT_DEVTOOLS_GLOBAL_HOOK__;
            }

            // Check for Vue
            if (window.Vue || window.__VUE__) {
                result.framework = 'Vue';
                result.version = window.Vue?.version || window.__VUE__?.version || 'unknown';
                result.details.isVue3 = result.version?.startsWith('3');
            }

            // Check for Angular
            if (window.ng || document.querySelector('[ng-version]')) {
                result.framework = 'Angular';
                const ngVersion = document.querySelector('[ng-version]')?.getAttribute('ng-version');
                result.version = ngVersion || 'unknown';
            }

            // Check for Svelte
            if (document.querySelector('[class*="svelte-"]')) {
                result.framework = 'Svelte';
            }

            // Check for jQuery (not a framework but commonly used)
            if (window.jQuery || window.$) {
                result.details.hasJQuery = true;
                result.details.jQueryVersion = window.jQuery?.fn?.jquery || window.$?.fn?.jquery;
            }

            // Check for Next.js
            if (window.__NEXT_DATA__ || document.querySelector('#__next')) {
                result.details.isNextJs = true;
            }

            // Check for Nuxt
            if (window.__NUXT__ || document.querySelector('#__nuxt')) {
                result.details.isNuxt = true;
            }

            return result;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})
        detection["framework"] = data.get("framework")
        detection["version"] = data.get("version")
        detection["details"] = data.get("details", {})

    except Exception as e:
        detection["error"] = str(e)

    return detection


def get_react_component_stats(cdp_session) -> Dict:
    """Get React component statistics if React is detected.

    Returns:
        Dict with React component stats
    """
    stats = {
        "total_components": 0,
        "by_type": {},
        "deeply_nested": [],
        "large_state_components": [],
        "potential_issues": []
    }

    try:
        js_code = """
        (() => {
            const stats = {
                totalComponents: 0,
                byType: {},
                deeplyNested: [],
                potentialIssues: []
            };

            // Try to access React fiber tree
            const findReactRoot = () => {
                const roots = [];
                document.querySelectorAll('[data-reactroot], #root, #app, #__next').forEach(el => {
                    const key = Object.keys(el).find(k => k.startsWith('__reactFiber$') || k.startsWith('__reactInternalInstance$'));
                    if (key) {
                        roots.push({element: el, fiber: el[key]});
                    }
                });
                return roots;
            };

            const roots = findReactRoot();

            if (roots.length === 0) {
                stats.potentialIssues.push('Could not find React fiber tree');
                return stats;
            }

            // Traverse fiber tree
            const traverseFiber = (fiber, depth = 0) => {
                if (!fiber) return;

                stats.totalComponents++;

                // Get component name
                let name = 'Unknown';
                if (fiber.type) {
                    if (typeof fiber.type === 'string') {
                        name = fiber.type;  // HTML element
                    } else if (fiber.type.displayName) {
                        name = fiber.type.displayName;
                    } else if (fiber.type.name) {
                        name = fiber.type.name;
                    }
                }

                stats.byType[name] = (stats.byType[name] || 0) + 1;

                // Check for deep nesting
                if (depth > 30) {
                    stats.deeplyNested.push({
                        name: name,
                        depth: depth
                    });
                }

                // Traverse children
                if (fiber.child) {
                    traverseFiber(fiber.child, depth + 1);
                }

                // Traverse siblings
                if (fiber.sibling) {
                    traverseFiber(fiber.sibling, depth);
                }
            };

            // Only traverse first 5000 to avoid hanging
            let count = 0;
            const limitedTraverse = (fiber, depth = 0) => {
                if (!fiber || count > 5000) return;
                count++;

                let name = 'Unknown';
                if (fiber.type) {
                    if (typeof fiber.type === 'string') {
                        name = fiber.type;
                    } else if (fiber.type.displayName || fiber.type.name) {
                        name = fiber.type.displayName || fiber.type.name;
                    }
                }

                if (name !== 'Unknown' && !name.match(/^[a-z]/)) {  // Custom components start with uppercase
                    stats.byType[name] = (stats.byType[name] || 0) + 1;
                    stats.totalComponents++;
                }

                if (fiber.child) limitedTraverse(fiber.child, depth + 1);
                if (fiber.sibling) limitedTraverse(fiber.sibling, depth);
            };

            for (const root of roots) {
                if (root.fiber) {
                    limitedTraverse(root.fiber);
                }
            }

            return stats;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True,
            "timeout": 10000
        })

        data = result.get("result", {}).get("value", {})

        stats["total_components"] = data.get("totalComponents", 0)
        stats["by_type"] = data.get("byType", {})
        stats["deeply_nested"] = data.get("deeplyNested", [])
        stats["potential_issues"] = data.get("potentialIssues", [])

    except Exception as e:
        stats["error"] = str(e)

    return stats


def get_vue_component_stats(cdp_session) -> Dict:
    """Get Vue component statistics if Vue is detected.

    Returns:
        Dict with Vue component stats
    """
    stats = {
        "total_components": 0,
        "by_name": {},
        "potential_issues": []
    }

    try:
        js_code = """
        (() => {
            const stats = {
                totalComponents: 0,
                byName: {},
                potentialIssues: []
            };

            // Vue 2 detection
            if (window.Vue && window.Vue.version?.startsWith('2')) {
                const checkVue2 = (el) => {
                    if (el.__vue__) {
                        stats.totalComponents++;
                        const name = el.__vue__.$options?.name || el.__vue__.$options?._componentTag || 'Anonymous';
                        stats.byName[name] = (stats.byName[name] || 0) + 1;
                    }
                    for (const child of el.children) {
                        checkVue2(child);
                    }
                };
                checkVue2(document.body);
            }

            // Vue 3 detection
            if (window.__VUE__ || document.querySelector('[data-v-app]')) {
                const checkVue3 = (el) => {
                    const vueKey = Object.keys(el).find(k => k.startsWith('__vueParentComponent'));
                    if (vueKey && el[vueKey]) {
                        stats.totalComponents++;
                        const comp = el[vueKey];
                        const name = comp.type?.name || comp.type?.__name || 'Anonymous';
                        stats.byName[name] = (stats.byName[name] || 0) + 1;
                    }
                    for (const child of el.children) {
                        checkVue3(child);
                    }
                };
                checkVue3(document.body);
            }

            return stats;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})

        stats["total_components"] = data.get("totalComponents", 0)
        stats["by_name"] = data.get("byName", {})
        stats["potential_issues"] = data.get("potentialIssues", [])

    except Exception as e:
        stats["error"] = str(e)

    return stats


def get_framework_memory_analysis(cdp_session, framework: str) -> Dict:
    """Get framework-specific memory analysis.

    Args:
        cdp_session: CDP session
        framework: Detected framework name

    Returns:
        Dict with framework-specific memory analysis
    """
    analysis = {
        "framework": framework,
        "component_count": 0,
        "potential_leaks": [],
        "recommendations": []
    }

    if framework == "React":
        react_stats = get_react_component_stats(cdp_session)
        analysis["component_count"] = react_stats.get("total_components", 0)
        analysis["by_component"] = react_stats.get("by_type", {})

        # Check for common React memory issues
        if analysis["component_count"] > 1000:
            analysis["potential_leaks"].append(
                "High component count - check for unnecessary re-renders"
            )
            analysis["recommendations"].append(
                "Use React.memo() or useMemo() to prevent unnecessary re-renders"
            )

    elif framework == "Vue":
        vue_stats = get_vue_component_stats(cdp_session)
        analysis["component_count"] = vue_stats.get("total_components", 0)
        analysis["by_component"] = vue_stats.get("by_name", {})

        if analysis["component_count"] > 500:
            analysis["recommendations"].append(
                "Consider using v-if instead of v-show for rarely shown components"
            )

    elif framework == "Angular":
        # Angular-specific checks
        analysis["recommendations"].append(
            "Ensure all subscriptions are unsubscribed in ngOnDestroy"
        )

    return analysis


def track_component_changes(
    current_stats: Dict,
    previous_stats: Dict
) -> Dict:
    """Track changes in component counts over time.

    Args:
        current_stats: Current component statistics
        previous_stats: Previous component statistics

    Returns:
        Dict with component change analysis
    """
    changes = {
        "total_change": 0,
        "by_component": {},
        "growing_components": [],
        "removed_components": []
    }

    if not previous_stats or not current_stats:
        return changes

    prev_count = previous_stats.get("total_components", 0)
    curr_count = current_stats.get("total_components", 0)
    changes["total_change"] = curr_count - prev_count

    prev_by_type = previous_stats.get("by_type", {}) or previous_stats.get("by_name", {})
    curr_by_type = current_stats.get("by_type", {}) or current_stats.get("by_name", {})

    all_components = set(prev_by_type.keys()) | set(curr_by_type.keys())

    for comp in all_components:
        prev = prev_by_type.get(comp, 0)
        curr = curr_by_type.get(comp, 0)
        change = curr - prev

        if change != 0:
            changes["by_component"][comp] = {
                "before": prev,
                "after": curr,
                "change": change
            }

            if change > 0:
                changes["growing_components"].append({
                    "name": comp,
                    "change": change
                })
            elif prev > 0 and curr == 0:
                changes["removed_components"].append(comp)

    changes["growing_components"].sort(key=lambda x: -x["change"])

    return changes
