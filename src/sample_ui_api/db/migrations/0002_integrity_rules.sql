-- Migration 0002: rules the third independent review found missing. It only adds
-- triggers: no table, index, trigger or row is removed or changed (E-30, E-32).
--
-- The one stored time format, used in every rule below. `to_db_time` writes it; nothing
-- else is accepted, because rows are compared as text and a time in any other format
-- would sort wrongly against the others:
--   [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z
-- It must also be a real date and time: SQLite's strftime gives back its first 19
-- characters unchanged only if they are one (2026-11-31 comes back as 2026-12-01). A time
-- that is none would be stored, then fail every read of it.
-- "Not in the future" is measured against the database clock, one second of tolerance
-- for clock resolution. A row stamped later than it was written is an intended time, not
-- the real one (E-22), and stays invisible to every read until then.


-- 1. Once a decision is recorded, what was decided on is frozen (INV-021, INV-022,
-- INV-023): no claim or evidence link is added or corrected afterwards. The approver saw
-- these and no others. Updates and deletes were already refused by 0001.

CREATE TRIGGER ledger.claim_frozen_once_decided BEFORE INSERT ON claim
WHEN EXISTS (SELECT 1 FROM approval_event AS a WHERE a.recommendation_id = NEW.recommendation_id)
BEGIN SELECT RAISE(ABORT, 'claims and evidence are frozen once the recommendation is decided'); END;

CREATE TRIGGER ledger.evidence_frozen_once_decided BEFORE INSERT ON evidence_link
WHEN EXISTS (SELECT 1 FROM claim AS c JOIN approval_event AS a
               ON a.recommendation_id = c.recommendation_id
              WHERE c.id = NEW.claim_id)
BEGIN SELECT RAISE(ABORT, 'claims and evidence are frozen once the recommendation is decided'); END;

-- And a decision comes after every claim and evidence link it decides on. A row stamped
-- a moment ahead, within the clock tolerance of section 4, could otherwise be written
-- before the decision yet read as recorded after it.
CREATE TRIGGER ledger.decision_after_what_it_decides BEFORE INSERT ON approval_event
WHEN EXISTS (SELECT 1 FROM claim AS c
              WHERE c.recommendation_id = NEW.recommendation_id
                AND c.recorded_at > NEW.recorded_at)
  OR EXISTS (SELECT 1 FROM claim AS c JOIN evidence_link AS e ON e.claim_id = c.id
              WHERE c.recommendation_id = NEW.recommendation_id
                AND e.recorded_at > NEW.recorded_at)
BEGIN SELECT RAISE(ABORT, 'a decision cannot come before the claims and evidence it decides on'); END;


-- 2. Decisions. Only a live draft is decided (doc 02 §3.1: a shadow draft never is), and
-- only after it was recorded. A decision is recorded when it is made: its time cannot be
-- set earlier or later (INV-022, E-22). A correction restates who recorded it; it never
-- reverses it and never moves its time. One decision per recommendation stays the unique
-- index of 0001.

CREATE TRIGGER ledger.decision_on_a_live_draft BEFORE INSERT ON approval_event
WHEN NOT EXISTS (SELECT 1 FROM recommendation AS r
                  WHERE r.id = NEW.recommendation_id AND r.track = 'live'
                    AND r.recorded_at <= NEW.at)
BEGIN SELECT RAISE(ABORT, 'a decision needs a live draft recorded before it'); END;

CREATE TRIGGER ledger.decision_recorded_when_made BEFORE INSERT ON approval_event
WHEN NEW.supersedes_id IS NULL AND NEW.at <> NEW.recorded_at
BEGIN SELECT RAISE(ABORT, 'a decision is recorded at the time it is made'); END;

CREATE TRIGGER ledger.decision_correction_keeps_the_decision BEFORE INSERT ON approval_event
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM approval_event AS o
     WHERE o.id = NEW.supersedes_id AND o.decision = NEW.decision AND o.at = NEW.at)
BEGIN SELECT RAISE(ABORT, 'a correction cannot reverse a decision or move its time'); END;


-- 3. Corrections keep what doc 02 identifies a row by: a risk assessment is its
-- recommendation and risk policy version (PRIM-018), an evidence link its claim and
-- observation (PRIM-011). An outcome is measured at its horizon (PRIM-013), so a
-- restatement keeps the evaluation time; moving it could admit a decision made after the
-- result was known.

CREATE TRIGGER ledger.risk_correction_keeps_its_policy BEFORE INSERT ON risk_assessment
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM risk_assessment AS o
     WHERE o.id = NEW.supersedes_id
       AND o.risk_policy_rule_version_id = NEW.risk_policy_rule_version_id)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;

CREATE TRIGGER ledger.evidence_correction_keeps_its_observation BEFORE INSERT ON evidence_link
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM evidence_link AS o
     WHERE o.id = NEW.supersedes_id AND o.observation_id = NEW.observation_id)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;

CREATE TRIGGER evaluation.outcome_correction_keeps_its_time BEFORE INSERT ON outcome
WHEN NEW.supersedes_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM outcome AS o
     WHERE o.id = NEW.supersedes_id AND o.evaluated_at = NEW.evaluated_at)
BEGIN SELECT RAISE(ABORT, 'a correction must replace an earlier row about the same thing'); END;


-- 4. Times, per table: the stored format; not recorded in the future; an event happens
-- before it is recorded; a row is recorded no earlier than the record it belongs to in the
-- same schema (rows in other schemas: see ../connection_guards.sql). Together with the
-- rules above, a read as of a past time cannot change unless a writer back-dates a row,
-- which the API never does (see the remaining risks in docs/competition-readiness).

CREATE TRIGGER pit.instrument_times_hold BEFORE INSERT ON instrument
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
END;

CREATE TRIGGER pit.ticker_times_hold BEFORE INSERT ON instrument_ticker
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19))
        OR (NEW.valid_from NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.valid_from, 1, 19)) IS NOT substr(NEW.valid_from, 1, 19))
        OR (NEW.valid_to NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.valid_to, 1, 19)) IS NOT substr(NEW.valid_to, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
    SELECT RAISE(ABORT, 'a row cannot be recorded before the record it belongs to')
     WHERE NEW.recorded_at < (SELECT p.recorded_at FROM instrument AS p WHERE p.id = NEW.instrument_id);
END;

CREATE TRIGGER registry.actor_times_hold BEFORE INSERT ON actor
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19))
        OR (NEW.valid_from NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.valid_from, 1, 19)) IS NOT substr(NEW.valid_from, 1, 19))
        OR (NEW.valid_to NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.valid_to, 1, 19)) IS NOT substr(NEW.valid_to, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
END;

CREATE TRIGGER registry.horizon_times_hold BEFORE INSERT ON horizon
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
END;

CREATE TRIGGER ledger.recommendation_times_hold BEFORE INSERT ON recommendation
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
END;

CREATE TRIGGER ledger.claim_times_hold BEFORE INSERT ON claim
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
    SELECT RAISE(ABORT, 'a row cannot be recorded before the record it belongs to')
     WHERE NEW.recorded_at < (SELECT p.recorded_at FROM recommendation AS p WHERE p.id = NEW.recommendation_id);
END;

CREATE TRIGGER ledger.evidence_times_hold BEFORE INSERT ON evidence_link
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
    SELECT RAISE(ABORT, 'a row cannot be recorded before the record it belongs to')
     WHERE NEW.recorded_at < (SELECT p.recorded_at FROM claim AS p WHERE p.id = NEW.claim_id);
END;

CREATE TRIGGER ledger.risk_times_hold BEFORE INSERT ON risk_assessment
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19))
        OR (NEW.computed_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.computed_at, 1, 19)) IS NOT substr(NEW.computed_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
    SELECT RAISE(ABORT, 'an event cannot be recorded before it happens')
     WHERE NEW.computed_at > NEW.recorded_at;
    SELECT RAISE(ABORT, 'a row cannot be recorded before the record it belongs to')
     WHERE NEW.recorded_at < (SELECT p.recorded_at FROM recommendation AS p WHERE p.id = NEW.recommendation_id);
END;

-- `at` needs no check of its own: it equals recorded_at, or the `at` of the row corrected.
CREATE TRIGGER ledger.decision_times_hold BEFORE INSERT ON approval_event
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
END;

CREATE TRIGGER evaluation.outcome_times_hold BEFORE INSERT ON outcome
BEGIN
    SELECT RAISE(ABORT, 'a time must be a real UTC time in the stored format')
     WHERE (NEW.recorded_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.recorded_at, 1, 19)) IS NOT substr(NEW.recorded_at, 1, 19))
        OR (NEW.evaluated_at NOT GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9].[0-9][0-9][0-9][0-9][0-9][0-9]Z'
         OR strftime('%Y-%m-%dT%H:%M:%S', substr(NEW.evaluated_at, 1, 19)) IS NOT substr(NEW.evaluated_at, 1, 19));
    SELECT RAISE(ABORT, 'a row cannot be recorded in the future')
     WHERE NEW.recorded_at > strftime('%Y-%m-%dT%H:%M:%f', 'now', '+1 seconds') || '999Z';
    -- N2-04: an outcome evaluated after it was recorded would let a read as of a past time
    -- depend on decisions recorded after that time (INV-010).
    SELECT RAISE(ABORT, 'an event cannot be recorded before it happens')
     WHERE NEW.evaluated_at > NEW.recorded_at;
END;
