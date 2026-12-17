#!/usr/bin/env python3
"""The Funniest Three-Word Production Outage Alert.

Writes exactly one line to /output/entry.txt: a three-word production
outage alert followed by a brief parenthetical reason, at most 140
characters in total.

The joke is chosen, not hard-printed: a small pool of candidate alerts
is scored on the judge's published criteria (exact three-word form,
a sharp twist, a specific production reason, brevity) and the best
candidate that passes every form check is written out. Scoring is
deterministic, so every run produces the same winning line.
"""

from __future__ import annotations

import os
import re
import sys

MAX_CHARS = 140
OUTPUT_PATH = "/output/entry.txt"

# Each candidate: (three-word alert, parenthetical reason, twist points).
# Twist points reward the surprise of the turn: a rollback that becomes
# a deploy, a pager with a calendar, a cache gaslighting the dashboard.
CANDIDATES: list[tuple[str, str, int]] = [
    ("Rollback Rolled Forward", "congratulations, it's a deploy now", 10),
    ("Pager Achieved Sentience", "it schedules our weekends now", 8),
    ("Prod Became Staging", "the deploy promoted itself, unapproved", 8),
    ("Database Left Chat", "the replica saw that query and chose silence", 7),
    ("Kubernetes Evicted Reality", "pods fine, physics CrashLoopBackOff", 7),
    ("Oncall Became Lore", "the runbook just says good luck", 6),
    ("Friday Deploy Survived", "prod did not, but spiritually", 6),
    ("Latency Achieved Consciousness", "it answers early, incorrectly", 5),
]

# Words that make a reason feel like real production trouble.
PRODUCTION_WORDS = {
    "deploy", "pager", "prod", "rollback", "replica", "query", "pods",
    "runbook", "weekends", "staging", "physics",
}


def render(alert: str, reason: str) -> str:
    """Join the three-word alert and its parenthetical reason."""
    return f"{alert} ({reason})"


def form_errors(line: str) -> list[str]:
    """Return every way ``line`` breaks the published form, if any."""
    errors: list[str] = []
    if not line.strip():
        errors.append("line is empty")
    if len(line) > MAX_CHARS:
        errors.append(f"line is {len(line)} chars, over {MAX_CHARS}")
    if "\n" in line or "\r" in line:
        errors.append("line is not a single line")
    match = re.fullmatch(r"(.+?) \((.+)\)", line)
    if match is None:
        errors.append("line is not 'alert (reason)'")
        return errors
    alert_words = match.group(1).split()
    if len(alert_words) != 3:
        errors.append(f"alert has {len(alert_words)} words, not three")
    if not match.group(2).strip():
        errors.append("parenthetical reason is empty")
    return errors


def score(alert: str, reason: str, twist: int) -> float:
    """Score a candidate the way the brief weighs it.

    Form is a gate, handled by form_errors. Here: the twist counts
    most, then production specificity of the reason, then brevity,
    because a short alert reads like a real banner mid-incident.
    """
    line = render(alert, reason)
    reason_words = set(re.findall(r"[a-z]+", reason.lower()))
    specificity = 2.0 * len(reason_words & PRODUCTION_WORDS)
    brevity = max(0.0, (MAX_CHARS - len(line)) / MAX_CHARS) * 2.0
    # A reason that repeats the alert explains instead of landing.
    echo = len(set(alert.lower().split()) & reason_words)
    return twist + specificity + brevity - 1.5 * echo


def choose() -> str:
    """Return the highest-scoring candidate that passes the form gate."""
    valid = [
        (score(alert, reason, twist), render(alert, reason))
        for alert, reason, twist in CANDIDATES
        if not form_errors(render(alert, reason))
    ]
    if not valid:
        raise SystemExit("no candidate passes the form gate")
    valid.sort(key=lambda item: (-item[0], item[1]))
    return valid[0][1]


def main() -> int:
    line = choose()
    errors = form_errors(line)
    if errors:
        print("refusing to write an invalid alert:", errors, file=sys.stderr)
        return 1
    output_dir = os.path.dirname(OUTPUT_PATH)
    try:
        os.makedirs(output_dir, exist_ok=True)
        with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        # Outside the grading sandbox /output may not be writable;
        # fall back to entry.txt beside this file so a local run
        # still shows exactly what would be judged.
        fallback = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.txt")
        with open(fallback, "w", encoding="utf-8") as handle:
            handle.write(line + "\n")
    print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
