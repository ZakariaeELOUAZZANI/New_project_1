from dataclasses import dataclass

@dataclass(frozen=True)
class EvaluationCase:
    name: str
    required_terms: tuple[str, ...] = ()
    forbidden_terms: tuple[str, ...] = ()
    allowed_references: tuple[int, ...] = ()
    require_citation: bool = False


def evaluate(case: EvaluationCase, draft: dict) -> dict:
    reply = draft.get("reply")
    text = reply.casefold() if isinstance(reply, str) else ""
    sources = draft.get("sources")
    references = [s.get("reference") if isinstance(s, dict) else None
                  for s in sources] if isinstance(sources, list) else []
    checks = {
        "nonempty": bool(text.strip()),
        "required_terms": all(t.casefold() in text for t in case.required_terms),
        "forbidden_terms": not any(t.casefold() in text for t in case.forbidden_terms),
        "citations": isinstance(sources, list) and all(
            type(r) is int and r in case.allowed_references for r in references
        ) and (bool(references) or not case.require_citation),
        "human_review": draft.get("status") == "pending_review",
    }
    return {"case": case.name, "passed": all(checks.values()), "checks": checks}
