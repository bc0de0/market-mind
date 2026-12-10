"""Put the mock records together as the `Records` the services read (E-08).

This is the one concrete store today. A real store hands the services the same
`Records` interface (`backend.models.records`), so no service changes when it comes.
"""

from backend.models.records import Records
from backend.repositories import (
    mock_document_data,
    mock_operations_data,
    mock_recommendation_data,
    mock_registry_data,
    mock_stock_data,
)


def build_records() -> Records:
    """Return every mock record. The same call always returns the same records (E-63)."""
    return Records(
        horizons=mock_registry_data.HORIZONS,
        issuers=mock_stock_data.ISSUERS,
        instruments=mock_stock_data.INSTRUMENTS,
        tickers=mock_stock_data.TICKERS,
        documents=(*mock_document_data.DOCUMENTS, *mock_stock_data.price_documents()),
        observations=(*mock_document_data.OBSERVATIONS, *mock_stock_data.price_observations()),
        actors=mock_registry_data.ACTORS,
        rule_versions=mock_registry_data.RULE_VERSIONS,
        model_versions=mock_registry_data.MODEL_VERSIONS,
        stage_events=mock_registry_data.STAGE_EVENTS,
        recommendations=mock_recommendation_data.RECOMMENDATIONS,
        risk_assessments=mock_recommendation_data.RISK_ASSESSMENTS,
        claims=mock_recommendation_data.CLAIMS,
        evidence_links=mock_recommendation_data.EVIDENCE_LINKS,
        approval_events=mock_recommendation_data.APPROVAL_EVENTS,
        outcomes=mock_recommendation_data.OUTCOMES,
        runs=mock_operations_data.RUNS,
        alerts=mock_operations_data.ALERTS,
        alert_events=mock_operations_data.ALERT_EVENTS,
    )
