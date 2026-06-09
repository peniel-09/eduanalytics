import re
import hashlib
import pdfplumber
import pandas as pd
from pathlib import Path


class PDFExtractor:
    def __init__(self, pdf_path: Path):
        self.pdf_path = pdf_path
        self.current_semester = None
        self.current_filiere = None  # initialisé à None
        self.ue_list = []
        self.data = []
        self.mapping = {}
        self.in_table = False

    def extract(self):
        with pdfplumber.open(self.pdf_path) as pdf:

            for page_num, page in enumerate(pdf.pages, start=1):

                before = len(self.data)

                self._process_page(page, page_num)

                after = len(self.data)

                print(f"Page {page_num}: " f"{after - before} enregistrements créés")

        print("\n========================")
        print("Etudiants uniques :", len(self.mapping))
        print("Lignes extraites :", len(self.data))
        print("========================\n")

        return pd.DataFrame(self.data)

    def get_mapping(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {"student_id": sid, "matricule": m, "nom_prenom": n, "filiere": f}
                for sid, (m, n, f) in self.mapping.items()
            ]
        )

    def _process_page(self, page, page_num):
        text = page.extract_text()

        print(f"\n===== PAGE {page_num} =====")

        if not text:
            print("Aucun texte extrait")
            return

        # Débogage
        print(text[:500])

        # Normalisation
        normalized = " ".join(text.split())

        # -------------------------
        # Détection de la filière
        # -------------------------
        filiere_patterns = {
            r"Licence\s+Sécurité\s+Informatique": "Licence Sécurité Informatique",
            r"Licence\s+Génie\s+Logiciel": "Licence Génie Logiciel",
            r"Licence\s+SIRI": "Licence SIRI",
            r"Licence\s+Internet\s+et\s+Multimédia": "Licence Internet et Multimédia",
            r"Licence\s+Intelligence\s+Artificielle": "Licence Intelligence Artificielle",
            r"Licence\s+Systèmes\s+Embarqués\s+et\s+IOT": "Licence Systèmes Embarqués et IOT",
            r"Master\s+SIRI": "Master SIRI",
            r"Master\s+Génie\s+Logiciel": "Master Génie Logiciel",
            r"Master\s+Sécurité\s+Informatique": "Master Sécurité Informatique",
        }

        for pattern, filiere_name in filiere_patterns.items():
            if re.search(pattern, normalized, re.IGNORECASE):
                self.current_filiere = filiere_name
                break

        if self.current_filiere is None:
            self.current_filiere = "Inconnue"

        # -------------------------
        # Détection du semestre
        # -------------------------
        sem_match = re.search(
            r"SEMESTRE\s*(\d+)",
            text,
            re.IGNORECASE,
        )

        if sem_match:
            new_semester = int(sem_match.group(1))
            if new_semester != self.current_semester:
                self.current_semester = new_semester
                self.ue_list = self._extract_ue_headers(text)

        # -------------------------
        # Extraction des étudiants
        # -------------------------
        lines = text.split("\n")
        student_lines = []

        student_pattern = re.compile(r"^\s*\d+\s+\d{6,12}\s+")

        for line in lines:

            line = line.strip()

            if not line:
                continue

            # Début explicite d'un tableau
            if re.search(
                r"N°\s*Matricule",
                line,
                re.IGNORECASE,
            ):
                self.in_table = True
                continue

            # Fin explicite
            if re.search(
                r"STATISTIQUE|STATISTIQUES|RÉPARTITION|REPARTITION",
                line,
                re.IGNORECASE,
            ):
                self.in_table = False
                continue

            # Cas important :
            # certaines pages continuent directement le tableau
            if student_pattern.match(line):
                self.in_table = True
                student_lines.append(line)
                continue

            # si on est dans un tableau
            if self.in_table and student_pattern.match(line):
                student_lines.append(line)

        print(
            f"Semestre={self.current_semester} | "
            f"UE={len(self.ue_list)} | "
            f"Étudiants détectés={len(student_lines)}"
        )

        for line in student_lines:
            try:
                self._parse_student_line(line)
            except Exception as e:
                print(f"Erreur ligne : {line}")
                print(e)

    def _extract_ue_headers(self, text: str):
        ue_list = []
        lines = text.split("\n")
        current_ue = None
        for line in lines:
            # ue_match = re.match(r"UE:(\w+)\s*=\s*(.*)", line)
            ue_match = re.match(r"UE\s*:\s*(\w+)\s*=\s*(.*)", line)
            if ue_match:
                if current_ue:
                    ue_list.append(current_ue)
                current_ue = {
                    "code": ue_match.group(1),
                    "name": ue_match.group(2).strip(),
                    "ecs": [],
                }
            elif current_ue and re.match(r"EC\d?\s*=", line):
                ec_match = re.match(r"EC\d?\s*=\s*(.*)", line)
                if ec_match:
                    current_ue["ecs"].append(ec_match.group(1).strip())
        if current_ue:
            ue_list.append(current_ue)
        return ue_list

    def _parse_student_line(self, line: str):
        parts = line.strip().split()
        if len(parts) < 5:
            return

        # --- 1. Identifiants ---
        num_ordre = parts[0]
        matricule = parts[1]
        idx = 2
        nom_prenom = []
        while idx < len(parts) and not re.match(r"^\d+(?:\.\d+)?$", parts[idx]):
            nom_prenom.append(parts[idx])
            idx += 1
        nom_prenom = " ".join(nom_prenom)
        student_id = hashlib.md5(matricule.strip().encode("utf-8")).hexdigest()[:8]

        if student_id not in self.mapping:
            self.mapping[student_id] = (matricule, nom_prenom, self.current_filiere)

        # --- 2. Parcours des UE ---
        ue_data = []
        for ue in self.ue_list:
            nb_ec = len(ue["ecs"])
            if nb_ec == 0:
                continue
            notes = []
            for _ in range(nb_ec):
                if idx >= len(parts):
                    break
                token = parts[idx]
                try:
                    note = float(token) if token not in ["0+", "0-"] else 0.0
                except:
                    note = None
                notes.append(note)
                idx += 1
            if idx >= len(parts):
                break
            moy_ue = self._to_float(parts[idx])
            idx += 1
            if idx >= len(parts):
                break
            res_ue = parts[idx]
            idx += 1

            ue_data.append(
                {
                    "code": ue["code"],
                    "name": ue["name"],
                    "ecs": ue["ecs"],
                    "notes": notes,
                    "moyenne_ue": moy_ue,
                    "resultat_ue": res_ue,
                }
            )

        # --- 3. Extraction de la moyenne générale et de la décision ---
        reste = parts[idx:]
        moyenne_generale = None
        decision_finale = None

        # Parcours inversé pour trouver un mot de décision
        for i in range(len(reste) - 1, -1, -1):
            token = reste[i]
            if token in [
                "Continue",
                "Admis",
                "Redouble",
                "Enjambement",
                "InstanceSout",
                "Instance",
                "Soutenance",
            ]:
                decision_finale = token
                # Chercher le nombre qui précède (en ignorant "MOY")
                j = i - 1
                while j >= 0 and reste[j].upper() == "MOY":
                    j -= 1
                if j >= 0:
                    raw = reste[j].replace(",", ".")
                    try:
                        moyenne_generale = float(raw)
                    except:
                        pass
                break

        # Si non trouvé, chercher un "MOY" explicite
        if moyenne_generale is None:
            for i, token in enumerate(reste):
                if token.upper() == "MOY" and i + 1 < len(reste):
                    raw = reste[i + 1].replace(",", ".")
                    try:
                        moyenne_generale = float(raw)
                        if i + 2 < len(reste) and reste[i + 2] in [
                            "Continue",
                            "Admis",
                            "Redouble",
                            "Enjambement",
                            "InstanceSout",
                            "Instance",
                            "Soutenance",
                        ]:
                            decision_finale = reste[i + 2]
                        break
                    except:
                        pass

        # --- 4. Création des enregistrements EC ---
        for ue in ue_data:
            for i, ec_name in enumerate(ue["ecs"]):
                self.data.append(
                    {
                        "filiere": self.current_filiere,
                        "student_id": student_id,
                        "semestre": self.current_semester,
                        "numero_ordre": num_ordre,
                        "ue_code": ue["code"],
                        "ue_name": ue["name"],
                        "ec_name": ec_name,
                        "note": ue["notes"][i] if i < len(ue["notes"]) else None,
                        "moyenne_ue": ue["moyenne_ue"],
                        "resultat_ue": ue["resultat_ue"],
                        "decision_finale": decision_finale,
                        "moyenne_generale": moyenne_generale,
                    }
                )

    @staticmethod
    def _to_float(val):
        try:
            return float(val)
        except:
            return None
