"""ARGON FastAPI Backend — exposes Argon-OCR, Argon-LEX, Argon-Combined, Provenance & Benchmarks."""

from __future__ import annotations

import json
import platform
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import fitz
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

_REPO_ROOT = Path(__file__).resolve().parents[2]
_COMB_ROOT = _REPO_ROOT / "Argon-Combined"
for _p in (str(_REPO_ROOT), str(_COMB_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from shared.evaluation.official_tools import is_official_eval_available, is_official_mdf_check_available  # noqa: E402
from shared.schemas.genome_schema import RuleStatus  # noqa: E402
from shared.schemas.provenance_schema import HumanCorrection  # noqa: E402
from src.adapters.lex_adapter import update_genome_rule  # noqa: E402
from src.integration.correction_refiner import apply_rule_proposal, propose_rule_from_corrections  # noqa: E402
from src.orchestration.combined_orchestrator import run_combined_pipeline  # noqa: E402

DATA_DIR = _REPO_ROOT / "data"
PROJECTS_DIR = DATA_DIR / "processed" / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
BENCHMARK_JSON = _REPO_ROOT / "experiments" / "results" / "benchmark_results.json"

app = FastAPI(
    title="ARGON Research API",
    description="Adaptive, Evidence-Grounded Collaborative Dictionary Digitization (SIGTYP 2027)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _project_dir(dict_id: str) -> Path:
    safe = "".join(c for c in dict_id if c.isalnum() or c in ("-", "_"))
    if not safe:
        raise HTTPException(status_code=400, detail="Invalid dictionary ID")
    return PROJECTS_DIR / safe


def _load_project_meta(dict_id: str) -> Dict[str, Any]:
    pdir = _project_dir(dict_id)
    meta_file = pdir / "meta.json"
    if not meta_file.exists():
        raise HTTPException(status_code=404, detail=f"Dictionary '{dict_id}' not found")
    return json.loads(meta_file.read_text(encoding="utf-8"))


@app.get("/api/health")
def get_health() -> Dict[str, Any]:
    import torch
    return {
        "status": "ok",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "torch": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "tesseract_installed": shutil.which("tesseract") is not None,
        "st2027_eval_installed": is_official_eval_available(),
        "st2027_check_mdf_installed": is_official_mdf_check_available(),
    }


@app.get("/api/models")
def get_models() -> Dict[str, Any]:
    tess = shutil.which("tesseract") is not None
    return {
        "backends": [
            {
                "id": "native_pdf",
                "name": "PyMuPDF Native Unicode + Typography Extractor",
                "installed": True,
                "license": "AGPL-3.0 / PyMuPDF",
                "cpu_compatible": True,
                "scripts": ["Unicode (All LTR/RTL)"],
            },
            {
                "id": "tesseract",
                "name": "Tesseract OCR Adapter",
                "installed": tess,
                "license": "Apache-2.0",
                "cpu_compatible": True,
                "scripts": ["Multilingual (requires traineddata)"],
            },
            {
                "id": "opencv_region_fallback",
                "name": "OpenCV Morphological Line-Region Detector (Safe Fallback)",
                "installed": True,
                "license": "Apache-2.0",
                "cpu_compatible": True,
                "scripts": ["Layout-agnostic region detection"],
            },
            {
                "id": "dictionary_genome_parser",
                "name": "ARGON-LEX Dictionary Genome Parser",
                "installed": True,
                "license": "Apache-2.0",
                "cpu_compatible": True,
                "scripts": ["Script-agnostic structural induction"],
            },
        ]
    }


@app.get("/api/dictionaries")
def list_dictionaries() -> List[Dict[str, Any]]:
    items = []
    for pdir in sorted(PROJECTS_DIR.iterdir()):
        meta_file = pdir / "meta.json"
        if meta_file.exists():
            items.append(json.loads(meta_file.read_text(encoding="utf-8")))
    return items


@app.post("/api/dictionaries")
async def create_dictionary(
    dictionary_id: str = Form(...),
    title: str = Form(""),
    languages: str = Form(""),
    gloss_language_marker: str = Form("ge"),
    pdf_file: UploadFile = File(...),
    intro_file: Optional[UploadFile] = File(None),
) -> Dict[str, Any]:
    if not pdf_file.filename or not pdf_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Main file must be a .pdf")
    pdir = _project_dir(dictionary_id)
    pdir.mkdir(parents=True, exist_ok=True)

    pdf_path = pdir / "dictionary.pdf"
    pdf_path.write_bytes(await pdf_file.read())

    intro_path: Optional[Path] = None
    if intro_file is not None and intro_file.filename:
        intro_path = pdir / "introduction.pdf"
        intro_path.write_bytes(await intro_file.read())

    doc = fitz.open(str(pdf_path))
    num_pages = len(doc)
    doc.close()

    meta = {
        "dictionary_id": pdir.name,
        "title": title or pdir.name,
        "languages": [x.strip() for x in languages.split(",") if x.strip()],
        "gloss_language_marker": gloss_language_marker,
        "num_pages": num_pages,
        "has_intro": intro_path is not None,
        "status": "uploaded",
    }
    (pdir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


@app.post("/api/dictionaries/{dict_id}/process")
def process_dictionary(
    dict_id: str,
    use_genome: bool = True,
    use_constrained_feedback: bool = True,
) -> Dict[str, Any]:
    meta = _load_project_meta(dict_id)
    pdir = _project_dir(dict_id)
    pdf_path = pdir / "dictionary.pdf"
    intro_path = pdir / "introduction.pdf"

    res = run_combined_pipeline(
        pdf_path=pdf_path,
        dictionary_id=dict_id,
        intro_pdf_path=intro_path if intro_path.exists() else None,
        render_dir=pdir / "rendered",
        languages=meta.get("languages") or None,
        gloss_language_marker=meta.get("gloss_language_marker", "ge"),
        use_genome=use_genome,
        use_constrained_feedback=use_constrained_feedback,
    )

    (pdir / "result.json").write_text(res.model_dump_json(indent=2), encoding="utf-8")
    (pdir / f"{dict_id}.txt").write_text(res.transcription.full_text, encoding="utf-8")
    (pdir / f"{dict_id}.mdf").write_text(res.mdf_document.raw_mdf, encoding="utf-8")

    meta["status"] = "processed"
    meta["num_entries"] = res.validation.num_entries
    meta["mdf_valid"] = res.validation.valid
    meta["runtime_seconds"] = res.total_runtime_seconds
    (pdir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return res.model_dump()


@app.get("/api/dictionaries/{dict_id}")
def get_dictionary(dict_id: str) -> Dict[str, Any]:
    meta = _load_project_meta(dict_id)
    pdir = _project_dir(dict_id)
    res_file = pdir / "result.json"
    corr_file = pdir / "corrections.json"
    return {
        "meta": meta,
        "result": json.loads(res_file.read_text(encoding="utf-8")) if res_file.exists() else None,
        "corrections": json.loads(corr_file.read_text(encoding="utf-8")) if corr_file.exists() else [],
    }


@app.get("/api/dictionaries/{dict_id}/page/{page_number}/image")
def get_page_image(dict_id: str, page_number: int) -> FileResponse:
    pdir = _project_dir(dict_id)
    pdf_path = pdir / "dictionary.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF not found")
    render_dir = pdir / "rendered"
    render_dir.mkdir(parents=True, exist_ok=True)
    img_path = render_dir / f"page_{page_number:04d}.png"
    if not img_path.exists():
        doc = fitz.open(str(pdf_path))
        try:
            if page_number < 1 or page_number > len(doc):
                raise HTTPException(status_code=404, detail="Page out of range")
            page = doc.load_page(page_number - 1)
            pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
            pix.save(str(img_path))
        finally:
            doc.close()
    return FileResponse(str(img_path), media_type="image/png")


class RuleUpdateBody(BaseModel):
    status: RuleStatus
    note: Optional[str] = None


@app.post("/api/dictionaries/{dict_id}/genome/rules/{rule_id}")
def update_rule(dict_id: str, rule_id: str, body: RuleUpdateBody) -> Dict[str, Any]:
    pdir = _project_dir(dict_id)
    res_file = pdir / "result.json"
    if not res_file.exists():
        raise HTTPException(status_code=404, detail="Process dictionary first")
    data = json.loads(res_file.read_text(encoding="utf-8"))
    from shared.schemas.genome_schema import DictionaryGenome
    genome = DictionaryGenome.model_validate(data["genome"])
    updated = update_genome_rule(genome, rule_id, body.status, note=body.note)
    data["genome"] = updated.model_dump()
    res_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data["genome"]


class CorrectionBody(BaseModel):
    target_type: str
    target_id: str
    original_value: str
    corrected_value: str
    page_number: Optional[int] = None
    line_index: Optional[int] = None
    note: Optional[str] = None


@app.post("/api/dictionaries/{dict_id}/corrections")
def submit_correction(dict_id: str, body: CorrectionBody) -> Dict[str, Any]:
    pdir = _project_dir(dict_id)
    res_file = pdir / "result.json"
    if not res_file.exists():
        raise HTTPException(status_code=404, detail="Process dictionary first")

    corr_file = pdir / "corrections.json"
    corrections: List[Dict[str, Any]] = (
        json.loads(corr_file.read_text(encoding="utf-8")) if corr_file.exists() else []
    )
    new_corr = HumanCorrection(
        correction_id=f"corr_{uuid.uuid4().hex[:8]}",
        dictionary_id=dict_id,
        **body.model_dump(),
    )
    corrections.append(new_corr.model_dump())
    corr_file.write_text(json.dumps(corrections, indent=2), encoding="utf-8")

    data = json.loads(res_file.read_text(encoding="utf-8"))
    from shared.schemas.genome_schema import DictionaryGenome
    genome = DictionaryGenome.model_validate(data["genome"])
    corr_objs = [HumanCorrection.model_validate(c) for c in corrections]
    proposals = propose_rule_from_corrections(
        dictionary_id=dict_id,
        corrections=corr_objs,
        transcription_text=data["transcription"]["full_text"],
        genome=genome,
    )
    return {
        "correction": new_corr.model_dump(),
        "rule_proposals": [p.model_dump() for p in proposals],
    }


@app.get("/api/dictionaries/{dict_id}/export/mdf")
def export_mdf(dict_id: str) -> PlainTextResponse:
    pdir = _project_dir(dict_id)
    mdf_file = pdir / f"{dict_id}.mdf"
    if not mdf_file.exists():
        raise HTTPException(status_code=404, detail="MDF not generated yet")
    return PlainTextResponse(mdf_file.read_text(encoding="utf-8"))


@app.get("/api/dictionaries/{dict_id}/export/transcription")
def export_transcription(dict_id: str) -> PlainTextResponse:
    pdir = _project_dir(dict_id)
    txt_file = pdir / f"{dict_id}.txt"
    if not txt_file.exists():
        raise HTTPException(status_code=404, detail="Transcription not generated yet")
    return PlainTextResponse(txt_file.read_text(encoding="utf-8"))


@app.get("/api/benchmarks")
def get_benchmarks() -> Dict[str, Any]:
    if not BENCHMARK_JSON.exists():
        return {"results": [], "available": False}
    return {"results": json.loads(BENCHMARK_JSON.read_text(encoding="utf-8")), "available": True}


@app.post("/api/benchmarks/run")
def run_benchmarks() -> Dict[str, Any]:
    from scripts.reproduce_experiments import run_all_benchmarks
    rows = run_all_benchmarks(_REPO_ROOT / "experiments" / "results")
    return {"results": rows, "available": True}
