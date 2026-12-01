"""
Axis 5 - Work conditions: logic without Streamlit.

Company size, work setting (remote / hybrid / in-person), employment status and
sector. The tables are small, the charts come from src/charts.py.
"""

import pandas as pd

from src import analysis
from src.config import MIN_RESPONDENTS

# Order of the answers (from the smallest company, from the most in-person setting)
ORG_SIZE_ORDER = ["Just me", "1-19", "20-99", "100-499", "500-999", "1,000-4,999",
                  "5,000-9,999", "10,000+"]
WORK_SETTING_ORDER = ["In-person", "Hybrid, mostly in-person", "Hybrid, mostly remote",
                      "Free choice", "Remote"]
SENIOR_LEVELS = ["11-20 years", "20+ years"]


def only_reliable_categories(table, category, group):
    """
    Keep the categories that have enough respondents in one group (for example France).
    Returns the table, the kept categories (in the order of the table) and the hidden ones.
    """
    rows = table[table["group"] == group]
    kept = rows.loc[rows["reliable"], category].astype(str).tolist()
    hidden = rows.loc[~rows["reliable"], category].astype(str).tolist()
    return table[table[category].astype(str).isin(kept)], kept, hidden


def premium_table(by_category, category, reference):
    """
    Premium of each category over a reference category, group by group, in %.
    by_category comes from analysis.compare_groups. Example: median salary of the
    remote workers compared with the in-person workers, in France and in the EU.
    Columns: group, category, n, median, premium_percent, reliable.
    A premium is reliable only if the category AND the reference have enough respondents.
    """
    rows = []
    for group, data in by_category.groupby("group", sort=False):
        data = data.assign(**{category: data[category].astype(str)}).set_index(category)
        if reference not in data.index:
            continue
        base = data.loc[reference]
        for answer, row in data.iterrows():
            if answer == reference:
                continue
            rows.append({
                "group": group, category: answer, "n": int(row["n"]), "median": row["median"],
                "premium_percent": analysis.gap_percent(row["median"], base["median"]),
                "reliable": bool(row["reliable"] and base["reliable"]),
            })
    # Same columns even when there is no row, so the pages can always filter on them
    return pd.DataFrame(rows, columns=["group", category, "n", "median", "premium_percent", "reliable"])


def share_of(df, column, answer):
    """Share (in %) of the people who answered the question that chose one answer."""
    answered = df[column].dropna()
    if answered.empty:
        return None
    return (answered.astype(str) == answer).mean() * 100


def senior_share_by(df, column, answers):
    """
    Share (in %) of experienced respondents (11 years or more) for each answer of a question.
    Example: are the remote workers more experienced than the in-person workers?
    Columns: answer, n, senior_percent, reliable.
    """
    rows = []
    for answer in answers:
        levels = df.loc[df[column].astype(str) == answer, "ExperienceLevel"].dropna()
        share = levels.isin(SENIOR_LEVELS).mean() * 100 if len(levels) > 0 else None
        rows.append({"answer": answer, "n": len(levels), "senior_percent": share,
                     "reliable": len(levels) >= MIN_RESPONDENTS})
    return pd.DataFrame(rows)


def evolution_of_choice(series_old, series_new, old_year, new_year, order):
    """
    Share of each answer of a single-choice question in two years, and the change in
    percentage points. Same columns as analysis.evolution_of_shares, so it can be drawn
    with charts.dumbbell_years(..., prefix="percent", unit="%", change_unit=" pts").
    """
    table = pd.DataFrame({"answer": order})
    for year, series in [(old_year, series_old), (new_year, series_new)]:
        answered = series.dropna().astype(str)
        shares = answered.value_counts(normalize=True) * 100
        table[f"n_{year}"] = len(answered)
        table[f"percent_{year}"] = shares.reindex(order).fillna(0).values
    table["change_points"] = table[f"percent_{new_year}"] - table[f"percent_{old_year}"]
    table["reliable"] = (table[f"n_{old_year}"] >= MIN_RESPONDENTS) & (table[f"n_{new_year}"] >= MIN_RESPONDENTS)
    return table
