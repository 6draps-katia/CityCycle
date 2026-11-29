"""Q4 - La prévision tient-elle les jours spéciaux (pluie, froid, chaleur, week-end) ?

Notre prévision (Q3) repose sur les trajets de 7 h à 9 h. Pour chaque condition,
on compare la part observée parmi ces trajets du matin avec la part attendue si
la condition ne changeait rien : la part sur l'ensemble des trajets.

Marge du hasard : sqrt(n * p * (1 - p)), avec n le nombre de trajets du matin et
p la part de la condition sur tous les trajets. On ne conclut à un écart net que
si l'écart dépasse 2 marges. En dessous, on écrit « on ne peut pas démontrer
d'effet », jamais « il n'y a pas d'effet ».

Limites : les trajets n'ont pas de date, donc on compare des parts de trajets et
pas des jours de pluie à des jours secs. Pour la chaleur il y a très peu de
trajets (≈ 8 le matin) : le test ne repérerait qu'un très gros écart.

Contrat du projet : run(stations, trajets, abonnes) renvoie un dictionnaire
avec les clés question, chiffre_cle, methode, verification, decision, gain,
figures.
"""

import os

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

HEURES_FENETRE = [7, 8, 9]
SEUIL_FROID = 5      # °C : froid si température < 5
SEUIL_CHAUD = 25     # °C : chaud si température > 25
SEUIL_ECART = 2      # écart net si plus de 2 marges
CONDITIONS = ["pluie", "froid (< 5 °C)", "chaud (> 25 °C)", "weekend"]


def marquer_conditions(trajets):
    """Ajoute une colonne vrai/faux par condition spéciale."""
    t = trajets.copy()
    t["pluie"] = t["est_pluie"] == 1
    t["froid (< 5 °C)"] = t["temperature_c"] < SEUIL_FROID
    t["chaud (> 25 °C)"] = t["temperature_c"] > SEUIL_CHAUD
    t["weekend"] = t["jour"].isin(["sam", "dim"])
    return t


def comparer_parts(trajets):
    """Part observée le matin contre part attendue, pour chaque condition."""
    tous = marquer_conditions(trajets)
    matin = tous[tous["heure"].isin(HEURES_FENETRE)]
    n = len(matin)

    lignes = []
    for condition in CONDITIONS:
        part = tous[condition].mean()
        attendu = part * n
        marge = np.sqrt(n * part * (1 - part))
        observe = int(matin[condition].sum())
        ecart = (observe - attendu) / marge
        lignes.append({
            "condition": condition,
            "trajets_du_matin_observes": observe,
            "trajets_du_matin_attendus": round(attendu, 1),
            "marge": round(marge, 2),
            "ecart_en_marges": round(ecart, 2),
            "verdict": "écart net" if abs(ecart) > SEUIL_ECART else "pas d'écart net",
        })
    return pd.DataFrame(lignes), n


def run(stations, trajets, abonnes):
    resume, n = comparer_parts(trajets)

    os.makedirs("outputs/tables", exist_ok=True)
    os.makedirs("outputs/figures", exist_ok=True)
    resume.to_csv("outputs/tables/q4_robustesse_prevision.csv", index=False)

    x = np.arange(len(resume))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(x - 0.2, resume["trajets_du_matin_attendus"], width=0.4,
           yerr=SEUIL_ECART * resume["marge"], capsize=5, color="lightgray",
           label=f"attendu (± {SEUIL_ECART} marges)")
    ax.bar(x + 0.2, resume["trajets_du_matin_observes"], width=0.4,
           color="steelblue", label="observé")
    ax.set_xticks(x)
    ax.set_xticklabels(resume["condition"])
    ax.set_ylabel("Nombre de trajets du matin (7 h à 9 h)")
    ax.set_title("Trajets du matin par condition : observé contre attendu")
    ax.legend()
    fig.tight_layout()
    chemin_figure = "outputs/figures/q4_robustesse_prevision.png"
    fig.savefig(chemin_figure, dpi=150)
    plt.close(fig)

    ecart_max = resume["ecart_en_marges"].abs().max()
    nets = resume.loc[resume["verdict"] == "écart net", "condition"].tolist()
    detail = " ; ".join(
        f"{r.condition} {r.trajets_du_matin_observes} observés pour {r.trajets_du_matin_attendus} attendus"
        for r in resume.itertuples()
    )

    if nets:
        chiffre = f"Écart net pour : {', '.join(nets)} (écart maximal {ecart_max:.1f} marges, seuil {SEUIL_ECART})"
        decision = (
            f"La prévision ne tient pas telle quelle pour : {', '.join(nets)}. "
            f"Il faut en tenir compte avant de s'en servir ces jours-là"
        )
    else:
        chiffre = f"Aucun écart net : écart maximal {ecart_max:.1f} marge (seuil {SEUIL_ECART})"
        decision = (
            "On ne peut pas démontrer que la prévision soit modifiée par la pluie, le froid ou la chaleur. "
            "Le week-end est déjà traité à part dans la prévision (semaine et week-end séparés)"
        )

    return {
        "question": "Q4 - La prévision tient-elle les jours de pluie, de week-end, de froid ou de chaleur ?",
        "chiffre_cle": chiffre,
        "methode": (
            f"Part de chaque condition parmi les {n} trajets de 7 h à 9 h comparée à sa part sur "
            f"l'ensemble des trajets ; marge du hasard sqrt(n·p·(1−p)) ; écart net si plus de "
            f"{SEUIL_ECART} marges"
        ),
        "verification": detail,
        "decision": decision,
        "gain": "Sans objet : test de robustesse, aucun modèle n'est comparé",
        "figures": [chemin_figure],
    }