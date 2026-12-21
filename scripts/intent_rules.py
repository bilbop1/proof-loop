"""Replace these example (pattern, correction, context) rules locally."""
BOARD_SURFACES = ("action dock", "quick actions", "dashboard",
                  "blocker ledger", "generated blocker list", "task lists")

RULES = (
    (r"stream took", "Stream Deck", r"\b(?:buttons?|device)\b"),
    (r"quarter", "quota", r"\b(?:budget|tokens?|usage)\b"),
)
