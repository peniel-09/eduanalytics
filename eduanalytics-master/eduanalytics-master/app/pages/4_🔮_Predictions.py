import os
import sys
import importlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd
import plotly.express as px

# ── Rechargement forcé du module clustering pour éviter le cache __pycache__ ──
import src.data_prediction.clustering as _clustering_module

importlib.reload(_clustering_module)

from src.data_prediction.clustering import (
    load_data,
    construire_profil_etudiant,
    preparer_features,
    calculer_linkage,
    trouver_k_naturel,
    couper_arbre,
    resume_clusters,
    projeter_pca,
    figure_dendrogramme,
)
from src.utils.config import DATABASE_PATH
from src.utils.helpers import get_annee_etude

st.set_page_config(
    page_title="Segmentation — EduAnalytics", page_icon="🔮", layout="wide"
)
st.title("Segmentation des profils étudiants")
st.caption(
    "Clustering Hiérarchique Agglomératif (CAH) — critère Ward. "
    "Le nombre de profils émerge des données, sans être fixé a priori."
)

# ── Chargement des données ────────────────────────────────────────────────────
df_raw = load_data()

if df_raw.empty:
    st.warning(
        "Aucune donnée disponible. "
        "Veuillez d'abord importer des données (page 'Import des données')."
    )
    st.stop()

# ── Filtres latéraux ──────────────────────────────────────────────────────────
st.sidebar.header("Filtres")

annees_dispo = sorted(df_raw["annee_universitaire"].dropna().unique())
selected_annee = st.sidebar.selectbox("Année universitaire", ["Toutes"] + annees_dispo)

filieres_dispo = sorted(df_raw["filiere"].dropna().unique())
selected_filiere = st.sidebar.selectbox("Filière", ["Toutes"] + filieres_dispo)

niveaux_dispo = (
    sorted(df_raw["annee"].dropna().unique()) if "annee" in df_raw.columns else []
)
selected_niveau = st.sidebar.selectbox(
    "Niveau (L1 / L2 / L3 / M1 / M2)",
    ["Tous"] + niveaux_dispo,
    help="Le clustering par niveau compare des étudiants au même stade académique.",
)

# ── Appliquer les filtres ─────────────────────────────────────────────────────
df_filtre = df_raw.copy()
if selected_annee != "Toutes":
    df_filtre = df_filtre[df_filtre["annee_universitaire"] == selected_annee]
if selected_filiere != "Toutes":
    df_filtre = df_filtre[df_filtre["filiere"] == selected_filiere]
if selected_niveau != "Tous" and "annee" in df_filtre.columns:
    df_filtre = df_filtre[df_filtre["annee"] == selected_niveau]

if df_filtre.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

# ── Construction du profil étudiant ──────────────────────────────────────────
with st.spinner("Construction des profils étudiants..."):
    df_profil = construire_profil_etudiant(df_filtre)

if df_profil.empty:
    st.warning("Impossible de construire les profils étudiants avec ces données.")
    st.stop()

nb_etudiants = df_profil["student_id"].nunique()

st.sidebar.markdown("---")
st.sidebar.metric("Étudiants analysés", nb_etudiants)
st.sidebar.metric("Enregistrements", len(df_profil))

if nb_etudiants < 3:
    st.warning("Pas assez d'étudiants pour un clustering significatif (minimum 3).")
    st.stop()

# ── Calcul du linkage + k suggéré (UNE SEULE FOIS, source de vérité unique) ──
try:
    X_scaled, df_clean = preparer_features(df_profil)
    Z = calculer_linkage(X_scaled)
    k_suggere = trouver_k_naturel(Z)  # ← valeur canonique, utilisée partout
except ValueError as e:
    st.error(str(e))
    st.stop()

# ── Onglets ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Dendrogramme",
        "Profils",
        "Résumé",
        "Détail",
    ]
)

# ── Onglet 1 : Dendrogramme ───────────────────────────────────────────────────
with tab1:
    st.header("Dendrogramme — structure naturelle des groupes")
    st.markdown(
        "Le dendrogramme montre comment les étudiants se regroupent progressivement. "
        "**Plus la barre de fusion est haute, plus les groupes fusionnés sont différents.** "
        "La ligne rouge matérialise la coupure : en dessous → même profil, au dessus → profils distincts."
    )

    col_k, col_info = st.columns([1, 3])
    with col_k:
        max_k = max(k_suggere, nb_etudiants - 1)
        k_choisi = st.number_input(
            "Nombre de profils (k)",
            min_value=2,
            max_value=max_k,
            value=k_suggere,  # ← même variable que le message
            help=f"Valeur suggérée par analyse du dendrogramme : {k_suggere}",
        )
    with col_info:
        st.info(
            f"La CAH suggère **k = {k_suggere}** profil(s) pour cette sélection. "
            f"Vous pouvez ajuster et observer l'impact sur le dendrogramme."
        )

    # figure_dendrogramme reçoit k_choisi (int) — pas de second appel à trouver_k_naturel
    fig_dendo = figure_dendrogramme(Z, df_clean, k=int(k_choisi))
    st.pyplot(fig_dendo, use_container_width=True)

    st.caption(
        "Lecture : chaque feuille = un étudiant (ou groupe d'étudiants si tronqué). "
        "La hauteur de chaque jonction = coût de fusion (distance de Ward). "
        "On coupe là où la hauteur fait le plus grand saut."
    )

    st.session_state["k_clustering"] = int(k_choisi)

# ── Onglet 2 : Profils ────────────────────────────────────────────────────────
with tab2:
    st.header("Profils identifiés")

    k_actif = st.session_state.get("k_clustering", k_suggere)

    with st.spinner("Clustering en cours..."):
        df_clustered = couper_arbre(Z, df_clean, k=k_actif)
        df_clustered = projeter_pca(X_scaled, df_clustered)

    st.session_state["df_clustered"] = df_clustered

    st.subheader("Visualisation PCA — projection 2D")
    variance = df_clustered["variance_expliquee"].iloc[0]
    st.caption(
        f"Les deux composantes PCA résument **{variance}%** de la variance totale des features. "
        "Chaque point = un étudiant."
    )
    fig_pca = px.scatter(
        df_clustered,
        x="pca_x",
        y="pca_y",
        color="cluster_label",
        hover_data=[
            "student_id",
            "filiere",
            "annee",
            "moyenne_generale_mean",
            "resultat_final",
        ],
        labels={
            "pca_x": "Composante principale 1",
            "pca_y": "Composante principale 2",
            "cluster_label": "Profil",
        },
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig_pca.update_traces(marker=dict(size=9, opacity=0.8))
    fig_pca.update_layout(legend_title_text="Profil")
    st.plotly_chart(fig_pca, use_container_width=True)

    st.subheader("Répartition des profils")
    col_pie, col_bar = st.columns(2)

    counts = df_clustered["cluster_label"].value_counts().reset_index()
    counts.columns = ["Profil", "Nb étudiants"]

    with col_pie:
        fig_pie = px.pie(
            counts,
            names="Profil",
            values="Nb étudiants",
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_bar:
        fig_bar = px.bar(
            counts.sort_values("Nb étudiants"),
            x="Nb étudiants",
            y="Profil",
            orientation="h",
            color="Profil",
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig_bar.update_layout(showlegend=False)
        st.plotly_chart(fig_bar, use_container_width=True)

# ── Onglet 3 : Résumé ─────────────────────────────────────────────────────────
with tab3:
    st.header("Résumé des profils")

    if "df_clustered" not in st.session_state:
        st.info("Consultez d'abord l'onglet 'Profils'.")
    else:
        df_c = st.session_state["df_clustered"]
        df_res = resume_clusters(df_c)

        PROFILS_DESC = {
            "Excellent régulier": "Bonne moyenne, peu ou pas de rattrapage, résultats homogènes.",
            "Rattrapeur résilient": "Recourt souvent au rattrapage mais s'en sort bien.",
            "Niveau intermédiaire": "Profil moyen avec quelques irrégularités.",
            "Fragile chronique": "Faible taux de réussite, nombreux NV persistants.",
            "En décrochage": "Fort recours au rattrapage avec mauvais résultats.",
        }

        for _, row in df_res.iterrows():
            label = row["cluster_label"]
            label_racine = label.split(" (Groupe")[0]
            desc = PROFILS_DESC.get(label_racine, "Profil identifié par les données.")
            with st.expander(
                f"**{label}** — {int(row['nb_etudiants'])} étudiant(s) "
                f"({row['nb_etudiants']/len(df_c)*100:.1f}%)"
            ):
                st.caption(desc)
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Moyenne générale", f"{row['moyenne_generale']:.2f} / 20")
                c2.metric("Taux de réussite", f"{row['taux_reussite_moyen']*100:.1f}%")
                c3.metric("Taux V*", f"{row['taux_rattrapage_moyen']*100:.1f}%")
                c4.metric("UE échouées (moy)", f"{row['nb_ue_nv_moyen']:.1f}")

        st.subheader("Tableau comparatif")
        df_display = df_res.rename(
            columns={
                "cluster_label": "Profil",
                "nb_etudiants": "Nb étudiants",
                "moyenne_generale": "Moy. générale",
                "ecart_type_moyen": "Écart-type UE",
                "taux_reussite_moyen": "Taux réussite",
                "taux_rattrapage_moyen": "Taux V*",
                "nb_ue_nv_moyen": "UE échouées",
                "taux_admis": "% Admis",
            }
        )
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        csv = df_c.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Télécharger les résultats (CSV)",
            csv,
            "profils_etudiants.csv",
            "text/csv",
        )

# ── Onglet 4 : Détail ─────────────────────────────────────────────────────────
with tab4:
    st.header("Détail par étudiant")

    if "df_clustered" not in st.session_state:
        st.info("Consultez d'abord l'onglet 'Profils'.")
    else:
        df_c = st.session_state["df_clustered"]

        profils_dispo = ["Tous"] + sorted(df_c["cluster_label"].unique())
        selected_profil = st.selectbox("Filtrer par profil", profils_dispo)

        df_detail = (
            df_c
            if selected_profil == "Tous"
            else df_c[df_c["cluster_label"] == selected_profil]
        )

        cols_affich = [
            c
            for c in [
                "student_id",
                "filiere",
                "annee",
                "semestre",
                "cluster_label",
                "moyenne_generale_mean",
                "taux_reussite",
                "taux_rattrapage",
                "nb_ue_nv",
                "nb_ue_vstar",
                "resultat_final",
            ]
            if c in df_detail.columns
        ]

        st.dataframe(
            df_detail[cols_affich]
            .sort_values("moyenne_generale_mean", ascending=False)
            .reset_index(drop=True),
            use_container_width=True,
            hide_index=True,
        )
        st.caption(
            f"{len(df_detail)} étudiant(s) — les profils sont des résultats statistiques, "
            "non des jugements individuels."
        )
