import pandas as pd
from sqlalchemy import create_engine
from src.utils.config import DATABASE_PATH
from src.database.models import init_db, ResultatEC, MappingEtudiant, get_session
from src.utils.helpers import get_annee_etude


def save_results_to_db(df_results: pd.DataFrame, df_mapping: pd.DataFrame):
    # Ajouter les colonnes annee et classe en utilisant get_annee_etude
    df_results["annee"] = df_results.apply(
        lambda row: get_annee_etude(row["semestre"], row["filiere"]), axis=1
    )
    df_results["classe"] = df_results["annee"] + " " + df_results["filiere"]

    engine = create_engine(f"sqlite:///{DATABASE_PATH}")
    df_results.to_sql("resultats_ec", engine, if_exists="append", index=False)
    df_mapping.to_sql("mapping_etudiants", engine, if_exists="append", index=False)


def get_students_by_filiere(filiere: str):
    """Retourne la liste des student_id pour une filière donnée."""
    session = get_session()
    results = (
        session.query(ResultatEC.student_id)
        .filter(ResultatEC.filiere == filiere)
        .distinct()
        .all()
    )
    return [r[0] for r in results]


def get_student_data(student_id: str):
    """Retourne toutes les lignes de résultats pour un étudiant."""
    session = get_session()
    return session.query(ResultatEC).filter(ResultatEC.student_id == student_id).all()


def add_classe_column(df: pd.DataFrame) -> pd.DataFrame:
    df["annee"] = df["semestre"].apply(semestre_to_annee)
    df["classe"] = df["annee"] + " " + df["filiere"]
    return df
