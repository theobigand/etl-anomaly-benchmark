"""The fixed discovery rules and the capped seeded draw."""

from tools import gtfs_candidates as gc


def row(**kw):
    base = {
        "id": "mdb-1", "data_type": "gtfs", "status": "active", "redirect.id": "",
        "urls.authentication_type": "0", "urls.direct_download": "https://x/y.zip",
        "urls.license": "https://creativecommons.org/licenses/by/4.0/", "provider": "A",
        "location.country_code": "DE",
    }  # fmt: skip
    return {**base, **kw}


def test_each_rule_excludes_with_its_own_reason():
    assert gc.decide(row())[0] == "include"
    assert "not active" in gc.decide(row(status="deprecated"))[1]
    assert "not active" in gc.decide(row(**{"redirect.id": "mdb-2"}))[1]
    assert "authentication" in gc.decide(row(**{"urls.authentication_type": "2"}))[1]
    assert "no licence" in gc.decide(row(**{"urls.license": ""}))[1]
    assert "not a recognised" in gc.decide(row(**{"urls.license": "https://example.com/terms"}))[1]
    assert "country" in gc.decide(row(**{"location.country_code": "FR"}))[1]
    assert "not a static" in gc.decide(row(data_type="gtfs_rt"))[1]


def test_draw_keeps_one_feed_per_provider_and_caps_each_country():
    rows = [row(id=f"d{i}", provider=f"P{i}") for i in range(10)]
    rows += [
        row(id="dup", provider="P0"),
        row(id="fr", provider="Q", **{"location.country_code": "FR"}),
    ]
    rows += [row(id=f"s{i}", provider=f"S{i}", **{"location.country_code": "SE"}) for i in range(3)]
    log, chosen = gc.draw(rows, seed=1, count=20, cap=4)
    countries = [c["location.country_code"] for c in chosen]
    assert countries.count("DE") == 4 and countries.count("SE") == 3 and "FR" not in countries
    assert len({c["provider"] for c in chosen}) == len(chosen)
    assert [r for r in log if r["id"] == "dup"][0]["reason"].startswith("provider already")
    assert gc.draw(rows, 1, 20, 4)[1] == chosen  # same seed, same draw
