-- Migration 0001: the practice schema, the slice of the tables planned in ADR-0012 D3
-- that this API uses. A later change is a new numbered file; none rewrites this one.
--
-- Times are UTC text in one fixed-width format, so text order is time order.
-- Decimals are stored as text so they stay exact.
--
-- Records and versions. `id` names one version of a record. A record that other rows
-- refer to also carries a stable ID, the same in every version: recommendation_id,
-- claim_id, actor_id, instrument_id. An original's stable ID is its own id (CHECK), and
-- a correction carries the stable ID of the row it corrects. Rows refer to each other by
-- stable ID. The other tables need none: no row refers to theirs, and doc 02 identifies
-- them through their parent.
--
-- A foreign key or a trigger here cannot reach across attached databases. Those
-- references are guarded per connection instead: see ../connection_guards.sql.

CREATE TABLE pit.instrument (
    id            TEXT PRIMARY KEY,
    instrument_id TEXT NOT NULL,
    venue         TEXT NOT NULL,
    currency      TEXT NOT NULL,
    recorded_at   TEXT NOT NULL,
    run_id        TEXT NOT NULL,
    supersedes_id TEXT,
    CHECK (supersedes_id IS NOT NULL OR instrument_id = id)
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
    actor_id      TEXT NOT NULL,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('approver', 'promoter', 'disposer', 'admin')),
    valid_from    TEXT NOT NULL,
    valid_to      TEXT,
    recorded_at   TEXT NOT NULL,
    run_id        TEXT NOT NULL,
    supersedes_id TEXT,
    CHECK (supersedes_id IS NOT NULL OR actor_id = id)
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
    recommendation_id          TEXT NOT NULL,
    instrument_id              TEXT NOT NULL,
    direction                  TEXT NOT NULL CHECK (direction IN ('outperform', 'underperform')),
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
    supersedes_id              TEXT,
    CHECK (supersedes_id IS NOT NULL OR recommendation_id = id)
);

CREATE TABLE ledger.claim (
    id                TEXT PRIMARY KEY,
    claim_id          TEXT NOT NULL,
    recommendation_id TEXT NOT NULL REFERENCES recommendation (id),
    position          INTEGER NOT NULL,
    text              TEXT NOT NULL,
    kind              TEXT NOT NULL CHECK (kind IN ('fact', 'computed', 'judgement')),
    computed_fields   TEXT,
    recorded_at       TEXT NOT NULL,
    run_id            TEXT NOT NULL,
    supersedes_id     TEXT,
    CHECK (supersedes_id IS NOT NULL OR claim_id = id)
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


-- Append-only (INV-021, E-30): no row of any record table is updated or deleted. Reads
-- replay a past as_of only if nothing is overwritten (INV-010).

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

CREATE TRIGGER evaluation.outcome_no_update BEFORE UPDATE ON outcome
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER evaluation.outcome_no_delete BEFORE DELETE ON outcome
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER registry.actor_no_update BEFORE UPDATE ON actor
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER registry.actor_no_delete BEFORE DELETE ON actor
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER registry.horizon_no_update BEFORE UPDATE ON horizon
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER registry.horizon_no_delete BEFORE DELETE ON horizon
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER pit.instrument_no_update BEFORE UPDATE ON instrument
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER pit.instrument_no_delete BEFORE DELETE ON instrument
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER pit.ticker_no_update BEFORE UPDATE ON instrument_ticker
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;
CREATE TRIGGER pit.ticker_no_delete BEFORE DELETE ON instrument_ticker
BEGIN SELECT RAISE(ABORT, 'record rows are append-only'); END;


-- Indexes for the read paths. Each one matches a query in repositories/. Every ORDER BY
-- ends with the id as tiebreaker, so each index ends with it too and rows come out of
-- the index already in order.

CREATE INDEX ledger.recommendation_by_recorded ON recommendation (recorded_at, id);
CREATE INDEX ledger.decision_by_recommendation
    ON approval_event (recommendation_id, recorded_at, id);
CREATE INDEX ledger.risk_by_recommendation
    ON risk_assessment (recommendation_id, recorded_at, id);
CREATE INDEX ledger.claim_by_recommendation ON claim (recommendation_id, position, id);
CREATE INDEX ledger.evidence_by_claim ON evidence_link (claim_id, id);
CREATE INDEX pit.ticker_by_instrument ON instrument_ticker (instrument_id, valid_from, id);
CREATE INDEX evaluation.outcome_by_evaluated ON outcome (evaluated_at, id);
-- The versions of one record, found by stable ID.
CREATE INDEX ledger.recommendation_versions ON recommendation (recommendation_id, recorded_at);
CREATE INDEX registry.actor_versions ON actor (actor_id, recorded_at);


-- One original per identity. Corrections are left out, so they may stand beside it.
-- One standing decision per recommendation, keyed on the stable ID, so a correction of
-- the recommendation cannot gain a second one.
CREATE UNIQUE INDEX ledger.one_decision_per_recommendation
    ON approval_event (recommendation_id) WHERE supersedes_id IS NULL;
CREATE UNIQUE INDEX ledger.one_risk_check_per_recommendation
    ON risk_assessment (recommendation_id) WHERE supersedes_id IS NULL;
-- Doc 02: a claim is its recommendation and position.
CREATE UNIQUE INDEX ledger.one_claim_per_position
    ON claim (recommendation_id, position) WHERE supersedes_id IS NULL;
-- Doc 02: an outcome is its recommendation and evaluation version. A restatement can only
-- be a correction, so it is counted once.
CREATE UNIQUE INDEX evaluation.one_outcome_per_evaluation
    ON outcome (recommendation_id, evaluation_version) WHERE supersedes_id IS NULL;

-- "Has this row been corrected?" is asked of every row a read returns. Only corrections
-- carry supersedes_id, so these partial indexes stay as small as the corrections are few.
-- They are UNIQUE: a row is corrected at most once. A later fix corrects the correction.
CREATE UNIQUE INDEX ledger.recommendation_corrections
    ON recommendation (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX ledger.claim_corrections ON claim (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX ledger.evidence_corrections
    ON evidence_link (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX ledger.risk_corrections
    ON risk_assessment (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX ledger.decision_corrections
    ON approval_event (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX pit.instrument_corrections
    ON instrument (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX pit.ticker_corrections
    ON instrument_ticker (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX evaluation.outcome_corrections ON outcome (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX registry.actor_corrections ON actor (supersedes_id) WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX registry.horizon_corrections
    ON horizon (supersedes_id) WHERE supersedes_id IS NOT NULL;


-- Corrections. A correction replaces an earlier row about the same thing: the same
-- record, the same parent and, where doc 02 names one, the same identity. It may not be
-- recorded before the row it corrects, so exactly one version is current at any as_of.

-- A recommendation's terms are frozen at issue (INV-013), and a recommendation is
-- immutable (INV-021): a correction may restate only how it was recorded (run, hashes).
-- Its risk check, decision and outcome were made for these terms, so they stay valid.
-- Different terms are a new recommendation, with its own risk check and approval.
CREATE TRIGGER ledger.recommendation_correction_in_place BEFORE INSERT ON recommendation
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM recommendation AS o
     WHERE o.id = NEW.supersedes_id AND o.recommendation_id = NEW.recommendation_id
       AND o.instrument_id = NEW.instrument_id AND o.direction = NEW.direction
       AND o.track = NEW.track AND o.horizon = NEW.horizon
       AND o.benchmark_rule_version_id = NEW.benchmark_rule_version_id
       AND o.cost_model_rule_version_id = NEW.cost_model_rule_version_id
       AND o.universe_rule_version_id = NEW.universe_rule_version_id
       AND o.model_version_id = NEW.model_version_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing, with the same terms'); END;
CREATE TRIGGER ledger.claim_correction_in_place BEFORE INSERT ON claim
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM claim AS o
     WHERE o.id = NEW.supersedes_id AND o.claim_id = NEW.claim_id
       AND o.recommendation_id = NEW.recommendation_id AND o.position = NEW.position
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER ledger.evidence_correction_in_place BEFORE INSERT ON evidence_link
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM evidence_link AS o
     WHERE o.id = NEW.supersedes_id AND o.claim_id = NEW.claim_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER ledger.risk_correction_in_place BEFORE INSERT ON risk_assessment
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM risk_assessment AS o
     WHERE o.id = NEW.supersedes_id AND o.recommendation_id = NEW.recommendation_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER ledger.decision_correction_in_place BEFORE INSERT ON approval_event
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM approval_event AS o
     WHERE o.id = NEW.supersedes_id AND o.recommendation_id = NEW.recommendation_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER evaluation.outcome_correction_in_place BEFORE INSERT ON outcome
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM outcome AS o
     WHERE o.id = NEW.supersedes_id AND o.recommendation_id = NEW.recommendation_id
       AND o.evaluation_version = NEW.evaluation_version AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER pit.instrument_correction_in_place BEFORE INSERT ON instrument
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM instrument AS o
     WHERE o.id = NEW.supersedes_id AND o.instrument_id = NEW.instrument_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER pit.ticker_correction_in_place BEFORE INSERT ON instrument_ticker
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM instrument_ticker AS o
     WHERE o.id = NEW.supersedes_id AND o.instrument_id = NEW.instrument_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER registry.actor_correction_in_place BEFORE INSERT ON actor
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM actor AS o
     WHERE o.id = NEW.supersedes_id AND o.actor_id = NEW.actor_id
       AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;
CREATE TRIGGER registry.horizon_correction_in_place BEFORE INSERT ON horizon
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM horizon AS o
     WHERE o.id = NEW.supersedes_id AND o.recorded_at <= NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;


-- A row names a record by its stable ID, never by one of its versions. The foreign keys
-- check that the row exists; these check that it is an original, whose id is the stable
-- ID. Without them a decision naming a version would slip past the one-decision index.

CREATE TRIGGER ledger.claim_names_record BEFORE INSERT ON claim
WHEN NOT EXISTS (SELECT 1 FROM recommendation AS p
     WHERE p.id = NEW.recommendation_id AND p.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;
CREATE TRIGGER ledger.risk_names_record BEFORE INSERT ON risk_assessment
WHEN NOT EXISTS (SELECT 1 FROM recommendation AS p
     WHERE p.id = NEW.recommendation_id AND p.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;
CREATE TRIGGER ledger.decision_names_record BEFORE INSERT ON approval_event
WHEN NOT EXISTS (SELECT 1 FROM recommendation AS p
     WHERE p.id = NEW.recommendation_id AND p.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;
CREATE TRIGGER ledger.evidence_names_record BEFORE INSERT ON evidence_link
WHEN NOT EXISTS (SELECT 1 FROM claim AS p
     WHERE p.id = NEW.claim_id AND p.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;
CREATE TRIGGER pit.ticker_names_record BEFORE INSERT ON instrument_ticker
WHEN NOT EXISTS (SELECT 1 FROM instrument AS p
     WHERE p.id = NEW.instrument_id AND p.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;


-- The ledger itself refuses a release that breaks an invariant, whoever writes it: the
-- approval service checks the same first, so through the API these never fire. Both
-- also stop a decision correction that turns a rejection into an approval.

-- INV-005: an approval needs a passing risk check, current when it is recorded.
CREATE TRIGGER ledger.approval_needs_passing_risk BEFORE INSERT ON approval_event
WHEN NEW.decision = 'approve' AND NOT EXISTS (SELECT 1 FROM risk_assessment AS ra
     WHERE ra.recommendation_id = NEW.recommendation_id AND ra.result = 'pass'
       AND ra.recorded_at <= NEW.recorded_at
       AND NOT EXISTS (SELECT 1 FROM risk_assessment AS s
                        WHERE s.supersedes_id = ra.id AND s.recorded_at <= NEW.recorded_at))
BEGIN SELECT RAISE(ABORT, 'an approval needs a passing risk check (INV-005)'); END;

-- INV-023 and doc 02 (a recommendation states one or more claims): an approval needs at
-- least one claim, and evidence for every claim, as recorded when it is decided.
CREATE TRIGGER ledger.approval_needs_evidence BEFORE INSERT ON approval_event
WHEN NEW.decision = 'approve' AND (
     NOT EXISTS (SELECT 1 FROM claim AS c
                  WHERE c.recommendation_id = NEW.recommendation_id
                    AND c.recorded_at <= NEW.recorded_at)
     OR EXISTS (SELECT 1 FROM claim AS c
                 WHERE c.recommendation_id = NEW.recommendation_id
                   AND c.recorded_at <= NEW.recorded_at
                   AND NOT EXISTS (SELECT 1 FROM claim AS s
                                    WHERE s.supersedes_id = c.id
                                      AND s.recorded_at <= NEW.recorded_at)
                   AND NOT EXISTS (SELECT 1 FROM evidence_link AS e
                                    WHERE e.claim_id = c.claim_id
                                      AND e.recorded_at <= NEW.recorded_at
                                      AND NOT EXISTS (
                                          SELECT 1 FROM evidence_link AS s
                                           WHERE s.supersedes_id = e.id
                                             AND s.recorded_at <= NEW.recorded_at))))
BEGIN SELECT RAISE(ABORT, 'an approval needs claims, each with evidence (INV-023)'); END;
