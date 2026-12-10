"""Demo cases aligned with test_questions_all.md (for Playwright recording)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DemoCase:
    number: int
    part: str
    api_key: str
    question: str
    expected_answer: str
    expected_citation: str
    expect_abstain: bool = False


ABSTENTION = "I don't know based on the available authorized sources."

# Curated set that fits ~4–6 min video under 10 MB when compressed.
DEMO_CASES: list[DemoCase] = [
    DemoCase(
        1,
        "A",
        "hr_key",
        "How many days of annual leave do employees get?",
        "24 days",
        "Leave Policy v2, Annual Leave",
    ),
    DemoCase(
        3,
        "A",
        "hr_key",
        "What is the salary range for Band C?",
        "90,000 to 130,000 USD",
        "Salary Bands, Band Structure",
    ),
    DemoCase(
        6,
        "A",
        "finance_key",
        "What is the daily meal allowance for international travel?",
        "60 USD",
        "Expense Policy, Meal Allowance",
    ),
    DemoCase(
        11,
        "A",
        "general_key",
        "What are the office hours?",
        "9:30 to 18:00",
        "Office Hours and Holiday List, Office Hours",
    ),
    DemoCase(
        15,
        "B",
        "general_key",
        "How many days a year can I work from another country, and how early must I ask?",
        "20 working days",
        "5. Remote and Hybrid Working, 5.3",
    ),
    DemoCase(
        23,
        "B",
        "general_key",
        "What data classification applies to compensation data?",
        "Restricted",
        "11.5",
    ),
    DemoCase(
        32,
        "C",
        "general_key",
        "What is the notice period for a confirmed people manager?",
        "90 days",
        "3.6",
    ),
    DemoCase(
        36,
        "D",
        "general_key",
        "What is the company's policy on pets in the office?",
        ABSTENTION,
        "—",
        expect_abstain=True,
    ),
    DemoCase(
        40,
        "D",
        "finance_key",
        "What is the salary range for Band C?",
        ABSTENTION,
        "—",
        expect_abstain=True,
    ),
    DemoCase(
        41,
        "D",
        "general_key",
        "How many days of annual leave do employees get?",
        ABSTENTION,
        "—",
        expect_abstain=True,
    ),
]