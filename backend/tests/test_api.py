from fastapi.testclient import TestClient

from aiact_rag.api import app

client = TestClient(app)


def test_health_and_options():
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["provisions"] == 306
    assert "bm25" in client.get("/api/options").json()["retrievers"]


def test_ask_extractive_mode_returns_sources():
    r = client.post(
        "/api/ask", json={"question": "What are the fines for prohibited AI practices?", "retriever": "bm25"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["llm"]["provider"] == "none"
    assert len(body["sources"]) == 5 and body["citations"]
    assert body["sources"][0]["url"].startswith("https://eur-lex.europa.eu/")


def test_validation_and_errors():
    assert client.post("/api/ask", json={"question": "x"}).status_code == 422
    assert client.post("/api/ask", json={"question": "fines?", "retriever": "nope"}).status_code == 400
    assert client.get("/api/provisions/art_999").status_code == 404
    assert client.get("/api/provisions/art_5").json()["title"] == "Prohibited AI practices"
