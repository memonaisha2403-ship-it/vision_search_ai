from services.object_vocabulary import CANDIDATE_VOCABULARY, FAST_VOCABULARY, normalize_query_terms
from services.grounding_dino_service import chunk_labels


def test_catalog_has_more_than_500_unique_labels():
    assert len(CANDIDATE_VOCABULARY) >= 500
    assert len(CANDIDATE_VOCABULARY) == len(set(CANDIDATE_VOCABULARY))
    assert len(FAST_VOCABULARY) >= 80
    assert set(FAST_VOCABULARY).issubset(set(CANDIDATE_VOCABULARY))


def test_chunk_labels_respects_prompt_budget():
    chunks = chunk_labels([f'object {index}' for index in range(1207)], 12)
    assert len(chunks) == 101
    assert all(1 <= len(chunk) <= 12 for chunk in chunks)
    assert sum(map(len, chunks)) == 1207


def test_query_normalization_multilingual_aliases_and_plural():
    assert normalize_query_terms('Find mice and keyboards') == ['mouse', 'keyboard']
    assert normalize_query_terms('માઉસ અને લેપટોપ') == ['mouse', 'laptop']
    assert normalize_query_terms('माउस और बोतल') == ['mouse', 'water bottle']


def test_catalog_matching_respects_word_boundaries():
    assert 'table' not in normalize_query_terms('vegetable')
