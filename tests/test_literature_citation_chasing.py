from tools import literature_citation_chasing as lc


def test_aggregate_counts_distinct_seeds_and_drops_self_links():
    links = {"A": ["X", "X", "Y", "A"], "B": ["X", "Y"], "C": ["X", "Z"], "D": ["Y"]}
    assert lc.aggregate(links, 3) == [("X", 3), ("Y", 3)]
    assert lc.aggregate(links, 4) == []
    assert lc.aggregate({"A": ["A", "A", "A"]}, 1) == []


def test_aggregate_orders_by_count_then_identifier():
    links = {"A": ["W2", "W1"], "B": ["W2", "W1"], "C": ["W2"]}
    assert lc.aggregate(links, 2) == [("W2", 3), ("W1", 2)]


def test_short_keeps_the_last_path_segment():
    assert lc.short("https://openalex.org/W123") == "W123"
    assert lc.short("W9") == "W9"
