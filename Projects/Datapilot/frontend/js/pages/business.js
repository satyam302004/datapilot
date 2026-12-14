/**
 * DataPilot AI — Business Dashboard Page
 *
 * Wraps GET /api/business/decision/{dataset_id}?model_id=... — the one
 * aggregate endpoint that already combines overview, data health, model
 * performance, risk summary, top drivers and recommendations.
 */

async function renderBusinessDashboard(container) {
  container.innerHTML = `
    <div class="page">
      <div class="page-header">
        <h1 class="page-header-title">◆ Business Dashboard</h1>
        <p class="page-header-desc">A plain-language decision summary — data health, model performance, risk, and what to do next.</p>
      </div>

      ${!AppState.currentDatasetId ? `
        <div class="empty-state">
          <div class="empty-state-icon">◆</div>
          <div class="empty-state-title">No dataset loaded</div>
          <div class="empty-state-description">Go to the Data Explorer first and load a dataset.</div>
          <button class="btn btn-gradient mt-4" onclick="navigateTo('data')">Go to Data Explorer</button>
        </div>
      ` : `
        <div class="flex items-center gap-3 mb-6 flex-wrap">
          <span style="font-size:20px">◉</span>
          <span style="font-weight:600">${_escapeHtmlForMarkdown(String(AppState.currentDatasetName || 'Dataset'))}</span>
          <span class="badge badge-primary">Active</span>
          <div style="flex:1"></div>
          <label class="form-label" style="margin:0">Model</label>
          <select id="business-model-select" class="form-input" style="width:260px" onchange="loadBusinessDecision()">
            <option value="">Data only (no model)</option>
          </select>
        </div>

        <div id="business-content"></div>
      `}
    </div>
  `;

  if (!AppState.currentDatasetId) return;

  try {
    const data = await API.getExperiments();
    const experiments = (data.experiments || []).filter(e => e.dataset_id === AppState.currentDatasetId);
    const sel = document.getElementById('business-model-select');
    if (sel) {
      sel.innerHTML = '<option value="">Data only (no model)</option>' +
        experiments.map(e => `<option value="${_escapeHtmlForMarkdown(String(e.id))}">${_escapeHtmlForMarkdown(String(e.model_type))} — ${_escapeHtmlForMarkdown(String(e.id))}</option>`).join('');
      // Pre-select the model just built (e.g. from the Build Model wizard) if it's for this dataset.
      if (AppState.activeModelId && experiments.some(e => e.id === AppState.activeModelId)) {
        sel.value = AppState.activeModelId;
      }
    }
  } catch (e) {
    console.error('Business dashboard — load experiments:', e);
  }

  loadBusinessDecision();
}

async function loadBusinessDecision() {
  const el = document.getElementById('business-content');
  if (!el || !AppState.currentDatasetId) return;

  const modelId = document.getElementById('business-model-select')?.value || null;
  el.innerHTML = `
    <div class="text-center p-6">
      <div class="loading-dots"><span></span><span></span><span></span></div>
    </div>
  `;

  try {
    const result = await API.getBusinessDecision(AppState.currentDatasetId, modelId || null);
    renderBusinessResult(result, modelId);
  } catch (e) {
    el.innerHTML = `
      <div class="glass-card no-hover" style="border-color:var(--error)">
        <p style="color:var(--error)">${_escapeHtmlForMarkdown(e.message)}</p>
      </div>
    `;
  }
}

const STATUS_COLOR = {
  POSITIVE: 'var(--success)',
  CAUTION: 'var(--warning)',
  ATTENTION_REQUIRED: 'var(--warning)',
  CRITICAL: 'var(--error)',
  INSUFFICIENT_DATA: 'var(--error)',
};

const STATUS_LABEL = {
  POSITIVE: 'Positive',
  CAUTION: 'Caution',
  ATTENTION_REQUIRED: 'Attention Required',
  CRITICAL: 'Critical',
  INSUFFICIENT_DATA: 'Insufficient Data',
};

function renderBusinessResult(result, modelId) {
  const el = document.getElementById('business-content');
  if (!el) return;

  const overview = result.overview || {};
  const health = result.data_health || {};
  const modelPerf = result.model_performance || {};
  const risk = result.risk_summary || { counts: {}, total: 0 };
  const drivers = result.top_drivers || [];
  const recs = result.recommendations || [];
  const decision = result.decision || {};
  const status = decision.status || 'INSUFFICIENT_DATA';
  const color = STATUS_COLOR[status] || 'var(--text-primary)';
  const label = STATUS_LABEL[status] || status;

  const riskBars = Object.entries(risk.counts || {}).map(([level, count]) => ({ label: level, value: count }));
  const driverBars = drivers.map(d => ({ label: d.feature, value: d.importance }));

  el.innerHTML = `
    <div class="glass-card no-hover mb-6 animate-fade-in-up" style="border-color:${color}">
      <div class="flex items-center justify-between flex-wrap gap-3">
        <div>
          <span class="badge" style="background:${color}; color:#fff">${_escapeHtmlForMarkdown(label)}</span>
          <h3 class="heading-4 mt-2" style="margin:8px 0 0">${_escapeHtmlForMarkdown(String(decision.rationale || ''))}</h3>
        </div>
        <div class="flex gap-3">
          <button class="btn btn-outline btn-sm" onclick="window.open('${jsonReportUrl(AppState.currentDatasetId, modelId)}', '_blank')">Download JSON Report</button>
          <button class="btn btn-outline btn-sm" onclick="window.open('${pdfReportUrl(AppState.currentDatasetId, modelId)}', '_blank')">Download PDF Report</button>
        </div>
      </div>
    </div>

    <div class="grid-4 mb-6 stagger-children">
      <div class="stat-card animate-fade-in-up">
        <div class="stat-card-label">Rows × Columns</div>
        <div class="stat-card-value gradient">${(overview.rows || 0).toLocaleString()} × ${overview.columns || 0}</div>
      </div>
      <div class="stat-card animate-fade-in-up">
        <div class="stat-card-label">Data Quality</div>
        <div class="stat-card-value" style="color:${metricColor((overview.quality_score || 0) / 100)}">${overview.quality_score ?? '-'}/100</div>
      </div>
      <div class="stat-card animate-fade-in-up">
        <div class="stat-card-label">Experiments</div>
        <div class="stat-card-value gradient">${overview.total_experiments ?? 0}</div>
      </div>
      <div class="stat-card animate-fade-in-up">
        <div class="stat-card-label">Best Metric</div>
        <div class="stat-card-value" style="color:var(--success)">${overview.best_metric != null ? overview.best_metric : '-'}</div>
      </div>
    </div>

    <div class="grid-2 mb-6">
      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-4">Data Health Issues</h3>
        ${(health.issues || []).length === 0
          ? '<div class="text-center p-4" style="color:var(--success)">✅ No significant issues detected.</div>'
          : (health.issues || []).map(i => `
              <div class="flex items-center justify-between mb-2" style="padding:var(--space-3); background:var(--bg-surface); border-radius:var(--border-radius-md)">
                <span style="font-size:var(--text-sm)">${_escapeHtmlForMarkdown(String(i.message || i.type || ''))}</span>
                <span class="badge badge-${i.severity === 'critical' ? 'error' : i.severity === 'high' ? 'warning' : 'info'}">${_escapeHtmlForMarkdown(String(i.severity || ''))}</span>
              </div>
            `).join('')
        }
      </div>

      <div class="glass-card no-hover">
        <h3 class="heading-4 mb-4">Model Performance</h3>
        ${modelPerf.best ? `
          <p style="font-size:var(--text-sm); margin-bottom:8px">
            Best: <strong>${_escapeHtmlForMarkdown(String(modelPerf.best.model))}</strong>
            — ${_escapeHtmlForMarkdown(String(modelPerf.best.metric))}: <strong style="color:var(--success)">${Number(modelPerf.best.value).toFixed(4)}</strong>
          </p>
          <p class="text-muted" style="font-size:var(--text-xs)">${modelPerf.total} experiment${modelPerf.total === 1 ? '' : 's'} trained on this dataset.</p>
        ` : '<div class="text-muted">No models trained on this dataset yet.</div>'}
      </div>
    </div>

    ${modelId ? `
      <div class="grid-2 mb-6">
        <div class="glass-card no-hover">
          <h3 class="heading-4 mb-4">Risk Summary</h3>
          ${risk.total > 0 ? generateBarChart(riskBars, null, 'var(--warning)') : '<div class="text-muted">No prediction risk data for this model.</div>'}
        </div>
        <div class="glass-card no-hover">
          <h3 class="heading-4 mb-4">Top Drivers</h3>
          ${driverBars.length > 0 ? generateBarChart(driverBars, null, 'var(--primary)') : '<div class="text-muted">No feature importance available for this model.</div>'}
        </div>
      </div>

      <div class="glass-card no-hover mb-6">
        <h3 class="heading-4 mb-4">Recommendations</h3>
        ${recs.length === 0
          ? '<div class="text-muted">No recommendations generated.</div>'
          : recs.map(r => `
              <div class="flex items-center gap-3 mb-2" style="padding:var(--space-3); background:var(--bg-surface); border-radius:var(--border-radius-md)">
                <span class="badge badge-${r.priority === 'HIGH' ? 'error' : r.priority === 'MEDIUM' ? 'warning' : 'info'}">${_escapeHtmlForMarkdown(String(r.priority || ''))}</span>
                <span style="font-size:var(--text-sm)">${_escapeHtmlForMarkdown(String(r.recommendation || ''))}</span>
              </div>
            `).join('')
        }
      </div>
    ` : `
      <div class="glass-card no-hover">
        <p class="text-muted">Pick a model above to see risk, top drivers, and recommendations for its predictions.</p>
      </div>
    `}
  `;
}

function jsonReportUrl(datasetId, modelId) {
  const q = modelId ? `?model_id=${encodeURIComponent(modelId)}` : '';
  return `/api/reports/json/${encodeURIComponent(datasetId)}${q}`;
}

function pdfReportUrl(datasetId, modelId) {
  return API.pdfReportUrl(datasetId, modelId || null);
}
