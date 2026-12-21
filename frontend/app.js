const fileListEl = document.getElementById("file-list");
const fileCountEl = document.getElementById("file-count");
const searchForm = document.getElementById("search-form");
const queryInput = document.getElementById("query-input");
const searchError = document.getElementById("search-error");
const searchResult = document.getElementById("search-result");
const recommendationEl = document.getElementById("recommendation");
const queryPrepEl = document.getElementById("query-prep");
const queryTfidfEl = document.getElementById("query-tfidf");
const resultTableBody = document.querySelector("#result-table tbody");
const docPanel = document.getElementById("doc-panel");
const docTitle = document.getElementById("doc-title");
const docContent = document.getElementById("doc-content");
const prepSteps = document.getElementById("prep-steps");
const stemTotal = document.getElementById("stem-total");
const stemTableBody = document.querySelector("#stem-table tbody");

let activeFile = "";

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Request gagal (${response.status})`);
  return data;
}

async function loadFiles() {
  try {
    const data = await api("/api/files");
    fileCountEl.textContent = data.files.length;
    fileListEl.innerHTML = "";
    for (const item of data.files) {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.append(el("span", "", item.filename), el("span", "size", `${item.size_bytes} B`));
      btn.addEventListener("click", () => selectFile(item.filename));
      btn.dataset.filename = item.filename;
      li.append(btn);
      fileListEl.append(li);
    }
  } catch (err) {
    fileCountEl.textContent = "?";
    fileListEl.innerHTML = "";
    fileListEl.append(el("li", "hint", err.message));
  }
}

function renderPairs(container, pairs, onlyChanged) {
  container.innerHTML = "";
  let shown = 0;
  for (const [before, after] of pairs) {
    if (onlyChanged && before === after) continue;
    container.append(el("span", onlyChanged ? "pair" : "pair unchanged", `${before} → ${after}`));
    shown += 1;
  }
  if (!shown) container.append(el("span", "hint", onlyChanged ? "(Tidak ada perubahan imbuhan)" : "-"));
}

async function selectFile(filename) {
  activeFile = filename;
  for (const btn of fileListEl.querySelectorAll("button")) {
    btn.classList.toggle("active", btn.dataset.filename === filename);
  }
  try {
    const [file, prep] = await Promise.all([
      api(`/api/file?name=${encodeURIComponent(filename)}`),
      api("/api/preprocess", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename }),
      }),
    ]);

    docPanel.classList.remove("hidden");
    docTitle.textContent = `Isi Dokumen: ${file.filename}`;
    docContent.textContent = file.content;

    const changed = prep.stemming_pairs.filter(([before, after]) => before !== after);
    const unchanged = prep.stemming_pairs.length - changed.length;

    prepSteps.innerHTML = "";
    const addStep = (label, value, plain) => {
      const box = el("div", "step");
      box.append(el("span", "label", label));
      const val = el("div", `value${plain ? " mono-plain" : ""}`);
      val.append(value);
      box.append(val);
      prepSteps.append(box);
    };
    addStep("1. Case Folding", el("span", "", prep.case_folded), true);
    addStep(`2. Tokenizing (${prep.tokens.length} token)`, el("span", "", prep.tokens.join(", ")));
    addStep(`3. Filtering / Stopword Removal (${prep.filtered_tokens.length} token)`, el("span", "", prep.filtered_tokens.join(", ")));

    const stemStep = el("div", "step");
    stemStep.append(el("span", "label", `4. Hasil Stemming — ${changed.length} kata berubah, ${unchanged} sudah kata dasar`));
    const changedEl = el("div", "value");
    renderPairs(changedEl, prep.stemming_pairs, true);
    stemStep.append(changedEl);
    prepSteps.append(stemStep);

    stemTotal.textContent = `${prep.unique_stem_total} kata unik`;
    stemTableBody.innerHTML = "";
    let idx = 1;
    for (const [stem, count] of Object.entries(prep.stem_counts)) {
      const tr = document.createElement("tr");
      tr.append(el("td", "", idx), el("td", "", stem), el("td", "", count));
      stemTableBody.append(tr);
      idx += 1;
    }
    docPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (err) {
    docPanel.classList.remove("hidden");
    docTitle.textContent = "Isi Dokumen";
    docContent.textContent = err.message;
    prepSteps.innerHTML = "";
    stemTableBody.innerHTML = "";
    stemTotal.textContent = "";
  }
}

function renderSearch(data) {
  searchResult.classList.remove("hidden");
  const top = data.results[0];
  recommendationEl.classList.remove("none");
  if (top && top.cosine_similarity > 0) {
    recommendationEl.textContent = `Rekomendasi Utama: ${top.filename} (Skor Kemiripan: ${top.cosine_similarity.toFixed(4)})`;
  } else {
    recommendationEl.classList.add("none");
    recommendationEl.textContent = "Tidak ada dokumen yang memiliki kemiripan (skor 0.0000) dengan query tersebut.";
  }

  const qp = data.query_preprocessing;
  queryPrepEl.innerHTML = "";
  const rows = [
    ["Case Folding", qp.case_folded],
    ["Tokenizing", qp.tokens.join(", ")],
    ["Filtering", qp.filtered_tokens.join(", ")],
    ["Hasil Stem", qp.stemmed_tokens.join(", ")],
  ];
  for (const [label, value] of rows) {
    const tr = document.createElement("tr");
    tr.append(el("th", "", label), el("td", "", value || "-"));
    queryPrepEl.append(tr);
  }

  queryTfidfEl.innerHTML = "";
  for (const [term, weight] of Object.entries(data.query_tfidf)) {
    queryTfidfEl.append(el("span", "tf-chip", `${term}: ${weight}`));
  }
  queryTfidfEl.append(el("span", "tf-chip", `||q|| = ${data.query_norm}`));

  resultTableBody.innerHTML = "";
  for (const item of data.results) {
    const tr = document.createElement("tr");
    tr.append(
      el("td", "", `#${item.rank}`),
      el("td", "", item.filename),
      el("td", "", item.dot_product.toFixed(4)),
      el("td", "", item.doc_norm.toFixed(4)),
      el("td", "", item.cosine_similarity.toFixed(4)),
      el("td", "wrap", item.matched_stems.length ? item.matched_stems.join(", ") : "-"),
    );
    resultTableBody.append(tr);
  }
}

searchForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = queryInput.value.trim();
  searchError.classList.add("hidden");
  if (!query) {
    searchError.textContent = "Query tidak boleh kosong.";
    searchError.classList.remove("hidden");
    return;
  }
  const button = searchForm.querySelector("button[type=submit]");
  button.disabled = true;
  try {
    const data = await api("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query }),
    });
    renderSearch(data);
  } catch (err) {
    searchResult.classList.add("hidden");
    searchError.textContent = err.message;
    searchError.classList.remove("hidden");
  } finally {
    button.disabled = false;
  }
});

for (const chip of document.querySelectorAll(".chip[data-query]")) {
  chip.addEventListener("click", () => {
    queryInput.value = chip.dataset.query;
    searchForm.requestSubmit();
  });
}

loadFiles();
