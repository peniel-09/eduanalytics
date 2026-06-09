import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd
from sqlalchemy import create_engine
from src.utils.config import DATABASE_PATH
from src.data_cleaning.cleaner import clean_data, check_student_uniqueness
from src.data_cleaning.validator import generate_validation_report

st.set_page_config(page_title="Nettoyage des données", layout="wide")
st.title(" Nettoyage et validation des données")

# Chargement des données brutes
engine = create_engine(f"sqlite:///{DATABASE_PATH}")
try:
    df_raw = pd.read_sql_query("SELECT * FROM resultats_ec", engine)
except Exception:
    df_raw = pd.DataFrame()
    st.warning(" Aucune donnée dans la base. Veuillez importer des fichiers PDF.")
    st.stop()

if df_raw.empty:
    st.warning("Aucune donnée à nettoyer.")
    st.stop()

st.subheader("Aperçu des données brutes")
st.dataframe(df_raw.head(10))

# Validation avant nettoyage
st.subheader("Rapport de validation (avant nettoyage)")
report_before = generate_validation_report(df_raw)
col1, col2 = st.columns(2)
col1.metric("Lignes", report_before["nb_lignes"])
col1.metric("Étudiants uniques", report_before["nb_etudiants"])
col1.metric("UE distinctes", report_before["nb_ue"])
col2.metric("Notes hors [0,20]", report_before["notes_range"]["invalid_count"])
col2.metric("Ratio invalide", f"{report_before['notes_range']['invalid_ratio']:.2%}")
# Affichage des semestres séparés
if "semestres" in report_before:
    sem_info = report_before["semestres"]
    if sem_info.get("licence"):
        st.write("**Semestres de Licence :**", ", ".join(map(str, sem_info["licence"])))
    if sem_info.get("master"):
        st.write("**Semestres de Master :**", ", ".join(map(str, sem_info["master"])))
    if not sem_info.get("licence") and not sem_info.get("master"):
        st.write("**Semestres :**", ", ".join(map(str, sem_info.get("values", []))))

# Affichage des incohérences étudiants
if report_before["student_uniqueness"]["nb_issues"] > 0:
    st.warning(
        f"{report_before['student_uniqueness']['nb_issues']} incohérence(s) détectée(s) parmi les étudiants."
    )
    with st.expander(" Détails des incohérences"):
        issues_df = pd.DataFrame(report_before["student_uniqueness"]["issues"])
        st.dataframe(issues_df)
else:
    st.success("Aucune incohérence détectée parmi les étudiants.")

if st.button("Lancer le nettoyage"):
    with st.spinner("Nettoyage en cours..."):
        df_cleaned = clean_data(df_raw.copy())

    st.success("Nettoyage terminé !")

    st.subheader("Aperçu des données nettoyées")
    st.dataframe(df_cleaned.head(10))

    # Rapport après nettoyage
    report_after = generate_validation_report(df_cleaned)
    st.subheader("Rapport de validation (après nettoyage)")
    col1, col2 = st.columns(2)
    col1.metric("Lignes", report_after["nb_lignes"])
    col1.metric(
        "Notes invalides restantes", report_after["notes_range"]["invalid_count"]
    )
    col2.metric("Étudiants", report_after["nb_etudiants"])
    col2.metric("UE", report_after["nb_ue"])

    # Afficher les éventuelles incohérences résiduelles
    if report_after["student_uniqueness"]["nb_issues"] > 0:
        st.warning("Des incohérences persistent après nettoyage (cas complexes).")
    else:
        st.success("Toutes les incohérences ont été corrigées.")

    # Sauvegarde
    st.subheader("Sauvegarde")
    if st.button("Remplacer les données brutes par les données nettoyées"):
        with engine.connect() as conn:
            conn.execute("DROP TABLE IF EXISTS resultats_ec")
        df_cleaned.to_sql("resultats_ec", engine, if_exists="replace", index=False)
        st.success("Base de données mise à jour avec les données nettoyées.")
        st.info("Vous pouvez maintenant passer à l'analyse descriptive.")
