"""DOM-related data collection via CDP (event listeners, documents, detached nodes)."""

from typing import List


def get_all_event_listeners(cdp_session) -> List[dict]:
    """Get ALL event listeners from the page using TreeWalker."""
    listeners_list = []
    try:
        # Use JavaScript to traverse ALL elements and collect info
        all_elements_js = """
        (() => {
            const results = [];
            const walker = document.createTreeWalker(
                document.documentElement,
                NodeFilter.SHOW_ELEMENT,
                null,
                false
            );

            let node;
            let index = 0;
            while ((node = walker.nextNode()) && index < 200) {
                let path = node.tagName.toLowerCase();
                if (node.id) path += '#' + node.id;
                else if (node.className && typeof node.className === 'string') {
                    path += '.' + node.className.split(' ')[0];
                }

                results.push({
                    index: index,
                    tag: node.tagName.toLowerCase(),
                    id: node.id || '',
                    className: (typeof node.className === 'string') ? node.className : '',
                    path: path
                });
                index++;
            }
            return results;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": all_elements_js,
            "returnByValue": True
        })

        all_elements = result.get("result", {}).get("value", [])

        # Get listeners for document, window, body first
        global_targets = [
            ("window", "window"),
            ("document", "document"),
            ("document.body", "document.body"),
            ("document.documentElement", "document.documentElement"),
        ]

        for name, expr in global_targets:
            listeners_list.extend(_get_listeners_for_target(cdp_session, name, expr))

        # Now check each DOM element
        for elem_info in all_elements:
            listeners_list.extend(_get_listeners_for_element(cdp_session, elem_info))

    except Exception:
        pass

    return listeners_list


def _get_listeners_for_target(cdp_session, name: str, expr: str) -> List[dict]:
    """Get event listeners for a specific target (window, document, etc.)."""
    listeners = []
    try:
        resolve_result = cdp_session.send("Runtime.evaluate", {
            "expression": expr,
            "returnByValue": False
        })
        object_id = resolve_result.get("result", {}).get("objectId")
        if object_id:
            result = cdp_session.send("DOMDebugger.getEventListeners", {
                "objectId": object_id
            })
            for listener in result.get("listeners", []):
                script_info = ""
                if listener.get("scriptId"):
                    script_info = f" (script:{listener.get('scriptId')}:{listener.get('lineNumber', '?')})"
                listeners.append({
                    "element": name,
                    "event": listener.get("type", "unknown"),
                    "useCapture": "Yes" if listener.get("useCapture", False) else "No",
                    "passive": "Yes" if listener.get("passive", False) else "No",
                    "once": "Yes" if listener.get("once", False) else "No",
                    "location": script_info.strip()
                })
            cdp_session.send("Runtime.releaseObject", {"objectId": object_id})
    except Exception:
        pass
    return listeners


def _get_listeners_for_element(cdp_session, elem_info: dict) -> List[dict]:
    """Get event listeners for a specific DOM element."""
    listeners = []
    try:
        get_elem_js = f"""
        (() => {{
            const walker = document.createTreeWalker(
                document.documentElement,
                NodeFilter.SHOW_ELEMENT,
                null,
                false
            );
            let node;
            let i = 0;
            while ((node = walker.nextNode())) {{
                if (i === {elem_info['index']}) return node;
                i++;
            }}
            return null;
        }})()
        """

        resolve_result = cdp_session.send("Runtime.evaluate", {
            "expression": get_elem_js,
            "returnByValue": False
        })

        object_id = resolve_result.get("result", {}).get("objectId")
        if object_id:
            result = cdp_session.send("DOMDebugger.getEventListeners", {
                "objectId": object_id
            })

            for listener in result.get("listeners", []):
                elem_name = f"<{elem_info.get('tag', '?')}>"
                if elem_info.get('id'):
                    elem_name += f"#{elem_info['id']}"
                elif elem_info.get('className'):
                    elem_name += f".{elem_info['className'].split()[0]}"

                script_info = ""
                if listener.get("scriptId"):
                    script_info = f"script:{listener.get('scriptId')}:{listener.get('lineNumber', '?')}"

                listeners.append({
                    "element": elem_name,
                    "event": listener.get("type", "unknown"),
                    "useCapture": "Yes" if listener.get("useCapture", False) else "No",
                    "passive": "Yes" if listener.get("passive", False) else "No",
                    "once": "Yes" if listener.get("once", False) else "No",
                    "location": script_info
                })

            cdp_session.send("Runtime.releaseObject", {"objectId": object_id})
    except Exception:
        pass
    return listeners


def get_documents_list(cdp_session) -> List[dict]:
    """Get list of all documents including iframes."""
    documents_list = []
    try:
        frame_tree = cdp_session.send("Page.getFrameTree")

        def process_frame(frame_info, depth=0):
            frame = frame_info.get("frame", {})
            documents_list.append({
                "type": "Main Frame" if depth == 0 else "Iframe",
                "url": frame.get("url", "about:blank"),
                "id": frame.get("id", ""),
                "name": frame.get("name", "") or "(unnamed)",
                "securityOrigin": frame.get("securityOrigin", ""),
                "depth": depth
            })
            for child in frame_info.get("childFrames", []):
                process_frame(child, depth + 1)

        process_frame(frame_tree.get("frameTree", {}))
    except Exception:
        pass

    return documents_list


def get_detached_nodes(cdp_session) -> dict:
    """Detect detached DOM nodes (potential memory leaks)."""
    detached_info = {
        "count": 0,
        "details": []
    }

    try:
        detect_detached_js = """
        (() => {
            const detached = [];

            const globalKeys = Object.keys(window).filter(k => {
                try {
                    const val = window[k];
                    return val instanceof HTMLElement || val instanceof Node;
                } catch(e) {
                    return false;
                }
            });

            for (const key of globalKeys.slice(0, 20)) {
                try {
                    const el = window[key];
                    if (el instanceof HTMLElement && !document.contains(el)) {
                        detached.push({
                            variable: key,
                            tag: el.tagName.toLowerCase(),
                            id: el.id || '',
                            innerHTML: el.innerHTML.substring(0, 50)
                        });
                    }
                } catch(e) {}
            }

            return detached;
        })()
        """

        result = cdp_session.send("Runtime.evaluate", {
            "expression": detect_detached_js,
            "returnByValue": True
        })

        detached_list = result.get("result", {}).get("value", [])
        detached_info["count"] = len(detached_list)
        detached_info["details"] = detached_list

    except Exception:
        pass

    return detached_info
