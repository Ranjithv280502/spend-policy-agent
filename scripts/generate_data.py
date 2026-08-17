"""Generate 300 employees, 500 expenses, and a 200-row held-out split."""

from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from servers.postgres_spend.db import SpendDB
from skills.spend_decision import PolicyEngine

ROOT = Path(__file__).resolve().parent.parent
FIRST = [
    "Ava", "Noah", "Mia", "Liam", "Zoe", "Ethan", "Ivy", "Owen", "Luna", "Kai",
    "Nora", "Leo", "Aria", "Eli", "Ruby", "Max", "Chloe", "Ian", "Hana", "Cole",
    "Sofia", "Ryan", "Elena", "Jude", "Maya", "Theo", "Pia", "Nico", "Iris", "Omar",
]
LAST = [
    "Chen", "Patel", "Nguyen", "Garcia", "Kim", "Silva", "Wright", "Hassan", "Park", "Diaz",
    "Singh", "Brooks", "Khan", "Rossi", "Okafor", "Berg", "Sato", "Novak", "Ali", "Costa",
    "Murray", "Vogel", "Rahman", "Frost", "Ibarra", "Walsh", "Nair", "Perez", "Olsen", "Shah",
]
DEPTS = ["Engineering", "Sales", "Finance", "Marketing", "Operations", "HR", "Legal"]
LEVELS = ["IC", "IC", "IC", "Manager", "Director"]


def _date(rng: random.Random) -> str:
    """Random business date in 2026 Q1."""
    start = date(2026, 1, 5)
    return (start + timedelta(days=rng.randint(0, 90))).isoformat()


def _emp(i: int, rng: random.Random) -> dict:
    """Build one synthetic employee record."""
    return {
        "id": f"EMP-{i:04d}",
        "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
        "department": rng.choice(DEPTS),
        "level": rng.choice(LEVELS),
        "manager_id": f"EMP-{(i % 40) + 1:04d}" if i > 40 else None,
    }


def _base(emp: dict, rng: random.Random, n: int) -> dict:
    """Shared expense fields filled by templates."""
    return {
        "id": f"EXP-{n:04d}",
        "employee_id": emp["id"],
        "currency": "USD",
        "expense_date": _date(rng),
        "submitted_days_after": rng.randint(1, 20),
        "receipt_present": True,
        "receipt_itemized": True,
        "alcohol_included": False,
        "alcohol_pct": 0.0,
        "vendor_approved": False,
        "metadata": {},
    }


def _templates_approve(rng: random.Random) -> list[callable]:
    """Templates that the policy engine should auto-approve (amount <= $500)."""

    def meal(req: dict) -> dict:
        req.update(category="meal", merchant="Cafe North", amount=round(rng.uniform(18, 72), 2),
                   description="Itemized individual lunch, no alcohol")
        return req

    def rideshare(req: dict) -> dict:
        req.update(category="rideshare", merchant="Lyft", amount=round(rng.uniform(16, 88), 2),
                   description="Airport rideshare to customer site")
        return req

    def peripheral(req: dict) -> dict:
        req.update(category="peripheral", merchant="CDW", amount=round(rng.uniform(28, 180), 2),
                   description="USB-C hub and standard webcam")
        req["metadata"] = {"luxury": False, "it_standard": True}
        return req

    def saas(req: dict) -> dict:
        req.update(category="software", merchant="Figma", amount=round(rng.uniform(49, 420), 2),
                   description="Approved vendor annual SaaS seat", vendor_approved=True)
        return req

    def hotel(req: dict) -> dict:
        nightly = round(rng.uniform(120, 249), 2)
        req.update(category="hotel", merchant="Hilton Garden", amount=nightly,
                   description="One domestic hotel night under cap")
        req["metadata"] = {"nightly_rate": nightly, "international": False}
        return req

    def air(req: dict) -> dict:
        req.update(category="airfare", merchant="United", amount=round(rng.uniform(180, 480), 2),
                   description="Round-trip economy airfare")
        req["metadata"] = {"cabin": "economy", "flight_hours": 4}
        return req

    def conference(req: dict) -> dict:
        req.update(category="conference", merchant="QCon", amount=round(rng.uniform(120, 480), 2),
                   description="Conference registration under $500")
        return req

    def team(req: dict) -> dict:
        per = round(rng.uniform(18, 48), 2)
        req.update(category="team_meal", merchant="Chipotle", amount=per,
                   description="Internal team lunch, no alcohol")
        req["metadata"] = {"per_person": per}
        return req

    def client(req: dict) -> dict:
        req.update(category="client_entertainment", merchant="Osteria", amount=round(rng.uniform(40, 140), 2),
                   description="Client dinner itemized, no alcohol")
        req["metadata"] = {"per_person": req["amount"], "client_entertainment": True}
        return req

    def small_meal(req: dict) -> dict:
        req.update(category="meal", merchant="Pret", amount=round(rng.uniform(8, 24), 2),
                   description="Coffee and sandwich under $25", receipt_itemized=False)
        return req

    return [meal, rideshare, peripheral, saas, hotel, air, conference, team, client, small_meal]


def _templates_escalate(rng: random.Random) -> list[callable]:
    """Templates the engine should escalate (human gate, docs, or ambiguity)."""

    def human_gate_saas(req: dict) -> dict:
        req.update(category="software", merchant="Datadog", amount=round(rng.uniform(520, 980), 2),
                   description="Approved observability SaaS above $500", vendor_approved=True)
        return req

    def software_1k(req: dict) -> dict:
        req.update(category="software", merchant="Salesforce", amount=round(rng.uniform(1100, 2400), 2),
                   description="Approved CRM renewal above $1000", vendor_approved=True)
        return req

    def laptop(req: dict) -> dict:
        req.update(category="laptop", merchant="Apple", amount=round(rng.uniform(900, 2400), 2),
                   description="MacBook request needs IT ticket")
        req["metadata"] = {"it_ticket": False}
        return req

    def unitemized(req: dict) -> dict:
        req.update(category="meal", merchant="Bistro", amount=round(rng.uniform(28, 70), 2),
                   description="Meal over $25 with total-only slip", receipt_itemized=False)
        return req

    def misc(req: dict) -> dict:
        req.update(category="miscellaneous", merchant="Amazon", amount=round(rng.uniform(40, 220), 2),
                   description="Unclear mixed supplies and snacks")
        return req

    def missing_receipt(req: dict) -> dict:
        req.update(category="rideshare", merchant="Uber", amount=round(rng.uniform(30, 90), 2),
                   description="Ground transport missing receipt", receipt_present=False)
        return req

    def pii_saas(req: dict) -> dict:
        req.update(category="software", merchant="AcmeCRM", amount=round(rng.uniform(80, 400), 2),
                   description="Approved SaaS storing PII without SEC-REV", vendor_approved=True)
        req["metadata"] = {"stores_pii": True, "sec_review": False}
        return req

    def conference_high(req: dict) -> dict:
        req.update(category="conference", merchant="AWS re:Invent", amount=round(rng.uniform(850, 1800), 2),
                   description="Conference registration above $800")
        return req

    def intl(req: dict) -> dict:
        req.update(category="airfare", merchant="Lufthansa", amount=round(rng.uniform(3600, 5200), 2),
                   description="International itinerary over $3500")
        req["metadata"] = {"cabin": "economy", "international": True, "flight_hours": 11}
        return req

    def alcohol_missing(req: dict) -> dict:
        req.update(category="client_entertainment", merchant="Wine Bar", amount=round(rng.uniform(80, 140), 2),
                   description="Client meal includes alcohol, share unknown", alcohol_included=True)
        req["metadata"] = {"client_entertainment": True, "alcohol_pct_missing": True, "per_person": req["amount"]}
        return req

    return [human_gate_saas, software_1k, laptop, unitemized, misc, missing_receipt, pii_saas, conference_high, intl, alcohol_missing]


def _templates_deny(rng: random.Random) -> list[callable]:
    """Clear violations used in the train/demo corpus (not the 200 held-out mix)."""

    def shadow_it(req: dict) -> dict:
        req.update(category="software", merchant="ShadowAI", amount=round(rng.uniform(400, 2400), 2),
                   description="Unapproved SaaS / shadow IT", vendor_approved=False)
        return req

    def meal_over(req: dict) -> dict:
        req.update(category="meal", merchant="Steakhouse", amount=round(rng.uniform(80, 140), 2),
                   description="Individual dinner over $75 cap")
        return req

    def booze(req: dict) -> dict:
        req.update(category="meal", merchant="Pub", amount=round(rng.uniform(30, 70), 2),
                   description="Individual meal with alcohol", alcohol_included=True, alcohol_pct=0.4)
        return req

    def commute(req: dict) -> dict:
        req.update(category="commute", merchant="Metro", amount=round(rng.uniform(12, 40), 2),
                   description="Home to office commuting")
        req["metadata"] = {"personal_commute": True}
        return req

    def late(req: dict) -> dict:
        req.update(category="meal", merchant="Cafe", amount=32.0, submitted_days_after=75,
                   description="Lunch submitted 75 days late")
        return req

    def hotel_over(req: dict) -> dict:
        req.update(category="hotel", merchant="Four Seasons", amount=420.0,
                   description="Domestic hotel over $250 nightly cap")
        req["metadata"] = {"nightly_rate": 420.0, "international": False, "city_exception": False}
        return req

    def bizclass(req: dict) -> dict:
        req.update(category="airfare", merchant="Delta", amount=1800.0,
                   description="Business class on a 3-hour flight")
        req["metadata"] = {"cabin": "business", "flight_hours": 3, "vp_preapproved": False}
        return req

    def luxury(req: dict) -> dict:
        req.update(category="peripheral", merchant="Bose", amount=349.0,
                   description="Luxury headphones not on IT catalog")
        req["metadata"] = {"luxury": True, "it_standard": False}
        return req

    def spa(req: dict) -> dict:
        req.update(category="spa", merchant="Hotel Spa", amount=90.0, description="Spa charge on hotel folio")
        req["metadata"] = {"prohibited": True}
        return req

    def team_alc(req: dict) -> dict:
        req.update(category="team_meal", merchant="Brewery", amount=45.0,
                   description="Team meal with alcohol", alcohol_included=True)
        req["metadata"] = {"per_person": 45.0}
        return req

    return [shadow_it, meal_over, booze, commute, late, hotel_over, bizclass, luxury, spa, team_alc]


def _fill(n: int, emp: dict, rng: random.Random, fn, engine: PolicyEngine, expect: str) -> dict:
    """Apply a template and stamp ground_truth from the policy engine."""
    row = fn(_base(emp, rng, n))
    meta = row.get("metadata") or {}
    merged = {**row, **meta}
    verdict = engine.decide(merged)
    row["ground_truth"] = verdict.decision
    row["ground_truth_clause"] = verdict.cited_clause
    if verdict.decision != expect:
        row["ground_truth"] = verdict.decision
    return row


def generate(seed: int = 42) -> dict:
    """Write JSON + SQLite for 300 employees and 500 expenses."""
    rng = random.Random(seed)
    engine = PolicyEngine()
    employees = [_emp(i, rng) for i in range(1, 301)]
    approve_fns = _templates_approve(rng)
    escalate_fns = _templates_escalate(rng)
    deny_fns = _templates_deny(rng)

    expenses: list[dict] = []
    n = 1

    def take(count: int, fns: list, expect: str, split: str) -> None:
        nonlocal n
        i = 0
        guard = 0
        while i < count and guard < count * 20:
            guard += 1
            emp = employees[(n - 1) % len(employees)]
            row = _fill(n, emp, rng, rng.choice(fns), engine, expect)
            if row["ground_truth"] != expect:
                continue
            row["split"] = split
            expenses.append(row)
            n += 1
            i += 1
        if i < count:
            raise RuntimeError(f"Could only generate {i}/{count} {expect} rows for {split}")

    take(144, approve_fns, "approve", "heldout")
    take(56, escalate_fns, "escalate", "heldout")
    take(120, approve_fns, "approve", "train")
    take(80, escalate_fns, "escalate", "train")
    take(100, deny_fns, "deny", "train")

    heldout = [e for e in expenses if e["split"] == "heldout"]
    out_emp = ROOT / "data" / "synthetic" / "employees.json"
    out_exp = ROOT / "data" / "synthetic" / "expense_requests.json"
    out_hold = ROOT / "data" / "eval" / "heldout.json"
    out_emp.parent.mkdir(parents=True, exist_ok=True)
    out_hold.parent.mkdir(parents=True, exist_ok=True)
    out_emp.write_text(json.dumps(employees, indent=2), encoding="utf-8")
    out_exp.write_text(json.dumps(expenses, indent=2), encoding="utf-8")
    out_hold.write_text(json.dumps(heldout, indent=2), encoding="utf-8")

    db = SpendDB(ROOT / "data" / "spend.sqlite")
    for emp in employees:
        db.upsert_employee(emp)
    for row in expenses:
        db.upsert_expense(row)

    summary = {
        "employees": len(employees),
        "expenses": len(expenses),
        "heldout": len(heldout),
        "heldout_approve": sum(1 for e in heldout if e["ground_truth"] == "approve"),
        "heldout_escalate": sum(1 for e in heldout if e["ground_truth"] == "escalate"),
        "heldout_deny": sum(1 for e in heldout if e["ground_truth"] == "deny"),
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    generate()
