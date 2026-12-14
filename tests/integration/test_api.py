"""API integration tests for ARGON FastAPI backend."""

from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from interface.backend.main import app
from tests.fixtures.pdf_generator import create_single_column_dictionary_pdf

client = TestClient(app)


def test_health_and_models_endpoints() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "torch" in data

    m = client.get("/api/models")
    assert m.status_code == 200
    assert len(m.json()["backends"]) >= 3


def test_upload_process_export_and_correction_flow(tmp_path: Path) -> None:
    pdf_path, _ = create_single_column_dictionary_pdf(tmp_path / "api_test.pdf")
    with pdf_path.open("rb") as f:
        r = client.post(
            "/api/dictionaries",
            data={"dictionary_id": "api_test_dict", "title": "API Test Dict", "languages": "ibibio,en"},
            files={"pdf_file": ("api_test.pdf", f, "application/pdf")},
        )
    assert r.status_code == 200
    assert r.json()["status"] == "uploaded"

    proc = client.post("/api/dictionaries/api_test_dict/process")
    assert proc.status_code == 200
    pdata = proc.json()
    assert pdata["validation"]["valid"] is True
    assert pdata["validation"]["num_entries"] == 3

    exp_mdf = client.get("/api/dictionaries/api_test_dict/export/mdf")
    assert exp_mdf.status_code == 200
    assert "\\lx DÏM'-E" in exp_mdf.text

    exp_txt = client.get("/api/dictionaries/api_test_dict/export/transcription")
    assert exp_txt.status_code == 200
    assert "<b>DÏM'-E</b>" in exp_txt.text

    img_resp = client.get("/api/dictionaries/api_test_dict/page/1/image")
    assert img_resp.status_code == 200
    assert img_resp.headers["content-type"] == "image/png"
