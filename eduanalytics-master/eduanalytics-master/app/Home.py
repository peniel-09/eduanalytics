# app/Home.py
import streamlit as st

st.set_page_config(page_title="EduAnalytics", layout="wide")
st.title("EduAnalytics – Tableau de bord académique")
st.markdown("""
Bienvenue dans **EduAnalytics**, un outil d'aide à la décision pour l'analyse et la prédiction des performances étudiantes.

Utilisez le menu latéral pour :
- **Importer** des relevés de notes (PDF)
- **Nettoyer** et préparer les données
- **Analyser** les performances (statistiques descriptives, clustering)
- **Prédire** les risques d'échec
""")
