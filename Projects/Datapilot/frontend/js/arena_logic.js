/**
 * DataPilot AI — Model Comparison (Arena) logic
 *
 * Pure, DOM-free functions shared by the Compare Models page.
 * Also loadable by Node.js so tests can exercise the exact code
 * that ships in the browser (see tests/test_arena_phase1b.py).
 */

/** Metric metadata: label, direction, and how to format the value. */
const ARENA_METRICS = {
  accuracy:  { label: 'Accuracy',  direction: 'higher', kind: 'percent' },
  precision: { label: 'Precision', direction: 'higher', kind: 'percent' },
  recall:    { label: 'Recall',    direction: 'higher', kind: 'percent' },
  f1:        { label: 'F1 Score',  direction: 'higher', kind: 'percent' },
  auc_roc:   { label: 'AUC',       direction: 'higher', kind: 'percent' },
  mae:       { label: 'MAE',       direction: 'lower',  kind: 'decimal' },
  mse:       { label: 'MSE',       direction: 'lower',  kind: 'decimal' },
  rmse:      { label: 'RMSE',      direction: 'lower',  kind: 'decimal' },
  r2:        { label: 'R²',        direction: 'higher', kind: 'decimal' },
};

const ARENA_CLASSIFICATION_METRICS = ['accuracy', 'precision', 'recall', 'f1'];
const ARENA_REGRESSION_METRICS = ['mae', 'mse', 'rmse', 'r2'];

const ARENA_GLOSSARY = [
  { key: 'accuracy',  term: 'Accuracy',  definition: 'Percentage of predictions that were correct.' },
  { key: 'precision', term: 'Precision', definition: 'Of the cases predicted as positive, how many were actually positive?' },
  { key: 'recall',    term: 'Recall',    definition: 'Of the actual positive cases, how many did the model find?' },
  { key: 'f1',        term: 'F1',        definition: 'Balances precision and recall.' },
  { key: 'auc_roc',   term: 'AUC',       definition: 'Measures how well the model separates the classes across different thresholds.' },
  { key: 'mae',       term: 'MAE',       definition: 'Average absolute prediction error. Lower is better.' },
  { key: 'mse',       term: 'MSE',       definition: 'Average squared prediction error. Lower is better.' },
  { key: 'rmse',      term: 'RMSE',      definition: 'Penalizes larger prediction errors more strongly. Lower is better.' },
  { key: 'r2',        term: 'R²',        definition: 'How much of the variation in the target is explained by the model. Higher is generally better.' },
];

/** Primary ranking metric — mirrors EvaluationEngine.primary_metric_for (backend). */
function arenaPrimaryMetric(problemType) {
  return problemType === 'regression' ? 'r2' : 'accuracy';
}

/** Metric keys to display for a problem type. AUC is added only when the backend returned it. */
function arenaMetricKeys(problemType, results) {
  if (problemType === 'regression') return ARENA_REGRESSION_METRICS.slice();
  const keys = ARENA_CLASSIFICATION_METRICS.slice();
  const hasAuc = (results || []).some(r => !r.error && r.metrics && typeof r.metrics.auc_roc === 'number');
  if (hasAuc) keys.push('auc_roc');
  return keys;
}

/** Format a metric value: classification/rate metrics as %, errors and R² as decimals (never %). */
function arenaFormatMetric(key, value) {
  if (value === null || value === undefined || typeof value !== 'number' || isNaN(value)) return '—';
  const meta = ARENA_METRICS[key];
  if (meta && meta.kind === 'percent') return (value * 100).toFixed(1) + '%';
  return value.toFixed(4);
}

/** 'higher' | 'lower' — which direction is better for a metric. */
function arenaMetricDirection(key) {
  const meta = ARENA_METRICS[key];
  return meta ? meta.direction : 'higher';
}

/** Human-readable direction hint for a metric, e.g. "Higher is better". */
function arenaDirectionText(key) {
  return arenaMetricDirection(key) === 'lower' ? 'Lower is better' : 'Higher is better';
}

/** Arrow symbol for a metric header (not the only indicator — direction text is always shown too). */
function arenaDirectionArrow(key) {
  return arenaMetricDirection(key) === 'lower' ? '↓' : '↑';
}

/** Display label for a metric key. */
function arenaMetricLabel(key) {
  const meta = ARENA_METRICS[key];
  return meta ? meta.label : key;
}

/** Short beginner explanation of the selected problem type. */
function arenaProblemExplanation(problemType) {
  if (problemType === 'regression') {
    return 'Regression predicts a numerical value, such as price, sales, temperature, or revenue.';
  }
  return 'Classification predicts a category or class, such as Yes/No, Churn/Not Churn, or Fraud/Not Fraud.';
}

/** Glossary entries for the metrics actually displayed. */
function arenaGlossary(problemType) {
  const keys = problemType === 'regression'
    ? ARENA_REGRESSION_METRICS
    : ARENA_CLASSIFICATION_METRICS.concat(['auc_roc']);
  return ARENA_GLOSSARY.filter(g => keys.indexOf(g.key) !== -1);
}

/** Ranking note, e.g. "Models are ranked using Accuracy." */
function arenaRankingNote(primaryMetric) {
  return `Models are ranked using ${arenaMetricLabel(primaryMetric)} (${arenaDirectionText(primaryMetric).toLowerCase()}).`;
}

/** Escape user/backend-provided text before inserting into HTML. */
function arenaEscape(value) {
  if (value === null || value === undefined) return '';
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

/** Pretty-print an internal model id when no display name is known. */
function arenaPrettifyModelId(modelId) {
  return String(modelId || 'unknown').replace(/_/g, ' ');
}

/** Resolve a results entry to a display name (backend name > mapped name > prettified id). */
function arenaModelDisplayName(result, nameMap) {
  if (!result) return 'Unknown model';
  if (result.model_name && result.model_name !== result.model_type) return result.model_name;
  if (nameMap && nameMap[result.model_type]) return nameMap[result.model_type];
  if (result.model_name) return result.model_name;
  return arenaPrettifyModelId(result.model_type);
}

/** Friendly, non-technical training failure message (raw exceptions stay in the console). */
function arenaFriendlyModelError() {
  return 'Training failed. Please check the dataset and try again.';
}

/** Convert API error messages into understandable text without leaking raw exceptions. */
function arenaFriendlyApiError(message) {
  const msg = String(message || '');
  const technical = /traceback|exception|\w*error\b|HTTP \d{3}|File "|line \d+/i.test(msg);
  if (!technical) return msg || 'Something went wrong.';
  return 'Model training failed. Please check the dataset and try again.';
}

/**
 * Deterministic winner summary built purely from API results.
 *
 * - Picks the model(s) with the best primary-metric value among successful results.
 * - Never hardcodes a model; ties are reported instead of broken arbitrarily.
 * - Returns { winner: null } when no model trained successfully.
 */
function arenaBuildWinnerView(results, problemType, primaryOverride) {
  const ok = (results || []).filter(r => !r.error && r.metrics);
  const primary = primaryOverride || arenaPrimaryMetric(problemType);
  const label = arenaMetricLabel(primary);

  if (ok.length === 0) {
    return { winner: null, primaryMetric: primary, primaryLabel: label, modelsCompared: 0, modelsTested: (results || []).length };
  }

  const valueOf = r => (typeof r.metrics[primary] === 'number' ? r.metrics[primary] : null);
  const values = ok.map(valueOf).filter(v => v !== null);
  const best = values.length ? Math.max.apply(null, values) : null;

  if (best === null) {
    return { winner: null, primaryMetric: primary, primaryLabel: label, modelsCompared: 0, modelsTested: (results || []).length };
  }

  const tied = ok.filter(r => valueOf(r) === best);
  const winner = tied[0];
  const formatted = arenaFormatMetric(primary, best);
  const count = ok.length;
  const plural = count === 1 ? '' : 's';

  let explanation;
  let summary;
  if (tied.length > 1) {
    const names = tied.map(r => arenaModelDisplayName(r));
    if (tied.length === 2) {
      explanation = `Two models achieved the same best ${label} of ${formatted}: ${names[0]} and ${names[1]}.`;
    } else {
      explanation = `${tied.length} models achieved the same best ${label} of ${formatted}: ${names.join(', ')}.`;
    }
    summary = `Tied for best ${label} among ${count} tested ${problemType} model${plural}.`;
  } else {
    const name = arenaModelDisplayName(winner);
    explanation = `${name} was selected because it achieved the highest ${label} (${formatted}) among the ${count} ${problemType} model${plural} tested on this dataset.`;
    summary = `Highest ${label} among the ${count} tested ${problemType} model${plural}.`;
  }

  return {
    winner: winner,
    primaryMetric: primary,
    primaryLabel: label,
    bestValue: best,
    formattedValue: formatted,
    isTie: tied.length > 1,
    tiedModels: tied.map(r => arenaModelDisplayName(r)),
    modelsCompared: count,
    modelsTested: (results || []).length,
    explanation: explanation,
    summary: summary,
    statement: `Best among tested models on this dataset using ${label}.`,
    directionText: arenaDirectionText(primary),
    trainingTime: winner.metrics && winner.metrics.training_time ? winner.metrics.training_time : null,
  };
}

/**
 * Build comparison-table rows from API results.
 * Marks the best primary-metric cell(s) with isBest — never with a "recommended" label.
 */
function arenaBuildTable(results, problemType, nameMap, primaryOverride) {
  const keys = arenaMetricKeys(problemType, results);
  const primary = primaryOverride || arenaPrimaryMetric(problemType);
  const ok = (results || []).filter(r => !r.error && r.metrics);

  let bestValue = null;
  const values = ok
    .map(r => (typeof r.metrics[primary] === 'number' ? r.metrics[primary] : null))
    .filter(v => v !== null);
  if (values.length) bestValue = Math.max.apply(null, values);

  const rows = (results || []).map(r => {
    const failed = !!r.error;
    const value = !failed && r.metrics && typeof r.metrics[primary] === 'number' ? r.metrics[primary] : null;
    const cells = {};
    keys.forEach(k => {
      cells[k] = failed || !r.metrics ? null : arenaFormatMetric(k, r.metrics[k]);
    });
    return {
      name: arenaModelDisplayName(r, nameMap),
      failed: failed,
      errorText: failed ? arenaFriendlyModelError(r.error) : null,
      cells: cells,
      isBest: !failed && bestValue !== null && value === bestValue,
      trainingTime: !failed && r.metrics ? (r.metrics.training_time || null) : null,
    };
  });

  return { keys: keys, primary: primary, rows: rows, bestValue: bestValue };
}

// Node.js compatibility for tests (no-op in the browser).
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    ARENA_METRICS,
    ARENA_CLASSIFICATION_METRICS,
    ARENA_REGRESSION_METRICS,
    ARENA_GLOSSARY,
    arenaPrimaryMetric,
    arenaMetricKeys,
    arenaFormatMetric,
    arenaMetricDirection,
    arenaDirectionText,
    arenaDirectionArrow,
    arenaMetricLabel,
    arenaProblemExplanation,
    arenaGlossary,
    arenaRankingNote,
    arenaEscape,
    arenaPrettifyModelId,
    arenaModelDisplayName,
    arenaFriendlyModelError,
    arenaFriendlyApiError,
    arenaBuildWinnerView,
    arenaBuildTable,
  };
}
