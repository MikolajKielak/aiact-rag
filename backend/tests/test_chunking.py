import pytest

from aiact_rag.chunking import make_chunks


@pytest.mark.parametrize("strategy", ["structural", "fixed", "unit"])
def test_chunks_have_unique_ids_and_stay_within_one_provision(corpus, strategy):
    chunks = make_chunks(corpus, strategy)
    assert len({c.id for c in chunks}) == len(chunks)
    texts = {u.id: " ".join(u.text.split()) for u in corpus}
    for c in chunks:
        for line in c.body.split("\n"):  # every line of a chunk comes from its own provision
            assert " ".join(line.split()) in texts[c.unit_id]


def test_structural_citations_are_precise(corpus):
    cites = {c.citation for c in make_chunks(corpus, "structural")}
    assert "Article 99(3)" in cites
    assert "Article 3, point (4)" in cites
    assert "Annex III, point 1." in cites
    assert "Recital 12" in cites


def test_each_definition_is_its_own_structural_chunk(corpus):
    chunks = {c.citation: c for c in make_chunks(corpus, "structural") if c.unit_id == "art_3"}
    assert list(chunks) == [f"Article 3, point ({n})" for n in range(1, 69)]
    assert chunks["Article 3, point (4)"].body.startswith("(4) ‘deployer’ means")
    assert "\n" in chunks["Article 3, point (49)"].body  # sub-points (a)–(d) stay with 'serious incident'


def test_fixed_chunks_respect_size(corpus):
    chunks = make_chunks(corpus, "fixed", size=100, overlap=20)
    assert max(len(c.body.split()) for c in chunks) <= 100


def test_unknown_strategy():
    with pytest.raises(ValueError):
        make_chunks([], "nope")
