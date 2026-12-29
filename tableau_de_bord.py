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


def fiche(equipe):
    """Ville, stade, entraîneur, capitaine et joueur le plus cher du club, lus dans data/clubs.json (None si le club n'y est pas)."""
    fichier = DOSSIER / "data" / "clubs.json"
    base = json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {"clubs": {}}
    if equipe not in base["clubs"]:
        print(f"Attention : pas de fiche pour {equipe} dans data/clubs.json, sa carte ne sera pas affichée.")
        return None
    return dict(base["clubs"][equipe], verifie=base["verifie"])


def leader(matchs, table, rangs):
    """Chiffres de la rubrique consacrée au premier du classement."""
    e, pts = table[0]["equipe"], table[0]["pts"]
    siens = sorted((m for m in matchs if e in (m["domicile"], m["exterieur"])), key=lambda m: (m["date"], m["journee"]))
    encaisses = [m["buts_ext"] if m["domicile"] == e else m["buts_dom"] for m in siens]
    parcours = analyse.forme(matchs, e, len(siens))
    rang = [rangs[e][j] for j in sorted(rangs[e])]
    serie = len(rang) - max((i + 1 for i, r in enumerate(rang) if r != 1), default=0)
    dom = analyse.classement(matchs, "domicile", [s["equipe"] for s in table])
    dom = next(s for s in dom if s["equipe"] == e)
    return dict(
        nom=e, avance=pts - table[1]["pts"], depuis=sorted(rangs[e])[-serie], en_tete=rang.count(1),
        zero=encaisses.count(0), invaincu=len(parcours) - parcours.rfind("D") - 1, parcours=parcours,
        dom=[dom["g"], dom["n"], dom["p"]], second=table[1]["equipe"])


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
            fiche=fiche(e), nom=e, j=s["j"], g=s["g"], n=s["n"], p=s["p"], bp=s["bp"], bc=s["bc"], pts=s["pts"],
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
        leader=leader(matchs, table, rangs),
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
