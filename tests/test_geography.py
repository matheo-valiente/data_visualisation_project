"""Tests of src/geography.py on small tables where we know the answer."""

import pandas as pd

from src import geography


def make_salaries():
    rows = []
    for country, iso, continent, salaries in [
        ("France", "FRA", "Europe", [40_000, 50_000, 60_000]),
        ("Germany", "DEU", "Europe", [60_000, 70_000, 80_000]),
        ("India", "IND", "Asia", [10_000, 20_000, 30_000]),
        ("Chile", "CHL", "South America", [30_000]),
    ]:
        for salary in salaries:
            rows.append({"Country": country, "ISO3": iso, "Continent": continent, "SalaryEUR": salary})
    return pd.DataFrame(rows)


def test_country_table_has_codes_and_reliability():
    table = geography.country_table(make_salaries(), min_n=3).set_index("Country")
    assert table.loc["Germany", "median"] == 70_000
    assert table.loc["Germany", "ISO3"] == "DEU"
    assert table.loc["India", "Continent"] == "Asia"
    assert table.loc["Germany", "reliable"]
    assert not table.loc["Chile", "reliable"]          # one respondent only


def test_rank_of_ignores_unreliable_countries():
    table = geography.country_table(make_salaries(), min_n=3)
    assert geography.rank_of(table) == (2, 3)           # Germany > France > India, Chile hidden


def test_rank_of_country_not_reliable():
    table = geography.country_table(make_salaries(), min_n=3)
    assert geography.rank_of(table, country="Chile") == (None, 3)


def test_keep_continents_always_keeps_france():
    table = geography.country_table(make_salaries(), min_n=1)
    kept = geography.keep_continents(table, ["Asia"])
    assert set(kept["Country"]) == {"India", "France"}
    assert len(geography.keep_continents(table, [])) == len(table)   # empty = everything


def test_continent_table():
    table = geography.continent_table(make_salaries(), min_n=3).set_index("Continent")
    assert table.loc["Europe", "n"] == 6
    assert table.loc["Europe", "median"] == 60_000


def test_quartile_table():
    data = make_salaries()
    table = geography.quartile_table({"France": data[data["Country"] == "France"]})
    assert table.loc[0, "n"] == 3
    assert table.loc[0, "median"] == 50_000


def test_box_salaries_has_one_box_per_group():
    data = make_salaries()
    fig = geography.box_salaries({"France": data[data["Country"] == "France"],
                                  "Germany": data[data["Country"] == "Germany"]}, {})
    assert len(fig.data) == 2
