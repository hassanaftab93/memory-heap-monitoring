"""Performance and DOM metrics collection via CDP."""


def get_performance_metrics(cdp_session) -> dict:
    """Get heap memory metrics via CDP Performance.getMetrics."""
    metrics = cdp_session.send("Performance.getMetrics")
    memory_data = {}
    for metric in metrics.get("metrics", []):
        name = metric["name"]
        value = metric["value"]
        memory_data[name] = value
    return memory_data


def get_dom_metrics(cdp_session) -> dict:
    """Get DOM-related metrics by traversing the document tree."""
    try:
        doc = cdp_session.send("DOM.getDocument", {"depth": -1, "pierce": True})

        def count_nodes(node):
            count = 1
            if "children" in node:
                for child in node["children"]:
                    count += count_nodes(child)
            return count

        node_count = count_nodes(doc.get("root", {}))
        return {"dom_nodes": node_count}
    except Exception:
        return {"dom_nodes": 0}
