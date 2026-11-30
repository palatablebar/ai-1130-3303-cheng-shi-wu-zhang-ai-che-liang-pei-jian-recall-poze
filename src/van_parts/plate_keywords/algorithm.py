from .contracts import PlateKeywords
import math
import re
from collections import Counter


def calculate(request: PlateKeywords) -> dict:
    lift_constraints = request.lift_constraints
    spare_catalog = request.spare_catalog

    def tokens(label):
        return set(re.findall(r"[A-Z0-9]+(?:-[A-Z0-9]+)*", label.upper()))

    corpus = {spare["sku"]: tokens(spare["name"]) for spare in spare_catalog}
    if len(corpus) != len(spare_catalog):
        raise ValueError("duplicate spare sku")
    counts = Counter(term for word_set in corpus.values() for term in word_set)
    required = set(lift_constraints["tokens"])
    matches = []
    for spare in spare_catalog:
        key = spare["sku"]
        overlap = corpus[key] & required
        exact = spare["model"] == lift_constraints["model"]
        if overlap or exact:
            score = sum(
                math.log1p(len(corpus) / (counts[term] + 1)) for term in sorted(overlap)
            ) + 2 * int(exact)
            matches.append(
                {"sku": key, "score": round(score, 7), "terms": sorted(overlap), "exact": exact}
            )
    matches.sort(key=lambda hit: (-hit["score"], hit["sku"]))
    return {"plate_hits": matches}


def review(request: PlateKeywords, output: dict) -> dict:
    if not (len({row["sku"] for row in output["plate_hits"]}) == len(output["plate_hits"])):
        raise ValueError("plate_keywords" + " 结果无法与业务输入对账")
    result = {
        "searched_spare_skus": len(request.spare_catalog),
        "lexical_matches": len(output["plate_hits"]),
        "original_model_matches": sum(row["exact"] for row in output["plate_hits"]),
    }
    return result
