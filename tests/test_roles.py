"""Tests for the role-family and role salary tables."""

import pandas as pd
import pytest

from src import roles


def test_role_table_summarizes_salaries_and_reliability():
    data = pd.DataFrame({
        "RoleGroup": ["Developer", "Developer", "Management", "Management"],
        "SalaryEUR": [40_000, 60_000, 80_000, 100_000],
    })

    table = roles.role_table(data, "RoleGroup", min_n=2).set_index("RoleGroup")

    assert table.loc["Developer", ["n", "median", "q1", "q3"]].tolist() == [
        2, 50_000, 45_000, 55_000,
    ]
    assert table["reliable"].all()


def test_keep_reliable_can_limit_to_one_population():
    table = pd.DataFrame({
        "group": ["France", "France", "EU"],
        "RoleGroup": ["Developer", "Management", "Developer"],
        "reliable": [True, False, True],
    })

    result = roles.keep_reliable(table, "France")

    assert result[["group", "RoleGroup"]].values.tolist() == [["France", "Developer"]]


def test_top_roles_sorts_and_rejects_negative_count():
    table = pd.DataFrame({"Role": ["Junior", "Senior"], "median": [40_000, 90_000]})

    assert roles.top_roles(table, 1)["Role"].tolist() == ["Senior"]
    with pytest.raises(ValueError, match="non-negative"):
        roles.top_roles(table, -1)
