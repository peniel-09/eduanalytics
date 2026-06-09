import plotly.express as px
import plotly.graph_objects as go


def create_ranking_chart(stats_ec, color_scale=None, danger_line=10):
    fig = px.bar(
        stats_ec,
        x="moyenne",
        y="ec_name",
        orientation="h",
        color="moyenne",
        color_continuous_scale=color_scale or ["#EF4444", "#F59E0B", "#10B981"],
        range_color=[0, 20],
        labels={"moyenne": "Moyenne /20", "ec_name": "Matière"},
        hover_data={"mediane": ":.2f", "ecart_type": ":.2f", "taux_sous_moy": ":.1f"},
    )
    fig.add_vline(x=danger_line, line_dash="dash", line_color="red")
    return fig
