-- Settings and guards for every connection the app is built on. ensure_guards() runs this
-- file; create_schema and create_app both call it. They bind every write made through such
-- a connection, the API's and any other. A connection opened some other way, outside the
-- app, would not have them: that is administrative access, outside the application's
-- boundary.

-- References within a schema hold (the FOREIGN KEYs of the migrations).
PRAGMA foreign_keys = ON;
-- INV-021: INSERT OR REPLACE deletes the row it replaces, and only with this on does that
-- delete fire the append-only triggers. Without it, a REPLACE rewrites a record in place.
PRAGMA recursive_triggers = ON;

-- Each schema is an attached database, and a trigger stored in one cannot read another.
-- A TEMP trigger can: it belongs to the connection, so the guards below are created here.

-- INV-022: a decision names an actor, by stable ID, who held the approver role when it
-- was made, by their record as known when it was recorded, and who was on record by the
-- time it was made: a correction cannot name someone registered afterwards.
CREATE TEMP TRIGGER IF NOT EXISTS decision_by_an_approver
BEFORE INSERT ON ledger.approval_event
WHEN NOT EXISTS (SELECT 1 FROM registry.actor AS ac
     WHERE ac.actor_id = NEW.approver_actor_id AND ac.role = 'approver'
       AND ac.valid_from <= NEW.at AND (ac.valid_to IS NULL OR ac.valid_to > NEW.at)
       AND ac.recorded_at <= NEW.recorded_at
       AND NOT EXISTS (SELECT 1 FROM registry.actor AS s
                        WHERE s.supersedes_id = ac.id AND s.recorded_at <= NEW.recorded_at)
       AND EXISTS (SELECT 1 FROM registry.actor AS o
                    WHERE o.id = ac.actor_id AND o.recorded_at <= NEW.at))
BEGIN SELECT RAISE(ABORT, 'a decision needs an approver who held the role at the time'); END;

-- INV-013: an approval issues the recommendation on a horizon still in the registered set
-- when the approval is recorded.
CREATE TEMP TRIGGER IF NOT EXISTS approval_on_a_registered_horizon
BEFORE INSERT ON ledger.approval_event
WHEN NEW.decision = 'approve' AND NOT EXISTS (
     SELECT 1 FROM ledger.recommendation AS r JOIN registry.horizon AS h ON h.label = r.horizon
      WHERE r.id = NEW.recommendation_id AND h.recorded_at <= NEW.recorded_at
        AND NOT EXISTS (SELECT 1 FROM registry.horizon AS s
                         WHERE s.supersedes_id = h.id AND s.recorded_at <= NEW.recorded_at))
BEGIN SELECT RAISE(ABORT, 'an approval needs a horizon registered when it is made (INV-013)'); END;

-- An outcome scores a recommendation, named by stable ID, evaluated after it was recorded.
CREATE TEMP TRIGGER IF NOT EXISTS outcome_names_recommendation
BEFORE INSERT ON evaluation.outcome
WHEN NOT EXISTS (SELECT 1 FROM ledger.recommendation AS r
     WHERE r.id = NEW.recommendation_id AND r.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;
CREATE TEMP TRIGGER IF NOT EXISTS outcome_after_its_recommendation
BEFORE INSERT ON evaluation.outcome
WHEN NEW.evaluated_at < (SELECT r.recorded_at FROM ledger.recommendation AS r
                          WHERE r.id = NEW.recommendation_id)
BEGIN SELECT RAISE(ABORT, 'a row cannot be recorded before the record it belongs to'); END;

-- A recommendation is about a known instrument, named by stable ID (E-34), recorded
-- before it.
CREATE TEMP TRIGGER IF NOT EXISTS recommendation_names_instrument
BEFORE INSERT ON ledger.recommendation
WHEN NOT EXISTS (SELECT 1 FROM pit.instrument AS i
     WHERE i.id = NEW.instrument_id AND i.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;
CREATE TEMP TRIGGER IF NOT EXISTS recommendation_after_its_instrument
BEFORE INSERT ON ledger.recommendation
WHEN NEW.recorded_at < (SELECT i.recorded_at FROM pit.instrument AS i
                         WHERE i.id = NEW.instrument_id)
BEGIN SELECT RAISE(ABORT, 'a row cannot be recorded before the record it belongs to'); END;

-- INV-013: the ledger rejects a recommendation with a horizon outside the registered set,
-- as registered when it is recorded.
CREATE TEMP TRIGGER IF NOT EXISTS recommendation_horizon_registered
BEFORE INSERT ON ledger.recommendation
WHEN NOT EXISTS (SELECT 1 FROM registry.horizon AS h
     WHERE h.label = NEW.horizon AND h.recorded_at <= NEW.recorded_at
       AND NOT EXISTS (SELECT 1 FROM registry.horizon AS s
                        WHERE s.supersedes_id = h.id AND s.recorded_at <= NEW.recorded_at))
BEGIN SELECT RAISE(ABORT, 'a recommendation needs a registered horizon (INV-013)'); END;
