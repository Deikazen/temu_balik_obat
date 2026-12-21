import re
from collections import Counter
from typing import Dict, List, Tuple
import nltk
from nltk.corpus import stopwords
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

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

    def case_folding(self, text: str) -> str:
        """1. Mengubah huruf menjadi kecil dan menghapus karakter non-alfabet."""
        lowered = text.lower()
        cleaned = re.sub(r"[^a-z\s]", " ", lowered)
        return re.sub(r"\s+", " ", cleaned).strip()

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

        for tok in filtered_tokens:
            root = self.stemmer.stem(tok)
            stemming_pairs.append((tok, root))
            stemmed_tokens.append(root)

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
