import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd
import tempfile
import re
import os
from sqlalchemy import create_engine, text
from src.data_collection.pdf_extractor import PDFExtractor
from src.database.db_manager import save_results_to_db
from src.utils.config import DATABASE_PATH

st.set_page_config(page_title="Import des données", layout="wide")
st.title("Import des relevés de notes")

# --- Saisie de l'année universitaire ---
st.subheader("Informations générales")
annee_univ = st.text_input(
    "Année universitaire (ex: 2020-2021)", placeholder="2020-2021"
)
if not annee_univ:
    st.warning("Veuillez saisir l'année universitaire avant d'importer.")
    st.stop()

# 1. Validation du format
if not re.match(r"^\d{4}-\d{4}$", annee_univ):
    st.error("Format d'année invalide. Utilisez 'AAAA-AAAA' (ex: 2020-2021).")
    st.stop()

# 2. Vérification de l'existence dans la base
engine = create_engine(f"sqlite:///{DATABASE_PATH}")
if os.path.exists(DATABASE_PATH):
    try:
        existing_years = pd.read_sql_query(
            "SELECT DISTINCT annee_universitaire FROM resultats_ec", engine
        )["annee_universitaire"].tolist()
    except:
        existing_years = []
    if annee_univ in existing_years:
        st.warning(f"L'année {annee_univ} est déjà présente dans la base de données.")
        choix = st.radio(
            "Action à mener :",
            [
                "Annuler l'import",
                "Remplacer les données de cette année (supprimer puis importer)",
            ],
            index=0,
        )
        if choix == "Annuler l'import":
            st.stop()
        else:
            with engine.connect() as conn:
                conn.execute(
                    text(
                        f"DELETE FROM resultats_ec WHERE annee_universitaire = '{annee_univ}'"
                    )
                )
                conn.commit()
            st.success(
                f"Données de {annee_univ} supprimées. Vous pouvez maintenant importer."
            )

# --- Upload des fichiers ---
uploaded_files = st.file_uploader(
    "Téléverser des fichiers PDF ou Excel/CSV",
    type=["pdf", "xlsx", "csv"],
    accept_multiple_files=True,
)

if uploaded_files:
    all_data = []
    all_mappings = []
    for file in uploaded_files:
        with st.spinner(f"Traitement de {file.name}..."):
            with tempfile.NamedTemporaryFile(delete=False, suffix=file.name) as tmp:
                tmp.write(file.getbuffer())
                tmp_path = Path(tmp.name)

            try:
                if file.name.endswith(".pdf"):
                    extractor = PDFExtractor(tmp_path)
                    df = extractor.extract()
                    mapping = extractor.get_mapping()
                # Ajout de la colonne année universitaire
                df["annee_universitaire"] = annee_univ
                all_data.append(df)
                all_mappings.append(mapping)
            except Exception as e:
                st.error(f"Erreur sur {file.name} : {e}")
                continue

    if all_data:
        df_final = pd.concat(all_data, ignore_index=True)
        mapping_final = pd.concat(all_mappings, ignore_index=True).drop_duplicates(
            subset="student_id"
        )

        st.success(
            f"Importé : {len(df_final)} lignes de résultats, {len(mapping_final)} étudiants uniques."
        )
        st.dataframe(df_final.head(10))

        if "filiere" in df_final.columns:
            st.subheader("Résumé par filière")
            filiere_stats = df_final.groupby("filiere").agg(
                nb_etudiants=("student_id", "nunique"), nb_notes=("note", "count")
            )
            st.dataframe(filiere_stats)
        else:
            st.warning(
                "La colonne 'filiere' n'a pas été extraite. Vérifiez la détection dans le PDF."
            )

        with st.expander("Voir le mapping (identifiants anonymes ↔ réels)"):
            st.dataframe(mapping_final.head(10))

        if st.button("Enregistrer en base de données"):
            save_results_to_db(df_final, mapping_final)
            st.success("Données sauvegardées dans la base SQLite.")
