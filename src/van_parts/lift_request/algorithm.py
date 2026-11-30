from .contracts import LiftRequest
import re
import unicodedata as ud


def calculate(request: LiftRequest) -> dict:
    plate = request.plate
    base_model = request.base_model
    requested_gap = request.requested_gap
    minimum_load = request.minimum_load
    radius = request.radius
    if requested_gap <= 0 or minimum_load <= 0 or radius < 0:
        raise ValueError("measurement bounds")
    flat = ud.normalize("NFKC", plate).upper()
    base = ud.normalize("NFKC", base_model).strip().upper()
    if not re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+", base):
        raise ValueError("invalid base model")
    words = re.findall(r"[A-Z0-9]+(?:-[A-Z0-9]+)*", flat)
    query_tokens = sorted(set(words))
    return {
        "lift_constraints": {
            "model": base,
            "tokens": query_tokens,
            "gap_min": max(1, requested_gap - radius),
            "gap_max": requested_gap + radius,
            "load_min": minimum_load,
            "plate_model_present": base in query_tokens,
        }
    }


def review(request: LiftRequest, output: dict) -> dict:
    if not (
        output["lift_constraints"]["gap_min"]
        <= request.requested_gap
        <= output["lift_constraints"]["gap_max"]
    ):
        raise ValueError("lift_request" + " 结果无法与业务输入对账")
    result = {
        "unique_plate_tokens": len(output["lift_constraints"]["tokens"]),
        "nominal_install_spacing": request.requested_gap,
        "has_catalog_model": output["lift_constraints"]["plate_model_present"],
    }
    terms = output["lift_constraints"]["tokens"]
    result["plate_candidate_models"] = [
        token for token in terms if any(char.isdigit() for char in token) and "-" in token
    ]
    interval_start = output["lift_constraints"]["gap_min"]
    interval_end = output["lift_constraints"]["gap_max"]
    result["maximum_spacing_error_mm"] = max(
        request.requested_gap - interval_start, interval_end - request.requested_gap
    )
    result["exact_spacing_only"] = interval_start == interval_end
    return result
