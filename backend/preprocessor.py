import atexit
import json
import os
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Dict, Iterable, List, Tuple
import nltk
from nltk.corpus import stopwords
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache"
STEM_CACHE_FILE = CACHE_DIR / "stem_cache.json"
_WORKER_STEMMER = None


def _stem_batch(words: List[str]) -> List[str]:
    """Stem satu batch kata di proses worker (dipakai warm_stems)."""
    global _WORKER_STEMMER
    if _WORKER_STEMMER is None:
        _WORKER_STEMMER = StemmerFactory().create_stemmer()
    return [_WORKER_STEMMER.stem(word) for word in words]

# Negasi sengaja tidak dibuang: "tidak hamil" != "hamil".
NEGATIONS = {"tidak", "bukan", "jangan", "tanpa", "belum"}

# Muat stopwords bahasa Indonesia dari NLTK dengan fallback offline
try:
    nltk.data.find("corpora/stopwords")
    STOP_WORDS = set(stopwords.words("indonesian"))
except LookupError:
    try:
        nltk.download("stopwords", quiet=True)
        STOP_WORDS = set(stopwords.words("indonesian"))
    except Exception:
        STOP_WORDS = {
            "yang", "dan", "di", "ke", "dari", "ini", "itu", "dengan", "untuk",
            "pada", "adalah", "atau", "juga", "akan", "telah", "sudah", "bisa",
            "dapat", "oleh", "dalam", "sebagai", "karena", "jika", "saat",
            "serta", "para", "lebih", "sangat", "agar", "setelah", "sebelum",
            "hal", "secara", "antara", "merupakan", "tersebut", "yaitu",
        }
STOP_WORDS -= NEGATIONS


class TextPreprocessor:
    def __init__(self):
        # Sastrawi = implementasi algoritma Nazief & Adriani untuk bahasa Indonesia
        self.stemmer = StemmerFactory().create_stemmer()
        # Muat cache stem dari disk agar stemming tidak diulang tiap kali server start.
        try:
            cached = json.loads(STEM_CACHE_FILE.read_text(encoding="utf-8"))
            if isinstance(cached, dict):
                self.stemmer.get_cache().data.update(cached)
        except (OSError, ValueError):
            pass
        self._cache_dirty = False
        atexit.register(self._save_cache)

    def _save_cache(self) -> None:
        if not self._cache_dirty:
            return
        CACHE_DIR.mkdir(exist_ok=True)
        tmp_file = STEM_CACHE_FILE.with_suffix(".tmp")
        tmp_file.write_text(
            json.dumps(self.stemmer.get_cache().data, ensure_ascii=False),
            encoding="utf-8",
        )
        os.replace(tmp_file, STEM_CACHE_FILE)
        self._cache_dirty = False

    def warm_stems(self, words: Iterable[str]) -> None:
        """Isi cache stem untuk banyak kata sekaligus (paralel bila jumlahnya besar)."""
        cache = self.stemmer.get_cache()
        missing = [word for word in set(words) if not cache.has(word)]
        if not missing:
            return
        if len(missing) < 200:
            for word in missing:
                cache.set(word, self.stemmer.stem(word))
        else:
            # Stemming Sastrawi ~50 ms/kata; korpus PDF/DOCX punya puluhan ribu kata unik.
            workers = min(12, os.cpu_count() or 1)
            chunk_size = max(1, len(missing) // (workers * 4))
            chunks = [missing[i:i + chunk_size] for i in range(0, len(missing), chunk_size)]
            with ProcessPoolExecutor(max_workers=workers) as executor:
                for batch, stems in zip(chunks, executor.map(_stem_batch, chunks)):
                    for word, stem in zip(batch, stems):
                        cache.set(word, stem)
        self._cache_dirty = True
        self._save_cache()

    def case_folding(self, text: str) -> str:
        """1. Mengubah huruf menjadi kecil dan menghapus karakter non-alfabet."""
        return re.sub(r"[^a-z]+", " ", text.lower()).strip()

    def tokenize(self, folded_text: str) -> List[str]:
        """2. Memecah teks menjadi daftar token kata."""
        if not folded_text:
            return []
        return folded_text.split()

    def filter_stopwords(self, tokens: List[str]) -> List[str]:
        """3. Menghapus stopword dan token dengan panjang <= 1 karakter."""
        return [tok for tok in tokens if tok not in STOP_WORDS and len(tok) > 1]

    def stem_tokens(self, filtered_tokens: List[str]) -> Tuple[List[Tuple[str, str]], List[str]]:
        """4. Melakukan stemming Nazief & Adriani dan menyimpan pasangan (kata_sebelum, kata_dasar)."""
        stemming_pairs: List[Tuple[str, str]] = []
        stemmed_tokens: List[str] = []

        cache = self.stemmer.get_cache()
        cache_size_before = len(cache.data)
        for tok in filtered_tokens:
            root = self.stemmer.stem(tok)
            stemming_pairs.append((tok, root))
            stemmed_tokens.append(root)
        if len(cache.data) != cache_size_before:
            self._cache_dirty = True

        return stemming_pairs, stemmed_tokens

    def process_document(self, text: str) -> Dict[str, object]:
        """Menjalankan seluruh pipeline preprocessing dan menghitung frekuensi kata dasar."""
        folded = self.case_folding(text)
        tokens = self.tokenize(folded)
        filtered = self.filter_stopwords(tokens)
        stemming_pairs, stemmed = self.stem_tokens(filtered)

        # Hitung kemunculan setiap kata dasar (diurutkan dari frekuensi terbanyak)
        stem_counts = dict(Counter(stemmed).most_common())

        return {
            "original_text": text,
            "case_folded": folded,
            "tokens": tokens,
            "filtered_tokens": filtered,
            "stemming_pairs": stemming_pairs,
            "stemmed_tokens": stemmed,
            "stem_counts": stem_counts,
            "unique_stem_total": len(stem_counts),
            "total_stemmed_words": len(stemmed),
        }
