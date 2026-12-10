/**
 * DataPilot AI — Data Explorer Page (Phase 2A workspace)
 *
 * Sections: Dataset → Overview → Data Quality → Profiling → EDA → Actions
 *
 * Reuses existing backend endpoints — no backend changes:
 *   GET  /api/data/{id}/eda, /preview
 *   POST /api/quality/dataset/{id}    → assess_quality (health_score + issues)
 *   POST /api/profiling/dataset/{id}  → overview + column profiles
 *   POST /api/validation/dataset/{id} → valid/schema/errors/warnings
 *   GET  /api/models/detect           → target suggestion (Phase 1B reuse)
 *
 * Pure helpers (buildQualityCards, buildDataOverview, dataPageError, dataNum)
 * are exported at the bottom for Node-based tests — they touch no DOM.
 */

// Cache of analysis payloads per dataset id (avoids duplicate requests).
const dataPageCache = {};

// ------------------------------------------------------------------
// Page render
// ------------------------------------------------------------------

async function renderDataExplorer(container) {
  container.innerHTML = `
    <div class="page">
      <div class="page-header">
        <h1 class="page-header-title">◫ Data Explorer</h1>
        <p class="page-header-desc">Upload your dataset or pick a sample. We'll automatically analyze everything for you.</p>
      </div>

      <!-- Upload / Sample Selection -->
      <div class="grid-2 mb-8" style="grid-template-columns: 1fr 1fr;">
        <!-- Upload -->
        <div class="glass-card no-hover">
          <h3 class="heading-4 mb-4">Upload Your Data</h3>
          <div class="dropzone" id="dropzone"
               ondragover="event.preventDefault(); this.classList.add('drag-over')"
               ondragleave="this.classList.remove('drag-over')"
               ondrop="handleFileDrop(event)"
               onclick="document.getElementById('file-input').click()">
            <div class="dropzone-icon">📁</div>
            <div class="dropzone-text">Drag & drop your CSV file here</div>
            <div class="dropzone-hint">or click to browse • CSV, Excel supported</div>
          </div>
          <input type="file" id="file-input" accept=".csv,.xlsx,.xls" style="display:none" onchange="handleFileSelect(event)">
        </div>

        <!-- Sample Datasets -->
        <div class="glass-card no-hover">
          <h3 class="heading-4 mb-4">Or Try a Sample Dataset</h3>
          <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Perfect for beginners! These classic datasets work out of the box.</p>
          <div id="sample-datasets" style="display:flex; flex-direction:column; gap:8px;">
            <div class="text-center p-4"><div class="loading-dots"><span></span><span></span><span></span></div></div>
          </div>
        </div>
      </div>

      <!-- Active Dataset Indicator -->
      <div id="active-dataset-bar" class="glass-card no-hover mb-6" style="display:none">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-3">
            <span style="font-size:24px">◉</span>
            <div>
              <div style="font-weight:600" id="active-dataset-name">—</div>
              <div class="text-secondary" style="font-size:var(--text-sm)" id="active-dataset-info">—</div>
            </div>
          </div>
          <div class="flex gap-2">
            <button class="btn btn-outline btn-sm" onclick="showPreview()">Preview Data</button>
            <button class="btn btn-outline btn-sm" onclick="refreshDataAnalysis()">↻ Refresh analysis</button>
          </div>
        </div>
      </div>

      <!-- Analysis workspace: Overview → Data Quality → Profiling → EDA → Actions -->
      <div id="data-workspace">
        <div class="empty-state">
          <div class="empty-state-icon">◫</div>
          <div class="empty-state-title">No dataset loaded</div>
          <div class="empty-state-description">Upload a CSV or Excel dataset to start exploring your data — or try one of the sample datasets above.</div>
        </div>
      </div>

      <!-- On-demand data preview -->
      <div id="data-preview-section"></div>
    </div>
  `;

  // Load sample datasets
  try {
    const data = await API.getSampleDatasets();
    const samplesEl = document.getElementById('sample-datasets');
    samplesEl.innerHTML = data.datasets.map(d => `
      <div class="sample-card" onclick="loadSample(this.dataset.sample)" data-sample="${arenaEscape(d.name)}">
        <div class="flex items-center justify-between">
          <div>
            <div class="sample-card-title">${arenaEscape(d.title)}</div>
            <div class="sample-card-desc">${arenaEscape(d.description)}</div>
          </div>
          <div class="flex gap-2">
            <span class="badge badge-${d.task === 'Classification' ? 'primary' : 'info'}">${arenaEscape(d.task)}</span>
            <span class="badge badge-${d.difficulty === 'Beginner' ? 'success' : 'warning'}">${arenaEscape(d.difficulty)}</span>
          </div>
        </div>
      </div>
    `).join('');
  } catch (e) {
    document.getElementById('sample-datasets').innerHTML =
      `<div class="text-muted">${arenaEscape(dataPageError('load sample datasets', e))}</div>`;
  }

  // If a dataset is already active, build the full workspace for it
  if (AppState.currentDatasetId) {
    showActiveDataset();
  }
}

// ------------------------------------------------------------------
// Upload / sample handling
// ------------------------------------------------------------------

async function handleFileDrop(event) {
  event.preventDefault();
  event.currentTarget.classList.remove('drag-over');
  const file = event.dataTransfer.files[0];
  if (file) await uploadFile(file);
}

async function handleFileSelect(event) {
  const file = event.target.files[0];
  if (file) await uploadFile(file);
}

async function uploadFile(file) {
  const dropzone = document.getElementById('dropzone');
  dropzone.innerHTML = `
    <div class="loading-dots"><span></span><span></span><span></span></div>
    <div class="dropzone-text mt-4">Uploading ${arenaEscape(file.name)}...</div>
  `;

  try {
    const result = await API.uploadDataset(file);
    AppState.currentDatasetId = result.id;
    AppState.currentDatasetName = result.name;
    AppState.datasets[result.id] = result;

    showToast(result.message, 'success');
    showActiveDataset();

    dropzone.innerHTML = `
      <div class="dropzone-icon">✅</div>
      <div class="dropzone-text">${arenaEscape(file.name)} uploaded!</div>
      <div class="dropzone-hint">Click to upload another file</div>
    `;
  } catch (e) {
    // Friendly message + full error logged to console (never a raw traceback in the UI).
    showToast(dataPageError('upload your file', e), 'error');
    dropzone.innerHTML = `
      <div class="dropzone-icon">📁</div>
      <div class="dropzone-text">Drag & drop your CSV file here</div>
      <div class="dropzone-hint">or click to browse • CSV, Excel supported</div>
    `;
  }
}

async function loadSample(name) {
  showToast(`Loading ${name} dataset...`, 'info');
  try {
    const result = await API.loadSampleDataset(name);
    AppState.currentDatasetId = result.id;
    AppState.currentDatasetName = result.name;
    AppState.datasets[result.id] = result;

    showToast(result.message, 'success');
    showActiveDataset();
  } catch (e) {
    showToast(dataPageError('load the sample dataset', e), 'error');
  }
}

// ------------------------------------------------------------------
// Active dataset + workspace orchestration
// ------------------------------------------------------------------

function showActiveDataset() {
  const bar = document.getElementById('active-dataset-bar');
  if (!bar) return;
  bar.style.display = 'block';

  const ds = AppState.datasets[AppState.currentDatasetId];
  const nameEl = document.getElementById('active-dataset-name');
  const infoEl = document.getElementById('active-dataset-info');
  if (nameEl) nameEl.textContent = AppState.currentDatasetName || (ds && ds.name) || 'Dataset';

  if (infoEl) {
    if (ds && ds.stats) {
      const s = ds.stats;
      infoEl.textContent =
        `${s.rows.toLocaleString()} rows × ${s.columns} columns • ${s.numeric_columns} numeric, ${s.categorical_columns} categorical`;
    } else {
      infoEl.textContent = '—';
    }
  }

  loadDataWorkspace();
}

/** Clear the cached analysis for the active dataset and reload every section. */
function refreshDataAnalysis() {
  const id = AppState.currentDatasetId;
  if (!id) {
    showToast('No dataset loaded.', 'warning');
    return;
  }
  delete dataPageCache[id];
  loadDataWorkspace();
}

/** Force a fresh EDA request for the current dataset. */
function rerunEda() {
  const id = AppState.currentDatasetId;
  if (!id) return;
  const entry = dataPageCache[id];
  if (!entry) return;
  delete entry.eda;
  delete entry._edaError;
  fetchEda(id, entry);
}

/**
 * Build the section shells, render whatever is cached immediately, then
 * load quality / profile / validation / detect / EDA in parallel.
 * Each section has its own loading and error state — one failure never
 * hides the rest of the page.
 */
async function loadDataWorkspace() {
  const ws = document.getElementById('data-workspace');
  if (!ws) return;

  const id = AppState.currentDatasetId;
  if (!id) return;

  let entry = dataPageCache[id];
  if (!entry) entry = dataPageCache[id] = {};

  ws.innerHTML = workspaceSkeletonHtml();
  renderOverview(id, entry);
  renderQualityIssues(id, entry);
  renderValidation(id, entry);
  renderProfile(id, entry);
  renderEda(id, entry);

  await Promise.allSettled([
    fetchQuality(id, entry),
    fetchProfile(id, entry),
    fetchValidation(id, entry),
    fetchDetect(id, entry),
    fetchEda(id, entry),
  ]);
}

function workspaceSkeletonHtml() {
  return `
    <div class="glass-card no-hover mb-6">
      <h3 class="heading-4 mb-2">Dataset Overview</h3>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">A quick summary of the dataset you loaded.</p>
      <div id="data-overview-stats"></div>
    </div>

    <div class="glass-card no-hover mb-6">
      <h3 class="heading-4 mb-2">Data Quality</h3>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Issues found in your data, why they matter, and what to do about them.</p>
      <div id="data-quality-issues"></div>
      <div id="data-validation-block" class="mt-4"></div>
    </div>

    <div class="glass-card no-hover mb-6">
      <h3 class="heading-4 mb-2">Data Profiling</h3>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Statistical profile of every column — type, missing values, unique values, and basic statistics.</p>
      <div id="data-profile-body"></div>
    </div>

    <div class="glass-card no-hover mb-6">
      <div class="flex items-center justify-between mb-2">
        <h3 class="heading-4">Exploratory Data Analysis (EDA)</h3>
        <button class="btn btn-outline btn-sm" onclick="rerunEda()">Re-run EDA</button>
      </div>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Charts that show how your data is spread out, how columns relate, and whether anything looks unusual.</p>
      <div id="data-eda-body"></div>
    </div>

    <div class="glass-card no-hover">
      <h3 class="heading-4 mb-2">Next steps</h3>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Clean issues in your data, train models to compare them, or ask the AI Copilot questions about this dataset.</p>
      <div class="flex gap-3 flex-wrap">
        <button class="btn btn-gradient" onclick="navigateTo('pipeline')">Clean Data</button>
        <button class="btn btn-outline" onclick="navigateTo('arena')">Compare Models</button>
        <button class="btn btn-outline" onclick="navigateTo('copilot')">Ask Copilot</button>
      </div>
    </div>
  `;
}

// ------------------------------------------------------------------
// Section loaders (one shared cache-aware fetch helper)
// ------------------------------------------------------------------

/**
 * Fetch `entry[key]` once, sharing in-flight requests across callers.
 * Failures store a friendly message under `entry._<key>Error` and are
 * retried on the next workspace load; nothing is ever swallowed silently.
 */
async function ensureField(entry, key, context, fetcher) {
  const errorKey = `_${key}Error`;
  const promiseKey = `_${key}Promise`;
  if (entry[key] !== undefined) return entry[key];
  if (!entry[promiseKey]) {
    entry[promiseKey] = fetcher()
      .then(value => {
        entry[key] = value;
        delete entry[errorKey];
        return value;
      })
      .catch(err => {
        entry[errorKey] = dataPageError(context, err);
        return null;
      })
      .finally(() => {
        entry[promiseKey] = null;
      });
  }
  return entry[promiseKey];
}

async function fetchQuality(id, entry) {
  await ensureField(entry, 'quality', 'load data quality information', () => API.getDatasetQuality(id));
  renderOverview(id, entry);
  renderQualityIssues(id, entry);
}

async function fetchProfile(id, entry) {
  await ensureField(entry, 'profile', 'load your dataset profile', () => API.getDatasetProfile(id));
  renderProfile(id, entry);
}

async function fetchValidation(id, entry) {
  await ensureField(entry, 'validation', 'validate your dataset', () => API.validateDataset(id));
  renderValidation(id, entry);
}

async function fetchDetect(id, entry) {
  await ensureField(entry, 'detect', 'load the target suggestion', () => API.detectProblemType(id));
  renderOverview(id, entry);
}

async function fetchEda(id, entry) {
  await ensureField(entry, 'eda', 'load EDA results', () => API.getEDA(id));
  renderEda(id, entry);
}

// ------------------------------------------------------------------
// Section renderers
// ------------------------------------------------------------------

/** Shared loading / error blocks (friendly text only — details go to console). */
function dataLoadingCard(message) {
  return `
    <div class="text-center p-4" style="background:var(--bg-surface); border-radius:var(--border-radius-md)">
      <div class="loading-dots"><span></span><span></span><span></span></div>
      <p class="text-secondary mt-3" style="font-size:var(--text-sm)">${arenaEscape(message)}</p>
    </div>
  `;
}

function dataErrorCard(message) {
  return `
    <div class="text-center p-4" style="background:var(--bg-surface); border-radius:var(--border-radius-md); border:1px solid rgba(239,68,68,0.35)">
      <p style="color:var(--error); font-size:var(--text-sm)">${arenaEscape(message)}</p>
    </div>
  `;
}

/** Overview: health score ring (real backend score) + stat cards + target suggestion. */
function renderOverview(id, entry) {
  const el = document.getElementById('data-overview-stats');
  if (!el) return;

  const stats = (entry.profile && entry.profile.overview) ||
    (AppState.datasets[id] && AppState.datasets[id].stats) || null;
  const o = buildDataOverview(stats, entry.quality || null);

  if (!o) {
    el.innerHTML = dataErrorCard(dataPageError('load dataset overview', new Error('Dataset statistics unavailable')));
    return;
  }

  // Quality score — only shown when the backend quality engine reported one.
  let scoreHtml;
  if (o.healthScore !== null) {
    scoreHtml = qualityRingSVG(o.healthScore);
  } else if (entry._qualityError) {
    scoreHtml = `<div class="text-muted" style="font-size:var(--text-xs); max-width:120px">${arenaEscape(entry._qualityError)}</div>`;
  } else {
    scoreHtml = `<div class="text-muted" style="font-size:var(--text-xs); max-width:120px">Loading quality score…</div>`;
  }

  // Target suggestion — informational only; nothing is ever auto-selected.
  let targetHtml;
  const detect = entry.detect || null;
  if (detect && detect.target) {
    const pt = detect.problem_type === 'regression' ? 'Regression'
      : detect.problem_type === 'classification' ? 'Classification'
      : (detect.problem_type || '');
    targetHtml = `
      <div style="font-size:var(--text-sm)">
        <strong>Suggested target:</strong>
        <span class="badge badge-primary">${arenaEscape(detect.target)}</span>
        ${pt ? `<span class="text-muted" style="font-size:var(--text-xs)">(${arenaEscape(pt)})</span>` : ''}
      </div>
      <div class="text-secondary mt-1" style="font-size:var(--text-xs)">
        This is the column a machine-learning model could learn to predict. Nothing is selected automatically — you'll confirm it in Compare Models.
      </div>`;
  } else if (entry._detectError) {
    targetHtml = `<div class="text-muted" style="font-size:var(--text-xs)">Suggested target: Not available yet.</div>`;
  } else {
    targetHtml = `<div class="text-muted" style="font-size:var(--text-xs)">Finding a suggested target…</div>`;
  }

  const missingColor = o.missingPct > 5 ? 'var(--warning)' : 'var(--success)';
  const dupColor = o.dupPct > 5 ? 'var(--warning)' : 'var(--success)';

  el.innerHTML = `
    <div class="flex items-center gap-8 flex-wrap">
      <div style="min-width:132px; display:flex; justify-content:center">${scoreHtml}</div>
      <div class="grid-4" style="flex:1">
        <div class="stat-card">
          <div class="stat-card-label">Rows</div>
          <div class="stat-card-value gradient">${o.rows.toLocaleString()}</div>
        </div>
        <div class="stat-card">
          <div class="stat-card-label">Columns</div>
          <div class="stat-card-value gradient">${o.columns.toLocaleString()}</div>
        </div>
        <div class="stat-card">
          <div class="stat-card-label">Numeric</div>
          <div class="stat-card-value">${o.numeric}</div>
        </div>
        <div class="stat-card">
          <div class="stat-card-label">Categorical</div>
          <div class="stat-card-value">${o.categorical}</div>
        </div>
        <div class="stat-card">
          <div class="stat-card-label">Missing</div>
          <div class="stat-card-value" style="color:${missingColor}">${o.missingPct}%</div>
          <div class="text-muted" style="font-size:10px">${o.missingTotal.toLocaleString()} cells</div>
        </div>
        <div class="stat-card">
          <div class="stat-card-label">Duplicates</div>
          <div class="stat-card-value" style="color:${dupColor}">${o.duplicates.toLocaleString()}</div>
          <div class="text-muted" style="font-size:10px">${o.dupPct}% of rows</div>
        </div>
        <div class="stat-card">
          <div class="stat-card-label">Size</div>
          <div class="stat-card-value">${o.memoryMb !== null ? o.memoryMb : '—'}</div>
          <div class="text-muted" style="font-size:10px">MB in memory</div>
        </div>
      </div>
    </div>
    <div class="mt-4" id="data-target-block">${targetHtml}</div>
  `;
}

/** Data Quality: WHAT / WHY / HOW MUCH / ACTION cards from the backend issues. */
function renderQualityIssues(id, entry) {
  const el = document.getElementById('data-quality-issues');
  if (!el) return;

  if (entry._qualityError) {
    el.innerHTML = dataErrorCard(entry._qualityError);
    return;
  }
  if (!entry.quality) {
    el.innerHTML = dataLoadingCard('Analyzing data quality…');
    return;
  }

  const cards = buildQualityCards(entry.quality);
  const sevBadge = { critical: 'badge-error', warning: 'badge-warning', info: 'badge-info' };

  if (cards.length === 0) {
    el.innerHTML = `<div class="text-center p-4" style="color:var(--success)">✅ No significant data-quality issues detected.</div>`;
    return;
  }

  el.innerHTML = `
    <div class="grid-2">
      ${cards.map(c => `
        <div class="glass-card no-hover" style="padding:var(--space-4); border:1px solid var(--border-subtle)">
          <div class="flex items-center justify-between mb-2">
            <div style="font-weight:600">${c.icon} ${arenaEscape(c.title)}</div>
            <span class="badge ${sevBadge[c.severity] || 'badge-info'}">${arenaEscape(c.severity)}</span>
          </div>
          <p style="font-size:var(--text-sm); margin-bottom:6px"><strong>What:</strong> ${arenaEscape(c.what)}</p>
          <p style="font-size:var(--text-sm); margin-bottom:6px"><strong>Why it matters:</strong> ${arenaEscape(c.why)}</p>
          ${c.detail ? `<p class="text-muted" style="font-size:var(--text-xs); margin-bottom:6px"><strong>Details:</strong> ${arenaEscape(c.detail)}</p>` : ''}
          ${c.action ? `<button class="btn btn-outline btn-sm" onclick="navigateTo('${c.action.page}')">${arenaEscape(c.action.label)}</button>` : ''}
        </div>
      `).join('')}
    </div>
  `;
}

/** Validation block: structural problems (duplicate column names, etc.). */
function renderValidation(id, entry) {
  const el = document.getElementById('data-validation-block');
  if (!el) return;

  if (entry._validationError) {
    el.innerHTML = dataErrorCard(entry._validationError);
    return;
  }
  if (!entry.validation) {
    el.innerHTML = dataLoadingCard('Validating dataset…');
    return;
  }

  const v = entry.validation;
  const errors = v.errors || [];
  const warnings = v.warnings || [];

  el.innerHTML = `
    <div class="flex items-center gap-2 mb-2">
      <strong style="font-size:var(--text-sm)">Validation</strong>
      ${v.valid
        ? '<span class="badge badge-success">Passed</span>'
        : `<span class="badge badge-warning">${errors.length} error${errors.length === 1 ? '' : 's'}</span>`}
    </div>
    <p class="text-muted mb-2" style="font-size:var(--text-xs)">Checks the dataset structure — duplicate column names, unreadable data, and other problems that can break analysis.</p>
    ${errors.map(x => `<p style="font-size:var(--text-sm); color:var(--error); margin-bottom:4px">• ${arenaEscape(x)}</p>`).join('')}
    ${warnings.map(x => `<p style="font-size:var(--text-sm); color:var(--warning); margin-bottom:4px">• ${arenaEscape(x)}</p>`).join('')}
    ${v.valid && warnings.length === 0 ? '<p style="font-size:var(--text-sm); color:var(--success)">✓ No structural problems found.</p>' : ''}
  `;
}

/** Profiling table: one row per column with type, missing, unique, statistics. */
function renderProfile(id, entry) {
  const el = document.getElementById('data-profile-body');
  if (!el) return;

  if (entry._profileError) {
    el.innerHTML = dataErrorCard(entry._profileError);
    return;
  }
  if (!entry.profile) {
    el.innerHTML = dataLoadingCard('Loading profile…');
    return;
  }

  const columns = entry.profile.columns || [];
  if (columns.length === 0) {
    el.innerHTML = `<div class="text-muted p-4">No columns to profile.</div>`;
    return;
  }

  el.innerHTML = `
    <div class="data-table-wrapper" style="max-height:400px; overflow-y:auto">
      <table class="data-table">
        <thead>
          <tr>
            <th>Column</th>
            <th>Type</th>
            <th>Missing</th>
            <th>Unique</th>
            <th>Statistics</th>
          </tr>
        </thead>
        <tbody>
          ${columns.map(col => {
            const isNum = !!col.is_numeric;
            const statsHtml = isNum
              ? `mean ${dataNum(col.mean)} · median ${dataNum(col.median)} · min ${dataNum(col.min)} · max ${dataNum(col.max)} · std ${dataNum(col.std)}`
              : (col.top_values && Object.keys(col.top_values).length
                ? `Top: ${Object.entries(col.top_values).slice(0, 3).map(([k, v]) => `${arenaEscape(k)} (${v})`).join(', ')}`
                : '—');
            return `
              <tr>
                <td style="font-family:var(--font-sans); font-weight:600; color:var(--text-primary)">${arenaEscape(col.name)}</td>
                <td>
                  <span class="badge badge-${isNum ? 'primary' : 'warning'}">${isNum ? 'Numeric' : 'Categorical'}</span>
                  <span class="text-muted" style="font-size:10px"> ${arenaEscape(String(col.dtype))}</span>
                </td>
                <td>
                  ${col.missing > 0
                    ? `<span style="color:var(--warning)">${col.missing} (${col.missing_pct}%)</span>`
                    : '<span style="color:var(--success)">0 ✓</span>'}
                </td>
                <td>${col.unique} <span class="text-muted">(${col.unique_pct}%)</span></td>
                <td style="font-family:var(--font-sans); font-size:var(--text-xs); color:var(--text-secondary)">${statsHtml}</td>
              </tr>
            `;
          }).join('')}
        </tbody>
      </table>
    </div>
  `;
}

/** EDA body: missing values, outliers, correlations, distributions (preserved charts + blurbs). */
function renderEda(id, entry) {
  const el = document.getElementById('data-eda-body');
  if (!el) return;

  if (entry._edaError) {
    el.innerHTML = dataErrorCard(entry._edaError);
    return;
  }
  if (!entry.eda) {
    el.innerHTML = dataLoadingCard('Loading EDA…');
    return;
  }
  el.innerHTML = edaBodyHtml(entry.eda);
}

function edaBodyHtml(eda) {
  const missingMatrix = eda.missing_matrix || {};
  const missingCols = missingMatrix.columns || [];
  const missingPcts = missingMatrix.percentages || [];
  const hasMissing = (missingMatrix.counts || []).some(c => c > 0);
  const outlierEntries = Object.entries(eda.outliers || {});
  const distributions = Object.entries(eda.distributions || {})
    .filter(([, dist]) => dist && dist.histogram && Array.isArray(dist.histogram.counts));

  return `
    <div class="grid-2 mb-6">
      <!-- Missing Values -->
      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-2">Missing Values</h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Which columns have empty cells, and how much of each column is missing.</p>
        ${hasMissing
          ? generateBarChart(
              missingCols
                .map((name, i) => ({ label: name, value: missingPcts[i] }))
                .filter(d => d.value > 0)
                .sort((a, b) => b.value - a.value),
              100,
              'var(--warning)'
            )
          : '<div class="text-center p-4" style="color:var(--success)">✅ No missing values! Your data is clean.</div>'
        }
      </div>

      <!-- Outliers -->
      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-2">⚠️ Outlier Detection</h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Unusual extreme values, found with the IQR method. A few are normal; many can skew results.</p>
        ${outlierEntries.length > 0
          ? generateBarChart(
              outlierEntries
                .map(([name, info]) => ({ label: name, value: info.percentage }))
                .filter(d => d.value > 0)
                .sort((a, b) => b.value - a.value),
              null,
              'var(--error)'
            )
          : '<div class="text-center p-4 text-muted">No outliers detected via IQR method.</div>'
        }
      </div>
    </div>

    <!-- Correlation Matrix -->
    ${eda.correlations ? `
      <div class="glass-card no-hover mb-6">
        <h3 class="heading-4 mb-2">🔗 Correlation Heatmap</h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Shows how strongly numeric variables move together. Values closer to +1 or −1 indicate a stronger relationship. Correlation does not imply causation.</p>
        <div class="data-table-wrapper" style="max-height:400px; overflow:auto">
          <table class="data-table" style="font-size:11px">
            <thead>
              <tr>
                <th style="position:sticky; left:0; background:var(--bg-surface); z-index:2"></th>
                ${eda.correlations.columns.map(c => {
                  const name = String(c);
                  const short = name.length > 15 ? name.slice(0, 15) + '…' : name;
                  return `<th style="writing-mode:vertical-lr; text-align:left; max-width:30px" title="${arenaEscape(name)}">${arenaEscape(short)}</th>`;
                }).join('')}
              </tr>
            </thead>
            <tbody>
              ${eda.correlations.matrix.map((row, i) => {
                const rowName = String(eda.correlations.columns[i]);
                const shortRow = rowName.length > 15 ? rowName.slice(0, 15) + '…' : rowName;
                return `
                  <tr>
                    <td style="font-weight:600; font-family:var(--font-sans); position:sticky; left:0; background:var(--bg-card); z-index:1; white-space:nowrap" title="${arenaEscape(rowName)}">${arenaEscape(shortRow)}</td>
                    ${row.map((val, j) => {
                      const abs = Math.abs(val);
                      const color = i === j ? 'rgba(99,102,241,0.3)'
                        : val > 0 ? `rgba(99,102,241,${abs * 0.6})`
                        : `rgba(239,68,68,${abs * 0.6})`;
                      return `<td style="background:${color}; text-align:center; color:${abs > 0.5 ? 'var(--text-primary)' : 'var(--text-muted)'}">${Number(val).toFixed(2)}</td>`;
                    }).join('')}
                  </tr>
                `;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    ` : ''}

    <!-- Distributions -->
    ${distributions.length > 0 ? `
      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-2">Feature Distributions</h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Shows how values are spread across a column. Look for skewness and unusual patterns.</p>
        <div class="grid-3">
          ${distributions.slice(0, 9).map(([col, dist]) => `
            <div style="background:var(--bg-surface); border-radius:var(--border-radius-md); padding:var(--space-4)">
              <div style="font-weight:600; font-size:var(--text-sm); margin-bottom:8px">${arenaEscape(col)}</div>
              <div style="display:flex; align-items:flex-end; gap:1px; height:60px;">
                ${dist.histogram.counts.map((count, idx) => {
                  const maxCount = Math.max(...dist.histogram.counts);
                  const height = maxCount > 0 ? (count / maxCount * 100) : 0;
                  return `<div class="chart-bar" style="flex:1; height:${height}%; background:var(--primary); border-radius:2px 2px 0 0; min-width:2px; animation-delay:${idx * 30}ms" title="${count}"></div>`;
                }).join('')}
              </div>
              <div class="flex justify-between mt-2" style="font-size:10px; color:var(--text-muted); font-family:var(--font-mono)">
                <span>${dataNum(dist.histogram.edges[0])}</span>
                <span>${dataNum(dist.histogram.edges[dist.histogram.edges.length - 1])}</span>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    ` : ''}
  `;
}

// ------------------------------------------------------------------
// Data preview (on demand)
// ------------------------------------------------------------------

async function showPreview() {
  if (!AppState.currentDatasetId) {
    showToast('Load a dataset first!', 'warning');
    return;
  }

  const el = document.getElementById('data-preview-section');
  if (!el) return;
  el.innerHTML = dataLoadingCard('Loading data preview…');

  try {
    const preview = await API.getPreview(AppState.currentDatasetId, 30);
    const colCount = preview.columns.length;

    el.innerHTML = `
      <div class="glass-card no-hover animate-fade-in-up" style="padding:0; overflow:hidden">
        <div class="flex items-center justify-between" style="padding:var(--space-5) var(--space-6);">
          <div class="flex items-center gap-3">
            <h3 class="heading-4" style="margin:0">Data Preview</h3>
            <span class="badge badge-primary">${colCount} columns</span>
          </div>
          <span class="text-secondary" style="font-size:var(--text-xs)">Showing ${Math.min(30, preview.total_rows)} of ${preview.total_rows.toLocaleString()} rows</span>
        </div>
        <div class="preview-table-wrapper">
          <table class="preview-table">
            <thead>
              <tr>
                <th class="preview-row-num">#</th>
                ${preview.columns.map(c => `<th title="${arenaEscape(c)}">${arenaEscape(c)}</th>`).join('')}
              </tr>
            </thead>
            <tbody>
              ${preview.data.map((row, i) => `
                <tr>
                  <td class="preview-row-num">${i + 1}</td>
                  ${row.map(val => {
                    const isNull = val === 'null' || val === null || val === undefined || val === '';
                    const strVal = isNull ? 'null' : String(val);
                    const display = strVal.length > 40 ? strVal.slice(0, 40) + '…' : strVal;
                    return `<td title="${arenaEscape(strVal)}" class="${isNull ? 'null-val' : ''}">${arenaEscape(display)}</td>`;
                  }).join('')}
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
        <div style="padding:var(--space-3) var(--space-6); border-top:var(--border-subtle); display:flex; align-items:center; justify-content:space-between;">
          <span class="text-muted" style="font-size:var(--text-xs)">Hover over cells to see full values · Scroll horizontally to see all columns</span>
          <span class="text-muted" style="font-size:var(--text-xs); font-family:var(--font-mono);">${preview.total_rows.toLocaleString()} × ${colCount}</span>
        </div>
      </div>
    `;
  } catch (e) {
    el.innerHTML = dataErrorCard(dataPageError('load the data preview', e));
  }
}

// ------------------------------------------------------------------
// Pure helpers (exported for Node tests — no DOM access)
// ------------------------------------------------------------------

/**
 * Turn the backend quality payload into beginner-friendly issue cards:
 * WHAT / WHY IT MATTERS / HOW MUCH / (optional) ACTION.
 * Only surfaces issues the backend actually reported — never invents any.
 * A "Clean Data" action is attached only when the existing Pipeline page has
 * a matching step (missing values, duplicates, outliers) — no dead buttons.
 */
function buildQualityCards(quality) {
  if (!quality || !Array.isArray(quality.issues)) return [];

  const severityByType = {};
  quality.issues.forEach(issue => {
    if (issue && issue.type) severityByType[issue.type] = issue.severity || 'info';
  });

  if (quality.issues.some(i => i && i.type === 'empty_dataset')) {
    return [{
      id: 'empty',
      icon: '○',
      title: 'Empty dataset',
      severity: 'critical',
      what: 'This dataset contains no rows.',
      why: 'Nothing can be analyzed or trained without data.',
      detail: null,
      action: null,
    }];
  }

  const cards = [];

  const missing = quality.missing || {};
  if (missing.total > 0) {
    cards.push({
      id: 'missing',
      icon: '⊘',
      title: 'Missing values',
      severity: severityByType.high_missing || severityByType.moderate_missing || severityByType.low_missing || 'info',
      what: `${missing.total} cells contain missing values (${missing.percentage}% of the dataset).`,
      why: 'Missing values may cause some ML models or preprocessing steps to fail.',
      detail: formatMissingDetail(missing.per_column),
      action: { label: 'Clean Data', page: 'pipeline' },
    });
  }

  const dups = quality.duplicates || {};
  if (dups.count > 0) {
    cards.push({
      id: 'duplicates',
      icon: '⊟',
      title: 'Duplicate rows',
      severity: severityByType.high_duplicates || severityByType.low_duplicates || 'info',
      what: `${dups.count} rows (${dups.percentage}%) are exact copies of other rows.`,
      why: 'Duplicate rows can bias analysis and make model results look better or worse than they really are.',
      detail: null,
      action: { label: 'Clean Data', page: 'pipeline' },
    });
  }

  const outliers = quality.outliers || {};
  const outlierNames = Object.keys(outliers);
  const outlierTotal = outlierNames.reduce((sum, name) => sum + (outliers[name].count || 0), 0);
  if (outlierTotal > 0) {
    const byCount = outlierNames.slice().sort((a, b) => (outliers[b].count || 0) - (outliers[a].count || 0));
    cards.push({
      id: 'outliers',
      icon: '⚠',
      title: 'Outliers',
      severity: severityByType.outliers || 'info',
      what: `${outlierTotal} unusual extreme values found in ${outlierNames.length} numeric column${outlierNames.length === 1 ? '' : 's'} (IQR method).`,
      why: 'Outliers can distort averages and weaken model training. A few are normal — many are worth reviewing.',
      detail: formatList(byCount.map(n => `${n} (${outliers[n].count || 0})`)),
      action: { label: 'Clean Data', page: 'pipeline' },
    });
  }

  if ((quality.constant_columns || []).length) {
    cards.push({
      id: 'constant',
      icon: '▣',
      title: 'Constant columns',
      severity: severityByType.constant_columns || 'warning',
      what: `These columns never change: ${formatList(quality.constant_columns)}.`,
      why: 'Columns with a single repeated value give models no information to learn from.',
      detail: null,
      action: null,
    });
  }

  if ((quality.type_inconsistencies || []).length) {
    cards.push({
      id: 'type',
      icon: '⇄',
      title: 'Data-type problems',
      severity: severityByType.type_inconsistency || 'warning',
      what: `These columns look like numbers but are stored as text: ${formatList(quality.type_inconsistencies)}.`,
      why: 'Numeric analysis and models cannot use these columns until the values are converted to numbers.',
      detail: null,
      action: null,
    });
  }

  if ((quality.high_cardinality_columns || []).length) {
    cards.push({
      id: 'cardinality',
      icon: '⊞',
      title: 'High-cardinality columns',
      severity: severityByType.high_cardinality || 'info',
      what: `Columns where almost every row has a different value: ${formatList(quality.high_cardinality_columns)}.`,
      why: 'Columns with nearly every value unique are hard to use as model features.',
      detail: null,
      action: null,
    });
  }

  return cards;
}

function formatMissingDetail(perColumn) {
  if (!Array.isArray(perColumn) || perColumn.length === 0) return null;
  const sorted = perColumn.slice().sort((a, b) => (b.missing || 0) - (a.missing || 0));
  return formatList(sorted.map(c => `${c.name}: ${c.missing}${c.missing_pct !== undefined ? ` (${c.missing_pct}%)` : ''}`));
}

function formatList(items, max = 4) {
  const arr = (items || []).map(String);
  if (arr.length <= max) return arr.join(', ');
  return `${arr.slice(0, max).join(', ')} and ${arr.length - max} more`;
}

/**
 * Normalize the overview numbers from a profiling/stats payload plus the
 * quality payload. Returns null when no stats payload exists.
 */
function buildDataOverview(stats, quality) {
  if (!stats) return null;
  return {
    rows: stats.rows || 0,
    columns: stats.columns || 0,
    numeric: stats.numeric_columns || 0,
    categorical: stats.categorical_columns || 0,
    missingTotal: stats.missing_values || 0,
    missingPct: stats.missing_percentage || 0,
    duplicates: stats.duplicate_rows || 0,
    dupPct: stats.duplicate_percentage || 0,
    memoryMb: stats.memory_usage_mb !== undefined ? stats.memory_usage_mb : null,
    healthScore: quality && typeof quality.health_score === 'number' ? quality.health_score : null,
  };
}

/**
 * Friendly, deterministic error text for the UI. Always logs the technical
 * error to the console — never shows raw exceptions, tracebacks, or HTTP dumps.
 */
function dataPageError(context, err) {
  console.error(`Data page — ${context}:`, err);
  return `Unable to ${context}. Please try again.`;
}

/** Short locale-stable number for stats cells; em dash for missing values. */
function dataNum(value) {
  if (value === null || value === undefined || typeof value !== 'number' || isNaN(value)) return '—';
  return value.toLocaleString('en-US', { maximumFractionDigits: 3 });
}

// Export pure helpers when loaded under Node (tests) — no-op in the browser.
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    buildQualityCards,
    buildDataOverview,
    dataPageError,
    dataNum,
    formatList,
    formatMissingDetail,
  };
}
