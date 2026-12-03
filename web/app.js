'use strict';
const $ = (id) => document.getElementById(id);
let state = null;
let activePage = 'overview';
let pollTimer = null;
let toastTimer = null;
const labels = {overview: 'Vue d’ensemble', analysis: 'Analyser du code', mission: 'Démo explorateur', delivery: 'Préparer la remise'};
const format = (n) => new Intl.NumberFormat('fr-FR', {maximumFractionDigits: 1}).format(n);
function fail(error) { $('error').textContent = error.message || String(error); $('error').hidden = false; }
function toast(text) { clearTimeout(toastTimer); $('toast').textContent = text; $('toast').hidden = false; toastTimer = setTimeout(() => $('toast').hidden = true, 3500); }
async function api(path, data) {
  const options = data === undefined ? {} : {method: 'POST', headers: {'Content-Type': 'application/json', 'X-GreenSkill': '1'}, body: JSON.stringify(data)};
  const response = await fetch(path, {...options, credentials: 'same-origin', cache: 'no-store'});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Action impossible');
  return result;
}
function displayMetric(name, before, after, unit='') {
  const percent = before > 0 ? (after / before - 1) * 100 : 0;
  $(name + '-gain').textContent = (percent > 0 ? '+' : '−') + format(Math.abs(percent)) + ' %';
  $(name + '-before').textContent = format(before) + unit;
  $(name + '-after').textContent = format(after) + unit;
  const bar = $(name + '-bar');
  bar.style.width = Math.min(100, Math.max(1, before ? after / before * 100 : 100)) + '%';
}
function renderBenchmark(b) {
  if (!b) { $('benchmark-status').textContent = 'Lancer les mesures pour afficher les résultats.'; return; }
  displayMetric('cpu', b.cpu.before_operations, b.cpu.after_operations);
  displayMetric('memory', b.memory.before_peak_bytes / 1024, b.memory.after_peak_bytes / 1024, ' Kio');
  displayMetric('network', b.network.before_calls, b.network.after_calls);
  $('cpu-time').textContent = format(b.cpu.before.median_ms) + ' → ' + format(b.cpu.after.median_ms) + ' ms';
  $('environment').textContent = `Python ${b.environment.python} · ${b.cpu.n} équipements · ${b.cpu.repeats} répétitions alternées · CPU avant : ${format(b.cpu.before.min_ms)}–${format(b.cpu.before.max_ms)} ms / après : ${format(b.cpu.after.min_ms)}–${format(b.cpu.after.max_ms)} ms · mesure ${new Date(b.generated_at_utc).toLocaleString('fr-FR')}. Données pédagogiques ; aucune mesure d’énergie.`;
}
function renderTests(t) {
  if (!t) { $('test-count').textContent = '—'; $('test-detail').textContent = 'Tests non exécutés. Lancer VERIFIER.cmd.'; return; }
  $('test-count').textContent = t.passed;
  $('test-detail').textContent = `${t.total} tests exécutés · ${t.skipped} non exécuté(s) · ${t.failures + t.errors} échec(s). ${t.skipped ? 'Les détails des exclusions sont conservés dans evidence/tests.txt.' : ''}`;
}
function renderMission(m) {
  $('mission-cards').replaceChildren();
  const units = {'radio': '%', 'water': 'L', 'temp': '°C'};
  m.cards.forEach(card => {
    const article = document.createElement('article'); article.className = 'metric';
    const title = document.createElement('div'); title.className = 'panel-kicker'; title.textContent = card.label;
    const value = document.createElement('div'); value.className = 'metric-value'; value.textContent = format(card.value) + ' ' + units[card.id];
    const note = document.createElement('p'); note.textContent = m.connected ? 'Relevé simulé · connexion active' : 'Dernier relevé simulé reçu';
    article.append(title, value, note); $('mission-cards').append(article);
  });
  $('mission-alerts').replaceChildren();
  m.alerts.forEach(text => { const el = document.createElement('div'); el.className = 'mission-alert'; el.textContent = text; $('mission-alerts').append(el); });
  const names = ['Eau et nourriture préparées', 'Radio et téléphone chargés', 'Trousse de secours vérifiée', 'Itinéraire et retour communiqués'];
  const focused = document.activeElement;
  const focusCheck = focused?.matches('[data-check]') ? focused.dataset.check : null;
  $('checklist').replaceChildren();
  names.forEach((text, i) => {
    const label = document.createElement('label'); label.className = 'check-row';
    const input = document.createElement('input'); input.type = 'checkbox'; input.checked = m.checks[i]; input.dataset.check = i;
    const span = document.createElement('span'); span.textContent = text; label.append(input, span); $('checklist').append(label);
  });
  if (focusCheck !== null) document.querySelector(`[data-check="${focusCheck}"]`)?.focus();
  $('readiness').textContent = m.ready ? 'Checklist complétée · aucune alerte dans ce scénario' : `${m.checks.filter(Boolean).length}/4 vérifications · ${m.alerts.length ? 'revoir les alertes avant la sortie' : 'préparation en cours'}`;
  $('readiness').classList.toggle('blocked', m.alerts.length > 0);
  $('connection').textContent = m.connected ? 'Communication active' : 'Signal interrompu';
  $('last-signal').textContent = 'Dernière réception simulée : ' + new Date(m.last_signal * 1000).toLocaleTimeString('fr-FR');
  $('event-log').replaceChildren();
  m.events.forEach(event => { const el = document.createElement('div'); el.className = 'event'; const t = document.createElement('time'); t.textContent = new Date(event.time * 1000).toLocaleTimeString('fr-FR'); const p = document.createElement('span'); p.textContent = event.text; el.append(t,p); $('event-log').append(el); });
  document.querySelectorAll('[data-scenario]').forEach(b => { const on = b.dataset.scenario === m.scenario; b.classList.toggle('selected', on); b.setAttribute('aria-pressed', on); });
}
function navigate(page) {
  if (!Object.hasOwn(labels, page)) page = 'overview';
  activePage = page;
  document.querySelectorAll('.page').forEach(el => el.classList.toggle('active', el.id === page));
  document.querySelectorAll('[data-page]').forEach(el => { const on = el.dataset.page === page; el.classList.toggle('active', on); if (on) el.setAttribute('aria-current', 'page'); else el.removeAttribute('aria-current'); });
  $('page-label').textContent = labels[page];
  history.replaceState(null, '', '#' + page);
  window.scrollTo(0, 0);
  schedulePoll();
}
function schedulePoll() {
  clearTimeout(pollTimer);
  if (activePage !== 'mission' || document.hidden) return;
  pollTimer = setTimeout(async () => {
    try { const s = await api('/api/state'); state.mission = s.mission; renderMission(s.mission); }
    catch (e) { fail(e); }
    schedulePoll();
  }, 5000);
}
document.querySelectorAll('[data-page]').forEach(b => b.addEventListener('click', () => navigate(b.dataset.page)));
document.querySelectorAll('[data-go]').forEach(b => b.addEventListener('click', () => navigate(b.dataset.go)));
document.querySelector('.brand').addEventListener('click', () => navigate('overview'));
document.addEventListener('visibilitychange', schedulePoll);
$('benchmark').addEventListener('click', async () => {
  $('error').hidden = true; $('benchmark').disabled = true; $('benchmark-status').textContent = 'Mesures en cours : mêmes entrées, ordre alterné, mémoire séparée…';
  try { state.benchmark = await api('/api/benchmark', {}); renderBenchmark(state.benchmark); $('benchmark-status').textContent = 'Mesures terminées et sauvegardées. Les résultats peuvent varier selon la machine.'; toast('Preuves recalculées sur cette machine.'); }
  catch (e) { fail(e); $('benchmark-status').textContent = 'Échec de la mesure. Aucun nouveau gain publié.'; }
  finally { $('benchmark').disabled = false; }
});
$('analyse').addEventListener('click', async () => {
  $('analyse').disabled = true; $('error').hidden = true;
  try {
    const audit = await api('/api/analyse', {});
    $('audit-title').textContent = `${audit.findings.length} motif(s) à examiner`;
    $('audit-summary').textContent = `${audit.stats.files_scanned} fichiers Python analysés · ${audit.stats.bytes_scanned} octets. Aucun code exécuté. L’absence de signalement ne prouve pas l’absence de gaspillage.`;
    $('audit-findings').replaceChildren();
    audit.findings.forEach(f => { const el = document.createElement('div'); el.className = 'finding'; el.textContent = `${f.rule} · ${f.path}:${f.line} — ${f.title}. Confiance : ${f.confidence}. ${f.advice}`; $('audit-findings').append(el); });
    toast('Analyse statique terminée.');
  } catch(e) { fail(e); } finally { $('analyse').disabled = false; }
});
document.querySelectorAll('[data-scenario]').forEach(b => b.addEventListener('click', async () => {
  try { clearTimeout(pollTimer); state.mission = await api('/api/mission', {scenario: b.dataset.scenario}); renderMission(state.mission); } catch(e) { fail(e); } finally { schedulePoll(); }
}));
$('checklist').addEventListener('change', async event => {
  const input = event.target;
  if (!input.matches('[data-check]')) return;
  input.disabled = true; clearTimeout(pollTimer);
  try { state.mission = await api('/api/mission', {check: Number(input.dataset.check), value: input.checked}); renderMission(state.mission); } catch(e) { fail(e); input.checked = !input.checked; input.disabled = false; } finally { schedulePoll(); }
});
$('copy-command').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText('/greenskill-analyser national_prototype diagnostic'); toast('Commande copiée.'); }
  catch { toast('Sélectionnez la commande affichée pour la copier.'); }
});
$('download').addEventListener('click', () => {
  if (!state?.benchmark) return toast('Lancez les mesures avant l’export.');
  const blob = new Blob([JSON.stringify(state.benchmark, null, 2)], {type: 'application/json'});
  const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = 'greenskill-mesures.json'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
});
async function init() {
  try {
    const [s, integration, skill] = await Promise.all([api('/api/state'), api('/api/integration'), api('/api/skill')]);
    state = s; renderBenchmark(s.benchmark); renderMission(s.mission); renderTests(s.tests);
    const replacements = await extractSources(integration);
    $('source-before').textContent = replacements.before; $('source-after').textContent = replacements.after;
    $('integration-diff').textContent = integration.diff;
    $('skill-source').textContent = skill.content;
    navigate(location.hash.slice(1) || 'overview');
  } catch(e) { fail(e); }
}
async function extractSources(integration) {
  // Display code from the recorded diff; never evaluate it.
  const lines = integration.diff.split('\n').filter(l => !l.startsWith('---') && !l.startsWith('+++') && !l.startsWith('@@'));
  return {before: lines.filter(l => !l.startsWith('+')).map(l => l.slice(1)).join('\n'), after: lines.filter(l => !l.startsWith('-')).map(l => l.slice(1)).join('\n')};
}
init();

// Fichiers personnalisés : analyse locale en mémoire, sans exécution.
let customFilename = 'mon-code.py';
let customBusy = false;
const codeInput = $('code-input');
const byteSize = text => new TextEncoder().encode(text).length;
function resetCustomResult() {
  $('custom-empty').hidden = false;
  $('custom-output').hidden = true;
  $('custom-status').textContent = 'En attente';
}
function updateEditor(reset = true) {
  const size = byteSize(codeInput.value);
  $('code-size').textContent = format(size / 1024) + ' / 64 Kio';
  $('code-lines').textContent = Array.from({length: Math.min(3000, codeInput.value.split('\n').length)}, (_, i) => i + 1).join('\n');
  $('analyse-code').disabled = customBusy || !codeInput.value.trim() || size > 65536;
  if (reset) resetCustomResult();
}
function selectAnalysisTab(name, focus = false) {
  document.querySelectorAll('[data-analysis-tab]').forEach(tab => {
    const selected = tab.dataset.analysisTab === name;
    tab.classList.toggle('selected', selected);
    tab.setAttribute('aria-selected', String(selected));
    tab.tabIndex = selected ? 0 : -1;
    if (selected && focus) tab.focus();
  });
  $('custom-panel').hidden = name !== 'custom';
  $('demo-panel').hidden = name !== 'demo';
}
document.querySelectorAll('[data-analysis-tab]').forEach(tab => {
  tab.addEventListener('click', () => selectAnalysisTab(tab.dataset.analysisTab));
  tab.addEventListener('keydown', event => {
    if (['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) {
      event.preventDefault();
      const name = event.key === 'Home' ? 'custom' : event.key === 'End' ? 'demo' : tab.dataset.analysisTab === 'custom' ? 'demo' : 'custom';
      selectAnalysisTab(name, true);
    }
  });
});
codeInput.addEventListener('input', () => updateEditor());
codeInput.addEventListener('scroll', () => { $('code-lines').scrollTop = codeInput.scrollTop; });
codeInput.addEventListener('keydown', event => {
  if ((event.ctrlKey || event.metaKey) && event.key === 'Enter' && !$('analyse-code').disabled) { event.preventDefault(); $('analyse-code').click(); }
  if (event.key === 'Tab' && !event.shiftKey) {
    event.preventDefault();
    codeInput.setRangeText('    ', codeInput.selectionStart, codeInput.selectionEnd, 'end');
    updateEditor();
  }
});
$('load-example').addEventListener('click', () => {
  customFilename = 'exemple-capteurs.py';
  $('code-filename').textContent = customFilename;
  codeInput.value = 'def mesures_par_equipement(equipements, mesures):\n    resultat = []\n    for equipement in equipements:\n        for mesure in mesures:\n            if mesure["id"] == equipement["id"]:\n                resultat.append(mesure)\n                break\n    return resultat\n';
  updateEditor(); codeInput.focus(); toast('Exemple pédagogique chargé. Lancez son analyse.');
});
$('import-code').addEventListener('click', () => $('code-file').click());
$('code-file').addEventListener('change', async event => {
  const file = event.target.files?.[0];
  if (!file) return;
  try {
    if (!file.name.toLowerCase().endsWith('.py')) throw new Error('Importez un fichier avec l’extension .py.');
    if (file.size > 65536) throw new Error('Ce fichier dépasse la limite de 64 Kio.');
    const text = await file.text();
    if (byteSize(text) > 65536) throw new Error('Le texte décodé dépasse 64 Kio.');
    customFilename = (file.name.slice(0, -3).replace(/[^a-z0-9_-]/gi, '_').slice(0, 80) || 'mon-code') + '.py';
    $('code-filename').textContent = customFilename;
    codeInput.value = text; updateEditor();
    $('error').hidden = true; toast('Fichier chargé dans l’éditeur, sans exécution.');
  } catch(e) { fail(e); }
  finally { event.target.value = ''; }
});
function renderCustom(result) {
  $('custom-empty').hidden = true;
  $('custom-output').hidden = false;
  $('custom-findings').replaceChildren();
  if (!result.valid) {
    $('custom-status').textContent = 'À corriger';
    $('custom-title').textContent = 'La syntaxe bloque l’analyse.';
    $('custom-summary').textContent = `Erreur de syntaxe Python${result.line ? ' à la ligne ' + result.line : ''}. Corrigez cette ligne et relancez l’analyse. Aucun code exécuté.`;
    return;
  }
  const count = result.findings.length;
  $('custom-status').textContent = count ? 'À examiner' : 'Analyse terminée';
  $('custom-title').textContent = count ? `${count} piste${count > 1 ? 's' : ''} à vérifier.` : 'Aucun motif reconnu.';
  $('custom-summary').textContent = `${result.filename} · ${result.lines} lignes · ${format(result.elapsed_ms)} ms d’analyse. Un signalement n’est pas un défaut confirmé. Aucun gain mesuré sur votre code.${result.coverage === 'partial_limit_reached' ? ' Limite de résultats atteinte : analyse partielle.' : ''}`;
  if (!count) {
    const empty = document.createElement('div'); empty.className = 'finding-empty';
    empty.textContent = 'Le scanner n’a reconnu aucun des six motifs couverts. Cela ne prouve pas que ce code est optimal. Une revue du projet peut approfondir ce diagnostic.';
    $('custom-findings').append(empty);
  }
  result.findings.forEach(f => {
    const card = document.createElement('article'); card.className = 'finding';
    const header = document.createElement('div'); header.className = 'finding-header';
    const id = document.createElement('span'); id.textContent = f.rule + ' · LIGNE ' + f.line;
    const resource = document.createElement('span'); resource.textContent = ({cpu:'Calcul',memory:'Mémoire',network:'Réseau',io:'Entrées/sorties','cpu-memory':'Calcul / mémoire'})[f.resource] || f.resource;
    header.append(id, resource);
    const title = document.createElement('h3'); title.textContent = f.title;
    const advice = document.createElement('p'); advice.textContent = f.advice;
    const details = document.createElement('details'); const summary = document.createElement('summary'); summary.textContent = 'Ce qu’il faut vérifier avant de corriger';
    const list = document.createElement('ol');
    f.required_checks.forEach(check => { const li = document.createElement('li'); li.textContent = check; list.append(li); });
    details.append(summary, list); card.append(header, title, advice, details); $('custom-findings').append(card);
  });
}
$('analyse-code').addEventListener('click', async () => {
  const source = codeInput.value;
  if (!source.trim() || byteSize(source) > 65536 || customBusy) return;
  customBusy = true; updateEditor(false);
  $('error').hidden = true; $('custom-results').setAttribute('aria-busy', 'true');
  $('custom-status').textContent = 'Analyse en cours…';
  try {
    const result = await api('/api/analyse-code', {source, filename: customFilename});
    if (codeInput.value !== source) { resetCustomResult(); toast('Le code a changé. Relancez l’analyse pour actualiser le diagnostic.'); }
    else { renderCustom(result); toast(result.valid ? 'Votre fichier a été analysé sans exécution.' : 'Vérifiez la syntaxe de votre fichier.'); }
  } catch(e) { fail(e); $('custom-status').textContent = 'Analyse impossible'; }
  finally { customBusy = false; updateEditor(false); $('custom-results').setAttribute('aria-busy', 'false'); }
});
$('copy-custom-command').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(`/greenskill-analyser ${customFilename} corriger`); toast('Commande copiée. Enregistrez ce fichier dans votre projet avant de l’utiliser.'); }
  catch { toast(`/greenskill-analyser ${customFilename} corriger`); }
});
updateEditor(false);
