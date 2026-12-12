"""Health and the value sets of the surface (doc 10, paths 1 and 2).

These two answers do not depend on a time, so they take no as_of. The horizons
are read from the stores, because the registered set is not a constant in code
(E-73, INV-013).
"""

from backend.core import vocabulary
from backend.models.stores import Stores
from backend.services.views import View


def health() -> View:
    """Say that the surface is up, which version it is, and that it is a mock."""
    return {"status": "ok", "surface_version": vocabulary.SURFACE_VERSION, "mock": True}


def reference(stores: Stores) -> View:
    """Return every closed value set a caller may send or receive."""
    return {
        "surface_version": vocabulary.SURFACE_VERSION,
        "markets": list(vocabulary.MARKETS),
        "horizons": list(stores.registry.horizons()),
        "directions": list(vocabulary.DIRECTIONS),
        "tracks": list(vocabulary.TRACKS),
        "recommendation_states": list(vocabulary.RECOMMENDATION_STATES),
        "decisions": list(vocabulary.DECISIONS),
        "risk_results": list(vocabulary.RISK_RESULTS),
        "document_kinds": list(vocabulary.DOCUMENT_KINDS),
        "observation_classes": list(vocabulary.OBSERVATION_CLASSES),
        "fundamental_fields": list(vocabulary.FUNDAMENTAL_FIELDS),
        "model_kinds": list(vocabulary.MODEL_KINDS),
        "model_stages": list(vocabulary.MODEL_STAGES),
        "gate_stages": list(vocabulary.GATE_STAGES),
        "roles": list(vocabulary.ROLES),
        "rule_kinds": list(vocabulary.RULE_KINDS),
        "pipelines": list(vocabulary.PIPELINES),
        "run_statuses": list(vocabulary.RUN_STATUSES),
        "alert_states": list(vocabulary.ALERT_STATES),
        "alert_kinds": list(vocabulary.ALERT_KINDS),
        "dispositions": list(vocabulary.DISPOSITIONS),
        "error_codes": list(vocabulary.ERROR_CODES),
    }
