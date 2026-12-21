import math
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List

from backend.preprocessor import TextPreprocessor


@dataclass
class DocumentSimilarityResult:
    rank: int
    filename: str
    matched_stems: List[str]
    dot_product: float
    doc_norm: float
    query_norm: float
    cosine_similarity: float


class VSMSearchEngine:
    def __init__(self, documents: Dict[str, str], preprocessor: TextPreprocessor = None):
        self.documents = documents
        self.preprocessor = preprocessor or TextPreprocessor()
        self.idf: Dict[str, float] = {}
        self.doc_tfidf: Dict[str, Dict[str, float]] = {}
        self.doc_norms: Dict[str, float] = {}

        if self.documents:
            self._build_vsm_index()

    def _build_vsm_index(self) -> None:
        total_docs = len(self.documents)
        df_counter: Counter = Counter()

        # Preprocess tiap dokumen sekali; kumpulkan token unik untuk diisi stem-nya.
        filtered_by_doc: Dict[str, List[str]] = {}
        unique_tokens = set()
        for fname, content in self.documents.items():
            folded = self.preprocessor.case_folding(content)
            filtered = self.preprocessor.filter_stopwords(
                self.preprocessor.tokenize(folded))
            filtered_by_doc[fname] = filtered
            unique_tokens.update(filtered)
        self.preprocessor.warm_stems(unique_tokens)

        # 1. Hitung Term Frequency (TF) + Document Frequency (DF)
        tf_by_doc: Dict[str, Counter] = {}
        for fname, filtered in filtered_by_doc.items():
            _, stems = self.preprocessor.stem_tokens(filtered)
            tf_counts = Counter(stems)
            tf_by_doc[fname] = tf_counts
            df_counter.update(tf_counts.keys())

        # 2. Hitung Inverse Document Frequency: IDF(t) = log10(N / df(t)) + 1
        for term, df_val in df_counter.items():
            self.idf[term] = math.log10(total_docs / df_val) + 1.0

        # 3. Hitung vektor bobot TF-IDF dan panjang vektor (Euclidean norm) tiap dokumen
        for fname, tf_counts in tf_by_doc.items():
            tfidf_vec: Dict[str, float] = {}
            sum_squares = 0.0

            for term, tf_val in tf_counts.items():
                weight = tf_val * self.idf[term]
                tfidf_vec[term] = weight
                sum_squares += weight ** 2

            self.doc_tfidf[fname] = tfidf_vec
            self.doc_norms[fname] = math.sqrt(sum_squares)

    def search_all_documents(self, query: str) -> Dict[str, object]:
        """Menghitung kemiripan query dengan SETIAP dokumen dalam direktori."""
        query_processed = self.preprocessor.process_document(query)
        # type: ignore
        query_stems: List[str] = query_processed["stemmed_tokens"]
        query_tf = Counter(query_stems)

        # Bangun vektor TF-IDF untuk query
        query_tfidf: Dict[str, float] = {}
        q_sum_squares = 0.0
        for term, tf_val in query_tf.items():
            if term in self.idf:
                weight = tf_val * self.idf[term]
                query_tfidf[term] = weight
                q_sum_squares += weight ** 2

        query_norm = math.sqrt(q_sum_squares)

        # Hitung Cosine Similarity terhadap setiap dokumen
        raw_results: List[DocumentSimilarityResult] = []
        for fname, d_vec in self.doc_tfidf.items():
            dot_product = sum(
                q_weight * d_vec.get(term, 0.0)
                for term, q_weight in query_tfidf.items()
            )
            doc_norm = self.doc_norms[fname]

            if query_norm == 0.0 or doc_norm == 0.0:
                similarity = 0.0
            else:
                similarity = dot_product / (query_norm * doc_norm)

            matched = sorted(
                term for term in query_tfidf if term in d_vec
            )

            raw_results.append(
                DocumentSimilarityResult(
                    rank=0,
                    filename=fname,
                    matched_stems=matched,
                    dot_product=round(dot_product, 4),
                    doc_norm=round(doc_norm, 4),
                    query_norm=round(query_norm, 4),
                    cosine_similarity=round(similarity, 4),
                )
            )

        # Urutkan dari skor tertinggi ke terendah
        raw_results.sort(key=lambda item: item.cosine_similarity, reverse=True)
        for idx, item in enumerate(raw_results, start=1):
            item.rank = idx

        return {
            "query_preprocessing": query_processed,
            "query_tfidf": {k: round(v, 4) for k, v in query_tfidf.items()},
            "query_norm": round(query_norm, 4),
            "results": raw_results,
        }
