"""Servidor Web Studio FastAPI para Cosmic-Generator V4.0 (Fase 1)."""
from __future__ import annotations

import json
import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT_DIR, "src")
WEB_DIR = os.path.join(ROOT_DIR, "web")
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from api.job_manager import JobManager
from api.schemas import AnalyzeRequest, LyricsPatchRequest, RenderRequest, RerollRequest, ScenePatchRequest, SnapshotRequest
from core.palette_engine import COMMERCIAL_PRESETS
from core.synesthetic_ai_brain import ALL_20_ENGINES
from pipeline.config_presets import ART_MODES, NEON_PROFILES, RENDER_TARGETS
from pipeline.studio_service import StudioProjectService

app = FastAPI(
    title="Cosmic Generator Web Studio API",
    version="4.0.0",
    description="Cabina de direccion audiovisual comercial conectada al motor fisico V3.8.3 Sync-Lock.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = StudioProjectService(workspace_root=os.path.join(ROOT_DIR, "STUDIO_PROJECTS"))
jobs = JobManager(max_concurrent_jobs=2)


@app.get("/api/health")
def api_health():
    return {
        "status": "ok",
        "version": "4.0.0-studio-phase1",
        "engine_core": "v3.8.3-sync-lock",
        "cpu_count": os.cpu_count() or 2,
        "recommended_workers": max(1, min(6, (os.cpu_count() or 4) - 1)),
    }


@app.get("/api/catalog")
def api_catalog():
    return {
        "engines": list(ALL_20_ENGINES),
        "engines_count": len(ALL_20_ENGINES),
        "presets": {
            "auto": {"display_name": "Auto Sinestesico (ADN del Audio)"},
            **{k: {"display_name": v["display_name"], "palette": v["palette"]} for k, v in COMMERCIAL_PRESETS.items()},
        },
        "art_modes": list(ART_MODES),
        "neon_profiles": list(NEON_PROFILES.keys()),
        "targets": list(RENDER_TARGETS),
        "cpu_count": os.cpu_count() or 2,
    }


@app.get("/api/projects")
def api_list_projects():
    return {"projects": service.list_projects()}


ALLOWED_AUDIO_EXTS = {".wav", ".flac", ".mp3", ".ogg", ".m4a"}
ALLOWED_LYRICS_EXTS = {".lrc", ".json", ".txt"}
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _validate_upload_ext(upload: UploadFile | None, allowed_exts: set[str], field_label: str) -> None:
    if upload is not None and upload.filename:
        ext = os.path.splitext(upload.filename)[1].lower()
        if ext not in allowed_exts:
            allowed_list = ", ".join(sorted(allowed_exts))
            raise HTTPException(
                status_code=400,
                detail=f"Extension invalida para {field_label}: '{ext or '(sin extension)'}'. Permitidas: {allowed_list}",
            )


@app.post("/api/projects")
async def api_create_project(
    title: str = Form("Mi Cancion"),
    artist: str = Form(""),
    lyrics_text: str = Form(""),
    audio_file: UploadFile | None = File(None),
    vocals_file: UploadFile | None = File(None),
    lyrics_file: UploadFile | None = File(None),
    cover_file: UploadFile | None = File(None),
):
    _validate_upload_ext(audio_file, ALLOWED_AUDIO_EXTS, "audio")
    _validate_upload_ext(vocals_file, ALLOWED_AUDIO_EXTS, "vocals")
    _validate_upload_ext(lyrics_file, ALLOWED_LYRICS_EXTS, "lyrics")
    _validate_upload_ext(cover_file, ALLOWED_IMAGE_EXTS, "cover")

    a_bytes = await audio_file.read() if audio_file is not None else None
    v_bytes = await vocals_file.read() if vocals_file is not None else None
    l_bytes = await lyrics_file.read() if lyrics_file is not None else None
    c_bytes = await cover_file.read() if cover_file is not None else None

    return service.create_project(
        title=title,
        artist=artist,
        audio_bytes=a_bytes,
        audio_filename=audio_file.filename if audio_file else None,
        vocals_bytes=v_bytes,
        vocals_filename=vocals_file.filename if vocals_file else None,
        lyrics_text=lyrics_text,
        lyrics_bytes=l_bytes,
        lyrics_filename=lyrics_file.filename if lyrics_file else None,
        cover_bytes=c_bytes,
        cover_filename=cover_file.filename if cover_file else None,
    )


@app.post("/api/projects/demo-chica-lunar")
def api_create_demo_project():
    cand_audio = os.path.join(ROOT_DIR, "master chica lunar nuevo.flac")
    cand_vocals = os.path.join(ROOT_DIR, "STEMS", "04_Voces.wav")
    cand_lrc = os.path.join(ROOT_DIR, "presets_json", "chica_lunar_v2_clean.json")
    cand_cover = os.path.join(ROOT_DIR, "assets", "chica_lunar", "01_chica_lunar_principal.png")
    return service.create_project(
        title="Chica Lunar (Demo Studio)",
        artist="Rebeldia Cosmica",
        existing_audio_path=cand_audio if os.path.exists(cand_audio) else None,
        existing_vocals_path=cand_vocals if os.path.exists(cand_vocals) else None,
        existing_lyrics_path=cand_lrc if os.path.exists(cand_lrc) else None,
        existing_cover_path=cand_cover if os.path.exists(cand_cover) else None,
    )


@app.get("/api/projects/{project_id}")
def api_get_project(project_id: str):
    try:
        return service.get_project(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")


@app.get("/api/projects/{project_id}/export-config")
def api_export_project_config(project_id: str):
    pdir = service.project_dir(project_id)
    meta_path = os.path.join(pdir, "project_meta.json")
    if not os.path.exists(meta_path):
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    with open(meta_path, "r", encoding="utf-8") as f:
        project_meta = json.load(f)

    plan_path = os.path.join(pdir, "director_plan.json")
    director_plan = None
    if os.path.exists(plan_path):
        with open(plan_path, "r", encoding="utf-8") as f:
            director_plan = json.load(f)

    payload = {
        "project_id": project_id,
        "project_meta": project_meta,
        "director_plan": director_plan,
    }
    body = json.dumps(payload, indent=2, ensure_ascii=False)
    filename = f"{project_id}_export_config.json"
    return Response(
        content=body,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/projects/{project_id}/analyze")
def api_analyze_project(project_id: str, req: AnalyzeRequest = AnalyzeRequest()):
    try:
        service.get_project(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    def _task(progress_cb):
        return service.analyze_project(
            project_id=project_id,
            seed=req.seed,
            force_realign=req.force_realign,
            language=req.language,
            use_ai_director=req.use_ai_director,
            progress_cb=progress_cb,
        )

    return jobs.submit(project_id, "analyze", _task)


@app.post("/api/projects/{project_id}/reroll")
def api_reroll_project(project_id: str, req: RerollRequest = RerollRequest()):
    try:
        return service.reroll_plan(project_id=project_id, seed=req.seed)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")


@app.patch("/api/projects/{project_id}/lyrics")
def api_patch_lyrics(project_id: str, req: LyricsPatchRequest):
    try:
        segs = [s.model_dump() for s in req.segments]
        return service.update_lyrics(project_id=project_id, segments=segs)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")


@app.post("/api/projects/{project_id}/render")
def api_render_project(project_id: str, req: RenderRequest):
    try:
        service.get_project(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    def _task(progress_cb):
        return service.render_project(
            project_id=project_id,
            target=req.target,
            art_mode=req.art_mode,
            neon=req.neon,
            preset=req.preset,
            enable_hybrids=req.enable_hybrids,
            lyrics_mode=req.lyrics_mode,
            no_lyrics=req.no_lyrics,
            seed=req.seed,
            workers=req.workers,
            start_sec=req.start_sec,
            duration=req.duration,
            watermark=req.watermark,
            outro_card=req.outro_card,
            progress_cb=progress_cb,
        )

    return jobs.submit(project_id, f"render:{req.target}", _task)


@app.get("/api/jobs/{job_id}")
def api_get_job(job_id: str):
    j = jobs.get_job(job_id)
    if j is None:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado")
    return j


@app.get("/api/jobs/{job_id}/events")
async def api_job_events(job_id: str):
    return StreamingResponse(
        jobs.stream_events(job_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )


@app.get("/api/projects/{project_id}/media/{kind}")
def api_serve_media(project_id: str, kind: str, filename: str | None = None):
    try:
        meta = service.get_project(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    if kind == "audio":
        fp = meta.get("audio_path") or ""
    elif kind == "vocals":
        fp = meta.get("resolved_vocals_wav") or meta.get("vocals_wav") or ""
    elif kind == "cover":
        fp = meta.get("cover_art_path") or ""
    elif kind == "render":
        if not filename:
            raise HTTPException(status_code=400, detail="Falta parametro filename")
        fp = os.path.join(meta.get("renders_dir", ""), os.path.basename(filename))
    else:
        raise HTTPException(status_code=400, detail=f"Tipo de media invalido: {kind}")

    if not fp or not os.path.exists(fp):
        raise HTTPException(status_code=404, detail="Archivo no disponible")
    return FileResponse(fp, filename=os.path.basename(fp))




@app.patch("/api/projects/{project_id}/scenes/{scene_idx}")
def api_patch_scene(project_id: str, scene_idx: int, req: ScenePatchRequest):
    try:
        return service.update_scene(
            project_id=project_id,
            scene_idx=scene_idx,
            engine=req.engine,
            overlay_engine=req.overlay_engine,
            color_act=req.color_act,
        )
    except (FileNotFoundError, IndexError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/api/projects/{project_id}/export-colab-notebook")
def api_export_colab_notebook(project_id: str, req: RenderRequest = RenderRequest()):
    try:
        meta = service.get_project(project_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")

    from pipeline.colab_bridge import build_colab_notebook_dict
    from pipeline.config_presets import slugify

    segs = []
    lrc_p = meta.get("active_lyrics_path") or meta.get("lyrics_path")
    if lrc_p and os.path.isfile(lrc_p):
        try:
            raw_l = json.load(open(lrc_p, "r", encoding="utf-8"))
            segs = raw_l.get("segments", raw_l) if isinstance(raw_l, dict) else (raw_l if isinstance(raw_l, list) else [])
        except Exception:
            segs = []

    nb = build_colab_notebook_dict(
        title=str(meta.get("title") or "Untitled"),
        artist=str(meta.get("artist") or "Rebeldia Cosmica"),
        preset=req.preset,
        target=req.target,
        art_mode=req.art_mode,
        neon=req.neon,
        outro_card=req.outro_card,
        use_ai_director=True,
        director_model="gemini-4-helium",
        whisper_model="large-v3-turbo",
        lyrics_segments=segs,
        audio_filename=os.path.basename(meta.get("audio_path") or ""),
        start_sec=req.start_sec,
        duration=req.duration,
        seed=req.seed if req.seed is not None else meta.get("seed"),
        enable_hybrids=req.enable_hybrids,
        no_lyrics=req.no_lyrics,
    )
    slug = slugify(meta.get("title") or project_id)
    body = json.dumps(nb, indent=2, ensure_ascii=False)
    return Response(
        content=body,
        media_type="application/x-ipynb+json",
        headers={"Content-Disposition": f'attachment; filename="{slug}_colab_gpu.ipynb"'},
    )


@app.post("/api/projects/{project_id}/scenes/{scene_idx}/snapshot")
def api_scene_snapshot(project_id: str, scene_idx: int, req: SnapshotRequest = SnapshotRequest()):
    try:
        png_path = service.render_scene_snapshot(
            project_id=project_id,
            scene_idx=scene_idx,
            art_mode=req.art_mode,
            neon=req.neon,
            preset=req.preset,
            enable_hybrids=req.enable_hybrids,
        )
        return FileResponse(png_path, media_type="image/png")
    except (FileNotFoundError, IndexError) as exc:
        raise HTTPException(status_code=404, detail=str(exc))


FONTS_DIR = os.path.join(ROOT_DIR, "assets", "fonts")
if os.path.isdir(FONTS_DIR):
    app.mount("/fonts", StaticFiles(directory=FONTS_DIR), name="local_fonts")

if os.path.isdir(WEB_DIR):
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="web_static")


@app.get("/")
def serve_index():
    idx = os.path.join(WEB_DIR, "index.html")
    if not os.path.exists(idx):
        raise HTTPException(status_code=404, detail="web/index.html no encontrado")
    return FileResponse(idx)
