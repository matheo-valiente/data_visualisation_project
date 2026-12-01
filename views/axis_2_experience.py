"""
Axis 2 - Experience
Question: How do salaries grow with experience in France, and is the gap with Europe the same at every stage?

Sections (tabs):
1. Salary curve       - median salary by experience level, France vs comparison group
2. Gap at every stage - gap in % between France and the comparison group, level by level
3. Age and education  - the same comparison by age group and by diploma
4. 2025 -> 2026       - by experience level: salaries in France, and the gap of each level

Filters of the axis: role family, employment (employed / freelancer).
"""

import streamlit as st

from src import analysis, charts
from src.config import (COLOR_COMPARE, COLOR_FOCUS, CURRENT_YEAR, FOCUS_COUNTRY,
                        MIN_RESPONDENTS, PREVIOUS_YEAR)
from src.population import (apply_filters, comparison_group, describe_filters, focus_country,
                            label_in_sentence, short_label)
from ui import (filters_row, footer, get_comparison, load_paid, page_header, remembered_radio,
                show_chart, show_population)

WHO = "Employed developers and freelancers who gave their salary"
LEVEL = "ExperienceLevel"
LEVEL_TITLE = "Years of professional experience"

page_header("📈 Axis 2 · Experience",
            "How do salaries grow with experience in France, and is the gap with Europe the same at every stage?")

# ---------------------------------------------------------------------------
# Data and filters
# ---------------------------------------------------------------------------
comparison = get_comparison()
other = short_label(comparison)
other_text = label_in_sentence(comparison)
colors = {FOCUS_COUNTRY: COLOR_FOCUS, other: COLOR_COMPARE}

paid_new = load_paid(CURRENT_YEAR)
paid_old = load_paid(PREVIOUS_YEAR)

st.markdown("**Filter the population** (empty = everybody)")
filters = filters_row(paid_new, "experience", {
    "RoleGroup": "Role family",
    "Employment": "Employment",
})
paid_new = apply_filters(paid_new, filters)
paid_old = apply_filters(paid_old, filters)
filter_suffix = f" · filters: {describe_filters(filters)}" if any(filters.values()) else ""

france_new = focus_country(paid_new)
others_new = comparison_group(paid_new, comparison)
france_old = focus_country(paid_old)
others_old = comparison_group(paid_old, comparison)

if len(france_new) < MIN_RESPONDENTS:
    st.warning(f"Only {len(france_new)} salaries in {FOCUS_COUNTRY} with these filters: "
               f"remove some filters to get reliable results (at least {MIN_RESPONDENTS}).")

population_text = (f"{WHO} · {CURRENT_YEAR} · n = {len(france_new):,} in {FOCUS_COUNTRY}, "
                   f"{len(others_new):,} in {other_text}{filter_suffix}")
small_note = f"Lighter bars or empty markers: fewer than {MIN_RESPONDENTS} respondents, to read with care."

# Median by experience level, France and comparison group (used by tabs 1 and 2)
by_level = analysis.compare_groups({FOCUS_COUNTRY: france_new, other: others_new}, LEVEL)
gaps = analysis.gap_by_group(by_level, LEVEL, FOCUS_COUNTRY, other)

tabs = st.tabs(["📈 Salary curve", "↕️ Gap at every stage", "🎓 Age and education", "🗓️ 2025 → 2026"])

# ---------------------------------------------------------------------------
# 1. Salary curve
# ---------------------------------------------------------------------------
with tabs[0]:
    growth = analysis.salary_growth(by_level, LEVEL)
    if growth.empty:
        st.subheader("Salary by experience level")
        st.info("Not enough salaries by experience level with these filters.")
    else:
        rows = growth.set_index("group")
        start, end = rows["start"].iloc[0], rows["end"].iloc[0]
        france_growth = rows.loc[FOCUS_COUNTRY, "multiple"]
        other_growth = rows.loc[other, "multiple"]
        st.subheader(f"From {start} to {end} of experience, the median salary is multiplied by "
                     f"{france_growth:.2f} in {FOCUS_COUNTRY} and by {other_growth:.2f} in {other_text}")

        cols = st.columns(4)
        cols[0].metric(f"{FOCUS_COUNTRY}, {start}", charts.format_euros(rows.loc[FOCUS_COUNTRY, "median_start"]))
        cols[1].metric(f"{FOCUS_COUNTRY}, {end}", charts.format_euros(rows.loc[FOCUS_COUNTRY, "median_end"]),
                       delta=f"×{france_growth:.2f}", delta_color="off")
        cols[2].metric(f"{other}, {start}", charts.format_euros(rows.loc[other, "median_start"]))
        cols[3].metric(f"{other}, {end}", charts.format_euros(rows.loc[other, "median_end"]),
                       delta=f"×{other_growth:.2f}", delta_color="off")

    fig = charts.lines_compare(by_level, LEVEL, group_colors=colors)
    fig.update_xaxes(title=LEVEL_TITLE)
    show_chart(fig, by_level, population_text,
               note=(f"{small_note} The growth is computed between the first and the last levels "
                     f"with at least {MIN_RESPONDENTS} respondents on both sides. Not the same people "
                     "at each level: it is a picture of 2026, not the career of one person."),
               key="experience_curve")

# ---------------------------------------------------------------------------
# 2. Gap at every stage
# ---------------------------------------------------------------------------
with tabs[1]:
    reliable_gaps = gaps[gaps["reliable"]]
    if reliable_gaps.empty:
        st.subheader(f"Gap between {FOCUS_COUNTRY} and {other_text} by experience level")
        st.info("Not enough salaries by experience level with these filters.")
    else:
        widest = reliable_gaps.loc[reliable_gaps["gap_percent"].abs().idxmax()]
        narrowest = reliable_gaps.loc[reliable_gaps["gap_percent"].abs().idxmin()]
        st.subheader(f"The gap is the widest at {widest[LEVEL]} ({widest['gap_percent']:+.0f}%) "
                     f"and the smallest at {narrowest[LEVEL]} ({narrowest['gap_percent']:+.0f}%)")
        if (reliable_gaps["gap_percent"] < 0).all():
            st.caption(f"At every reliable level, {FOCUS_COUNTRY} is below {other_text}.")
        elif (reliable_gaps["gap_percent"] > 0).all():
            st.caption(f"At every reliable level, {FOCUS_COUNTRY} is above {other_text}.")
        else:
            st.caption(f"{FOCUS_COUNTRY} is above {other_text} at some levels and below at others.")

    fig = charts.bars_gap(gaps, LEVEL, value_label=f"Gap {FOCUS_COUNTRY} vs {other}")
    fig.update_xaxes(title=LEVEL_TITLE)
    show_chart(fig, gaps, population_text,
               note=(f"Gap = median in {FOCUS_COUNTRY} / median in {other_text} - 1. Negative: "
                     f"{FOCUS_COUNTRY} earns less. {small_note}"),
               key="experience_gap_by_level")

# ---------------------------------------------------------------------------
# 3. Age and education
# ---------------------------------------------------------------------------
with tabs[2]:
    choices = {"Age": "Age", "Education": "Highest diploma"}
    choice = remembered_radio("Compare by", list(choices), "experience_profile")
    column = choice

    by_profile = analysis.compare_groups({FOCUS_COUNTRY: france_new, other: others_new}, column)
    # Only the answers with enough salaries in France (for example very few French people over 65)
    france_rows = by_profile[by_profile["group"] == FOCUS_COUNTRY]
    kept = france_rows.loc[france_rows["reliable"], column].astype(str).tolist()
    hidden = france_rows.loc[~france_rows["reliable"], column].astype(str).tolist()
    by_profile = by_profile[by_profile[column].astype(str).isin(kept)]

    if by_profile.empty:
        st.subheader(f"Salary by {choices[choice].lower()}")
        st.info(f"No answer has {MIN_RESPONDENTS} salaries or more in {FOCUS_COUNTRY} with these filters.")
    else:
        profile_gaps = analysis.gap_by_group(by_profile, column, FOCUS_COUNTRY, other)
        profile_gaps = profile_gaps[profile_gaps["reliable"]]
        if profile_gaps.empty:
            st.subheader(f"Salary by {choices[choice].lower()}")
        else:
            widest = profile_gaps.loc[profile_gaps["gap_percent"].abs().idxmax()]
            st.subheader(f"By {choices[choice].lower()}: the gap is the widest for "
                         f"{widest[column]} ({widest['gap_percent']:+.0f}%)")
        fig = charts.bars_compare(by_profile, column, "median", colors, "Median salary", order=kept)
        hidden_note = (f" Hidden (fewer than {MIN_RESPONDENTS} salaries in {FOCUS_COUNTRY}): "
                       f"{', '.join(hidden)}." if hidden else "")
        show_chart(fig, by_profile, population_text,
                   note=(f"Age and diploma are linked to experience: older people have more years of "
                         f"work. {small_note}{hidden_note}"),
                   key=f"experience_{column.lower()}")

# ---------------------------------------------------------------------------
# 4. 2025 -> 2026 by experience level
# ---------------------------------------------------------------------------
with tabs[3]:
    harmonised_note = ("Harmonised comparison: same question on experience, same cleaning rules, "
                       "each year in euros with its own rate (see docs/HARMONISATION.md). Not corrected "
                       "for inflation, and not the same people each year.")
    left, right = st.columns(2)

    with left:
        trend = analysis.evolution(france_old, france_new, LEVEL)
        reliable_trend = trend[trend["reliable"]]
        hidden = trend.loc[~trend["reliable"], LEVEL].astype(str).tolist()
        if reliable_trend.empty:
            st.subheader(f"Salaries in {FOCUS_COUNTRY}, {PREVIOUS_YEAR} → {CURRENT_YEAR}")
            st.info("Not enough salaries by experience level with these filters.")
        else:
            st.subheader(f"Salaries in {FOCUS_COUNTRY} by experience, {PREVIOUS_YEAR} → {CURRENT_YEAR}")
            fig = charts.dumbbell_years(reliable_trend.iloc[::-1], LEVEL, PREVIOUS_YEAR, CURRENT_YEAR)
            hidden_note = (f" Hidden (fewer than {MIN_RESPONDENTS} salaries one of the years): "
                           f"{', '.join(hidden)}." if hidden else "")
            show_chart(fig, reliable_trend,
                       f"{WHO} in {FOCUS_COUNTRY} · {PREVIOUS_YEAR} and {CURRENT_YEAR} · "
                       f"n = {len(france_old):,} → {len(france_new):,}{filter_suffix}",
                       note=harmonised_note + hidden_note,
                       key="experience_trend_france")

    with right:
        gaps_old = analysis.gap_by_group(
            analysis.compare_groups({FOCUS_COUNTRY: france_old, other: others_old}, LEVEL),
            LEVEL, FOCUS_COUNTRY, other)
        both = gaps_old.merge(gaps, on=LEVEL, suffixes=(f"_{PREVIOUS_YEAR}", f"_{CURRENT_YEAR}"))
        both = both[both[f"reliable_{PREVIOUS_YEAR}"] & both[f"reliable_{CURRENT_YEAR}"]]
        if both.empty:
            st.subheader(f"Gap by experience, {PREVIOUS_YEAR} → {CURRENT_YEAR}")
            st.info("Not enough salaries by experience level with these filters.")
        else:
            both = both.rename(columns={f"gap_percent_{year}": f"gap_{year}"
                                        for year in (PREVIOUS_YEAR, CURRENT_YEAR)})
            both["change_points"] = both[f"gap_{CURRENT_YEAR}"] - both[f"gap_{PREVIOUS_YEAR}"]
            # The gap widens when it moves away from 0
            widened = (both[f"gap_{CURRENT_YEAR}"].abs() > both[f"gap_{PREVIOUS_YEAR}"].abs()).sum()
            st.subheader(f"Gap with {other_text}: wider in {CURRENT_YEAR} at {widened} of "
                         f"{len(both)} experience levels")
            table = both[[LEVEL, f"n_{PREVIOUS_YEAR}", f"gap_{PREVIOUS_YEAR}",
                          f"n_{CURRENT_YEAR}", f"gap_{CURRENT_YEAR}", "change_points"]]
            fig = charts.dumbbell_years(table.iloc[::-1], LEVEL, PREVIOUS_YEAR, CURRENT_YEAR,
                                        value_label=f"Gap {FOCUS_COUNTRY} vs {other}", prefix="gap",
                                        unit="%", change_column="change_points", change_unit=" pts")
            fig.update_xaxes(title=f"Gap {FOCUS_COUNTRY} vs {other} (%)")
            fig.add_vline(x=0, line_color=COLOR_COMPARE, line_dash="dash", line_width=1)
            show_chart(fig, table,
                       f"{WHO} · {PREVIOUS_YEAR} and {CURRENT_YEAR} · "
                       f"n = {len(france_old):,} → {len(france_new):,} in {FOCUS_COUNTRY}, "
                       f"{len(others_old):,} → {len(others_new):,} in {other_text}{filter_suffix}",
                       note=(f"Dashed line: same median as {other_text}. n in the table = smallest of the "
                             f"two groups. Only the levels with at least {MIN_RESPONDENTS} respondents "
                             f"in both groups and both years. " + harmonised_note),
                       key="experience_trend_gap")

show_population(france_new, f"{WHO} in {FOCUS_COUNTRY}", CURRENT_YEAR, filters)
footer()
