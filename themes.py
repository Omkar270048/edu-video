class ThemeManager:
    """Stores subject-specific colors, fonts, and Manim styling rules."""

    THEMES = {
        "maths": {
            "background": "#111827",
            "primary_text": "#F9FAFB",
            "accent": "#FACC15",       # Yellow for formulas & key results
            "secondary": "#38BDF8",    # Cyan for geometry & graphs
            "warning": "#F87171",      # Red/coral for common exam traps
            "font_size_title": 38,
            "font_size_body": 28,
        },
        "science": {
            "background": "#0B192C",
            "primary_text": "#F8FAFC",
            "accent": "#22D3EE",
            "secondary": "#A78BFA",
            "warning": "#FB923C",
            "font_size_title": 38,
            "font_size_body": 28,
        },
    }

    def __init__(self, subject: str = "maths"):
        self.subject = subject.lower()
        self.config = self.THEMES.get(self.subject, self.THEMES["maths"])

    def get_config(self) -> dict:
        return self.config