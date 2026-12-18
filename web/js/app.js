import { StudioAPI } from './api.js';
import { SyncLockEditor } from './sync_editor.js';
import { renderDirectorTimeline } from './timeline_view.js';

const appState = {
  catalog: null,
  projects: [],
  current: null,
  busy: false,
  selectedRender: null,
  snapshotUrl: null,
};

const $ = (id) => document.getElementById(id);

function showToast(msg, type = 'info') {
  const container = $('toastContainer');
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  container.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function setProgress(visible, pct = 0, msg = '') {
  $('jobProgressBox').classList.toggle('hidden', !visible);
  $('jobProgressBar').style.width = `${Math.max(0, Math.min(100, pct))}%`;
  $('jobProgressPct').textContent = `${Math.round(pct)}%`;
  $('jobProgressMsg').textContent = msg;
}

const syncEditor = new SyncLockEditor({
  listEl: $('syncWordList'),
  inspectorEl: $('syncWordInspector'),
  audioEl: $('projectAudioPlayer'),
  onSave: async (segments) => {
    if (!appState.current) return;
    appState.current = await StudioAPI.patchLyrics(appState.current.id, segments);
    updateProjectUI();
  },
  onToast: showToast,
});

async function refreshProjectList() {
  const data = await StudioAPI.listProjects();
  appState.projects = data.projects || [];
  const sel = $('projectSelector');
  sel.innerHTML = '<option value="">— Seleccionar proyecto guardado —</option>';
  appState.projects.forEach((p) => {
    const opt = document.createElement('option');
    opt.value = p.id;
    opt.textContent = `${p.title} (${p.status})`;
    if (appState.current && appState.current.id === p.id) opt.selected = true;
    sel.appendChild(opt);
  });
}

function loadVideoInStage(url, label) {
  appState.selectedRender = url;
  $('stagePlaceholder').classList.add('hidden');
  $('stageSnapshotImg').classList.add('hidden');
  const vid = $('masterVideoPlayer');
  vid.classList.remove('hidden');
  vid.src = url;
  vid.load();
  $('badgeStageStatus').textContent = label;
  $('badgeStageStatus').className = 'badge badge-cyan';
}

function loadSnapshotInStage(blobUrl, label) {
  if (appState.snapshotUrl) URL.revokeObjectURL(appState.snapshotUrl);
  appState.snapshotUrl = blobUrl;
  $('stagePlaceholder').classList.add('hidden');
  $('masterVideoPlayer').classList.add('hidden');
  const img = $('stageSnapshotImg');
  img.src = blobUrl;
  img.classList.remove('hidden');
  $('badgeStageStatus').textContent = label;
  $('badgeStageStatus').className = 'badge badge-magenta';
}

function updateProjectUI() {
  const p = appState.current;
  const hasProj = Boolean(p);
  $('btnRunAnalyze').disabled = !hasProj || appState.busy;
  $('btnRerollSeed').disabled = !hasProj || !p?.director_plan || appState.busy;
  $('btnRenderPreview').disabled = !hasProj || appState.busy;
  $('btnRenderMaster').disabled = !hasProj || appState.busy;
  $('btnRenderPack').disabled = !hasProj || appState.busy;
  $('btnExportConfig').disabled = !hasProj || appState.busy;
  $('btnExportColab').disabled = !hasProj || appState.busy;

  if (!p) {
    $('activeProjectTitle').textContent = 'Ningun proyecto activo';
    $('activeProjectMeta').textContent = 'Subi tu cancion o pulsa "Demo Chica Lunar" para arrancar en 1 clic.';
    renderDirectorTimeline($('directorTimelineBox'), null);
    syncEditor.setSegments([]);
    return;
  }

  $('activeProjectTitle').textContent = p.title + (p.artist ? ` — ${p.artist}` : '');
  const vocTag = p.resolved_vocals_wav || p.vocals_wav ? 'Stem Vocal Limpio' : 'Auto Demucs';
  const alignBackend = p.align_report?.backend || p.align_report?.status || 'Pendiente';
  $('activeProjectMeta').textContent = `Seed #${p.seed} · ${p.bpm ? p.bpm + ' BPM' : 'Sin analizar'} · ${vocTag} · Sync: ${alignBackend}`;
  $('inputSeed').value = p.seed || '';

  const audioEl = $('projectAudioPlayer');
  if (p.audio_path) {
    const url = StudioAPI.mediaUrl(p.id, 'audio');
    if (audioEl.dataset.srcUrl !== url) {
      audioEl.src = url;
      audioEl.dataset.srcUrl = url;
    }
    $('audioPlayerWrap').classList.remove('hidden');
  } else {
    $('audioPlayerWrap').classList.add('hidden');
  }

  renderDirectorTimeline($('directorTimelineBox'), p.director_plan || null, {
    audioEl,
    engines: appState.catalog?.engines || [],
    onPatchScene: async (idx, patch) => {
      try {
        appState.current = await StudioAPI.patchScene(p.id, idx, patch);
        updateProjectUI();
        showToast(`Escena #${idx + 1} actualizada`, 'success');
      } catch (err) {
        showToast('Error editando escena: ' + err.message, 'error');
      }
    },
    onSnapshotScene: async (idx, sc) => {
      try {
        const blobUrl = await StudioAPI.renderSceneSnapshot(p.id, idx, {
          art_mode: $('selectArtMode').value,
          neon: $('selectNeon').value,
          preset: $('selectPreset').value,
          enable_hybrids: $('toggleHybrids').checked,
        });
        const hybStr = sc.overlay_engine ? ` + ${sc.overlay_engine}` : ' (Puro)';
        loadSnapshotInStage(blobUrl, `SNAPSHOT #${idx + 1} · ${sc.engine}${hybStr}`);
      } catch (err) {
        showToast('Error en snapshot: ' + err.message, 'error');
      }
    },
  });

  syncEditor.setSegments(p.lyrics_segments || []);

  const rList = $('rendersHistoryList');
  const renders = (p.renders || []).slice().reverse();
  if (!renders.length) {
    rList.innerHTML = '<div style="font-family:\'CGMono\',monospace;font-size:11px;color:var(--text-2);">Todavia no hay videos renderizados en este proyecto.</div>';
  } else {
    rList.innerHTML = '';
    renders.forEach((r, idx) => {
      const url = StudioAPI.mediaUrl(p.id, 'render', r.filename);
      const item = document.createElement('div');
      item.className = 'render-item';
      item.innerHTML = `
        <div style="min-width:0;">
          <div class="render-name">${r.target.toUpperCase()} · ${r.width}x${r.height}</div>
          <div class="render-meta">${r.filename} · ${r.elapsed_s}s (${r.render_fps} fps, ${r.workers}w)</div>
        </div>
        <div style="display:flex;gap:6px;flex-shrink:0;">
          <button class="btn btn-sm btn-play-vid">▶ Ver</button>
          <a href="${url}" download="${r.filename}" class="btn btn-sm btn-emerald">⬇ MP4</a>
        </div>`;
      item.querySelector('.btn-play-vid').onclick = () => loadVideoInStage(url, `${r.target.toUpperCase()} · ${r.width}x${r.height} · Seed #${r.seed}`);
      rList.appendChild(item);
      if (idx === 0 && !appState.selectedRender && !appState.snapshotUrl) {
        loadVideoInStage(url, `${r.target.toUpperCase()} · ${r.width}x${r.height} · Seed #${r.seed}`);
      }
    });
  }
}

async function runAnalyze(forceRealign = false) {
  if (!appState.current) return;
  appState.busy = true;
  updateProjectUI();
  setProgress(true, 4, 'Encolando analisis (Stems + Manifold PCA + CTC 20 ms + Cerebro)...');
  try {
    const seedVal = $('inputSeed').value ? parseInt($('inputSeed').value, 10) : null;
    const job = await StudioAPI.analyzeProject(appState.current.id, {
      seed: Number.isFinite(seedVal) ? seedVal : null,
      force_realign: forceRealign,
      language: $('selectLang').value || 'es',
    });
    await StudioAPI.subscribeJob(job.job_id, (snap) => setProgress(true, snap.progress, snap.message));
    appState.current = await StudioAPI.getProject(appState.current.id);
    await refreshProjectList();
    updateProjectUI();
    showToast('Analisis completado: letras Sync-Lock y 22 motores listos!', 'success');
  } catch (err) {
    showToast(`Error en analisis: ${err.message}`, 'error');
  } finally {
    appState.busy = false;
    updateProjectUI();
    setTimeout(() => setProgress(false), 1800);
  }
}

async function loadDemoAndAnalyze() {
  try {
    appState.busy = true;
    updateProjectUI();
    appState.current = await StudioAPI.createDemoChicaLunar();
    appState.selectedRender = null;
    await refreshProjectList();
    updateProjectUI();
    showToast('Demo Chica Lunar cargada — iniciando analisis automatico...', 'info');
    await runAnalyze(false);
  } catch (err) {
    showToast('Error cargando demo: ' + err.message, 'error');
  } finally {
    appState.busy = false;
    updateProjectUI();
  }
}

async function handleCreateProject(ev) {
  ev.preventDefault();
  const fd = new FormData($('createProjectForm'));
  try {
    appState.busy = true;
    updateProjectUI();
    showToast('Subiendo archivos y creando proyecto...', 'info');
    const meta = await StudioAPI.createProject(fd);
    appState.current = meta;
    appState.selectedRender = null;
    await refreshProjectList();
    updateProjectUI();
    showToast(`Proyecto "${meta.title}" creado. Analizando...`, 'success');
    await runAnalyze(false);
  } catch (err) {
    showToast(`Error creando proyecto: ${err.message}`, 'error');
  } finally {
    appState.busy = false;
    updateProjectUI();
  }
}

async function runReroll() {
  if (!appState.current) return;
  try {
    appState.busy = true;
    updateProjectUI();
    appState.current = await StudioAPI.rerollProject(appState.current.id, null);
    updateProjectUI();
    showToast(`Nueva direccion generada con Seed #${appState.current.seed}`, 'success');
  } catch (err) {
    showToast(`Error en re-roll: ${err.message}`, 'error');
  } finally {
    appState.busy = false;
    updateProjectUI();
  }
}

async function runRender(targetName) {
  if (!appState.current) return;
  appState.busy = true;
  updateProjectUI();
  const workers = parseInt($('inputWorkers').value || '2', 10);
  setProgress(true, 2, `Iniciando render ${targetName} con ${workers} workers paralelos...`);
  try {
    const seedVal = $('inputSeed').value ? parseInt($('inputSeed').value, 10) : null;
    const job = await StudioAPI.renderProject(appState.current.id, {
      target: targetName,
      art_mode: $('selectArtMode').value,
      neon: $('selectNeon').value,
      preset: $('selectPreset').value,
      enable_hybrids: $('toggleHybrids').checked,
      lyrics_mode: $('selectLyricsMode').value,
      no_lyrics: $('toggleNoLyrics').checked,
      outro_card: Boolean($('toggleOutroCard').checked),
      seed: Number.isFinite(seedVal) ? seedVal : null,
      workers,
      watermark: targetName === 'preview' ? 'PREVIEW - COSMIC GENERATOR V4' : '',
    });
    const done = await StudioAPI.subscribeJob(job.job_id, (snap) => setProgress(true, snap.progress, snap.message));
    appState.current = await StudioAPI.getProject(appState.current.id);
    appState.selectedRender = null;
    await refreshProjectList();
    updateProjectUI();
    const first = done?.result?.renders?.[0];
    if (first) {
      loadVideoInStage(
        StudioAPI.mediaUrl(appState.current.id, 'render', first.filename),
        `${first.target.toUpperCase()} · ${first.width}x${first.height} · ${first.elapsed_s}s`
      );
    }
    showToast(`Render ${targetName} terminado con exito!`, 'success');
  } catch (err) {
    showToast(`Error en render: ${err.message}`, 'error');
  } finally {
    appState.busy = false;
    updateProjectUI();
    setTimeout(() => setProgress(false), 2200);
  }
}

async function exportColabNotebook() {
  if (!appState.current) return;
  try {
    const seedVal = $('inputSeed').value.trim();
    const opts = {
      target: 'reel_9x16',
      art_mode: $('selectArtMode').value,
      neon: $('selectNeon').value,
      preset: $('selectPreset').value,
      enable_hybrids: $('toggleHybrids').checked,
      lyrics_mode: $('selectLyricsMode').value,
      no_lyrics: $('toggleNoLyrics').checked,
      outro_card: $('toggleOutroCard').checked,
      seed: seedVal ? parseInt(seedVal, 10) : null,
      workers: parseInt($('inputWorkers').value, 10) || 4,
    };
    const blob = await StudioAPI.exportColabNotebook(appState.current.id, opts);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${appState.current.id}_colab_gpu.ipynb`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast('Cuaderno Colab GPU (.ipynb) generado con tus parametros!', 'success');
  } catch (err) {
    showToast(`Error generando cuaderno Colab: ${err.message}`, 'error');
  }
}

async function exportProjectConfig() {
  if (!appState.current) return;
  try {
    const blob = await StudioAPI.exportConfig(appState.current.id);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${appState.current.id}_config.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast('Config JSON exportada con exito', 'success');
  } catch (err) {
    showToast(`Error exportando config: ${err.message}`, 'error');
  }
}

function initPlansModal() {
  const modal = $('plansModal');
  const openBtn = $('btnOpenPlans');
  const closeBtn = $('btnClosePlans');
  const closeModal = () => modal.classList.add('hidden');
  openBtn.onclick = () => modal.classList.remove('hidden');
  closeBtn.onclick = closeModal;
  modal.addEventListener('click', (e) => {
    if (e.target === modal) closeModal();
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !modal.classList.contains('hidden')) {
      closeModal();
    }
  });
}

function initFileDropTiles() {
  const map = [
    ['fileAudio', 'lblFileAudio', 'Arrastra o elegi .flac / .wav / .mp3'],
    ['fileVocals', 'lblFileVocals', 'Opcional — Ej. 04_Voces.wav (Oro CTC)'],
    ['fileLyrics', 'lblFileLyrics', 'Opcional — .lrc / .json / .txt'],
    ['fileCover', 'lblFileCover', 'Opcional — extrae paleta automatica'],
  ];
  map.forEach(([inpId, lblId, defTxt]) => {
    const inp = $(inpId);
    const lbl = $(lblId);
    if (!inp || !lbl) return;
    inp.onchange = () => {
      lbl.textContent = inp.files?.[0]?.name || defTxt;
    };
  });
}

function initTabs() {
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      document.querySelectorAll('.tab-pane').forEach((p) => p.classList.add('hidden'));
      $(btn.dataset.tab).classList.remove('hidden');
    };
  });
}

async function boot() {
  initTabs();
  initFileDropTiles();
  initPlansModal();

  try {
    const [h, cat] = await Promise.all([StudioAPI.health(), StudioAPI.catalog()]);
    appState.catalog = cat;
    $('statusText').textContent = `ONLINE · V4.0.1 (${cat.engines_count} MOTORES · ${h.cpu_count} CPUs)`;
    $('inputWorkers').max = String(Math.max(1, h.cpu_count));
    $('inputWorkers').value = String(h.recommended_workers || 2);
    $('lblWorkers').textContent = `${$('inputWorkers').value} workers`;

    const pSel = $('selectPreset');
    pSel.innerHTML = '';
    Object.entries(cat.presets).forEach(([k, v]) => {
      const o = document.createElement('option');
      o.value = k;
      o.textContent = v.display_name || k;
      pSel.appendChild(o);
    });

    await refreshProjectList();
    if (appState.projects.length > 0) {
      appState.current = await StudioAPI.getProject(appState.projects[0].id);
      updateProjectUI();
    }
  } catch (err) {
    $('badgeServer').classList.add('offline');
    $('statusText').textContent = 'DESCONECTADO';
    showToast('No se pudo conectar al backend FastAPI: ' + err.message, 'error');
  }

  $('createProjectForm').onsubmit = handleCreateProject;
  $('btnLoadDemo').onclick = loadDemoAndAnalyze;
  $('btnStageDemo').onclick = loadDemoAndAnalyze;
  $('projectSelector').onchange = async (e) => {
    if (!e.target.value) return;
    appState.current = await StudioAPI.getProject(e.target.value);
    appState.selectedRender = null;
    appState.snapshotUrl = null;
    updateProjectUI();
  };
  $('btnRunAnalyze').onclick = () => runAnalyze(true);
  $('btnRerollSeed').onclick = runReroll;
  $('btnRenderPreview').onclick = () => runRender('preview');
  $('btnRenderMaster').onclick = () => runRender('master_16x9');
  $('btnRenderPack').onclick = () => runRender('all');
  $('btnExportConfig').onclick = exportProjectConfig;
  $('btnExportColab').onclick = exportColabNotebook;
  $('inputWorkers').oninput = (e) => { $('lblWorkers').textContent = `${e.target.value} workers`; };
}

window.addEventListener('DOMContentLoaded', boot);
