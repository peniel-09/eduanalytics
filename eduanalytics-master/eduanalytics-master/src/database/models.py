# src/database/models.py
from sqlalchemy import Column, Integer, String, Float, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from src.utils.config import DATABASE_PATH

Base = declarative_base()


class ResultatEC(Base):
    __tablename__ = "resultats_ec"
    id = Column(Integer, primary_key=True)
    filiere = Column(String(50))
    student_id = Column(String(8), nullable=False, index=True)
    semestre = Column(Integer)
    numero_ordre = Column(String(10))
    ue_code = Column(String(20))
    ue_name = Column(String(100))
    ec_name = Column(String(100))
    note = Column(Float)
    moyenne_ue = Column(Float)
    resultat_ue = Column(String(5))
    decision_finale = Column(String(20))
    moyenne_generale = Column(Float)
    annee_universitaire = Column(String(20))


class MappingEtudiant(Base):
    __tablename__ = "mapping_etudiants"
    id = Column(Integer, primary_key=True)
    student_id = Column(String(8), unique=True, index=True)
    matricule = Column(String(8))
    nom_prenom = Column(String(200))
    filiere = Column(String(50))


def init_db():
    engine = create_engine(f"sqlite:///{DATABASE_PATH}")
    Base.metadata.create_all(engine)
    return engine


def get_session():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    return Session()
