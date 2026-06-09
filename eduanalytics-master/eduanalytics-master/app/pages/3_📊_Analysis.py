import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd

from src.analysis.descriptive import load_data
from src.utils.helpers import get_annee_etude
from src.database.models import get_session
from src.analysis.dashboard_metrics import *
from src.visualization.dashboard_charts import *

# Configuration Streamlit
st.set_page_config(
    page_title="EduAnalytics — Tableau de bord académique",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Chargement des données
df_all = load_data()
if df_all.empty:
    st.warning("Aucune donnée. Veuillez d'abord importer des fichiers.")
    st.stop()

# Ajout de la colonne année
df_all["annee"] = df_all.apply(
    lambda row: get_annee_etude(row["semestre"], row["filiere"]), axis=1
)

# Récupération du mapping (noms, matricules)
session = get_session()
mapping = pd.read_sql("SELECT * FROM mapping_etudiants", session.bind)
session.close()

# Filtres latéraux
st.sidebar.title("Filtres")

# Année universitaire
annees_univ = sorted(df_all["annee_universitaire"].dropna().unique(), reverse=True)

sel_annee_univ = st.sidebar.selectbox(
    "Année universitaire", ["Toutes"] + list(annees_univ)
)

# Filière
filieres = sorted(df_all["filiere"].dropna().unique())
sel_filiere = st.sidebar.selectbox("Filière", ["Toutes"] + filieres)

# Niveau
niveaux = sorted(df_all["annee"].dropna().unique())
sel_niveau = st.sidebar.selectbox("Niveau", ["Tous"] + list(niveaux))

# Semestre
semestres = sorted(df_all["semestre"].dropna().unique())
sel_sem = st.sidebar.selectbox("Semestre", ["Tous"] + [str(s) for s in semestres])

# Application des filtres
df = df_all.copy()

df_filtre = df_all.copy()

if sel_annee_univ != "Toutes":
    df_filtre = df_filtre[df_filtre["annee_universitaire"] == sel_annee_univ]

filieres = sorted(df_filtre["filiere"].dropna().unique())

if sel_filiere != "Toutes":
    df = df[df["filiere"] == sel_filiere]

if sel_niveau != "Tous":
    df = df[df["annee"] == sel_niveau]

if sel_sem != "Tous":
    df = df[df["semestre"] == int(sel_sem)]

if df.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

# Préparation des DataFrames intermédiaires
df_valid = df[df["resultat_ue"].isin(["V", "V*", "NV"])].copy()
df_notes = df[df["note"].notna()].copy()
df_etudiants = df.drop_duplicates(subset=["student_id", "semestre"])[
    [
        "student_id",
        "semestre",
        "filiere",
        "annee",
        "classe",
        "moyenne_generale",
        "decision_finale",
    ]
].dropna(subset=["moyenne_generale"])

# Métriques globales
metrics = compute_global_metrics(df_etudiants, df_valid)
total_etu = metrics["total_etu"]
moy_glob = metrics["moy_glob"]
med_glob = metrics["med_glob"]
taux_reussite = metrics["taux_reussite"]
taux_rattrapage_pct = metrics["taux_rattrapage_pct"]

# En-tête
st.markdown(
    f"""
    <h1 style='margin-bottom:0'>Tableau de bord académique</h1>
    <p style='color:#6B7280;font-size:1rem'>
        {total_etu} étudiants • {df['filiere'].nunique()} filières •
        Semestre(s) : {', '.join(str(s) for s in sorted(df['semestre'].unique()))}
    </p>
    <hr>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric(" Étudiants", total_etu)
c2.metric(" Moyenne promo", f"{moy_glob:.2f}/20")
c3.metric(" Médiane promo", f"{med_glob:.2f}/20")
c4.metric(" Taux de réussite", f"{taux_reussite:.1f}%")
c5.metric(" Passés en rattrapage", f"{taux_rattrapage_pct:.1f}%")


# Débogage : afficher les UE des masters SIRI
# st.subheader("🔍 Débogage - UE Masters SIRI")
# mask_master_siri = df_filtre["filiere"].str.contains(
#     "Master.*Sécurité Informatique", case=False, na=False
# )
# if mask_master_siri.any():
#     df_master = df_filtre[mask_master_siri]
#     ue_info = (
#         df_master[["semestre", "ue_code", "ue_name", "ec_name"]]
#         .drop_duplicates()
#         .sort_values(["semestre", "ue_code"])
#     )
#     st.dataframe(ue_info)

#     # Compter les EC par UE et semestre
#     count_ec = (
#         df_master.groupby(["semestre", "ue_code", "ue_name"])
#         .size()
#         .reset_index(name="nb_ec")
#     )
#     st.write("Nombre d'EC par UE et semestre :")
#     st.dataframe(count_ec)
# else:
#     st.info("Aucune donnée master SIRI trouvée.")


# Voir l'étudiant manquant

# ids_df = set(df["student_id"].unique())
# ids_df_etudiants = set(df_etudiants["student_id"].unique())

# ids_manquants = ids_df - ids_df_etudiants

# etudiants_manquants = df[df["student_id"].isin(ids_manquants)]

# etudiants_manquants = etudiants_manquants[
#     ["student_id", "semestre", "filiere", "moyenne_generale", "decision_finale"]
# ].drop_duplicates()

# print(etudiants_manquants)

# st.dataframe(etudiants_manquants)


st.markdown("---")

# Onglets
tab1, tab3, tab4, tab5 = st.tabs(
    [
        " Notes par matière",
        # " Profil étudiant",
        " Résultats & admissions",
        " Analyse du rattrapage",
        " Distribution des moyennes",
        # " Analyses croisées",
    ]
)

# ----------------------------------------------------------------------
# ONGLET 1 : Notes par matière
# ----------------------------------------------------------------------
with tab1:
    st.header(" Statistiques des notes par matière (EC)")
    stats_ec = compute_stats_ec(df_notes)
    fig_rank = create_ranking_chart(stats_ec)
    st.plotly_chart(fig_rank, use_container_width=True)

    st.subheader(" Détail d'une matière")
    ec_list = sorted(df_notes["ec_name"].dropna().unique())
    sel_ec = st.selectbox("Choisir une matière (EC)", ec_list)
    series = get_ec_detail(df_notes, sel_ec)
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Moyenne", f"{series.mean():.2f}")
    col2.metric("Médiane", f"{series.median():.2f}")
    col3.metric("Écart-type", f"{series.std():.2f}")
    col4.metric("Note max", f"{series.max():.1f}")
    col5.metric("Note min", f"{series.min():.1f}")
    sous_moy = (series < 12).mean() * 100
    st.caption(f" **{sous_moy:.1f}%** des étudiants sont sous la moyenne (< 12/20)")

    fig_hist, fig_box = create_histogram_box(
        series, f" Distribution des notes — {sel_ec}"
    )
    col_h, col_b = st.columns(2)
    with col_h:
        st.plotly_chart(fig_hist, use_container_width=True)
    with col_b:
        st.plotly_chart(fig_box, use_container_width=True)

    # Test de normalité
    stat_sw, p_sw = shapiro_normality_test(series)
    if p_sw is not None:
        if p_sw > 0.05:
            st.info(
                f" Test de Shapiro-Wilk : p={p_sw:.3f} → Distribution probablement normale"
            )
        elif series.skew() > 0.5:
            st.warning(
                f" Test de Shapiro-Wilk : p={p_sw:.3f} → Distribution asymétrique à droite"
            )
        elif series.skew() < -0.5:
            st.warning(
                f" Test de Shapiro-Wilk : p={p_sw:.3f} → Distribution asymétrique à gauche"
            )
        else:
            st.warning(
                f" Test de Shapiro-Wilk : p={p_sw:.3f} → Distribution non normale"
            )

    # Tableau récapitulatif
    # st.subheader(" Tableau récapitulatif toutes matières")
    # display_df = stats_ec[
    #     [
    #         "ec_name",
    #         "ue_name",
    #         "moyenne",
    #         "mediane",
    #         "ecart_type",
    #         "note_max",
    #         "note_min",
    #         "taux_sous_moy",
    #         "nb_notes",
    #     ]
    # ].copy()
    # display_df.columns = [
    #     "Matière",
    #     "UE",
    #     "Moyenne",
    #     "Médiane",
    #     "Écart-type",
    #     "Max",
    #     "Min",
    #     "% < 10",
    #     "Nb notes",
    # ]
    # display_df = display_df.sort_values("Moyenne")
    # st.dataframe(
    #     display_df.style.format(
    #         {
    #             "Moyenne": "{:.2f}",
    #             "Médiane": "{:.2f}",
    #             "Écart-type": "{:.2f}",
    #             "Max": "{:.1f}",
    #             "Min": "{:.1f}",
    #             "% < 10": "{:.1f}%",
    #         }
    #     ).applymap(
    #         lambda x: (
    #             "background-color:#fee2e2"
    #             if isinstance(x, float) and x < 8
    #             else (
    #                 "background-color:#fef3c7"
    #                 if isinstance(x, float) and x < 12
    #                 else (
    #                     "background-color:#d1fae5"
    #                     if isinstance(x, float) and x >= 14
    #                     else ""
    #                 )
    #             )
    #         ),
    #         subset=["Moyenne"],
    #     ),
    #     use_container_width=True,
    #     height=400,
    # )

    # Heatmap de corrélation
    st.subheader(" Heatmap de corrélation entre matières (UE)")
    pivot_corr = df_notes.pivot_table(
        index="student_id", columns="ue_name", values="moyenne_ue", aggfunc="first"
    )
    pivot_corr = pivot_corr.dropna(axis=1, thresh=int(len(pivot_corr) * 0.3))
    if pivot_corr.shape[1] >= 2:
        corr = pivot_corr.corr()
        fig_corr = px.imshow(
            corr,
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            title="Corrélation entre les moyennes d'UE",
        )
        fig_corr.update_layout(height=500)
        st.plotly_chart(fig_corr, use_container_width=True)
        st.caption(
            "**Lecture :** 1 = forte corrélation positive · -1 = corrélation négative · 0 = indépendance"
        )
    else:
        st.info("Pas assez de données pour une matrice de corrélation.")

# ----------------------------------------------------------------------
# ONGLET 3 : Résultats & admissions
# ----------------------------------------------------------------------
with tab3:
    st.header(" Statistiques sur les résultats et admissions")
    adm_stats = compute_admission_stats(df_etudiants, df_valid)
    total_etu_adm = adm_stats["total_etu"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Admis (session normale)",
        adm_stats["admis_normale"],
        f"{adm_stats['admis_normale']/total_etu_adm*100:.1f}%",
    )
    c2.metric(
        "Continue / Enjambement",
        adm_stats["admis_continue"],
        f"{adm_stats['admis_continue']/total_etu_adm*100:.1f}%",
    )
    c3.metric(
        "Redoublants",
        adm_stats["redoublants"],
        f"{adm_stats['redoublants']/total_etu_adm*100:.1f}%",
    )
    c4.metric(
        "Avec au moins 1 UE via rattrapage",
        adm_stats["via_rattrapage"],
        f"{adm_stats['via_rattrapage']/total_etu_adm*100:.1f}%",
    )

    dec_counts = compute_decision_counts(df_etudiants)
    dec_counts.columns = ["decision_finale", "nb_etudiants"]
    col_d1, col_d2 = st.columns(2)
    with col_d1:
        fig_donut = create_decision_donut(dec_counts)
        st.plotly_chart(fig_donut, use_container_width=True)
    with col_d2:
        taux_echec_top = compute_taux_echec_ue_top(df_valid)
        fig_echec = create_top_echec_ue(taux_echec_top)
        st.plotly_chart(fig_echec, use_container_width=True)

    st.subheader(" Taux de réussite par filière et par niveau")
    admis_set = {"Admis", "Continue", "Enjambement"}
    taux_filiere = compute_taux_reussite_par_filiere(df_etudiants, admis_set)
    taux_niveau = compute_taux_reussite_par_niveau(df_etudiants, admis_set)
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fig_fil = create_taux_reussite_bar(
            taux_filiere, "filiere", "taux_reussite", "Taux de réussite par filière"
        )
        st.plotly_chart(fig_fil, use_container_width=True)
    with col_f2:
        fig_niv = create_taux_reussite_bar(
            taux_niveau, "annee", "taux_reussite", "Taux de réussite par niveau"
        )
        st.plotly_chart(fig_niv, use_container_width=True)

    st.subheader(" Matières structurellement difficiles (échec élevé)")
    difficile_df = compute_ue_difficiles(df_valid)
    fig_stack = create_ue_difficiles_stack(difficile_df)
    st.plotly_chart(fig_stack, use_container_width=True)

# ----------------------------------------------------------------------
# ONGLET 4 : Rattrapage
# ----------------------------------------------------------------------
with tab4:
    st.header(" Analyse approfondie du rattrapage")
    st.caption(
        "**Légende :** V = validé session normale · V* = validé via rattrapage · NV = non validé"
    )

    ratt_stats = compute_rattrapage_stats(df_valid, total_etu)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Étudiants passés en rattrapage",
        ratt_stats["etu_rattrapage"],
        f"{ratt_stats['etu_rattrapage']/total_etu*100:.1f}% de la promo",
    )
    c2.metric(
        "Réussi via rattrapage",
        ratt_stats["etu_reussi_ratt"],
        f"{ratt_stats['taux_succes_ratt']:.1f}% de ceux en rattrapage",
    )
    c3.metric(
        "UE validées au rattrapage (V*)",
        ratt_stats["n_vs"],
        f"{ratt_stats['n_vs']/ratt_stats['total_ue_obs']*100:.1f}% des UE",
    )
    c4.metric(
        "UE en échec final (NV)",
        ratt_stats["n_nv"],
        f"{ratt_stats['n_nv']/ratt_stats['total_ue_obs']*100:.1f}% des UE",
    )

    ratt_pie_data = pd.DataFrame(
        {
            "Résultat": ["V (session normale)", "V* (rattrapage)", "NV (échec)"],
            "Nb UE": [ratt_stats["n_v"], ratt_stats["n_vs"], ratt_stats["n_nv"]],
        }
    )
    fig_ratt_pie = create_rattrapage_pie(ratt_pie_data)
    gain_ue = compute_rattrapage_ue_gain(df_valid)
    col_r1, col_r2 = st.columns(2)
    with col_r1:
        st.plotly_chart(fig_ratt_pie, use_container_width=True)
    with col_r2:
        fig_gain = create_rattrapage_gain_bar(gain_ue)
        st.plotly_chart(fig_gain, use_container_width=True)

# ----------------------------------------------------------------------
# ONGLET 5 : Distribution des moyennes
# ----------------------------------------------------------------------
with tab5:
    st.header(" Distribution des moyennes générales")
    dist = compute_distribution_moyennes(df_etudiants)
    moyennes = dist["moyennes"]
    mean = dist["mean"]
    median = dist["median"]
    std = dist["std"]
    ecart_moy_med = abs(mean - median)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Moyenne", f"{mean:.2f}")
    col2.metric("Médiane", f"{median:.2f}")
    col3.metric("Écart-type", f"{std:.2f}")
    col4.metric(
        "Écart moy/médiane",
        f"{ecart_moy_med:.2f}",
        help="< 0.5 : homogène | > 1 : hétérogène",
    )
    if ecart_moy_med > 1:
        st.warning(
            " Écart important entre moyenne et médiane : la promotion est **hétérogène**."
        )
    elif ecart_moy_med < 0.3:
        st.success(" Moyenne et médiane proches : la promotion est **homogène**.")

    fig_moy = create_moyennes_histogram(moyennes, mean, median)
    st.plotly_chart(fig_moy, use_container_width=True)

    mentions_counts, mention_filiere, ordre_mentions = compute_mentions(df_etudiants)
    fig_men = create_mention_bar(mentions_counts, ordre_mentions)
    st.plotly_chart(fig_men, use_container_width=True)

    st.subheader(" Tableau des mentions")
    mention_table = pd.DataFrame(
        {
            "Mention": ordre_mentions,
            "Nb étudiants": mentions_counts.values.astype(int),
            "Proportion (%)": (mentions_counts.values / len(moyennes) * 100).round(1),
        }
    )
    st.dataframe(
        mention_table.style.format({"Proportion (%)": "{:.1f}%"}),
        use_container_width=True,
        hide_index=True,
    )

    st.subheader(" Distribution des mentions par filière")
    fig_men_fil = create_mention_filiere_bar(mention_filiere, ordre_mentions)
    st.plotly_chart(fig_men_fil, use_container_width=True)
