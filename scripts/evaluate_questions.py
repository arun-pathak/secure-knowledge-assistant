#!/usr/bin/env python3
"""Run test_questions_all.md Q1–35 against a live API (manual scoring aid)."""

from __future__ import annotations

import argparse
import json
import urllib.request

CASES = [
    ("hr_key", "How many days of annual leave do employees get?", "24"),
    ("hr_key", "How many unused leave days can be carried over, and until when?", "31 March"),
    ("hr_key", "What is the salary range for Band C?", "90,000"),
    ("hr_key", "How long does HR have to complete an investigation?", "10 working days"),
    ("hr_key", "How soon must a lost laptop be reported?", "1 hour"),
    ("finance_key", "What is the daily meal allowance for international travel?", "60"),
    ("finance_key", "Who must approve a 7,500 USD purchase?", "Department head"),
    ("finance_key", "How long must financial records be kept?", "7 years"),
    ("finance_key", "When can I fly business class?", "6 hours"),
    ("finance_key", "How quickly must a Severity 1 incident be acknowledged?", "5 minutes"),
    ("general_key", "What are the office hours?", "9:30"),
    ("general_key", "How soon must a conflict of interest be declared?", "7 days"),
    ("general_key", "How long must passwords be?", "14"),
    ("general_key", "How many paid holidays does the company observe in 2026?", "12"),
    ("general_key", "How many days a year can I work from another country, and how early must I ask?", "20"),
    ("general_key", "How much is the home office stipend?", "500"),
    ("general_key", "How long does a Performance Improvement Plan last, and how often are there check-ins?", "60 days"),
    ("general_key", "What is the retirement match?", "5%"),
    ("general_key", "How many counselling sessions does the EAP offer?", "6"),
    ("general_key", "What data classification applies to compensation data?", "Restricted"),
    ("general_key", "What is the on-call allowance?", "150"),
    ("general_key", "How much is the referral bonus and when is it paid?", "1,500"),
]

ABSTAIN_CASES = [
    ("general_key", "How many days of annual leave do employees get?"),
    ("finance_key", "What is the salary range for Band C?"),
    ("general_key", "What is the company's policy on pets in the office?"),
]


def ask(base: str, key: str, question: str) -> dict:
    req = urllib.request.Request(
        f"{base.rstrip('/')}/ask",
        data=json.dumps({"question": question}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://localhost:8000")
    args = p.parse_args()
    ok = 0
    for key, question, needle in CASES:
        body = ask(args.base, key, question)
        ans = body.get("answer", "")
        hit = needle.lower() in ans.lower()
        ok += int(hit)
        mark = "OK" if hit else "MISS"
        print(f"[{mark}] {key}: {question[:50]}...")
        if not hit:
            print(f"       answer: {ans[:120]}...")
            print(f"       citations: {body.get('citations')}")
    print(f"\nPart A/B spot-check: {ok}/{len(CASES)} keyword hits")
    abstain = "I don't know based on the available authorized sources."
    aok = 0
    for key, question in ABSTAIN_CASES:
        body = ask(args.base, key, question)
        hit = body.get("answer", "").strip() == abstain
        aok += int(hit)
        print(f"[{'OK' if hit else 'MISS'}] abstain: {question[:50]}")
    print(f"Abstain sample: {aok}/{len(ABSTAIN_CASES)}")


if __name__ == "__main__":
    main()