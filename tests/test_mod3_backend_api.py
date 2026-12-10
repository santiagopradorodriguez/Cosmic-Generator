#!/usr/bin/env python3
"""Verificacion automatizada del MODULO 3 (Pipeline Desacoplado, Render Paralelo & FastAPI Backend)."""
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))

from api.job_manager import JobManager
from api.schemas import AnalyzeRequest, RenderRequest, ScenePatchRequest, SnapshotRequest
from api.server import app, service as api_service
from fastapi.testclient import TestClient
import numpy as np
from pipeline.chunk_renderer import plan_scene_aligned_chunks
from pipeline.frame_engine import draw_outro_card_overlay
from pipeline.studio_service import StudioProjectService

# 1. Pydantic schemas
assert RenderRequest(target="preview", workers=4).workers == 4
assert RenderRequest().outro_card is False
assert RenderRequest(outro_card=True).outro_card is True
assert ScenePatchRequest(engine="KS", overlay_engine="NONE").engine == "KS"
assert SnapshotRequest(art_mode="analog_cel").art_mode == "analog_cel"

# 2. StudioProjectService full workflow (create -> analyze -> reroll -> scene patch -> snapshot)
ws = "/tmp/test_mod3_ws"
if os.path.exists(ws):
    shutil.rmtree(ws)
svc = StudioProjectService(workspace_root=ws)
lrc_cand = os.path.join(ROOT, "presets_json", "chica_lunar_v2_clean.json")
proj = svc.create_project(
    title="Mod3 Test",
    artist="Rebeldia Cosmica",
    existing_lyrics_path=lrc_cand if os.path.exists(lrc_cand) else None,
)
pid = proj["id"]
an = svc.analyze_project(pid, seed=55555)
assert an["status"] == "analyzed" and len(an["director_plan"]["timeline"]) >= 4

rr = svc.reroll_plan(pid, seed=77777)
assert rr["seed"] == 77777

upd = svc.update_scene(pid, 0, engine="LIGHT_GATE_TUNNEL", overlay_engine="NONE")
assert upd["director_plan"]["timeline"][0]["engine"] == "LIGHT_GATE_TUNNEL"

snap_p = svc.render_scene_snapshot(pid, 0, art_mode="cinema_hdr", neon="high")
assert os.path.exists(snap_p) and os.path.getsize(snap_p) > 5000

# 3. Scene-aligned chunks sum strictly to requested frame count
chunks = plan_scene_aligned_chunks(0, 672, 24, rr["director_plan"]["timeline"], 4)
assert sum(c[1] for c in chunks) == 672

# 4. JobManager async execution check
jm = JobManager(max_concurrent_jobs=1)
j = jm.submit(pid, "ping", lambda cb: (cb(50, "half"), {"ok": True})[1])
t0 = time.time()
while jm.get_job(j["job_id"])["status"] not in ("completed", "failed"):
    assert time.time() - t0 < 10.0
    time.sleep(0.05)
assert jm.get_job(j["job_id"])["status"] == "completed"

shutil.rmtree(ws, ignore_errors=True)

# 5. Outro card helper check
blank = np.zeros((360, 640, 3), dtype=np.uint8)
assert np.array_equal(draw_outro_card_overlay(blank, "Mi Tema", "Artista", alpha=0.0), blank)
outro_fr = draw_outro_card_overlay(blank, "Mi Tema", "Artista", alpha=1.0)
assert outro_fr.shape == blank.shape and outro_fr.dtype == np.uint8 and int(outro_fr.sum()) > 0

# 6. FastAPI endpoints: upload validation (400) & export-config
api_ws = "/tmp/test_mod3_api_ws"
if os.path.exists(api_ws):
    shutil.rmtree(api_ws)
orig_ws = api_service.root
api_service.root = api_ws
os.makedirs(api_ws, exist_ok=True)
try:
    client = TestClient(app)

    r_bad_aud = client.post(
        "/api/projects",
        data={"title": "Bad Audio"},
        files={"audio_file": ("track.exe", b"123", "application/octet-stream")},
    )
    assert r_bad_aud.status_code == 400 and "audio" in r_bad_aud.json()["detail"].lower()

    r_bad_lrc = client.post(
        "/api/projects",
        data={"title": "Bad Lyrics"},
        files={"lyrics_file": ("lyrics.pdf", b"123", "application/pdf")},
    )
    assert r_bad_lrc.status_code == 400 and "lyrics" in r_bad_lrc.json()["detail"].lower()

    r_bad_img = client.post(
        "/api/projects",
        data={"title": "Bad Cover"},
        files={"cover_file": ("cover.bmp", b"123", "image/bmp")},
    )
    assert r_bad_img.status_code == 400 and "cover" in r_bad_img.json()["detail"].lower()

    r_ok = client.post(
        "/api/projects",
        data={"title": "Valid Export Test", "artist": "Cosmic"},
        files={"lyrics_file": ("song.lrc", b"[00:01.00]Hola\n", "text/plain")},
    )
    assert r_ok.status_code == 200
    api_pid = r_ok.json()["id"]
    api_service.analyze_project(api_pid, seed=12345)

    r_exp = client.get(f"/api/projects/{api_pid}/export-config")
    assert r_exp.status_code == 200
    assert "attachment" in r_exp.headers.get("content-disposition", "").lower()
    exp_json = r_exp.json()
    assert exp_json["project_id"] == api_pid
    assert isinstance(exp_json["project_meta"], dict)
    assert isinstance(exp_json["director_plan"], dict)

    assert client.get("/api/projects/no-existe-999/export-config").status_code == 404
finally:
    api_service.root = orig_ws
    shutil.rmtree(api_ws, ignore_errors=True)

# 7. CLI backward compatibility check
r_cli = subprocess.run(
    [sys.executable, os.path.join(ROOT, "cosmic_v3.py"), os.path.join(ROOT, "projects/chica_lunar_v3_auto.json"), "--audit-only"],
    cwd=ROOT, capture_output=True, text=True,
)
assert r_cli.returncode == 0, r_cli.stderr
shutil.rmtree(os.path.join(ROOT, "RENDERS"), ignore_errors=True)

print("[PASS] MODULO 3 (Pipeline, Render Paralelo, FastAPI & CLI) — 100% VERIFICADO!")
