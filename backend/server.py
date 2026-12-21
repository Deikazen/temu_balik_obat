import json
import os
import sys
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.file_manager import DocumentFileManager
from backend.preprocessor import TextPreprocessor
from backend.vsm_engine import VSMSearchEngine

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
HOST = "127.0.0.1"
PORT = 8000
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}

file_manager = DocumentFileManager(directory="documents")
# Sastrawi memuat kamus dan menyimpan cache stem per kata, jadi pakai satu instance.
preprocessor = TextPreprocessor()

_engine = None
_engine_signature = None


def get_engine():
    """Bangun ulang indeks VSM hanya bila isi folder dokumen berubah."""
    global _engine, _engine_signature
    files = file_manager.list_files()
    signature = tuple(
        (f["filename"], f["size_bytes"], os.path.getmtime(f["path"])) for f in files)
    if _engine is None or signature != _engine_signature:
        corpus = {f["filename"]: file_manager.read_file(f["filename"]) for f in files}
        _engine = VSMSearchEngine(corpus, preprocessor=preprocessor) if corpus else None
        _engine_signature = signature
    return _engine


class RequestHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: object, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/files":
            return self._json({"files": file_manager.list_files()})
        if parsed.path == "/api/file":
            name = (parse_qs(parsed.query).get("name") or [""])[0]
            try:
                content = file_manager.read_file(name)
            except (FileNotFoundError, OSError) as exc:
                return self._json({"error": str(exc)}, 404)
            return self._json({"filename": name, "content": content})
        self._serve_static(parsed.path)

    def _serve_static(self, path: str) -> None:
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        target = (FRONTEND_DIR / rel).resolve()
        if FRONTEND_DIR not in target.parents or not target.is_file():
            return self._send(404, b"Not Found", "text/plain; charset=utf-8")
        content_type = CONTENT_TYPES.get(target.suffix, "application/octet-stream")
        self._send(200, target.read_bytes(), content_type)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        data = self._read_json()
        if parsed.path == "/api/preprocess":
            filename = str(data.get("filename", ""))
            try:
                content = file_manager.read_file(filename)
            except (FileNotFoundError, OSError) as exc:
                return self._json({"error": str(exc)}, 404)
            return self._json(preprocessor.process_document(content))
        if parsed.path == "/api/search":
            query = str(data.get("query", "")).strip()
            if not query:
                return self._json({"error": "Query tidak boleh kosong."}, 400)
            engine = get_engine()
            if engine is None:
                return self._json(
                    {"error": f"Folder '{file_manager.directory}' tidak memiliki dokumen."}, 400)
            result = engine.search_all_documents(query)
            return self._json({
                "query_preprocessing": result["query_preprocessing"],
                "query_tfidf": result["query_tfidf"],
                "query_norm": result["query_norm"],
                "results": [asdict(item) for item in result["results"]],
            })
        self._json({"error": "Endpoint tidak dikenal."}, 404)


def run() -> None:
    if not file_manager.list_files():
        print(f"Folder '{file_manager.directory}' kosong. Jalankan dulu: "
              "python scripts/create_sample_docs.py")
    else:
        print("Menyiapkan indeks dokumen (Sastrawi)...")
        get_engine()
    server = ThreadingHTTPServer((HOST, PORT), RequestHandler)
    print(f"UI berjalan di http://{HOST}:{PORT} (Ctrl+C untuk berhenti)")
    server.serve_forever()


if __name__ == "__main__":
    run()
