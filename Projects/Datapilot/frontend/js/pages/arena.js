/**
 * DataPilot AI — Compare Models page (formerly "Model Arena")
 *
 * Rendering + orchestration only. Deterministic comparison logic
 * (metrics, winner, explanations) lives in frontend/js/arena_logic.js.
 */

let arenaSelectedModels = new Set();
let arenaModelNameMap = {};      // model id -> display name (from GET /api/models/available)
let arenaModelsLoadedFor = null; // problem type the cards were loaded for
let arenaSuggestedTarget = null;

async function renderArena(container) {
  const hasDataset = !!AppState.currentDatasetId;
  const stats = hasDataset ? (AppState.datasets[AppState.currentDatasetId] || {}).stats : null;
  const datasetName = AppState.currentDatasetName || 'Current Dataset';

  container.innerHTML = `
    <div class="page">
      <div class="page-header">
        <h1 class="page-header-title">△ Compare Models</h1>
        <p class="page-header-desc">Train several machine-learning models on your dataset and compare their performance.</p>
      </div>

      ${!hasDataset ? `
        <div class="empty-state">
          <div class="empty-state-icon">◫</div>
          <div class="empty-state-title">No dataset loaded</div>
          <div class="empty-state-description">Load a dataset first to compare machine-learning models. Start in the Data Explorer, then come back here.</div>
          <button class="btn btn-gradient mt-4" onclick="navigateTo('data')">Go to Data Explorer</button>
        </div>
      ` : `
        <!-- Dataset & problem setup -->
        <div class="glass-card no-hover mb-6">
          <h3 class="heading-4 mb-2">What are we predicting?</h3>
          <p class="text-secondary mb-6" style="font-size:var(--text-sm)">Confirm the dataset, the target column, and the type of problem before training.</p>

          <div class="grid-4 mb-6">
            <div class="stat-card">
              <div class="stat-card-label">Dataset</div>
              <div class="stat-card-value" title="${arenaEscape(datasetName)}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${arenaEscape(datasetName)}</div>
            </div>
            <div class="stat-card">
              <div class="stat-card-label">Rows</div>
              <div class="stat-card-value">${stats && typeof stats.rows === 'number' ? stats.rows.toLocaleString() : '—'}</div>
            </div>
            <div class="stat-card">
              <div class="stat-card-label">Columns</div>
              <div class="stat-card-value">${stats && typeof stats.columns === 'number' ? stats.columns : '—'}</div>
            </div>
            <div class="stat-card">
              <div class="stat-card-label">Target</div>
              <div class="stat-card-value" id="arena-target-summary">Not selected</div>
            </div>
          </div>

          <div class="form-row mb-4">
            <div class="form-group">
              <label class="form-label" for="arena-target">Target column</label>
              <select class="form-select" id="arena-target" onchange="onArenaTargetChanged()">
                <option value="">Loading columns...</option>
              </select>
              <p class="text-muted mt-2" style="font-size:var(--text-xs)">This is the value the model will learn to predict.</p>
              <p class="mt-2" id="arena-suggested-target" style="font-size:var(--text-xs); display:none"></p>
            </div>
            <div class="form-group">
              <label class="form-label" for="arena-problem-type">Problem type</label>
              <select class="form-select" id="arena-problem-type" onchange="onArenaProblemChanged()">
                <option value="classification">Classification (categories)</option>
                <option value="regression">Regression (numbers)</option>
              </select>
              <p class="mt-2" id="arena-detection-badge" style="font-size:var(--text-xs)">Detecting problem type…</p>
            </div>
          </div>

          <p class="text-secondary mb-6" id="arena-problem-expl" style="font-size:var(--text-sm)"></p>

          <!-- Feature Selection -->
          <div class="form-group mb-6">
            <label class="form-label">Features to use <span class="text-muted">(leave all checked to use every column except the target)</span></label>
            <div class="checkbox-group" id="arena-features">
              <span class="text-muted" style="font-size:var(--text-sm)">Select a target column first</span>
            </div>
          </div>
        </div>

        <!-- Model Selection -->
        <div class="glass-card no-hover mb-6">
          <h3 class="heading-4 mb-2">Choose models to compare</h3>
          <p class="text-secondary mb-2" style="font-size:var(--text-sm)"><strong>Why compare multiple models?</strong> Different algorithms learn patterns differently. Comparing several models helps you see which performs best on this dataset.</p>
          <p class="text-muted mb-4" style="font-size:var(--text-xs)">Pick 2 or more models. <span id="arena-model-count"></span></p>
          <div class="grid-3" id="arena-models">
            <span class="text-muted" style="font-size:var(--text-sm)">Loading model list…</span>
          </div>
        </div>

        <!-- Run -->
        <div class="glass-card no-hover mb-6">
          <div class="form-row mb-6">
            <div class="form-group">
              <label class="form-label" for="arena-test-size">Test split size</label>
              <select class="form-select" id="arena-test-size">
                <option value="0.1">10% test</option>
                <option value="0.2" selected>20% test</option>
                <option value="0.3">30% test</option>
              </select>
            </div>
          </div>
          <button class="btn btn-gradient btn-lg" onclick="startComparison()" id="arena-run-btn">
            Start Comparison
          </button>
        </div>

        <!-- Results -->
        <div id="arena-results"></div>
      `}
    </div>
  `;

  if (hasDataset) {
    updateArenaProblemExplanation();
    await Promise.all([
      arenaLoadColumns(),
      arenaDetectProblem(null),
    ]);
  }
}

/** Load dataset columns into the target select. */
async function arenaLoadColumns() {
  try {
    const data = await API.getColumns(AppState.currentDatasetId);
    const select = document.getElementById('arena-target');
    if (select) {
      select.innerHTML = '<option value="">Select target column…</option>' +
        data.columns.map(c =>
          `<option value="${arenaEscape(c.name)}">${arenaEscape(c.name)} (${c.is_numeric ? 'numeric' : 'categorical'} • ${c.unique} unique)</option>`
        ).join('');
    }
    // Model list depends only on problem type — load it alongside columns.
    await arenaLoadModels(document.getElementById('arena-problem-type')?.value || 'classification');
  } catch (e) {
    console.error('Failed to load columns:', e);
    showToast('Failed to load dataset columns. Please reload the page.', 'error');
  }
}

/**
 * Ask the backend to detect the problem type using the existing AutoML
 * detection logic. On failure we say "Not determined" and let the user choose.
 */
async function arenaDetectProblem(targetColumn) {
  const badge = document.getElementById('arena-detection-badge');
  const suggestEl = document.getElementById('arena-suggested-target');
  try {
    const detected = await API.detectProblemType(AppState.currentDatasetId, targetColumn || undefined);
    const ptLabel = detected.problem_type === 'regression' ? 'Regression' : 'Classification';

    const problemSelect = document.getElementById('arena-problem-type');
    if (problemSelect) problemSelect.value = detected.problem_type;
    if (badge) {
      badge.textContent = targetColumn
        ? `Detected problem: ${ptLabel}`
        : `Detected problem (for suggested target): ${ptLabel}`;
    }

    if (!targetColumn && detected.target) {
      arenaSuggestedTarget = detected.target;
      if (suggestEl) {
        suggestEl.style.display = '';
        suggestEl.innerHTML = `Suggested target: <strong>${arenaEscape(detected.target)}</strong> ` +
          `<button class="btn btn-outline" style="padding:2px 10px; font-size:var(--text-xs)" onclick="useSuggestedTarget()">Use suggestion</button>`;
      }
    }

    updateArenaProblemExplanation();
    await arenaLoadModels(detected.problem_type);
  } catch (e) {
    console.error('Problem type detection failed:', e);
    if (badge) badge.textContent = 'Problem type: Not determined — please select it manually.';
    updateArenaProblemExplanation();
  }
}

function useSuggestedTarget() {
  const select = document.getElementById('arena-target');
  if (select && arenaSuggestedTarget) {
    select.value = arenaSuggestedTarget;
    onArenaTargetChanged();
  }
}

/** Target changed: refresh features, summaries, and re-run detection. */
function onArenaTargetChanged() {
  const target = document.getElementById('arena-target')?.value;
  const summary = document.getElementById('arena-target-summary');
  if (summary) summary.textContent = target || 'Not selected';

  updateArenaFeatures();
  arenaDetectProblem(target);
}

function onArenaProblemChanged() {
  const problemType = document.getElementById('arena-problem-type')?.value || 'classification';
  updateArenaProblemExplanation();
  arenaLoadModels(problemType);
}

function updateArenaProblemExplanation() {
  const problemType = document.getElementById('arena-problem-type')?.value || 'classification';
  const expl = document.getElementById('arena-problem-expl');
  if (expl) expl.textContent = arenaProblemExplanation(problemType);
}

function updateArenaFeatures() {
  const target = document.getElementById('arena-target')?.value;
  const featuresEl = document.getElementById('arena-features');
  if (!featuresEl) return;
  if (!target) {
    featuresEl.innerHTML = '<span class="text-muted" style="font-size:var(--text-sm)">Select a target column first</span>';
    return;
  }

  const ds = AppState.datasets[AppState.currentDatasetId];
  if (!ds || !ds.stats || !ds.stats.column_names) return;

  const columns = ds.stats.column_names.filter(c => c !== target);
  featuresEl.innerHTML = columns.map(col => `
    <label class="checkbox-item">
      <input type="checkbox" value="${arenaEscape(col)}" checked>
      ${arenaEscape(col)}
    </label>
  `).join('');
}

/**
 * Render model cards from GET /api/models/available — the backend is the
 * single source of truth for which models exist. No model is pre-marked
 * as a winner here.
 */
async function arenaLoadModels(problemType) {
  const grid = document.getElementById('arena-models');
  if (!grid) return;
  if (arenaModelsLoadedFor === problemType) return;
  arenaModelsLoadedFor = problemType;

  try {
    const data = await API.getAvailableModels(problemType);
    const models = data.models || [];
    arenaModelNameMap = {};
    models.forEach(m => { arenaModelNameMap[m.id] = m.name; });

    // Keep selections that still exist for this problem type.
    const validIds = new Set(models.map(m => m.id));
    arenaSelectedModels = new Set(Array.from(arenaSelectedModels).filter(id => validIds.has(id)));

    if (models.length === 0) {
      grid.innerHTML = '<span class="text-muted" style="font-size:var(--text-sm)">No models available for this problem type.</span>';
      return;
    }

    grid.innerHTML = models.map(m => `
      <div class="model-card ${arenaSelectedModels.has(m.id) ? 'selected' : ''}" id="model-card-${arenaEscape(m.id)}" onclick="toggleArenaModel('${arenaEscape(m.id)}')">
        <div class="model-card-name">${arenaEscape(m.name)}</div>
        <div class="model-card-desc">${arenaEscape(m.description)}</div>
      </div>
    `).join('');
    updateArenaModelCount();
  } catch (e) {
    console.error('Failed to load model list:', e);
    arenaModelsLoadedFor = null; // allow retry on next problem-type change
    grid.innerHTML = `
      <div class="text-muted" style="font-size:var(--text-sm); grid-column:1/-1">
        Couldn't load the model list. Please try again.
      </div>
    `;
  }
}

function toggleArenaModel(modelId) {
  const card = document.getElementById(`model-card-${modelId}`);
  if (arenaSelectedModels.has(modelId)) {
    arenaSelectedModels.delete(modelId);
    if (card) card.classList.remove('selected');
  } else {
    arenaSelectedModels.add(modelId);
    if (card) card.classList.add('selected');
  }
  updateArenaModelCount();
}

function updateArenaModelCount() {
  const el = document.getElementById('arena-model-count');
  if (!el) return;
  el.textContent = arenaSelectedModels.size === 0
    ? 'None selected yet.'
    : `${arenaSelectedModels.size} selected.`;
}

/** Kick off the comparison. No fake per-model progress — the backend reports none. */
async function startComparison() {
  const target = document.getElementById('arena-target')?.value;
  const problemType = document.getElementById('arena-problem-type')?.value || 'classification';
  const testSize = parseFloat(document.getElementById('arena-test-size')?.value || '0.2');

  if (!target) {
    showToast('Please select a target column.', 'warning');
    return;
  }
  if (arenaSelectedModels.size < 2) {
    showToast('Select at least 2 models to compare.', 'warning');
    return;
  }

  const featureCheckboxes = document.querySelectorAll('#arena-features input[type="checkbox"]:checked');
  const features = Array.from(featureCheckboxes).map(cb => cb.value);

  const btn = document.getElementById('arena-run-btn');
  const resultsEl = document.getElementById('arena-results');
  if (btn) { btn.classList.add('loading'); btn.disabled = true; }

  resultsEl.innerHTML = `
    <div class="glass-card no-hover text-center p-6 mt-6">
      <div style="font-size:48px; margin-bottom:16px" class="animate-float">△</div>
      <h3 class="heading-4 mb-2">Training models…</h3>
      <p class="text-secondary">Training ${arenaSelectedModels.size} models and comparing their performance. This may take a moment.</p>
      <div class="loading-dots mt-4"><span></span><span></span><span></span></div>
    </div>
  `;

  try {
    const result = await API.compareModels({
      dataset_id: AppState.currentDatasetId,
      model_types: Array.from(arenaSelectedModels),
      target_column: target,
      feature_columns: features.length > 0 ? features : undefined,
      problem_type: problemType,
      test_size: testSize,
    });

    renderPreflightWarnings(result.warnings, result.suggestions);
    renderComparisonResults(result, {
      target: result.target_column || target,
      problemType: result.problem_type || problemType,
      datasetName: AppState.currentDatasetName || 'Current Dataset',
    });
    const trained = typeof result.models_compared === 'number'
      ? result.models_compared
      : (result.results || []).filter(r => !r.error).length;
    showToast(`Comparison complete! ${trained} model${trained === 1 ? '' : 's'} trained.`, 'success');
  } catch (e) {
    console.error('Model comparison failed:', e);
    const friendly = arenaFriendlyApiError(e.message);
    resultsEl.innerHTML = `
      <div class="glass-card no-hover mt-6" style="border-color:var(--error)">
        <p style="color:var(--error)">${arenaEscape(friendly)}</p>
        <p class="text-secondary mt-2" style="font-size:var(--text-sm)">Check that your target column and features are compatible, then try again.</p>
      </div>
    `;
    showToast(friendly, 'error');
  } finally {
    if (btn) { btn.classList.remove('loading'); btn.disabled = false; }
  }
}

function renderPreflightWarnings(warnings, suggestions) {
  if (!warnings || warnings.length === 0) return;

  const resultsEl = document.getElementById('arena-results');
  const warningHtml = `
    <div class="glass-card no-hover mb-6 mt-6 animate-fade-in-up" style="border-color:var(--warning); background:linear-gradient(135deg, rgba(245,158,11,0.05), rgba(239,68,68,0.03))">
      <h3 class="heading-4 mb-3" style="color:var(--warning)">Dataset Health Warnings</h3>
      <div style="margin-bottom:12px">
        ${warnings.map(w => `<p style="font-size:var(--text-sm); margin-bottom:6px; color:var(--text)">${arenaEscape(w)}</p>`).join('')}
      </div>
      ${suggestions && suggestions.length > 0 ? `
        <div style="padding-top:8px; border-top:1px solid rgba(245,158,11,0.2)">
          <p class="text-muted" style="font-size:var(--text-xs); margin-bottom:6px; font-weight:600">SUGGESTIONS</p>
          ${suggestions.map(s => `<p style="font-size:var(--text-sm); margin-bottom:4px; color:var(--text-secondary)">${arenaEscape(s)}</p>`).join('')}
        </div>
      ` : ''}
    </div>
  `;
  resultsEl.insertAdjacentHTML('afterbegin', warningHtml);
}

/** Render the full comparison output: winner, explanation, table, glossary, extras. */
function renderComparisonResults(result, ctx) {
  const resultsEl = document.getElementById('arena-results');
  const results = (result && result.results) || [];
  const primaryMetric = result.primary_metric || arenaPrimaryMetric(ctx.problemType);

  if (results.length === 0) {
    resultsEl.innerHTML = `
      <div class="empty-state mt-6">
        <div class="empty-state-icon">◫</div>
        <div class="empty-state-title">No model results yet</div>
        <div class="empty-state-description">No model results yet. Start a model comparison.</div>
      </div>
    `;
    return;
  }

  const view = arenaBuildWinnerView(results, ctx.problemType, primaryMetric);
  const table = arenaBuildTable(results, ctx.problemType, arenaModelNameMap, primaryMetric);
  const modelsCompared = typeof result.models_compared === 'number'
    ? result.models_compared
    : view.modelsCompared;

  if (!view.winner) {
    resultsEl.insertAdjacentHTML('beforeend', `
      <div class="glass-card no-hover mt-6" style="border-color:var(--error)">
        <p style="color:var(--error)">Model training failed. Please check the dataset and try again.</p>
      </div>
    `);
    resultsEl.insertAdjacentHTML('beforeend', arenaRenderTableHtml(table, primaryMetric));
    return;
  }

  const winner = view.winner;
  const winnerName = arenaModelDisplayName(winner, arenaModelNameMap);

  // Track active model so Copilot receives model context (Phase 1A flow).
  AppState.activeModelId = winner.model_id || null;
  AppState.activeModelName = winnerName;
  AppState.activeModelType = winner.model_type || null;

  const html = `
    <!-- Best performing model -->
    <div class="glass-card no-hover mb-6 mt-6 animate-scale-in">
      <div style="font-size:var(--text-xs); letter-spacing:0.12em; color:var(--text-muted); font-weight:700; text-transform:uppercase; margin-bottom:8px">Best performing model</div>
      <h3 class="heading-3 mb-2">${arenaEscape(winnerName)}</h3>
      <p class="mb-2" style="font-size:var(--text-lg)">
        ${arenaEscape(view.primaryLabel)}: <strong>${arenaEscape(view.formattedValue)}</strong>
        <span class="text-muted" style="font-size:var(--text-xs)">(${arenaEscape(view.directionText)})</span>
      </p>
      <p class="text-secondary mb-4">${arenaEscape(view.summary)}</p>
      <p class="text-muted mb-4" style="font-size:var(--text-sm)">${arenaEscape(view.statement)}</p>
      ${view.trainingTime ? `<span class="badge badge-info">Trained in ${view.trainingTime}s</span>` : ''}

      <div class="grid-4 mt-4">
        <div class="stat-card"><div class="stat-card-label">Models compared</div><div class="stat-card-value">${modelsCompared}</div></div>
        <div class="stat-card"><div class="stat-card-label">Evaluation metric</div><div class="stat-card-value">${arenaEscape(view.primaryLabel)}</div></div>
        <div class="stat-card"><div class="stat-card-label">Dataset</div><div class="stat-card-value" title="${arenaEscape(ctx.datasetName)}" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${arenaEscape(ctx.datasetName)}</div></div>
        <div class="stat-card"><div class="stat-card-label">Target</div><div class="stat-card-value">${arenaEscape(ctx.target)}</div></div>
      </div>

      <details open class="mt-4">
        <summary style="cursor:pointer; font-weight:600">Why was this model selected?</summary>
        <p class="text-secondary mt-2" style="font-size:var(--text-sm)">${arenaEscape(view.explanation)}</p>
        <p class="text-muted mt-2" style="font-size:var(--text-xs)">Problem type: ${ctx.problemType === 'regression' ? 'Regression' : 'Classification'}. This is a descriptive result from the models tested — not a universal recommendation.</p>
      </details>
    </div>

    <!-- Comparison table -->
    <div class="glass-card no-hover mb-6 animate-fade-in-up">
      <h3 class="heading-4 mb-2">Model comparison</h3>
      <p class="text-secondary mb-2" style="font-size:var(--text-sm)">${arenaEscape(arenaRankingNote(primaryMetric))}</p>
      <p class="text-muted mb-4" style="font-size:var(--text-xs)">↑ Higher is better &nbsp;·&nbsp; ↓ Lower is better. The best ${arenaEscape(view.primaryLabel)} value is marked “Best ${arenaEscape(view.primaryLabel)}”.</p>
      ${arenaRenderTableHtml(table, primaryMetric)}
    </div>

    <!-- Metric glossary -->
    <details class="glass-card no-hover mb-6 animate-fade-in-up">
      <summary style="cursor:pointer; font-weight:600">What do these metrics mean?</summary>
      <dl class="mt-3" style="font-size:var(--text-sm)">
        ${arenaGlossary(ctx.problemType).map(g => `
          <dt style="font-weight:600; margin-top:8px">${arenaEscape(g.term)}</dt>
          <dd class="text-secondary" style="margin-left:16px; margin-top:2px">${arenaEscape(g.definition)}</dd>
        `).join('')}
      </dl>
    </details>

    <!-- Ranked chart -->
    <div class="glass-card no-hover mb-6 animate-fade-in-up">
      <h3 class="heading-4 mb-2">Ranked by ${arenaEscape(view.primaryLabel)}</h3>
      <p class="text-muted mb-4" style="font-size:var(--text-xs)">${arenaEscape(view.directionText)}. “Best among tested models” — not a universal recommendation.</p>
      ${generateBarChart(
        results.filter(r => !r.error).map(r => ({
          label: arenaModelDisplayName(r, arenaModelNameMap),
          value: typeof r.metrics[view.primaryMetric] === 'number' ? r.metrics[view.primaryMetric] : 0,
          display: arenaFormatMetric(view.primaryMetric, r.metrics[view.primaryMetric]),
        })),
        view.primaryMetric === 'accuracy' ? 1.0 : null,
        'var(--gradient-hero)'
      )}
    </div>

    <!-- Feature importance (winner) -->
    ${winner.feature_importance && winner.feature_importance.length > 0 ? `
      <div class="glass-card no-hover mb-6 animate-fade-in-up">
        <h3 class="heading-4 mb-4">Feature importance <span class="text-muted" style="font-size:var(--text-sm)">(${arenaEscape(winnerName)})</span></h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Which features matter most for predictions. Higher = more important.</p>
        ${generateBarChart(
          winner.feature_importance.slice(0, 10).map(f => ({ label: f.feature, value: f.importance })),
          null,
          'var(--accent)'
        )}
      </div>
    ` : ''}

    <!-- Confusion matrix (winner, classification only) -->
    ${winner.confusion_matrix && ctx.problemType === 'classification' ? `
      <div class="glass-card no-hover mb-6 animate-fade-in-up">
        <h3 class="heading-4 mb-4">Confusion matrix <span class="text-muted" style="font-size:var(--text-sm)">(${arenaEscape(winnerName)})</span></h3>
        <p class="text-secondary mb-4" style="font-size:var(--text-sm)">Diagonal values (highlighted) are correct predictions. Off-diagonal are errors.</p>
        <div class="flex justify-center">
          ${generateConfusionMatrix(winner.confusion_matrix)}
        </div>
      </div>
    ` : ''}

    <!-- Sample predictions -->
    ${winner.predictions_sample && winner.predictions_sample.length > 0 ? `
      <div class="glass-card no-hover mb-6 animate-fade-in-up">
        <h3 class="heading-4 mb-4">Sample predictions <span class="text-muted" style="font-size:var(--text-sm)">(${arenaEscape(winnerName)})</span></h3>
        <div class="data-table-wrapper">
          <table class="data-table">
            <thead><tr><th>#</th><th>Actual</th><th>Predicted</th>${ctx.problemType === 'classification' ? '<th>Result</th>' : ''}</tr></thead>
            <tbody>
              ${winner.predictions_sample.map((p, i) => {
                const match = String(p.actual) === String(p.predicted);
                return `<tr>
                  <td>${i + 1}</td>
                  <td>${arenaEscape(String(p.actual))}</td>
                  <td>${arenaEscape(String(p.predicted))}</td>
                  ${ctx.problemType === 'classification' ? `<td>${match ? '<span style="color:var(--success)">Correct</span>' : '<span style="color:var(--error)">Wrong</span>'}</td>` : ''}
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>
      </div>
    ` : ''}

    <!-- Next steps -->
    <div class="glass-card no-hover animate-fade-in-up">
      <h3 class="heading-4 mb-2">Next steps</h3>
      <p class="text-secondary mb-4" style="font-size:var(--text-sm)">
        ${arenaEscape(winnerName)} is now the active model — Copilot answers can use it as context.
      </p>
      <div class="flex gap-3" style="flex-wrap:wrap">
        <button class="btn btn-gradient" onclick="navigateTo('experiments')">View detailed results</button>
        <button class="btn btn-outline" onclick="navigateTo('copilot')">Ask Copilot</button>
      </div>
    </div>
  `;

  resultsEl.insertAdjacentHTML('beforeend', html);
}

/** Comparison table HTML: correct metrics per problem type, direction hints, best-value marks. */
function arenaRenderTableHtml(table, primaryMetric) {
  const headerCells = table.keys.map(k => `
    <th scope="col">${arenaEscape(arenaMetricLabel(k))}
      <span class="text-muted" style="font-weight:400; font-size:10px">${arenaDirectionArrow(k)} ${arenaEscape(arenaDirectionText(k))}</span>
    </th>
  `).join('');

  const bodyRows = table.rows.map(row => {
    if (row.failed) {
      console.warn(`Model "${row.name}" failed to train:`, row.errorText);
      return `<tr>
        <td>${arenaEscape(row.name)}</td>
        <td colspan="${table.keys.length}" class="text-muted">${arenaEscape(row.errorText)}</td>
      </tr>`;
    }
    const cells = table.keys.map(k => {
      const isBestCell = k === table.primary && row.isBest;
      const badge = isBestCell
        ? ` <span class="badge badge-success" style="font-size:9px; white-space:nowrap">Best ${arenaEscape(arenaMetricLabel(k))}</span>`
        : '';
      return `<td>${arenaEscape(row.cells[k] || '—')}${badge}</td>`;
    }).join('');
    return `<tr><td>${arenaEscape(row.name)}</td>${cells}</tr>`;
  }).join('');

  return `
    <div class="data-table-wrapper">
      <table class="data-table">
        <thead>
          <tr><th scope="col">Model</th>${headerCells}</tr>
        </thead>
        <tbody>${bodyRows}</tbody>
      </table>
    </div>
  `;
}
