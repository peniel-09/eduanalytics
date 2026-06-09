def get_annee_etude(semestre: int, filiere: str) -> str:
    if "Master" in filiere:
        # Master
        if "M2" in filiere or "Master 2" in filiere:
            return "M2"
        elif "M1" in filiere or "Master 1" in filiere:
            return "M1"
        else:
            # Fallback : utiliser le semestre (1,2 → M1 ; 3,4 → M2)
            if semestre in (1, 2):
                return "M1"
            else:
                return "M2"
    else:
        # Licence
        if semestre in (1, 2):
            return "L1"
        elif semestre in (3, 4):
            return "L2"
        elif semestre in (5, 6):
            return "L3"
        else:
            return f"L{semestre}"


def get_theme(color: str) -> str:
    if color.upper() == "PRIMARY":
        return "#4F46E5"
    elif color.upper() == "SUCCESS":
        return "#10B981"
    elif color.upper() == "WARNING":
        return "#F59E0B"
    elif color.upper() == "DANGER":
        return "#EF4444"
    elif color.upper() == "NEUTRAL":
        return "#6B7280"
    else:
        return "#6B7280"
