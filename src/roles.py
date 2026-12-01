"""
Axis 3 - Roles: salary tables without Streamlit.
"""

import plotly.graph_objects as go

from src import analysis
from src.config import COLOR_COMPARE, COLOR_FOCUS, FOCUS_COUNTRY, MIN_RESPONDENTS


def role_table(df, column, min_n=MIN_RESPONDENTS):
    """Median, quartiles, respondent count and reliability by role or role family."""
    return analysis.median_by_group(df, column, min_n=min_n)


def keep_reliable(table, group=None):
    """Keep only reliable rows, optionally for one population in a comparison table."""
    reliable = table["reliable"].copy()
    if group is not None:
        reliable &= table["group"] == group
    return table[reliable].copy()


def top_roles(table, n=10):
    """Return up to n roles ordered by descending median salary."""
    if n < 0:
        raise ValueError("n must be non-negative")
    return table.sort_values("median", ascending=False).head(n).copy()


def distribution_table(df, column, min_n=MIN_RESPONDENTS):
    """Median and quartiles by role family, for a salary distribution chart."""
    return role_table(df, column, min_n=min_n)


def compare_roles(groups, column, min_n=MIN_RESPONDENTS):
    """Salary summaries by role for several populations, labeled with each population."""
    return analysis.compare_groups(groups, column, min_n=min_n)


def salary_boxes_by_family(groups, colors=None, value="SalaryEUR"):
    """Create one salary box per family and population, with low-count boxes faded."""
    colors = colors or {}
    fig = go.Figure()
    for label, df in groups.items():
        summaries = role_table(df, "RoleGroup")
        for family in summaries["RoleGroup"]:
            salaries = df.loc[df["RoleGroup"] == family, value]
            reliable = len(salaries) >= MIN_RESPONDENTS
            color = colors.get(
                label,
                COLOR_FOCUS if label == FOCUS_COUNTRY else COLOR_COMPARE,
            )
            fig.add_trace(go.Box(
                x=salaries,
                y=[family] * len(salaries),
                name=label,
                legendgroup=label,
                showlegend=family == summaries["RoleGroup"].iloc[0],
                orientation="h",
                boxpoints=False,
                marker_color=color,
                opacity=1 if reliable else 0.4,
                customdata=[[len(salaries)]] * len(salaries),
                hovertemplate=(
                    f"<b>{label}</b> · %{{y}}<br>Salary: %{{x:,.0f}} €"
                    "<br>n = %{customdata[0]:,}<extra></extra>"
                ),
            ))
    fig.update_layout(boxmode="group")
    fig.update_xaxes(title="Salary (€ per year)", rangemode="tozero")
    fig.update_yaxes(title=None)
    return fig
