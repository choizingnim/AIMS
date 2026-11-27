const $ = (id) => document.getElementById(id);
let offset = 0, total = 0, searching = false, selected = null;
let importSkillId = null, pageSize = 3, searchResults = [], requestId = 0, detailRequestId = 0;
let currentTab = 'instructions';
let columnSizes = [3, 0, 0];
const resultLists = () => [$('results'), $('results-middle'), $('results-last')];
const workspace = $('skill-view');
let activePage = '/';
let currentDepartment = null;
let currentSkillId = null;
let overviewDepartment = 'development';

// Illustrative departmental distribution; separate from the live skill catalog.
const departmentSkills = [
  {name: 'Development', slug: 'development', description: 'Software engineering and quality assurance.', short: 'Dev', count: 2600, previousCount: 2300},
  {name: 'Operations', slug: 'operations', description: 'Infrastructure, reliability, and operational workflows.', short: 'Ops', count: 2100, previousCount: 1870},
  {name: 'Marketing', slug: 'marketing', description: 'Campaigns, content, and market insights.', short: 'Mktg', count: 1100, previousCount: 980},
  {name: 'Finance', slug: 'finance', description: 'Financial reporting, analysis, and accounting.', short: 'Finance', count: 800, previousCount: 715},
  {name: 'Human Resources', slug: 'human-resources', description: 'People, recruitment, and employee operations.', short: 'HR', count: 600, previousCount: 535},
  {name: 'Product', slug: 'product', description: 'Research, product planning, and delivery.', short: 'Product', count: 1500, previousCount: 1325},
  {name: 'Sales', slug: 'sales', description: 'Customer engagement and sales enablement.', short: 'Sales', count: 1300, previousCount: 1140},
];
// Stable mock usage for every skill in each department, independent of the live catalog.
const departmentUsage = departmentSkills.map((department, departmentIndex) => {
  const prefix = ['DEV', 'OPS', 'MKT', 'FIN', 'HR', 'PRD', 'SAL'][departmentIndex];
  let seed = 41 + departmentIndex * 997;
  return Array.from({length: department.count}, (_, index) => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    const wave = (Math.sin(index * .42 + departmentIndex) + 1) * 210;
    const invocations = Math.round(95 + wave + seed % 270 + (index % 11 === 0 ? 250 : 0));
    return {name: `${prefix}-${String(index + 1).padStart(4, '0')}`, invocations};
  });
});
function createUsageChart(overview) {
  const range = overview.querySelector('#usage-range');
  const windowLabel = overview.querySelector('#usage-window');
  const departmentLabel = overview.querySelector('#usage-department');
  const canvas = overview.querySelector('.usage-canvas');
  const line = overview.querySelector('.usage-line');
  const area = overview.querySelector('.usage-area');
  const points = overview.querySelector('.usage-points');
  const axis = overview.querySelector('.usage-axis');
  const tooltip = overview.querySelector('.usage-tooltip');
  const windowSize = 30;
  let departmentIndex = -1, start = 0, visible = [];
  function showPoint(index) {
    const point = visible[index];
    tooltip.replaceChildren(node('span', point.name), node('strong', `${point.invocations.toLocaleString('en-US')} invocations`));
    tooltip.style.left = `${(index + .5) / visible.length * 100}%`;
    tooltip.style.bottom = `calc(${point.invocations / 1200 * 100}% + 12px)`;
    tooltip.style.setProperty('--tooltip-shift', index < 4 ? '0%' : index > visible.length - 5 ? '-100%' : '-50%');
    tooltip.hidden = false;
    [...points.children].forEach((button, position) => button.classList.toggle('is-active', position === index));
  }
  function hidePoint() {
    tooltip.hidden = true;
    [...points.children].forEach(button => button.classList.remove('is-active'));
  }
  function render() {
    const data = departmentUsage[departmentIndex];
    start = Math.max(0, Math.min(Number(range.value), data.length - windowSize));
    visible = data.slice(start, start + windowSize);
    const coords = visible.map((point, index) => ({x: (index + .5) / visible.length * 1000, y: 100 - point.invocations / 1200 * 100}));
    let path = `M ${coords[0].x} ${coords[0].y}`;
    for (let index = 1; index < coords.length; index++) {
      const previous = coords[index - 1], point = coords[index], step = (point.x - previous.x) / 3;
      path += ` C ${previous.x + step} ${previous.y}, ${point.x - step} ${point.y}, ${point.x} ${point.y}`;
    }
    line.setAttribute('d', path);
    area.setAttribute('d', `${path} L ${coords.at(-1).x} 100 L ${coords[0].x} 100 Z`);
    points.replaceChildren(); axis.replaceChildren(); hidePoint();
    visible.forEach((point, index) => {
      const button = node('button', undefined, 'usage-point');
      button.type = 'button'; button.tabIndex = index === 0 ? 0 : -1;
      button.setAttribute('aria-label', `${point.name}: ${point.invocations.toLocaleString('en-US')} invocations`);
      button.style.left = `${coords[index].x / 10}%`;
      button.style.top = `${coords[index].y}%`;
      button.onpointerenter = () => showPoint(index);
      button.onfocus = button.onclick = () => {
        [...points.children].forEach((item, position) => { item.tabIndex = position === index ? 0 : -1; });
        showPoint(index);
      };
      button.onkeydown = (event) => {
        const next = {ArrowLeft: Math.max(0, index - 1), ArrowRight: Math.min(visible.length - 1, index + 1), Home: 0, End: visible.length - 1}[event.key];
        if (next === undefined) return;
        event.preventDefault(); points.children[next].focus();
      };
      points.append(button);
      if (index % 5 === 0 || index === visible.length - 1) {
        const tick = node('span', point.name);
        tick.style.left = `${coords[index].x / 10}%`;
        axis.append(tick);
      }
    });
    const interval = `${(start + 1).toLocaleString('en-US')}–${(start + visible.length).toLocaleString('en-US')} / ${data.length.toLocaleString('en-US')}`;
    windowLabel.textContent = interval;
    range.setAttribute('aria-valuetext', `${departmentSkills[departmentIndex].name}, skills ${interval}`);
  }
  canvas.onpointerleave = () => {
    const focused = [...points.children].indexOf(document.activeElement);
    if (focused >= 0) showPoint(focused); else hidePoint();
  };
  canvas.onfocusout = (event) => { if (!points.contains(event.relatedTarget)) hidePoint(); };
  range.oninput = render;
  range.onkeydown = (event) => {
    if (event.key !== 'PageDown' && event.key !== 'PageUp') return;
    event.preventDefault();
    range.value = start + (event.key === 'PageDown' ? windowSize : -windowSize);
    render();
  };
  return (index) => {
    if (index === departmentIndex) return;
    departmentIndex = index;
    departmentLabel.textContent = departmentSkills[index].name;
    range.max = Math.max(0, departmentUsage[index].length - windowSize);
    range.value = 0;
    render();
  };
}
function showSkillOverview({reveal = false, focus = false} = {}) {
  detailRequestId++;
  selected = null;
  updateSelection();
  const overview = $('skill-overview-template').content.cloneNode(true);
  const bars = overview.querySelector('.department-bars');
  const selectUsageDepartment = createUsageChart(overview);
  const count = departmentSkills.reduce((sum, department) => sum + department.count, 0);
  const scale = Math.ceil(Math.max(...departmentSkills.map(department => department.count)) / 1000) * 1000;
  overview.querySelector('#department-total').textContent = count.toLocaleString('en-US');
  // Comparison uses the preceding seven-day snapshot of the same mock departments.
  const previousCount = departmentSkills.reduce((sum, department) => sum + department.previousCount, 0);
  const change = (count - previousCount) / previousCount * 100;
  const changeText = `${change > 0 ? '+' : ''}${change.toFixed(1)}%`;
  overview.querySelector('#department-change-arrow').textContent = change > 0 ? '↑' : change < 0 ? '↓' : '→';
  overview.querySelector('#department-change-value').textContent = changeText;
  overview.querySelector('#department-change').setAttribute('aria-label', `${changeText} compared with the previous 7 days`);
  overview.querySelector('.department-summary').title = `${count.toLocaleString('en-US')} total skills; ${previousCount.toLocaleString('en-US')} in the previous 7 days`;

  const grid = overview.querySelector('.department-chart .department-grid');
  for (let tick = scale; tick >= 0; tick -= 1000) {
    grid.append(node('span', tick.toLocaleString('en-US')));
  }
  function highlight(index) {
    selectUsageDepartment(index);
    overviewDepartment = departmentSkills[index].slug;
    document.querySelectorAll('.department-card').forEach(card => card.classList.toggle('selected', card.dataset.department === overviewDepartment));
    [...bars.children].forEach((item, position) => {
      item.querySelector('button').setAttribute('aria-pressed', String(position === index));
    });
  }
  departmentSkills.forEach((department, index) => {
    const item = node('li');
    item.style.setProperty('--bar-height', `${department.count / scale * 100}%`);
    const button = node('button', undefined, 'department-bar');
    button.type = 'button';
    button.setAttribute('aria-label', `${department.name}: ${department.count.toLocaleString('en-US')} skills, ${department.count / count * 100}% of total`);
    const value = node('span', department.count.toLocaleString('en-US'), 'department-value');
    value.setAttribute('aria-hidden', 'true');
    button.append(value);
    button.onclick = button.onfocus = () => highlight(index);
    button.onkeydown = (event) => {
      const next = {ArrowLeft: (index + departmentSkills.length - 1) % departmentSkills.length, ArrowRight: (index + 1) % departmentSkills.length, Home: 0, End: departmentSkills.length - 1}[event.key];
      if (next === undefined) return;
      event.preventDefault();
      bars.children[next].querySelector('button').focus();
    };
    const label = node('span', undefined, 'department-label');
    label.setAttribute('aria-hidden', 'true');
    label.append(node('span', department.name, 'department-full-label'), node('span', department.short, 'department-short-label'));
    item.append(button, label);
    bars.append(item);
  });
  highlight(departmentSkills.findIndex(department => department.slug === overviewDepartment));
  overview.querySelector('.overview-return').textContent = '← Departments';
  overview.querySelector('.overview-return').onclick = showLibrary;
  $('detail').setAttribute('aria-label', 'Skill overview');
  $('detail').replaceChildren(overview);
  workspace.classList.toggle('show-detail', reveal);
  if (focus) $('department-chart-title').focus({preventScroll: true});
}
$('show-skill-overview').onclick = () => { if (!currentDepartment) showSkillOverview({reveal: true, focus: true}); };


function node(tag, text, cls) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (cls) element.className = cls;
  return element;
}
function message(text, error = false) {
  if (currentSkillId) {
    const feedback = $('skill-feedback');
    if (feedback) { feedback.textContent = text; feedback.classList.toggle('error', error); feedback.hidden = !text; }
    return;
  }
  $('message').textContent = text;
  $('message').className = error ? 'error' : '';
}
async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if ($('api-key').value) headers.set('Authorization', `Bearer ${$('api-key').value}`);
  if (options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  const response = await fetch(path, {...options, headers});
  if (!response.ok) {
    let body;
    try { body = await response.json(); } catch { body = {detail: response.statusText}; }
    throw new Error(typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail));
  }
  return response;
}
async function download(path, filename) {
  const response = await api(path);
  const url = URL.createObjectURL(await response.blob());
  const anchor = node('a'); anchor.href = url; anchor.download = filename; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function action(label, fn, cls = 'quiet') {
  const button = node('button', label, cls); button.type = 'button';
  button.onclick = async () => {
    button.disabled = true;
    try { await fn(); } catch (error) { message(error.message, true); }
    finally { button.disabled = false; }
  };
  return button;
}
function updateSelection() {
  document.querySelectorAll('.skill-card[data-id]').forEach(card => {
    const active = card.dataset.id === selected;
    card.classList.toggle('selected', active);
  });
}
function renderDepartments() {
  total = departmentSkills.length;
  offset = 0;
  $('results').replaceChildren();
  for (const department of departmentSkills) {
    const card = node('a', undefined, 'skill-card department-card');
    card.href = `/skills/${department.slug}`; card.dataset.route = ''; card.dataset.department = department.slug;
    card.classList.toggle('selected', department.slug === overviewDepartment);
    const title = node('div', undefined, 'card-title');
    title.append(node('span', department.name));
    card.append(title, node('p', department.description));
    $('results').append(card);
  }
  message('');
  $('clear').hidden = true;
  $('results').setAttribute('aria-busy', 'false');
}
function showDepartmentLibrary() {
  detailRequestId++; selected = null;
  workspace.classList.remove('show-detail');
  $('detail').setAttribute('aria-label', `${currentDepartment.name} skill details`);
  $('detail').replaceChildren();
}
// Display the English description without the appended Chinese translation.
function englishDescription(text = '') {
  return text.replace(/\s+[\u3400-\u9fff][\s\S]*$/u, '').trim();
}
function renderItems(items) {
  const lists = resultLists();
  lists.forEach(list => list.replaceChildren());
  let position = 0;
  lists.forEach((list, column) => {
    for (const item of items.slice(position, position + columnSizes[column])) {
      const id = item.id || item.skill_id;
      const card = node('a', undefined, 'skill-card');
      card.href = skillPath(id); card.dataset.route = ''; card.dataset.id = id;
      const title = node('div', undefined, 'card-title');
      title.append(node('span', item.name));
      const description = englishDescription(item.description);
      card.append(title, node('p', description));
      if (item.status && item.status !== 'active') {
        card.append(node('span', item.status === 'disabled' ? 'Disabled' : 'Deleted', 'card-status'));
      }
      card.title = `${item.name}\n${description}`;
      list.append(card);
    }
    position += columnSizes[column];
  });
  if (!items.length) $('results').append(node('p', searching ? 'No matching skills.\nTry another query or adjust your filters.' : 'Your library is empty.\nImport your first skill to get started.', 'list-empty'));
  renderPagination();
  updateSelection();
}
function renderPagination() {
  $('previous').disabled = offset === 0;
  $('next').disabled = offset + pageSize >= total;
  $('page-info').textContent = `${total ? offset + 1 : 0}–${Math.min(offset + pageSize, total)} / ${total}${searching ? (total === 1 ? ' match' : ' matches') : ''}`;
  $('clear').hidden = !searching && !$('namespace').value && !$('tags').value;
  $('results').setAttribute('aria-busy', 'false');
}
async function checkConnection() {
  try {
    const health = await (await api('/health')).json();
    $('health').textContent = health.authentication ? 'Authentication enabled' : 'Local workspace';
    $('health-dot').className = 'status-dot online';
    $('connection-info').textContent = `${health.database} · ${health.embedding_provider} · ${health.authentication ? 'Authentication enabled' : 'Local mode'}`;
    if (health.embedding_provider === 'none') $('mode').value = 'keyword';
  } catch (error) {
    $('health').textContent = 'Connection error';
    $('health-dot').className = 'status-dot offline';
    $('connection-info').textContent = error.message;
    throw error;
  }
}
async function refresh({checkHealth = false} = {}) {
  if (currentSkillId) {
    if (checkHealth) await checkConnection().catch(error => message(error.message, true));
    return;
  }
  if (!currentDepartment) {
    if (activePage !== '/skills') return;
    requestId++;
    renderDepartments();
    if (checkHealth) await checkConnection().catch(error => message(error.message, true));
    return;
  }
  const request = ++requestId;
  $('results').setAttribute('aria-busy', 'true');
  $('previous').disabled = true; $('next').disabled = true;
  message('Loading…');
  try {
    if (checkHealth) {
      await checkConnection();
      if (request !== requestId) return;
    }
    let items;
    if (searching && $('query').value.trim()) {
      const data = await (await api('/api/v1/search', {method: 'POST', body: JSON.stringify({query: $('query').value, mode: $('mode').value, namespace: $('namespace').value || null, department: currentDepartment.slug, tags: $('tags').value.split(',').map(tag => tag.trim()).filter(Boolean), limit: 20})})).json();
      if (request !== requestId) return;
      searchResults = data.results; total = searchResults.length;
      offset = Math.min(offset, Math.max(0, Math.ceil(total / pageSize) - 1) * pageSize);
      items = searchResults.slice(offset, offset + pageSize);
      message(data.warnings.length ? 'Some skills need to be reindexed for semantic search.' : `${total} ${total === 1 ? 'match' : 'matches'} found · Up to 20 results`);
    } else {
      const params = new URLSearchParams({limit: pageSize, offset, department: currentDepartment.slug});
      if ($('namespace').value) params.set('namespace', $('namespace').value);
      const data = await (await api(`/api/v1/skills?${params}`)).json();
      if (request !== requestId) return;
      items = data.items; total = data.total;
      if (offset && offset >= total) { offset = Math.max(0, Math.ceil(total / pageSize) - 1) * pageSize; return refresh(); }
      message('');
    }
    renderItems(items);
  } catch (error) {
    if (request !== requestId) return;
    message(error.message, true);
    $('results').setAttribute('aria-busy', 'false');
    $('health').textContent = 'Connection error'; $('health-dot').className = 'status-dot offline';
    $('connection-info').textContent = error.message;
  }
}
function showLibrary() {
  workspace.classList.remove('show-detail');
  (document.querySelector('.skill-card.selected') || $('results').querySelector('a, button') || $('query')).focus({preventScroll: true});
}
function skillPath(id) {
  return `/skills/${currentDepartment.slug}/${encodeURIComponent(id)}`;
}
function navigateTo(path) {
  if (path !== location.pathname) history.pushState(null, '', path);
  showPage(path, {focus: true});
}
async function loadSkillPage() {
  const id = currentSkillId;
  const loading = node('p', 'Loading skill…', 'detail-loading');
  loading.setAttribute('role', 'status');
  $('detail').replaceChildren(loading);
  try { await selectSkill(id); }
  catch (error) {
    if (currentSkillId !== id) return;
    const state = node('div', undefined, 'detail-load-error');
    state.append(node('h2', 'Unable to load this skill'));
    const explanation = node('p', error.message); explanation.setAttribute('role', 'alert');
    state.append(explanation, action('Try again', loadSkillPage));
    const back = node('a', `Back to ${currentDepartment.name} Skill`, 'detail-return');
    back.href = `/skills/${currentDepartment.slug}`; back.dataset.route = '';
    state.append(back); $('detail').replaceChildren(state);
  }
}
async function selectSkill(id, number) {
  if (!currentDepartment || currentSkillId !== id) return;
  const request = ++detailRequestId;
  if (number === undefined) {
    const current = await (await api(`/api/v1/skills/${id}`)).json();
    if (request !== detailRequestId) return;
    number = current.current_revision;
  }
  const [data, history] = await Promise.all([
    api(`/api/v1/skills/${id}/revisions/${number}`).then(response => response.json()),
    api(`/api/v1/skills/${id}/revisions`).then(response => response.json()),
  ]);
  if (request !== detailRequestId) return;
  if (data.department !== currentDepartment.slug) throw new Error('This skill does not belong to this department.');
  if (selected !== id) currentTab = 'instructions';
  selected = id;
  $('page-name').textContent = data.name;
  $('view-title').textContent = `${data.name} — AIMS`;
  const detail = $('detail'); detail.setAttribute('aria-label', 'Skill details'); detail.replaceChildren();
  const top = node('div', undefined, 'detail-topline');
  top.append(node('div', `${currentDepartment.name} Skill`, 'detail-namespace'));
  const feedback = node('div', undefined, 'skill-feedback');
  feedback.id = 'skill-feedback'; feedback.hidden = true; feedback.setAttribute('role', 'status');
  const heading = node('div', undefined, 'detail-heading');
  const name = node('h2', data.name); name.title = data.name;
  heading.append(name);
  if (data.status === 'disabled' || data.status === 'deleted') {
    heading.append(node('span', data.status === 'disabled' ? 'Disabled' : 'Deleted', 'badge'));
  }
  const descriptionText = englishDescription(data.description);
  const description = node('p', descriptionText, 'detail-description'); description.title = descriptionText;
  if (data.status !== 'deleted') heading.append(action('Delete', async () => {
    await api(`/api/v1/skills/${id}`, {method: 'DELETE'}); await refresh(); await selectSkill(id, number);
  }, 'text-button danger'));
  const tabs = node('div', undefined, 'detail-tabs'); tabs.setAttribute('role', 'tablist'); tabs.setAttribute('aria-label', 'Skill content');
  const panel = node('div', undefined, 'detail-panel'); panel.id = 'detail-panel'; panel.setAttribute('role', 'tabpanel'); panel.tabIndex = 0;
  const sections = [['instructions', 'Instructions'], ['resources', `Resources ${data.files.length}`], ['history', `Versions ${history.items.length}`]];
  function activateTab(key) {
    currentTab = key;
    tabs.querySelectorAll('button').forEach(button => {
      const active = button.dataset.tab === key;
      button.setAttribute('aria-selected', String(active)); button.tabIndex = active ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', `tab-${key}`); panel.replaceChildren(); panel.scrollTop = 0;
    if (key === 'instructions') panel.append(node('pre', data.instructions || 'No instructions available.'));
    if (key === 'resources') {
      if (!data.files.length) panel.append(node('p', 'This skill has no additional resources.', 'list-empty'));
      for (const file of data.files) {
        const button = action('', () => download(`/api/v1/skills/${id}/revisions/${number}/files?path=${encodeURIComponent(file)}`, file.split('/').pop()), 'resource');
        button.append(node('span', file), node('small', '↓')); button.setAttribute('aria-label', `Download ${file}`); panel.append(button);
      }
    }
    if (key === 'history') {
      for (const revision of history.items) {
        const row = node('div', undefined, 'revision-row');
        row.append(action(`r${revision.revision}${revision.revision === data.current_revision ? ' · Current' : ''}`, () => selectSkill(id, revision.revision)), node('span', new Date(revision.created_at).toLocaleDateString('en-US', {month: 'short', day: 'numeric', year: 'numeric'})));
        if (revision.revision !== data.current_revision) row.append(action('Set as current', async () => {
          await api(`/api/v1/skills/${id}`, {method: 'PATCH', body: JSON.stringify({current_revision: revision.revision})});
          await refresh(); await selectSkill(id, revision.revision);
        }));
        panel.append(row);
      }
      panel.append(node('div', `SHA-256\n${data.digest}`, 'hash'));
    }
  }
  sections.forEach(([key, label], index) => {
    const button = node('button', label); button.type = 'button'; button.id = `tab-${key}`; button.dataset.tab = key;
    button.setAttribute('role', 'tab'); button.setAttribute('aria-controls', 'detail-panel');
    button.onclick = () => activateTab(key);
    button.onkeydown = (event) => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % sections.length;
      if (event.key === 'ArrowLeft') next = (index + sections.length - 1) % sections.length;
      if (event.key === 'Home') next = 0;
      if (event.key === 'End') next = sections.length - 1;
      if (next === undefined) return;
      event.preventDefault(); activateTab(sections[next][0]); tabs.children[next].focus();
    };
    tabs.append(button);
  });
  detail.append(top, heading, description, feedback, tabs, panel);
  activateTab(currentTab);
}
function paginate(direction) {
  offset = Math.max(0, offset + direction * pageSize);
  if (searching && currentDepartment) renderItems(searchResults.slice(offset, offset + pageSize));
  else refresh();
}
$('previous').onclick = () => paginate(-1);
$('next').onclick = () => paginate(1);
$('search-form').onsubmit = (event) => {
  event.preventDefault(); searching = Boolean($('query').value.trim()); offset = 0; refresh();
};
$('clear').onclick = () => {
  searching = false; offset = 0; $('query').value = ''; $('namespace').value = ''; $('tags').value = ''; refresh();
};
$('query').addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.isComposing) { event.preventDefault(); $('search-form').requestSubmit(); }
});
$('query').addEventListener('search', () => { if (!$('query').value) { searching = false; offset = 0; refresh(); } });
$('toggle-filters').onclick = () => {
  const expanded = $('toggle-filters').getAttribute('aria-expanded') !== 'true';
  $('toggle-filters').setAttribute('aria-expanded', String(expanded)); $('filters').hidden = !expanded;
};
$('namespace').onchange = () => { offset = 0; refresh(); };
$('mode').onchange = $('tags').onchange = () => { if (searching) { offset = 0; refresh(); } };
$('open-connection').onclick = () => $('connection-dialog').showModal();
$('cancel-connection').onclick = () => $('connection-dialog').close();
$('connection-form').onsubmit = async (event) => {
  event.preventDefault(); $('connection-dialog').close();
  if (currentSkillId) { await loadSkillPage(); await refresh({checkHealth: true}); }
  else if (activePage === '/skills' || currentDepartment) await refresh({checkHealth: true});
  else await checkConnection().catch(() => {});
};
$('open-import').onclick = () => {
  if (!currentDepartment) return;
  importSkillId = null; $('import-form').reset(); $('package-name').textContent = 'No file selected'; $('import-title').textContent = 'Import skill package';
  $('import-namespace').value = currentDepartment.slug; $('import-namespace').disabled = true; $('import-status').textContent = ''; $('import-status').className = '';
  $('import-dialog').showModal();
};
$('package').onchange = () => { $('package-name').textContent = $('package').files[0]?.name || 'No file selected'; };
$('cancel-import').onclick = () => $('import-dialog').close();
$('import-form').onsubmit = async (event) => {
  event.preventDefault();
  const body = new FormData(); body.set('file', $('package').files[0]); body.set('namespace', $('import-namespace').value);
  body.set('tags', $('import-tags').value); body.set('source', $('source').value);
  $('submit-import').disabled = true; $('import-status').className = '';
  $('import-status').textContent = 'Importing… The first semantic import may need to download the model.';
  try {
    const data = await (await api(importSkillId ? `/api/v1/skills/${importSkillId}/revisions` : '/api/v1/skills/import', {method: 'POST', body})).json();
    $('import-dialog').close(); $('import-form').reset(); $('package-name').textContent = 'No file selected'; searching = false; offset = 0;
    $('query').value = ''; $('namespace').value = ''; $('tags').value = '';
    if (currentSkillId === data.id) await selectSkill(data.id, data.revision);
    else navigateTo(skillPath(data.id));
  } catch (error) { $('import-status').className = 'error'; $('import-status').textContent = error.message; }
  finally { $('submit-import').disabled = false; }
};

// Fit whole cards into the available height, keeping pagination in view.
let resizeTimer;
function measurePageSize() {
  if (!currentDepartment || currentSkillId) return false;
  const catalog = document.querySelector('.catalog');
  const columns = Number(getComputedStyle(catalog).getPropertyValue('--catalog-columns')) || 1;
  const panels = [...catalog.querySelectorAll('.catalog-column')];
  const pagination = catalog.querySelector('.pagination');
  if (pagination.parentElement !== panels[columns - 1]) panels[columns - 1].append(pagination);
  const lists = resultLists();
  if (!lists[0].clientHeight) return false;
  const cardHeight = matchMedia('(max-height: 440px)').matches ? 64 : 94;
  const sizes = lists.map((list, index) => index < columns
    ? Math.max(1, Math.min(Math.floor(200 / columns), Math.floor((list.clientHeight + 6) / (cardHeight + 6))))
    : 0);
  if (sizes.every((size, index) => size === columnSizes[index])) return false;
  columnSizes = sizes;
  pageSize = sizes.reduce((sum, size) => sum + size, 0);
  offset = Math.floor(offset / pageSize) * pageSize;
  return true;
}
function fitPage() {
  if ((activePage !== '/skills' && !currentDepartment) || !measurePageSize()) return;
  if (searching && currentDepartment) renderItems(searchResults.slice(offset, offset + pageSize));
  else refresh();
}
const catalogObserver = new ResizeObserver(() => { clearTimeout(resizeTimer); resizeTimer = setTimeout(fitPage, 100); });
resultLists().forEach(list => catalogObserver.observe(list));

function showPage(path, {focus = false} = {}) {
  activePage = path.replace(/\/$/, '') || '/';
  const match = activePage.match(/^\/skills\/([^/]+)(?:\/([^/]+))?$/);
  currentDepartment = departmentSkills.find(department => department.slug === match?.[1]) || null;
  currentSkillId = currentDepartment && match?.[2] ? match[2] : null;
  const libraryPage = Boolean(currentDepartment) && !currentSkillId;
  const skillPage = activePage === '/skills' || Boolean(currentDepartment);
  workspace.classList.toggle('department-directory', activePage === '/skills');
  workspace.classList.toggle('skill-library', libraryPage);
  workspace.classList.toggle('skill-detail-page', Boolean(currentSkillId));
  document.querySelector('.catalog').hidden = Boolean(currentSkillId);
  document.querySelectorAll('.catalog-secondary').forEach(column => { column.hidden = !libraryPage; });
  $('search-form').hidden = !currentDepartment;
  document.querySelector('.catalog .pagination').hidden = !currentDepartment;
  requestId++; detailRequestId++;
  offset = 0; searching = false; searchResults = [];
  $('query').value = ''; $('namespace').value = ''; $('tags').value = '';
  $('filters').hidden = true; $('toggle-filters').setAttribute('aria-expanded', 'false');
  $('toggle-filters').hidden = !currentDepartment;
  $('catalog-title').textContent = currentDepartment ? 'All' : 'Departments';
  $('query-label').textContent = currentDepartment ? `Search ${currentDepartment.name} skills` : 'Search departments';
  $('results').setAttribute('aria-label', currentDepartment ? `${currentDepartment.name} skills` : 'Departments');
  document.querySelector('.catalog').setAttribute('aria-label', currentDepartment ? 'Skill catalog' : 'Departments');
  $('skills-breadcrumb').hidden = !currentDepartment;
  $('department-breadcrumb-divider').hidden = !currentDepartment;
  $('department-skills-breadcrumb').hidden = !currentSkillId;
  $('skill-breadcrumb-divider').hidden = !currentSkillId;
  if (currentDepartment) {
    $('department-skills-breadcrumb').href = `/skills/${currentDepartment.slug}`;
    $('department-skills-breadcrumb').textContent = `${currentDepartment.name} Skill`;
  }
  $('home-view').hidden = activePage !== '/';
  $('home-header').hidden = activePage !== '/';
  document.querySelector('.app-header').hidden = activePage === '/';
  document.body.classList.toggle('home-page', activePage === '/');
  $('skill-view').hidden = !skillPage;
  $('mcp-view').hidden = activePage !== '/mcp';
  $('agents-view').hidden = activePage !== '/agents';
  $('assets-view').hidden = activePage !== '/assets';
  $('open-import').hidden = !libraryPage;
  $('show-skill-overview').hidden = activePage !== '/skills';
  $('page-navigation').hidden = activePage === '/';
  const pageName = currentSkillId ? 'Skill' : currentDepartment ? `${currentDepartment.name} Skill` : {'/skills': 'Department', '/mcp': 'MCP', '/agents': 'Agents', '/assets': 'Assets'}[activePage];
  $('page-name').textContent = pageName || '';
  $('view-title').textContent = activePage === '/' ? 'AIMS home' : `${pageName} — AIMS`;
  if (currentSkillId) {
    selected = null; currentTab = 'instructions';
    workspace.classList.remove('show-detail');
    loadSkillPage();
    checkConnection().catch(() => {});
  } else if (skillPage) {
    if (currentDepartment) { overviewDepartment = currentDepartment.slug; showDepartmentLibrary(); }
    else showSkillOverview();
    measurePageSize();
    refresh({checkHealth: true});
  } else {
    requestId++; detailRequestId++;
    checkConnection().catch(() => {});
  }
  if (focus) $('main-content').focus({preventScroll: true});
}
document.addEventListener('click', (event) => {
  const link = event.target.closest('a[data-route]');
  if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  const destination = new URL(link.href).pathname;
  navigateTo(destination);
});
window.addEventListener('popstate', () => showPage(location.pathname, {focus: true}));
showPage(location.pathname);


// Present the same introduction as three columns or keyboard-accessible mobile tabs.
const overviewMedia = window.matchMedia('(max-width: 680px)');
const overviewTablist = document.querySelector('.home-overview-tabs');
const overviewTabs = [...overviewTablist.querySelectorAll('[role="tab"]')];
const overviewPanels = [...document.querySelectorAll('.home-overview-item')];
let overviewIndex = 0;
function updateOverview() {
  overviewTablist.hidden = !overviewMedia.matches;
  overviewTabs.forEach((tab, index) => {
    const active = index === overviewIndex;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    const panel = overviewPanels[index];
    panel.hidden = overviewMedia.matches && !active;
    if (overviewMedia.matches) {
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
      panel.tabIndex = 0;
    } else {
      panel.removeAttribute('role');
      panel.removeAttribute('aria-labelledby');
      panel.removeAttribute('tabindex');
    }
  });
}
overviewTabs.forEach((tab, index) => {
  tab.addEventListener('click', () => { overviewIndex = index; updateOverview(); });
  tab.addEventListener('keydown', (event) => {
    const next = {ArrowLeft: (index + 2) % 3, ArrowRight: (index + 1) % 3, Home: 0, End: 2}[event.key];
    if (next === undefined) return;
    event.preventDefault();
    overviewIndex = next;
    updateOverview();
    overviewTabs[next].focus();
  });
});
overviewMedia.addEventListener('change', updateOverview);
updateOverview();


$('read-home-intro').addEventListener('click', () => {
  $('home-intro-dialog-copy').textContent = $('home-intro-extension').textContent;
  $('home-intro-dialog').showModal();
});
$('close-home-intro').addEventListener('click', () => $('home-intro-dialog').close());
