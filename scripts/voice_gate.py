#!/usr/bin/env python3
"""Block drafts that read like stock AI prose before a person is asked to sign them.

Offline, English-only and rule-based. A pass means none of the listed tells were
found. It does not prove the draft sounds like its author, so follow it with the
cold read in references/author-voice.md.

  python scripts/voice_gate.py DRAFT.md --register application
  python scripts/voice_gate.py - --register dm --profile PATH/VOICE-PROFILE.json

Prints one JSON report. Exit codes:
  0 - No tells found
  2 - Tells found, or the draft, profile or arguments could not be used
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Iterator
import unicodedata

# Defaults per register. A profile can tighten or loosen each one.
REGISTERS: dict[str, dict[str, float]] = {
    "dm": {"max_mean_sentence_words": 22, "max_em_dashes_per_100w": 1, "max_antithesis": 0},
    "bio": {"max_mean_sentence_words": 26, "max_em_dashes_per_100w": 1, "max_antithesis": 0},
    "application": {"max_mean_sentence_words": 28, "max_em_dashes_per_100w": 1, "max_antithesis": 1},
    "general": {"max_mean_sentence_words": 28, "max_em_dashes_per_100w": 1, "max_antithesis": 1},
}
BASELINE_INFLATION = 1.35  # Mean sentence length may run this far past the author's own.
TERM_LISTS = ("banned_terms", "allow_terms")
NUMBERS = (
    "max_mean_sentence_words", "baseline_mean_sentence_words", "max_em_dashes_per_100w", "max_antithesis",
    "min_burstiness_cv", "min_contractions_per_100w",
)
# Averages over less text than this are noise. Skipped checks are listed under not_checked.
MIN_WORDS, MIN_SENTENCES = 40, 5
RULE_KEYS = {*TERM_LISTS, *NUMBERS, "plain_english", "plain_swaps"}

# A phrase may wrap onto the next line or carry Markdown emphasis, but never span paragraphs.
GAP = r"[*_]*(?:[^\S\n]|\n(?!\s*\n))+[*_]*"
LEFT, RIGHT = r"(?<![^\W_])", r"(?![^\W_])"
WORD = re.compile(r"[^\W_]+(?:['-][^\W_]+)*")


class InvalidInput(ValueError):
    """The draft or profile cannot be judged, so the gate stays closed."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _rx(pattern: str) -> re.Pattern[str]:
    """Compile a whole-word pattern. A plain space matches any in-paragraph gap."""
    return re.compile(LEFT + "(?:" + pattern.replace(" ", GAP) + ")" + RIGHT, re.IGNORECASE)


# Literal uses such as "landscape photo", "foster care" and "New Testament" are carved out.
# For any other real use, the author lists the word in allow_terms.
LEXICON: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("AI_CLICHE", "Stock AI wording. Say the concrete thing instead.", (
        r"delv(?:e|es|ed|ing)",
        r"tapestr(?:y|ies)",
        r"(?<!old\x20)(?<!new\x20)(?<!will\x20and\x20)testaments?",
        r"underscor(?:es|ed|ing)(?! (?:in|and|or|are|between|from|for|instead|with))",
        r"underscore (?:the|how|why|that|my|our|its|their|a|an)",
        r"landscapes?(?! (?:photo\w*|orientation|mode|architect\w*|paint\w*|design\w*|crew|company|business|"
        r"view|format|video|lighting|fabric))",
        r"(?:(?:deeply|incredibly|truly) )?passionate about|(?:deeply|incredibly|truly) passionate",
        r"(?:thrilled|humbled|honored) to",
        r"i hope this (?:message|email|note|letter) finds you(?: well)?",
        r"at the intersection of(?! \d)",
        r"leverag(?:e|es|ed|ing)(?! (?:ratios?|buyouts?))",
        r"foster(?:s|ed|ing)?(?! (?:care|homes?|parents?|kids?|child|children|dogs?|cats?|famil(?:y|ies)|mom|dad|"
        r"youth|system|pupp(?:y|ies)|kittens?|animals?))",
        r"robust(?:ly|ness)?(?! (?:standard errors?|regression|statistics))",
        r"moreover|furthermore|in conclusion",
        r"embark(?:s|ed|ing)? on (?:[\w-]+ ){0,3}journey",
        r"game[\s-]?chang(?:ers?|ing)",
        r"unlock(?:s|ed|ing)? (?:(?:the|your|our|my|their|its|new|full|true) ){0,3}"
        r"(?:potential|possibilit(?:y|ies)|power|value|opportunit(?:y|ies)|growth)",
        r"harness(?:es|ed|ing)? the (?:power|potential)",
        r"push(?:es|ed|ing)? the (?:boundaries|envelope)",
        r"seamless(?:ly)?|holistic(?:ally)?|synerg(?:y|ies|istic)|multifaceted|transformative|groundbreaking",
        r"pivotal|paramount|myriad|plethora|meticulous(?:ly)?|spearhead(?:s|ed|ing)?|empower(?:s|ed|ing|ment)?",
        r"(?:ever|rapidly|constantly)[\s-](?:evolving|changing)|cutting[\s-]edge|paradigm shifts?",
        r"(?:deeply )?resonat(?:es|ed) deeply|deeply resonat(?:es|ed)",
        r"(?:meaningful|lasting|profound) impact|drive (?:innovation|impact|change)",
        r"mov(?:e|es|ed|ing) the needle",
        r"in the realm of|beacon of|treasure trove|commitment to excellence|proven track record",
    )),
    ("THROAT_CLEARING", "Filler before the point. Delete it and start with the point.", (
        r"it(?:'s| is) (?:also )?(?:worth|important to|crucial to|essential to) "
        r"(?:not(?:e|ing)|mention(?:ing)?|remember(?:ing)?|recogniz(?:e|ing))",
        r"needless to say|it goes without saying|without further ado|first and foremost|at its core",
        r"at the end of the day,",
        r"in today's (?:[\w-]+ ){0,3}(?:world|landscape|age|era|society|market|environment)",
        r"in an? (?:world|era|age) where",
        r"let(?:'s| us) (?:dive|delve)(?: (?:in|into|deeper))?",
        r"i am writing to (?:express|formally)|i'm writing to (?:express|formally)",
    )),
    ("GLAZING", "Flattery or self-praise. Replace it with a fact the reader can check.", (
        r"(?:great|excellent|fantastic|wonderful) question|you're absolutely right",
        r"(?:incredibly|deeply|truly|profoundly) (?:impressed|inspired|moved|honored|humbled)",
        r"i(?: have|'ve) (?:long|always|deeply) admired",
        r"your (?:incredible|amazing|inspiring|groundbreaking|remarkable|impressive|visionary) [\w-]+",
        r"uniquely (?:positioned|qualified|suited|equipped)",
        r"as an? (?:(?:deeply|highly) )?(?:passionate|visionary|seasoned|results-driven|forward-thinking|innovative)",
        r"thought leader(?:s|ship)?|world-class|i pride myself|caught my (?:eye|attention)",
    )),
    ("HUMILITY_THEATER", "Performed modesty. Make the ask and let the reader decline.", (
        r"no worries (?:at all )?if (?:your inbox|you(?:'re| are) (?:too )?(?:busy|slammed|swamped|buried))",
        r"i know (?:you(?:'re| are)|your inbox is) (?:(?:incredibly|super|very|extremely|probably) )?"
        r"(?:busy|slammed|swamped|flooded)",
        r"i(?:'m| am) sure you(?:'re| are) (?:(?:incredibly|super|very|extremely) )?(?:busy|slammed|swamped)",
        r"sorry to (?:bother|bug) you|i(?:'d| would) be (?:truly )?(?:honored|humbled)",
    )),
    ("CHAT_LEFTOVER", "Text from the chat, not from the author.", (
        r"as an ai(?: language)?(?: model| assistant)",
        r"(?:certainly|absolutely|of course|sure)[!,.] here(?:'s| is)",
        r"here(?:'s| is) (?:a|the|your) (?:polished|refined|revised|rewritten|improved) (?:draft|version)",
    )),
    ("SOCIAL_SLOGAN_SLOP", "Stock LinkedIn/X AI-founder bio slogan. Say it in the author's real voice instead.", (
        r"building (?:the proof )?in public",
        r"(?:shipping|learning) in public",
        r"proving it live",
        r"working thesis:",
        r"ruthless(?:ly)? (?:verif(?:y|ies|ied|ying|ication)|execut(?:e|es|ed|ing|ion))",
        r"beats headcount",
        r"out[\s-]?ship(?:s|ped|ping)? (?:a )?(?:whole )?(?:team|studio|agency|company)",
        r"(?:1|one)[\s-]person (?:studio|empire|unicorn|agency)",
        r"obsessed with (?:craft|taste|quality|details|speed)",
        r"turning (?:ideas|chaos|noise) into (?:reality|signal|products|systems)",
        r"on a mission to",
    )),
)


BIO_LEXICON = (
    ("DEV_PROCESS_LEAK", "Describe what people can see or use. Leave internal tooling out.", (
        r"(?:sub[-\s]?)?agents?", r"orchestrat(?:or|ion)", r"context window",
        r"voice_gate", r"proof[-\s]?loop",
    )),
    ("PROPERTY_DOX", "Remove the property size unless the author explicitly allows it.", (
        r"\d+(?:\.\d+)?\s*-?\s*acres?", r"acreage",
    )),
    ("FOUNDER_SLOGAN_SLOP", "Replace the slogan with one specific thing you make.", (
        r"building in public", r"proving it live", r"1[-\s]?person studio",
        r"out[-\s]?ship a whole studio", r"working thesis\s*:", r"without making slop",
        r"instead of hiring a whole team",
    )),
)


@lru_cache(maxsize=None)
def compiled_lexicon(register: str = "general") -> list[tuple[str, str, re.Pattern[str]]]:
    # Compiled on first use, because the repository verifier imports this module on every run.
    rules = LEXICON + BIO_LEXICON if register == "bio" else LEXICON
    return [(code, why, _rx(p)) for code, why, patterns in rules for p in patterns]



PLAIN_SWAPS = [(_rx(pattern), plain) for pattern, plain in (
    (r"utiliz(?:e|es|ed|ing|ation)", "use"),
    (r"facilitat(?:e|es|ed|ing)", "help"),
    (r"commenc(?:e|es|ed|ing)", "start"),
    (r"endeavou?r(?:s|ed|ing)?", "try"),
    (r"ascertain(?:s|ed|ing)?", "find out"),
    (r"in order to", "to"),
    (r"prior to", "before"),
    (r"subsequent to", "after"),
    (r"due to the fact that", "because"),
    (r"in the event that", "if"),
    (r"at this point in time", "now"),
)]

_BODY = r"(?:(?!\n\s*\n)[^.!?])"
_TURN = r"\s*[,;:.\u2014\u2013-]+\s*(?:it|this|they|we|you)(?:'s|'re| is| are)"
ANTITHESIS = [_rx(p) for p in (
    rf"not (?:only|just|merely|simply){RIGHT}{_BODY}{{1,160}}?{LEFT}(?:but|also)",
    rf"(?:not|\w+n't) (?:only|just|merely|simply|about){RIGHT}{_BODY}{{1,120}}?{_TURN}",
    rf"(?:it|this|that|they|we)(?:(?:'s|'re| is| are) not| (?:is|are)n't) (?:an?|the|about){RIGHT}"
    rf"{_BODY}{{1,80}}?{_TURN} (?:an?|the|about)",
    rf"more than just{RIGHT}{_BODY}{{1,80}}?{_TURN}",
    r"\b[\w'-]+(?:\s+[\w'-]+){0,3}\s+(?:got|became|is|are|went)\s+"
    r"(?:cheap|free|easy|commoditized|fast|infinite|abundant)[.!?]\s+"
    r"[\w'-]+(?:\s+[\w'-]+){0,4}\s+(?:didn't|doesn't|isn't|aren't|won't|can't|hasn't|haven't)\b",
)]
STACCATO_TRICOLON = [
    re.compile(r"(?:\b(?:no|zero)\s+[\w'-]+(?:\s+[\w'-]+){0,2}[.!?](?:\s+|$)){3,}", re.IGNORECASE),
    re.compile(
        r"\b(?:no|zero)\s+[\w'-]+(?:\s+[\w'-]+){0,2}[.!?]\s+"
        r"(?:no|zero)\s+[\w'-]+(?:\s+[\w'-]+){0,2}[.!?]\s+just\b",
        re.IGNORECASE,
    ),
]
# Typed "--" counts as a dash. Command-line flags and Markdown rules do not.
DASH = re.compile(r"\u2014|(?<=\s)\u2013(?=\s)|(?<=[^\W_])--(?=[^\W_])|(?<=[^\S\n])--(?=\s)")
URL = re.compile(r"https?://\S*[^\s.,;:!?)\]'\"]", re.IGNORECASE)
BREAK = re.compile(r"(?<![.!?])[.!?]+[\"')\]*_]*(?=\s|$)|\n\s*\n|\n(?=\s*(?:[-*+>]|#+|\d+[.)])\s)|\n")
# These never end a sentence. The second set can, so there the next word decides.
ABBREVIATION = re.compile(r"(?:^|[\s(])(?:e\.g|i\.e|mr|mrs|ms|dr|prof|vs|st|approx|[a-hj-z])$", re.IGNORECASE)
MAYBE_ABBREVIATION = re.compile(r"(?:^|[\s(\d])(?:a\.m|p\.m|u\.s|u\.k|etc|inc|co|jr|sr|no)$", re.IGNORECASE)
CONTRACTION = re.compile(
    LEFT + r"(?:\w+(?:n't|'(?:re|ve|ll|m|d))|(?:it|that|he|she|what|who|where|how|here|there|let)'s|"
    r"(?:do|ca|did|does|is|was|could|would|should|have|has|are)nt|im|ive|thats|youre|theyre|gonna|wanna|gotta)" + RIGHT,
    re.IGNORECASE,
)
EXPANDED = _rx(r"(?:do|does|did|is|are|was|would|could|should|have|has) not|cannot|"
               r"(?:i am|i have|i will|it is|that is|we are|they are|you are)")
SHORT_LINE = 50  # A shorter unpunctuated line is a chat line, not a wrapped paragraph.

CHARACTERS = {
    "\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u2032": "'", "\u201c": '"', "\u201d": '"',
    "\u2010": "-", "\u2011": "-", "\u2015": "\u2014",
}


def normalize(text: str) -> tuple[str, list[int]]:
    """Undo smart quotes, invisible characters and lookalike forms, keeping original positions."""
    out: list[str] = []
    where: list[int] = []
    for i, char in enumerate(text):
        if unicodedata.category(char) == "Cf":
            continue
        for piece in unicodedata.normalize("NFKC", char):
            out.append(CHARACTERS.get(piece, piece))
            where.append(i)
    where.append(len(text))
    return "".join(out), where


def term_pattern(term: str) -> re.Pattern[str]:
    """Match a profile term as whole words, case-insensitively. A trailing * matches any ending."""
    clean = re.sub(r"(?<=\w)-(?=\w)", " ", normalize(term)[0].strip())
    wild = clean.endswith("*")
    clean = clean.rstrip("*").strip()
    if not clean or (wild and not clean[-1].isalnum()):
        raise InvalidInput("INVALID_PROFILE", f"Unusable term: {term!r}")
    body = f"(?:{GAP}|-)".join(re.escape(part) for part in clean.split())
    left = LEFT if clean[0].isalnum() else ""
    right = r"[^\W_]*" if wild else RIGHT if clean[-1].isalnum() else ""
    return re.compile(left + body + right, re.IGNORECASE)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _check_rules(rules: Any, where: str) -> None:
    def fail(message: str) -> None:
        raise InvalidInput("INVALID_PROFILE", f"{where}: {message}")

    if not isinstance(rules, dict):
        fail("must be an object")
    unknown = sorted(set(rules) - RULE_KEYS)
    if unknown:  # A misspelled rule must not look like an enforced one.
        fail(f"unknown keys {unknown}. Put free-form text under top-level 'notes'")
    for key in TERM_LISTS:
        terms = rules.get(key, [])
        if not isinstance(terms, list) or not all(isinstance(t, str) for t in terms):
            fail(f"{key} must be a list of strings")
        for term in terms:
            term_pattern(term)
    swaps = rules.get("plain_swaps", {})
    if not isinstance(swaps, dict) or not all(isinstance(v, str) and v.strip() for v in swaps.values()):
        fail("plain_swaps must map each term to its plain replacement")
    for term in swaps:
        term_pattern(term)
    if not isinstance(rules.get("plain_english", False), bool):
        fail("plain_english must be true or false")
    for key in NUMBERS:
        if key not in rules:
            continue
        value = rules[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            fail(f"{key} must be a finite number of 0 or more")
        if key.endswith("sentence_words") and value == 0:
            fail(f"{key} must be above 0")


def parse_profile(text: str, register: str) -> dict[str, Any]:
    """Validate a whole profile, then merge the chosen register over the shared rules."""
    try:
        data = json.loads(text, object_pairs_hook=_unique_object)
    except (ValueError, RecursionError) as exc:
        raise InvalidInput("INVALID_PROFILE", f"Profile must be valid JSON: {exc}") from None
    if not isinstance(data, dict):
        raise InvalidInput("INVALID_PROFILE", "Profile must be a JSON object")
    shared = {k: v for k, v in data.items() if k not in ("notes", "registers")}
    _check_rules(shared, "profile")
    registers = data.get("registers", {})
    if not isinstance(registers, dict) or set(registers) - set(REGISTERS):
        raise InvalidInput("INVALID_PROFILE", f"registers may only contain {sorted(REGISTERS)}")
    for name, rules in registers.items():
        _check_rules(rules, f"registers.{name}")
    if not any([shared, *registers.values()]):
        raise InvalidInput("INVALID_PROFILE", "Profile has no rules to enforce")

    own = registers.get(register, {})
    merged = {**shared, **own}
    for key in TERM_LISTS:
        merged[key] = [*shared.get(key, []), *own.get(key, [])]
    merged["plain_swaps"] = {**shared.get("plain_swaps", {}), **own.get("plain_swaps", {})}
    clash = {t.casefold() for t in merged["banned_terms"]} & {t.casefold() for t in merged["allow_terms"]}
    if clash:
        raise InvalidInput("INVALID_PROFILE", f"Terms are both banned and allowed: {sorted(clash)}")
    return merged


def sentences(text: str) -> list[tuple[int, int, int]]:
    """Return (start, end, word count) for each sentence, list item or chat line."""
    found: list[tuple[int, int, int]] = []
    start = 0

    def close(end: int) -> None:
        nonlocal start
        words = WORD.findall(text[start:end])
        if any(c.isalpha() for word in words for c in word):
            lead = len(text[start:end]) - len(text[start:end].lstrip())
            found.append((start + lead, end, len(words)))
        start = end

    for match in BREAK.finditer(text):
        if match[0] == ".":
            before = text[max(start, match.start() - 8):match.start()]
            after = text[match.end():match.end() + 8].lstrip()[:1]
            if ABBREVIATION.search(before) or (
                MAYBE_ABBREVIATION.search(before) and (after.islower() or after.isdigit())
            ):
                continue
        elif match[0] == "\n":
            line_start = text.rfind("\n", 0, match.start()) + 1
            next_char = text[match.end():].lstrip()[:1]
            wrapped = match.start() - line_start >= SHORT_LINE
            if wrapped and next_char not in ("-", "*", "+", ">", "#"):
                continue
        close(match.end())
    close(len(text))
    return found


def _antithesis_spans(text: str) -> Iterator[tuple[int, int]]:
    last = -1
    for start, end in sorted(m.span() for pattern in ANTITHESIS for m in pattern.finditer(text)):
        if start >= last:
            yield start, end
            last = end


def evaluate(draft: str, register: str = "general", profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Judge a draft. `profile` is the merged result of parse_profile."""
    rules = profile or {}
    text, where = normalize(draft)
    text = URL.sub(lambda m: "u" * len(m[0]), text)  # A link's spelling is not the author's prose.
    parts = sentences(text)
    words = sum(count for _, _, count in parts)
    if not words:
        raise InvalidInput("EMPTY_DRAFT", "The draft has no words to check")

    findings: list[dict[str, Any]] = []
    allowed: list[dict[str, Any]] = []

    def locate(start: int, end: int) -> dict[str, Any]:
        first, last = where[start], where[end - 1] + 1
        before, after = max(0, first - 40), min(len(draft), last + 40)
        return {
            "line": draft.count("\n", 0, first) + 1,
            "match": " ".join(draft[first:last].split()),
            "excerpt": " ".join(draft[before:after].split()),
        }

    def add(code: str, start: int, end: int, message: str) -> None:
        findings.append({"code": code, **locate(start, end), "message": message})

    allow = [term_pattern(term) for term in rules.get("allow_terms", [])]
    for code, why, pattern in compiled_lexicon(register):
        for match in pattern.finditer(text):
            if any(term.fullmatch(match[0]) for term in allow):
                allowed.append(locate(*match.span()))
            else:
                add(code, *match.span(), why)
    for term in dict.fromkeys(rules.get("banned_terms", [])):
        for match in term_pattern(term).finditer(text):
            add("PROFILE_BANNED_TERM", *match.span(), f"The author's profile bans {term!r}.")
    swaps = [(term_pattern(term), plain) for term, plain in rules.get("plain_swaps", {}).items()]
    if rules.get("plain_english"):
        swaps += PLAIN_SWAPS
    for pattern, plain in swaps:
        for match in pattern.finditer(text):
            add("PLAIN_ENGLISH", *match.span(), f"The author's profile wants plain English. Try {plain!r}.")

    limits = {**REGISTERS[register], **{k: rules[k] for k in REGISTERS[register] if k in rules}}
    explicit_cap = "max_mean_sentence_words" in rules
    if "baseline_mean_sentence_words" in rules:
        from_baseline = round(rules["baseline_mean_sentence_words"] * BASELINE_INFLATION, 1)
        limits["max_mean_sentence_words"] = (
            min(from_baseline, limits["max_mean_sentence_words"]) if explicit_cap else from_baseline
        )

    turns = list(_antithesis_spans(text))
    if len(turns) > limits["max_antithesis"]:
        for span in turns:
            add("ANTITHESIS_CRUTCH", *span, f"{len(turns)} 'not X, it's Y' turns, limit "
                f"{limits['max_antithesis']:g}. State the point directly.")

    seen_tri: list[tuple[int, int]] = []
    for pattern in STACCATO_TRICOLON:
        for match in pattern.finditer(text):
            span = match.span()
            if not any(s <= span[0] and span[1] <= e for s, e in seen_tri):
                seen_tri.append(span)
                add("STACCATO_TRICOLON", *span,
                    "Stock 'No X. No Y. No Z.' AI slogan cadence. Say it naturally in the author's voice.")

    dashes = [m.span() for m in DASH.finditer(text)]
    rate = limits["max_em_dashes_per_100w"]
    # One dash in a short note is normal, so the rate only bites from the second. A rate of 0 bans them.
    if len(dashes) > (max(1, rate * words / 100) if rate else 0):
        for span in dashes:
            add("EM_DASH_DENSITY", *span, f"{len(dashes)} dashes in {words} words, limit {rate:g} per 100.")

    mean = words / len(parts)
    # One long sentence is too little evidence, unless the author set a hard cap.
    if mean > limits["max_mean_sentence_words"] and (explicit_cap or len(parts) >= 3 or words >= MIN_WORDS):
        start, end, longest = max(parts, key=lambda part: part[2])
        add("SENTENCE_LENGTH", start, end, f"Sentences average {mean:.1f} words, limit "
            f"{limits['max_mean_sentence_words']:g}. The longest has {longest}.")

    # Uniform sentence lengths read like a metronome. People mix short lines with long ones.
    cv = math.sqrt(sum((count - mean) ** 2 for _, _, count in parts) / len(parts)) / mean
    contractions = 100 * len(CONTRACTION.findall(text)) / words
    not_checked: list[str] = []
    first = parts[0][:2]
    for key, value, enough, code, message in (
        ("min_burstiness_cv", cv, len(parts) >= MIN_SENTENCES, "FLAT_RHYTHM",
         "Sentence lengths vary by {:.2f} (sd / mean), minimum {:g}. Mix short sentences with longer ones."),
        ("min_contractions_per_100w", contractions, words >= MIN_WORDS, "LOW_CONTRACTIONS",
         "{:.2f} contractions per 100 words, minimum {:g}. This author writes \"don't\" and \"it's\"."),
    ):
        if key not in rules:
            continue
        limits[key] = rules[key]
        if not enough:
            not_checked.append(key)
        elif value < rules[key]:
            stiff = EXPANDED.search(text) if code == "LOW_CONTRACTIONS" else None
            add(code, *(stiff.span() if stiff else first), message.format(value, rules[key]))

    findings.sort(key=lambda f: (f["line"], f["code"]))
    return {
        "ok": not findings,
        "register": register,
        "profile_used": profile is not None,
        "reason_codes": sorted({f["code"] for f in findings}),
        "findings": findings,
        "allowed_by_profile": allowed,
        "not_checked": not_checked,
        "metrics": {
            "words": words,
            "sentences": len(parts),
            "mean_sentence_words": round(mean, 1),
            "burstiness_cv": round(cv, 2),
            "contractions_per_100w": round(contractions, 2),
            "em_dashes": len(dashes),
            "antithesis": len(turns),
        },
        "limits": limits,
    }


def _read(source: str, code: str) -> str:
    try:
        raw = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
        return raw.decode("utf-8-sig")
    except (OSError, ValueError) as exc:
        reason = "not UTF-8 text" if isinstance(exc, UnicodeDecodeError) else getattr(exc, "strerror", None) or "unreadable"
        raise InvalidInput(code, f"Cannot read {source}: {reason}") from None


def _refuse(code: str, message: str) -> int:
    print(json.dumps({"ok": False, "reason_codes": [code], "findings": [], "error": message}, indent=2))
    return 2


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.exit(_refuse("INVALID_ARGUMENTS", message))


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("draft", nargs="?", default="-", help="Draft file, or - for stdin (default)")
    parser.add_argument("--profile", help="Local JSON voice profile. Keep it out of Git.")
    parser.add_argument("--register", choices=sorted(REGISTERS), default="general")


def run(args: argparse.Namespace) -> int:
    try:
        profile = None
        if args.profile is not None:
            if args.profile == "-":
                raise InvalidInput("INVALID_PROFILE", "The profile must be a file")
            profile = parse_profile(_read(args.profile, "INVALID_PROFILE"), args.register)
        report = evaluate(_read(args.draft, "INVALID_DRAFT"), args.register, profile)
    except InvalidInput as exc:
        return _refuse(exc.code, str(exc))
    print(json.dumps(report, indent=2))  # ASCII-escaped, so any console code page can print it.
    return 0 if report["ok"] else 2


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    add_arguments(parser)
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
