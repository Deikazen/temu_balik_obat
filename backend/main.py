import os
import sys
import threading
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.file_manager import DocumentFileManager
from backend.preprocessor import TextPreprocessor
from backend.vsm_engine import VSMSearchEngine

FRONTEND_DIR = ROOT / "frontend" / "dist"
DOCUMENTS_DIR = ROOT / "documents"

file_manager = DocumentFileManager(directory=str(DOCUMENTS_DIR))
# Sastrawi memuat kamus dan menyimpan cache stem per kata, jadi pakai satu instance.
preprocessor = TextPreprocessor()

_engine = None
_engine_signature = None
_engine_lock = threading.Lock()


def get_engine():
    """Bangun ulang indeks VSM hanya bila isi folder dokumen berubah."""
    global _engine, _engine_signature
    with _engine_lock:
        files = file_manager.list_files()
        signature = tuple(
            (f["filename"], f["size_bytes"], os.path.getmtime(f["path"])) for f in files)
        if _engine is None or signature != _engine_signature:
            corpus = {f["filename"]: file_manager.read_file(f["filename"]) for f in files}
            _engine = VSMSearchEngine(corpus, preprocessor=preprocessor) if corpus else None
            _engine_signature = signature
        return _engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not FRONTEND_DIR.is_dir():
        print("Folder frontend/dist belum ada. Jalankan 'npm run build' di folder frontend/,")
        print("atau pakai mode dev: 'npm run dev' di frontend/ lalu buka http://localhost:5173")
    if not file_manager.list_files():
        print(f"Folder '{file_manager.directory}' kosong. Jalankan dulu: "
              "python scripts/create_sample_docs.py")
    else:
        # Indeks dibangun di latar belakang agar server & UI langsung bisa dipakai.
        print("Menyiapkan indeks dokumen (Sastrawi) di latar belakang...")
        threading.Thread(target=get_engine, name="vsm-index", daemon=True).start()
    yield


app = FastAPI(title="Temu Balik Informasi Rekomendasi Obat", lifespan=lifespan)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_request: Request, exc: StarletteHTTPException):
    # Frontend membaca pesan error dari field "error".
    return JSONResponse({"error": str(exc.detail)}, status_code=exc.status_code)


class PreprocessRequest(BaseModel):
    filename: str = ""


class SearchRequest(BaseModel):
    query: str = ""


@app.get("/api/files")
def list_files():
    return {"files": file_manager.list_files()}


@app.get("/api/file")
def read_file(name: str = ""):
    try:
        content = file_manager.read_file(name)
    except (FileNotFoundError, OSError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"filename": name, "content": content}


@app.post("/api/preprocess")
def preprocess(payload: PreprocessRequest):
    try:
        content = file_manager.read_file(payload.filename)
    except (FileNotFoundError, OSError, ValueError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return preprocessor.process_document(content)


@app.post("/api/search")
def search(payload: SearchRequest):
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query tidak boleh kosong.")
    engine = get_engine()
    if engine is None:
        raise HTTPException(
            status_code=400,
            detail=f"Folder '{file_manager.directory}' tidak memiliki dokumen.")
    result = engine.search_all_documents(query)
    return {
        "query_preprocessing": result["query_preprocessing"],
        "query_tfidf": result["query_tfidf"],
        "query_norm": result["query_norm"],
        "results": [asdict(item) for item in result["results"]],
    }


if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
