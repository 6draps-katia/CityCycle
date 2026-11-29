"""run_analysis.py - lance les modules de toute l'équipe et vérifie leur contrat.

Utilisation, depuis la racine du projet :

    python3 run_analysis.py              -> lance toutes les questions trouvées dans src/
    python3 run_analysis.py --question 3 -> lance seulement la question 3

Chaque question est un module src/qN_nom.py qui fournit une fonction
run(stations, trajets, abonnes) renvoyant un dictionnaire avec les clés :
question, chiffre_cle, methode, verification, decision, gain, figures.

Ce script ne juge pas les résultats : [OK] veut seulement dire que le module
s'exécute, renvoie toutes les clés, et que les figures annoncées existent.

Les modules sont trouvés automatiquement (q1_..., q2_..., jusqu'à q9_...) :
il n'y a rien à modifier ici quand un membre de l'équipe ajoute le sien.
"""

import argparse
import importlib
import os
import re
import sys
import traceback
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent
DOSSIER_SRC = RACINE / "src"
NB_QUESTIONS = 9
CLES = ["question", "chiffre_cle", "methode", "verification", "decision", "gain", "figures"]


def trouver(nom):
    """Cherche un fichier de données dans le projet, sans entrer dans .venv ni .git."""
    for dossier, sous_dossiers, fichiers in os.walk(RACINE):
        sous_dossiers[:] = [d for d in sous_dossiers if d not in (".venv", ".git", "__pycache__")]
        if nom in fichiers:
            return Path(dossier) / nom
    sys.exit(f"Fichier introuvable : {nom} (cherché dans {RACINE})")


def lister_modules():
    """{numéro de question: [noms de modules]} d'après les fichiers src/qN_*.py."""
    modules = {}
    for fichier in sorted(DOSSIER_SRC.glob("q*.py")):
        correspondance = re.match(r"q(\d+)_", fichier.name)
        if correspondance:
            modules.setdefault(int(correspondance.group(1)), []).append(fichier.stem)
    return modules


def verifier(resultat):
    """Liste des problèmes du dictionnaire renvoyé (liste vide = contrat respecté)."""
    if not isinstance(resultat, dict):
        return ["run() ne renvoie pas un dictionnaire"]
    problemes = [f"clé manquante : {cle}" for cle in CLES if cle not in resultat]
    if "figures" in resultat:
        figures = resultat["figures"]
        if not isinstance(figures, (list, tuple)):
            problemes.append("« figures » doit être une liste de chemins")
        else:
            problemes += [f"figure introuvable : {chemin}" for chemin in figures
                          if not Path(chemin).exists()]
    return problemes


def lancer(nom_module, stations, trajets, abonnes):
    """Importe et lance un module. Renvoie (statut, résultat ou None, détails)."""
    try:
        module = importlib.import_module(nom_module)
    except Exception as erreur:
        return "ERREUR", None, [f"import impossible : {type(erreur).__name__}: {erreur}"]
    if not hasattr(module, "run"):
        return "INCOMPLET", None, ["pas de fonction run(stations, trajets, abonnes)"]
    try:
        resultat = module.run(stations, trajets, abonnes)
    except Exception as erreur:
        etapes = traceback.extract_tb(erreur.__traceback__)
        # la dernière étape qui se trouve dans src/ : c'est la ligne du module, pas celle de pandas
        dans_src = [e for e in etapes if str(DOSSIER_SRC) in e.filename] or etapes
        derniere = dans_src[-1]
        return "ERREUR", None, [f"{type(erreur).__name__}: {erreur} "
                                f"(fichier {Path(derniere.filename).name}, ligne {derniere.lineno})"]
    problemes = verifier(resultat)
    return ("OK" if not problemes else "INCOMPLET"), resultat, problemes


def main():
    parser = argparse.ArgumentParser(description="Lance les modules du projet CityCycle.")
    parser.add_argument("--question", type=int, help="ne lancer que cette question (par exemple 3)")
    args = parser.parse_args()

    stations = pd.read_csv(trouver("stations_clean.csv"))
    trajets = pd.read_csv(trouver("trajets_clean.csv"))
    abonnes = pd.read_csv(trouver("abonnes_clean.csv"))
    print(f"Données : {len(stations)} stations, {len(trajets)} trajets, {len(abonnes)} abonnés\n")

    os.chdir(RACINE)                       # les sorties vont dans outputs/ à la racine
    sys.path.insert(0, str(DOSSIER_SRC))   # pour que « import q3_... » fonctionne

    modules = lister_modules()
    numeros = [args.question] if args.question else range(1, NB_QUESTIONS + 1)

    bilan = {"OK": 0, "INCOMPLET": 0, "ERREUR": 0, "ABSENT": 0}
    for numero in numeros:
        if numero not in modules:
            bilan["ABSENT"] += 1
            print(f"[ABSENT]    Q{numero} : aucun fichier src/q{numero}_*.py\n")
            continue
        if len(modules[numero]) > 1:
            print(f"[ATTENTION] Q{numero} : plusieurs fichiers ({', '.join(modules[numero])})")
        for nom_module in modules[numero]:
            statut, resultat, details = lancer(nom_module, stations, trajets, abonnes)
            bilan[statut] += 1
            titre = resultat["question"] if resultat and "question" in resultat else f"Q{numero} ({nom_module})"
            print(f"[{statut}]".ljust(12) + titre)
            if resultat and "chiffre_cle" in resultat:
                print(f"            chiffre clé : {resultat['chiffre_cle']}")
            for detail in details:
                print(f"            -> {detail}")
            print()

    total = sum(bilan.values())
    print("=" * 60)
    print(f"{bilan['OK']}/{total} OK | {bilan['INCOMPLET']} incomplet(s) | "
          f"{bilan['ERREUR']} erreur(s) | {bilan['ABSENT']} absent(s)")
    print("(« OK » veut dire : le module s'exécute et respecte le contrat, pas que ses résultats sont justes.)")
    sys.exit(1 if bilan["ERREUR"] or bilan["INCOMPLET"] else 0)


if __name__ == "__main__":
    main()