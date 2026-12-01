"""
Axis 5 - Work conditions
Question: Do company size, sector, remote work and freelancing change the pay in France?

Sections (tabs):
1. Company size   - median salary by size of the company, France vs comparison group
2. Remote work    - median salary and share of respondents by work setting
3. Status         - employed vs freelancer, and individual contributor vs manager (2026 only)
4. Sector         - median salary by sector (2026 only: no harmonised question for 2025)
5. 2025 -> 2026   - how the work settings and company sizes of the French respondents changed

Filters of the axis: experience level, role family.
Salaries use the respondents who gave a clean salary; shares use everybody who answered the
question (the population is written under each chart).
The logic is in src/work_conditions.py (no Streamlit there).
"""

import streamlit as st

from src import analysis, charts, work_conditions as wc
from src.config import (COLOR_COMPARE, COLOR_CONTEXT, COLOR_FOCUS, CURRENT_YEAR, FOCUS_COUNTRY,
                        MIN_RESPONDENTS, PREVIOUS_YEAR)
from src.population import (apply_filters, comparison_group, describe_filters, focus_country,
                            label_in_sentence, short_label)
from ui import (filters_row, footer, get_comparison, load_paid, load_survey, page_header,
                show_chart)

WHO_PAID = "Employed developers and freelancers who gave their salary"
WHO_ALL = "Respondents who answered the question"

page_header("🏢 Axis 5 · Work conditions",
            "Do company size, sector, remote work and freelancing change the pay in France?")

# ---------------------------------------------------------------------------
# Data and filters
# ---------------------------------------------------------------------------
comparison = get_comparison()
other = short_label(comparison)
other_text = label_in_sentence(comparison)
colors = {FOCUS_COUNTRY: COLOR_FOCUS, other: COLOR_COMPARE}

paid_new = load_paid(CURRENT_YEAR)
all_new = load_survey(CURRENT_YEAR)
all_old = load_survey(PREVIOUS_YEAR)

st.markdown("**Filter the population** (empty = everybody)")
filters = filters_row(paid_new, "work", {"ExperienceLevel": "Experience", "RoleGroup": "Role family"})
paid_new = apply_filters(paid_new, filters)
all_new = apply_filters(all_new, filters)
all_old = apply_filters(all_old, filters)
filter_suffix = f" · filters: {describe_filters(filters)}" if any(filters.values()) else ""

france = focus_country(paid_new)
others = comparison_group(paid_new, comparison)
france_all = focus_country(all_new)
others_all = comparison_group(all_new, comparison)

if len(france) < MIN_RESPONDENTS:
    st.warning(f"Only {len(france)} salaries in {FOCUS_COUNTRY} with these filters: "
               f"remove some filters to get reliable results (at least {MIN_RESPONDENTS}).")

salary_population = (f"{WHO_PAID} · {CURRENT_YEAR} · n = {len(france):,} in {FOCUS_COUNTRY}, "
                     f"{len(others):,} in {other_text}{filter_suffix}")
small_note = f"Lighter bars: fewer than {MIN_RESPONDENTS} respondents, to read with care."
causal_note = ("These are links, not causes: company size, remote work and pay are all linked to "
               "experience and role. Use the filters above to compare people of the same level.")


def salary_by(column, order):
    """Median salary of France and of the comparison group, for each answer of a question."""
    table = analysis.compare_groups({FOCUS_COUNTRY: france, other: others}, column)
    table[column] = table[column].astype(str)
    return table[table[column].isin(order)]


def share_population(column):
    return (f"{WHO_ALL} ({column}) · {CURRENT_YEAR} · n = {france_all[column].notna().sum():,} "
            f"in {FOCUS_COUNTRY}, {others_all[column].notna().sum():,} in {other_text}{filter_suffix}")


tabs = st.tabs(["🏢 Company size", "🏠 Remote work", "🧑‍💻 Status", "🏭 Sector", "🗓️ 2025 → 2026"])

# ---------------------------------------------------------------------------
# 1. Company size
# ---------------------------------------------------------------------------
with tabs[0]:
    by_size = salary_by("OrgSize", wc.ORG_SIZE_ORDER)
    shown, kept, hidden = wc.only_reliable_categories(by_size, "OrgSize", FOCUS_COUNTRY)
    premium = wc.premium_table(by_size, "OrgSize", "1-19")
    biggest = premium[(premium["OrgSize"] == "10,000+") & premium["reliable"]]
    if len(biggest) == 2:
        values = biggest.set_index("group")["premium_percent"]
        st.subheader(f"From small companies (1-19) to 10,000+ employees, the median salary changes by "
                     f"{values[FOCUS_COUNTRY]:+.0f}% in {FOCUS_COUNTRY} and {values[other]:+.0f}% in {other_text}")
    else:
        st.subheader("Median salary by size of the company")
    if shown.empty:
        st.info("Not enough salaries with these filters.")
    else:
        fig = charts.bars_compare(shown, "OrgSize", "median", colors, "Median salary",
                                  order=[size for size in wc.ORG_SIZE_ORDER if size in kept])
        hidden_text = (f" Hidden (fewer than {MIN_RESPONDENTS} salaries in {FOCUS_COUNTRY}): "
                       f"{', '.join(hidden)}." if hidden else "")
        show_chart(fig, shown, salary_population,
                   note=f"{small_note}{hidden_text} {causal_note}", key="work_org_size")

# ---------------------------------------------------------------------------
# 2. Remote work
# ---------------------------------------------------------------------------
with tabs[1]:
    by_setting = salary_by("WorkSetting", wc.WORK_SETTING_ORDER)
    premium = wc.premium_table(by_setting, "WorkSetting", "In-person")
    remote = premium[(premium["WorkSetting"] == "Remote") & premium["reliable"]]
    if len(remote) == 2:
        values = remote.set_index("group")["premium_percent"]
        st.subheader(f"Fully remote vs in-person, median salary: {values[FOCUS_COUNTRY]:+.0f}% in "
                     f"{FOCUS_COUNTRY}, {values[other]:+.0f}% in {other_text}")
    else:
        st.subheader("Median salary by work setting")
    if by_setting.empty:
        st.info("Not enough salaries with these filters.")
    else:
        fig = charts.bars_compare(by_setting, "WorkSetting", "median", colors, "Median salary",
                                  order=wc.WORK_SETTING_ORDER)
        show_chart(fig, by_setting, salary_population,
                   note=f"{small_note} {causal_note}", key="work_setting_salary")

    # Is it only experience? Remote workers may simply be more experienced
    st.markdown(f"**Is it only experience?** Remote and in-person workers in {FOCUS_COUNTRY}")
    seniors = wc.senior_share_by(france, "WorkSetting", ["Remote", "In-person"]).set_index("answer")
    if seniors["reliable"].all():
        st.markdown(f"{seniors.loc['Remote', 'senior_percent']:.0f}% of the fully remote workers have "
                    f"11 years of experience or more, against {seniors.loc['In-person', 'senior_percent']:.0f}% "
                    "of the in-person workers: part of the remote premium comes from experience.")
    by_level = analysis.compare_groups({
        "Remote": france[france["WorkSetting"] == "Remote"],
        "In-person": france[france["WorkSetting"] == "In-person"],
    }, "ExperienceLevel")
    if by_level.empty:
        st.info("Not enough salaries with these filters.")
    else:
        fig = charts.lines_compare(by_level, "ExperienceLevel",
                                   group_colors={"Remote": COLOR_FOCUS, "In-person": COLOR_CONTEXT})
        fig.update_xaxes(title="Years of professional experience")
        show_chart(fig, by_level,
                   f"{WHO_PAID}, fully remote or in-person, in {FOCUS_COUNTRY} · {CURRENT_YEAR} · "
                   f"n = {int(seniors['n'].sum()):,}{filter_suffix}",
                   note=(f"Empty markers: fewer than {MIN_RESPONDENTS} respondents: the gap at each "
                         "level is a trend to read with care, not a precise figure."),
                   key="work_setting_experience")

    st.markdown("**How do people work?**")
    shares = analysis.compare_shares({FOCUS_COUNTRY: france_all, other: others_all},
                                     "WorkSetting", multiselect=False)
    if shares.empty:
        st.info("Not enough answers with these filters.")
    else:
        fig = charts.bars_compare(shares, "answer", "percent", colors, "Share", unit="%",
                                  order=wc.WORK_SETTING_ORDER)
        show_chart(fig, shares, share_population("WorkSetting"), note=small_note,
                   key="work_setting_share")

# ---------------------------------------------------------------------------
# 3. Status
# ---------------------------------------------------------------------------
with tabs[2]:
    left, right = st.columns(2)
    with left:
        by_status = salary_by("Employment", ["Employed", "Freelancer / self-employed"])
        premium = wc.premium_table(by_status, "Employment", "Employed")
        freelance = premium[(premium["Employment"] == "Freelancer / self-employed") & premium["reliable"]]
        if len(freelance) == 2:
            values = freelance.set_index("group")["premium_percent"]
            st.subheader(f"Freelancers: {values[FOCUS_COUNTRY]:+.0f}% vs employed in {FOCUS_COUNTRY}, "
                         f"{values[other]:+.0f}% in {other_text}")
        else:
            st.subheader("Employed or freelancer")
        if by_status.empty:
            st.info("Not enough salaries with these filters.")
        else:
            fig = charts.bars_compare(by_status, "Employment", "median", colors, "Median salary",
                                      order=["Employed", "Freelancer / self-employed"])
            show_chart(fig, by_status, salary_population,
                       note=(f"{small_note} Freelance income is before social contributions and "
                             "tax, and may not be comparable with a salary."), key="work_status")
    with right:
        order = ["Individual contributor", "Senior individual contributor",
                 "Manager and contributor", "People manager"]
        by_role = salary_by("ICorPM", order)
                # Title: pay gap of the managers over the individual contributors. We take the
        # "People manager" answer if it has enough salaries in both groups, else the
        # "Manager and contributor" answer (managers who still code).
        premium = wc.premium_table(by_role, "ICorPM", "Individual contributor")
        manager_names = {"People manager": "People managers",
                         "Manager and contributor": "Managers who still code"}
        title = "Individual contributor or manager"
        for answer, name in manager_names.items():
            managers = premium[(premium["ICorPM"] == answer) & premium["reliable"]]
            if len(managers) == 2:
                values = managers.set_index("group")["premium_percent"]
                title = (f"{name}: {values[FOCUS_COUNTRY]:+.0f}% vs individual contributors in "
                         f"{FOCUS_COUNTRY}, {values[other]:+.0f}% in {other_text}")
                break
        st.subheader(title)
        if by_role.empty:
            st.info("Not enough salaries with these filters.")
        else:
            fig = charts.bars_compare(by_role, "ICorPM", "median", colors, "Median salary", order=order)
            show_chart(fig, by_role, salary_population,
                       note=f"{small_note} Question asked in {CURRENT_YEAR} only: no comparison "
                            f"with {PREVIOUS_YEAR}.", key="work_manager")

# ---------------------------------------------------------------------------
# 4. Sector
# ---------------------------------------------------------------------------
with tabs[3]:
    by_sector = analysis.compare_groups({FOCUS_COUNTRY: france, other: others}, "Industry")
    by_sector["Industry"] = by_sector["Industry"].astype(str)
    # Only the sectors with enough salaries in the comparison group; France is lighter when n < 30
    reliable_sectors = by_sector.loc[(by_sector["group"] == other) & by_sector["reliable"], "Industry"]
    by_sector = by_sector[by_sector["Industry"].isin(reliable_sectors)]
    france_sectors = by_sector[(by_sector["group"] == FOCUS_COUNTRY) & by_sector["reliable"]]
        # Title: best and worst paid sectors in France, among the sectors with enough salaries
    # ("Other" is not a sector: it is left out of the title)
    named = france_sectors[france_sectors["Industry"] != "Other"].sort_values("median", ascending=False)
    if len(named) >= 2:
        best, worst = named.iloc[0], named.iloc[-1]
        st.subheader(f"In {FOCUS_COUNTRY}, {best['Industry']} pays the most "
                     f"({charts.format_euros(best['median'])}) and {worst['Industry']} the least "
                     f"({charts.format_euros(worst['median'])}) among the reliable sectors")
    elif len(named) == 1:
        st.subheader(f"In {FOCUS_COUNTRY}, the median salary in {named.iloc[0]['Industry']} is "
                     f"{charts.format_euros(named.iloc[0]['median'])}")
    else:
        st.subheader("Median salary by sector")
    if by_sector.empty:
        st.info("Not enough salaries with these filters.")
    else:
        st.caption(f"{len(france_sectors)} sectors have {MIN_RESPONDENTS} salaries or more in "
                   f"{FOCUS_COUNTRY}: for the other sectors the French bar is lighter and has "
                   "very few respondents (see n in the tooltip).")
        order = (by_sector[by_sector["group"] == other]
                 .sort_values("median", ascending=False)["Industry"].tolist())
        fig = charts.bars_compare(by_sector, "Industry", "median", colors, "Median salary", order=order)
        show_chart(fig, by_sector, salary_population,
                   note=(f"Sector asked in {CURRENT_YEAR} only: no comparison with {PREVIOUS_YEAR}. "
                         f"{small_note} Sorted by the median of {other_text}."), key="work_sector")

# ---------------------------------------------------------------------------
# 5. 2025 -> 2026
# ---------------------------------------------------------------------------
with tabs[4]:
    harmonised = ("Harmonised comparison: same question and same answers in both years "
                  "(see docs/HARMONISATION.md). Not the same people each year.")
    france_old = focus_country(all_old)
    for column, order, title, key in [
            ("WorkSetting", wc.WORK_SETTING_ORDER, "Work setting of the French respondents", "work_trend_setting"),
            ("OrgSize", wc.ORG_SIZE_ORDER, "Company size of the French respondents", "work_trend_size")]:
        st.subheader(f"{title}, {PREVIOUS_YEAR} → {CURRENT_YEAR}")
        n_old, n_new = france_old[column].notna().sum(), france_all[column].notna().sum()
        if min(n_old, n_new) < MIN_RESPONDENTS:
            st.info("Not enough answers in France with these filters.")
            continue
        table = wc.evolution_of_choice(france_old[column], france_all[column],
                                       PREVIOUS_YEAR, CURRENT_YEAR, order)
        fig = charts.dumbbell_years(table.iloc[::-1], "answer", PREVIOUS_YEAR, CURRENT_YEAR,
                                    value_label="Share", prefix="percent", unit="%",
                                    change_column="change_points", change_unit=" pts")
        show_chart(fig, table,
                   f"{WHO_ALL} ({column}) in {FOCUS_COUNTRY} · {PREVIOUS_YEAR} and {CURRENT_YEAR} · "
                   f"n = {n_old:,} → {n_new:,}{filter_suffix}",
                   note=harmonised, key=key)

footer()
