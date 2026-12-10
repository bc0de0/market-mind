"""Source documents and what was read from them (doc 10, paths 7 and 8; BL-008)."""

from fastapi.testclient import TestClient

from .support import get, ids, many, one

BEFORE_THE_NEWS = "2026-11-12T08:10:00Z"
AFTER_THE_NEWS = "2026-11-12T08:30:00Z"


def test_documents_are_newest_first_by_retrieval(client: TestClient) -> None:
    rows = many(get(client, "/v1/documents", kind="news"))
    assert ids(rows, "document_id") == ["doc-012", "doc-009", "doc-010"]


def test_a_document_is_known_only_once_retrieved(client: TestClient) -> None:
    before = many(get(client, "/v1/documents", BEFORE_THE_NEWS, kind="news"))
    after = many(get(client, "/v1/documents", AFTER_THE_NEWS, kind="news"))
    assert "doc-009" not in ids(before, "document_id")
    assert "doc-009" in ids(after, "document_id")


def test_documents_filter_by_instrument(client: TestClient) -> None:
    rows = many(get(client, "/v1/documents", instrument_id="ins-001", kind="results"))
    assert ids(rows, "document_id") == ["doc-011", "doc-002", "doc-001"]


def test_a_document_gives_its_source_and_hash_and_never_its_text(client: TestClient) -> None:
    document = one(get(client, "/v1/documents/doc-001"))
    assert document["content_hash"].startswith("sha256:")
    assert document["origin"].startswith("https://example.invalid/")
    assert "text" not in document  # BL-003: display needs a licence not yet read
    assert "body" not in document


def test_a_transcribed_figure_names_its_span(client: TestClient) -> None:
    facts = one(get(client, "/v1/documents/doc-001"))["observations"]
    assert ids(facts, "observation_id") == ["obs-101", "obs-102", "obs-103"]
    assert all(fact["source_span"] and fact["class"] == "transcribed" for fact in facts)


def test_a_judgement_is_a_category_and_never_a_number(client: TestClient) -> None:
    (judgement,) = one(get(client, "/v1/documents/doc-009"))["observations"]
    assert judgement["class"] == "judgement"
    assert judgement["text"] == "adverse"
    assert judgement["value"] is None  # INV-020
    assert judgement["model_version_id"] == "mv-001"


def test_a_judgement_on_a_document_from_before_the_cutoff_is_flagged(client: TestClient) -> None:
    (old,) = one(get(client, "/v1/documents/doc-013"))["observations"]
    (new,) = one(get(client, "/v1/documents/doc-009"))["observations"]
    assert old["cutoff_flag"] is True  # INV-014
    assert new["cutoff_flag"] is False


def test_price_files_are_documents_too(client: TestClient) -> None:
    rows = many(get(client, "/v1/documents", kind="price_file", limit="1"))
    # The US file of the last day arrives after the IN one, so it is the newest.
    assert rows[0]["document_id"] == "doc-px-us-20261130"
