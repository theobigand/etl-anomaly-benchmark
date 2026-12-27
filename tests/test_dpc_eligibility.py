import datetime as dt

from tools import dpc_eligibility as dp

DAY = dt.date(2020, 7, 29)


def test_a_note_is_split_by_region_and_only_fault_words_count():
    text = (
        "data,note\n2020-07-30T17:00:00,"
        '"La Regione Lazio riporta un ricalcolo. La Regione Emilia Romagna: eliminati 4 casi '
        'duplicati. Si corregge: n. corretto 29.599"\n'
    )
    ((day, region, part),) = dp.fault_notes(text)
    assert (day, region) == (dt.date(2020, 7, 30), "Emilia-Romagna")
    assert dp.number(dp.CORRECTED.search(part).group(1)) == 29599


def test_marks_need_a_note_and_a_value_that_was_wrong():
    first = {"Lazio": {"totale_casi": 10}, "Molise": {"totale_casi": 5}}
    newest = {"Lazio": {"totale_casi": 9}, "Molise": {"totale_casi": 4}}
    notes = [(DAY + dt.timedelta(days=2), "Lazio", "errore")]
    found = dp.marks(notes, {DAY: (first, newest)})
    assert [(m["region"], m["route"]) for m in found] == [("Lazio", "restated")]


def test_a_stated_correction_marks_the_previous_day():
    first = {"Lazio": {"totale_casi": 10, "deceduti": 1}}
    notes = [(DAY + dt.timedelta(days=1), "Lazio", "errore, n corretto 8")]
    (mark,) = dp.marks(notes, {DAY: (first, first)})
    assert mark["route"] == "stated" and mark["corrected"] == 8


def test_a_version_published_with_semicolons_reads_like_any_other():
    text = "denominazione_regione;totale_casi;deceduti\nLazio;10;1\n"
    assert dp.table(text)["Lazio"]["totale_casi"] == 10
