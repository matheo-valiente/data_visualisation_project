"""Tests of src/work_conditions.py on small tables where we know the answer."""

import pandas as pd

from src import analysis, work_conditions as wc


def make_salaries():
    rows = []
    for group, setting, salaries in [
        ("France", "In-person", [40_000, 50_000]),
        ("France", "Remote", [60_000, 80_000]),
        ("EU", "In-person", [50_000, 60_000]),
        ("EU", "Remote", [70_000]),
    ]:
        for salary in salaries:
            rows.append({"group": group, "WorkSetting": setting, "SalaryEUR": salary})
    return pd.DataFrame(rows)


def make_by_setting(min_n=2):
    data = make_salaries()
    return analysis.compare_groups(
        {name: data[data["group"] == name] for name in ["France", "EU"]}, "WorkSetting", min_n=min_n)


def test_premium_table_compares_with_the_reference():
    table = wc.premium_table(make_by_setting(), "WorkSetting", "In-person").set_index("group")
    assert table.loc["France", "premium_percent"] == (70_000 / 45_000 - 1) * 100
    assert set(table.index) == {"France", "EU"}
    assert "In-person" not in set(table["WorkSetting"])      # the reference has no premium


def test_premium_is_not_reliable_when_a_group_is_small():
    table = wc.premium_table(make_by_setting(min_n=2), "WorkSetting", "In-person").set_index("group")
    assert table.loc["France", "reliable"]
    assert not table.loc["EU", "reliable"]                    # one remote salary only


def test_only_reliable_categories():
    shown, kept, hidden = wc.only_reliable_categories(make_by_setting(min_n=2), "WorkSetting", "France")
    assert kept == ["In-person", "Remote"] and hidden == []
    shown, kept, hidden = wc.only_reliable_categories(make_by_setting(min_n=3), "WorkSetting", "France")
    assert kept == [] and set(hidden) == {"In-person", "Remote"}


def test_share_of():
    series = pd.DataFrame({"WorkSetting": ["Remote", "Remote", "In-person", None]})
    assert wc.share_of(series, "WorkSetting", "Remote") == 2 / 3 * 100
    assert wc.share_of(pd.DataFrame({"WorkSetting": [None]}), "WorkSetting", "Remote") is None


def test_evolution_of_choice():
    old = pd.Series(["Remote", "Remote", "In-person", "In-person"])
    new = pd.Series(["Remote", "Remote", "Remote", "In-person"])
    table = wc.evolution_of_choice(old, new, 2025, 2026, ["In-person", "Remote"]).set_index("answer")
    assert table.loc["Remote", "percent_2025"] == 50
    assert table.loc["Remote", "percent_2026"] == 75
    assert table.loc["Remote", "change_points"] == 25
    assert not table.loc["Remote", "reliable"]                # 4 answers only

def test_evolution_of_choice_when_nobody_answered_one_year():
    # Nobody answered in 2025 (for example with very narrow filters): no crash,
    # n = 0, share 0% in 2025, and the rows are marked as not reliable
    old = pd.Series([None, None])
    new = pd.Series(["Remote", "In-person"])
    table = wc.evolution_of_choice(old, new, 2025, 2026, ["In-person", "Remote"]).set_index("answer")
    assert (table["n_2025"] == 0).all()
    assert (table["percent_2025"] == 0).all()
    assert table.loc["Remote", "percent_2026"] == 50
    assert not table["reliable"].any()

def test_premium_table_keeps_its_columns_when_empty():
    # The reference answer is missing: the table is empty but still has its columns
    premium = wc.premium_table(make_by_setting(), "WorkSetting", "Not an answer")
    assert premium.empty
    assert {"WorkSetting", "reliable"} <= set(premium.columns)


def test_senior_share_by():
    df = pd.DataFrame({
        "WorkSetting": ["Remote", "Remote", "Remote", "Remote", "In-person", "In-person"],
        "ExperienceLevel": ["20+ years", "11-20 years", "3-5 years", None, "0-2 years", "11-20 years"],
    })
    table = wc.senior_share_by(df, "WorkSetting", ["Remote", "In-person", "Free choice"]).set_index("answer")
    assert table.loc["Remote", "n"] == 3                      # the missing level is not counted
    assert table.loc["Remote", "senior_percent"] == 2 / 3 * 100
    assert table.loc["In-person", "senior_percent"] == 50
    assert table.loc["Free choice", "n"] == 0                 # nobody: no share, no crash
    assert pd.isna(table.loc["Free choice", "senior_percent"])
    assert not table["reliable"].any()
