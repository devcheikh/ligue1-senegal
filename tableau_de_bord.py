"""Crée tableau_de_bord.html, une page autonome, à partir de data/matchs.csv.

    python tableau_de_bord.py

La mise en page est dans modele.html. Les lignes de data/notes.txt s'affichent en bas de page.
La page ne contient que des statistiques calculées, pas la liste des résultats.
"""
import json
import re
import sys
from pathlib import Path

import analyse

DOSSIER = Path(__file__).parent
RELEGUES = 2
COMPTEUR = ""  # code GoatCounter ; vide = aucun compteur


def donnees():
    tous = analyse.charger(DOSSIER / "data" / "matchs.csv")
    if not tous:
        raise SystemExit("Aucun match joué dans data/matchs.csv.")
    saison = max(m["saison"] for m in tous)
    matchs = [m for m in tous if m["saison"] == saison]
    table = analyse.classement(matchs)
    noms = [s["equipe"] for s in table]
    dom = {s["equipe"]: s for s in analyse.classement(matchs, "domicile", noms)}
    ext = {s["equipe"]: s for s in analyse.classement(matchs, "exterieur", noms)}
    rangs, simu = analyse.evolution(matchs), analyse.simuler(matchs, RELEGUES)
    journees = sorted({m["journee"] for m in matchs})
    joues = {(m["domicile"], m["exterieur"]) for m in matchs}
    moyenne = {s["equipe"]: s["pts"] / s["j"] for s in table}

    equipes = []
    for s in table:
        e = s["equipe"]
        recoit = [a for a in noms if a != e and (e, a) not in joues]
        va = [a for a in noms if a != e and (a, e) not in joues]
        restants = [moyenne[a] for a in recoit + va]
        titre, relegation, points = simu[e]
        equipes.append(dict(
            nom=e, j=s["j"], g=s["g"], n=s["n"], p=s["p"], bp=s["bp"], bc=s["bc"], pts=s["pts"],
            forme=analyse.forme(matchs, e), rangs=[rangs[e][j] for j in journees],
            dom=[dom[e]["pts"], dom[e]["j"]], ext=[ext[e]["pts"], ext[e]["j"]],
            titre=round(titre, 1), releg=round(relegation, 1), prevu=round(points),
            recoit=len(recoit), va=len(va),
            adv=round(sum(restants) / len(restants), 2) if restants else None))
    notes = DOSSIER / "data" / "notes.txt"
    return dict(
        saison=saison, journees=journees, matchs=len(matchs), relegues=RELEGUES,
        date=f"{max(m['date'] for m in matchs):%d/%m/%Y}",
        dom=sum(m["buts_dom"] > m["buts_ext"] for m in matchs),
        nul=sum(m["buts_dom"] == m["buts_ext"] for m in matchs),
        ext=sum(m["buts_dom"] < m["buts_ext"] for m in matchs),
        buts=sum(m["buts_dom"] + m["buts_ext"] for m in matchs), equipes=equipes,
        notes=[l for l in notes.read_text(encoding="utf-8").splitlines() if l.strip()] if notes.exists() else [])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    contenu = json.dumps(donnees(), ensure_ascii=False).replace("<", "\\u003c")
    page = (DOSSIER / "modele.html").read_text(encoding="utf-8").replace("/*DONNEES*/null", contenu)
    if COMPTEUR:
        if not re.fullmatch(r"[a-z0-9-]+", COMPTEUR):
            raise SystemExit("COMPTEUR : lettres minuscules, chiffres et tirets seulement.")
        page = page.replace("<!--MENTION-->", "<p>Visites comptées avec GoatCounter, sans cookies.</p>").replace(
            "<!--COMPTEUR-->", f'<script data-goatcounter="https://{COMPTEUR}.goatcounter.com/count" '
                               'async src="https://gc.zgo.at/count.js"></script>')
    sortie = DOSSIER / "tableau_de_bord.html"
    sortie.write_text(page, encoding="utf-8")
    print(f"Page créée : {sortie}")


if __name__ == "__main__":
    main()
