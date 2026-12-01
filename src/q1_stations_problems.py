"""Q1 - Les stations à problème sont-elles toujours les mêmes, et à quelles heures ?

Définition (fixée par l'équipe) : une station est « à problème » à une heure
donnée quand son solde net (arrivées - départs) est >= 2 ou <= -2.
-> étiquette binaire par couple (station, heure) : probleme = |solde| >= 2.

Méthode (cours : kNN, classification)
  1. descriptif : combien de cas à problème, quelles heures, quelles stations ;
  2. stabilité : on construit l'étiquette séparément sur deux groupes de jours
     (A = lundi et mercredi, B = mardi et jeudi, deux jours chacun). On entraîne un
     kNN sur A et on regarde s'il retrouve les cas à problème de B à partir de
     l'heure et des caractéristiques de la station. Si les problèmes sont toujours
     les mêmes (mêmes stations, mêmes heures), A permet de prédire B ; sinon, non ;
  3. même chose en validation croisée sur toute la période, pour ne pas dépendre
     d'un seul découpage de jours.

Les cas à problème sont rares (~3 %) : on évalue donc par précision, rappel et F1
sur la classe « problème », pas par l'accuracy (répondre toujours « pas de
problème » aurait déjà ~97 % d'accuracy).

Lancer depuis la racine du projet :  python3 src/q1_stations_problems.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

try:  # importé par run_analysis.py (package src)
    from .data_loader import HEURES_POINTE, get_prepared_dataset
    from .features import flux_station_heure, preparer_trajets
except ImportError:  # lancé directement : python3 src/q1_stations_problems.py
    from data_loader import HEURES_POINTE, get_prepared_dataset
    from features import flux_station_heure, preparer_trajets

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "outputs"
FIG = SORTIE / "figures"

SEUIL_PROBLEME = 2                      # |solde| >= 2 -> station à problème
# Deux groupes de MÊME taille (2 jours chacun) : le seuil |solde| >= 2 est
# appliqué à des soldes cumulés sur le même nombre de jours, donc comparables.
# (Avant : A = 3 jours, B = 2 jours -> A franchissait plus souvent le seuil.)
GROUPE_A = ["lun", "mer"]               # entraînement
GROUPE_B = ["mar", "jeu"]               # test
K_VALEURS = [1, 3, 5, 11]
# Heures de pointe du projet (data_loader.HEURES_POINTE = 7, 8, 9, 16, 17, 18)
TEXTE_POINTE = "7 h - 9 h et 16 h - 18 h"
NOMS_JOURS = {"lun": "lundi", "mar": "mardi", "mer": "mercredi", "jeu": "jeudi",
              "ven": "vendredi", "sam": "samedi", "dim": "dimanche"}


def noms(groupe):
    """['lun', 'mer'] -> 'lundi et mercredi'."""
    return " et ".join(NOMS_JOURS[j] for j in groupe)


def ajouter_etiquette(flux):
    f = flux.copy()
    f["probleme"] = (f.solde.abs() >= SEUIL_PROBLEME).astype(int)
    return f


def jeux_de_variables(f):
    """Trois jeux de variables, du plus simple au plus riche."""
    carac = f[["longitude_km", "latitude_km", "capacite", "altitude_m"]].copy()
    quartiers = pd.get_dummies(f["type_quartier"]).astype(float)
    return {
        "heure seule": f[["heure"]],
        "heure + position (x, y)": f[["heure", "longitude_km", "latitude_km"]],
        "heure + toutes caractéristiques": pd.concat([f[["heure"]], carac, quartiers], axis=1),
    }


def scores(y_vrai, y_pred):
    return {
        "precision": precision_score(y_vrai, y_pred, zero_division=0),
        "rappel": recall_score(y_vrai, y_pred, zero_division=0),
        "F1": f1_score(y_vrai, y_pred, zero_division=0),
        "vrais_positifs": int(((y_vrai == 1) & (y_pred == 1)).sum()),
        "positifs_predits": int(y_pred.sum()),
    }


def knn_stabilite(flux_a, flux_b, flux_tout):
    """kNN entraîné sur A -> testé sur B, et validation croisée sur toute la période."""
    xa, xb, xt = jeux_de_variables(flux_a), jeux_de_variables(flux_b), jeux_de_variables(flux_tout)
    ya, yb, yt = flux_a.probleme.values, flux_b.probleme.values, flux_tout.probleme.values
    cv = StratifiedKFold(5, shuffle=True, random_state=0)
    lignes = []
    for nom in xa:
        for k in K_VALEURS:
            modele = make_pipeline(StandardScaler(), KNeighborsClassifier(k))
            modele.fit(xa[nom], ya)
            ab = scores(yb, modele.predict(xb[nom]))
            pred_cv = cross_val_predict(
                make_pipeline(StandardScaler(), KNeighborsClassifier(k)), xt[nom], yt, cv=cv)
            cvs = scores(yt, pred_cv)
            lignes.append({
                "variables": nom, "k": k,
                "A->B precision": round(ab["precision"], 2), "A->B rappel": round(ab["rappel"], 2),
                "A->B F1": round(ab["F1"], 2), "A->B trouvés": f"{ab['vrais_positifs']}/{int(yb.sum())}",
                "CV F1": round(cvs["F1"], 2), "CV trouvés": f"{cvs['vrais_positifs']}/{int(yt.sum())}",
            })
    return pd.DataFrame(lignes)


def figure_heures(flux):
    """Nombre de cas à problème par heure, séparés en 'se vide' / 'se remplit'."""
    p = flux[flux.probleme == 1]
    heures = list(range(5, 24))
    vide = p[p.solde <= -SEUIL_PROBLEME].groupby("heure").size().reindex(heures, fill_value=0)
    plein = p[p.solde >= SEUIL_PROBLEME].groupby("heure").size().reindex(heures, fill_value=0)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.bar(heures, vide, color="#b2182b", label=f"se vide (solde <= -{SEUIL_PROBLEME})")
    ax.bar(heures, plein, bottom=vide, color="#2166ac", label=f"se remplit (solde >= {SEUIL_PROBLEME})")
    ax.set_xticks(heures)
    ax.set_xlabel("heure de la journée")
    ax.set_ylabel("nombre de cas station-heure à problème")
    ax.set_title(f"Q1 - À quelles heures les stations sont-elles à problème ? ({len(p)} cas sur {len(flux)})")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "q1_problemes_par_heure.png", dpi=150)
    plt.close(fig)


def figure_heatmap(flux):
    """Solde par heure des 25 stations les plus déséquilibrées (solde total)."""
    total = flux.groupby("station").solde.sum()
    top = total.reindex(total.abs().sort_values(ascending=False).index).head(25).sort_values()
    heures = list(range(5, 24))
    M = (flux[flux.station.isin(top.index)]
         .pivot(index="station", columns="heure", values="solde")
         .reindex(index=top.index, columns=heures))
    fig, ax = plt.subplots(figsize=(11, 8))
    lim = max(2, np.abs(M.values).max())
    im = ax.imshow(M.values, cmap="RdBu", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(heures)), heures)
    ax.set_yticks(range(len(M)), [f"{s}  (total {int(v):+d})" for s, v in top.items()])
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M.values[i, j]
            if v != 0:
                ax.text(j, i, f"{int(v):+d}", ha="center", va="center", fontsize=7,
                        color="white" if abs(v) >= 2 else "black")
    ax.set_title("Q1 - Solde net (arrivées - départs) des 25 stations les plus déséquilibrées, par heure\n"
                 "rouge = se vide   bleu = se remplit   (cases à |solde| >= 2 = à problème)", fontsize=11)
    ax.set_xlabel("heure de la journée")
    fig.colorbar(im, ax=ax, label="solde (vélos)", shrink=0.7, pad=0.01)
    fig.tight_layout()
    fig.savefig(FIG / "q1_heatmap_solde.png", dpi=150)
    plt.close(fig)


def analyse(df_stations, df_trajets):
    FIG.mkdir(parents=True, exist_ok=True)
    trajets = preparer_trajets(df_trajets)

    flux = ajouter_etiquette(flux_station_heure(trajets, df_stations))
    flux_a = ajouter_etiquette(flux_station_heure(trajets[trajets.jour.isin(GROUPE_A)], df_stations))
    flux_b = ajouter_etiquette(flux_station_heure(trajets[trajets.jour.isin(GROUPE_B)], df_stations))

    # --- 1. descriptif
    p = flux[flux.probleme == 1]
    print("Cas à problème (|solde| >= %d) : %d sur %d station-heures (%.1f %%), %d stations différentes"
          % (SEUIL_PROBLEME, len(p), len(flux), 100 * len(p) / len(flux), p.station.nunique()))
    print("  dont se vide : %d, se remplit : %d" % ((p.solde < 0).sum(), (p.solde > 0).sum()))
    par_heure = p.groupby("heure").size()
    print("Par heure :", par_heure.to_dict())
    pointe = par_heure.reindex(HEURES_POINTE).fillna(0).sum()
    print("Part des cas aux heures de pointe (%s) : %.0f %%" % (TEXTE_POINTE, 100 * pointe / len(p)))
    p.sort_values("solde")[["station", "heure", "solde", "type_quartier"]].to_csv(
        SORTIE / "q1_cellules_probleme.csv", index=False)

    # --- 2. recouvrement direct entre les deux groupes de jours
    pa = set(map(tuple, flux_a[flux_a.probleme == 1][["station", "heure"]].values))
    pb = set(map(tuple, flux_b[flux_b.probleme == 1][["station", "heure"]].values))
    sa, sb = {s for s, _ in pa}, {s for s, _ in pb}
    print("\nGroupe A (%s) : %d cas, %d stations | Groupe B (%s) : %d cas, %d stations"
          % (noms(GROUPE_A), len(pa), len(sa), noms(GROUPE_B), len(pb), len(sb)))
    print("Cas (station, heure) présents dans A ET B : %d ; stations présentes dans A ET B : %d"
          % (len(pa & pb), len(sa & sb)))

    # --- 3. kNN
    res = knn_stabilite(flux_a, flux_b, flux)
    res.to_csv(SORTIE / "q1_knn_resultats.csv", index=False)
    print("\nkNN : entraîné sur A (%s), testé sur B (%s) ; CV = validation croisée 5 plis"
          % (noms(GROUPE_A), noms(GROUPE_B)))
    print(res.to_string(index=False))
    print("\nRéférence : prédire toujours 'pas de problème' = accuracy %.1f %%, F1 = 0"
          % (100 * (1 - flux.probleme.mean())))

    figure_heures(flux)
    figure_heatmap(flux)

    return {
        "n_cas": len(p), "n_cellules": len(flux), "n_stations": p.station.nunique(),
        "n_vide": int((p.solde < 0).sum()), "n_plein": int((p.solde > 0).sum()),
        "par_heure": par_heure, "part_pointe": 100 * pointe / len(p),
        "n_a": len(pa), "n_b": len(pb), "commun_cas": len(pa & pb), "commun_stations": len(sa & sb),
        "meilleur_f1_ab": res["A->B F1"].max(), "meilleur_f1_cv": res["CV F1"].max(),
        "reference_accuracy": 100 * (1 - flux.probleme.mean()),
    }


def run(stations, trajets, abonnes):
    r = analyse(stations, trajets)
    heure_max = int(r["par_heure"].idxmax())
    return {
        "question": "Q1",
        "chiffre_cle": (
            f"{r['n_cas']} cas à problème sur {r['n_cellules']} station-heures "
            f"({100 * r['n_cas'] / r['n_cellules']:.1f} %), répartis sur {r['n_stations']} stations ; "
            f"{r['part_pointe']:.0f} % tombent aux heures de pointe ({TEXTE_POINTE}, "
            f"pic à {heure_max} h). Entre deux groupes de jours de même taille, "
            f"{r['commun_cas']} cas (station, heure) communs et {r['commun_stations']} stations communes."
        ),
        "methode": (
            f"Station à problème = |arrivées - départs| >= {SEUIL_PROBLEME} sur une heure. Stabilité : "
            f"étiquette construite séparément sur le {noms(GROUPE_A)} et sur le {noms(GROUPE_B)} "
            "(deux jours chacun), comptage des cas communs, puis k plus proches voisins entraîné "
            "sur A et testé sur B, et validation croisée 5 plis. Évaluation par F1 sur la classe "
            "rare, pas par accuracy."
        ),
        "verification": (
            f"Groupe A : {r['n_a']} cas, groupe B : {r['n_b']} cas. Meilleur F1 du k-NN : "
            f"{r['meilleur_f1_ab']:.2f} de A vers B, {r['meilleur_f1_cv']:.2f} en validation croisée. "
            f"Référence : répondre toujours « pas de problème » donne {r['reference_accuracy']:.1f} % "
            "d'accuracy et F1 = 0."
        ),
        "decision": (
            "Les trajets ne permettent pas de démontrer que ce sont toujours les mêmes stations "
            f"({r['commun_cas']} cas commun d'un groupe de jours à l'autre). Organiser le "
            f"rééquilibrage par créneau horaire ({TEXTE_POINTE}) plutôt que sur une liste "
            "fixe de stations tirée des trajets."
        ),
        "gain": (
            f"Une tournée limitée aux heures de pointe ({TEXTE_POINTE}) couvre "
            f"{r['part_pointe']:.0f} % des cas à problème."
        ),
        "figures": ["outputs/figures/q1_problemes_par_heure.png", "outputs/figures/q1_heatmap_solde.png"],
    }


if __name__ == "__main__":
    for cle, valeur in run(*get_prepared_dataset()).items():
        print(f"{cle.upper()} :\n  {valeur}\n")
