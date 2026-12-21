import hashlib
import os
from pathlib import Path
from typing import Dict, List, Optional

from docx import Document
from pypdf import PdfReader

SUPPORTED_EXTENSIONS = (".txt", ".pdf", ".docx")
TEXT_CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache" / "text"


def _extract_pdf(path: str) -> str:
    reader = PdfReader(path)
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _extract_docx(path: str) -> str:
    doc = Document(path)
    lines = [paragraph.text for paragraph in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            lines.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(lines)


class DocumentFileManager:
    def __init__(self, directory: str = "documents"):
        self.directory = directory

    def set_directory(self, new_directory: str) -> None:
        self.directory = new_directory

    def list_files(self, extension: Optional[str] = None) -> List[Dict[str, object]]:
        """Menampilkan daftar file yang didukung (rekursif) beserta ukuran filenya."""
        if not os.path.isdir(self.directory):
            return []

        files_info = []
        for root, _dirs, fnames in os.walk(self.directory):
            for fname in fnames:
                lower = fname.lower()
                if extension and not lower.endswith(extension):
                    continue
                if not extension and not lower.endswith(SUPPORTED_EXTENSIONS):
                    continue
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, self.directory).replace(os.sep, "/")
                files_info.append({
                    "filename": rel_path,
                    "path": full_path,
                    "size_bytes": os.path.getsize(full_path),
                })
        files_info.sort(key=lambda item: str(item["filename"]).lower())
        return files_info

    def read_file(self, filename: str) -> str:
        """Membaca isi teks dari file .txt/.pdf/.docx (path relatif terhadap direktori aktif)."""
        base = os.path.realpath(self.directory)
        full_path = os.path.realpath(os.path.join(base, filename))
        try:
            inside = os.path.commonpath([base, full_path]) == base
        except ValueError:
            inside = False
        if not inside or not os.path.isfile(full_path):
            raise FileNotFoundError(
                f"File '{filename}' tidak ditemukan di folder '{self.directory}'.")

        ext = os.path.splitext(full_path)[1].lower()
        if ext == ".txt":
            with open(full_path, "r", encoding="utf-8") as f:
                return f.read()
        if ext in (".pdf", ".docx"):
            return self._read_extracted(full_path, ext)
        raise ValueError(f"Format file '{ext}' tidak didukung.")

    def _read_extracted(self, full_path: str, ext: str) -> str:
        """Ekstrak teks PDF/DOCX dengan cache di disk (kunci: path + mtime + ukuran)."""
        stat = os.stat(full_path)
        key = hashlib.md5(
            f"{full_path}|{stat.st_mtime_ns}|{stat.st_size}".encode("utf-8")).hexdigest()
        cache_file = TEXT_CACHE_DIR / f"{key}.txt"
        if cache_file.is_file():
            return cache_file.read_text(encoding="utf-8")

        text = _extract_pdf(full_path) if ext == ".pdf" else _extract_docx(full_path)
        TEXT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(text, encoding="utf-8")
        return text

    def load_all_documents(self, extension: Optional[str] = None) -> Dict[str, str]:
        """Memuat seluruh dokumen dalam direktori ke dalam dictionary {filename: isi_teks}."""
        corpus: Dict[str, str] = {}
        for item in self.list_files(extension=extension):
            fname = str(item["filename"])
            corpus[fname] = self.read_file(fname)
        return corpus
