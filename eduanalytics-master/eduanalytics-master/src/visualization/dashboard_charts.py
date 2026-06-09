import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from scipy import stats

# Couleurs par défaut
C_PRIMARY = "#2E86AB"
C_SUCCESS = "#2C9E6B"
C_WARNING = "#F4A261"
C_DANGER = "#E76F51"
C_NEUTRAL = "#6C757D"


# def create_ranking_chart(stats_ec, danger_line=12):
#     """Classement des matières (EC) par moyenne."""
#     fig = px.bar(
#         stats_ec,
#         x="moyenne",
#         y="ec_name",
#         orientation="h",
#         color="moyenne",
#         color_continuous_scale=["#EF4444", "#F59E0B", "#10B981"],
#         range_color=[0, 20],
#         labels={"moyenne": "Moyenne /20", "ec_name": "Matière"},
#         hover_data={"mediane": ":.2f", "ecart_type": ":.2f", "taux_sous_moy": ":.1f"},
#     )
#     fig.add_vline(x=danger_line, line_dash="dash", line_color=C_DANGER)
#     fig.update_layout(coloraxis_showscale=False)
#     return fig


def create_ranking_chart(stats_ec, danger_line=12):
    # Filtrer les valeurs hors limites
    stats_ec = stats_ec[stats_ec["moyenne"] <= 20].copy()
    if stats_ec.empty:
        return px.bar(title="Aucune donnée valide")

    # Créer un libellé unique (semestre + code UE + EC)
    stats_ec["label"] = (
        "Semestre " +
        stats_ec["semestre"].astype(str)
        + " - "
        + stats_ec["ue_code"]
        + " - "
        + stats_ec["ec_name"]
    )

    fig = px.bar(
        stats_ec,
        x="moyenne",
        y="label",
        orientation="h",
        color="moyenne",
        color_continuous_scale=["#EF4444", "#F59E0B", "#10B981"],
        range_color=[0, 20],
        labels={"moyenne": "Moyenne /20", "label": "Matière (Semestre - UE - EC)"},
        hover_data={"mediane": ":.2f", "ecart_type": ":.2f", "taux_sous_moy": ":.1f"},
    )
    fig.add_vline(x=danger_line, line_dash="dash", line_color=C_DANGER)
    fig.update_layout(coloraxis_showscale=False)
    fig.update_xaxes(range=[0, 20])
    return fig


def create_histogram_box(series, title, danger_line=12):
    """Histogramme + boîte à moustaches pour une série de notes."""
    fig_hist = px.histogram(
        series,
        nbins=20,
        title=title,
        labels={"value": "Note /20", "count": "Nb étudiants"},
        color_discrete_sequence=[C_PRIMARY],
    )
    fig_hist.add_vline(
        x=danger_line, line_dash="dash", line_color=C_DANGER, annotation_text="12/20"
    )
    if not series.empty:
        fig_hist.add_vline(
            x=series.mean(),
            line_dash="dot",
            line_color=C_SUCCESS,
            annotation_text=f"Moy {series.mean():.1f}",
        )
    fig_box = px.box(
        series,
        title=f"Boîte à moustaches",
        labels={"value": "Note /20"},
        color_discrete_sequence=[C_PRIMARY],
    )
    return fig_hist, fig_box


def create_diff_chart(comp):
    """Écart vs moyenne promo par matière."""
    fig = px.bar(
        comp,
        x="diff",
        y="ec_name",
        orientation="h",
        color="diff",
        color_continuous_scale=["#EF4444", "#F8FAFC", "#10B981"],
        range_color=[-5, 5],
        title="Écart vs moyenne de la promotion",
    )
    fig.add_vline(x=0, line_color=C_NEUTRAL)
    fig.update_layout(coloraxis_showscale=False)
    return fig


def create_decision_donut(dec_counts):
    """Camembert (donut) des décisions finales."""
    fig = px.pie(
        dec_counts,
        names="decision_finale",
        values="nb_etudiants",
        hole=0.45,
        title="Répartition des décisions finales",
    )
    return fig


def create_top_echec_ue(taux_echec):
    """Barre horizontale des UE avec les taux d'échec les plus élevés."""
    fig = px.bar(
        x=taux_echec.values,
        y=taux_echec.index,
        orientation="h",
        title="Top 15 UE par taux d'échec (NV)",
        labels={"x": "Taux d'échec (%)", "y": "UE"},
    )
    return fig


def create_taux_reussite_bar(df, x_col, y_col, title, dash_line=50):
    """Graphique en barres du taux de réussite par filière ou niveau."""
    fig = px.bar(df, x=x_col, y=y_col, color=y_col, range_color=[0, 100])
    fig.add_hline(y=dash_line, line_dash="dash")
    return fig


def create_ue_difficiles_stack(df_difficile):
    """Graphique en barres empilées (échec vs rattrapage)."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Échec NV (%)",
            x=df_difficile.index,
            y=df_difficile["Taux NV (%)"],
            marker_color=C_DANGER,
        )
    )
    fig.add_trace(
        go.Bar(
            name="Rattrapage V* (%)",
            x=df_difficile.index,
            y=df_difficile["Taux V* (%)"],
            marker_color=C_WARNING,
        )
    )
    fig.update_layout(
        barmode="stack",
        title="Top 20 matières : échec + rattrapage",
        xaxis_tickangle=-30,
        height=420,
    )
    return fig


def create_rattrapage_pie(ratt_data):
    """Camembert des résultats d'UE (V, V*, NV)."""
    fig = px.pie(
        ratt_data,
        names="Résultat",
        values="Nb UE",
        hole=0.4,
        title="Répartition globale des résultats d'UE",
    )
    return fig


def create_rattrapage_gain_bar(gain_ue):
    """Moyenne des V* par UE."""
    fig = px.bar(
        gain_ue,
        x="moy_Vs",
        y="ue_name",
        orientation="h",
        title="Moyenne des V* par UE (matières 'rattrapables')",
        labels={"moy_Vs": "Moy. UE après rattrapage"},
    )
    return fig


def create_moyennes_histogram(moyennes, mean, median):
    """Histogramme + KDE des moyennes générales."""
    fig = px.histogram(
        moyennes,
        nbins=25,
        title="Distribution des moyennes générales",
        labels={"value": "Moyenne générale /20", "count": "Nb étudiants"},
    )
    # Ajout KDE
    kde_x = np.linspace(moyennes.min(), moyennes.max(), 200)
    kde = stats.gaussian_kde(moyennes)
    scale = len(moyennes) * (moyennes.max() - moyennes.min()) / 25
    fig.add_trace(
        go.Scatter(
            x=kde_x,
            y=kde(kde_x) * scale,
            mode="lines",
            name="KDE",
            line=dict(color=C_DANGER, width=2),
        )
    )
    fig.add_vline(x=12, line_dash="dash", annotation_text="12/20")
    fig.add_vline(x=mean, line_dash="dot", annotation_text=f"Moy {mean:.1f}")
    return fig


def create_mention_bar(counts, order, total_etudiants=None):
    """Barres horizontales des mentions."""
    if total_etudiants is None:
        total_etudiants = counts.sum()
    fig = px.bar(
        x=counts.values,
        y=counts.index,
        orientation="h",
        title="Répartition par mention",
        labels={"x": "Nb étudiants", "y": "Mention"},
    )
    for i, (val, idx) in enumerate(zip(counts.values, counts.index)):
        fig.add_annotation(
            x=val + 0.5,
            y=idx,
            text=f"{val:.0f} ({val/total_etudiants*100:.1f}%)",
            showarrow=False,
            xanchor="left",
            font=dict(size=11),
        )
    return fig


def create_mention_filiere_bar(df, order):
    """Barres empilées des mentions par filière."""
    # Convertir la colonne 'mention' en string pour éviter les catégories pandas
    df = df.copy()
    df["mention"] = df["mention"].astype(str)
    # Filtrer pour ne garder que les catégories réellement présentes
    existing_categories = [cat for cat in order if cat in df["mention"].unique()]
    fig = px.bar(
        df,
        x="filiere",
        y="nb",
        color="mention",
        barmode="stack",
        title="Répartition des mentions par filière",
        category_orders={"mention": existing_categories},
    )
    fig.update_xaxes(tickangle=-20)
    return fig


def create_cross_scatter(ue_stats, x_col, y_col, size_col, hover_name, title):
    """Nuage de points pour analyses croisées."""
    fig = px.scatter(
        ue_stats,
        x=x_col,
        y=y_col,
        size=size_col,
        color=x_col,
        hover_name=hover_name,
        title=title,
    )
    return fig
