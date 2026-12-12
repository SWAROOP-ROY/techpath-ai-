from app.services.ingest import split_text


def test_split_text_produces_overlapping_readable_chunks():
    sentence = "Cloud engineers use Linux, networking, and Docker containers. "
    text = sentence * 30
    chunks = split_text(text, size=200, overlap=40)
    assert len(chunks) > 3
    assert all(len(c) > 40 for c in chunks)
    # Overlap means adjacent chunks share trailing/leading characters
    assert chunks[0][-20:] in chunks[1] or chunks[1][:20] in chunks[0]


def test_split_text_ignores_tiny_fragments():
    assert split_text("Too short.") == []
