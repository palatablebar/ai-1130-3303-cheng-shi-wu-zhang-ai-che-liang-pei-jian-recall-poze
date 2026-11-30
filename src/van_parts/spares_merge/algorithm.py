from .contracts import SparesMerge
from collections import defaultdict
from .dispatch import handoff


def calculate(request: SparesMerge) -> dict:
    plate_hits = request.plate_hits
    exchange_hits = request.exchange_hits
    available_spares = request.available_spares
    sku_rejections = request.sku_rejections
    limit = request.limit
    if limit < 1:
        raise ValueError("positive limit required")
    scores = defaultdict(float)
    evidence = defaultdict(list)
    for channel, hits in [("plate", plate_hits), ("certificate", exchange_hits)]:
        seen = set()
        for index, hit in enumerate(hits, 1):
            sku = hit["sku"]
            if sku not in available_spares or sku in seen:
                continue
            seen.add(sku)
            scores[sku] += 1 / (12 + index)
            evidence[sku].append({"lane": channel, "rank": index})
    ordered = sorted(scores, key=lambda sku: (-scores[sku], -available_spares[sku], sku))
    replenishment = []
    for sku in ordered[:limit]:
        replenishment.append(
            {
                "sku": sku,
                "rrf": round(scores[sku], 7),
                "free": available_spares[sku],
                "channels": evidence[sku],
            }
        )
    outcome = {
        "decision": "SEND_REPLENISHMENT" if replenishment else "ESCALATE_NO_COMPATIBLE_PART",
        "spares": replenishment,
        "rejections": sku_rejections,
    }
    outcome["handoff"] = handoff(request, outcome)
    return outcome


def review(request: SparesMerge, output: dict) -> dict:
    if not (
        len(output["spares"]) <= request.limit
        and all(row["sku"] in request.available_spares for row in output["spares"])
    ):
        raise ValueError("spares_merge" + " 结果无法与业务输入对账")
    result = {
        "ranked_replenishments": len(output["spares"]),
        "supplied_through_both_channels": sum(
            len(row["channels"]) == 2 for row in output["spares"]
        ),
        "dispatchable_units": sum(row["free"] for row in output["spares"]),
    }
    return result
