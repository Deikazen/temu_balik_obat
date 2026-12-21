# Temu Balik Informasi Rekomendasi Obat

Aplikasi temu balik informasi berbahasa Indonesia untuk mencari dokumen obat dan penyakit yang relevan dengan query pengguna. Dokumen `.txt` diproses dengan case folding, tokenizing, filtering stopword bahasa Indonesia (NLTK), dan stemming Sastrawi (algoritma Nazief & Adriani), lalu diperingkat memakai TF-IDF VSM dan cosine similarity.

- **Backend:** Python + FastAPI + Uvicorn
- **Frontend:** React 19 + Vite 8
- **Korpus:** 11 dokumen contoh di `documents/` (8 obat + 3 penyakit)

Diagram lengkap dan alur lihat dokumen ada di [ARCHITECTURE.md](ARCHITECTURE.md).

## Arsitektur Sistem

```text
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

### Alur Pencarian (Query → Kemiripan)

```text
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

### Alur Data Saat Backend Start

```text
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

## Prasyarat

- Python 3.10 atau lebih baru (dites dengan 3.13)
- Node.js 20.19+ atau 22.12+ (dites dengan 22) beserta npm
- Git

## Instalasi

### 1. Clone repositori

```bash
git clone https://github.com/Deikazen/temu_balik_obat.git
cd temu_balik_obat
```

### 2. Siapkan backend (Python)

Buat virtual environment lalu pasang dependensi:

```bash
python -m venv venv
```

Aktifkan virtual environment:

- **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
- **Windows (CMD):** `venv\Scripts\activate.bat`
- **Linux/macOS:** `source venv/bin/activate`

Lalu pasang dependensi:

```bash
pip install -r requirements.txt
```

> Saat pertama kali dipakai, NLTK akan mengunduh data `stopwords` secara otomatis (butuh koneksi internet). Jika offline, kode memakai daftar stopword cadangan.

### 3. Siapkan frontend (Node)

```bash
cd frontend
npm install
cd ..
```

## Menjalankan Aplikasi

### Mode pengembangan (hot reload)

Buka dua terminal dari root repositori.

**Terminal 1 — backend** (harus dijalankan dari dalam folder `backend/`):

```bash
cd backend
uvicorn main:app --reload
```

Backend berjalan di http://127.0.0.1:8000 (dokumentasi API interaktif di http://127.0.0.1:8000/docs).

**Terminal 2 — frontend:**

```bash
cd frontend
npm run dev
```

Buka http://localhost:5173. Vite otomatis mem-proxy request `/api` ke backend di port 8000.

### Mode produksi (satu server)

Bangun UI terlebih dahulu, lalu jalankan backend. Backend akan menyajikan hasil build di `frontend/dist` pada alamat yang sama.

```bash
cd frontend
npm run build
cd ..
cd backend
uvicorn main:app
```

Buka http://127.0.0.1:8000.

> Catatan: backend hanya membaca `frontend/dist` yang sudah ada saat start, jadi jalankan `npm run build` sebelum menyalakan backend setiap kali kode React berubah.

## Menjalankan CLI (opsional)

Versi CLI lama tersedia di root repositori:

```bash
python main.py
```

## Regenerasi Dokumen Contoh (opsional)

Untuk membuat ulang 11 dokumen contoh di `documents/`:

```bash
python scripts/create_sample_docs.py
```

Jangan mencampur output `scripts/fetch_openfda_docs.py` ke `documents/` karena berbahasa Inggris dan tidak cocok dengan pipeline bahasa Indonesia.

## Struktur Folder

```
temu_balik_obat/
├── backend/              # API FastAPI + logika IR
│   ├── main.py           # endpoint /api/* dan serve frontend/dist
│   ├── preprocessor.py   # case folding, tokenizing, filtering, stemming
│   ├── vsm_engine.py     # TF-IDF + cosine similarity
│   └── file_manager.py   # baca daftar & isi file .txt
├── frontend/             # UI React + Vite
│   ├── src/App.jsx       # FileList, DocumentPanel, SearchPanel
│   └── vite.config.js    # proxy /api → http://127.0.0.1:8000
├── documents/            # korpus dokumen .txt (obat & penyakit)
├── scripts/              # generator dokumen contoh
├── main.py               # CLI lama (opsional)
├── requirements.txt      # dependensi Python
└── ARCHITECTURE.md       # diagram arsitektur & alur
```

## Endpoint API

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| GET | `/api/files` | Daftar file dokumen `.txt` |
| GET | `/api/file?name=` | Isi satu dokumen |
| POST | `/api/preprocess` | Hasil preprocessing sebuah dokumen (`{filename}`) |
| POST | `/api/search` | Pencarian & ranking dokumen (`{query}`) |

## Troubleshooting

- **`Error loading ASGI app. Could not import module "main"`** — backend dijalankan dari root repo. Masuk dulu ke folder `backend/` (`cd backend`), baru jalankan `uvicorn main:app --reload`.
- **Pencarian pertama terasa lambat (±10 detik)** — normal; Sastrawi membangun cache stem untuk seluruh korpus saat indeks pertama kali dibuat. Pencarian berikutnya cepat.
- **Perubahan pada `documents/` tidak muncul** — backend membangun ulang indeks otomatis saat nama/ukuran/waktu file berubah, jadi pastikan file berekstensi `.txt` dan berada di folder `documents/`.
- **Halaman UI kosong di http://127.0.0.1:8000** — `frontend/dist` belum dibangun atau backend dijalankan sebelum build. Jalankan `npm run build` di folder `frontend/`, lalu restart backend.
