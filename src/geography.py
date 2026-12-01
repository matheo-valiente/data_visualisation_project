"""
Axis 1 - Geography: logic without Streamlit.

Part 1: tables (who earns what, country by country)
Part 2: the one chart that does not exist yet in src/charts.py (box plot)

The other charts (map, ranking, dumbbell) come from src/charts.py.
"""

import pandas as pd
import plotly.graph_objects as go

from src import analysis
from src.config import COLOR_COMPARE, COLOR_FOCUS, FOCUS_COUNTRY, MIN_RESPONDENTS
from src.charts import apply_style

COUNTRY_COLUMNS = ["Country", "ISO3", "Continent"]


# ---------------------------------------------------------------------------
# Part 1 - Tables
# ---------------------------------------------------------------------------
def country_table(df, min_n=MIN_RESPONDENTS):
    """
    Median salary of each country, with its ISO3 code and continent.
    Columns: Country, ISO3, Continent, n, median, q1, q3, reliable.
    """
    table = analysis.median_by_group(df, "Country", min_n=min_n)
    info = df[COUNTRY_COLUMNS].drop_duplicates("Country")
    table = table.merge(info, on="Country", how="left")
    table["Country"] = table["Country"].astype(str)
    return table[COUNTRY_COLUMNS + ["n", "median", "q1", "q3", "reliable"]]


def keep_continents(table, continents, always=FOCUS_COUNTRY):
    """
    Keep the countries of the chosen continents (empty list = all of them).
    France is always kept, so it can be read next to the others.
    """
    if not continents:
        return table
    return table[table["Continent"].isin(continents) | (table["Country"] == always)]


def reliable_only(table):
    """Countries with enough respondents (see MIN_RESPONDENTS)."""
    return table[table["reliable"]]


def rank_of(table, country=FOCUS_COUNTRY, value="median"):
    """
    Rank of a country among the reliable ones (1 = highest median).
    Returns (rank, number of countries), or (None, number) if the country is not reliable.
    """
    table = reliable_only(table).sort_values(value, ascending=False).reset_index(drop=True)
    positions = table.index[table["Country"] == country]
    if len(positions) == 0:
        return None, len(table)
    return int(positions[0]) + 1, len(table)


def continent_table(df, min_n=MIN_RESPONDENTS):
    """Median salary of each continent (countries are not weighted: respondents are)."""
    return analysis.median_by_group(df, "Continent", min_n=min_n)


def quartile_table(groups):
    """
    Number of respondents and quartiles of several populations.
    groups is a dict {label: DataFrame}. Columns: group, n, q1, median, q3.
    """
    rows = []
    for label, df in groups.items():
        summary = analysis.salary_summary(df)
        rows.append({"group": label, "n": summary["n"], "q1": summary["q1"],
                     "median": summary["median"], "q3": summary["q3"]})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Part 2 - Chart
# ---------------------------------------------------------------------------
def box_salaries(groups, colors, value="SalaryEUR"):
    """
    One horizontal box plot per population: the box is the middle 50% of the salaries,
    the line is the median. groups is a dict {label: DataFrame}.
    """
    fig = go.Figure()
    for label, df in groups.items():
        fig.add_trace(go.Box(
            x=df[value], name=f"{label} (n = {len(df):,})",
            marker_color=colors.get(label, COLOR_COMPARE if label != FOCUS_COUNTRY else COLOR_FOCUS),
            boxpoints=False, orientation="h",
            hovertemplate="%{x:,.0f} €<extra></extra>",
        ))
    fig.update_xaxes(title="Salary (€ per year)", rangemode="tozero")
    fig.update_yaxes(title=None)
    fig.update_layout(showlegend=False)
    return apply_style(fig, height=max(240, 110 * len(groups) + 80))
