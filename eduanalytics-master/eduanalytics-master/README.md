# EduAnalytics - Système d'Analyse des Performances Académiques

## 📋 Description
EduAnalytics est un outil d'analyse et de prédiction des performances académiques étudiantes utilisant la Data Science et le Machine Learning.

## 🗂️ Structure du Projet

```
eduanalytics/
├── data/                      # Données (non versionnées)
│   ├── raw/                   # Données brutes (PDF)
│   ├── processed/             # Données nettoyées
│   └── database/              # Base de données SQLite
│
├── src/                       # Code source
│   ├── __init__.py
│   ├── data_collection/       # Module de collecte de données
│   │   ├── __init__.py
│   │   └── pdf_extractor.py   # Extraction depuis PDF
│   │
│   ├── data_cleaning/         # Module de nettoyage
│   │   ├── __init__.py
│   │   ├── cleaner.py         # Nettoyage des données
│   │   └── validator.py       # Validation des données
│   │
│   ├── database/              # Gestion de la base de données
│   │   ├── __init__.py
│   │   ├── db_manager.py      # Connexion et opérations DB
│   │   └── models.py          # Schéma de la base de données
│   │
│   ├── analysis/              # Analyses (descriptives et prédictives)
│   │   ├── __init__.py
│   │   ├── descriptive.py     # Statistiques descriptives
│   │   ├── clustering.py      # Segmentation des profils
│   │   └── prediction.py      # Modèles prédictifs
│   │
│   └── utils/                 # Utilitaires
│       ├── __init__.py
│       ├── config.py          # Configuration
│       └── helpers.py         # Fonctions auxiliaires
│
├── app/                       # Interface Streamlit
│   ├── Home.py                # Page d'accueil
│   └── pages/                 # Pages de l'application
│       ├── 1_📁_Import_Data.py
│       ├── 2_🧹_Clean_Data.py
│       ├── 3_📊_Analysis.py
│       └── 4_🔮_Predictions.py
│
├── tests/                     # Tests unitaires
│   ├── __init__.py
│   └── test_data_cleaning.py
│
├── notebooks/                 # Jupyter notebooks (exploration)
│   └── exploration.ipynb
│
├── requirements.txt           # Dépendances Python
├── .gitignore                 # Fichiers à ignorer par Git
└── README.md                  # Ce fichier
```

## 🚀 Installation

### Prérequis
- Python 3.8 ou supérieur
- pip (gestionnaire de packages Python)

### Étapes d'installation

1. **Cloner le projet** (ou créer le dossier)
```bash
git clone git@github.com:LRSIA-Ratheil-Research-Team/eduanalytics.git  # à mettre à jour
cd eduanalytics
```

2. **Créer un environnement virtuel** (recommandé)
```bash
#Sur Windows
python -m venv venv

#Sur Linux
python3 -m venv venv

# Activer l'environnement

# Sur Windows:
venv\Scripts\activate

# Sur Linux:
source venv/bin/activate
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

## 💻 Utilisation

### Lancer l'application Streamlit
```bash
streamlit run app/Home.py
```

L'application s'ouvrira dans votre navigateur à l'adresse `http://localhost:8501`

## 📦 Dépendances Principales

- **streamlit**: Interface utilisateur web
- **pandas**: Manipulation de données
- **numpy**: Calculs numériques
- **scikit-learn**: Machine Learning
- **matplotlib/seaborn**: Visualisations
- **PyPDF2/pdfplumber**: Extraction de données PDF
- **sqlalchemy**: Gestion de base de données

## 🔄 Workflow

1. **Import des données** : Charger les PV de notes (PDF)
2. **Nettoyage** : Harmoniser et valider les données
3. **Analyse descriptive** : Générer des statistiques
4. **Analyse prédictive** : Clustering et détection de risques
5. **Visualisation** : Dashboard interactif

## 📝 Phases du Projet

- [x] Phase 1: Collecte des données
- [x] Phase 2: Nettoyage et préparation
- [x] Phase 3: Analyse descriptive
- [ ] Phase 4: Analyse prédictive
- [x] Phase 5: Dashboard et visualisation


