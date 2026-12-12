import re
from typing import TypedDict
import anthropic
import httpx
from langgraph.graph import END, StateGraph
from ..config import settings
from ..services.retrieve import retrieve
from .prompts import ANSWER, DIRECT_ANSWER, FALLBACK, GENERAL_ANSWER, GRADE_BATCH, REWRITE, ROUTE

_anthropic_client: anthropic.Anthropic | None = None


def _get_anthropic_client(api_key: str) -> anthropic.Anthropic:
    global _anthropic_client
    if _anthropic_client is None:
        _anthropic_client = anthropic.Anthropic(api_key=api_key)
    return _anthropic_client


def _extract_http_error(resp: httpx.Response) -> str:
    try:
        data = resp.json()
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                return err.get("message") or str(err)
            if err:
                return str(err)
    except Exception:
        pass
    return resp.text[:200]


def llm(system: str, user: str, max_tokens: int = 500) -> str:
    """Provider-agnostic LLM wrapper supporting Gemini, Groq, and Anthropic."""
    provider = settings.llm_provider.lower().strip()
    api_key = settings.resolved_llm_api_key().strip()
    if not api_key or api_key.startswith("your-"):
        raise RuntimeError(
            "LLM_API_KEY is not configured. Add a valid key in backend/.env."
        )

    if provider == "anthropic":
        client = _get_anthropic_client(api_key)
        msg = client.messages.create(
            model=settings.llm_model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return msg.content[0].text.strip()

    if provider == "gemini":
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.llm_model}:generateContent"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "maxOutputTokens": max(max_tokens, 256),
                "temperature": 0.2,
            },
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(
                url,
                headers={"x-goog-api-key": api_key},
                json=payload,
            )
            if resp.is_error:
                raise RuntimeError(
                    f"Gemini HTTP {resp.status_code}: {_extract_http_error(resp)}"
                )
            data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(
            p.get("text", "") for p in parts if not p.get("thought")
        ).strip()

    if provider == "groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}"}
        payload = {
            "model": settings.llm_model,
            "max_tokens": max_tokens,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            if resp.is_error:
                raise RuntimeError(
                    f"Groq HTTP {resp.status_code}: {_extract_http_error(resp)}"
                )
            data = resp.json()
        return data["choices"][0]["message"]["content"].strip()

    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")


class AgentState(TypedDict, total=False):
    question: str
    profile: dict
    history: str
    query: str
    route: str
    chunks: list
    sufficient: bool
    retries: int
    answer: str
    sources: list
    used_fallback: bool
    reasoning: list[str]
    confidence: str


def route_node(s: AgentState) -> dict:
    history = s.get("history", "")
    reply = llm(ROUTE, f"History:\n{history}\n\nMessage: {s['question']}", 10)
    route = "knowledge" if "KNOWLEDGE" in reply.upper() else "direct"
    reasoning = [f"Routed query as {route.upper()}"]
    return {
        "route": route,
        "query": s["question"],
        "retries": 0,
        "reasoning": reasoning,
        "used_fallback": False,
    }


def retrieve_node(s: AgentState) -> dict:
    chunks = retrieve(s["query"])
    reasoning = list(s.get("reasoning", []))
    reasoning.append(f"Retrieved {len(chunks)} candidate chunks for: '{s['query']}'")
    return {"chunks": chunks, "reasoning": reasoning}


def grade_node(s: AgentState) -> dict:
    candidates = [c for c in s.get("chunks", []) if c["distance"] <= settings.max_distance]
    reasoning = list(s.get("reasoning", []))

    if not candidates:
        reasoning.append("No chunks passed the cosine distance threshold")
        return {"chunks": [], "sufficient": False, "reasoning": reasoning}

    numbered = "\n\n".join(
        f"[{i + 1}] {c['text']}" for i, c in enumerate(candidates)
    )
    verdict = llm(
        GRADE_BATCH,
        f"Question: {s['query']}\n\nPassages:\n{numbered}",
        40,
    )

    if "NONE" in verdict.upper():
        kept = []
    else:
        nums = {int(m) for m in re.findall(r"\d+", verdict)}
        kept = [c for i, c in enumerate(candidates) if (i + 1) in nums]

    sufficient = len(kept) >= 1
    reasoning.append(
        f"Graded relevance: kept {len(kept)} of {len(candidates)} chunks "
        f"({'sufficient' if sufficient else 'insufficient'})"
    )
    return {"chunks": kept, "sufficient": sufficient, "reasoning": reasoning}


def rewrite_node(s: AgentState) -> dict:
    history = s.get("history", "")
    q = llm(REWRITE, f"History:\n{history}\n\nQuestion: {s['question']}", 60)
    retries = s.get("retries", 0) + 1
    reasoning = list(s.get("reasoning", []))
    reasoning.append(f"Rewrote search query (attempt {retries}): '{q}'")
    return {"query": q, "retries": retries, "reasoning": reasoning}


def generate_node(s: AgentState) -> dict:
    chunks = s["chunks"]
    context = "\n\n".join(
        f"[{i + 1}] ({c['meta']['title']}, {c['meta']['section']}) {c['text']}"
        for i, c in enumerate(chunks)
    )
    user = (
        f"Student profile: {s.get('profile', {})}\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {s['question']}"
    )
    answer = llm(ANSWER, user, 1000)

    # Validate citation numbers: drop any [n] that does not correspond to a retrieved chunk
    valid = {str(i + 1) for i in range(len(chunks))}
    answer = re.sub(
        r"\[(\d+)\]",
        lambda m: m.group(0) if m.group(1) in valid else "",
        answer,
    ).strip()

    sources = [
        {"n": i + 1, "chunk_id": c["id"], **c["meta"]}
        for i, c in enumerate(chunks)
    ]
    reasoning = list(s.get("reasoning", []))
    reasoning.append(f"Generated grounded answer with {len(sources)} source(s)")
    confidence = "high" if len(sources) >= 2 else "medium"
    return {
        "answer": answer,
        "sources": sources,
        "used_fallback": False,
        "reasoning": reasoning,
        "confidence": confidence,
    }


def direct_node(s: AgentState) -> dict:
    answer = llm(DIRECT_ANSWER, s["question"], 200)
    reasoning = list(s.get("reasoning", []))
    reasoning.append("Answered directly without knowledge-base retrieval")
    return {
        "answer": answer,
        "sources": [],
        "used_fallback": False,
        "reasoning": reasoning,
        "confidence": "direct",
    }


def fallback_node(s: AgentState) -> dict:
    reasoning = list(s.get("reasoning", []))
    if not settings.allow_general_fallback:
        reasoning.append("Insufficient KB evidence after retries; returned honest fallback")
        return {
            "answer": FALLBACK,
            "sources": [],
            "used_fallback": True,
            "reasoning": reasoning,
            "confidence": "low",
        }

    user = (
        f"Student profile: {s.get('profile', {})}\n\n"
        f"Conversation history:\n{s.get('history', '')}\n\n"
        f"Question: {s['question']}"
    )
    answer = llm(GENERAL_ANSWER, user, 900)
    reasoning.append("No matching local KB chunk; answered via general AI mentor mode")
    return {
        "answer": answer,
        "sources": [],
        "used_fallback": False,
        "reasoning": reasoning,
        "confidence": "general",
    }


def after_route(s: AgentState) -> str:
    return "retrieve" if s["route"] == "knowledge" else "direct"


def after_grade(s: AgentState) -> str:
    if s["sufficient"]:
        return "generate"
    return "rewrite" if s.get("retries", 0) < settings.max_retries else "fallback"


def build_agent():
    g = StateGraph(AgentState)
    for name, fn in [
        ("route", route_node),
        ("retrieve", retrieve_node),
        ("grade", grade_node),
        ("rewrite", rewrite_node),
        ("generate", generate_node),
        ("direct", direct_node),
        ("fallback", fallback_node),
    ]:
        g.add_node(name, fn)

    g.set_entry_point("route")
    g.add_conditional_edges(
        "route", after_route, {"retrieve": "retrieve", "direct": "direct"}
    )
    g.add_edge("retrieve", "grade")
    g.add_conditional_edges(
        "grade",
        after_grade,
        {"generate": "generate", "rewrite": "rewrite", "fallback": "fallback"},
    )
    g.add_edge("rewrite", "retrieve")
    for name in ("generate", "direct", "fallback"):
        g.add_edge(name, END)
    return g.compile()


agent = build_agent()
