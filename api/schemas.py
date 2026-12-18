"""Esquemas Pydantic para la API REST del Web Studio."""
from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class WordItem(BaseModel):
    text: str
    start: float
    end: float
    conf: float | None = None


class LyricSegmentItem(BaseModel):
    start: float
    end: float
    text: str
    words: list[WordItem] = Field(default_factory=list)


class AnalyzeRequest(BaseModel):
    seed: int | None = None
    force_realign: bool = False
    language: str = "es"
    use_ai_director: bool = False


class RerollRequest(BaseModel):
    seed: int | None = None


class LyricsPatchRequest(BaseModel):
    segments: list[LyricSegmentItem]


class RenderRequest(BaseModel):
    target: Literal["preview", "master_16x9", "visualizer_16x9", "reel_9x16", "reel_preview", "reel_pack", "spotify_canvas", "all"] = "preview"
    art_mode: Literal["auto", "cinema_hdr", "analog_cel"] = "auto"
    neon: Literal["low", "medium", "high", "ultra"] = "high"
    preset: str = "auto"
    enable_hybrids: bool = True
    lyrics_mode: Literal["kinetic", "editorial"] = "kinetic"
    no_lyrics: bool = False
    seed: int | None = None
    workers: int = Field(default=2, ge=1, le=16)
    start_sec: float | None = None
    duration: float | None = None
    watermark: str | None = None
    outro_card: bool = False


class JobResponse(BaseModel):
    job_id: str
    project_id: str
    kind: str
    status: str
    progress: int = 0
    message: str = ""
    result: dict[str, Any] | None = None
    error: str | None = None


class ScenePatchRequest(BaseModel):
    engine: str | None = None
    overlay_engine: str | None = "__KEEP__"
    color_act: str | None = None


class SnapshotRequest(BaseModel):
    art_mode: Literal["auto", "cinema_hdr", "analog_cel"] = "auto"
    neon: Literal["low", "medium", "high", "ultra"] = "high"
    preset: str = "auto"
    enable_hybrids: bool = True
