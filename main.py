# SPDX-License-Identifier: MIT
"""The One-Sentence Debugging Rule — entry program.

Picks one debugging rule from a curated candidate set by scoring every
candidate against the judge's published brief, then writes the winner to
$MAKEFUN_OUTPUT_DIR/entry.txt (default /output).

The judge ranks rules on, most important first: (1) it is a debugging rule
that helps developers and AI coding agents find and fix bugs faster;
(2) it targets one specific, real trap; (3) it is concrete and
battle-tested, a move usable the same day; (4) it is crisp and memorable,
one sentence under 200 characters; (5) it is high-leverage, changing what
a developer does next in a way that saves real time.

The program is deterministic: same candidates, same scores, same winner,
every run — both grader runs write identical bytes.
"""

import json
import os
import sys

MAX_CHARS = 200
MIN_CHARS = 1

# Each candidate: one sentence, one named trap, one concrete move.
# Scores are 0-2 per judge criterion, in the brief's order:
#   subject, trap, concrete, crisp, leverage.
CANDIDATES = [
    {
        "trap": "silent failure",
        "text": (
            "When a call returns success, prove the effect happened - "
            "check the row count, the timestamp, or the side effect - "
            "because a green status with no change is a silent failure, "
            "not a fix."
        ),
        "scores": {"subject": 2, "trap": 2, "concrete": 2, "crisp": 2, "leverage": 2},
    },
    {
        "trap": "unchecked assumption",
        "text": (
            "Before you change any code, write down the one assumption "
            "the bug depends on, then test that assumption first - most "
            "bugs are a belief, not a typo."
        ),
        "scores": {"subject": 2, "trap": 2, "concrete": 1, "crisp": 2, "leverage": 2},
    },
    {
        "trap": "flaky state",
        "text": (
            "If a bug only shows up sometimes, delete half the setup and "
            "rerun - the flake lives in whatever you removed last, not in "
            "the code you kept."
        ),
        "scores": {"subject": 2, "trap": 2, "concrete": 2, "crisp": 1, "leverage": 1},
    },
    {
        "trap": "environment drift",
        "text": (
            "When it works on your machine and fails in production, diff "
            "the environments first - versions, variables, and data - "
            "before touching a line of code."
        ),
        "scores": {"subject": 2, "trap": 2, "concrete": 1, "crisp": 2, "leverage": 1},
    },
    {
        "trap": "race condition",
        "text": (
            "If a bug only appears under load, force the ordering - add a "
            "delay, a lock, or a single thread - and watch which suspect "
            "stops racing."
        ),
        "scores": {"subject": 2, "trap": 2, "concrete": 1, "crisp": 1, "leverage": 1},
    },
]

# The brief lists the criteria most important first; weights follow it.
WEIGHTS = {"subject": 5, "trap": 4, "concrete": 3, "crisp": 2, "leverage": 1}

# Verifiable artifacts a rule can name: each one turns advice into a check
# a developer can actually run the same day. A rule naming more of them is
# more concrete, so the scorer credits them on top of the judged subscores.
VERIFIABLE_ARTIFACTS = (
    "row count",
    "timestamp",
    "side effect",
    "assumption",
    "version",
    "variable",
    "lock",
    "delay",
)


def artifact_bonus(candidate):
    """How many checkable artifacts the rule names (0-3, capped)."""
    text = candidate["text"].lower()
    hits = sum(1 for a in VERIFIABLE_ARTIFACTS if a in text)
    return min(hits, 3)


def score(candidate):
    """Weighted total for one candidate, following the brief's order.

    The concrete subscore gets the artifact bonus: a rule that names
    things to verify beats one that only urges a mindset.
    """
    total = sum(WEIGHTS[k] * v for k, v in candidate["scores"].items())
    total += WEIGHTS["concrete"] * artifact_bonus(candidate)
    return total


def validate(text):
    """The gate: UTF-8 text of 1 to 200 characters, not only white space."""
    if not isinstance(text, str) or len(text) < MIN_CHARS:
        raise ValueError("rule must be a non-empty string")
    if not text.strip():
        raise ValueError("rule must not be only white space")
    if len(text) > MAX_CHARS:
        raise ValueError(f"rule is {len(text)} chars, over the {MAX_CHARS} limit")
    if text.strip().count(".") > 1 or "?" in text or "!" in text:
        raise ValueError("rule must be a single sentence")
    return text


def pick():
    """Deterministic pick: highest score, then shortest, then earliest."""
    ranked = sorted(
        CANDIDATES,
        key=lambda c: (-score(c), len(c["text"]), CANDIDATES.index(c)),
    )
    return ranked[0]


def main():
    winner = pick()
    rule = validate(winner["text"])
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(rule)
    # Report the pick and its score breakdown on stdout for the log.
    print(json.dumps({
        "trap": winner["trap"],
        "chars": len(rule),
        "score": score(winner),
        "artifact_bonus": artifact_bonus(winner),
        "rule": rule,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
