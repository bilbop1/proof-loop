"""Check a private fault record without echoing testimony or prompts."""
import json
from pathlib import Path
import re
import sys
import unicodedata


BUCKETS = ("coordinator_brief_gap", "worker_execution_miss", "harness_or_gate_bug")
CITATION = re.compile(r"(?:git:[0-9a-fA-F]{7,64}|(?:[A-Za-z]:)?[^\s:]+:[1-9]\d*)")
FILLER = set("""
    100 a absolutely accept again all am and any are apologies apologise apologize apology at
    bad better blame by caused completely deeply do done down entirely error everything
    excuses failed failure fault fix for forgive full happen have here hundred i
    inconvenience is it its let ll m me messed mine mistake my no of on one own
    oversight percent please re really responsibility right s should sincerely so
    sorry t take that the this to totally truly up very was will won you
""".split())


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _identity(value):
    key = unicodedata.normalize("NFKC", _text(value)).casefold()
    return "".join(c for c in key if not c.isspace() and unicodedata.category(c) != "Cf")


def _substantive(value):
    words = re.findall(r"[^\W_]+", _text(value).casefold())
    return bool(set(words) - FILLER - {"none", "null", "tbd", "todo", "unknown"})


def check_dispute(packet):
    if not isinstance(packet, dict):
        return ["packet"]
    errors = []
    ids = [_identity(packet.get(role + "_id")) for role in ("coordinator", "worker")]
    if not all(ids) or ids[0] == ids[1]:
        errors.append("distinct_participants")

    accounts = []
    for role in ("coordinator", "worker"):
        side = packet.get(role)
        if not isinstance(side, dict):
            errors.append(role)
            continue
        if side.get("blind") is not True:
            errors.append(role + ".blind")
        for key in ("prompt", "finding"):
            if not _substantive(side.get(key)):
                errors.append(role + "." + key)
        if not CITATION.fullmatch(_text(side.get("evidence"))):
            errors.append(role + ".evidence")
        if side.get("bucket") not in BUCKETS:
            errors.append(role + ".bucket")
        accounts.append((side.get("prompt"), side.get("bucket")))

    bucket = packet.get("bucket")
    if bucket not in BUCKETS:
        errors.append("bucket")
    if not isinstance(packet.get("needs_referee"), bool):
        errors.append("needs_referee")
    # A false flag cannot override conflicting accounts or a partial ruling.
    if (packet.get("needs_referee") or len(accounts) != 2 or accounts[0] != accounts[1]
            or any(key.startswith("referee_") for key in packet)):
        referee = _identity(packet.get("referee_id"))
        if not referee or referee in ids:
            errors.append("referee_id")
        if packet.get("referee_cold") is not True:
            errors.append("referee_cold")
        if not CITATION.fullmatch(_text(packet.get("referee_evidence"))):
            errors.append("referee_evidence")
        if bucket != packet.get("referee_bucket"):
            errors.append("referee_bucket")
    elif bucket != accounts[0][1]:
        errors.append("consensus")

    if packet.get("fix_type") not in ("test", "gate", "skill", "code"):
        errors.append("fix_type")
    if not _substantive(packet.get("fix_target")):
        errors.append("fix_target")
    return errors


def _unique_object(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate key")
    return record


def _reject_number(value):
    raise ValueError("expected text or boolean")


def run_dispute(args):
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
        packet = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_number,
                            parse_float=_reject_number)
        errors = check_dispute(packet)
    except (OSError, ValueError, RecursionError):
        errors = ["invalid_json"]
    print(json.dumps({"allowed": not errors, "decision": "HOLD_DISPUTE" if errors else "PASS",
                      "errors": errors}))
    return 2 if errors else 0
