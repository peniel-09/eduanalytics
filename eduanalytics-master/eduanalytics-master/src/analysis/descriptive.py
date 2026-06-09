import os
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from src.utils.config import DATABASE_PATH
from src.utils.helpers import get_annee_etude


def load_data(filiere_filter=None, semestre_filter=None, annee_filter=None):
    """Chargement des données depuis la bd dynamiquement en fonction des condions..."""
    if not os.path.exists(DATABASE_PATH):
        return pd.DataFrame()
    engine = create_engine(f"sqlite:///{DATABASE_PATH}")
    query = "SELECT * FROM resultats_ec"
    conditions = []
    if filiere_filter:
        conditions.append(f"filiere = '{filiere_filter}'")
    if semestre_filter is not None:
        conditions.append(f"semestre = {semestre_filter}")
    if annee_filter:
        conditions.append(f"annee_universitaire = '{annee_filter}'")
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    try:
        df = pd.read_sql_query(query, engine)
    except OperationalError:
        return pd.DataFrame()
    return df


# def moyennes_generales(df):
#     """Moyenne générale et médiane par étudiant (sur tous ses EC)."""
#     # Moyenne par étudiant (toutes notes confondues)
#     moy_etudiant = df.groupby("student_id")["note"].mean().reset_index()
#     return {
#         "moyenne_globale": moy_etudiant["note"].mean(),
#         "mediane_globale": moy_etudiant["note"].median(),
#         "std_globale": moy_etudiant["note"].std(),
#     }


# def taux_reussite_ue(df):
#     """Taux de validation (V ou V*) par UE."""
#     ue_valid = (
#         df[df["resultat_ue"].isin(["V", "V*"])]
#         .groupby("ue_code")["student_id"]
#         .nunique()
#     )
#     ue_total = df.groupby("ue_code")["student_id"].nunique()
#     taux = (ue_valid / ue_total * 100).fillna(0)
#     return taux.sort_values(ascending=False)


# def taux_reussite_semestre(df):
#     """Taux de validation par semestre (basé sur décision finale)."""
#     # Garder une ligne par étudiant et semestre (car décision finale est la même pour tous les EC du semestre)
#     df_dec = df.drop_duplicates(subset=["student_id", "semestre"])
#     total = df_dec.groupby("semestre")["student_id"].nunique()
#     reussis = (
#         df_dec[df_dec["decision_finale"].isin(["Admis", "Continue"])]
#         .groupby("semestre")["student_id"]
#         .nunique()
#     )
#     taux = (reussis / total * 100).fillna(0)
#     return taux


# def distribution_notes_matiere(df, ue_code=None):
#     """Distribution des notes pour une UE spécifique."""
#     if ue_code:
#         df_matiere = df[df["ue_code"] == ue_code]
#     else:
#         df_matiere = df
#     # On prend les notes des EC (pas les moyennes d'UE)
#     return df_matiere["note"].dropna()


# def evolution_performances(df):
#     """Moyenne générale par semestre (tous étudiants)."""
#     # Calculer la moyenne des moyennes générales par semestre
#     moy_sem = (
#         df.drop_duplicates(subset=["student_id", "semestre"])
#         .groupby("semestre")["moyenne_generale"]
#         .mean()
#     )
#     return moy_sem


# def correlation_matières(df, seuil_notes=0):
#     """Matrice de corrélation entre les moyennes d'UE (par étudiant)."""
#     # Créer un tableau pivot : étudiant × UE_code -> moyenne_ue
#     pivot = df.pivot_table(
#         index="student_id", columns="ue_code", values="moyenne_ue", aggfunc="first"
#     )
#     # Supprimer les colonnes avec trop de NaN si nécessaire
#     pivot = pivot.dropna(axis=1, thresh=len(pivot) * 0.3)
#     return pivot.corr()


# def taux_rattrapage_ue(df):
#     """Pourcentage de V* parmi les validations (V ou V*) par UE."""
#     ue_valid = df[df["resultat_ue"].isin(["V", "V*"])]
#     rattrapages = (
#         ue_valid[ue_valid["resultat_ue"] == "V*"]
#         .groupby("ue_code")["student_id"]
#         .nunique()
#     )
#     total_valid = ue_valid.groupby("ue_code")["student_id"].nunique()
#     taux = (rattrapages / total_valid * 100).fillna(0)
#     return taux.sort_values(ascending=False)


# def taux_echec_ue(df):
#     """Pourcentage de NV par UE."""
#     total_etudiants = df.groupby("ue_code")["student_id"].nunique()
#     echecs = df[df["resultat_ue"] == "NV"].groupby("ue_code")["student_id"].nunique()
#     taux = (echecs / total_etudiants * 100).fillna(0)
#     return taux.sort_values(ascending=False)


# def profil_etudiant_resultats(df):
#     """Pour chaque étudiant, nombre de V, V*, NV et ratio de rattrapage."""
#     # Compter les occurrences par étudiant et par résultat
#     profil = df.groupby(["student_id", "resultat_ue"]).size().unstack(fill_value=0)
#     # S'assurer que les colonnes existent
#     for col in ["V", "V*", "NV"]:
#         if col not in profil.columns:
#             profil[col] = 0
#     profil["total_valid"] = profil["V"] + profil["V*"]
#     profil["total_ue"] = profil["V"] + profil["V*"] + profil["NV"]
#     profil["rattrapage_ratio"] = profil["V*"] / (profil["total_valid"] + 1e-6)
#     profil["nv_count"] = profil["NV"]
#     return profil


# def detecter_etudiants_fragiles(df, seuil_nv=3, seuil_rattrapage=0.5):
#     """Retourne la liste des étudiants fragiles (student_id) selon les seuils."""
#     profil = profil_etudiant_resultats(df)
#     fragiles = profil[
#         (profil["nv_count"] >= seuil_nv)
#         | (profil["rattrapage_ratio"] >= seuil_rattrapage)
#     ]
#     return fragiles.index.tolist()
