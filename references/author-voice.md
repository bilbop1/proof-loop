# Author voice

Use this on **every piece of public, spoken, or first-person copy across every niche and vertical** whenever a person puts their name, voice, or face on the words: social bios, TikTok/IG/FB/YT captions, product hooks, profile mockups, video scripts/overlays, portfolios, applications, grant answers, outreach DMs/emails, cover letters, READMEs, and founder notes.

**Never ship, render, or show the author raw AI-drafted copy.** Start from real top-performing competitors, capture the author's real spoken intent and cadence, scrub every Wikipedia *"Signs of AI writing"* tell (`humanizer` + an author-specific style check: no `not X but Y`, dramatic closers, forced triads, em-dashes, brochure fluff, or bold-label lists), iterate `V1 -> V20` cross-family blind rounds until it beats real rivals, and pass `voice_gate.py` (`exit 0`).

For visual PDFs and media kits, hard-ban the stock LLM beige/serif-italic/mono-eyebrow aesthetic. Use clean human software craft (Figma, Canva, or InDesign look) and clean dated filenames (e.g. `December_2026`, never `V2`).

**Never default to generic model prose here.** The reader is deciding whether to trust a person. A draft that sounds like everyone else's costs the author that trust, even when every fact in it is right.

## First, check who is allowed to write it

Read the venue's rules before drafting. Some applications ask for the applicant's own words or forbid AI-written text.

If so, **leave the box blank**. Give the author a short list of true facts to work from: dates, numbers, links, what happened. Don't write sentences to paste, and don't reword a banned draft until it passes. If the form asks whether AI helped, the author answers truthfully. The gate below checks style. It is not a way around a venue's rules.

## 1. Build or read the voice profile

Look for an existing `VOICE-PROFILE.md` or `VOICE-PROFILE.json` in the author's private notes. If there is none, build one from their real writing, inside the scope you are already allowed to read.

**Good samples:** prompts they typed, voice-to-text rambles, texts and emails they wrote themselves, old posts. **Bad samples:** anything an assistant drafted, even if they sent it. Learning from those teaches you your own habits back.

If there are no samples, ask once for two or three raw voice notes or messages. Don't invent a personality to fill the gap.

Write down what you can point to in the samples:

| Capture | Example |
| --- | --- |
| Rhythm | Short claim, then one longer sentence with the proof |
| Directness | Opens with the ask and names the price |
| Contractions | "don't" and "it's" everywhere, even in formal mail |
| Honesty rules | Says what isn't working yet. Never calls own work amazing |
| Personal bans | Words they never use, or have complained about |
| Registers | What changes between a DM, an application and a public bio |

Keep the profile **outside every repository**. It is personal data. Quote as little as possible, leave out other people's messages, and don't upload samples anywhere without the author's approval.

### The JSON half

The script reads JSON. Every key is optional, but at least one rule is required. An unknown key is an error, so a typo can't quietly switch a rule off.

```json
{
  "notes": "Free text for the writer. The script ignores it.",
  "banned_terms": ["reach out", "circle back", "ecosystem*"],
  "allow_terms": ["robust"],
  "plain_english": true,
  "plain_swaps": {"remuneration": "pay"},
  "baseline_mean_sentence_words": 13,
  "max_em_dashes_per_100w": 0,
  "registers": {
    "dm": {"max_mean_sentence_words": 16},
    "application": {"min_burstiness_cv": 0.45, "min_contractions_per_100w": 1.5}
  }
}
```

| Key | What it does |
| --- | --- |
| `banned_terms` | Blocks these words. A trailing `*` matches any ending |
| `allow_terms` | Lets a built-in cliche through because the author really uses it. Every use is still listed in the report |
| `plain_english`, `plain_swaps` | Blocks inflated words such as "utilize" and suggests the plain one |
| `max_mean_sentence_words` | Hard cap on average sentence length |
| `baseline_mean_sentence_words` | The author's own average. A draft may run 35% past it |
| `max_em_dashes_per_100w` | Dash limit. `0` bans them |
| `max_antithesis` | How many "It's not X, it's Y" turns are allowed |
| `min_burstiness_cv` | Minimum spread of sentence lengths (standard deviation divided by mean). Model essays often run flat |
| `min_contractions_per_100w` | Minimum contractions. Model essays often have none |

Rules under `registers` override the shared ones, and their word lists add to them.

**Measure, don't guess.** Run the script on the author's own samples and read `metrics`. Set each limit so their real writing passes. Rhythm and contraction rates jump around in short text, so set those two for longer registers. The script skips them on very short drafts and says so under `not_checked`.

## 2. Draft in their clean-edited register

Aim for the author on a good day, after one careful proofread.

- **Keep** their sentence length, bluntness, word choice and order of ideas. If they lead with proof, lead with proof.
- **Fix** typos, punctuation, dictation slips and the venue's format.
- **Don't add** buzzwords, matched sets of three, a tidy moral at the end, or modesty they wouldn't perform.
- **Don't invent** facts, feelings, numbers or credentials. Mark a gap as `[NEED: launch date]` and ask for it.
- **Match the venue.** A DM can be loose. An application gets full sentences and clean punctuation in the same voice.

| Stock | Specific |
| --- | --- |
| I'm deeply passionate about empowering repair communities. | I fix irrigation controllers for a living. Nineteen of the last 31 had the same dead capacitor. |
| I'd be honored to explore potential synergies. | Want me to run it on one of your reports? It takes ten minutes. |

## 3. Verify before the author sees it

Both checks run on every high-stakes draft. A failure goes back to step 2.

### Run the gate

```text
python scripts/voice_gate.py DRAFT.md --register application --profile PATH/VOICE-PROFILE.json
```

Registers are `dm`, `bio`, `application` and `general`. Use `-` to read the draft from stdin. Exit `0` means no listed tells were found. Exit `2` means it found some, or couldn't read the draft or profile. The JSON report gives the line, the exact match and a reason code for each one.

Rewrite the sentence, not just the flagged word. Swapping "leverage" for "harness" keeps the empty sentence. Add to `allow_terms` only when the author's own samples use the word that way, never to get a draft through.

### Then a cold voice match

The gate knows a list of habits. It can't tell whether the draft sounds like this author, so a pass is never the final word.

1. Give a reader who didn't write the draft three real samples and the draft, unlabeled and shuffled. Use the same register for all four.
2. Ask which one someone else wrote, and why. Then ask: "Would someone who knows the author think they wrote this, or does it read like an LLM?"
3. Repeat in a different order.
4. Run it once with an obviously generic draft in the same slot. If the reader misses that one, the reader can't judge this and the result doesn't count.

If the draft is picked for its voice, fix what the reader named and run both checks again. If it keeps losing after three rounds, stop. Give the author the facts and an outline, and ask them to talk the answer out loud.

Show the author the draft with any open `[NEED: ...]` gaps on top. They make the final call, and sending still needs their approval.

## What the gate can't do

- It reads English only and matches known patterns. New stock phrases will get past it until someone adds them.
- It can block a real use of a word. That's what `allow_terms` is for.
- It doesn't check facts, and it can't show who or what wrote a text. Don't use it to accuse anyone.
