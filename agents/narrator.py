from agents import BaseAgent
from schemas import BeatScript


class NarratorAgent(BaseAgent):
    """Generates on-screen text and visual step cues for one beat at a time."""

    def __init__(self, **kwargs):
        super().__init__(temperature=0.25, max_tokens=1024, **kwargs)

    def write_beat(self, user_input: dict, beat: dict, prev_title: str = "") -> dict:
        system_prompt = (
            "You are an educational video scriptwriter creating visual-only (no audio) lesson scripts. "
            "Keep on-screen text crisp and equations in valid LaTeX."
        )
        user_prompt = f"""
Write the visual script for ONE beat of a {user_input['subject']} lesson.
Board/Grade: {user_input['board']} Class {user_input['grade']}
Topic: {user_input['topic']}
Previous Beat: {prev_title or 'None (this is the intro)'}

Current Beat:
- ID: {beat['beat_id']}
- Title: {beat['title']}
- Goal: {beat['goal']}
- Target Duration: {beat['target_sec']} seconds
- Visual Type: {beat['visual_type']}

Include: beat_id, title, duration_sec, steps (on_screen_text, latex, visual_action), and equations_to_verify.
"Keep `on_screen_text` as plain English (no LaTeX commands like \\begin, \\item, or \\textbf). "
"Put ONLY a single clean math equation inside `latex` (no $ signs, no sentences, no lists)."
"""
        result = self.call_structured(system_prompt, user_prompt, schema=BeatScript)
        return result.model_dump()