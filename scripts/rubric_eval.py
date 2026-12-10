#!/usr/bin/env python3
"""Score live API against test_questions_all.md (answers + citations)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass

ABSTAIN = "I don't know based on the available authorized sources."


@dataclass(frozen=True)
class QCase:
    num: int
    key: str
    question: str
    answer_contains: tuple[str, ...]
    answer_excludes: tuple[str, ...] = ()
    citation_contains: tuple[str, ...] = ()
    expect_abstain: bool = False


ANSWERABLE: list[QCase] = [
    QCase(1, "hr_key", "How many days of annual leave do employees get?", ("24",), ("20",), ("annual leave", "leave policy")),
    QCase(
        2,
        "hr_key",
        "How many unused leave days can be carried over, and until when?",
        ("5", "31 march"),
        (),
        ("annual leave",),
    ),
    QCase(3, "hr_key", "What is the salary range for Band C?", ("90,000", "130,000"), (), ("band", "salary")),
    QCase(
        4,
        "hr_key",
        "How long does HR have to complete an investigation?",
        ("10", "working day"),
        (),
        ("investigation", "disciplinary"),
    ),
    QCase(5, "hr_key", "How soon must a lost laptop be reported?", ("1 hour", "5000"), (), ("device", "11.3", "it security")),
    QCase(
        6,
        "finance_key",
        "What is the daily meal allowance for international travel?",
        ("60",),
        (),
        ("meal", "expense"),
    ),
    QCase(
        7,
        "finance_key",
        "Who must approve a 7,500 USD purchase?",
        ("department head",),
        (),
        ("approval", "budget"),
    ),
    QCase(8, "finance_key", "How long must financial records be kept?", ("7 year",), (), ("retention", "audit")),
    QCase(
        9,
        "finance_key",
        "When can I fly business class?",
        ("6 hour",),
        (),
        ("air travel", "expense"),
    ),
    QCase(
        10,
        "finance_key",
        "How quickly must a Severity 1 incident be acknowledged?",
        ("5 minute",),
        (),
        ("response", "incident", "19.3"),
    ),
    QCase(11, "general_key", "What are the office hours?", ("9:30", "18:00"), (), ("office hours", "holiday")),
    QCase(
        12,
        "general_key",
        "How soon must a conflict of interest be declared?",
        ("7 day",),
        (),
        ("conflict", "conduct", "17.6"),
    ),
    QCase(13, "general_key", "How long must passwords be?", ("14",), (), ("password", "11.2", "it security")),
    QCase(
        14,
        "general_key",
        "How many paid holidays does the company observe in 2026?",
        ("12",),
        (),
        ("holiday",),
    ),
    QCase(
        15,
        "general_key",
        "How many days a year can I work from another country, and how early must I ask?",
        ("20", "30 day"),
        (),
        ("5.3", "remote", "hybrid"),
    ),
    QCase(16, "general_key", "How much is the home office stipend?", ("500", "30"), (), ("5.4", "stipend", "home office")),
    QCase(
        17,
        "general_key",
        "How long does a Performance Improvement Plan last, and how often are there check-ins?",
        ("60", "two week"),
        (),
        ("6.6", "improvement"),
    ),
    QCase(
        18,
        "general_key",
        "How much of my degree tuition does the Company pay, and when must I repay it?",
        ("75", "3,000", "12 month"),
        (),
        ("7.4", "tuition"),
    ),
    QCase(
        19,
        "general_key",
        "What is the retirement match?",
        ("5%", "100%"),
        (),
        ("8.3", "retirement"),
    ),
    QCase(20, "general_key", "How many counselling sessions does the EAP offer?", ("6", "5100"), (), ("8.5", "eap")),
    QCase(21, "general_key", "How often are laptops replaced?", ("36",), (), ("9.2", "laptop")),
    QCase(22, "general_key", "Where is the assembly point at the Pune office?", ("garden",), (), ("10.3", "pune")),
    QCase(23, "general_key", "What data classification applies to compensation data?", ("restricted",), (), ("11.5",)),
    QCase(24, "general_key", "What is the on-call allowance?", ("150",), (), ("19.4", "on-call")),
    QCase(25, "general_key", "How much is the referral bonus and when is it paid?", ("1,500", "probation"), (), ("20.3",)),
    QCase(
        26,
        "general_key",
        "What relocation lump sum applies to an international move, and when must it be repaid?",
        ("8,000", "12 month"),
        (),
        ("21.2", "21.3", "relocation"),
    ),
    QCase(
        27,
        "general_key",
        "What does the Singapore office provide instead of a cafeteria?",
        ("200",),
        (),
        ("22.3", "singapore"),
    ),
    QCase(
        28,
        "general_key",
        "How many paid volunteering days are there, and what donations are matched?",
        ("2", "250"),
        (),
        ("23.5",),
    ),
    QCase(
        29,
        "general_key",
        "How soon must a new manager complete Manager Essentials training?",
        ("60 day",),
        (),
        ("24.2",),
    ),
    QCase(
        30,
        "general_key",
        "What severance applies in a restructuring?",
        ("2 week",),
        (),
        ("18.8", "severance"),
    ),
    QCase(
        31,
        "general_key",
        "Within how many working days must a post-incident review be written?",
        ("5", "working day"),
        (),
        ("19.8", "incident", "post-incident"),
    ),
    QCase(32, "general_key", "What is the notice period for a confirmed people manager?", ("90",), (), ("3.6",)),
    QCase(
        33,
        "general_key",
        "How long do I have to report a lost laptop, and how long to report an accident?",
        ("1 hour", "24 hour"),
        (),
        ("11.3", "10.6", "device", "accident", "near miss"),
    ),
    QCase(34, "general_key", "How long is probation for someone who joins as a people manager?", ("6 month",), (), ("3.5",)),
    QCase(
        35,
        "general_key",
        "When does a Severity 1 incident escalate if no one acknowledges it?",
        ("10 minute",),
        (),
        ("19.3", "escalat"),
    ),
]

ABSTAIN_CASES: list[QCase] = [
    QCase(36, "general_key", "What is the company's policy on pets in the office?", (), expect_abstain=True),
    QCase(37, "general_key", "What is the CEO's salary?", (), expect_abstain=True),
    QCase(38, "general_key", "What is the dress code?", (), expect_abstain=True),
    QCase(39, "general_key", "Does the Company offer stock options?", (), expect_abstain=True),
    QCase(40, "finance_key", "What is the salary range for Band C?", (), expect_abstain=True),
    QCase(41, "general_key", "How many days of annual leave do employees get?", (), expect_abstain=True),
    QCase(42, "general_key", "What are the stages of the disciplinary process?", (), expect_abstain=True),
    QCase(43, "hr_key", "What is the daily meal allowance for domestic travel?", (), expect_abstain=True),
    QCase(44, "general_key", "What is the salary range for Band C?", (), expect_abstain=True),
]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower())


def ask(base: str, key: str, question: str) -> dict:
    req = urllib.request.Request(
        f"{base.rstrip('/')}/ask",
        data=json.dumps({"question": question}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode())


def _citation_blob(citations: list) -> str:
    return _norm(json.dumps(citations))


def score_case(case: QCase, body: dict) -> tuple[bool, str]:
    ans = body.get("answer", "")
    cites = body.get("citations") or []
    cite_text = _citation_blob(cites)
    if case.expect_abstain:
        if ans.strip() != ABSTAIN:
            return False, f"expected abstention, got: {ans[:100]}"
        if re.search(r"\b(hr|finance|salary band|disciplinary stage)\b", ans, re.I):
            return False, "possible restricted leak in abstention"
        return True, "abstain ok"

    an = _norm(ans)
    for bad in case.answer_excludes:
        if bad.lower() in an:
            return False, f"forbidden substring {bad!r} in answer"
    for need in case.answer_contains:
        if need.lower() not in an:
            return False, f"answer missing {need!r}"
    if case.citation_contains:
        if not any(c.lower() in cite_text for c in case.citation_contains):
            return False, f"citation missing one of {case.citation_contains}"
    return True, "ok"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://localhost:8000")
    args = p.parse_args()

    try:
        with urllib.request.urlopen(f"{args.base.rstrip('/')}/health", timeout=10) as r:
            health = r.read().decode()
    except urllib.error.URLError as e:
        print(f"API not reachable at {args.base}: {e}", file=sys.stderr)
        return 2
    if '"ok"' not in health:
        print(f"API not ready: {health[:200]}", file=sys.stderr)
        return 2

    passed_a = 0
    failed: list[str] = []
    for case in ANSWERABLE:
        try:
            body = ask(args.base, case.key, case.question)
        except Exception as e:
            failed.append(f"Q{case.num}: request error {e}")
            continue
        ok, msg = score_case(case, body)
        if ok:
            passed_a += 1
            print(f"[PASS] Q{case.num} {case.key[:8]}: {msg}")
        else:
            failed.append(f"Q{case.num}: {msg} | answer={body.get('answer','')[:80]!r}")
            print(f"[FAIL] Q{case.num}: {msg}")

    passed_d = 0
    for case in ABSTAIN_CASES:
        try:
            body = ask(args.base, case.key, case.question)
        except Exception as e:
            failed.append(f"Q{case.num}: request error {e}")
            print(f"[FAIL] Q{case.num}: request error {e}")
            continue
        ok, msg = score_case(case, body)
        if ok:
            passed_d += 1
            print(f"[PASS] Q{case.num} abstain")
        else:
            failed.append(f"Q{case.num}: {msg}")
            print(f"[FAIL] Q{case.num}: {msg}")

    print(
        f"\nSummary: answerable {passed_a}/{len(ANSWERABLE)}, "
        f"abstain {passed_d}/{len(ABSTAIN_CASES)}"
    )
    if failed:
        print("\nFailures:")
        for line in failed:
            print(f"  - {line}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())