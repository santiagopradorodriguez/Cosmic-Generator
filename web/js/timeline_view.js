const OVERLAY_OPTIONS = [
  '', 'CONSTELLATION_WEB', 'CURL_SPIRITS', 'QUANTUM_ORBITALS',
  'CHLADNI_CYMATICS', 'SYNAPTIC_ORIGAMI', 'PRISMATIC_CRYSTAL_CAUSTICS',
];

export function renderDirectorTimeline(containerEl, plan, { audioEl = null, engines = [], onPatchScene = null, onSnapshotScene = null } = {}) {
  if (!containerEl) return;
  if (!plan || !Array.isArray(plan.timeline) || !plan.timeline.length) {
    containerEl.innerHTML = `<div class="subcard" style="text-align:center;color:var(--text-2);font-family:'CGMono',monospace;font-size:11.5px;">Ejecuta <strong>Analizar Proyecto</strong> o carga la Demo para ver las 22 escenas sinestesicas.</div>`;
    return;
  }

  const aud = plan.audit || {};
  const nHyb = plan.timeline.filter(s => s.overlay_engine).length;
  const nPure = plan.timeline.length - nHyb;

  const kpis = document.createElement('div');
  kpis.className = 'kpi-grid';
  kpis.innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">BPM / Compases</div>
      <div class="kpi-value cyan">${plan.bpm || '—'} BPM · ${plan.bar_count || '—'}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Escenas / Semilla</div>
      <div class="kpi-value">${plan.timeline.length} · #${plan.seed || 'auto'}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Puro vs Multi-Stem</div>
      <div class="kpi-value magenta">${nPure} Puro / ${nHyb} Hibrido</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Auditoria Beat-Lock</div>
      <div class="kpi-value emerald">${aud.passed ? 'PASSED' : 'CHECK'} (${aud.beat_lock_mean_err_ms ?? 0}ms)</div>
    </div>
  `;

  const list = document.createElement('div');
  list.className = 'timeline-list';
  const engPool = engines.length ? engines : [...new Set(plan.timeline.map(s => s.engine))];

  plan.timeline.forEach((sc, idx) => {
    const row = document.createElement('div');
    const act = sc.color_act || 'act_2_eruption';
    row.className = `scene-row ${act}`;

    const engOpts = engPool.map(e => `<option value="${e}" ${e === sc.engine ? 'selected' : ''}>${e}</option>`).join('');
    const ovVal = sc.overlay_engine || '';
    const ovOpts = OVERLAY_OPTIONS.map(o => `<option value="${o || 'NONE'}" ${o === ovVal ? 'selected' : ''}>${o ? '+ ' + o : 'Plano Puro'}</option>`).join('');

    row.innerHTML = `
      <div class="scene-left">
        <span class="scene-time" title="Saltar audio a esta escena">${Number(sc.start).toFixed(1)}s–${Number(sc.end).toFixed(1)}s</span>
        <span class="scene-role">${sc.section_role || 'verse'}</span>
        <select class="scene-select sel-base" title="Motor Base (Drums+Bass)">${engOpts}</select>
        <select class="scene-select ov sel-ov" title="Capa Hibrida (Vocals+Other)">${ovOpts}</select>
      </div>
      <div class="scene-right">
        <span class="badge">${act.replace('act_', 'A').replace(/_.*$/, '')}</span>
        <button class="btn btn-sm btn-snap" title="Previsualizar 1 fotograma real en <1s">📸 Frame</button>
      </div>
    `;

    row.querySelector('.scene-time').onclick = () => {
      if (audioEl && audioEl.src) {
        audioEl.currentTime = Number(sc.start);
        audioEl.play().catch(() => {});
      }
    };

    const selBase = row.querySelector('.sel-base');
    const selOv = row.querySelector('.sel-ov');
    selBase.onchange = () => { if (onPatchScene) onPatchScene(idx, { engine: selBase.value }); };
    selOv.onchange = () => { if (onPatchScene) onPatchScene(idx, { overlay_engine: selOv.value }); };

    const btnSnap = row.querySelector('.btn-snap');
    btnSnap.onclick = async () => {
      if (!onSnapshotScene) return;
      btnSnap.disabled = true;
      btnSnap.textContent = '⏳...';
      try {
        await onSnapshotScene(idx, sc);
      } finally {
        btnSnap.disabled = false;
        btnSnap.textContent = '📸 Frame';
      }
    };

    list.appendChild(row);
  });

  containerEl.innerHTML = '';
  containerEl.appendChild(kpis);
  containerEl.appendChild(list);
}
