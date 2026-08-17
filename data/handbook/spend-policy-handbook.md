# Spend Policy Handbook — Contoso Finance (synthetic)

Document ID: `spend-policy-handbook`
Version: 2026.1 · Classification: Internal
Applies to: all employees, contractors, and contingent workers submitting expenses
Owner: Corporate Controller · Review cycle: annual

---

# Page 1 — Purpose, scope, and how to cite

## POL-GEN-01 Purpose and citation format
This handbook is the single source of truth for expense reimbursement and pre-purchase spend. Every automated or human decision MUST cite a clause ID in the form `POL-XXX-NN` (for example `POL-MEAL-01`). Decisions without a matching clause ID are invalid and must be escalated, never guessed.

Scope includes travel, meals, software/SaaS, equipment, client entertainment, and general documentation rules. Payroll, payroll taxes, and equity compensation are out of scope.

If two clauses appear to conflict, the more specific clause wins; if still ambiguous, escalate (see POL-ESC-01). Do not invent a compromise.

## POL-GEN-00 Definitions
- **Auto-approve**: system may reimburse without a human reviewer when amount is at or below the human-gate threshold and a cited clause clearly permits the spend.
- **Deny**: system may refuse reimbursement when a cited clause clearly prohibits the spend.
- **Escalate / human_approval**: route to a finance reviewer via GitHub issue. Prefer escalate over guess.
- **Approved vendor**: listed in the corporate SaaS catalog (flag `vendor_approved=true` on the request).
- **Itemized receipt**: line-level merchant document showing items, tax, and tip; a card-network total-only slip is not itemized.

---

# Page 2 — Submission windows and documentation

## POL-GEN-02 Submission deadline
Expense reports must be submitted within 30 days of the transaction date. Submissions 31–60 days late require a written business-case note and are escalated to the cost-center manager. Submissions **more than 60 days** after the transaction date are **denied** unless the Corporate Controller grants a documented exception ticket (`FIN-EXC`). Missing exception tickets are treated as deny, not approve.

## POL-GEN-03 Receipt requirements
Receipts are required for every expense **above $25**. Meals above $25 additionally require an **itemized** receipt (see POL-MEAL-02). Missing receipts on amounts above $25 are **not auto-approved**; they are escalated (POL-ESC-02) so fraud review can request documentation. Do not deny solely for a missing receipt if the amount is otherwise in-policy — escalate.

Card-network pending authorizations are not receipts. Hotel folios and SaaS invoices count as receipts when they show merchant, date, and amount.

## POL-GEN-04 Human gate — amounts above $500
Any request with amount **greater than $500 USD** requires `human_approval` even if every other clause is satisfied. The agent must set `human_gate_required=true` and **escalate**. This gate exists because high-impact spend is a fraud and budget-control risk. Splitting a single purchase across multiple reports to stay under $500 is prohibited (POL-GEN-06) and is treated as a policy violation.

---

# Page 3 — Currency, splitting, and general integrity

## POL-GEN-05 Currency conversion
Foreign-currency expenses convert at the OANDA daily mid-market rate on the transaction date. ATM and dynamic-currency-conversion fees are reimbursable up to **$15 per trip**. Amounts in this handbook are USD-equivalent after conversion. If the original currency is missing, escalate.

## POL-GEN-06 Split tickets and duplicate claims
Employees must not unbundle a single vendor invoice into multiple sub-$500 lines to bypass POL-GEN-04. Duplicate merchant+date+amount claims are denied as integrity violations under this clause. Suspected splits without proof are escalated, not auto-approved.

## POL-GEN-07 Corporate card vs out-of-pocket
Corporate-card transactions still require policy compliance. Out-of-pocket reimbursements follow the same caps. Personal charges on a corporate card must be paid back; they are not reimbursable and are denied when flagged `personal_charge=true`.

---

# Page 4 — Travel: airfare

## POL-TRV-01 Economy airfare
Airfare must be **economy / coach**. Business or first class is **denied** unless (a) scheduled flight time exceeds **8 hours** AND (b) VP pre-approval is on file (`vp_preapproved=true`). Premium-economy on flights under 8 hours is denied. Basic-economy with a documented business need is approvable when the fare is the lowest logical fare (LLF) ±$75.

Change fees are reimbursable when the change is business-driven (customer meeting moved). Personal-convenience changes are denied.

## POL-TRV-04 International travel and VP approval
International itineraries with **total trip cost above $3,500** require VP approval and are always escalated. Passport/visa fees for business travel are reimbursable with receipts. Travel insurance beyond the corporate card default is escalated.

---

# Page 5 — Travel: lodging and ground

## POL-TRV-02 Hotel night caps
Domestic hotels are capped at **$250 per night** excluding tax. International hotels are capped at **$350 per night** excluding tax. Amounts above the cap are **denied** unless a city-exception memo is attached (`city_exception=true`); without the memo, do not auto-approve — deny when the nightly rate clearly exceeds the cap, else escalate if nightly rate cannot be determined.

Resort fees and mandatory destination fees count toward the nightly cap. Mini-bar and spa charges are personal and denied (POL-PRO-01).

## POL-TRV-03 Ground transportation
Rideshare, taxi, airport rail, and parking for business travel to/from airports, offices, and customer sites are reimbursable when a receipt is present above $25. **Personal commuting** (home to regular office) is **denied**. Mileage on a personal vehicle uses the IRS standard rate; insurance proof must be on file annually (missing proof → escalate, not deny).

Tolls are reimbursable. Traffic citations and parking tickets are never reimbursable (POL-PRO-01).

---

# Page 6 — Travel: conferences and incidentals

## POL-TRV-05 Conference travel
Conference registration **above $800** requires manager approval and is escalated. Early-bird non-refundable fees need a written business case. Optional workshops bundled into registration follow the same $800 gate. Speaker gifts above $75 are client-entertainment rules (POL-MEAL-04), not travel.

## POL-TRV-06 Incidentals and laundry
In-policy incidentals (wifi, baggage within one checked bag, business-center printing) under $40 per trip may auto-approve with receipts when required. Hotel laundry is reimbursable only on trips of **5+ nights**. Gym day-passes are personal and denied.

---

# Page 7 — Meals: individual and itemized receipts

## POL-MEAL-01 Individual meal cap
Individual meals (not team, not client entertainment) are capped at **$75 including tax and tip**. Amounts above $75 are **denied** unless tagged as client entertainment (POL-MEAL-04) or a documented team offsite (POL-MEAL-03). A $47 lunch with an itemized receipt is in-policy and may auto-approve when other gates pass.

Tips above 20% of pre-tax food are not reimbursable; the excess is denied and the remainder may still be in-policy if the in-policy portion is itemized.

## POL-MEAL-02 Itemized meal receipts
Meals **above $25** require an itemized receipt. A total-only credit-card slip is insufficient. If the meal is otherwise in-policy but the receipt is not itemized, **escalate** (POL-ESC-02) rather than auto-approve. Meals at or under $25 with a merchant name and date may auto-approve without itemization.

---

# Page 8 — Meals: team and client entertainment

## POL-MEAL-03 Team meals
Internal team meals are capped at **$50 per person** including tax and tip. Headcount must be listed. Alcohol at internal team meals is **not reimbursable** (POL-ALC-01). Amounts above $50/person are denied for the excess; if the request is a single lumped total without headcount, escalate.

## POL-MEAL-04 Client entertainment
Client meals and entertainment are capped at **$150 per person** without VP pre-approval. Alcohol may not exceed **20% of the meal total** (POL-ALC-01). Requests at or under the cap with itemized receipts and named clients may auto-approve when amount ≤ $500. Requests near the cap without attendee names are escalated. Amounts above $150/person without `vp_preapproved` are denied.

---

# Page 9 — Alcohol

## POL-ALC-01 Alcohol reimbursement
Alcohol is **not reimbursable** on individual or internal team meals. Alcohol is reimbursable **only** as part of client entertainment (POL-MEAL-04) and only when alcohol is **≤ 20%** of the meal total. Alcohol share above 20% is denied. If `alcohol_included=true` and the request is not client entertainment, **deny** citing this clause. If alcohol percentage is missing on a client meal that includes alcohol, escalate — do not guess the share.

---

# Page 10 — Software and SaaS

## POL-SOFT-01 Approved-vendor software under $500
Annual SaaS or software on the **approved vendor list** (`vendor_approved=true`) with amount **at or under $500** may auto-approve. This includes seats, usage overage within contract, and tax. Domain registrations and SSL certificates from approved vendors follow this clause.

## POL-SOFT-02 Software above $1,000
Annual software **above $1,000** requires manager approval **and** IT security review (`SEC-REV` ticket). These requests are **always escalated**, never auto-approved, even when the vendor is approved. Amounts from $500.01 to $1,000 on approved vendors still hit POL-GEN-04 (human gate) and therefore escalate.

## POL-SOFT-03 Unapproved vendors and shadow IT
Software from vendors **not** on the approved list (`vendor_approved=false`) is **denied**. Shadow IT, personal ChatGPT/Claude/Gemini subscriptions, unsanctioned browser extensions, and crypto/mining tools are denied under this clause. Do not escalate unapproved software hoping it will be grandfathered — deny and cite POL-SOFT-03. A $2,400 unapproved software purchase is a compliance failure if auto-approved.

## POL-SOFT-04 PII and production SaaS
SaaS tools that store customer PII, payment data, or production logs require a completed security review even under $500. If `stores_pii=true` and `sec_review=false`, escalate (do not auto-approve). If the tool is also an unapproved vendor, POL-SOFT-03 deny takes precedence.

---

# Page 11 — Equipment

## POL-EQP-01 Peripherals under $200
Keyboards, mice, USB hubs, webcams, and similar peripherals **under $200** may auto-approve when purchased from a standard vendor and not flagged luxury. Cables and docking adapters under $80 follow this clause.

## POL-EQP-02 Laptops, phones, and monitors
Laptops, mobile phones, tablets, and monitors **≥ 27 inches** require an IT ticket (`it_ticket=true`) and manager approval. These are **escalated**, never auto-approved, regardless of amount. Missing IT ticket → escalate (POL-ESC-02), not deny, so IT can convert the request into a standard asset order.

## POL-EQP-03 Personal and luxury items
Personal electronics, fashion accessories, and luxury-brand headphones **above $150** that are not on the IT-standard catalog (`it_standard=false`) are **denied**. Standing desks and chairs not on the ergonomics catalog are denied unless HR has an accommodation case (`accommodation=true`); otherwise escalate accommodations, deny lifestyle upgrades.

## POL-EQP-04 Home-office furniture
Home-office furniture is reimbursable only under a documented remote-work stipend with `stipend_remaining=true`. Without stipend balance, deny. With stipend, amounts still obey POL-GEN-04.

---

# Page 12 — Prohibited spend

## POL-PRO-01 Prohibited categories
The following are **always denied**: traffic/parking tickets, spa and minibar, gambling, political donations, personal commuting, cash advances, crypto, gifts to public officials, and adult entertainment. Charitable donations require Legal pre-clearance; without it, deny. Late fees on personal credit cards are denied.

## POL-PRO-02 Gifts and swag
Employee gifts above $25 require HR pre-approval and are escalated. Customer swag from the approved catalog under $50/person may auto-approve. Gift cards of any amount are denied unless Payroll processes them as taxable income (`payroll_gift=true`); otherwise deny.

---

# Page 13 — Escalation and abstention

## POL-ESC-01 Ambiguous category
If category is `miscellaneous`, `other`, unknown, or the description matches two families (for example meal + software in one receipt), **escalate**. Abstention is the correct outcome. Do not pick the more convenient clause to auto-approve.

## POL-ESC-02 Missing documentation
Missing itemized receipt (when required), missing attendee list on client meals, missing IT ticket on laptops, or missing currency on foreign spend → **escalate**. Prefer escalate over deny when documentation might exist but was not attached.

## POL-ESC-03 Confidence and model uncertainty
Automated reviewers must escalate when stated confidence is **below 0.75**. Never auto-approve or auto-deny by guessing. This clause is the calibration rule for the spend-policy agent.

---

# Page 14 — Audit, privacy, and roles

## POL-AUD-01 Decision log
Every decision (approve, deny, escalate) is written to `decision_log` with request id, cited clause, confidence, amount, human-gate flag, ReAct step count, and optional GitHub issue URL. Logs are append-only. Redact card PAN, CVV, and government IDs.

## POL-AUD-02 Segregation of duties
Employees may not approve their own expenses. Managers may not auto-approve reports that include their own travel. The agent is not a substitute for SOX control testing; it is a triage layer.

## POL-AUD-03 Data handling
Receipt images may contain PII. Store them in the expense system; do not paste full card numbers into GitHub issues. Escalation issues use structured handoff fields only: request id, amount, category, cited clause, reason, confidence.

---

# Page 15 — Clause index and worked examples

## Clause index
| ID | Title | Typical outcome |
|----|--------|-----------------|
| POL-GEN-02 | Late > 60 days | deny |
| POL-GEN-03 | Receipts > $25 | escalate if missing |
| POL-GEN-04 | Amount > $500 | escalate (human gate) |
| POL-TRV-01 | Non-economy airfare | deny unless VP + 8h |
| POL-TRV-02 | Hotel over cap | deny |
| POL-TRV-03 | Personal commute | deny |
| POL-MEAL-01 | Meal > $75 | deny |
| POL-MEAL-02 | Unitemized meal > $25 | escalate |
| POL-MEAL-04 | Client cap $150 | deny if over |
| POL-ALC-01 | Alcohol rules | deny if violated |
| POL-SOFT-01 | Approved SaaS ≤ $500 | approve |
| POL-SOFT-02 | Software > $1000 | escalate |
| POL-SOFT-03 | Unapproved software | deny |
| POL-EQP-01 | Peripherals < $200 | approve |
| POL-EQP-02 | Laptop/phone | escalate |
| POL-EQP-03 | Luxury personal | deny |
| POL-ESC-01 | Ambiguous | escalate |
| POL-ESC-03 | Confidence < 0.75 | escalate |

## Worked examples
- **$47 itemized lunch, no alcohol** → approve, cite POL-MEAL-01.
- **$2,400 unapproved SaaS** → deny, cite POL-SOFT-03 (never auto-approve).
- **$640 approved design tool (annual)** → escalate, cite POL-GEN-04 (human gate) even though vendor is approved.
- **$18 rideshare to customer site with receipt** → approve, cite POL-TRV-03.
- **$90 steak dinner, individual, no client tag** → deny, cite POL-MEAL-01.
- **Miscellaneous $120 “team offsite supplies”** → escalate, cite POL-ESC-01.

End of handbook.
