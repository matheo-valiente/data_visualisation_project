"""Axis 3 - salaries by role family and detailed role."""

import streamlit as st

from src import analysis, charts, roles
from src.config import (COLOR_COMPARE, COLOR_FOCUS, CURRENT_YEAR, FOCUS_COUNTRY,
                        MIN_RESPONDENTS, PREVIOUS_YEAR)
from src.population import (apply_filters, comparison_group, describe_filters, focus_country,
                            label_in_sentence, short_label)
from ui import filters_row, footer, get_comparison, load_paid, page_header, show_chart

WHO = "Employed developers and freelancers who gave their salary"

page_header(
    "🧑‍💻 Axis 3 · Roles",
    "Which jobs pay best in France, and how do they compare with the rest of Europe?",
)

comparison = get_comparison()
other = short_label(comparison)
other_text = label_in_sentence(comparison)
colors = {FOCUS_COUNTRY: COLOR_FOCUS, other: COLOR_COMPARE}
paid_new = load_paid(CURRENT_YEAR)
paid_old = load_paid(PREVIOUS_YEAR)

st.markdown("**Filter the population** (empty = everybody)")
filters = filters_row(paid_new, "roles", {
    "ExperienceLevel": "Experience",
    "Employment": "Employment",
})
paid_new = apply_filters(paid_new, filters)
paid_old = apply_filters(paid_old, filters)
filter_suffix = f" · filters: {describe_filters(filters)}" if any(filters.values()) else ""

france = focus_country(paid_new)
others = comparison_group(paid_new, comparison)
france_old = focus_country(paid_old)
france_new = france

salary_population = (
    f"{WHO} · {CURRENT_YEAR} · n = {len(france):,} in {FOCUS_COUNTRY}, "
    f"{len(others):,} in {other_text}{filter_suffix}"
)
small_note = f"Lighter bars and boxes: fewer than {MIN_RESPONDENTS} respondents."
if len(france) < MIN_RESPONDENTS:
    st.warning(
        f"Only {len(france)} salaries in {FOCUS_COUNTRY} with these filters. "
        f"Remove filters to reach at least {MIN_RESPONDENTS} respondents."
    )

tabs = st.tabs(["👥 Families", "📦 Salary spread", "🔎 Role explorer", "🗓️ 2025 → 2026"])

# Families: compare medians and the France-to-comparison gap.
with tabs[0]:
    st.subheader(f"Median salary by role family: {FOCUS_COUNTRY} vs {other_text}")
    table = roles.compare_roles(
        {FOCUS_COUNTRY: france, other: others},
        "RoleGroup",
    )
    if table.empty:
        st.info("No salary data for these filters.")
    else:
        families = table["RoleGroup"].drop_duplicates().tolist()
        if france.empty or others.empty:
            gap = None
        else:
            gap = analysis.gap_by_group(table, "RoleGroup", FOCUS_COUNTRY, other)
        if gap is None or gap.empty:
            st.info(f"No role family has at least {MIN_RESPONDENTS} salaries in both groups.")
        else:
            gap = gap[gap["reliable"]]
            if gap.empty:
                st.info(f"No role family has {MIN_RESPONDENTS} salaries in both groups.")
            else:
                gap = gap.sort_values("gap_percent")
                fig = charts.bars_gap(gap, "RoleGroup", value_label=f"Gap vs {other}")
                show_chart(
                    fig,
                    gap,
                    salary_population,
                    note=f"Negative values mean lower median salary in France. {small_note}",
                    key="roles_family_gap",
                )

        shown = table[table["RoleGroup"].isin(families)]
        if not shown.empty:
            fig = charts.bars_compare(
                shown, "RoleGroup", "median", colors, "Median salary",
                order=sorted(families),
            )
            show_chart(
                fig,
                shown,
                salary_population,
                note=small_note,
                key="roles_family_medians",
            )

# Spread: show the salary distribution within each role family and population.
with tabs[1]:
    st.subheader("Salary distribution by role family")
    groups = {FOCUS_COUNTRY: france, other: others}
    if france.empty or others.empty:
        st.info("Not enough salary data for both populations with these filters.")
    else:
        summary = roles.compare_roles(groups, "RoleGroup")
        if summary.empty:
            st.info("No role-family data for these filters.")
        else:
            fig = roles.salary_boxes_by_family(groups, colors)
            show_chart(
                fig,
                summary,
                salary_population,
                note=(
                    "Each box shows the middle 50% of salaries; the line is the median. "
                    f"Boxes are faded below {MIN_RESPONDENTS} respondents. Extreme salaries are not shown."
                ),
                key="roles_salary_spread",
            )

# Role explorer: exact roles are exploratory and show their respondent counts.
with tabs[2]:
    st.subheader("Explore a specific role")
    role_counts = roles.role_table(france, "Role")
    role_options = role_counts.sort_values("n", ascending=False)["Role"].astype(str).tolist()
    if not role_options:
        st.info("No roles have salary data in France with these filters.")
    else:
        selected_role = st.selectbox("Role in France", role_options, key="roles_selected_role")
        table = roles.compare_roles(
            {FOCUS_COUNTRY: france, other: others},
            "Role",
        )
        selected = table[table["Role"].astype(str) == selected_role]
        if selected.empty:
            st.info(f"No salary data for {selected_role} in {other_text}.")
        else:
            n_france = selected.loc[selected["group"] == FOCUS_COUNTRY, "n"]
            n_other = selected.loc[selected["group"] == other, "n"]
            count_france = int(n_france.iloc[0]) if not n_france.empty else 0
            count_other = int(n_other.iloc[0]) if not n_other.empty else 0
            st.caption(
                f"Respondents: {count_france} in {FOCUS_COUNTRY}, "
                f"{count_other} in {other_text}."
            )
            fig = charts.bars_compare(
                selected, "Role", "median", colors, "Median salary", order=[selected_role],
            )
            show_chart(
                fig,
                selected,
                salary_population,
                note=(
                    f"Detailed-role results are exploratory. Read medians cautiously below "
                    f"{MIN_RESPONDENTS} respondents; bars are faded when the group is small."
                ),
                key="roles_selected_role_chart",
            )

# The 2025/2026 comparison uses the harmonised RoleGroup and French respondents.
with tabs[3]:
    st.subheader(f"Median salary by family in France, {PREVIOUS_YEAR} → {CURRENT_YEAR}")
    trend = (
        analysis.evolution(france_old, france_new, "RoleGroup")
        if not france_old.empty and not france_new.empty
        else None
    )
    trend = trend[trend["reliable"]] if trend is not None else None
    if trend is None or trend.empty:
        st.info(f"No role families have {MIN_RESPONDENTS} salaries in both years with these filters.")
    else:
        trend = trend.sort_values(f"median_{CURRENT_YEAR}")
        fig = charts.dumbbell_years(trend, "RoleGroup", PREVIOUS_YEAR, CURRENT_YEAR)
        show_chart(
            fig,
            trend,
            (
                f"{WHO} in {FOCUS_COUNTRY} · {PREVIOUS_YEAR} and {CURRENT_YEAR} · "
                f"n = {len(france_old):,} → {len(france_new):,}{filter_suffix}"
            ),
            note=(
                f"Harmonised role families; at least {MIN_RESPONDENTS} salaries are required "
                "in both years. These are different survey respondents and the values are not "
                "adjusted for inflation."
            ),
            key="roles_family_trend",
        )

footer()
