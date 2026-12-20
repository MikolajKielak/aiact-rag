from aiact_rag.generate import REFUSAL, count_invalid_citations, is_refusal, parse_citations


def test_parse_citations_formats():
    text = "Fines reach EUR 35 000 000 [S2]. See also [S1][S3] and [S3, S4]; bogus [S9]."
    assert parse_citations(text, 4) == [2, 1, 3, 4]
    assert count_invalid_citations(text, 4) == 1


def test_refusal_detection():
    assert is_refusal(REFUSAL)
    assert is_refusal("Sorry. " + REFUSAL.lower())
    assert not is_refusal("The fine is 7 % of turnover [S1].")
