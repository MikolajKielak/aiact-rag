from aiact_rag.evaluation import contains, load_questions


def test_gold_set_is_consistent_with_the_law(corpus):
    """Every gold provision exists, and the first phrase of each key-fact group
    is literally present in the gold provisions (so the answer key is grounded)."""
    by_id = {u.id: u for u in corpus}
    questions = load_questions()
    assert len({q.id for q in questions}) == len(questions)
    for q in questions:
        assert q.answerable == bool(q.gold_units)
        text = " ".join(by_id[g].text for g in q.gold_units)
        for group in q.key_facts:
            assert contains(text, group[0]), f"{q.id}: '{group[0]}' not in {q.gold_units}"
