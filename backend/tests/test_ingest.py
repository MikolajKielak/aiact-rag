import re
from collections import Counter


def test_parses_all_provision_types(mini_units):
    assert [u.id for u in mini_units] == ["rct_1", "art_4", "art_5", "anx_III"]


def test_article_paragraphs_points_and_metadata(mini_units):
    art5 = next(u for u in mini_units if u.id == "art_5")
    assert art5.title == "Prohibited AI practices"
    assert art5.chapter == "Chapter I – General provisions"
    assert [p.label for p in art5.parts] == ["1", "2"]
    lines = art5.parts[0].text.split("\n")
    assert lines[1] == "(a) subliminal techniques causing significant harm;"
    assert lines[2] == "  (i) a nested sub-point;"  # nested points are indented
    assert "10^25" in art5.parts[0].text  # exponents survive
    assert art5.url.endswith("#art_5")


def test_single_paragraph_article(mini_units):
    art4 = next(u for u in mini_units if u.id == "art_4")
    assert len(art4.parts) == 1 and "AI literacy" in art4.text


def test_footnotes_removed_and_recital_number_stripped(mini_units):
    rct = mini_units[0]
    assert rct.text == "The purpose of this Regulation is to improve the internal market."
    assert all("footnote" not in u.text for u in mini_units)


def test_annex_parts(mini_units):
    anx = mini_units[-1]
    assert anx.title == "High-risk AI systems referred to in Article 6(2)"
    assert [p.label for p in anx.parts] == ["1.", "2.", "3."]
    assert anx.parts[0].text.startswith("High-risk AI systems are")  # intro kept with first point


def test_three_column_annex_rows_keep_their_text(mini_units):
    """Annexes I, VII and XI put an empty indent cell before label | content."""
    assert mini_units[-1].parts[2].text == "3. Directive 2006/42/EC on machinery ( OJ L 157 );"


def test_no_part_of_the_corpus_is_cut_off_after_its_number(corpus):
    for u in corpus:
        for p in u.parts:
            last = p.text.split("\n")[-1].strip()
            assert not re.fullmatch(r"\(?\w{1,5}\)|\d+(\.\d+)*\.", last), f"{u.id}: '{last}' has no text"


def test_full_corpus_counts(corpus):
    counts = Counter(u.type for u in corpus)
    assert counts == {"recital": 180, "article": 113, "annex": 13}
    assert len({u.id for u in corpus}) == len(corpus)
