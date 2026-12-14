/**
 * DataPilot AI — Main App (SPA Router)
 */

const pages = {
  dashboard: renderDashboard,
  data: renderDataExplorer,
  build: renderBuildWizard,
  pipeline: renderPipeline,
  arena: renderArena,
  automl: renderAutoML,
  business: renderBusinessDashboard,
  experiments: renderExperiments,
  copilot: renderCopilot,
};

// Nav items shown per mode. 'simple' (default) collapses Pipeline/Compare/AutoML
// into one guided "Build Model" wizard; 'advanced' exposes every page.
const NAV_ITEMS = [
  { page: 'dashboard', icon: '◉', label: { simple: 'Home', advanced: 'Dashboard' } },
  { page: 'data', icon: '◫', label: { simple: 'My Data', advanced: 'Data' } },
  { page: 'build', icon: '✦', label: { simple: 'Build Model' }, modes: ['simple'] },
  { page: 'pipeline', icon: '⬡', label: { advanced: 'Pipeline' }, modes: ['advanced'] },
  { page: 'arena', icon: '△', label: { advanced: 'Compare' }, modes: ['advanced'] },
  { page: 'automl', icon: '⚙', label: { advanced: 'AutoML' }, modes: ['advanced'] },
  { page: 'business', icon: '◆', label: { simple: 'Insights', advanced: 'Business' } },
  { page: 'experiments', icon: '◇', label: { simple: 'History', advanced: 'Experiments' }, badge: true },
];

function renderNav() {
  const links = document.getElementById('topnav-links');
  if (!links) return;
  const mode = AppState.uiMode;

  links.innerHTML = NAV_ITEMS
    .filter(item => !item.modes || item.modes.includes(mode))
    .map(item => {
      const label = item.label[mode] || item.label.simple || item.label.advanced;
      const active = AppState.currentPage === item.page ? ' active' : '';
      const badge = item.badge ? '<span class="nav-item-badge" id="exp-count" style="display:none">0</span>' : '';
      return `
        <div class="nav-item${active}" data-page="${item.page}" onclick="navigateTo('${item.page}')">
          <span class="nav-item-icon">${item.icon}</span>
          <span>${label}</span>
          ${badge}
        </div>
      `;
    }).join('');

  const toggle = document.getElementById('mode-toggle');
  if (toggle) {
    toggle.querySelectorAll('[data-mode]').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.mode === mode);
    });
  }
}

function setUiMode(mode) {
  if (mode === AppState.uiMode) return;
  AppState.uiMode = mode;
  localStorage.setItem('dp_ui_mode', mode);
  renderNav();

  // A page that only exists in the other mode isn't reachable from the nav
  // anymore — send the user to that mode's nearest equivalent.
  const stillVisible = NAV_ITEMS.find(i => i.page === AppState.currentPage && (!i.modes || i.modes.includes(mode)));
  if (!stillVisible) {
    if (mode === 'simple' && ['pipeline', 'arena', 'automl'].includes(AppState.currentPage)) {
      navigateTo('build');
    } else if (mode === 'advanced' && AppState.currentPage === 'build') {
      navigateTo('automl');
    }
  }
}

function navigateTo(page) {
  // Close mobile nav if open
  const links = document.getElementById('topnav-links');
  if (links) links.classList.remove('mobile-open');

  // Update state
  AppState.currentPage = page;
  window.location.hash = page;

  renderNav();

  // Render page
  const container = document.getElementById('page-container');
  container.innerHTML = '<div class="text-center p-6"><div class="loading-dots"><span></span><span></span><span></span></div></div>';

  if (pages[page]) {
    // Small delay for transition feel
    setTimeout(() => {
      pages[page](container);
    }, 100);
  }
}

// Mobile nav toggle
function toggleMobileNav() {
  const links = document.getElementById('topnav-links');
  if (links) links.classList.toggle('mobile-open');
}

// Legacy compat for old sidebar toggle calls
function toggleMobileSidebar() {
  toggleMobileNav();
}

// Handle back/forward
window.addEventListener('hashchange', () => {
  const page = window.location.hash.replace('#', '') || 'dashboard';
  if (pages[page] && page !== AppState.currentPage) {
    navigateTo(page);
  }
});

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  renderNav();
  const page = window.location.hash.replace('#', '') || 'dashboard';
  navigateTo(page);
});
