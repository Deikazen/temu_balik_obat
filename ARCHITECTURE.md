# Arsitektur Sistem

Aplikasi temu balik informasi rekomendasi obat: **Frontend React** → **Backend FastAPI** → **Mesin IR (preprocessing + VSM)** → **Dokumen `.txt`**.

## 1. Komponen Sistem

```
┌──────────────────────────────┐          ┌────────────────────────────────────┐
│         FRONTEND             │          │             BACKEND                │
│  React + Vite (port 5173)    │  HTTP    │   FastAPI + Uvicorn (port 8000)    │
│  frontend/src/App.jsx        │  /api    │   backend/main.py                  │
│                              │ ───────► │                                    │
│   - FileList  (daftar file)  │  JSON    │   GET  /api/files                  │
│   - DocumentPanel (isi +     │ ◄─────── │   GET  /api/file?name=             │
│     hasil preprocessing)     │          │   POST /api/preprocess             │
│   - SearchPanel (query +     │          │   POST /api/search                 │
│     hasil kemiripan)         │          │                                    │
└──────────────────────────────┘          └──────────────────┬─────────────────┘
                                                             │ memanggil
        ┌────────────────────────────┬───────────────────────┴──────────────┐
        ▼                            ▼                                      ▼
┌───────────────────────┐   ┌───────────────────────┐            ┌────────────────────┐
│ backend/preprocessor  │   │ backend/vsm_engine    │            │ backend/file_manager│
│                       │   │                       │            │                    │
│ - case folding        │   │ - TF & DF             │            │ - list file        │
│ - tokenizing          │   │ - IDF = log10(N/df)+1 │            │ - baca isi file    │
│ - filtering stopword  │   │ - bobot TF-IDF        │            │ - muat semua .txt  │
│ - stemming Sastrawi   │   │ - cosine similarity   │            │                    │
│   (Nazief & Adriani)  │   │ - ranking dokumen     │            │                    │
└───────────┬───────────┘   └───────────────────────┘            └─────────┬──────────┘
            │                                                             │
            ▼                                                             ▼
   NLTK stopwords(indonesian)                                    documents/*.txt
   + Sastrawi (algoritma Nazief & Adriani)                       11 dokumen contoh
                                                                 (obat + penyakit)
```

## 2. Alur Pencarian (Query → Kemiripan)

```
User ketik query, mis. "demam"
        │
        ▼
POST /api/search { query: "demam" }
        │
        ▼
TextPreprocessor.process_document(query)
        │
        ├─ 1. Case Folding   : "demam"
        ├─ 2. Tokenizing     : ["demam"]
        ├─ 3. Filtering      : buang stopword bahasa Indonesia
        └─ 4. Stemming       : Sastrawi → ["demam"]
        │
        ▼
VSMSearchEngine.search_all_documents(query)
        │
        ├─ vektor query  : bobot TF × IDF korpus, norm ||q||
        ├─ tiap dokumen  : dot(q·d) ÷ (||q|| × ||d||) = cosine similarity
        └─ urutkan skor dari tertinggi
        │
        ▼
JSON hasil  ──►  React: rekomendasi utama + tabel ranking semua dokumen
```

## 3. Alur Lihat Dokumen

```
User klik file di sidebar, mis. demam.txt
        │
        ├─► GET  /api/file?name=demam.txt      → isi dokumen
        └─► POST /api/preprocess {filename}    → case folding, tokenizing,
                                                  filtering, stemming,
                                                  daftar kata dasar + jumlahnya
        │
        ▼
React menampilkan DocumentPanel (isi + hasil preprocessing + tabel stem)
```

## 4. Alur Data Saat Backend Start

```
uvicorn main:app --reload  (dijalankan dari folder backend/)
        │
        ▼
lifespan startup
        │
        ├─ cek frontend/dist → kalau ada, mount sebagai file statis di "/"
        ├─ ambil semua documents/*.txt (DocumentFileManager)
        └─ bangun indeks VSM sekali (VSMSearchEngine)
                └─ kalau isi documents/ berubah → indeks dibangun ulang saat query berikutnya
```

## 5. Struktur Folder

```
datmin_temu_balik/
├── backend/              # API + logika IR
│   ├── main.py           # FastAPI app (endpoint /api/*)
│   ├── preprocessor.py   # case folding, tokenizing, filtering, stemming
│   ├── vsm_engine.py     # TF-IDF + cosine similarity
│   └── file_manager.py   # baca daftar & isi file .txt
├── frontend/             # UI React + Vite
│   ├── src/App.jsx       # FileList, DocumentPanel, SearchPanel
│   ├── src/App.css
│   └── vite.config.js    # proxy /api → http://127.0.0.1:8000
├── documents/            # korpus dokumen .txt (obat & penyakit)
├── scripts/              # generator dokumen contoh
├── main.py               # CLI lama (opsional)
└── requirements.txt      # dependensi Python
```
