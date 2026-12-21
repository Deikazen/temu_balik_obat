import os
from typing import Dict, List


class DocumentFileManager:
    def __init__(self, directory: str = "documents"):
        self.directory = directory

    def set_directory(self, new_directory: str) -> None:
        self.directory = new_directory

    def list_files(self, extension: str = ".txt") -> List[Dict[str, object]]:
        """Menampilkan daftar file dalam direktori beserta ukuran filenya."""
        if not os.path.exists(self.directory) or not os.path.isdir(self.directory):
            return []

        files_info = []
        for fname in sorted(os.listdir(self.directory)):
            full_path = os.path.join(self.directory, fname)
            if os.path.isfile(full_path) and fname.lower().endswith(extension):
                files_info.append({
                    "filename": fname,
                    "path": full_path,
                    "size_bytes": os.path.getsize(full_path),
                })
        return files_info

    def read_file(self, filename: str) -> str:
        """Membaca isi teks dari satu dokumen file tertentu."""
        safe_name = os.path.basename(filename)
        full_path = os.path.join(self.directory, safe_name)

        if not os.path.isfile(full_path):
            raise FileNotFoundError(
                f"File '{safe_name}' tidak ditemukan di folder '{self.directory}'.")

        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()

    def load_all_documents(self, extension: str = ".txt") -> Dict[str, str]:
        """Memuat seluruh dokumen dalam direktori ke dalam dictionary {filename: isi_teks}."""
        corpus: Dict[str, str] = {}
        for item in self.list_files(extension=extension):
            fname = str(item["filename"])
            corpus[fname] = self.read_file(fname)
        return corpus
