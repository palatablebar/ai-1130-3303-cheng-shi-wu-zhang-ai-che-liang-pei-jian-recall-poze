from .contracts import ExchangeCatalog
from collections import defaultdict, deque


def calculate(request: ExchangeCatalog) -> dict:
    edges = request.edges
    blocked_certificates = request.blocked_certificates
    lift_constraints = request.lift_constraints
    spare_catalog = request.spare_catalog
    graph = defaultdict(set)
    blocked = set(blocked_certificates)
    for edge in edges:
        if edge["certificate"] and edge["certificate"] not in blocked:
            graph[edge["from"]].add((edge["to"], edge["certificate"]))
    origin = lift_constraints["model"]
    paths = {origin: []}
    queue = deque([origin])
    while queue:
        parent = queue.popleft()
        path = paths[parent]
        if len(path) == 3:
            continue
        for child, cert in sorted(graph[parent]):
            if child in paths:
                continue
            paths[child] = path + [cert]
            queue.append(child)
    substitutes = [
        {
            "sku": spare["sku"],
            "certificates": paths[spare["model"]],
            "distance": len(paths[spare["model"]]),
        }
        for spare in spare_catalog
        if spare["model"] in paths and spare["model"] != origin
    ]
    return {
        "exchange_hits": sorted(substitutes, key=lambda entry: (entry["distance"], entry["sku"]))
    }


def review(request: ExchangeCatalog, output: dict) -> dict:
    if not (
        all(
            set(row["certificates"]).isdisjoint(request.blocked_certificates)
            for row in output["exchange_hits"]
        )
    ):
        raise ValueError("exchange_catalog" + " 结果无法与业务输入对账")
    result = {
        "certified_substitutes": len(output["exchange_hits"]),
        "longest_homologation_chain": max(
            (row["distance"] for row in output["exchange_hits"]), default=0
        ),
        "blocked_certificate_count": len(set(request.blocked_certificates)),
    }
    return result
