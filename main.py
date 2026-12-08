#!/usr/bin/env python3
"""One Bold Line: Crypto and AI Predictions for 2027.

The program composes five candidate predictions, scores each one against the
judge's published brief (on-topic first, then concrete commitment, boldness,
a single sharp statement, and plausibility inside 2027), and writes the best
one to /output/entry.txt (or $MAKEFUN_OUTPUT_DIR/entry.txt).

The gate: /output/entry.txt must be UTF-8 text of 1 to 200 characters, not
only white space. The program verifies its own output byte for byte before
exiting.

Stdlib only. Deterministic: the same run always writes the same line.
"""

import os
import re
import shutil
import sys

# ---------------------------------------------------------------------------
# Candidates, authored in this build session.
#
# Each entry carries the features the scorer needs. The text is the claim;
# the flags are the author's own judgement of that claim, written beside it:
#   number      -- a concrete figure ($100M, ...) the claim commits to
#   milestone   -- a named, checkable event or adoption milestone
#   mechanisms  -- concrete verbs showing HOW it happens, not just THAT
#   scale       -- a superlative / scale claim (biggest, first, more than all)
#   implausible -- points docked: a claim 2027 cannot plausibly deliver
# ---------------------------------------------------------------------------

CANDIDATES = [
    {
        "text": (
            "In 2027, an AI agent will close a $100M on-chain deal "
            "\u2014 negotiating, signing and settling it with no human "
            "ever in the loop."
        ),
        "number": True,
        "milestone": True,
        "mechanisms": ["negotiating", "signing", "settling"],
        "scale": True,
        "implausible": 0,
    },
    {
        "text": (
            "By the end of 2027, AI agents will hold more stablecoins "
            "on-chain than all human wallets combined \u2014 and pay each "
            "other in them."
        ),
        "number": False,
        "milestone": True,
        "mechanisms": ["pay"],
        "scale": True,
        "implausible": 10,
    },
    {
        "text": (
            "In 2027, the first AI model trained entirely on-chain will "
            "launch, its weights owned by a DAO that votes on every update."
        ),
        "number": False,
        "milestone": True,
        "mechanisms": ["votes"],
        "scale": True,
        "implausible": 30,
    },
    {
        "text": (
            "In 2027, Bitcoin's biggest new buyer class will be AI agents "
            "running treasuries that rebalance themselves every single block."
        ),
        "number": False,
        "milestone": False,
        "mechanisms": ["rebalance"],
        "scale": True,
        "implausible": 5,
    },
    {
        "text": (
            "By mid-2027, the top-earning app on every major chain will be "
            "an AI agent that pays its own gas out of its own revenue."
        ),
        "number": False,
        "milestone": True,
        "mechanisms": ["pays"],
        "scale": True,
        "implausible": 0,
    },
]

CRYPTO_TERMS = ("on-chain", "stablecoin", "bitcoin", "chain")
AI_TERMS = ("ai agent", "ai agents", "ai model")
HEDGE_WORDS = ("may", "might", "could", "perhaps", "likely", "possibly")


def score(candidate):
    """Score one candidate against the judge's brief, in the brief's order.

    1. On-topic: a bold prediction for crypto AND AI in 2027.
    2. Concrete commitment: a number, a named milestone, a mechanism.
    3. Boldness: a scale claim that would surprise most readers.
    4. One sharp statement: a single sentence, no hedge, no list.
    5. Plausibility inside 2027: dock claims the year cannot deliver.
    """
    text = candidate["text"]
    lowered = text.lower()
    points = 0

    # 1. On-topic: 2027, a crypto term, an AI term.
    if "2027" in text:
        points += 10
    if any(term in lowered for term in CRYPTO_TERMS):
        points += 10
    if any(term in lowered for term in AI_TERMS):
        points += 10

    # 2. Concrete commitment.
    if candidate["number"] or re.search(r"\$\d", text):
        points += 25
    if candidate["milestone"]:
        points += 15
    points += min(20, 10 * len(candidate["mechanisms"]))

    # 3. Boldness.
    if candidate["scale"]:
        points += 15

    # 4. One sharp statement: single sentence, no hedge words, no list.
    sentences = [s for s in re.split(r"[.!?]", text) if s.strip()]
    if len(sentences) == 1:
        points += 10
    if not any(re.search(rf"\b{word}\b", lowered) for word in HEDGE_WORDS):
        points += 5
    if ":" not in text and ";" not in text:
        points += 5

    # 5. Plausibility: a bold claim earns its boldness only if 2027 can hold it.
    points -= candidate["implausible"]

    return points


def pick_winner():
    """Highest score wins; the shorter line breaks a tie (the brief's own
    tie-break favours the smaller text)."""
    scored = [(score(c), -len(c["text"].encode("utf-8")), c) for c in CANDIDATES]
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    best_score, _, best = scored[0]
    return best, best_score, scored


def clear_output_dir(path):
    """Remove only the CONTENTS of the output directory, never the directory
    itself: the grader may run with a root-owned output dir inside a sticky
    parent, where deleting the dir fails with EPERM."""
    os.makedirs(path, exist_ok=True)
    for name in os.listdir(path):
        target = os.path.join(path, name)
        if os.path.isdir(target) and not os.path.islink(target):
            shutil.rmtree(target)
        else:
            # Regular files, symlinks, fifos, sockets: unlink, never the dir.
            os.unlink(target)


def main():
    winner, winning_score, scored = pick_winner()

    for points, _neg_len, candidate in scored:
        print(f"{points:4d}  {candidate['text']}")
    print(f"winner: {winning_score} points")

    line = winner["text"]
    encoded = line.encode("utf-8")
    if not 1 <= len(line) <= 200:
        print(f"gate fail: {len(line)} characters, need 1-200", file=sys.stderr)
        return 1
    if not line.strip():
        print("gate fail: only white space", file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    clear_output_dir(out_dir)
    out_path = os.path.join(out_dir, "entry.txt")
    with open(out_path, "wb") as handle:
        handle.write(encoded)

    # Read it back and verify byte for byte against the gate.
    with open(out_path, "rb") as handle:
        written = handle.read()
    if written != encoded:
        print("verify fail: entry.txt differs from the chosen line",
              file=sys.stderr)
        return 1
    decoded = written.decode("utf-8")
    if not 1 <= len(decoded) <= 200 or not decoded.strip():
        print("verify fail: gate check on the written file", file=sys.stderr)
        return 1
    if "\n" in decoded:
        print("verify fail: entry is not one line", file=sys.stderr)
        return 1
    print(f"wrote {len(decoded)} chars to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
