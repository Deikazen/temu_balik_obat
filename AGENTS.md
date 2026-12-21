# AGENTS.md

## Overview

Small information-retrieval app (Indonesian UI, no README/tests/linter/CI for Python): "Temu Balik Informasi Rekomendasi Obat". Loads Indonesian drug/disease `.txt` documents, runs Indonesian stopword removal + Sastrawi stemming (Nazief & Adriani algorithm), ranks documents against a query with TF-IDF VSM cosine similarity.

Layout:
- `backend/` — all logic: `file_manager.py`, `preprocessor.py`, `vsm_engine.py`, plus `main.py` (FastAPI app `app`, run as `uvicorn main:app --reload` from inside `backend/`; serves built UI from `frontend/dist`, interactive docs at `/docs`)
- `frontend/` — React 19 + Vite 8 app (`npm`), no other UI framework: `src/App.jsx` (components `FileList`, `DocumentPanel`, `SearchPanel`), `src/App.css`, `src/index.css`; `vite.config.js` proxies `/api` to the Python backend during dev
- root `main.py` — old CLI frontend over the same `backend/` modules (different from `backend/main.py`)
- `documents/` — dibaca rekursif; `documents/txt/` (11 dokumen contoh `.txt`), `documents/pdf/` (jurnal PDF), `documents/doc/` (jurnal DOCX). `scripts/create_sample_docs.py` regenerates `documents/txt/`
- `ARCHITECTURE.md` — simple ASCII architecture & flow diagrams (keep in sync if components/endpoints change)

## Isi korpus `documents/` & batas cakupan

- `documents/txt/` (11 file buatan `scripts/create_sample_docs.py`, format `Jenis:`/`Nama:`/`Sinonim:`):
  - Obat (8): dekstrometorfan, guaifenesin, ibuprofen, loperamid, loratadin, omeprazol, parasetamol, setirizin — kategori, indikasi, peringatan.
  - Penyakit (3): demam, diabetes melitus, vertigo — pembahasan, gejala, penyebab, penanganan.
- `documents/pdf/003_Bahan_Aktif_dalam_Kombinasi_Obat_Flu_dan_Batuk_Pilek_dan_Pem.pdf` — jurnal Media Litbangkes 2014 (Retno Gitawati): bahan aktif (antihistamin, dekongestan, analgesik, antitusif, ekspektoran, stimulan) dalam kombinasi tetap obat flu/batuk-pilek dan pemilihan obat flu rasional.
- `documents/doc/001_Faktor_Faktor_yang_Mempengaruhi_Tingkat_Pengetahuan_Masyarak.docx` — jurnal IJPR 2025 (Sakinah dkk): tingkat pengetahuan masyarakat tentang DAGUSIBU (Dapatkan, Gunakan, Simpan, Buang) di Puskesmas Lubuk Buaya, Padang, dan faktor usia/jenis kelamin/pendidikan/pekerjaan.
- Karena sumber hanya itu, temu balik praktis terbatas pada 8 obat, 3 penyakit, kombinasi obat flu, dan DAGUSIBU; kueri di luar topik itu tidak punya dokumen relevan untuk dikembalikan. Tambahkan dokumen baru ke `documents/` (dan `Sinonim:` untuk istilah rakyat) bila cakupan perlu diperluas; jangan mengandalkan stemming untuk menebak topik di luar korpus.

`.github/modernize/` is tool harness runtime, not project CI; ignore it.

## Commands

Backend is run from `backend/`; frontend from `frontend/`; CLI and scripts from repo root.

- Backend (terminal 1): `cd backend` then `..\venv\Scripts\uvicorn.exe main:app --reload` (or `uvicorn main:app --reload` after activating `venv`) → http://127.0.0.1:8000. Never run it from repo root — module `main:app` only resolves inside `backend/`.
- Frontend dev (terminal 2): `cd frontend` then `npm run dev` → open http://localhost:5173 (Vite proxies `/api` to http://127.0.0.1:8000)
- Production UI: `cd frontend; npm run build`, then run backend → open http://127.0.0.1:8000 (serves `frontend/dist`; no copy step)
- Frontend lint: `cd frontend; npm run lint`
- Run CLI: `.\venv\Scripts\python.exe main.py` (from repo root; menu-driven, blocks on `input()`, no CLI flags)
- Regenerate sample docs (offline, 8 Indonesian drug + 3 Indonesian disease files): `.\venv\Scripts\python.exe scripts\create_sample_docs.py` (from repo root)
- Deps: Python `requirements.txt` (`nltk`, `requests`, `Sastrawi`, `fastapi`, `uvicorn`, `pypdf`, `python-docx`), existing `venv/` is Python 3.13 from `D:\DevTools\miniconda3`; Node 22 + npm 10, `frontend/node_modules` installed
- No Python test suite. Sanity-check a change from repo root with e.g.:
  `.\venv\Scripts\python.exe -c "from backend.preprocessor import TextPreprocessor; print(TextPreprocessor().process_document('Demam tinggi dan menggigil')['stem_counts'])"`

## Architecture & gotchas

- `backend/main.py` adds the repo root to `sys.path` before importing `backend.*`, and resolves `DOCUMENTS_DIR` / `FRONTEND_DIR` from `ROOT = Path(__file__).parent.parent` so the server works with `backend/` as CWD. Don't change those paths back to CWD-relative.
- Flow: `DocumentFileManager` (`backend/file_manager.py`) lists/reads `*.txt`, `*.pdf`, `*.docx` recursively from the active directory (PDF via `pypdf`, DOCX via `python-docx`; extracted text cached under `.cache/text/`, `filename` is the path relative to the active directory, e.g. `pdf/xxx.pdf`) → `TextPreprocessor` (`backend/preprocessor.py`) → `VSMSearchEngine` (`backend/vsm_engine.py`), which builds its index in `__init__` from `{filename: content}`. `VSMSearchEngine(documents, preprocessor=...)` accepts a shared preprocessor.
- Pipeline is Indonesian: NLTK `stopwords("indonesian")` (negations `tidak`, `bukan`, `jangan`, `tanpa`, `belum` deliberately kept out of the stopword set) and `Sastrawi` (`StemmerFactory().create_stemmer()`, Nazief & Adriani). Don't hand-roll a stemmer; Sastrawi is the dependency for this.
- Sastrawi is slow on first use (~40–50 ms/unique word, ~10 s for the 11-file sample corpus, lebih lama untuk korpus PDF/DOCX besar). Its `CachedStemmer` caches stems per word; `TextPreprocessor` persists that cache to `.cache/stem_cache.json` and `warm_stems()` stems missing words in parallel via `ProcessPoolExecutor` during index build. Reuse one `TextPreprocessor` instance; never construct one per document/query. `backend/main.py` creates a module-level preprocessor, builds the VSM index during FastAPI lifespan startup (`get_engine()`), and rebuilds only when file names/sizes/mtimes change.
- Web API in `backend/main.py` (FastAPI, sync `def` routes so Sastrawi runs in the threadpool): `GET /api/files`, `GET /api/file?name=`, `POST /api/preprocess {filename}`, `POST /api/search {query}`. Errors are normalized by an HTTPException handler to `{"error": ...}` with 400/404 because the frontend reads `data.error`. Static files are mounted from `frontend/dist` at `/` only if that folder exists at import time — run `npm run build` after changing React code, or use the Vite dev server. Don't replace FastAPI with a stdlib server; don't mount static at `/` before the API routes.
- Frontend keeps all API calls in `src/App.jsx` (small `api()` helper); no router, no state library, no CSS framework. Keep UI strings in Indonesian.
- Documents carry `Jenis:` (Obat/Penyakit) and `Sinonim:` lines; synonyms are indexed as ordinary terms, which is how `panas` matches `demam.txt` and `kencing manis` matches `diabetes.txt`. Add synonyms there instead of building a thesaurus.
- `case_folding` lowercases then keeps only `[a-z\s]` (digits like `39,5` and non-Latin removed).
- `STOP_WORDS` is resolved at import time: NLTK corpus lookup → `nltk.download("stopwords")` → hardcoded fallback set.
- VSM weight is `tf * (log10(N/df) + 1)`; query terms absent from the corpus IDF are ignored; results are sorted by cosine similarity rounded to 4 decimals.
- `read_file` resolves the requested relative path and rejects paths outside the active directory; unsupported extensions are ignored by `list_files`. The CLI menu `[5]` changes the directory only in memory; the web server always uses `documents/` (recursive) and file changes trigger an index rebuild on the next search.
- `scripts/fetch_openfda_docs.py` writes English FDA labels — they won't match the Indonesian pipeline; don't mix its output into `documents/txt/`.
- Keep user-facing strings and comments in Indonesian to match existing code.
