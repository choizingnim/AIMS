const $ = (id) => document.getElementById(id);
let offset = 0, total = 0, searching = false, selected = null, importSkillId = null;
const pageSize = 20;
function node(tag, text, cls) { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; }
function message(text, error = false) { $('message').textContent = text; $('message').className = error ? 'error' : ''; }
async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if ($('api-key').value) headers.set('Authorization', `Bearer ${$('api-key').value}`);
  if (options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  const response = await fetch(path, {...options, headers});
  if (!response.ok) { let body; try { body = await response.json(); } catch { body = {detail: response.statusText}; } throw new Error(typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)); }
  return response;
}
async function download(path, filename) { const response = await api(path); const url = URL.createObjectURL(await response.blob()); const anchor = node('a'); anchor.href = url; anchor.download = filename; anchor.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); }
function action(label, fn, cls = 'quiet') { const b = node('button', label, cls); b.type = 'button'; b.onclick = async () => { b.disabled = true; try { await fn(); } catch(e) { message(e.message, true); } finally { b.disabled = false; } }; return b; }
async function refresh() {
  message('正在加载…');
  try {
    const health = await (await api('/health')).json();
    $('health').textContent = `${health.database} · ${health.embedding_provider} · ${health.authentication ? '已启用认证' : '本地模式'}`;
    if (health.embedding_provider === 'none') $('mode').value = 'keyword';
    let items;
    if (searching && $('query').value.trim()) {
      const data = await (await api('/api/v1/search', {method: 'POST', body: JSON.stringify({query: $('query').value, mode: $('mode').value, namespace: $('namespace').value || null, tags: $('tags').value.split(',').map(t => t.trim()).filter(Boolean), limit: 20})})).json();
      items = data.results; total = items.length; message(`${items.length} 个结果 · ${data.mode}${data.warnings.length ? ' · 部分技能需要重新建立语义索引' : ''}`);
    } else {
      const params = new URLSearchParams({limit: pageSize, offset}); if ($('namespace').value) params.set('namespace', $('namespace').value);
      const data = await (await api(`/api/v1/skills?${params}`)).json(); items = data.items; total = data.total; message(total ? '选择技能以查看内容和历史版本。' : '技能库还是空的。导入第一个技能，开始管理你的能力。');
    }
    $('count').textContent = total; $('results').replaceChildren();
    for (const item of items) {
      const id = item.id || item.skill_id;
      const card = node('button', undefined, `skill-card${id === selected ? ' selected' : ''}`);
      const title = node('div', undefined, 'card-title'); title.append(node('span', item.name), node('span', `r${item.revision} · ${item.status || 'active'}`, 'badge'));
      const meta = node('div', undefined, 'card-meta'); meta.append(node('span', item.namespace), node('span', (item.tags || []).join(' · ')));
      card.append(title, node('p', item.description), meta); card.onclick = () => selectSkill(id, item.revision).catch(e => message(e.message, true)); $('results').append(card);
    }
    $('previous').disabled = searching || offset === 0; $('next').disabled = searching || offset + pageSize >= total;
    $('page-info').textContent = searching ? '最多展示 20 个结果' : `${total ? offset + 1 : 0}–${Math.min(offset + pageSize, total)} / ${total}`;
  } catch(e) { message(e.message, true); }
}
async function selectSkill(id, number) {
  const data = await (await api(`/api/v1/skills/${id}/revisions/${number}`)).json();
  const history = await (await api(`/api/v1/skills/${id}/revisions`)).json(); selected = id;
  const detail = $('detail'); detail.replaceChildren();
  detail.append(node('div', data.namespace, 'detail-namespace'));
  const heading = node('div', undefined, 'detail-heading'); heading.append(node('h2', data.name), node('span', `r${number}`, 'badge')); detail.append(heading, node('p', data.description));
  const controls = node('div', undefined, 'detail-actions');
  controls.append(action('上传新版本', async () => { importSkillId = id; $('import-namespace').value = data.namespace; $('import-namespace').disabled = true; $('import-tags').value = data.tags.join(','); $('source').value = data.source || ''; $('import-status').textContent = `为 ${data.name} 创建新版本`; $('import-dialog').showModal(); }));
  controls.append(action('下载技能包', () => download(data.download_url, `${data.name}-r${number}.zip`)));
  controls.append(action(data.status === 'active' ? '停用' : '启用 / 恢复', async () => { await api(`/api/v1/skills/${id}`, {method:'PATCH', body:JSON.stringify({status:data.status === 'active' ? 'disabled' : 'active'})}); await refresh(); await selectSkill(id, number); }));
  controls.append(action('软删除', async () => { await api(`/api/v1/skills/${id}`, {method:'DELETE'}); await refresh(); await selectSkill(id, number); }));
  detail.append(controls, node('div', `SHA-256 ${data.digest}`, 'hash'), node('h3', 'Instructions'), node('pre', data.instructions), node('h3', 'Resources'));
  for (const file of data.files) detail.append(action(file, () => download(`/api/v1/skills/${id}/revisions/${number}/files?path=${encodeURIComponent(file)}`, file.split('/').pop()), 'resource'));
  detail.append(node('h3', 'Version history'));
  for (const revision of history.items) {
    const row = node('div', undefined, 'revision-row');
    row.append(action(`r${revision.revision}${revision.revision === data.current_revision ? ' · 当前' : ''}`, () => selectSkill(id, revision.revision)), node('span', new Date(revision.created_at).toLocaleDateString()));
    if (revision.revision !== data.current_revision) row.append(action('设为当前', async () => { await api(`/api/v1/skills/${id}`, {method:'PATCH', body:JSON.stringify({current_revision:revision.revision})}); await refresh(); await selectSkill(id, revision.revision); }));
    detail.append(row);
  }
}
$('connect').onclick = () => refresh();
$('search-form').onsubmit = (event) => { event.preventDefault(); searching = Boolean($('query').value.trim()); offset = 0; refresh(); };
$('clear').onclick = () => { searching = false; offset = 0; $('query').value = ''; $('tags').value = ''; refresh(); };
$('previous').onclick = () => { offset = Math.max(0, offset - pageSize); refresh(); };
$('next').onclick = () => { offset += pageSize; refresh(); };
$('open-import').onclick = () => { importSkillId = null; $('import-form').reset(); $('import-namespace').disabled = false; $('import-status').textContent = ''; $('import-dialog').showModal(); };
$('cancel-import').onclick = () => $('import-dialog').close();
$('import-form').onsubmit = async (event) => {
  event.preventDefault(); const body = new FormData(); body.set('file', $('package').files[0]); body.set('namespace', $('import-namespace').value); body.set('tags', $('import-tags').value); body.set('source', $('source').value);
  $('submit-import').disabled = true; $('import-status').textContent = '正在导入；首次使用语义模型需要下载模型文件。';
  try { const data = await (await api(importSkillId ? `/api/v1/skills/${importSkillId}/revisions` : '/api/v1/skills/import', {method:'POST', body})).json(); $('import-dialog').close(); $('import-form').reset(); searching = false; offset = 0; await refresh(); await selectSkill(data.id, data.revision); }
  catch(e) { $('import-status').textContent = e.message; }
  finally { $('submit-import').disabled = false; }
};
refresh();
