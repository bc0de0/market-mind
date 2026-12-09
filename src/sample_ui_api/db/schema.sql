-- Practice schema: the slice of the tables planned in ADR-0012 D3 that this API uses.
--
-- SQLite cannot enforce a foreign key across attached databases, so references
-- between schemas (ledger -> pit, ledger -> registry) are plain columns.
-- Times are UTC text in one fixed-width format, so text order is time order.
-- Decimals are stored as text so they stay exact.

CREATE TABLE pit.instrument (
    id            TEXT PRIMARY KEY,
    venue         TEXT NOT NULL,
    currency      TEXT NOT NULL,
    recorded_at   TEXT NOT NULL,
    run_id        TEXT NOT NULL,
    supersedes_id TEXT
);

CREATE TABLE pit.instrument_ticker (
    id            TEXT PRIMARY KEY,
    instrument_id TEXT NOT NULL REFERENCES instrument (id),
    ticker        TEXT NOT NULL,
    valid_from    TEXT NOT NULL,
    valid_to      TEXT,
    recorded_at   TEXT NOT NULL,
    run_id        TEXT NOT NULL,
    supersedes_id TEXT
);

CREATE TABLE registry.actor (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('approver', 'promoter', 'disposer', 'admin')),
    valid_from    TEXT NOT NULL,
    valid_to      TEXT,
    recorded_at   TEXT NOT NULL,
    run_id        TEXT NOT NULL,
    supersedes_id TEXT
);

CREATE TABLE registry.horizon (
    id            TEXT PRIMARY KEY,
    label         TEXT NOT NULL UNIQUE,
    recorded_at   TEXT NOT NULL,
    run_id        TEXT NOT NULL,
    supersedes_id TEXT
);

CREATE TABLE ledger.recommendation (
    id                         TEXT PRIMARY KEY,
    instrument_id              TEXT NOT NULL,
    direction                  TEXT NOT NULL,
    track                      TEXT NOT NULL CHECK (track IN ('live', 'shadow')),
    horizon                    TEXT NOT NULL,
    benchmark_rule_version_id  TEXT NOT NULL,
    cost_model_rule_version_id TEXT NOT NULL,
    universe_rule_version_id   TEXT NOT NULL,
    model_version_id           TEXT NOT NULL,
    prev_hash                  TEXT NOT NULL,
    row_hash                   TEXT NOT NULL,
    recorded_at                TEXT NOT NULL,
    run_id                     TEXT NOT NULL,
    supersedes_id              TEXT
);

CREATE TABLE ledger.claim (
    id                TEXT PRIMARY KEY,
    recommendation_id TEXT NOT NULL REFERENCES recommendation (id),
    position          INTEGER NOT NULL,
    text              TEXT NOT NULL,
    kind              TEXT NOT NULL CHECK (kind IN ('fact', 'computed', 'judgement')),
    computed_fields   TEXT,
    recorded_at       TEXT NOT NULL,
    run_id            TEXT NOT NULL,
    supersedes_id     TEXT,
    UNIQUE (recommendation_id, position)
);

CREATE TABLE ledger.evidence_link (
    id             TEXT PRIMARY KEY,
    claim_id       TEXT NOT NULL REFERENCES claim (id),
    observation_id TEXT NOT NULL,
    relation       TEXT NOT NULL,
    source_span    TEXT NOT NULL,
    recorded_at    TEXT NOT NULL,
    run_id         TEXT NOT NULL,
    supersedes_id  TEXT
);

CREATE TABLE ledger.risk_assessment (
    id                          TEXT PRIMARY KEY,
    recommendation_id           TEXT NOT NULL REFERENCES recommendation (id),
    risk_policy_rule_version_id TEXT NOT NULL,
    measured                    TEXT NOT NULL,  -- JSON object of name -> decimal text
    result                      TEXT NOT NULL CHECK (result IN ('pass', 'fail')),
    computed_at                 TEXT NOT NULL,
    recorded_at                 TEXT NOT NULL,
    run_id                      TEXT NOT NULL,
    supersedes_id               TEXT
);

CREATE TABLE ledger.approval_event (
    id                TEXT PRIMARY KEY,
    recommendation_id TEXT NOT NULL REFERENCES recommendation (id),
    decision          TEXT NOT NULL CHECK (decision IN ('approve', 'reject')),
    approver_actor_id TEXT NOT NULL,
    at                TEXT NOT NULL,
    recorded_at       TEXT NOT NULL,
    run_id            TEXT NOT NULL,
    supersedes_id     TEXT
);

-- One standing decision per recommendation. A correction would be a new row
-- that supersedes the old one, so superseding rows are left out of the index.
CREATE UNIQUE INDEX ledger.one_decision_per_recommendation
    ON approval_event (recommendation_id) WHERE supersedes_id IS NULL;

CREATE TABLE evaluation.outcome (
    id                 TEXT PRIMARY KEY,
    recommendation_id  TEXT NOT NULL,
    evaluated_at       TEXT NOT NULL,
    gross_return       TEXT NOT NULL,
    cost               TEXT NOT NULL,
    benchmark_return   TEXT NOT NULL,
    net_excess_return  TEXT NOT NULL,
    evaluation_version TEXT NOT NULL,
    recorded_at        TEXT NOT NULL,
    run_id             TEXT NOT NULL,
    supersedes_id      TEXT
);

-- The ledger is append-only: no row is ever updated or deleted.
CREATE TRIGGER ledger.recommendation_no_update BEFORE UPDATE ON recommendation
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;
CREATE TRIGGER ledger.recommendation_no_delete BEFORE DELETE ON recommendation
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;

CREATE TRIGGER ledger.claim_no_update BEFORE UPDATE ON claim
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;
CREATE TRIGGER ledger.claim_no_delete BEFORE DELETE ON claim
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;

CREATE TRIGGER ledger.evidence_link_no_update BEFORE UPDATE ON evidence_link
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;
CREATE TRIGGER ledger.evidence_link_no_delete BEFORE DELETE ON evidence_link
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;

CREATE TRIGGER ledger.risk_assessment_no_update BEFORE UPDATE ON risk_assessment
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;
CREATE TRIGGER ledger.risk_assessment_no_delete BEFORE DELETE ON risk_assessment
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;

CREATE TRIGGER ledger.approval_event_no_update BEFORE UPDATE ON approval_event
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;
CREATE TRIGGER ledger.approval_event_no_delete BEFORE DELETE ON approval_event
BEGIN SELECT RAISE(ABORT, 'ledger rows are append-only'); END;
