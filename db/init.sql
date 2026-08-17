CREATE TABLE IF NOT EXISTS employees (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    level TEXT NOT NULL,
    manager_id TEXT
);

CREATE TABLE IF NOT EXISTS expense_requests (
    id TEXT PRIMARY KEY,
    employee_id TEXT NOT NULL REFERENCES employees(id),
    category TEXT NOT NULL,
    merchant TEXT NOT NULL,
    amount DOUBLE PRECISION NOT NULL,
    currency TEXT NOT NULL DEFAULT 'USD',
    expense_date TEXT NOT NULL,
    submitted_days_after INTEGER NOT NULL DEFAULT 0,
    receipt_present INTEGER NOT NULL DEFAULT 0,
    receipt_itemized INTEGER NOT NULL DEFAULT 0,
    alcohol_included INTEGER NOT NULL DEFAULT 0,
    alcohol_pct DOUBLE PRECISION NOT NULL DEFAULT 0,
    vendor_approved INTEGER NOT NULL DEFAULT 0,
    description TEXT NOT NULL,
    metadata TEXT NOT NULL DEFAULT '{}',
    split TEXT NOT NULL DEFAULT 'train',
    ground_truth TEXT
);

CREATE INDEX IF NOT EXISTS idx_expense_split ON expense_requests(split);
CREATE INDEX IF NOT EXISTS idx_expense_employee ON expense_requests(employee_id);

CREATE TABLE IF NOT EXISTS decision_log (
    id TEXT PRIMARY KEY,
    request_id TEXT NOT NULL,
    decision TEXT NOT NULL,
    cited_clause TEXT,
    confidence DOUBLE PRECISION,
    amount DOUBLE PRECISION,
    human_gate_required INTEGER NOT NULL DEFAULT 0,
    react_steps INTEGER NOT NULL DEFAULT 0,
    github_issue_url TEXT,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_decision_request ON decision_log(request_id);
CREATE INDEX IF NOT EXISTS idx_decision_type ON decision_log(decision);
