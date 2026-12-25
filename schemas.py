from pydantic import BaseModel, Field


class BeatPlan(BaseModel):
    beat_id: int
    title: str
    goal: str
    target_sec: int = Field(ge=30, le=180)
    visual_type: str


class LessonOutline(BaseModel):
    topic: str
    total_sec: int
    beats: list[BeatPlan]


class ScriptStep(BaseModel):
    on_screen_text: str
    latex: str = ""
    visual_action: str


class BeatScript(BaseModel):
    beat_id: int
    title: str
    duration_sec: int
    steps: list[ScriptStep]
    equations_to_verify: list[str] = Field(default_factory=list)