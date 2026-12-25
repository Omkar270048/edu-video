import re
import sympy as sp
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
)

TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)


def _extract_equations_from_steps(steps: list) -> list[str]:
    """Fallback extractor when the LLM leaves equations_to_verify empty."""
    found = []
    for step in steps:
        raw = (step.get("latex") or "").strip()
        if not raw or "=" not in raw:
            continue
        if any(bad in raw for bad in ["\\begin", "\\item", "\\text"]):
            continue

        cleaned = (
            raw.replace("$$", "")
            .replace("$", "")
            .replace("^", "**")
            .replace("\\times", "*")
            .replace("\\cdot", "*")
            .strip()
        )
        # Handle simple \frac{a}{b} -> (a)/(b)
        cleaned = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", cleaned)
        # Handle \sqrt{a} -> sqrt(a)
        cleaned = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", cleaned)

        if cleaned and cleaned not in found:
            found.append(cleaned)
    return found


class AuditorAgent:
    """Verifies algebraic equations in each beat script using SymPy (no LLM calls)."""

    def _safe_parse(self, expr_str: str):
        return parse_expr(expr_str.strip(), transformations=TRANSFORMATIONS)

    def verify_beat(self, beat_script: dict) -> dict:
        results = []
        equations = list(beat_script.get("equations_to_verify") or [])

        # Fallback: extract equations from step LaTeX if LLM left it empty
        if not equations:
            equations = _extract_equations_from_steps(beat_script.get("steps", []))
            beat_script["equations_to_verify"] = equations

        for eq_str in equations:
            try:
                if "=" in eq_str:
                    # Handle chained equalities like "D = (-5)^2 - 4(1)(6) = 1" by checking the last two parts
                    parts = [p.strip() for p in eq_str.split("=") if p.strip()]
                    if len(parts) < 2:
                        continue
                    left_expr = self._safe_parse(parts[-2])
                    right_expr = self._safe_parse(parts[-1])
                    diff = sp.simplify(left_expr - right_expr)
                    free_vars = list(diff.free_symbols)

                    if not free_vars:
                        status = "valid_identity" if diff == 0 else "mismatch"
                        results.append({"equation": eq_str, "status": status})
                    else:
                        sol = sp.solve(diff, free_vars[0])
                        results.append({
                            "equation": eq_str,
                            "status": "solvable",
                            "solutions": [str(s) for s in sol],
                        })
                else:
                    expr = self._safe_parse(eq_str)
                    results.append({
                        "equation": eq_str,
                        "status": "simplified",
                        "result": str(sp.simplify(expr)),
                    })
            except Exception as exc:
                results.append({
                    "equation": eq_str,
                    "status": "parse_skipped",
                    "detail": str(exc),
                })

        beat_script["audit"] = results
        beat_script["audited"] = True
        return beat_script