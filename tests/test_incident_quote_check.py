import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import incident_quote_check as qc  # noqa: E402


def test_quotes_are_found_across_markup_and_typography_and_misses_are_listed():
    record = {
        "id": "I1",
        "what_happened": "The page says 'the client had already been told' and it's fine.",
        "documented_cause": "'a stale address list'",
    }
    page = qc.page_text("<p>The <b>client had already</b>\n been told</p><script>'x'</script>")
    out = qc.check(record, page)
    assert out == {"id": "I1", "quotes": 2, "found": 1, "not_found": ["a stale address list"]}
    assert qc.normal("It’s  “A” — B") == 'it\'s "a" - b'
