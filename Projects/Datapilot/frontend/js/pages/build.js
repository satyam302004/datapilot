/**
 * DataPilot AI — Build Model Wizard (Simple mode)
 *
 * Collapses Data upload → Pipeline → AutoML → Business insight into one
 * guided, plain-language flow: pick/upload data, pick what to predict,
 * click Build. Uses the same backend endpoints as the Data/AutoML pages —
 * no new API surface.
 */

async function renderBuildWizard(container) {
  container.innerHTML = `
    <div class="page">
      <div class="page-header">
        <h1 class="page-header-title">✦ Build a Model</h1>
        <p class="page-header-desc">Three steps: load your data, tell us what to predict, and build. We handle cleaning, model choice, and tuning automatically.</p>
      </div>

      <div class="steps mb-8" id="build-steps">
        <div class="step active" id="build-step-1"><div class="step-number">1</div><span class="step-label">Load Data</span></div>
        <div class="step-connector"></div>
        <div class="step" id="build-step-2"><div class="step-number">2</div><span class="step-label">Pick Target</span></div>
        <div class="step-connector"></div>
        <div class="step" id="build-step-3"><div class="step-number">3</div><span class="step-label">Build</span></div>
      </div>

      <div id="build-workspace"></div>
    </div>
  `;

  if (AppState.currentDatasetId) {
    renderBuildStep2();
  } else {
    renderBuildStep1();
  }
}

// ------------------------------------------------------------------
// Step 1 — load data (condensed upload + samples, mirrors Data Explorer)
// ------------------------------------------------------------------

function renderBuildStep1() {
  setBuildStep(1);
  const ws = document.getElementById('build-workspace');
  if (!ws) return;

  ws.innerHTML = `
    <div class="grid-2 mb-6" style="grid-template-columns: 1fr 1fr;">
      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-4">Upload Your Data</h3>
        <div class="dropzone" id="build-dropzone"
             ondragover="event.preventDefault(); this.classList.add('drag-over')"
             ondragleave="this.classList.remove('drag-over')"
             ondrop="buildHandleDrop(event)"
             onclick="document.getElementById('build-file-input').click()">
          <div class="dropzone-icon">📁</div>
          <div class="dropzone-text">Drag & drop your CSV file here</div>
          <div class="dropzone-hint">or click to browse • CSV, Excel supported</div>
        </div>
        <input type="file" id="build-file-input" accept=".csv,.xlsx,.xls" style="display:none" onchange="buildHandleFileSelect(event)">
      </div>

      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-4">Or Try a Sample</h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Perfect for a first run.</p>
        <div id="build-sample-datasets" style="display:flex; flex-direction:column; gap:8px;">
          <div class="text-center p-4"><div class="loading-dots"><span></span><span></span><span></span></div></div>
        </div>
      </div>
    </div>
  `;

  API.getSampleDatasets().then(data => {
    const el = document.getElementById('build-sample-datasets');
    if (!el) return;
    el.innerHTML = data.datasets.map(d => `
      <div class="sample-card" onclick="buildLoadSample('${arenaEscape(d.name)}')">
        <div class="flex items-center justify-between">
          <div>
            <div class="sample-card-title">${arenaEscape(d.title)}</div>
            <div class="sample-card-desc">${arenaEscape(d.description)}</div>
          </div>
          <span class="badge badge-${d.task === 'Classification' ? 'primary' : 'info'}">${arenaEscape(d.task)}</span>
        </div>
      </div>
    `).join('');
  }).catch(e => {
    const el = document.getElementById('build-sample-datasets');
    if (el) el.innerHTML = `<div class="text-muted">Couldn't load samples: ${arenaEscape(e.message)}</div>`;
  });
}

async function buildHandleDrop(event) {
  event.preventDefault();
  event.currentTarget.classList.remove('drag-over');
  const file = event.dataTransfer.files[0];
  if (file) await buildUploadFile(file);
}

async function buildHandleFileSelect(event) {
  const file = event.target.files[0];
  if (file) await buildUploadFile(file);
}

async function buildUploadFile(file) {
  const dz = document.getElementById('build-dropzone');
  if (dz) dz.innerHTML = `<div class="loading-dots"><span></span><span></span><span></span></div><div class="dropzone-text mt-4">Uploading ${arenaEscape(file.name)}...</div>`;
  try {
    const result = await API.uploadDataset(file);
    AppState.currentDatasetId = result.id;
    AppState.currentDatasetName = result.name;
    AppState.datasets[result.id] = result;
    showToast(result.message, 'success');
    renderBuildStep2();
  } catch (e) {
    showToast(e.message || 'Could not upload your file.', 'error');
    renderBuildStep1();
  }
}

async function buildLoadSample(name) {
  showToast(`Loading ${name} dataset...`, 'info');
  try {
    const result = await API.loadSampleDataset(name);
    AppState.currentDatasetId = result.id;
    AppState.currentDatasetName = result.name;
    AppState.datasets[result.id] = result;
    showToast(result.message, 'success');
    renderBuildStep2();
  } catch (e) {
    showToast(e.message || 'Could not load that sample.', 'error');
  }
}

// ------------------------------------------------------------------
// Step 2 — pick what to predict
// ------------------------------------------------------------------

async function renderBuildStep2() {
  setBuildStep(2);
  const ws = document.getElementById('build-workspace');
  if (!ws) return;

  const ds = AppState.datasets[AppState.currentDatasetId];

  ws.innerHTML = `
    <div class="glass-card no-hover mb-6">
      <div class="flex items-center justify-between mb-4 flex-wrap">
        <div class="flex items-center gap-3">
          <span style="font-size:20px">◉</span>
          <span style="font-weight:600">${_escapeHtmlForMarkdown(String(AppState.currentDatasetName || 'Dataset'))}</span>
          <span class="badge badge-primary">Loaded</span>
        </div>
        <button class="btn btn-ghost btn-sm" onclick="renderBuildStep1()">Use different data</button>
      </div>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">What column do you want to predict? Leave it on auto-detect if you're not sure.</p>
      <div class="grid-2 mb-4" style="grid-template-columns: 2fr 1fr;">
        <div>
          <label class="form-label">Predict this column</label>
          <select id="build-target" class="form-input">
            <option value="">Auto-detect</option>
          </select>
        </div>
        <div>
          <label class="form-label">Also tune the winner</label>
          <select id="build-auto-tune" class="form-input">
            <option value="false">No — faster</option>
            <option value="true">Yes — slower, often better</option>
          </select>
        </div>
      </div>
      <button class="btn btn-gradient btn-lg" onclick="runBuildWizard()" id="build-run-btn">Build My Model</button>
    </div>
    <div id="build-results"></div>
  `;

  try {
    const cols = await API.getColumns(AppState.currentDatasetId);
    const sel = document.getElementById('build-target');
    if (sel) {
      sel.innerHTML = '<option value="">Auto-detect</option>' +
        (cols.columns || []).map(c => { const name = c && c.name !== undefined ? c.name : c; return `<option value="${_escapeHtmlForMarkdown(String(name))}">${_escapeHtmlForMarkdown(String(name))}</option>`; }).join('');
    }
  } catch (e) {
    console.error('Build wizard — load columns:', e);
  }
}

// ------------------------------------------------------------------
// Step 3 — build + plain-language result
// ------------------------------------------------------------------

async function runBuildWizard() {
  setBuildStep(3);
  const btn = document.getElementById('build-run-btn');
  const resultsEl = document.getElementById('build-results');
  if (!btn || !resultsEl) return;

  const target = document.getElementById('build-target')?.value || null;
  const autoTune = document.getElementById('build-auto-tune')?.value === 'true';

  btn.classList.add('loading');
  btn.disabled = true;
  resultsEl.innerHTML = `
    <div class="text-center p-6">
      <div class="loading-dots"><span></span><span></span><span></span></div>
      <p class="text-secondary mt-3" style="font-size:var(--text-sm)">Cleaning your data, trying several models, and picking the best one${autoTune ? ', then tuning it' : ''} — this can take a moment…</p>
    </div>
  `;

  try {
    const result = await API.runAutoML({
      dataset_id: AppState.currentDatasetId,
      target_column: target,
      problem_type: null,
      test_size: 0.2,
      auto_tune: autoTune,
    });
    AppState.activeModelId = result.experiment_id || null;
    AppState.activeModelName = result.best_model || null;
    AppState.activeModelType = result.problem_type || null;
    renderBuildResult(result);
    showToast('Your model is ready!', 'success');
  } catch (e) {
    resultsEl.innerHTML = `
      <div class="glass-card no-hover" style="border-color:var(--error)">
        <p style="color:var(--error)">${_escapeHtmlForMarkdown(e.message)}</p>
      </div>
    `;
  } finally {
    btn.classList.remove('loading');
    btn.disabled = false;
  }
}

function renderBuildResult(result) {
  const el = document.getElementById('build-results');
  if (!el) return;

  const successResults = (result.results || []).filter(r => !r.error);
  const winner = successResults.find(r => r.model_type === result.best_model);
  const primary = result.primary_metric;
  const score = winner && winner.metrics && winner.metrics[primary] !== undefined ? Number(winner.metrics[primary]) : null;

  let plainScore = '';
  if (score !== null) {
    if (result.problem_type === 'classification') {
      plainScore = `It gets the right answer about <strong>${(score * 100).toFixed(1)}%</strong> of the time.`;
    } else if (primary === 'r2') {
      plainScore = `It explains about <strong>${(score * 100).toFixed(1)}%</strong> of the variation in ${_escapeHtmlForMarkdown(String(result.target || 'your target'))}.`;
    } else {
      plainScore = `${_escapeHtmlForMarkdown(primary)}: <strong>${score.toFixed(4)}</strong>.`;
    }
  }

  el.innerHTML = `
    <div class="glass-card no-hover mb-6 animate-fade-in-up" style="border-color:var(--success)">
      <h3 class="heading-4 mb-2" style="color:var(--success)">Your model is ready</h3>
      <p class="mb-4">We tried ${result.models_tested ?? 0} models and picked <strong>${_escapeHtmlForMarkdown(String(result.best_model || 'none'))}</strong> to predict <strong>${_escapeHtmlForMarkdown(String(result.target || ''))}</strong>. ${plainScore}</p>
      <div class="flex gap-3 flex-wrap">
        <button class="btn btn-gradient" onclick="navigateTo('business')">See Insights</button>
        <button class="btn btn-outline" onclick="navigateTo('copilot')">Ask AI About This</button>
        <button class="btn btn-ghost" onclick="setUiMode('advanced'); navigateTo('automl')">See All Models Tried</button>
      </div>
    </div>
  `;
}

function setBuildStep(n) {
  for (let i = 1; i <= 3; i++) {
    const step = document.getElementById(`build-step-${i}`);
    if (!step) continue;
    step.classList.remove('active', 'completed');
    if (i < n) step.classList.add('completed');
    else if (i === n) step.classList.add('active');
  }
}
