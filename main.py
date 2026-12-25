import json
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from themes import ThemeManager
from agents.architect import ArchitectAgent
from agents.narrator import NarratorAgent
from agents.auditor import AuditorAgent
from agents.choreographer import ChoreographerAgent
from assembler import VideoAssembler
from agents.voice import VoiceAgent

app = FastAPI(title="EduVideo Agentic API", version="1.0.0")

API_URL = os.getenv("LLM_API_URL", "http://localhost:8080/v1/chat/completions")


# ---------- Request Schemas ----------

class OutlineRequest(BaseModel):
    board: str = "MSBSHSE"
    grade: str = "10"
    subject: str = "maths"
    topic: str = "Nature of Roots (Discriminant)"
    duration_min: int = Field(default=8, ge=1, le=20)
    notes: str = ""


class BeatRequest(BaseModel):
    user_input: OutlineRequest
    beat: dict
    prev_title: str = ""


class AuditRequest(BaseModel):
    beat_script: dict


class SceneRequest(BaseModel):
    subject: str = "maths"
    verified_script: dict
    class_name: Optional[str] = None


class RenderRequest(BaseModel):
    scene_file: str
    class_name: str
    quality: str = "ql"


class MergeRequest(BaseModel):
    clip_paths: list[str]
    final_filename: str = "final_video.mp4"

class SceneSaveRequest(BaseModel):
    scene_file: str
    scene_code: str

class NarrationRequest(BaseModel):
    scene_code: str
    title: str = ""
    beat_id: int = 1


class SynthesizeRequest(BaseModel):
    text: str
    beat_id: int = 1
    voice: str = "en-IN-NeerjaNeural"
    rate: str = "-5%"


class MuxRequest(BaseModel):
    video_path: str
    audio_path: str
    beat_id: int = 1



# ---------- Pipeline Container ----------

class EduVideoPipeline:
    """Holds all agents and local video assembly helpers."""

    def __init__(self, api_url: str, subject: str = "maths", quality: str = "ql"):
        self.output_dir = Path("output")
        self.scripts_dir = self.output_dir / "scripts"
        self.scenes_dir = self.output_dir / "scenes"
        self.scripts_dir.mkdir(parents=True, exist_ok=True)
        self.scenes_dir.mkdir(parents=True, exist_ok=True)

        self.theme = ThemeManager(subject).get_config()
        self.architect = ArchitectAgent(api_url=api_url)
        self.narrator = NarratorAgent(api_url=api_url)
        self.auditor = AuditorAgent()
        self.choreographer = ChoreographerAgent(theme_config=self.theme, api_url=api_url)
        self.assembler = VideoAssembler(output_dir=str(self.output_dir), quality=quality)


def get_pipeline(subject: str = "maths", quality: str = "ql") -> EduVideoPipeline:
    return EduVideoPipeline(api_url=API_URL, subject=subject, quality=quality)


# ---------- Separate API Endpoints ----------

# Serve rendered videos at /media/...
Path("output").mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory="output"), name="media")

@app.get("/", include_in_schema=False)
def serve_ui():
    return FileResponse("index.html")


@app.post("/api/outline")
def generate_outline(req: OutlineRequest):
    """Step 1: Architect agent generates lesson outline and saves outline.json."""
    try:
        pipeline = get_pipeline(subject=req.subject)
        outline = pipeline.architect.plan(req.model_dump())
        outline_path = pipeline.output_dir / "outline.json"
        outline_path.write_text(json.dumps(outline, indent=2), encoding="utf-8")
        return {"saved_to": str(outline_path), "outline": outline}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/beat")
def generate_beat(req: BeatRequest):
    """Step 2: Narrator agent generates the visual script for a single beat."""
    try:
        pipeline = get_pipeline(subject=req.user_input.subject)
        beat_script = pipeline.narrator.write_beat(
            req.user_input.model_dump(),
            req.beat,
            req.prev_title,
        )
        beat_id = req.beat.get("beat_id", 1)
        script_path = pipeline.scripts_dir / f"beat_{beat_id:02d}.json"
        script_path.write_text(json.dumps(beat_script, indent=2), encoding="utf-8")
        return {"saved_to": str(script_path), "beat_script": beat_script}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/audit")
def audit_beat(req: AuditRequest):
    """Step 3: Auditor agent verifies equations in a beat script with SymPy."""
    try:
        pipeline = get_pipeline()
        verified = pipeline.auditor.verify_beat(req.beat_script)
        beat_id = verified.get("beat_id", 1)
        script_path = pipeline.scripts_dir / f"beat_{beat_id:02d}.json"
        script_path.write_text(json.dumps(verified, indent=2), encoding="utf-8")
        return {"saved_to": str(script_path), "verified_script": verified}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/scene")
def generate_scene(req: SceneRequest):
    """Step 4: Choreographer agent generates a Manim Python scene file."""
    try:
        pipeline = get_pipeline(subject=req.subject)
        beat_id = req.verified_script.get("beat_id", 1)
        class_name = req.class_name or f"Beat{beat_id:02d}Scene"
        scene_code = pipeline.choreographer.generate_scene(req.verified_script, class_name)
        scene_path = pipeline.scenes_dir / f"scene_{beat_id:02d}.py"
        scene_path.write_text(scene_code, encoding="utf-8")
        return {
            "saved_to": str(scene_path),
            "class_name": class_name,
            "scene_code": scene_code,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/render")
def render_scene(req: RenderRequest):
    """Step 5a: Render a single Manim scene file to MP4."""
    try:
        pipeline = get_pipeline(quality=req.quality)
        clip_path = pipeline.assembler.render_scene(Path(req.scene_file), req.class_name)
        return {"clip_path": str(clip_path)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/merge")
def merge_clips(req: MergeRequest):
    """Step 5b: Merge rendered MP4 clips into a single video with FFmpeg."""
    try:
        pipeline = get_pipeline()
        final_video = pipeline.assembler.merge_clips(
            [Path(p) for p in req.clip_paths],
            final_filename=req.final_filename,
        )
        return {"final_video": str(final_video)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@app.post("/api/scene/save")
def save_scene(req: SceneSaveRequest):
    """Save manually edited Manim Python code from the UI back to disk."""
    try:
        scene_path = Path(req.scene_file)
        scene_path.parent.mkdir(parents=True, exist_ok=True)
        scene_path.write_text(req.scene_code, encoding="utf-8")
        return {"saved_to": str(scene_path)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/audio/script")
def generate_narration_script(req: NarrationRequest):
    """Generates conversational spoken narration from the finalized Manim scene code."""
    try:
        agent = VoiceAgent(api_url=API_URL)
        narration = agent.write_narration(req.scene_code, title=req.title)
        audio_dir = Path("output/audio")
        audio_dir.mkdir(parents=True, exist_ok=True)
        txt_path = audio_dir / f"beat_{req.beat_id:02d}.txt"
        txt_path.write_text(narration, encoding="utf-8")
        return {"beat_id": req.beat_id, "narration": narration, "saved_to": str(txt_path)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/audio/synthesize")
def synthesize_audio(req: SynthesizeRequest):
    """Converts narration text to an MP3 file using Edge-TTS."""
    try:
        agent = VoiceAgent(api_url=API_URL)
        out_path = Path("output/audio") / f"beat_{req.beat_id:02d}.mp3"
        agent.synthesize(req.text, out_path, voice=req.voice, rate=req.rate)
        return {"beat_id": req.beat_id, "audio_path": str(out_path)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/audio/mux")
def mux_audio_with_video(req: MuxRequest):
    """Attaches the generated MP3 audio track to the rendered MP4 clip."""
    try:
        agent = VoiceAgent(api_url=API_URL)
        out_path = Path("output/clips") / f"scene_{req.beat_id:02d}_voiced.mp4"
        voiced_path = agent.attach_audio(
            Path(req.video_path),
            Path(req.audio_path),
            output_path=out_path,
        )
        return {"beat_id": req.beat_id, "voiced_clip_path": str(voiced_path)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))