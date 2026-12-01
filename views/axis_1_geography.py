"""
Axis 1 - Geography
Question: Where does France stand compared with other countries and continents?

Sections (tabs):
1. Map              - median salary of every country, on a world map
2. Ranking          - countries sorted by median salary, France highlighted
3. Distribution     - France vs the comparison group: the whole range of salaries, not only the median
4. 2025 -> 2026     - how the median salary of each country changed (harmonised columns only)

Filters of the axis: continent (France always stays), role family, employment.
The logic is in src/geography.py (no Streamlit there).
"""

import streamlit as st

from src import analysis, charts, geography
from src.config import (COLOR_COMPARE, COLOR_FOCUS, CURRENT_YEAR, FOCUS_COUNTRY,
                        MIN_RESPONDENTS, PREVIOUS_YEAR)
from src.population import (apply_filters, comparison_group, describe_filters, focus_country,
                            label_in_sentence, short_label)
from ui import filters_row, footer, get_comparison, load_paid, page_header, show_chart

WHO = "Employed developers and freelancers who gave their salary"

page_header("🌍 Axis 1 · Geography",
            "Where does France stand compared with other countries and continents?")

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
filters = filters_row(paid_new, "geography", {
    "Continent": "Continent (France always stays)",
    "RoleGroup": "Role family",
    "Employment": "Employment",
})
# The continent only selects which countries are shown: it must not remove France
continents = filters.pop("Continent")
paid_new = apply_filters(paid_new, filters)
paid_old = apply_filters(paid_old, filters)
filter_text = describe_filters({**filters, "Continent": continents})
filter_suffix = f" · filters: {filter_text}" if any(filters.values()) or continents else ""

france_new = focus_country(paid_new)
others_new = comparison_group(paid_new, comparison)

if len(france_new) < MIN_RESPONDENTS:
    st.warning(f"Only {len(france_new)} salaries in {FOCUS_COUNTRY} with these filters: "
               f"remove some filters to get reliable results (at least {MIN_RESPONDENTS}).")

countries_new = geography.keep_continents(geography.country_table(paid_new), continents)
countries_ok = geography.reliable_only(countries_new)
hidden_count = len(countries_new) - len(countries_ok)
rank, total = geography.rank_of(countries_new)

population_text = (f"{WHO} · {CURRENT_YEAR} · n = {len(paid_new):,} in {len(countries_ok)} countries "
                   f"(countries with at least {MIN_RESPONDENTS} respondents){filter_suffix}")
hidden_note = (f"{hidden_count} countries with fewer than {MIN_RESPONDENTS} respondents are hidden."
               if hidden_count else "")

tabs = st.tabs(["🗺️ Map", "🏆 Ranking", "📦 Distribution", "🗓️ 2025 → 2026"])

# ---------------------------------------------------------------------------
# 1. Map
# ---------------------------------------------------------------------------
with tabs[0]:
    if rank is None:
        st.subheader("Median salary by country")
    else:
        st.subheader(f"{FOCUS_COUNTRY} ranks {charts.ordinal(rank)} out of {total} countries")
    if countries_ok.empty:
        st.info("Not enough salaries with these filters.")
    else:
        fig = charts.choropleth(countries_ok)
        show_chart(fig, countries_ok, population_text,
                   note=f"Grey = no country with enough respondents. {hidden_note}",
                   key="geography_map")

# ---------------------------------------------------------------------------
# 2. Ranking
# ---------------------------------------------------------------------------
with tabs[1]:
    st.subheader("Median salary by country")
    if countries_ok.empty:
        st.info("Not enough salaries with these filters.")
    else:
        reference = analysis.salary_summary(others_new)["median"] if len(others_new) else None
        fig = charts.bar_ranking(countries_ok, "Country", reference=reference,
                                 reference_label=f"{other}: {charts.format_euros(reference)}"
                                 if reference else None)
        continent_table = geography.continent_table(paid_new)
        show_chart(fig, countries_ok, population_text,
                   note=("The dashed line is the median salary of the comparison group "
                         f"({other_text}), all respondents together. {hidden_note}"),
                   key="geography_ranking")

        st.markdown("**By continent**")
        fig = charts.bar_ranking(continent_table[continent_table["reliable"]], "Continent",
                                 highlight="Europe")
        show_chart(fig, continent_table,
                   f"{WHO} · {CURRENT_YEAR} · n = {len(paid_new):,}{filter_suffix}",
                   note="All the respondents of a continent together: countries with more "
                        "respondents weigh more (for example the United States in North America).",
                   key="geography_continents")

# ---------------------------------------------------------------------------
# 3. Distribution
# ---------------------------------------------------------------------------
with tabs[2]:
    groups = {FOCUS_COUNTRY: france_new, other: others_new}
    summary = geography.quartile_table(groups)
    st.subheader(f"The whole range of salaries: {FOCUS_COUNTRY} vs {other_text}")
    if france_new.empty or others_new.empty:
        st.info("Not enough salaries with these filters.")
    else:
        cols = st.columns(2)
        for column, (_, row) in zip(cols, summary.iterrows()):
            column.metric(f"Median, {row['group']}", charts.format_euros(row["median"]),
                          delta=f"middle 50%: {charts.format_euros(row['q1'])} – "
                                f"{charts.format_euros(row['q3'])}", delta_color="off")
        fig = geography.box_salaries(groups, colors)
        show_chart(fig, summary,
                   f"{WHO} · {CURRENT_YEAR} · n = {len(france_new):,} in {FOCUS_COUNTRY}, "
                   f"{len(others_new):,} in {other_text}{filter_suffix}",
                   note="The box holds the middle 50% of the salaries, the line is the median. "
                        "Extreme salaries are not drawn.",
                   key="geography_distribution")

# ---------------------------------------------------------------------------
# 4. 2025 -> 2026
# ---------------------------------------------------------------------------
with tabs[3]:
    trend = analysis.evolution(paid_old, paid_new, "Country")
    trend = trend[trend["reliable"]]
    trend = geography.keep_continents(
        trend.merge(countries_new[["Country", "Continent"]], on="Country"), continents)
    st.subheader(f"Median salary by country, {PREVIOUS_YEAR} → {CURRENT_YEAR}")
    if trend.empty:
        st.info("Not enough salaries both years with these filters.")
    else:
        if (trend["Country"] == FOCUS_COUNTRY).any():
            change = trend.loc[trend["Country"] == FOCUS_COUNTRY, "change_percent"].iloc[0]
            st.caption(f"{FOCUS_COUNTRY}: {change:+.1f}% between {PREVIOUS_YEAR} and {CURRENT_YEAR}.")
        trend = trend.sort_values(f"median_{CURRENT_YEAR}")
        fig = charts.dumbbell_years(trend, "Country", PREVIOUS_YEAR, CURRENT_YEAR)
        show_chart(fig, trend,
                   f"{WHO} · {PREVIOUS_YEAR} and {CURRENT_YEAR} · "
                   f"n = {len(paid_old):,} → {len(paid_new):,}{filter_suffix}",
                   note=("Harmonised comparison: same country names, same cleaning rules, each year in "
                         "euros with its own rate (see docs/HARMONISATION.md). Not corrected for "
                         f"inflation, and not the same people each year. Only countries with at least "
                         f"{MIN_RESPONDENTS} respondents both years."),
                   key="geography_trend")

footer()
