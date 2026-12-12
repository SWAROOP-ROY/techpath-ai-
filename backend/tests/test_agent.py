from app.agent import graph as agent_graph


def test_agent_direct_small_talk(monkeypatch):
    monkeypatch.setattr(agent_graph, "llm", lambda system, user, max_tokens=500: (
        "DIRECT" if "Classify" in system else "Hello! Ask me anything about IT careers."
    ))
    state = agent_graph.agent.invoke(
        {"question": "hello", "profile": {}, "history": ""}
    )
    assert state["route"] == "direct"
    assert state["sources"] == []
    assert "IT careers" in state["answer"]


def test_agent_grounded_answer_and_citation_validation(monkeypatch):
    fake_chunks = [
        {
            "id": "doc1-0",
            "text": "A BCA is sufficient for a cloud career if paired with Linux and networking.",
            "meta": {"title": "Cloud Guide", "section": "sec.1", "category": "Cloud"},
            "distance": 0.21,
        },
        {
            "id": "doc1-1",
            "text": "AWS Certified Cloud Practitioner is a common starting certification.",
            "meta": {"title": "Cloud Guide", "section": "sec.2", "category": "Cloud"},
            "distance": 0.28,
        },
    ]
    monkeypatch.setattr(agent_graph, "retrieve", lambda q: fake_chunks)

    def fake_llm(system, user, max_tokens=500):
        if "Classify" in system:
            return "KNOWLEDGE"
        if "judge passage relevance" in system:
            return "1, 2"
        # Intentionally include an invalid [9] citation to test stripping (TC-D6)
        return "Yes, BCA is enough with Linux [1] and AWS Cloud Practitioner [2][9]."

    monkeypatch.setattr(agent_graph, "llm", fake_llm)
    state = agent_graph.agent.invoke(
        {"question": "Is BCA enough for cloud?", "profile": {"class_std": "BCA"}, "history": ""}
    )
    assert "[1]" in state["answer"]
    assert "[2]" in state["answer"]
    assert "[9]" not in state["answer"]
    assert len(state["sources"]) == 2
    assert state["used_fallback"] is False


def test_agent_rewrite_and_honest_fallback(monkeypatch):
    calls = {"retrieve": 0, "rewrite": 0}

    def fake_retrieve(q):
        calls["retrieve"] += 1
        return [
            {
                "id": "x-0",
                "text": "Irrelevant text",
                "meta": {"title": "Other", "section": "full", "category": "Other"},
                "distance": 0.90,  # exceeds max_distance=0.65
            }
        ]

    def fake_llm(system, user, max_tokens=500):
        if "Classify" in system:
            return "KNOWLEDGE"
        if "Rewrite" in system:
            calls["rewrite"] += 1
            return f"rewritten query {calls['rewrite']}"
        if "general knowledge" in system:
            return "Here is general advice on that topic."
        return "NO"

    monkeypatch.setattr(agent_graph, "retrieve", fake_retrieve)
    monkeypatch.setattr(agent_graph, "llm", fake_llm)

    # Strict fallback when allow_general_fallback=False
    monkeypatch.setattr(agent_graph.settings, "allow_general_fallback", False)
    strict_state = agent_graph.agent.invoke(
        {"question": "What is the weather in Mars?", "profile": {}, "history": ""}
    )
    assert calls["rewrite"] == 2
    assert calls["retrieve"] == 3  # initial + 2 retries
    assert strict_state["used_fallback"] is True
    assert "could not find reliable information" in strict_state["answer"].lower()

    # Open general-mentor answer when allow_general_fallback=True
    calls["retrieve"] = 0
    calls["rewrite"] = 0
    monkeypatch.setattr(agent_graph.settings, "allow_general_fallback", True)
    open_state = agent_graph.agent.invoke(
        {"question": "How do I learn English?", "profile": {}, "history": ""}
    )
    assert open_state["used_fallback"] is False
    assert open_state["confidence"] == "general"
    assert "general advice" in open_state["answer"].lower()
