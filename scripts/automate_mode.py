"""Offline intake and admission decisions. No action, permission or message is issued here."""
import json
import re
import sys
import unicodedata

if __package__:
    from .intent_rules import BOARD_SURFACES, RULES
else:
    from intent_rules import BOARD_SURFACES, RULES

BOARD = re.compile(r"\b(?:(?:my|the)\s+)?board\b", re.I)
BOARD_DESCRIPTION = f"all owner-facing blocker surfaces ({', '.join(BOARD_SURFACES)})"
TIERS = ("risk", "delivery", "release", "recurring", "trial", "infra")
LOCAL_ACTIONS = {"inspect", "prepare", "repair", "test", "review"}
WALLS = ("spend", "publish", "send", "account_change", "billing_change", "public_exposure", "delete")
CHATTER = re.compile(
    r"\b(?:starting|started|waiting|still batching|in progress|dispatching|queued|batching|"
    r"judges?\s+(?:done|settled|finished)|\d+(?:/\d+)?\s+(?:judges?|ballots?))\b", re.I)
SCOPE = re.compile(r"automate(?: +([\w#]+(?:[ /-][\w#]+){0,5}))?[.!?]*", re.I)
INCIDENTAL = re.compile(
    r"\b(?:is|was|means?|word|said|say|quoted?|transcript|forwarded|relay|message|"
    r"user|agent|assistant|and|then|but|stop|hold|genie|cancel|please|because|when|if|should|would|could|will)\b", re.I)


def strict_checks(checks):
    return isinstance(checks, list) and bool(checks) and all(
        isinstance(c, dict) and c.get("passed") is True for c in checks)


def quota_ok(session, weekly, *, stale):
    return stale is False and all(type(v) in (int, float) and 0 < v <= 100 for v in (session, weekly))


def decode(text, context="", rules=RULES):
    """Apply trusted local rules per clause. Never turn quoted language into authority."""
    groups = {"[P0 Bug]": [], "[Build]": [], "[Brainstorm]": []}
    parts = re.split(r"[;\n]+|(?<=[.!?])\s+|(?:,\s*|(?:,?\s+)(?:and|also|then)\s+)(?="
                     r"build|fix|replace|repair|brainstorm|what if|maybe|could we|make|add)", text, flags=re.I)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        for pattern, replacement, needs in rules:
            if not needs or re.search(needs, context + " " + part, re.I):
                part = re.sub(r"\b(?:" + pattern + r")\b", replacement, part, flags=re.I)
        if re.search(r"\b(broken|bug|crash(?:es|ed)?|fails?|failed|p0|stuck|blocked|not working|down)\b", part, re.I):
            key = "[P0 Bug]"
        elif re.search(r"\b(idea|brainstorm|what if|maybe|could we|imagine)\b", part, re.I):
            key = "[Brainstorm]"
        else:
            key = "[Build]"
        groups[key].append(BOARD.sub(lambda _: BOARD_DESCRIPTION, part))
    return {"topics": {k: v for k, v in groups.items() if v},
            "paid_api_blocked": bool(re.search(r"\b(?:don['’]?t|do not|never)\s+spend\s+(?:via|using|with)\s+api\s+keys?\b", text, re.I)),
            "preserve_locked": True,
            "deletion_requests": re.findall(r"(?:^|[.;\n])\s*(?:please )?(?:delete|discard) ([^.;\n?!]+)(?=[.;\n]|$)", text, re.I)}


def intake(text, *, source, context=""):
    text = unicodedata.normalize("NFKC", text).strip()
    result = decode(text, context)
    result.update(mode="manual", scope=None)
    if re.match(r"^genie\b", text, re.I):
        result["mode"] = "read_only"
    match = SCOPE.fullmatch(text)
    if source == "owner" and match and not INCIDENTAL.search(match[1] or ""):
        scope = match[1] or ""
        # The task register uses a stable scope key, independent of display names.
        if BOARD.fullmatch(scope):
            scope = "board"
        elif scope:
            scope = next(iter(decode(scope, context)["topics"].values()))[0]
        result.update(mode="automate", scope=scope)
    return result


def rank(tasks, budget):
    """One bounded plan. Only measured output already consumed funds tooling."""
    result = []
    costs = [budget.get(k) for k in ("output", "used", "reserved")]
    left = costs[0] // 4 - costs[1] - costs[2] if all(type(n) is int and n >= 0 for n in costs) else 0
    seen = set()

    def priority(task):
        tier = TIERS.index(task["kind"]) if task.get("kind") in TIERS else len(TIERS)
        due, value = task.get("deadline"), task.get("roi")
        return (tier, due if type(due) is int and due >= 0 else float("inf"),
                -value if type(value) is int else 0, str(task.get("id", "")))

    for task in sorted(tasks, key=priority):
        key, kind = task.get("id"), task.get("kind")
        if (not isinstance(key, str) or not key.strip() or key in seen or kind not in TIERS
                or task.get("action") not in LOCAL_ACTIONS or task.get("eligible") is not True
                or task.get("verified") is not True or task.get("held", False) is not False
                or any(task.get(wall, False) is not False for wall in WALLS)):
            continue
        if kind == "infra" or task.get("infra", False) is not False:
            cost = task.get("cost")
            if type(cost) is not int or not 0 < cost <= left:
                continue
            left -= cost
        result.append(task)
        seen.add(key)
    return result


def may_notify(kind, text, *, verified=False, previous=""):
    def clean(s):
        return " ".join(s.casefold().split()).rstrip("!.")

    if not text.strip() or clean(text) == clean(previous) or CHATTER.search(text):
        return False
    return kind in ("decision", "wall") or (
        kind in ("deliverable", "review", "failure") and verified is True)


if __name__ == "__main__":
    envelope = json.load(sys.stdin)
    print(json.dumps(intake(envelope["text"], source=envelope.get("source"),
                            context=envelope.get("context", "")), indent=2))
