-- Guards for references between schemas, created on every connection the app opens.
--
-- Each schema is an attached database, and a trigger stored in one cannot read another.
-- A TEMP trigger can: it belongs to the connection, so create_schema() adds these after
-- the migrations, every time. They guard every write made through the app's connection,
-- the API's and any other. A connection opened some other way would not have them.

-- INV-022: a decision names an actor, by stable ID, who held the approver role when it
-- was made, by their record as known when it was recorded.
CREATE TEMP TRIGGER IF NOT EXISTS decision_by_an_approver
BEFORE INSERT ON ledger.approval_event
WHEN NOT EXISTS (SELECT 1 FROM registry.actor AS ac
     WHERE ac.actor_id = NEW.approver_actor_id AND ac.role = 'approver'
       AND ac.valid_from <= NEW.at AND (ac.valid_to IS NULL OR ac.valid_to > NEW.at)
       AND ac.recorded_at <= NEW.recorded_at
       AND NOT EXISTS (SELECT 1 FROM registry.actor AS s
                        WHERE s.supersedes_id = ac.id AND s.recorded_at <= NEW.recorded_at))
BEGIN SELECT RAISE(ABORT, 'a decision needs an approver who held the role at the time'); END;

-- An outcome scores a recommendation, named by stable ID.
CREATE TEMP TRIGGER IF NOT EXISTS outcome_names_recommendation
BEFORE INSERT ON evaluation.outcome
WHEN NOT EXISTS (SELECT 1 FROM ledger.recommendation AS r
     WHERE r.id = NEW.recommendation_id AND r.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;

-- A recommendation is about a known instrument, named by stable ID (E-34).
CREATE TEMP TRIGGER IF NOT EXISTS recommendation_names_instrument
BEFORE INSERT ON ledger.recommendation
WHEN NOT EXISTS (SELECT 1 FROM pit.instrument AS i
     WHERE i.id = NEW.instrument_id AND i.supersedes_id IS NULL)
BEGIN SELECT RAISE(ABORT, 'a row must name an existing record by its stable ID, not a version'); END;

-- INV-013: the ledger rejects a recommendation with a horizon outside the registered set,
-- as registered when it is recorded.
CREATE TEMP TRIGGER IF NOT EXISTS recommendation_horizon_registered
BEFORE INSERT ON ledger.recommendation
WHEN NOT EXISTS (SELECT 1 FROM registry.horizon AS h
     WHERE h.label = NEW.horizon AND h.recorded_at <= NEW.recorded_at
       AND NOT EXISTS (SELECT 1 FROM registry.horizon AS s
                        WHERE s.supersedes_id = h.id AND s.recorded_at <= NEW.recorded_at))
BEGIN SELECT RAISE(ABORT, 'a recommendation needs a registered horizon (INV-013)'); END;
