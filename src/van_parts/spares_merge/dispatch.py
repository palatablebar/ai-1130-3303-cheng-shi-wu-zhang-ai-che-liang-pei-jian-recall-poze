from .contracts import SparesMerge


def handoff(request: SparesMerge, outcome: dict) -> dict:
    """将双路结果签成备件盘点路径，保留实体的补件渠道及拒件工序。"""
    shelf_checks = []
    for spare in outcome["spares"]:
        sources = {record["lane"]: record["rank"] for record in spare["channels"]}
        shelf_checks.append(
            {
                "part_number": spare["sku"],
                "confirmed_quantity": spare["free"],
                "manufacturer_lane": sources.get("plate"),
                "certified_exchange_lane": sources.get("certificate"),
                "next_step": "查核替换证书" if "certificate" in sources else "查核原厂铭牌",
            }
        )
    quarantine = {}
    for sku, flags in outcome["rejections"].items():
        if "LOW_LOAD_LIMIT" in flags or "WRONG_HOLE_SPACING" in flags:
            counter = "工艺台核对"
        else:
            counter = "仓库预留核对"
        quarantine.setdefault(counter, []).append(sku)
    return {
        "shelf_checks": shelf_checks,
        "hold_bins": quarantine,
        "approved_stock_units": sum(part["confirmed_quantity"] for part in shelf_checks),
    }
