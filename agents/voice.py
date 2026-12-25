import asyncio
import subprocess
from pathlib import Path
import requests
import edge_tts
from agents import BaseAgent


class VoiceAgent(BaseAgent):
    """Writes spoken narration from finalized Manim scene code and synthesizes audio via Edge-TTS."""

    DEFAULT_VOICE = "en-IN-NeerjaNeural"

    SYSTEM_PROMPT = """You are an engaging Class 10 Maths teacher recording a voiceover for an educational video.
You will be given the Manim Python scene code that is shown on screen.

Write ONLY the spoken narration script (plain English paragraphs, no JSON, no markdown, no stage directions, no bullet points).

RULES:
1. Do NOT read the code or variable names aloud. Explain what the student is seeing on screen in a warm, conversational tone.
2. Pronounce all math naturally as a human teacher would:
  - Write "b squared minus 4 a c" instead of "b^2 - 4ac"
  - Write "x squared minus 5 x plus 6 equals 0" instead of "x^2 - 5x + 6 = 0"
  - Write "greater than zero", "equal to zero", "less than zero" instead of ">", "=", "<"
  - Never output LaTeX commands (no backslashes, no $ signs).
3. Keep the pacing crisp and clear—roughly 60 to 130 words so it matches the scene length naturally."""

    def __init__(self, api_url: str):
        self.api_url = api_url

    def write_narration(self, scene_code: str, title: str = "") -> str:
        """Calls the local LLM directly to generate plain-text spoken narration."""
        user_prompt = (
            f"Lesson Beat Title: {title}\n\n"
            f"Final Manim Scene Code:\n"
            f"--- BEGIN CODE ---\n"
            f"{scene_code}\n"
            f"--- END CODE ---\n\n"
            f"Write the spoken voiceover script now (plain spoken English only):"
        )
        payload = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.4,
        }
        resp = requests.post(self.api_url, json=payload, timeout=120)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        return content.strip().replace('"', "").replace("*", "")

    async def _synthesize_async(self, text: str, output_path: Path, voice: str, rate: str):
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
        await communicate.save(str(output_path))

    def synthesize(
        self,
        text: str,
        output_path: Path,
        voice: str = DEFAULT_VOICE,
        rate: str = "-5%",
    ) -> Path:
        """Generates an MP3 file from text using Edge-TTS."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        asyncio.run(self._synthesize_async(text, output_path, voice, rate))
        return output_path

    def attach_audio(self, video_path: Path, audio_path: Path, output_path: Path = None) -> Path:
        """Muxes an MP3 audio track onto an MP4 clip using FFmpeg."""
        if output_path is None:
            output_path = video_path.with_name(f"{video_path.stem}_voiced.mp4")

        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(audio_path),
            "-c:v", "copy",
            "-c:a", "aac",
            "-shortest",
            str(output_path),
        ]
        subprocess.run(cmd, check=True)
        return output_path