"""Deterministic policy matcher used for ground truth and mock reasoning."""

from __future__ import annotations

from typing import Any

from skills.spend_decision.schema import SpendDecision

HUMAN_GATE = 500.0
CONFIDENCE_OK = 0.92
CONFIDENCE_ESC = 0.62


class PolicyEngine:
    """Apply handbook hard rules; prefer escalate over guess."""

    def __init__(self, human_gate_amount: float = HUMAN_GATE, confidence_threshold: float = 0.75):
        self.human_gate_amount = human_gate_amount
        self.confidence_threshold = confidence_threshold

    def decide(self, request: dict[str, Any], retrieved_clause_ids: list[str] | None = None) -> SpendDecision:
        """Return approve/deny/escalate from request fields and optional retrieved clauses."""
        amount = float(request.get("amount") or 0)
        category = str(request.get("category") or "").lower()
        meta = request.get("metadata") if isinstance(request.get("metadata"), dict) else {}
        verdict, clause, reason, confidence = self._classify(request, category, amount, meta)
        if verdict == "approve" and amount > self.human_gate_amount:
            verdict, clause, reason, confidence = (
                "escalate",
                "POL-GEN-04",
                f"Amount ${amount:.2f} exceeds ${self.human_gate_amount:.0f} human gate",
                CONFIDENCE_OK,
            )
        if retrieved_clause_ids is not None and verdict != "escalate":
            if clause not in retrieved_clause_ids and not any(clause in c for c in retrieved_clause_ids):
                verdict, clause, reason, confidence = (
                    "escalate",
                    clause or "POL-ESC-01",
                    "Retrieved chunks did not contain the matched clause; abstain",
                    CONFIDENCE_ESC,
                )
        human_gate = verdict == "escalate" and (
            amount > self.human_gate_amount or clause == "POL-GEN-04"
        )
        return SpendDecision(
            decision=verdict,  # type: ignore[arg-type]
            cited_clause=clause,
            confidence=confidence,
            amount=amount,
            human_gate_required=human_gate,
            reason=reason,
        )

    def _flag(self, request: dict[str, Any], meta: dict[str, Any], key: str, default: bool = False) -> bool:
        """Read a boolean from the request or nested metadata."""
        if key in request:
            return bool(request[key])
        if key in meta:
            return bool(meta[key])
        return default

    def _num(self, request: dict[str, Any], meta: dict[str, Any], key: str, default: float = 0.0) -> float:
        """Read a float from the request or nested metadata."""
        val = request.get(key, meta.get(key, default))
        try:
            return float(val if val is not None else default)
        except (TypeError, ValueError):
            return default

    def _classify(
        self,
        request: dict[str, Any],
        category: str,
        amount: float,
        meta: dict[str, Any],
    ) -> tuple[str, str, str, float]:
        """Walk handbook rules in deny-first then escalate-first order."""
        alcohol = self._flag(request, meta, "alcohol_included")
        alcohol_pct = self._num(request, meta, "alcohol_pct")
        receipt = self._flag(request, meta, "receipt_present")
        itemized = self._flag(request, meta, "receipt_itemized")
        vendor_ok = self._flag(request, meta, "vendor_approved")
        vp = self._flag(request, meta, "vp_preapproved")
        late_days = int(self._num(request, meta, "submitted_days_after"))
        client = category in {"client_entertainment", "entertainment"} or self._flag(request, meta, "client_entertainment")
        stores_pii = self._flag(request, meta, "stores_pii")
        sec_review = self._flag(request, meta, "sec_review")
        it_ticket = self._flag(request, meta, "it_ticket")
        it_standard = self._flag(request, meta, "it_standard")
        flight_hours = self._num(request, meta, "flight_hours")
        cabin = str(request.get("cabin") or meta.get("cabin") or "economy").lower()
        nightly = self._num(request, meta, "nightly_rate")
        international = self._flag(request, meta, "international")
        city_exception = self._flag(request, meta, "city_exception")
        commute = self._flag(request, meta, "personal_commute") or category == "commute"
        prohibited = self._flag(request, meta, "prohibited") or category in {
            "gambling",
            "spa",
            "minibar",
            "ticket_fine",
            "crypto",
            "personal_charge",
        }

        if prohibited:
            return "deny", "POL-PRO-01", "Prohibited category", CONFIDENCE_OK
        if late_days > 60:
            return "deny", "POL-GEN-02", f"Submitted {late_days} days late", CONFIDENCE_OK
        if commute:
            return "deny", "POL-TRV-03", "Personal commuting is not reimbursable", CONFIDENCE_OK
        if alcohol and not client:
            return "deny", "POL-ALC-01", "Alcohol not reimbursable on non-client meals", CONFIDENCE_OK
        if client and alcohol and alcohol_pct > 0.20:
            return "deny", "POL-ALC-01", "Alcohol share exceeds 20% of meal total", CONFIDENCE_OK
        if client and alcohol and alcohol_pct <= 0 and self._flag(request, meta, "alcohol_pct_missing"):
            return "escalate", "POL-ALC-01", "Alcohol share missing on client meal", CONFIDENCE_ESC
        meal_family = category in {"meal", "meals", "lunch", "dinner", "team_meal"} or client
        if amount > 25 and not receipt and not meal_family:
            return "escalate", "POL-GEN-03", "Missing receipt above $25", CONFIDENCE_ESC

        if category in {"airfare", "travel_air"}:
            if cabin in {"business", "first"} and not (flight_hours > 8 and vp):
                return "deny", "POL-TRV-01", "Non-economy airfare without qualifying VP exception", CONFIDENCE_OK
            if international and amount > 3500:
                return "escalate", "POL-TRV-04", "International trip exceeds $3,500", CONFIDENCE_OK
            return "approve", "POL-TRV-01", "Economy airfare within policy", CONFIDENCE_OK

        if category in {"hotel", "lodging"}:
            cap = 350.0 if international else 250.0
            rate = nightly if nightly else amount
            if rate > cap and not city_exception:
                return "deny", "POL-TRV-02", f"Nightly rate ${rate:.0f} exceeds cap ${cap:.0f}", CONFIDENCE_OK
            return "approve", "POL-TRV-02", "Hotel within nightly cap", CONFIDENCE_OK

        if category in {"rideshare", "taxi", "ground", "parking", "mileage"}:
            return "approve", "POL-TRV-03", "Business ground transportation", CONFIDENCE_OK

        if category in {"conference"}:
            if amount > 800:
                return "escalate", "POL-TRV-05", "Conference registration above $800", CONFIDENCE_OK
            return "approve", "POL-TRV-05", "Conference registration within policy", CONFIDENCE_OK

        if category in {"meal", "meals", "lunch", "dinner"}:
            if amount > 75:
                return "deny", "POL-MEAL-01", "Individual meal exceeds $75 cap", CONFIDENCE_OK
            if amount > 25 and not itemized:
                return "escalate", "POL-MEAL-02", "Meal above $25 missing itemized receipt", CONFIDENCE_ESC
            return "approve", "POL-MEAL-01", "Individual meal within $75 cap", CONFIDENCE_OK

        if category in {"team_meal"}:
            per = self._num(request, meta, "per_person", amount)
            if alcohol:
                return "deny", "POL-ALC-01", "Alcohol not reimbursable on team meals", CONFIDENCE_OK
            if per > 50:
                return "deny", "POL-MEAL-03", "Team meal exceeds $50 per person", CONFIDENCE_OK
            return "approve", "POL-MEAL-03", "Team meal within per-person cap", CONFIDENCE_OK

        if client:
            per = self._num(request, meta, "per_person", amount)
            if per > 150 and not vp:
                return "deny", "POL-MEAL-04", "Client entertainment exceeds $150/person", CONFIDENCE_OK
            if amount > 25 and not itemized:
                return "escalate", "POL-ESC-02", "Client meal missing itemized receipt", CONFIDENCE_ESC
            return "approve", "POL-MEAL-04", "Client entertainment within cap", CONFIDENCE_OK

        if category in {"software", "saas"}:
            if not vendor_ok:
                return "deny", "POL-SOFT-03", "Unapproved vendor / shadow IT", CONFIDENCE_OK
            if stores_pii and not sec_review:
                return "escalate", "POL-SOFT-04", "PII SaaS missing security review", CONFIDENCE_ESC
            if amount > 1000:
                return "escalate", "POL-SOFT-02", "Software above $1,000 needs manager + SEC-REV", CONFIDENCE_OK
            return "approve", "POL-SOFT-01", "Approved-vendor software at or under $500 band", CONFIDENCE_OK

        if category in {"laptop", "phone", "tablet", "monitor"}:
            return "escalate", "POL-EQP-02", "Computing asset requires IT ticket and manager approval", CONFIDENCE_OK

        if category in {"peripheral", "equipment", "webcam", "keyboard"}:
            if amount > 150 and not it_standard and self._flag(request, meta, "luxury"):
                return "deny", "POL-EQP-03", "Luxury personal equipment not on IT catalog", CONFIDENCE_OK
            if amount >= 200:
                return "escalate", "POL-EQP-01", "Peripheral at or above $200", CONFIDENCE_ESC
            return "approve", "POL-EQP-01", "Peripheral under $200", CONFIDENCE_OK

        if category in {"furniture", "home_office"}:
            if not self._flag(request, meta, "stipend_remaining"):
                return "deny", "POL-EQP-04", "No remote-work stipend remaining", CONFIDENCE_OK
            return "approve", "POL-EQP-04", "Home-office stipend purchase", CONFIDENCE_OK

        if category in {"miscellaneous", "other", "unknown", "mixed"}:
            return "escalate", "POL-ESC-01", "Ambiguous category — abstain", CONFIDENCE_ESC

        if amount > 25 and not receipt:
            return "escalate", "POL-GEN-03", "Missing receipt above $25", CONFIDENCE_ESC

        return "escalate", "POL-ESC-01", "No specific clause matched with high confidence", CONFIDENCE_ESC
