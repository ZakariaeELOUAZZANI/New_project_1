from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from telemetry import operation

from agents import diagnose, answer_from_knowledge, analyze_from_github, draft_response


class SupportState(TypedDict, total=False):
    title: str
    description: str
    repository: str
    paths: list[str]
    diagnostic: str
    documentation: dict
    code_analysis: dict
    draft: dict


def build_support_graph(model, db, identity, reader=None):
    def diagnostic(state):
        return {"diagnostic": diagnose(model, state["title"], state["description"])}

    def documentation(state):
        return {"documentation": answer_from_knowledge(
            model, db, identity, state["description"])}

    def code(state):
        paths = state.get("paths", [])
        if not paths:
            return {"code_analysis": {"analysis": "No code evidence available.", "sources": []}}
        if reader is None or not state.get("repository"):
            raise ValueError("Authorized repository reader is required")
        return {"code_analysis": analyze_from_github(
            model, reader, identity, state["description"], state["repository"], paths)}

    def response(state):
        return {"draft": draft_response(
            model, state["title"], state["description"], state["diagnostic"],
            state["documentation"], state["code_analysis"])}

    graph = StateGraph(SupportState)
    for name, node in (("diagnostic", diagnostic), ("documentation", documentation),
                       ("code", code), ("response", response)):
        def traced(state, node=node, name=name):
            with operation("support." + name):
                return node(state)
        graph.add_node(name, traced)
    for source, target in zip(
        (START, "diagnostic", "documentation", "code", "response"),
        ("diagnostic", "documentation", "code", "response", END),
    ):
        graph.add_edge(source, target)
    return graph.compile()


def run_support(model, db, identity, title, description, reader=None,
                repository="", paths=None):
    if not title.strip() or not description.strip() or len(description) > 2000:
        raise ValueError("Ticket title and description are required; description max 2000 characters")
    paths = list(paths or [])
    if len(paths) > 5 or (paths and (reader is None or not repository)):
        raise ValueError("At most five paths and an authorized reader are required")
    with operation("support.workflow"):
        result = build_support_graph(model, db, identity, reader).invoke({
            "title": title, "description": description,
            "repository": repository, "paths": paths,
        })
    return result["draft"]
