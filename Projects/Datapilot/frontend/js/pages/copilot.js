/**
 * DataPilot AI — AI Copilot Page
 *
 * Sends {message, context:{dataset_id, model_id, messages}} to POST /api/copilot/chat
 * and renders response + sources + contextual hints (XSS-safe).
 */

let chatHistory = [];

// Backend hint codes → user-facing contextual guidance
const COPILOT_HINTS = {
  dataset_none: 'Load a dataset to ask questions about your data.',
  dataset_not_in_memory: 'The selected dataset is no longer available in memory. Please reload or re-upload it.',
  documents_none: 'Upload a document to ask questions about its contents.',
  documents_retrieval_error: 'Document search is unavailable right now — please try again.',
  model_none: 'Train a model to ask model-performance or prediction questions.',
  xai_none: 'Run a model explanation to get prediction reasons.',
};

const COPILOT_SUGGESTIONS = [
  'How to get started?',
  'Explain metrics',
  'What is overfitting?',
  'What is cross validation?',
  'Which model should I use?',
  'My model is overfitting',
  'Feature engineering tips',
  'How to handle missing data?',
];

const HISTORY_WINDOW = 12; // recent messages sent to the backend

async function renderCopilot(container) {
  container.innerHTML = `
    <div class="page" style="height: calc(100vh - 64px); display:flex; flex-direction:column">
      <div class="page-header" style="flex-shrink:0">
        <h1 class="page-header-title">✦ AI Copilot</h1>
        <p class="page-header-desc">Your intelligent ML assistant. Ask anything about machine learning, your data, or how to improve your models.</p>
      </div>

      <div class="glass-card no-hover" style="flex:1; display:flex; flex-direction:column; overflow:hidden; padding:0">
        <!-- Quick Suggestions -->
        <div id="copilot-suggestions" style="padding:var(--space-4); border-bottom:var(--border-subtle); flex-shrink:0; overflow-x:auto; white-space:nowrap;">
          <span class="text-muted" style="font-size:var(--text-xs); margin-right:8px">Try asking:</span>
          ${COPILOT_SUGGESTIONS.map(q => `
            <button class="btn btn-outline btn-sm" onclick="askCopilot('${q}')" style="display:inline-flex; margin-right:4px; white-space:nowrap">${q}</button>
          `).join('')}
        </div>

        <!-- Context status (dataset / model / documents available to the Copilot) -->
        <div id="copilot-context-status" style="padding:6px var(--space-4); border-bottom:var(--border-subtle); flex-shrink:0; font-size:var(--text-xs); color:var(--text-muted)">
          Context: <span id="copilot-ctx-status">checking…</span>
        </div>

        <!-- Chat Messages -->
        <div class="chat-messages" id="chat-messages">
          ${chatHistory.length === 0 ? `
            <div class="chat-message bot animate-fade-in-up">
              <div class="chat-avatar">✦</div>
              <div class="chat-bubble">
                <h1>Hi! I'm your ML Copilot</h1>
                <p>I'm here to help you build better machine learning models. I can:</p>
                <ul>
                  <li><strong>Answer general ML questions</strong> — metrics, algorithms, best practices</li>
                  <li><strong>Analyze your dataset</strong> — rows, columns, missing values, quality</li>
                  <li><strong>Explain your models</strong> — performance, comparisons, prediction reasons</li>
                  <li><strong>Summarize your documents</strong> — ask questions about uploaded PDFs</li>
                </ul>
                <p>Just type a question below, or click one of the quick suggestions above!</p>
              </div>
            </div>
          ` : chatHistory.map(msg => renderChatMessage(msg)).join('')}
        </div>

        <!-- Input Bar -->
        <div class="chat-input-bar">
          <input type="text" class="form-input" id="copilot-input" 
                 placeholder="Ask me anything about ML..." 
                 onkeydown="if(event.key==='Enter') sendCopilotMessage()"
                 autocomplete="off">
          <button class="btn btn-primary" onclick="sendCopilotMessage()" id="copilot-send-btn">
            Send ➤
          </button>
        </div>
      </div>
    </div>
  `;

  // Focus input
  setTimeout(() => document.getElementById('copilot-input')?.focus(), 300);
  renderCopilotContextStatus();
}

async function renderCopilotContextStatus() {
  const el = document.getElementById('copilot-ctx-status');
  if (!el) return;

  const sep = ' <span style="opacity:.4">·</span> ';
  const parts = [];

  parts.push(AppState.currentDatasetName
    ? `Dataset: ${escapeHtml(AppState.currentDatasetName)} ✓`
    : 'No dataset loaded');

  parts.push(AppState.activeModelName
    ? `Model: ${escapeHtml(String(AppState.activeModelName))} ✓`
    : 'No trained model');

  try {
    const res = await API.getDocuments();
    const docs = (res && res.documents) || [];
    parts.push(docs.length
      ? `Documents: ${docs.length} indexed ✓`
      : 'No documents');
  } catch (e) {
    parts.push('Documents: unavailable');
  }

  // Only update if the user hasn't navigated away
  const statusEl = document.getElementById('copilot-ctx-status');
  if (statusEl) statusEl.innerHTML = parts.join(sep);
}

function renderChatMessage(msg) {
  if (msg.role === 'user') {
    return `
      <div class="chat-message user animate-fade-in-up">
        <div class="chat-avatar">◈</div>
        <div class="chat-bubble">${escapeHtml(msg.content)}</div>
      </div>
    `;
  }

  const sourcesHtml = (msg.sources && msg.sources.length) ? `
    <div class="chat-sources" style="margin-top:8px; padding-top:8px; border-top:1px dashed var(--border-subtle); font-size:var(--text-xs); color:var(--text-muted)">
      <strong>Sources</strong>
      <ul style="margin:4px 0 0 16px; padding:0">
        ${msg.sources.map(s => `
          <li>📄 ${escapeHtml(String(s.document || 'unknown'))}${s.page ? ` — page ${escapeHtml(String(s.page))}` : ''}</li>
        `).join('')}
      </ul>
    </div>
  ` : '';

  const hintsHtml = (msg.hints && msg.hints.length) ? `
    <div class="chat-hints" style="margin-top:8px; font-size:var(--text-xs); color:var(--text-muted)">
      ${msg.hints.map(h => escapeHtml(COPILOT_HINTS[h] || h)).join('<br>')}
    </div>
  ` : '';

  return `
    <div class="chat-message bot animate-fade-in-up">
      <div class="chat-avatar">✦</div>
      <div class="chat-bubble">${renderMarkdown(msg.content)}${sourcesHtml}${hintsHtml}</div>
    </div>
  `;
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function askCopilot(question) {
  const input = document.getElementById('copilot-input');
  if (input) {
    input.value = question;
    sendCopilotMessage();
  }
}

async function sendCopilotMessage() {
  const input = document.getElementById('copilot-input');
  const message = input?.value?.trim();
  if (!message) return;

  // Add user message
  chatHistory.push({ role: 'user', content: message });
  input.value = '';

  const messagesEl = document.getElementById('chat-messages');
  messagesEl.innerHTML += renderChatMessage({ role: 'user', content: message });

  // Add loading indicator
  const loadingId = 'loading-' + Date.now();
  messagesEl.innerHTML += `
    <div class="chat-message bot animate-fade-in-up" id="${loadingId}">
      <div class="chat-avatar">🤖</div>
      <div class="chat-bubble">
        <div class="loading-dots"><span></span><span></span><span></span></div>
        <span class="text-muted" style="font-size:var(--text-xs); margin-left:8px">Thinking...</span>
      </div>
    </div>
  `;
  messagesEl.scrollTop = messagesEl.scrollHeight;

  // Disable send
  const btn = document.getElementById('copilot-send-btn');
  if (btn) btn.disabled = true;

  try {
    // Recent conversation (excluding the message we just pushed) — bounded window
    const history = chatHistory
      .slice(0, -1)
      .slice(-HISTORY_WINDOW)
      .map(m => ({
        role: m.role === 'bot' ? 'assistant' : 'user',
        content: String(m.content || '').slice(0, 1000),
      }));

    const context = {
      dataset_id: AppState.currentDatasetId || null,
      model_id: AppState.activeModelId || null,
      messages: history,
    };

    const result = await API.chatCopilot(message, context);

    // Remove loading
    document.getElementById(loadingId)?.remove();

    // Add bot response (with sources + hints for re-renders)
    const botMessage = {
      role: 'bot',
      content: result.response,
      sources: result.sources || [],
      hints: result.hints || [],
      mode: result.mode || '',
    };
    chatHistory.push(botMessage);
    messagesEl.innerHTML += renderChatMessage(botMessage);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  } catch (e) {
    document.getElementById(loadingId)?.remove();
    messagesEl.innerHTML += `
      <div class="chat-message bot animate-fade-in-up">
        <div class="chat-avatar">✦</div>
        <div class="chat-bubble" style="border-color:var(--error)">
          Sorry, I encountered an error: ${escapeHtml(e.message)}. Please try again!
        </div>
      </div>
    `;
    messagesEl.scrollTop = messagesEl.scrollHeight;
  } finally {
    if (btn) btn.disabled = false;
    input?.focus();
  }
}
