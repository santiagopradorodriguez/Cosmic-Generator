"""Servicio Modular de Proyectos para Cosmic-Generator V4.0 Web Studio."""
from __future__ import annotations

import json
import os
import random
import shutil
import time
import uuid
from typing import Callable

from audio.lyric_synesthetic_brain import LyricSynestheticBrain
from audio.lyrics_v2 import validate_and_load_lyrics
from audio.word_aligner_v35 import ensure_precision_word_timestamps, repair_ctc_segments_cohesion
from core.neural_manifold import enrich_audio_data_with_ml
from core.synesthetic_ai_brain import ALL_20_ENGINES, compose_v3_synesthetic_plan
from pipeline.chunk_renderer import render_target_modular
from pipeline.config_presets import (
    build_default_project_cfg,
    discover_best_vocals_wav,
    resolve_palette_and_postfx,
    slugify,
)
from render.stable.render_v3_cinema import _synth_audio_data


class StudioProjectService:
    def __init__(self, workspace_root: str = "STUDIO_PROJECTS"):
        self.root = os.path.abspath(workspace_root)
        os.makedirs(self.root, exist_ok=True)
        self._audio_mem_cache: dict[str, dict] = {}

    def project_dir(self, project_id: str) -> str:
        safe_id = "".join(c for c in str(project_id) if c.isalnum() or c in ("_", "-"))
        return os.path.join(self.root, safe_id)

    def _meta_path(self, project_id: str) -> str:
        return os.path.join(self.project_dir(project_id), "project_meta.json")

    def _save_meta(self, meta: dict) -> dict:
        meta["updated_at"] = round(time.time(), 2)
        pdir = self.project_dir(meta["id"])
        os.makedirs(pdir, exist_ok=True)
        with open(self._meta_path(meta["id"]), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
        return meta

    def list_projects(self) -> list[dict]:
        items = []
        if not os.path.isdir(self.root):
            return items
        for name in sorted(os.listdir(self.root)):
            mp = os.path.join(self.root, name, "project_meta.json")
            if os.path.isfile(mp):
                try:
                    with open(mp, "r", encoding="utf-8") as f:
                        items.append(json.load(f))
                except Exception:
                    continue
        items.sort(key=lambda x: float(x.get("updated_at", 0.0)), reverse=True)
        return items

    def get_project(self, project_id: str) -> dict:
        mp = self._meta_path(project_id)
        if not os.path.exists(mp):
            raise FileNotFoundError(f"Proyecto no encontrado: {project_id}")
        with open(mp, "r", encoding="utf-8") as f:
            meta = json.load(f)

        pdir = self.project_dir(project_id)
        plan_p = os.path.join(pdir, "director_plan.json")
        if os.path.exists(plan_p):
            with open(plan_p, "r", encoding="utf-8") as f:
                meta["director_plan"] = json.load(f)
        lrc_p = meta.get("active_lyrics_path") or meta.get("lyrics_path")
        if lrc_p and os.path.exists(lrc_p):
            segs, warns = validate_and_load_lyrics(lrc_p)
            meta["lyrics_segments"] = segs
            meta["lyrics_warnings"] = warns
        return meta

    def create_project(
        self,
        title: str,
        artist: str = "",
        audio_bytes: bytes | None = None,
        audio_filename: str | None = None,
        vocals_bytes: bytes | None = None,
        vocals_filename: str | None = None,
        lyrics_text: str | None = None,
        lyrics_bytes: bytes | None = None,
        lyrics_filename: str | None = None,
        cover_bytes: bytes | None = None,
        cover_filename: str | None = None,
        existing_audio_path: str | None = None,
        existing_vocals_path: str | None = None,
        existing_lyrics_path: str | None = None,
        existing_cover_path: str | None = None,
    ) -> dict:
        slug = slugify(title, "track")[:24]
        pid = f"{slug}_{uuid.uuid4().hex[:8]}"
        pdir = self.project_dir(pid)
        assets_dir = os.path.join(pdir, "assets")
        renders_dir = os.path.join(pdir, "renders")
        os.makedirs(assets_dir, exist_ok=True)
        os.makedirs(renders_dir, exist_ok=True)

        def _store_asset(raw: bytes | None, fname: str | None, fallback_path: str | None, default_name: str) -> str:
            if raw is not None and len(raw) > 0:
                ext = os.path.splitext(fname or default_name)[1] or os.path.splitext(default_name)[1]
                out_p = os.path.join(assets_dir, f"{os.path.splitext(default_name)[0]}{ext.lower()}")
                with open(out_p, "wb") as f:
                    f.write(raw)
                return out_p
            if fallback_path and os.path.exists(fallback_path):
                return os.path.abspath(fallback_path)
            return ""

        audio_path = _store_asset(audio_bytes, audio_filename, existing_audio_path, "master_audio.wav")
        vocals_path = _store_asset(vocals_bytes, vocals_filename, existing_vocals_path, "studio_vocals.wav")
        cover_path = _store_asset(cover_bytes, cover_filename, existing_cover_path, "cover.png")

        lyrics_path = ""
        if lyrics_bytes is not None and len(lyrics_bytes) > 0:
            ext = os.path.splitext(lyrics_filename or "lyrics.lrc")[1].lower() or ".lrc"
            lyrics_path = os.path.join(assets_dir, f"lyrics_input{ext}")
            with open(lyrics_path, "wb") as f:
                f.write(lyrics_bytes)
        elif lyrics_text and lyrics_text.strip():
            lines = [ln.strip() for ln in lyrics_text.strip().splitlines() if ln.strip()]
            has_lrc = any(ln.startswith("[") and "]" in ln for ln in lines)
            if has_lrc:
                lyrics_path = os.path.join(assets_dir, "lyrics_input.lrc")
                with open(lyrics_path, "w", encoding="utf-8") as f:
                    f.write(lyrics_text.strip() + "\n")
            else:
                lyrics_path = os.path.join(assets_dir, "lyrics_input.json")
                segs = [{"start": 0.0, "end": 0.0, "text": ln, "words": []} for ln in lines]
                with open(lyrics_path, "w", encoding="utf-8") as f:
                    json.dump({"segments": segs}, f, indent=2, ensure_ascii=False)
        elif existing_lyrics_path and os.path.exists(existing_lyrics_path):
            ext = os.path.splitext(existing_lyrics_path)[1].lower() or ".json"
            lyrics_path = os.path.join(assets_dir, f"lyrics_input{ext}")
            shutil.copy2(existing_lyrics_path, lyrics_path)

        seed = random.randint(10000, 999999)
        meta = {
            "id": pid,
            "title": title.strip() or "Sin Titulo",
            "artist": artist.strip(),
            "status": "created",
            "created_at": round(time.time(), 2),
            "updated_at": round(time.time(), 2),
            "audio_path": audio_path,
            "vocals_wav": vocals_path,
            "lyrics_path": lyrics_path,
            "active_lyrics_path": lyrics_path,
            "cover_art_path": cover_path,
            "renders_dir": renders_dir,
            "seed": seed,
            "preset": "auto",
            "art_mode": "auto",
            "neon": "high",
            "enable_hybrids": True,
            "lyrics_mode": "kinetic",
            "align_report": None,
            "duration_sec": 0.0,
            "bpm": 0.0,
            "renders": [],
        }
        return self._save_meta(meta)

    def _load_or_analyze_audio(self, meta: dict, fps: int = 24, progress_cb: Callable[[int, str], None] | None = None) -> tuple[dict, float]:
        pid = meta["id"]
        if pid in self._audio_mem_cache:
            ad = self._audio_mem_cache[pid]
            dur = float(ad.get("total_frames", 24 * 60)) / float(fps)
            return ad, dur

        audio_path = meta.get("audio_path") or ""
        if audio_path and os.path.exists(audio_path):
            if progress_cb:
                progress_cb(15, "Analizando audio y separando stems (Demucs + Manifold PCA 3D)...")
            from audio.audio_analyzer import analizar_audio_v5
            ad = analizar_audio_v5(audio_path, fps=fps, auto_stems=True)
            dur = float(ad.get("total_frames", 228 * fps)) / float(fps)
        else:
            if progress_cb:
                progress_cb(15, "Usando curvas sinteticas de demostracion (sin audio cargado)...")
            ad = enrich_audio_data_with_ml(_synth_audio_data(45.0, fps), fps=fps)
            dur = 45.0

        self._audio_mem_cache[pid] = ad
        return ad, dur

    def analyze_project(
        self,
        project_id: str,
        seed: int | None = None,
        force_realign: bool = False,
        language: str = "es",
        use_ai_director: bool = False,
        progress_cb: Callable[[int, str], None] | None = None,
    ) -> dict:
        meta = self.get_project(project_id)
        pdir = self.project_dir(project_id)
        fps_ref = 24

        audio_data, duration = self._load_or_analyze_audio(meta, fps=fps_ref, progress_cb=progress_cb)
        meta["duration_sec"] = round(duration, 2)
        meta["bpm"] = round(float(audio_data.get("tempo", 120.0)), 1)

        lrc_in = meta.get("lyrics_path") or ""
        active_lrc = meta.get("active_lyrics_path") or lrc_in
        align_rep = {"status": "no_lyrics"}
        if lrc_in and os.path.exists(lrc_in):
            if progress_cb:
                progress_cb(48, "Alineando letras palabra por palabra (CTC 20 ms)...")
            vocals_wav = discover_best_vocals_wav(
                explicit_vocals=meta.get("vocals_wav"),
                proj_meta=meta,
                audio_data=audio_data,
                audio_path=meta.get("audio_path"),
            )
            meta["resolved_vocals_wav"] = vocals_wav
            active_lrc, align_rep = ensure_precision_word_timestamps(
                lrc_in, vocals_wav, cache_dir=pdir, force_realign=force_realign, language=language,
            )
            meta["active_lyrics_path"] = active_lrc
        meta["align_report"] = align_rep

        if progress_cb:
            progress_cb(75, "Ejecutando Cerebro Sinestesico (22 motores + Hibridos Multi-Stem)...")
        run_seed = int(seed) if seed is not None else int(meta.get("seed") or random.randint(10000, 999999))
        meta["seed"] = run_seed

        raw_lrc_segs, _ = validate_and_load_lyrics(active_lrc) if (active_lrc and os.path.exists(active_lrc)) else ([], [])
        plan_path = os.path.join(pdir, "director_plan.json")
        plan = compose_v3_synesthetic_plan(
            audio_data=audio_data,
            fps=fps_ref,
            duration=duration,
            allowed_engines=list(ALL_20_ENGINES),
            lyrics_segments=raw_lrc_segs,
            use_ai_director=use_ai_director,
            save_plan_path=plan_path,
            seed=run_seed,
        )

        if active_lrc and os.path.exists(active_lrc):
            if progress_cb:
                progress_cb(90, "Planificando coreografia tipografica sin solapamientos...")
            LyricSynestheticBrain(
                lyrics_path=active_lrc,
                audio_data=audio_data,
                fps=fps_ref,
                visual_plan=plan,
                save_plan_path=os.path.join(pdir, "lyric_director_plan.json"),
            )

        meta["status"] = "analyzed"
        meta["bpm"] = round(float(plan.get("bpm", meta["bpm"])), 1)
        meta["auto_palette_name"] = plan.get("auto_color", {}).get("name", "synesthetic_cyber_neon")
        self._save_meta(meta)
        if progress_cb:
            progress_cb(100, "Analisis completado — listo para editar Sync-Lock y renderizar!")
        return self.get_project(project_id)

    def reroll_plan(self, project_id: str, seed: int | None = None) -> dict:
        meta = self.get_project(project_id)
        pdir = self.project_dir(project_id)
        fps_ref = 24
        audio_data, duration = self._load_or_analyze_audio(meta, fps=fps_ref)
        new_seed = int(seed) if seed is not None else random.randint(10000, 999999)
        meta["seed"] = new_seed
        active_lrc = meta.get("active_lyrics_path") or meta.get("lyrics_path") or ""
        raw_lrc_segs, _ = validate_and_load_lyrics(active_lrc) if (active_lrc and os.path.exists(active_lrc)) else ([], [])

        plan_path = os.path.join(pdir, "director_plan.json")
        compose_v3_synesthetic_plan(
            audio_data=audio_data,
            fps=fps_ref,
            duration=duration,
            allowed_engines=list(ALL_20_ENGINES),
            lyrics_segments=raw_lrc_segs,
            use_ai_director=False,
            save_plan_path=plan_path,
            seed=new_seed,
        )
        self._save_meta(meta)
        return self.get_project(project_id)

    def update_lyrics(self, project_id: str, segments: list[dict]) -> dict:
        meta = self.get_project(project_id)
        pdir = self.project_dir(project_id)
        repaired, fixes = repair_ctc_segments_cohesion(segments)
        out_json = os.path.join(pdir, "lyrics_sync_edited.json")
        payload = {
            "version": "4.0-studio-edited",
            "edited_at": round(time.time(), 2),
            "cohesion_fixes": fixes,
            "segments": repaired,
        }
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        meta["active_lyrics_path"] = out_json
        meta["lyrics_edited"] = True
        self._save_meta(meta)
        return self.get_project(project_id)

    def render_project(
        self,
        project_id: str,
        target: str = "preview",
        art_mode: str = "auto",
        neon: str = "high",
        preset: str = "auto",
        enable_hybrids: bool = True,
        lyrics_mode: str = "kinetic",
        no_lyrics: bool = False,
        seed: int | None = None,
        workers: int = 2,
        start_sec: float | None = None,
        duration: float | None = None,
        watermark: str | None = None,
        outro_card: bool = False,
        progress_cb: Callable[[int, str], None] | None = None,
    ) -> dict:
        meta = self.get_project(project_id)
        pdir = self.project_dir(project_id)
        plan_p = os.path.join(pdir, "director_plan.json")
        if not os.path.exists(plan_p):
            meta = self.analyze_project(project_id, seed=seed)
        if seed is not None and int(seed) != int(meta.get("seed", 0)):
            meta = self.reroll_plan(project_id, seed=int(seed))

        with open(plan_p, "r", encoding="utf-8") as f:
            plan = json.load(f)

        fps_ref = 24
        audio_data, _ = self._load_or_analyze_audio(meta, fps=fps_ref)
        active_lrc = meta.get("active_lyrics_path") or meta.get("lyrics_path") or ""

        cfg = build_default_project_cfg(
            audio_path=meta.get("audio_path") or "",
            title=meta.get("title", "project"),
            artist=meta.get("artist", ""),
            lyrics_path=active_lrc,
            vocals_wav=meta.get("vocals_wav") or "",
            cover_art_path=meta.get("cover_art_path") or "",
            output_dir=meta.get("renders_dir") or os.path.join(pdir, "renders"),
            preset=preset,
            seed=int(meta["seed"]),
            neon=neon,
            art_mode=art_mode,
        )

        pal_cfg, postfx_cfg = resolve_palette_and_postfx(
            cfg, plan, preset_choice=preset, cover_path=meta.get("cover_art_path"), neon=neon,
        )
        cfg["postfx"] = postfx_cfg

        targets = ["preview", "master_16x9", "reel_9x16", "spotify_canvas"] if target == "all" else [target]
        ts_tag = time.strftime("%H%M%S")
        results = []

        for ti, tname in enumerate(targets):
            slug = slugify(meta.get("title", "project"))
            out_file = os.path.join(cfg["project"]["output_dir"], f"{slug}_{tname}_{ts_tag}.mp4")

            def _sub_cb(done_fr: int, tot_fr: int, msg: str):
                if progress_cb is not None:
                    base_p = (ti / float(len(targets))) * 100.0
                    span_p = (1.0 / float(len(targets))) * 100.0
                    pct = int(round(base_p + span_p * (done_fr / float(max(1, tot_fr)))))
                    progress_cb(min(99, max(1, pct)), f"[{tname}] {msg}")

            res = render_target_modular(
                cfg=cfg,
                target_name=tname,
                audio_data=audio_data,
                plan=plan,
                pal_cfg=pal_cfg,
                lyrics_path=active_lrc,
                lyrics_mode=lyrics_mode,
                audio_path=meta.get("audio_path") or None,
                overrides={
                    "output": out_file,
                    "art_mode": art_mode,
                    "enable_hybrids": enable_hybrids,
                    "no_lyrics": no_lyrics,
                    "seed": int(meta["seed"]),
                    "start_sec": start_sec,
                    "duration": duration,
                    "watermark": watermark,
                    "outro_card": outro_card,
                },
                workers=workers,
                show_tqdm=False,
                progress_cb=_sub_cb,
            )
            res["filename"] = os.path.basename(res["out_path"])
            res["created_at"] = round(time.time(), 2)
            results.append(res)

        meta["preset"] = preset
        meta["art_mode"] = art_mode
        meta["neon"] = neon
        meta["enable_hybrids"] = enable_hybrids
        meta["lyrics_mode"] = lyrics_mode
        meta["status"] = "rendered"
        hist = meta.get("renders", [])
        hist.extend(results)
        meta["renders"] = hist[-20:]
        self._save_meta(meta)

        if progress_cb:
            progress_cb(100, f"Render completado: {', '.join(r['filename'] for r in results)}")
        return {"project_id": project_id, "renders": results}


    def update_scene(
        self,
        project_id: str,
        scene_idx: int,
        engine: str | None = None,
        overlay_engine: str | None = "__KEEP__",
        color_act: str | None = None,
    ) -> dict:
        """Permite fijar o cambiar el motor base, capa hibrida o acto de UNA escena sin perder el resto."""
        pdir = self.project_dir(project_id)
        plan_p = os.path.join(pdir, "director_plan.json")
        if not os.path.exists(plan_p):
            raise FileNotFoundError("Primero ejecuta Analizar Proyecto")
        with open(plan_p, "r", encoding="utf-8") as f:
            plan = json.load(f)
        tl = plan.get("timeline") or []
        if scene_idx < 0 or scene_idx >= len(tl):
            raise IndexError(f"Escena fuera de rango: {scene_idx}")
        sc = tl[scene_idx]
        if engine:
            sc["engine"] = str(engine).upper()
        if overlay_engine != "__KEEP__":
            ov = str(overlay_engine or "").strip().upper()
            sc["overlay_engine"] = ov if (ov and ov != "NONE" and ov != sc["engine"]) else None
            sc["overlay_strength"] = 0.78 if sc["overlay_engine"] else 0.0
        if color_act:
            sc["color_act"] = str(color_act)
        with open(plan_p, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2, ensure_ascii=False)
        return self.get_project(project_id)

    def render_scene_snapshot(
        self,
        project_id: str,
        scene_idx: int,
        art_mode: str = "auto",
        neon: str = "high",
        preset: str = "auto",
        enable_hybrids: bool = True,
    ) -> str:
        """Renderiza un unico fotograma real (640x360 PNG) en el punto medio de la escena en <1s para previsualizar."""
        import cv2
        from core.cinema_camera import CinemaCamera
        from core.cinema_postfx import CinemaPostFX
        from core.cinema_worlds_v22 import ForegroundParallaxDust
        from core.palette_engine import LockedPaletteEngine
        from pipeline.frame_engine import render_frame_v3, stems_at_frame
        from render.stable.render_v3_cinema import PhysicsMultiverseV4

        meta = self.get_project(project_id)
        pdir = self.project_dir(project_id)
        plan = meta.get("director_plan")
        if not plan or not plan.get("timeline"):
            raise FileNotFoundError("Primero ejecuta Analizar Proyecto")
        tl = plan["timeline"]
        if scene_idx < 0 or scene_idx >= len(tl):
            raise IndexError(f"Escena fuera de rango: {scene_idx}")

        sc = tl[scene_idx]
        fps = 24
        audio_data, _ = self._load_or_analyze_audio(meta, fps=fps)
        t_mid = 0.5 * (float(sc["start"]) + float(sc["end"]))
        f_idx = int(round(t_mid * fps))

        cfg = build_default_project_cfg(
            audio_path=meta.get("audio_path") or "",
            title=meta.get("title", "project"),
            cover_art_path=meta.get("cover_art_path") or "",
            preset=preset,
            seed=int(meta.get("seed", 42)),
            neon=neon,
            art_mode=art_mode,
        )
        pal_cfg, postfx_cfg = resolve_palette_and_postfx(
            cfg, plan, preset_choice=preset, cover_path=meta.get("cover_art_path"), neon=neon,
        )
        pal_eng = LockedPaletteEngine(pal_cfg, cover_art_path=meta.get("cover_art_path") or None)

        W, H = 640, 360
        seed = int(meta.get("seed", 42))
        mv = PhysicsMultiverseV4(W, H, sim_scale=2, seed=seed)
        fx = CinemaPostFX(W, H)
        cam = CinemaCamera(W, H, intensity=0.55)
        fg = ForegroundParallaxDust(W, H, seed=seed + 35, n_particles=32)

        res_art = str(art_mode).lower()
        if res_art == "auto":
            res_art = str(plan.get("art_mode_hint", "cinema_hdr"))

        # Warm up 3 quick steps so stateful PDE/particle worlds look rich!
        frame = None
        for k in range(3):
            st_k = stems_at_frame(audio_data, f_idx + k)
            frame, _ = render_frame_v3(
                mv, fx, cam, pal_eng, sc, [],
                t_mid + k / float(fps), fps, st_k, postfx_cfg, fg_dust=fg,
                sim_t=t_mid + k / float(fps), art_mode=res_art, enable_hybrids=enable_hybrids,
            )

        snaps_dir = os.path.join(pdir, "snapshots")
        os.makedirs(snaps_dir, exist_ok=True)
        out_png = os.path.join(snaps_dir, f"scene_{scene_idx:02d}_{sc['engine']}.png")
        cv2.imwrite(out_png, frame)
        return out_png
