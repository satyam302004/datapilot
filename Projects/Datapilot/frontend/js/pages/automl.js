/**
 * DataPilot AI — AutoML Page
 */

async function renderAutoML(container) {
  container.innerHTML = `
    <div class="page">
      <div class="page-header">
        <h1 class="page-header-title">⚙ AutoML</h1>
        <p class="page-header-desc">Trains every candidate model for your problem type and ranks them automatically.</p>
      </div>

      ${!AppState.currentDatasetId ? `
        <div class="empty-state">
          <div class="empty-state-icon">⚙</div>
          <div class="empty-state-title">No dataset loaded</div>
          <div class="empty-state-description">Go to the Data Explorer first and load a dataset. Then come back here to run AutoML.</div>
          <button class="btn btn-gradient mt-4" onclick="navigateTo('data')">Go to Data Explorer</button>
        </div>
      ` : `
        <div class="flex items-center gap-3 mb-6">
          <span style="font-size:20px">◉</span>
          <span style="font-weight:600">${_escapeHtmlForMarkdown(String(AppState.currentDatasetName || 'Dataset'))}</span>
          <span class="badge badge-primary">Active</span>
        </div>

        <div class="glass-card no-hover mb-6">
          <h3 class="heading-4 mb-4">Configure Run</h3>
          <div class="grid-3 mb-4">
            <div>
              <label class="form-label">Target column</label>
              <select id="automl-target" class="form-input">
                <option value="">Auto-detect</option>
              </select>
            </div>
            <div>
              <label class="form-label">Problem type</label>
              <select id="automl-problem-type" class="form-input">
                <option value="">Auto-detect</option>
                <option value="classification">Classification</option>
                <option value="regression">Regression</option>
              </select>
            </div>
            <div>
              <label class="form-label">Test size</label>
              <input type="number" id="automl-test-size" class="form-input" value="0.2" min="0.1" max="0.5" step="0.05">
            </div>
          </div>
          <label class="flex items-center gap-2 mb-4" style="font-size:var(--text-sm)">
            <input type="checkbox" id="automl-auto-tune">
            Tune hyperparameters for the winning model (slower, often more accurate)
          </label>
          <button class="btn btn-gradient btn-lg" onclick="runAutoMLJob()" id="automl-run-btn">Run AutoML</button>
        </div>

        <div id="automl-results"></div>
      `}
    </div>
  `;

  if (AppState.currentDatasetId) {
    try {
      const cols = await API.getColumns(AppState.currentDatasetId);
      const sel = document.getElementById('automl-target');
      if (sel) {
        sel.innerHTML = '<option value="">Auto-detect</option>' +
          (cols.columns || []).map(c => { const name = c && c.name !== undefined ? c.name : c; return `<option value="${_escapeHtmlForMarkdown(String(name))}">${_escapeHtmlForMarkdown(String(name))}</option>`; }).join('');
      }
    } catch (e) {
      console.error('AutoML — load columns:', e);
    }
  }
}

async function runAutoMLJob() {
  const btn = document.getElementById('automl-run-btn');
  const resultsEl = document.getElementById('automl-results');
  if (!btn || !resultsEl) return;

  const target = document.getElementById('automl-target')?.value || null;
  const problemType = document.getElementById('automl-problem-type')?.value || null;
  const testSize = parseFloat(document.getElementById('automl-test-size')?.value) || 0.2;
  const autoTune = document.getElementById('automl-auto-tune')?.checked || false;

  btn.classList.add('loading');
  btn.disabled = true;
  resultsEl.innerHTML = `
    <div class="text-center p-6">
      <div class="loading-dots"><span></span><span></span><span></span></div>
      <p class="text-secondary mt-3" style="font-size:var(--text-sm)">Training every candidate model${autoTune ? ', then tuning the winner' : ''} — this can take a moment…</p>
    </div>
  `;

  try {
    const result = await API.runAutoML({
      dataset_id: AppState.currentDatasetId,
      target_column: target,
      problem_type: problemType,
      test_size: testSize,
      auto_tune: autoTune,
    });
    renderAutoMLResult(result);
    showToast(`AutoML complete — best model: ${result.best_model || 'none'}`, 'success');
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

function renderAutoMLResult(result) {
  const el = document.getElementById('automl-results');
  if (!el) return;

  const allResults = result.results || [];
  const successResults = allResults.filter(r => !r.error);
  const failedResults = allResults.filter(r => r.error);
  const primary = result.primary_metric;
  const winner = successResults.find(r => r.model_type === result.best_model);
  const bestParams = winner && winner.best_params;

  el.innerHTML = `
    <div class="glass-card no-hover mb-6 animate-fade-in-up" style="border-color:var(--success)">
      <h3 class="heading-4 mb-4" style="color:var(--success)">Best Model: ${_escapeHtmlForMarkdown(String(result.best_model || 'none'))}</h3>
      <div class="grid-4">
        <div class="stat-card"><div class="stat-card-label">Problem Type</div><div class="stat-card-value">${_escapeHtmlForMarkdown(String(result.problem_type ?? ''))}</div></div>
        <div class="stat-card"><div class="stat-card-label">Target</div><div class="stat-card-value">${_escapeHtmlForMarkdown(String(result.target ?? ''))}</div></div>
        <div class="stat-card"><div class="stat-card-label">Models Tested</div><div class="stat-card-value gradient">${result.models_tested ?? 0}</div></div>
        <div class="stat-card"><div class="stat-card-label">Primary Metric</div><div class="stat-card-value">${_escapeHtmlForMarkdown(String(primary ?? ''))}</div></div>
      </div>
      ${bestParams ? `<p class="text-secondary mt-3" style="font-size:var(--text-sm)">Tuned hyperparameters: ${_escapeHtmlForMarkdown(JSON.stringify(bestParams))}</p>` : ''}
    </div>

    <div class="glass-card no-hover mb-6">
      <h3 class="heading-4 mb-4">Model Leaderboard</h3>
      <div class="data-table-wrapper">
        <table class="data-table">
          <thead>
            <tr><th>Rank</th><th>Model</th><th>${_escapeHtmlForMarkdown(String(primary ?? ''))}</th><th>Other Metrics</th></tr>
          </thead>
          <tbody>
            ${successResults.map((r, i) => {
              const score = r.metrics && r.metrics[primary] !== undefined ? Number(r.metrics[primary]) : null;
              const otherMetrics = Object.entries(r.metrics || {})
                .filter(([k]) => k !== primary)
                .map(([k, v]) => `${_escapeHtmlForMarkdown(k)}: ${typeof v === 'number' ? v.toFixed(4) : _escapeHtmlForMarkdown(String(v))}`)
                .join(' · ');
              return `
                <tr style="${i === 0 ? 'background:rgba(16,185,129,0.05)' : ''}">
                  <td>${i + 1}${i === 0 ? ' ★' : ''}</td>
                  <td style="font-weight:600">${_escapeHtmlForMarkdown(String(r.model_type ?? ''))}</td>
                  <td style="color:${score !== null ? metricColor(score) : 'inherit'}; font-weight:600">${score !== null ? score.toFixed(4) : '-'}</td>
                  <td class="text-muted" style="font-size:var(--text-xs)">${otherMetrics}</td>
                </tr>
              `;
            }).join('')}
            ${failedResults.map(r => `
              <tr>
                <td>-</td>
                <td style="color:var(--text-muted)">${_escapeHtmlForMarkdown(String(r.model_type ?? ''))}</td>
                <td colspan="2" style="color:var(--error); font-size:var(--text-xs)">${_escapeHtmlForMarkdown(String(r.error ?? ''))}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </div>

    <div class="flex gap-3">
      <button class="btn btn-gradient" onclick="navigateTo('experiments')">View in Experiments</button>
      <button class="btn btn-outline" onclick="navigateTo('business')">Business Dashboard</button>
    </div>
  `;
}
