import { useEffect, useState } from 'react'
import './App.css'

// shortcut: daftar topik statis, perbarui manual bila isi documents/ berubah
const TOPIK = [
  ['Obat', ['dekstrometorfan', 'guaifenesin', 'ibuprofen', 'loperamid', 'loratadin', 'omeprazol', 'parasetamol', 'setirizin']],
  ['Penyakit', ['demam', 'diabetes melitus', 'vertigo']],
  ['Jurnal', ['kombinasi obat flu', 'DAGUSIBU']],
  ['Sinonim umum', ['panas', 'kencing manis', 'asam lambung', 'pusing berputar', 'alergi', 'diare', 'batuk berdahak']],
]
const KOSONG = 'Tidak ada dokumen yang memiliki kemiripan (skor 0.0000) dengan query tersebut.'

async function api(path, options) {
  const response = await fetch(path, options)
  const data = await response.json()
  if (!response.ok) throw new Error(data.error || `Request gagal (${response.status})`)
  return data
}

function FileList({ files, activeFile, error, onSelect }) {
  return (
    <aside className="panel files-panel">
      <h2>
        Daftar File <span className="badge">{error ? '?' : files.length}</span>
      </h2>
      <p className="hint">Klik file untuk membaca isi dan melihat hasil preprocessing.</p>
      {error ? (
        <p className="hint">{error}</p>
      ) : (
        <ul className="file-list">
          {files.map((item) => (
            <li key={item.filename}>
              <button
                type="button"
                className={item.filename === activeFile ? 'active' : ''}
                onClick={() => onSelect(item.filename)}
              >
                <span>{item.filename}</span>
                <span className="size">{item.size_bytes} B</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </aside>
  )
}

function DocumentPanel({ doc, error }) {
  if (!doc && !error) return null
  if (error) {
    return (
      <div className="panel">
        <h2>Isi Dokumen</h2>
        <p className="error">{error}</p>
      </div>
    )
  }
  const { filename, content, prep } = doc
  const changed = prep.stemming_pairs.filter(([before, after]) => before !== after)
  const unchanged = prep.stemming_pairs.length - changed.length
  const steps = [
    ['1. Case Folding', prep.case_folded],
    [`2. Tokenizing (${prep.tokens.length} token)`, prep.tokens.join(', ')],
    [`3. Filtering / Stopword Removal (${prep.filtered_tokens.length} token)`, prep.filtered_tokens.join(', ')],
  ]

  return (
    <div className="panel">
      <h2>Isi Dokumen: {filename}</h2>
      <pre className="doc-content">{content}</pre>

      <h3>Hasil Preprocessing</h3>
      <div className="steps">
        {steps.map(([label, value]) => (
          <div className="step" key={label}>
            <span className="label">{label}</span>
            <div className="value">{value}</div>
          </div>
        ))}
        <div className="step">
          <span className="label">
            4. Hasil Stemming — {changed.length} kata berubah, {unchanged} sudah kata dasar
          </span>
          <div className="value">
            {changed.length ? (
              changed.map(([before, after], i) => (
                <span className="pair" key={`${before}-${after}-${i}`}>
                  {before} → {after}
                </span>
              ))
            ) : (
              <span className="hint">(Tidak ada perubahan imbuhan)</span>
            )}
          </div>
        </div>
      </div>

      <h3>
        Daftar Kata Dasar &amp; Jumlah Kemunculan{' '}
        <span className="badge">{prep.unique_stem_total} kata unik</span>
      </h3>
      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>No</th>
              <th>Kata Dasar (Stem)</th>
              <th>Jumlah</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(prep.stem_counts).map(([stem, count], i) => (
              <tr key={stem}>
                <td>{i + 1}</td>
                <td>{stem}</td>
                <td>{count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function SearchPanel() {
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function search(text) {
    const q = text.trim()
    setError('')
    if (!q) {
      setError('Query tidak boleh kosong.')
      return
    }
    setLoading(true)
    try {
      const data = await api('/api/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: q }),
      })
      setResult(data)
    } catch (err) {
      setResult(null)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  function onSubmit(event) {
    event.preventDefault()
    search(query)
  }

  const top = result?.results?.[0]
  const prep = result?.query_preprocessing

  return (
    <div className="panel">
      <h2>Cari Dokumen (Query)</h2>
      <form className="search-form" onSubmit={onSubmit}>
        <input
          id="query-input"
          type="text"
          placeholder="contoh: demam dan sakit kepala"
          autoComplete="off"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <button type="submit" disabled={loading}>
          {loading ? 'Mencari...' : 'Cari'}
        </button>
      </form>
      <div className="examples">
        <p className="hint">
          Topik yang tersedia di dokumen (klik untuk mencari). Sumber data terbatas, jadi kueri di luar
          topik berikut tidak akan menemukan dokumen relevan:
        </p>
        {TOPIK.map(([label, items]) => (
          <div key={label}>
            <strong>{label}:</strong>{' '}
            {items.map((item) => (
              <button
                type="button"
                className="chip"
                key={item}
                onClick={() => {
                  setQuery(item)
                  search(item)
                }}
              >
                {item}
              </button>
            ))}
          </div>
        ))}
      </div>

      {error && <p className="error">{error}</p>}

      {result && (
        <div>
          <div className={top && top.cosine_similarity > 0 ? 'recommendation' : 'recommendation none'}>
            {top && top.cosine_similarity > 0
              ? `Rekomendasi Utama: ${top.filename} (Skor Kemiripan: ${top.cosine_similarity.toFixed(4)})`
              : KOSONG}
          </div>

          <h3>1. Preprocessing Query</h3>
          <table className="kv">
            <tbody>
              <tr>
                <th>Case Folding</th>
                <td>{prep.case_folded || '-'}</td>
              </tr>
              <tr>
                <th>Tokenizing</th>
                <td>{prep.tokens.join(', ') || '-'}</td>
              </tr>
              <tr>
                <th>Filtering</th>
                <td>{prep.filtered_tokens.join(', ') || '-'}</td>
              </tr>
              <tr>
                <th>Hasil Stem</th>
                <td>{prep.stemmed_tokens.join(', ') || '-'}</td>
              </tr>
            </tbody>
          </table>
          <div className="chips">
            {Object.entries(result.query_tfidf).map(([term, weight]) => (
              <span className="tf-chip" key={term}>
                {term}: {weight}
              </span>
            ))}
            <span className="tf-chip">||q|| = {result.query_norm}</span>
          </div>

          <h3>2. Hasil Perhitungan Kemiripan (VSM - Cosine Similarity) ke Setiap Dokumen</h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Nama File</th>
                  <th>Dot (q·d)</th>
                  <th>||d||</th>
                  <th>Cosine Sim</th>
                  <th>Kata Dasar Cocok</th>
                </tr>
              </thead>
              <tbody>
                {result.results.map((item) => (
                  <tr key={item.filename}>
                    <td>#{item.rank}</td>
                    <td>{item.filename}</td>
                    <td>{item.dot_product.toFixed(4)}</td>
                    <td>{item.doc_norm.toFixed(4)}</td>
                    <td>{item.cosine_similarity.toFixed(4)}</td>
                    <td className="wrap">
                      {item.matched_stems.length ? item.matched_stems.join(', ') : '-'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

function App() {
  const [files, setFiles] = useState([])
  const [filesError, setFilesError] = useState('')
  const [activeFile, setActiveFile] = useState('')
  const [doc, setDoc] = useState(null)
  const [docError, setDocError] = useState('')

  useEffect(() => {
    api('/api/files')
      .then((data) => setFiles(data.files))
      .catch((err) => setFilesError(err.message))
  }, [])

  async function selectFile(filename) {
    setActiveFile(filename)
    setDocError('')
    try {
      const [file, prep] = await Promise.all([
        api(`/api/file?name=${encodeURIComponent(filename)}`),
        api('/api/preprocess', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ filename }),
        }),
      ])
      setDoc({ filename: file.filename, content: file.content, prep })
    } catch (err) {
      setDoc(null)
      setDocError(err.message)
    }
  }

  return (
    <>
      <header>
        <h1>Temu Balik Informasi Rekomendasi Obat</h1>
        <p className="subtitle">Stemming Nazief &amp; Adriani (Sastrawi) · TF-IDF VSM Cosine Similarity</p>
      </header>

      <main className="layout">
        <FileList files={files} activeFile={activeFile} error={filesError} onSelect={selectFile} />
        <section className="content">
          <SearchPanel />
          <DocumentPanel doc={doc} error={docError} />
        </section>
      </main>
    </>
  )
}

export default App
