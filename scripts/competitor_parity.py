"""Validate creative dispatch and whole-piece review evidence offline."""
import json
import sys

CHECKS = ("causal_setup", "pov_and_camera", "asset_and_mod_fidelity", "runtime_and_pacing")
FIELDS = {"blueprint_ref", "fresh_within_days", "rival_age_days", "parity_checks"}


def check_parity(spec, fail, *, required=False):
    """Legacy packets may omit parity. Explicit evidence is always checked."""
    invalid = "COMPETITOR_PARITY_FAILED"
    expired = "EXPIRED_RIVAL_BENCHMARK"
    benchmark = spec.get("rival_benchmark")
    has_age = isinstance(benchmark, dict) and "age_days" in benchmark
    if has_age:
        age = benchmark["age_days"]
        if type(age) is not int or not 0 <= age <= 60:
            fail(expired, "rival_benchmark.age_days must be an integer from 0 to 60")

    flag = spec.get("require_parity", False)
    if type(flag) is not bool:
        fail("NON_BOOL_FLAG", "require_parity must be a boolean")
    if not required and flag is False and "competitor_parity" not in spec:
        return
    parity = spec.get("competitor_parity")
    if not isinstance(parity, dict):
        fail(invalid, "competitor_parity must be an object")
        return
    if parity.keys() - FIELDS:
        fail(invalid, "Unexpected competitor_parity field")
    ref = parity.get("blueprint_ref")
    if not isinstance(ref, str) or not ref.strip() or len(ref) > 300 or not ref.isprintable():
        fail(invalid, "blueprint_ref must name the active blueprint on one line")
    limit = parity.get("fresh_within_days")
    days = parity.get("rival_age_days")
    if type(limit) is not int or not 0 <= limit <= 60:
        fail(expired, "fresh_within_days must be an integer from 0 to 60")
    elif type(days) is not int or not 0 <= days <= limit:
        fail(expired, "rival_age_days must be an integer within the freshness window")
    elif has_age and age != days:
        fail(expired, "Benchmark and blueprint ages disagree")
    checks = parity.get("parity_checks")
    if not isinstance(checks, dict) or checks.keys() != set(CHECKS):
        fail(invalid, "parity_checks must contain exactly " + ", ".join(CHECKS))
    else:
        for key in CHECKS:
            if checks[key] is not True:
                fail(invalid, f"parity_checks.{key} must be true")


def main():
    errors = {}
    try:
        spec = json.load(sys.stdin)
        if not isinstance(spec, dict):
            raise ValueError
        check_parity(spec, errors.setdefault, required=True)
    except (ValueError, RecursionError):
        errors["COMPETITOR_PARITY_FAILED"] = "Expected a JSON object"
    print(json.dumps({"allowed": not errors, "reason_codes": list(errors), "reasons": list(errors.values())}))
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
