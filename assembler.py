import subprocess
from pathlib import Path


class VideoAssembler:
    """Renders Manim Python scripts into MP4 clips and merges them with FFmpeg."""

    def __init__(self, output_dir: str = "output", quality: str = "ql"):
        """
        quality:
          'ql' -> 480p 15fps (fast testing)
          'qm' -> 720p 30fps
          'qh' -> 1080p 60fps (final video)
        """
        self.output_dir = Path(output_dir)
        self.clips_dir = self.output_dir / "clips"
        self.clips_dir.mkdir(parents=True, exist_ok=True)
        self.quality = quality

    def render_scene(self, scene_file: Path, class_name: str) -> Path:
        clip_name = f"{scene_file.stem}.mp4"
        cmd = [
            "manim",
            f"-{self.quality}",
            "--media_dir",
            str(self.output_dir / "manim_media"),
            str(scene_file),
            class_name,
        ]
        subprocess.run(cmd, check=True)

        matches = list((self.output_dir / "manim_media").rglob(f"{class_name}.mp4"))
        if not matches:
            raise FileNotFoundError(f"Rendered video for {class_name} not found.")

        target_clip = self.clips_dir / clip_name
        matches[0].replace(target_clip)
        return target_clip

    def merge_clips(self, clip_paths: list[Path], final_filename: str = "final_video.mp4") -> Path:
        concat_file = self.output_dir / "concat_list.txt"
        with open(concat_file, "w", encoding="utf-8") as f:
            for clip in clip_paths:
                f.write(f"file '{clip.resolve().as_posix()}'\n")

        final_path = self.output_dir / final_filename
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(final_path),
        ]
        subprocess.run(cmd, check=True)
        return final_path