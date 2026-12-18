export const StudioAPI = {
  async health() {
    const res = await fetch('/api/health');
    if (!res.ok) throw new Error('Backend no disponible');
    return res.json();
  },
  async catalog() {
    const res = await fetch('/api/catalog');
    if (!res.ok) throw new Error('Error cargando catalogo');
    return res.json();
  },
  async listProjects() {
    const res = await fetch('/api/projects');
    if (!res.ok) throw new Error('Error listando proyectos');
    return res.json();
  },
  async createProject(formData) {
    const res = await fetch('/api/projects', { method: 'POST', body: formData });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async createDemoChicaLunar() {
    const res = await fetch('/api/projects/demo-chica-lunar', { method: 'POST' });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async getProject(projectId) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}`);
    if (!res.ok) throw new Error('Proyecto no encontrado');
    return res.json();
  },
  async analyzeProject(projectId, opts = {}) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(opts),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async rerollProject(projectId, seed = null) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/reroll`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ seed }),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async patchScene(projectId, sceneIdx, payload) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/scenes/${sceneIdx}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async renderSceneSnapshot(projectId, sceneIdx, opts = {}) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/scenes/${sceneIdx}/snapshot`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(opts),
    });
    if (!res.ok) throw new Error(await res.text());
    const blob = await res.blob();
    return URL.createObjectURL(blob);
  },
  async patchLyrics(projectId, segments) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/lyrics`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ segments }),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async renderProject(projectId, opts) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/render`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(opts),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
  },
  async exportConfig(projectId) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/export-config`);
    if (!res.ok) throw new Error(await res.text());
    return res.blob();
  },
  async exportColabNotebook(projectId, opts = {}) {
    const res = await fetch(`/api/projects/${encodeURIComponent(projectId)}/export-colab-notebook`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(opts),
    });
    if (!res.ok) throw new Error(await res.text());
    return res.blob();
  },
  mediaUrl(projectId, kind, filename = null) {
    const base = `/api/projects/${encodeURIComponent(projectId)}/media/${encodeURIComponent(kind)}`;
    return filename ? `${base}?filename=${encodeURIComponent(filename)}` : base;
  },
  subscribeJob(jobId, onUpdate) {
    return new Promise((resolve, reject) => {
      const es = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/events`);
      es.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data);
          if (onUpdate) onUpdate(data);
          if (data.status === 'completed') {
            es.close();
            resolve(data);
          } else if (data.status === 'failed' || data.error === 'job_not_found') {
            es.close();
            reject(new Error(data.error || data.message || 'Fallo el proceso'));
          }
        } catch (_) {}
      };
      es.onerror = () => {
        es.close();
        reject(new Error('Se perdio la conexion SSE con el servidor'));
      };
    });
  },
};
