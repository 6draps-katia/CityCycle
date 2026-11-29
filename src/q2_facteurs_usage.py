"""Q2 - La météo explique-t-elle tout ?

Question : l'usage dépend-il surtout de la météo, du jour et de l'heure, ou de
l'emplacement des stations ?

Ce que j'ai compris : avant de prévoir (Q3), il faut savoir quels facteurs font
vraiment varier le nombre de trajets, pour ne pas tout attribuer à la météo.

Méthode : régression linéaire multiple sur le nombre de trajets par cellule
(jour x heure x pluie x type de quartier). Pour chaque groupe de variables,
on mesure la part de variation expliquée (R²) en validation croisée : le
groupe seul, puis ce qu'il apporte en plus des deux autres.

Limites écrites :
- les trajets n'ont pas de date : on ne sait pas combien de temps il a plu,
  donc l'effet de la pluie mélange « on roule moins » et « il pleut rarement » ;
- la température n'est pas modélisée (même limite, et grille trop creuse) ;
- l'emplacement est lu par station (R² calculé sur les trajets par station) ;
- on prédit un comptage : la régression peut prédire des trajets négatifs, et
  elle applique le même profil horaire tous les jours.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # pas d'affichage : on enregistre seulement
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold

try:
    from .data_loader import get_prepared_dataset
except ImportError:  # exécution directe : python src/q2_facteurs_usage.py
    from data_loader import get_prepared_dataset

SEED = 42
FIG_DIR = Path(__file__).resolve().parents[1] / "outputs" / "figures"

JOURS = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]
HEURES = list(range(5, 24))  # aucun trajet entre 0 h et 4 h
GROUPES = {
    "Météo (pluie)": ["pluie"],
    "Jour et heure": ["jour", "heure"],
    "Emplacement (quartier)": ["type_quartier"],
}
TOUTES = [v for vs in GROUPES.values() for v in vs]


# ---------------------------------------------------------------------------
# 1. Données : une ligne par cellule jour x heure x pluie x quartier
# ---------------------------------------------------------------------------

def construire_cellules(stations, trajets):
    """Nombre de trajets par cellule ; les cellules sans trajet valent 0."""
    df = trajets.merge(stations[["station_id", "type_quartier"]],
                       left_on="station_depart", right_on="station_id")
    quartiers = sorted(stations["type_quartier"].unique())
    cles = ["jour", "heure", "pluie", "type_quartier"]
    grille = pd.MultiIndex.from_product([JOURS, HEURES, ["non", "oui"], quartiers], names=cles)
    cellules = (df.groupby(cles).size().reindex(grille, fill_value=0)
                .rename("nb_trajets").reset_index())
    # ordre naturel des modalités : la 1re sert de référence (lundi, 5 h, sans pluie, bureaux)
    for col, ordre in [("jour", JOURS), ("heure", HEURES), ("pluie", ["non", "oui"]),
                       ("type_quartier", quartiers)]:
        cellules[col] = pd.Categorical(cellules[col], categories=ordre)

    # nombre de stations du quartier : sert à raisonner « par station »
    nb_stations = stations["type_quartier"].value_counts()
    cellules["nb_stations"] = cellules["type_quartier"].map(nb_stations).astype(float)
    cellules["par_station"] = cellules["nb_trajets"] / cellules["nb_stations"]
    return cellules


def matrice(cellules, variables):
    """Variables qualitatives -> colonnes 0/1 (une modalité de référence retirée)."""
    if not variables:
        return pd.DataFrame({"constante": np.zeros(len(cellules))})
    return pd.get_dummies(cellules[variables], drop_first=True).astype(float)


# ---------------------------------------------------------------------------
# 2. Part de variation expliquée (R²) par groupe, en validation croisée
# ---------------------------------------------------------------------------

def predictions_cv(cellules, variables):
    """Trajets prédits pour chaque cellule par un modèle qui ne l'a pas vue.

    Le modèle apprend le nombre de trajets PAR STATION, pondéré par le nombre
    de stations, puis on remultiplie par le nombre de stations : un quartier
    n'explique ainsi pas l'usage simplement parce qu'il a plus de stations.
    """
    X = matrice(cellules, variables)
    y, poids = cellules["par_station"], cellules["nb_stations"]
    pred = np.zeros(len(cellules))
    for train, test in KFold(5, shuffle=True, random_state=SEED).split(X):
        m = LinearRegression().fit(X.iloc[train], y.iloc[train], sample_weight=poids.iloc[train])
        pred[test] = m.predict(X.iloc[test]) * poids.iloc[test]
    return pred


def r2(y, pred, pred_ref):
    """1 - erreur du modèle / erreur de la référence (somme des carrés).

    La référence est le modèle sans aucune variable (même taux pour toutes
    les stations), pour que l'emplacement soit bien lu par station.
    """
    return 1 - np.sum((y - pred) ** 2) / np.sum((y - pred_ref) ** 2)


def evaluer_groupes(cellules):
    """Pour chaque groupe : R² seul, et R² apporté en plus des deux autres."""
    y = cellules["nb_trajets"]
    ref = predictions_cv(cellules, [])
    complet = r2(y, predictions_cv(cellules, TOUTES), ref)
    lignes = []
    for nom, variables in GROUPES.items():
        sans = [v for v in TOUTES if v not in variables]
        lignes.append({
            "groupe": nom,
            "seul": r2(y, predictions_cv(cellules, variables), ref),
            "en_plus_des_autres": complet - r2(y, predictions_cv(cellules, sans), ref),
            "modele_complet": complet,
        })
    return pd.DataFrame(lignes).set_index("groupe")


def predictions_negatives(cellules):
    """Part des cellules où le modèle complet prédit des trajets négatifs."""
    return (predictions_cv(cellules, TOUTES) < 0).mean()


# ---------------------------------------------------------------------------
# 3. Modèle complet : coefficients, résidus, corrélations
# ---------------------------------------------------------------------------

def coefficients(cellules):
    """Coefficients du modèle complet, en trajets par cellule, avec IC 95 %.

    Chaque coefficient se lit « toutes choses égales par ailleurs », par
    rapport à la référence (lundi, 5 h, sans pluie, bureaux). Ceux du quartier
    portent sur le total de la cellule : ils dépendent donc aussi du nombre de
    stations du quartier (la lecture par station est donnée par le R²).
    """
    X = matrice(cellules, TOUTES)
    X.insert(0, "constante", 1.0)
    y = cellules["nb_trajets"].to_numpy(float)
    A = X.to_numpy()
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    residu = y - A @ beta
    variance = residu @ residu / (len(y) - A.shape[1])
    erreur_type = np.sqrt(np.diag(variance * np.linalg.inv(A.T @ A)))
    coefs = pd.DataFrame({"coefficient": beta, "ic95": 1.96 * erreur_type}, index=X.columns)
    attendu = A @ beta
    return coefs, cellules.assign(attendu=attendu, residu=residu)


def correlations(trajets):
    """Corrélations entre variables explicatives, au niveau du trajet."""
    x = pd.DataFrame({
        "temperature": trajets["temperature_c"],
        "pluie": trajets["est_pluie"],
        "heure": trajets["heure"],
        "week-end": trajets["jour"].isin(["sam", "dim"]).astype(int),
    })
    return x.corr()


# ---------------------------------------------------------------------------
# 4. Figure et synthèse
# ---------------------------------------------------------------------------

def _figure(scores, res):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

    # gauche : R² par groupe, seul et en plus des autres
    pos = np.arange(len(scores))
    axes[0].barh(pos - 0.2, scores["seul"], height=0.38, color="#2a78d6", label="R², groupe seul")
    axes[0].barh(pos + 0.2, scores["en_plus_des_autres"], height=0.38, color="#9cc3ef",
                 label="R², en plus des autres")
    axes[0].set_yticks(pos)
    axes[0].set_yticklabels(scores.index)
    axes[0].invert_yaxis()
    axes[0].axvline(0, color="black", linewidth=0.8)
    axes[0].set_xlabel("Part de la variation expliquée (R², validation croisée)")
    axes[0].set_title("Poids de chaque groupe de facteurs", loc="left", fontweight="bold")
    axes[0].legend(fontsize=8, loc="lower right")

    # droite : résidu moyen par heure, semaine et week-end
    res = res.assign(periode=np.where(res["jour"].isin(["sam", "dim"]), "week-end", "semaine"))
    moy = res.groupby(["periode", "heure"], observed=True)["residu"].mean().unstack(0)
    axes[1].plot(moy.index, moy["semaine"], marker="o", color="#2a78d6", label="semaine")
    axes[1].plot(moy.index, moy["week-end"], marker="o", color="#d6762a", label="week-end")
    axes[1].axhline(0, color="black", linewidth=0.8)
    axes[1].set_xticks(HEURES[::2])
    axes[1].set_xlabel("Heure de départ")
    axes[1].set_ylabel("Résidu moyen (trajets par cellule)")
    axes[1].set_title("Résidus du modèle complet (observé - prédit)", loc="left", fontweight="bold")
    axes[1].legend(fontsize=8)

    fig.tight_layout()
    chemin = FIG_DIR / "q2_poids_facteurs.png"
    fig.savefig(chemin, dpi=150)
    plt.close(fig)
    return chemin


def run(stations, trajets, abonnes=None):
    cellules = construire_cellules(stations, trajets)
    scores = evaluer_groupes(cellules)
    coefs, res = coefficients(cellules)
    negatives = predictions_negatives(cellules)
    corr = correlations(trajets)
    corr_max = corr.where(~np.eye(len(corr), dtype=bool)).abs().max().max()
    _figure(scores, res)

    c = coefs["coefficient"]
    complet = scores["modele_complet"].iloc[0]
    we = res[res["jour"].isin(["sam", "dim"])]
    residu_we_8h = we.loc[we["heure"] == 8, "residu"].mean()
    return {
        "question": "Q2",
        "chiffre_cle": (
            f"Le modèle explique {complet:.0%} de la variation du nombre de trajets. Jour et "
            f"heure : {scores.loc['Jour et heure', 'seul']:.0%} ; météo (pluie) : "
            f"{scores.loc['Météo (pluie)', 'seul']:.0%} mais non interprétable sans date ; "
            f"emplacement : {max(scores.loc['Emplacement (quartier)', 'seul'], 0):.1%} par station. "
            f"Par rapport à 5 h : {c['heure_16']:+.2f} trajet par cellule à 16 h et "
            f"{c['heure_8']:+.2f} à 8 h ; par rapport au lundi : {c['jour_sam']:+.2f} le samedi "
            f"et {c['jour_dim']:+.2f} le dimanche."
        ),
        "methode": (
            "Régression linéaire multiple sur le nombre de trajets par cellule jour x heure x "
            f"pluie x quartier ({len(cellules)} cellules, {len(coefs) - 1} variables 0/1), R² "
            "calculé par station. Retenue car elle répond directement à la question (part de "
            "variation expliquée par chaque groupe) et que ses coefficients s'additionnent et "
            "se lisent en trajets, toutes choses égales par ailleurs."
        ),
        "verification": (
            "R² mesurés en validation croisée (5 plis), groupe seul et en plus des autres. "
            f"Corrélations entre variables : |r| <= {corr_max:.2f}, et la grille des cellules est "
            "complète, donc les groupes ne se chevauchent pas. Résidus moyens par heure proches "
            "de 0 en semaine ; le week-end, le modèle surestime le pic de 8 h (résidu moyen "
            f"{residu_we_8h:+.2f}) car il applique le même profil horaire tous les jours. "
            f"Limite : on prédit un comptage avec {(cellules.nb_trajets == 0).mean():.0%} de "
            f"zéros, et le modèle prédit des trajets négatifs dans {negatives:.0%} des cellules."
        ),
        "decision": (
            "Organiser le rééquilibrage d'abord selon l'heure et le jour, qui expliquent une part "
            "nette et mesurable de l'usage. Ne pas conclure sur la météo sans relevé daté."
        ),
        "gain": "Base des variables retenues pour la prévision de Q3.",
        "tables": {"scores": scores, "coefficients": coefs, "correlations": corr},
        "figures": ["outputs/figures/q2_poids_facteurs.png"],
    }


if __name__ == "__main__":
    stations, trajets, abonnes = get_prepared_dataset()
    resultat = run(stations, trajets, abonnes)
    for cle in ["chiffre_cle", "methode", "verification", "decision"]:
        print(f"\n{cle.upper()}\n{resultat[cle]}")
    print("\n", resultat["tables"]["scores"].round(3).to_string())
    print("\nFigure :", resultat["figures"][0])
