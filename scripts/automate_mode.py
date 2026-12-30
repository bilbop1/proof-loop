"""Offline intake and admission decisions. No action, permission or message is issued here.

  automate_mode.py intake --source owner --text "keep automating"
  automate_mode.py rank   < {"tasks": [...], "budget": {"output": 0, "used": 0, "reserved": 0}}
  automate_mode.py notify < {"kind": "wall", "text": "...", "verified": false, "previous": ""}
  automate_mode.py admit  < {"task": {...}, "budget": {...}, "checks": [...], "quota": {...}}

Every command prints JSON. notify and admit exit 1 when the answer is no. Bad input exits 2.
With no command, an intake envelope is read from stdin.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata

if __package__:
    from .intent_rules import BOARD_SURFACES, RULES
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves this folder out.
    from intent_rules import BOARD_SURFACES, RULES

# A standalone board or owner-qualified board is shorthand. "on board" and "chess board" are ordinary English.
BOARD = re.compile(
    r"(?:\b(?:(?:my|the)\s+)?(?:blocker|needs[- ]you|action)\s+|\b(?:my|the)\s+|\b(off\s+))board\b"
    r"(?!-|\s+(?:of|games?|meetings?|members?|directors?)\b)", re.I)
BOARD_SCOPE = re.compile(r"(?:(?:my|the) )?(?:(?:blocker|needs[- ]you|action) )?board", re.I)
BOARD_DESCRIPTION = f"all owner-facing blocker surfaces ({', '.join(BOARD_SURFACES)})"
TIERS = ("risk", "delivery", "release", "recurring", "trial", "infra")
LOCAL_ACTIONS = {"inspect", "prepare", "repair", "test", "review"}
WALLS = ("spend", "publish", "send", "account_change", "billing_change", "public_exposure", "delete")
CHATTER = re.compile(
    r"\b(?:starting|started|waiting|still batching|in progress|dispatching|queued|batching|"
    r"judges?\s+(?:done|settled|finished)|\d+(?:/\d+)?\s+(?:judges?|ballots?))\b", re.I)
# The whole message must be the command. Lead-ins are a closed list, so reported speech cannot match.
LEAD = (r"(?:(?:(?:you )?(?:just )?do it|go ahead|keep (?:driving|going)|yes|yeah|yep|ok|okay|sure|please|"
        r"(?:don'?t|do not|stop) ask(?:ing)?(?: me)?(?: for permission)?)(?:[.!,;]+ ?| )(?:(?:and|then) )?){0,4}")
COMMAND = re.compile(
    LEAD + r"(?:(?:just|please|now|full|fully) ){0,2}"
    r"(?:automate|keep (?:on )?(?:driving and )?automating|(?P<noun>(?:turn on|enable|run|start) automation))"
    r"(?: (?P<scope>[\w#]+(?:[ /-][\w#]+){0,5}))?[.!]*", re.I)
BUG = re.compile(
    r"\b(?:broken?|bugs?|crash(?:es|ed|ing)?|fail(?:s|ed|ing|ures?)?|p0|stuck|blocked|"
    r"not working|down|errors?|issues?|problems?)\b", re.I)
MENTION = re.compile(r"automat(?:e|ed|es|ing|ion|ions)\b", re.I)
GENIE = re.compile(r"(?:(?:hey|hi|hello|yo|ok|okay)\W+)?genie\b", re.I)
# How or when, not what: "everything in the background now" is still everything.
MANNER = re.compile(r"(?:(?:^| )(?:now|please|af|asf|again|in (?:the )?background))+$", re.I)
BROAD = re.compile(
    r"(?:(?:it|this|that|all|everything)(?: all| else)?|all of (?:it|this|that)|"
    r"(?:all )?(?:my |the )?(?:stuff|things))?", re.I)
QUOTED = re.compile(r"[\"'`\u2018-\u201f\u00ab\u00bb]|^>")
QUESTION = re.compile(r"\?|^(?:did|does|do you|is|are|was|were|has|have|how|what|why|when|where|who|which|should)\b", re.I)
EXTERNAL = re.compile(
    r"\b(?:send|sending|publish|publishing|push|pushing|spend|spending|buy|buying|purchase|purchasing|pay|paying|"
    r"payments?|delete|deleting|remove|removing|erase|erasing|wipe|wiping|submit|submitting|deploy|deploying|post|"
    r"posting|tweet|tweeting|merge|merging|trade|trading|transfer|transferring|withdraw|withdrawing|subscribe|"
    r"subscribing|unsubscribe|refund|refunding|charge|charging|sign|signing|email|emailing|sell|selling|wire|wiring|"
    r"drop|dropping|reset|resetting|purge|purging|destroy|destroying|truncate|truncating|overwrite|overwriting|"
    r"uninstall|uninstalling|revoke|revoking|bypass|bypassing|circumvent|circumventing|quotas?|credits?|oauth|log ?in|"
    r"logins?|passwords?|credentials?|secrets?|api keys?|browser profiles?|"
    r"(?:upgrade|upgrading|renew|renewing) (?:\w+ ){0,3}(?:plan|tier|subscription|account))\b", re.I)
DISCUSSION = re.compile(
    r"\b(?:keyword|command|phrase|meaning|integrity|triggers?|triggered|works?|working|worked|do|does|did|has|had|"
    r"looks|seems|needs?|requires?|stopped|paused|off|on|never|no|not|nothing|none|less|"
    r"later|tomorrow|unless|except|without|instead|why|how|what|who|which|where)\b", re.I)
# After "run automation", these name a part of the feature or a dev job, not work to automate.
NOUN_USE = re.compile(
    r"\b(?:engine|mode|feature|logic|code|gate|rules?|settings?|bugs?|handling|tests?|checks?|suite|scripts?)\b", re.I)
INCIDENTAL = re.compile(
    r"\b(?:is|was|means?|word|said|say|quoted?|transcript|forwarded|relay|message|"
    r"user|agent|assistant|and|then|but|stop|hold|genie|cancel|please|because|when|if|should|would|could|will)\b", re.I)


def strict_checks(checks):
    return isinstance(checks, list) and bool(checks) and all(
        isinstance(c, dict) and c.get("passed") is True for c in checks)


def quota_ok(session, weekly, *, stale):
    return stale is False and all(type(v) in (int, float) and 0 < v <= 100 for v in (session, weekly))


def rewrite(part, context="", rules=RULES):
    for pattern, replacement, needs in rules:
        if not needs or re.search(needs, context + " " + part, re.I):
            part = re.sub(r"\b(?:" + pattern + r")\b", replacement, part, flags=re.I)
    return part


def decode(text, context="", rules=RULES):
    """Apply trusted local rules per clause. Never turn quoted language into authority."""
    groups = {"[P0 Bug]": [], "[Build]": [], "[Brainstorm]": []}
    parts = re.split(r"[;\n]+|(?<=[.!?])\s+|(?:,\s*|(?:,?\s+)(?:and|also|then)\s+)(?="
                     r"build|fix|replace|repair|brainstorm|what if|maybe|could we|make|add)", text, flags=re.I)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        part = rewrite(part, context, rules)
        if BUG.search(part.replace("_", " ")):
            key = "[P0 Bug]"
        elif re.search(r"\b(idea|brainstorm|what if|maybe|could we|imagine)\b", part, re.I):
            key = "[Brainstorm]"
        else:
            key = "[Build]"
        groups[key].append(BOARD_DESCRIPTION if part.casefold() == "board" else BOARD.sub(lambda m: (m[1] or "") + BOARD_DESCRIPTION, part))
    return {"topics": {k: v for k, v in groups.items() if v},
            "paid_api_blocked": bool(re.search(r"\b(?:don['’]?t|do not|never)\s+spend\s+(?:via|using|with)\s+api\s+keys?\b", text, re.I)),
            "preserve_locked": True,
            "deletion_requests": re.findall(r"(?:^|[.;\n])\s*(?:please )?(?:delete|discard) ([^.;\n?!]+)(?=[.;\n]|$)", text, re.I)}


def command(text):
    """(scope, None) for a direct command, else (None, reason). A reason of None means no mention at all."""
    if not MENTION.search(text):
        return None, None
    if len(text.splitlines()) > 1:
        return None, "multi_line"
    text = re.sub(r"\s+", " ", re.sub(r"(?<=\w)\u2019(?=\w)", "'", text))
    if QUOTED.search(re.sub(r"(?<=\w)'(?=\w)", "", text)):
        return None, "quoted"
    if QUESTION.search(text):
        return None, "question"
    if re.match(r"automation\b", text, re.I) or BUG.search(text.replace("_", " ")):
        return None, "discussion"
    match = COMMAND.fullmatch(text)
    if not match:
        return None, "not_a_direct_command"
    scope = MANNER.sub("", match["scope"] or "")
    if re.fullmatch(r"(?:all of )?(?:this|that|it)(?: all| else)?", scope, re.I):
        return None, "unresolved_scope"
    if BROAD.fullmatch(scope):
        return "", None
    words = re.sub(r"[_/-]", " ", scope)
    if EXTERNAL.search(words):
        return None, "external_action"
    if (INCIDENTAL.search(words) or DISCUSSION.search(words)
            or (match["noun"] and NOUN_USE.search(words))):
        return None, "discussion"
    return scope, None


def intake(text, *, source, context=""):
    text = unicodedata.normalize("NFKC", text).strip()
    result = decode(text, context)
    scope, reason = command(text)
    if GENIE.match(text):
        result.update(mode="read_only", scope=None, reason="genie_is_read_only")
    elif scope is not None and "[P0 Bug]" in result["topics"]:
        result.update(mode="manual", scope=None, reason="discussion")
    elif scope is None or source != "owner":
        result.update(mode="manual", scope=None, reason=reason if scope is None else "source_not_owner")
    else:
        # The task register uses a stable scope key, independent of display names.
        scope = "board" if BOARD_SCOPE.fullmatch(scope) else rewrite(scope, context)
        result.update(mode="automate", scope=scope, reason=None)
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


def admit(task, budget, checks, quota):
    """One go or no-go before a step starts. Any missing evidence is a no."""
    reasons = []
    if not rank([task], budget):
        reasons.append("task_not_eligible")
    if not strict_checks(checks):
        reasons.append("checks_not_strictly_true")
    if not quota_ok(quota.get("session"), quota.get("weekly"), stale=quota.get("stale")):
        reasons.append("quota_not_confirmed")
    return {"admitted": not reasons, "reasons": reasons}


def field(data, key, kind, default=None):
    value = data.get(key, default)
    if not isinstance(value, kind):
        raise ValueError(f"{key} must be {kind.__name__}")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command")
    ask = commands.add_parser("intake", help="is this message a direct owner command")
    ask.add_argument("--text", help="omit to read a JSON envelope from stdin")
    ask.add_argument("--source", help="trusted metadata, never taken from the message itself")
    ask.add_argument("--context", default="")
    for name, text in (("rank", "order the tasks that qualify"), ("notify", "is this worth a message"),
                       ("admit", "may this one step start")):
        commands.add_parser(name, help=text).add_argument("--input", default="-", help="JSON file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.command == "intake" and args.text is not None:
            data = vars(args)
        else:
            path = getattr(args, "input", "-")
            with (sys.stdin if path == "-" else open(path, encoding="utf-8")) as handle:
                data = json.load(handle)
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        ok = True
        if args.command == "rank":
            tasks = field(data, "tasks", list)
            if not all(isinstance(t, dict) for t in tasks):
                raise ValueError("every task must be an object")
            result = {"ranked": rank(tasks, field(data, "budget", dict, {}))}
        elif args.command == "notify":
            ok = may_notify(data.get("kind"), field(data, "text", str), verified=data.get("verified", False),
                            previous=field(data, "previous", str, ""))
            result = {"notify": ok}
        elif args.command == "admit":
            result = admit(field(data, "task", dict), field(data, "budget", dict, {}),
                           data.get("checks"), field(data, "quota", dict, {}))
            ok = result["admitted"]
        else:
            result = intake(field(data, "text", str), source=args.source if getattr(args, "source", None) is not None else data.get("source"),
                            context=field(data, "context", str, ""))
    except (OSError, ValueError) as error:
        print(json.dumps({"error": str(error)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
