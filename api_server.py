import os
import sys
import traceback
from typing import Any, Dict, List, Optional

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
KB_DIR = os.path.join(CURRENT_DIR, "knowledge_base")
SCR_DIR = os.path.join(KB_DIR, "scr")
ALT_SCR_DIR = os.path.join(CURRENT_DIR, "scr")

for path in (CURRENT_DIR, KB_DIR, SCR_DIR, ALT_SCR_DIR):
    if os.path.isdir(path) and path not in sys.path:
        sys.path.insert(0, path)

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from parser import load_characters_from_markdown
from graph import build_graph
from search import (
    create_database,
    find_character,
    hybrid_search,
    graph_relation_search,
)
from rag import get_context, ask_model


app = FastAPI(
    title="Knowledge Base API (Anime & Video Games)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    query: str
    include_context: bool = False


class StateHolder:
    ready: bool = False
    error: Optional[str] = None
    graph: Any = None
    collection: Any = None
    characters: List[Dict[str, Any]] = []


state = StateHolder()


def _serialize_character(character: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": character.get("id") or character.get("filename") or character.get("name", ""),
        "name": character.get("name", "Без имени"),
        "aliases": character.get("aliases", []),
        "work": character.get("work", ""),
        "gender": character.get("gender", ""),
        "age": character.get("age", ""),
        "race": character.get("race", ""),
        "role": character.get("role", ""),
        "origin": character.get("origin", ""),
        "status": character.get("status", ""),
        "abilities": character.get("abilities", ""),
        "weapons": character.get("weapons", ""),
        "faction": character.get("faction", ""),
        "location": character.get("location", ""),
        "relatives": character.get("relatives", ""),
        "familiar": character.get("familiar", ""),
        "associates": character.get("associates", ""),
        "body": character.get("body", ""),
        "filename": character.get("filename", ""),
    }


def _serialize_graph(
    mode: str = "characters",
    max_nodes: int = 100,
    character_name: Optional[str] = None,
) -> Dict[str, Any]:
    full_graph = state.graph
    if full_graph is None:
        return {"nodes": [], "edges": [], "total_nodes": 0, "total_edges": 0}

    if mode == "characters":
        nodes_to_keep = [
            n for n, d in full_graph.nodes(data=True)
            if d.get("type") == "персонаж"
        ]
    elif mode == "characters_and_works":
        nodes_to_keep = [
            n for n, d in full_graph.nodes(data=True)
            if d.get("type") in ("персонаж", "произведение")
        ]
    elif mode == "neighborhood":
        if not character_name:
            nodes_to_keep = []
        else:
            target_id = None
            for n, d in full_graph.nodes(data=True):
                if d.get("type") == "персонаж" and str(d.get("name", n)) == character_name:
                    target_id = n
                    break
            if target_id is None:
                nodes_to_keep = []
            else:
                neighbors = (
                    set(full_graph.neighbors(target_id))
                    | set(full_graph.predecessors(target_id))
                    | {target_id}
                )
                nodes_to_keep = list(neighbors)
    else:
        nodes_to_keep = list(full_graph.nodes())

    nodes_to_keep = nodes_to_keep[:max_nodes]
    sub = full_graph.subgraph(nodes_to_keep).copy()

    nodes = [
        {
            "id": str(node_id),
            "name": str(data.get("name", node_id)),
            "type": str(data.get("type", "unknown")),
        }
        for node_id, data in sub.nodes(data=True)
    ]

    edges = [
        {
            "source": str(src),
            "target": str(dst),
            "relation": str(data.get("relation", "")),
        }
        for src, dst, data in sub.edges(data=True)
    ]

    return {
        "nodes": nodes,
        "edges": edges,
        "total_nodes": full_graph.number_of_nodes(),
        "total_edges": full_graph.number_of_edges(),
    }


@app.on_event("startup")
def startup_event():
    try:
        state.characters = load_characters_from_markdown()
        state.graph = build_graph()
        state.collection, loaded_chars = create_database()
        if loaded_chars:
            state.characters = loaded_chars
        state.ready = True
        state.error = None
    except Exception:
        state.ready = False
        state.error = traceback.format_exc()


@app.get("/health")
def health():
    return {
        "status": "ok" if state.ready else "degraded",
        "ready": state.ready,
        "characters_count": len(state.characters),
        "error": state.error,
    }


@app.get("/characters")
def get_characters(q: Optional[str] = Query(default=None), limit: int = Query(default=5, ge=1, le=50)):
    if not state.ready:
        raise HTTPException(status_code=503, detail=state.error or "База знаний ещё не загружена")

    if not q or not q.strip():
        return {
            "items": [_serialize_character(c) for c in state.characters],
            "total": len(state.characters),
        }

    exact = find_character(q, state.characters)
    results = hybrid_search(state.collection, state.characters, q, count=limit)
    items = []
    for item in results:
        char_obj = item.get("character", {})
        serialized = _serialize_character(char_obj)
        serialized["scores"] = {
            "final": item.get("final_score", 0),
            "keyword": item.get("keyword_score", 0),
            "semantic": item.get("semantic_score", 0),
        }
        items.append(serialized)

    return {
        "exact_match": _serialize_character(exact) if exact else None,
        "items": items,
        "total": len(items),
    }


@app.get("/characters/{name}/relations")
def get_character_relations(name: str):
    if not state.ready:
        raise HTTPException(status_code=503, detail=state.error or "База знаний ещё не загружена")

    character = find_character(name, state.characters)
    if not character:
        raise HTTPException(status_code=404, detail="Персонаж не найден")

    relations = graph_relation_search(state.graph, character)
    return {
        "character": _serialize_character(character),
        "relations": relations,
    }


@app.get("/graph")
def get_graph_data(
    mode: str = Query(default="characters"),
    max_nodes: int = Query(default=100, ge=10, le=500),
    character: Optional[str] = Query(default=None),
):
    if not state.ready:
        raise HTTPException(status_code=503, detail=state.error or "База знаний ещё не загружена")

    return _serialize_graph(mode=mode, max_nodes=max_nodes, character_name=character)


@app.post("/ask")
def ask_rag(payload: AskRequest):
    if not state.ready:
        raise HTTPException(status_code=503, detail=state.error or "База знаний ещё не загружена")

    if not payload.query or not payload.query.strip():
        raise HTTPException(status_code=400, detail="Пустой запрос")

    context = get_context(state.collection, state.characters, state.graph, payload.query)
    try:
        answer = ask_model(payload.query, context)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Ошибка LLM: {exc}")

    response: Dict[str, Any] = {"answer": answer}
    if payload.include_context:
        response["context"] = context
    return response
