"""Gestor de cola de trabajos asincronos en segundo plano con difusion SSE en tiempo real."""
from __future__ import annotations

import asyncio
import json
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable


class JobManager:
    def __init__(self, max_concurrent_jobs: int = 2):
        self._executor = ThreadPoolExecutor(max_workers=max_concurrent_jobs, thread_name_prefix="cosmic_job")
        self._lock = threading.Lock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self._subscribers: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}

    def submit(self, project_id: str, kind: str, fn: Callable[[Callable[[int, str], None]], Any]) -> dict[str, Any]:
        job_id = f"job_{uuid.uuid4().hex[:10]}"
        now = round(time.time(), 2)
        job = {
            "job_id": job_id,
            "project_id": project_id,
            "kind": kind,
            "status": "queued",
            "progress": 0,
            "message": "En cola de procesamiento...",
            "created_at": now,
            "updated_at": now,
            "result": None,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = job
            self._subscribers.setdefault(job_id, [])

        self._executor.submit(self._run_wrapper, job_id, fn)
        return dict(job)

    def _emit(self, job_id: str, snapshot: dict[str, Any]) -> None:
        with self._lock:
            subs = list(self._subscribers.get(job_id, []))
        payload = json.dumps(snapshot, ensure_ascii=False)
        for loop, q in subs:
            try:
                loop.call_soon_threadsafe(q.put_nowait, payload)
            except Exception:
                pass

    def _update(self, job_id: str, **fields) -> dict[str, Any]:
        with self._lock:
            job = self._jobs[job_id]
            job.update(fields)
            job["updated_at"] = round(time.time(), 2)
            snap = dict(job)
        self._emit(job_id, snap)
        return snap

    def _run_wrapper(self, job_id: str, fn: Callable[[Callable[[int, str], None]], Any]) -> None:
        self._update(job_id, status="running", progress=2, message="Iniciando pipeline...")

        def _progress_cb(pct: int, msg: str) -> None:
            self._update(job_id, status="running", progress=max(0, min(99, int(pct))), message=str(msg))

        try:
            res = fn(_progress_cb)
            self._update(job_id, status="completed", progress=100, message="Completado con exito", result=res)
        except Exception as exc:
            tb = traceback.format_exc()
            print(f"[JobManager ERROR] {job_id}: {exc}\n{tb}")
            self._update(job_id, status="failed", message=f"Error: {exc}", error=str(exc))

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            j = self._jobs.get(job_id)
            return dict(j) if j is not None else None

    def list_jobs(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            vals = [dict(j) for j in self._jobs.values() if project_id is None or j["project_id"] == project_id]
        vals.sort(key=lambda x: x["created_at"], reverse=True)
        return vals[:30]

    async def stream_events(self, job_id: str):
        snap = self.get_job(job_id)
        if snap is None:
            yield f"data: {json.dumps({'error': 'job_not_found', 'job_id': job_id})}\n\n"
            return

        yield f"data: {json.dumps(snap, ensure_ascii=False)}\n\n"
        if snap["status"] in ("completed", "failed"):
            return

        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue()
        with self._lock:
            self._subscribers.setdefault(job_id, []).append((loop, q))

        try:
            while True:
                try:
                    payload = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {payload}\n\n"
                    parsed = json.loads(payload)
                    if parsed.get("status") in ("completed", "failed"):
                        break
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
                    cur = self.get_job(job_id)
                    if cur and cur["status"] in ("completed", "failed"):
                        yield f"data: {json.dumps(cur, ensure_ascii=False)}\n\n"
                        break
        finally:
            with self._lock:
                subs = self._subscribers.get(job_id, [])
                self._subscribers[job_id] = [(lp, qq) for lp, qq in subs if qq is not q]
