from .contracts import StockEligibility


def calculate(request: StockEligibility) -> dict:
    plate_hits = request.plate_hits
    exchange_hits = request.exchange_hits
    lift_constraints = request.lift_constraints
    spare_catalog = request.spare_catalog
    candidates = {hit["sku"] for hit in plate_hits + exchange_hits}
    stock = {}
    for item in spare_catalog:
        if item["sku"] in stock:
            raise ValueError("duplicate sku")
        stock[item["sku"]] = item
    available = {}
    rejections = {}
    for sku in sorted(candidates):
        item = stock[sku]
        reasons = []
        free = item["stock"] - item["reserved"]
        if free <= 0:
            reasons.append("NO_FREE_STOCK")
        if not lift_constraints["gap_min"] <= item["gap"] <= lift_constraints["gap_max"]:
            reasons.append("WRONG_HOLE_SPACING")
        if item["load"] < lift_constraints["load_min"]:
            reasons.append("LOW_LOAD_LIMIT")
        if reasons:
            rejections[sku] = reasons
        else:
            available[sku] = free
    return {"available_spares": available, "sku_rejections": rejections}


def review(request: StockEligibility, output: dict) -> dict:
    if not (
        len({row["sku"] for row in request.plate_hits + request.exchange_hits})
        == len(output["available_spares"]) + len(output["sku_rejections"])
    ):
        raise ValueError("stock_eligibility" + " 结果无法与业务输入对账")
    result = {
        "spares_with_stock": len(output["available_spares"]),
        "nonconforming_parts": len(output["sku_rejections"]),
        "stocked_total": sum(output["available_spares"].values()),
    }
    return result
