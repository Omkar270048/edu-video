from agents import BaseAgent
from schemas import LessonOutline


class ArchitectAgent(BaseAgent):
    """Breaks a single topic into a timed 8-10 minute lesson outline."""

    def __init__(self, **kwargs):
        super().__init__(temperature=0.3, max_tokens=1024, **kwargs)

    def plan(self, user_input: dict) -> dict:
        system_prompt = (
            "You are a curriculum lesson planner. "
            "Break the given topic into 5 to 7 concise, sequential beats totaling the requested duration."
        )
        user_prompt = f"""
Create a beat-by-beat lesson outline for a single faceless educational video.
Board: {user_input['board']}, Grade: {user_input['grade']}, Subject: {user_input['subject']}
Topic: {user_input['topic']}
Target Duration: {user_input['duration_min']} minutes ({user_input['duration_min'] * 60} seconds)
Reference Notes: {user_input.get('notes', '')}

Include: topic, total_sec, and beats (each with beat_id, title, goal, target_sec, visual_type).
"""
        result = self.call_structured(system_prompt, user_prompt, schema=LessonOutline)
        return result.model_dump()