export class SyncLockEditor {
  constructor({ listEl, inspectorEl, audioEl, onSave, onToast }) {
    this.listEl = listEl;
    this.inspectorEl = inspectorEl;
    this.audioEl = audioEl;
    this.onSave = onSave;
    this.onToast = onToast;
    this.segments = [];
    this.selected = null;
    this.dirty = false;
    if (this.audioEl) {
      this.audioEl.addEventListener('timeupdate', () => this.highlightAt(this.audioEl.currentTime));
    }
    this._bindKeyboardShortcuts();
  }

  _bindKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
      if (!this.selected) return;
      const active = document.activeElement;
      const tag = active?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || active?.isContentEditable) {
        return;
      }

      if (e.code === 'Space' || e.key === ' ') {
        if (this.audioEl && this.audioEl.src) {
          e.preventDefault();
          if (this.audioEl.paused) {
            this.audioEl.play().catch(() => {});
          } else {
            this.audioEl.pause();
          }
        }
        return;
      }

      if (e.code === 'ArrowLeft' || e.key === 'ArrowLeft') {
        e.preventDefault();
        this.nudgeSelected(-0.02);
        return;
      }

      if (e.code === 'ArrowRight' || e.key === 'ArrowRight') {
        e.preventDefault();
        this.nudgeSelected(0.02);
        return;
      }

      if ((e.ctrlKey || e.metaKey) && (e.code === 'KeyS' || e.key.toLowerCase() === 's')) {
        e.preventDefault();
        this.save();
      }
    });
  }

  nudgeSelected(deltaSec) {
    if (!this.selected) return;
    const { segIdx, wordIdx } = this.selected;
    const seg = this.segments[segIdx];
    const w = seg?.words?.[wordIdx];
    if (!w) return;
    w.start = Math.max(0, Number((Number(w.start) + deltaSec).toFixed(4)));
    w.end = Math.max(w.start + 0.06, Number((Number(w.end) + deltaSec).toFixed(4)));
    seg.start = seg.words[0].start;
    seg.end = Math.max(seg.end, seg.words[seg.words.length - 1].end + 0.25);
    this.dirty = true;
    this.render();
    this.renderInspector();
  }

  setSegments(segments) {
    this.segments = JSON.parse(JSON.stringify(segments || []));
    this.selected = null;
    this.dirty = false;
    this.render();
    this.renderInspector();
  }

  render() {
    if (!this.listEl) return;
    if (!this.segments.length) {
      this.listEl.innerHTML = `<div class="subcard" style="text-align:center;color:var(--text-2);font-family:'CGMono',monospace;font-size:11.5px;">Sin letras alineadas todavia. Carga un proyecto o pulsa <strong>Demo Chica Lunar</strong>.</div>`;
      return;
    }
    this.listEl.innerHTML = '';
    this.segments.forEach((seg, si) => {
      const card = document.createElement('div');
      card.className = 'phrase-card';

      const head = document.createElement('div');
      head.className = 'phrase-head';
      head.innerHTML = `
        <span style="color:var(--cyan);font-weight:700;">#${String(si + 1).padStart(2, '0')} · ${Number(seg.start).toFixed(2)}s — ${Number(seg.end).toFixed(2)}s</span>
        <button class="btn btn-sm play-seg-btn">▶ Escuchar</button>
      `;
      head.querySelector('.play-seg-btn').onclick = () => {
        if (this.audioEl && this.audioEl.src) {
          this.audioEl.currentTime = Math.max(0, Number(seg.start) - 0.15);
          this.audioEl.play().catch(() => {});
        }
      };

      const wrap = document.createElement('div');
      wrap.className = 'word-wrap';
      (seg.words || []).forEach((w, wi) => {
        const chip = document.createElement('button');
        const isSel = this.selected && this.selected.segIdx === si && this.selected.wordIdx === wi;
        chip.className = `word-chip ${isSel ? 'selected' : ''}`;
        chip.dataset.si = si;
        chip.dataset.wi = wi;
        chip.innerHTML = `<div class="word-chip-txt">${this._esc(w.text)}</div><div class="word-chip-ts">${Number(w.start).toFixed(2)}s</div>`;
        chip.onclick = () => {
          this.selected = { segIdx: si, wordIdx: wi };
          if (this.audioEl && this.audioEl.src) {
            this.audioEl.currentTime = Math.max(0, Number(w.start) - 0.08);
          }
          this.render();
          this.renderInspector();
        };
        wrap.appendChild(chip);
      });

      card.appendChild(head);
      card.appendChild(wrap);
      this.listEl.appendChild(card);
    });
  }

  renderInspector() {
    if (!this.inspectorEl) return;
    if (!this.selected) {
      this.inspectorEl.innerHTML = `
        <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;font-family:'CGMono',monospace;font-size:11px;color:var(--text-1);">
          <span>Haz clic en cualquier palabra para corregir ortografia o mover +-20 ms.</span>
          ${this.dirty ? '<button id="btnSaveQuick" class="btn btn-sm btn-emerald">💾 Guardar</button>' : ''}
        </div>`;
      const q = this.inspectorEl.querySelector('#btnSaveQuick');
      if (q) q.onclick = () => this.save();
      return;
    }

    const { segIdx, wordIdx } = this.selected;
    const seg = this.segments[segIdx];
    const w = seg.words[wordIdx];

    this.inspectorEl.innerHTML = `
      <div class="stack-sm">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <input id="inpWordText" class="input" style="flex:1;min-width:120px;font-weight:700;" type="text" value="${this._esc(w.text)}" />
          <span class="badge badge-cyan">${Number(w.start).toFixed(3)}s → ${Number(w.end).toFixed(3)}s</span>
        </div>
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <button id="btnM50" class="btn btn-sm">-50ms</button>
          <button id="btnM20" class="btn btn-sm">-20ms</button>
          <button id="btnP20" class="btn btn-sm">+20ms</button>
          <button id="btnP50" class="btn btn-sm">+50ms</button>
          <button id="btnStamp" class="btn btn-sm btn-outline-magenta">⏱ Estampar</button>
          <button id="btnSaveLrc" class="btn btn-sm btn-emerald" style="margin-left:auto;">💾 Guardar</button>
        </div>
      </div>`;

    const inp = this.inspectorEl.querySelector('#inpWordText');
    inp.oninput = () => {
      w.text = inp.value;
      seg.text = seg.words.map(x => x.text).join(' ');
      this.dirty = true;
      this.render();
    };
    const nudge = (d) => this.nudgeSelected(d);
    this.inspectorEl.querySelector('#btnM50').onclick = () => nudge(-0.05);
    this.inspectorEl.querySelector('#btnM20').onclick = () => nudge(-0.02);
    this.inspectorEl.querySelector('#btnP20').onclick = () => nudge(0.02);
    this.inspectorEl.querySelector('#btnP50').onclick = () => nudge(0.05);
    this.inspectorEl.querySelector('#btnStamp').onclick = () => {
      if (!this.audioEl) return;
      const nowT = Number(this.audioEl.currentTime.toFixed(4));
      const dur = Math.max(0.12, Number(w.end) - Number(w.start));
      w.start = nowT;
      w.end = Number((nowT + dur).toFixed(4));
      seg.start = seg.words[0].start;
      this.dirty = true;
      this.render();
      this.renderInspector();
    };
    this.inspectorEl.querySelector('#btnSaveLrc').onclick = () => this.save();
  }

  highlightAt(tSec) {
    if (!this.listEl || !this.segments.length) return;
    this.listEl.querySelectorAll('.word-chip').forEach((el) => {
      const w = this.segments[Number(el.dataset.si)]?.words?.[Number(el.dataset.wi)];
      if (!w) return;
      el.classList.toggle('playing', tSec >= Number(w.start) && tSec <= Number(w.end) + 0.05);
    });
  }

  async save() {
    if (!this.onSave) return;
    await this.onSave(this.segments);
    this.dirty = false;
    this.renderInspector();
    if (this.onToast) this.onToast('Sync-Lock guardado en disco', 'success');
  }

  _esc(s) {
    return String(s || '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
}
