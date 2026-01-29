"""DOM size analysis and deep dive."""

from typing import Dict, List


def analyze_dom_size(cdp_session) -> Dict:
    """Analyze DOM size by subtree and element type.

    Returns:
        Dict with DOM size analysis
    """
    analysis = {
        "total_nodes": 0,
        "by_tag": {},
        "largest_subtrees": [],
        "deep_nesting": [],
        "heavy_elements": [],
        "recommendations": []
    }

    try:
        js_code = """
        (() => {
            const analysis = {
                totalNodes: 0,
                byTag: {},
                largestSubtrees: [],
                deepNesting: [],
                heavyElements: []
            };

            // Count all nodes by tag
            const countByTag = () => {
                const walker = document.createTreeWalker(
                    document.documentElement,
                    NodeFilter.SHOW_ELEMENT,
                    null,
                    false
                );

                let node;
                while ((node = walker.nextNode())) {
                    analysis.totalNodes++;
                    const tag = node.tagName.toLowerCase();
                    analysis.byTag[tag] = (analysis.byTag[tag] || 0) + 1;
                }
            };

            // Find largest subtrees
            const findLargestSubtrees = () => {
                const countChildren = (el) => {
                    let count = 1;
                    for (const child of el.children) {
                        count += countChildren(child);
                    }
                    return count;
                };

                const subtrees = [];
                const rootChildren = document.body.children;

                for (const child of rootChildren) {
                    const count = countChildren(child);
                    const id = child.id || null;
                    const className = child.className?.split?.(' ')?.[0] || null;

                    subtrees.push({
                        tag: child.tagName.toLowerCase(),
                        id: id,
                        className: className,
                        nodeCount: count,
                        selector: id ? `#${id}` : (className ? `.${className}` : child.tagName.toLowerCase())
                    });
                }

                return subtrees.sort((a, b) => b.nodeCount - a.nodeCount).slice(0, 10);
            };

            // Find deeply nested elements
            const findDeepNesting = () => {
                const deepElements = [];

                const checkDepth = (el, depth, path) => {
                    if (depth > 20) {
                        deepElements.push({
                            depth: depth,
                            tag: el.tagName.toLowerCase(),
                            path: path.slice(-5).join(' > ')
                        });
                    }

                    for (const child of el.children) {
                        checkDepth(child, depth + 1, [...path, child.tagName.toLowerCase()]);
                    }
                };

                checkDepth(document.documentElement, 0, ['html']);
                return deepElements.slice(0, 10);
            };

            // Find elements with many attributes or inline styles
            const findHeavyElements = () => {
                const heavy = [];
                const walker = document.createTreeWalker(
                    document.documentElement,
                    NodeFilter.SHOW_ELEMENT,
                    null,
                    false
                );

                let node;
                let count = 0;
                while ((node = walker.nextNode()) && count < 1000) {
                    count++;

                    const attrCount = node.attributes.length;
                    const inlineStyleLength = (node.getAttribute('style') || '').length;
                    const dataAttrs = Array.from(node.attributes).filter(a => a.name.startsWith('data-')).length;

                    if (attrCount > 10 || inlineStyleLength > 200 || dataAttrs > 5) {
                        heavy.push({
                            tag: node.tagName.toLowerCase(),
                            id: node.id || null,
                            attributes: attrCount,
                            inlineStyleLength: inlineStyleLength,
                            dataAttributes: dataAttrs
                        });
                    }
                }

                return heavy.sort((a, b) => b.attributes - a.attributes).slice(0, 10);
            };

            countByTag();
            analysis.largestSubtrees = findLargestSubtrees();
            analysis.deepNesting = findDeepNesting();
            analysis.heavyElements = findHeavyElements();

            return analysis;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True,
            "timeout": 10000
        })

        data = result.get("result", {}).get("value", {})

        analysis["total_nodes"] = data.get("totalNodes", 0)
        analysis["by_tag"] = data.get("byTag", {})
        analysis["largest_subtrees"] = data.get("largestSubtrees", [])
        analysis["deep_nesting"] = data.get("deepNesting", [])
        analysis["heavy_elements"] = data.get("heavyElements", [])

        # Generate recommendations
        if analysis["total_nodes"] > 5000:
            analysis["recommendations"].append(
                f"Large DOM ({analysis['total_nodes']} nodes) - consider virtualization"
            )

        if len(analysis["deep_nesting"]) > 0:
            max_depth = max(d["depth"] for d in analysis["deep_nesting"])
            analysis["recommendations"].append(
                f"Deep nesting detected (max {max_depth} levels) - simplify DOM structure"
            )

        # Check for excessive divs
        div_count = analysis["by_tag"].get("div", 0)
        if div_count > analysis["total_nodes"] * 0.5:
            analysis["recommendations"].append(
                f"High div usage ({div_count}/{analysis['total_nodes']}) - consider semantic HTML"
            )

    except Exception as e:
        analysis["error"] = str(e)

    return analysis


def get_dom_memory_estimate(cdp_session) -> Dict:
    """Estimate memory used by DOM elements.

    Returns:
        Dict with memory estimates
    """
    estimate = {
        "estimated_dom_memory_mb": 0,
        "by_category": {},
        "largest_elements": []
    }

    try:
        js_code = """
        (() => {
            const estimate = {
                totalEstimate: 0,
                byCategory: {
                    elements: 0,
                    textNodes: 0,
                    attributes: 0,
                    styles: 0
                },
                largest: []
            };

            // Rough estimates per node type (in bytes)
            const BASE_ELEMENT_SIZE = 200;  // Base HTMLElement overhead
            const TEXT_NODE_SIZE = 50;  // Base text node overhead
            const ATTR_SIZE = 50;  // Per attribute
            const STYLE_CHAR_SIZE = 2;  // Per character in inline styles

            const walker = document.createTreeWalker(
                document.documentElement,
                NodeFilter.SHOW_ALL,
                null,
                false
            );

            const elementSizes = [];
            let node;
            let elementCount = 0;
            let textCount = 0;

            while ((node = walker.nextNode())) {
                if (node.nodeType === Node.ELEMENT_NODE) {
                    elementCount++;
                    let size = BASE_ELEMENT_SIZE;

                    // Add attribute sizes
                    const attrSize = node.attributes.length * ATTR_SIZE;
                    size += attrSize;
                    estimate.byCategory.attributes += attrSize;

                    // Add inline style size
                    const styleAttr = node.getAttribute('style') || '';
                    const styleSize = styleAttr.length * STYLE_CHAR_SIZE;
                    size += styleSize;
                    estimate.byCategory.styles += styleSize;

                    estimate.byCategory.elements += BASE_ELEMENT_SIZE;
                    estimate.totalEstimate += size;

                    if (size > 500) {
                        elementSizes.push({
                            tag: node.tagName.toLowerCase(),
                            id: node.id || null,
                            estimatedBytes: size,
                            attributes: node.attributes.length,
                            styleLength: styleAttr.length
                        });
                    }
                } else if (node.nodeType === Node.TEXT_NODE) {
                    textCount++;
                    const textSize = TEXT_NODE_SIZE + (node.textContent?.length || 0);
                    estimate.byCategory.textNodes += textSize;
                    estimate.totalEstimate += textSize;
                }
            }

            estimate.elementCount = elementCount;
            estimate.textNodeCount = textCount;
            estimate.largest = elementSizes.sort((a, b) => b.estimatedBytes - a.estimatedBytes).slice(0, 10);

            return estimate;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        data = result.get("result", {}).get("value", {})

        estimate["estimated_dom_memory_mb"] = data.get("totalEstimate", 0) / (1024 * 1024)
        estimate["by_category"] = data.get("byCategory", {})
        estimate["largest_elements"] = data.get("largest", [])
        estimate["element_count"] = data.get("elementCount", 0)
        estimate["text_node_count"] = data.get("textNodeCount", 0)

    except Exception as e:
        estimate["error"] = str(e)

    return estimate


def find_dom_bloat_patterns(cdp_session) -> List[Dict]:
    """Find common patterns that cause DOM bloat.

    Returns:
        List of bloat pattern findings
    """
    patterns = []

    try:
        js_code = """
        (() => {
            const findings = [];

            // Pattern 1: Hidden overflow content
            const hiddenElements = document.querySelectorAll('[style*="display: none"], [style*="visibility: hidden"], .hidden, .d-none');
            if (hiddenElements.length > 50) {
                findings.push({
                    pattern: 'hidden_elements',
                    count: hiddenElements.length,
                    message: 'Many hidden elements in DOM - consider removing instead of hiding'
                });
            }

            // Pattern 2: Excessive wrapper divs
            const wrapperCount = document.querySelectorAll('div > div > div > div > div').length;
            if (wrapperCount > 100) {
                findings.push({
                    pattern: 'wrapper_divs',
                    count: wrapperCount,
                    message: 'Excessive nested wrapper divs detected'
                });
            }

            // Pattern 3: Large tables
            const tables = document.querySelectorAll('table');
            for (const table of tables) {
                const rows = table.rows.length;
                const cells = table.querySelectorAll('td, th').length;
                if (rows > 100 || cells > 1000) {
                    findings.push({
                        pattern: 'large_table',
                        rows: rows,
                        cells: cells,
                        message: `Large table (${rows} rows, ${cells} cells) - consider virtualization`
                    });
                }
            }

            // Pattern 4: Inline SVGs
            const svgs = document.querySelectorAll('svg');
            let totalSvgNodes = 0;
            for (const svg of svgs) {
                totalSvgNodes += svg.querySelectorAll('*').length;
            }
            if (totalSvgNodes > 500) {
                findings.push({
                    pattern: 'inline_svg',
                    count: svgs.length,
                    totalNodes: totalSvgNodes,
                    message: 'Many inline SVG elements - consider using sprites or img tags'
                });
            }

            // Pattern 5: Empty elements
            const emptyDivs = Array.from(document.querySelectorAll('div, span'))
                .filter(el => el.children.length === 0 && el.textContent.trim() === '').length;
            if (emptyDivs > 50) {
                findings.push({
                    pattern: 'empty_elements',
                    count: emptyDivs,
                    message: 'Many empty div/span elements - these can be removed'
                });
            }

            return findings;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": js_code,
            "returnByValue": True
        })

        patterns = result.get("result", {}).get("value", [])

    except Exception as e:
        patterns.append({"error": str(e)})

    return patterns
