"""Analyse d'un championnat à partir d'un fichier de matchs (Python seul, sans dépendance).

    python analyse.py                                  # data/matchs.csv, dernière saison
    python analyse.py data/exemple.csv --sortie rapport_exemple.md
"""
import argparse
import csv
import difflib
import io
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

COLONNES = ["saison", "journee", "date", "domicile", "exterieur", "buts_dom", "buts_ext", "source"]
# Matchs moyens ajoutés à chaque équipe : évite les conclusions hâtives en début de saison.
POIDS_MOYENNE = 5


class ErreurDonnees(Exception):
    pass


def lire_date(texte):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(texte, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"date invalide « {texte} » (attendu AAAA-MM-JJ ou JJ/MM/AAAA)")


def charger(chemin):
    """Lit et contrôle le CSV. Les matchs sans score (pas encore joués) sont ignorés."""
    brut = Path(chemin).read_bytes()
    try:
        texte = brut.decode("utf-8-sig")
    except UnicodeDecodeError:
        texte = brut.decode("cp1252")  # CSV enregistré par Excel sous Windows
    entete = texte.split("\n", 1)[0]
    lecteur = csv.DictReader(io.StringIO(texte), delimiter=";" if ";" in entete else ",")
    manquantes = set(COLONNES) - set(lecteur.fieldnames or [])
    if manquantes:
        raise ErreurDonnees("Colonnes manquantes : " + ", ".join(sorted(manquantes)))

    matchs, erreurs, affiches, presences = [], [], set(), set()
    for ligne in lecteur:
        n = lecteur.line_num
        m = {c: " ".join((ligne[c] or "").split()) for c in COLONNES}
        if not any(m.values()):
            continue
        if not m["buts_dom"] and not m["buts_ext"]:
            continue
        try:
            m["journee"] = int(m["journee"])
            m["date"] = lire_date(m["date"])
            for c in ("buts_dom", "buts_ext"):
                if not m[c].isdecimal():
                    raise ValueError(f"{c} invalide « {m[c]} »")
                m[c] = int(m[c])
            if not m["saison"] or not m["domicile"] or not m["exterieur"]:
                raise ValueError("saison ou équipe manquante")
            if m["domicile"] == m["exterieur"]:
                raise ValueError("une équipe joue contre elle-même")
        except ValueError as e:
            erreurs.append(f"ligne {n} : {e}")
            continue
        affiche = (m["saison"], m["domicile"], m["exterieur"])
        if affiche in affiches:
            erreurs.append(f"ligne {n} : match en double {m['domicile']} - {m['exterieur']}")
        affiches.add(affiche)
        for equipe in (m["domicile"], m["exterieur"]):
            cle = (m["saison"], m["journee"], equipe)
            if cle in presences:
                erreurs.append(f"ligne {n} : {equipe} joue deux fois à la journée {m['journee']}")
            presences.add(cle)
        matchs.append(m)
    if erreurs:
        raise ErreurDonnees("Fichier à corriger :\n  " + "\n  ".join(erreurs))
    return matchs


def equipes_de(matchs):
    return sorted({m[c] for m in matchs for c in ("domicile", "exterieur")})


def noms_proches(equipes):
    """Paires de noms qui désignent peut-être le même club."""
    return [(a, b) for i, a in enumerate(equipes) for b in equipes[i + 1:]
            if difflib.SequenceMatcher(None, a.casefold(), b.casefold()).ratio() >= 0.85]


def points(pour, contre):
    return 3 if pour > contre else 1 if pour == contre else 0


def classement(matchs, lieu="tous", equipes=None):
    """lieu : tous, domicile ou exterieur. Tri : points, différence de buts, buts marqués."""
    t = {e: dict(equipe=e, j=0, g=0, n=0, p=0, bp=0, bc=0, pts=0) for e in equipes or equipes_de(matchs)}
    for m in matchs:
        for cote, pour, contre in (("domicile", m["buts_dom"], m["buts_ext"]),
                                   ("exterieur", m["buts_ext"], m["buts_dom"])):
            if lieu not in ("tous", cote):
                continue
            s, pts = t[m[cote]], points(pour, contre)
            s["j"] += 1
            s["bp"] += pour
            s["bc"] += contre
            s["pts"] += pts
            s[{3: "g", 1: "n", 0: "p"}[pts]] += 1
    return sorted(t.values(), key=lambda s: (-s["pts"], s["bc"] - s["bp"], -s["bp"], s["equipe"]))


def forme(matchs, equipe, nombre=5):
    """Derniers résultats, du plus ancien au plus récent."""
    res = []
    for m in sorted(matchs, key=lambda m: (m["date"], m["journee"])):
        if equipe == m["domicile"]:
            res.append(points(m["buts_dom"], m["buts_ext"]))
        elif equipe == m["exterieur"]:
            res.append(points(m["buts_ext"], m["buts_dom"]))
    return "".join({3: "V", 1: "N", 0: "D"}[p] for p in res[-nombre:])


def evolution(matchs):
    """Rang de chaque équipe après chaque journée."""
    equipes, rangs = equipes_de(matchs), defaultdict(dict)
    for j in sorted({m["journee"] for m in matchs}):
        table = classement([m for m in matchs if m["journee"] <= j], equipes=equipes)
        for rang, s in enumerate(table, 1):
            rangs[s["equipe"]][j] = rang
    return rangs


def tirage_poisson(alea, moyenne):
    seuil, k, produit = math.exp(-moyenne), 0, alea.random()
    while produit > seuil:
        k += 1
        produit *= alea.random()
    return k


def simuler(matchs, relegues, tirages=10000, graine=1):
    """Joue les matchs aller-retour restants. Renvoie {équipe: (titre %, relégation %, points moyens)}."""
    table = classement(matchs)
    equipes = [s["equipe"] for s in table]
    moy_dom = sum(m["buts_dom"] for m in matchs) / len(matchs)
    moy_ext = sum(m["buts_ext"] for m in matchs) / len(matchs)
    moyenne = (moy_dom + moy_ext) / 2 or 1

    def force(buts, joues):
        return (buts + POIDS_MOYENNE * moyenne) / ((joues + POIDS_MOYENNE) * moyenne)

    attaque = {s["equipe"]: force(s["bp"], s["j"]) for s in table}
    defense = {s["equipe"]: force(s["bc"], s["j"]) for s in table}
    joues = {(m["domicile"], m["exterieur"]) for m in matchs}
    restants = [(d, e, moy_dom * attaque[d] * defense[e], moy_ext * attaque[e] * defense[d])
                for d in equipes for e in equipes if d != e and (d, e) not in joues]

    alea, titres, descentes, total = random.Random(graine), Counter(), Counter(), Counter()
    for _ in range(tirages):
        # [points, différence, buts marqués, départage au hasard]
        t = {s["equipe"]: [s["pts"], s["bp"] - s["bc"], s["bp"], alea.random()] for s in table}
        for d, e, attendu_d, attendu_e in restants:
            bd, be = tirage_poisson(alea, attendu_d), tirage_poisson(alea, attendu_e)
            for equipe, pour, contre in ((d, bd, be), (e, be, bd)):
                t[equipe][0] += points(pour, contre)
                t[equipe][1] += pour - contre
                t[equipe][2] += pour
        ordre = sorted(equipes, key=t.get, reverse=True)
        titres[ordre[0]] += 1
        descentes.update(ordre[len(ordre) - relegues:])
        for equipe in equipes:
            total[equipe] += t[equipe][0]
    return {e: (100 * titres[e] / tirages, 100 * descentes[e] / tirages, total[e] / tirages) for e in equipes}


def tableau(entetes, lignes):
    sortie = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    return "\n".join(sortie + ["| " + " | ".join(map(str, l)) + " |" for l in lignes])


def ratio(a, b):
    return f"{a / b:.2f}" if b else "-"


def rapport(matchs, saison, relegues, tirages):
    table = classement(matchs)
    equipes = [s["equipe"] for s in table]
    n, derniere = len(matchs), max(m["journee"] for m in matchs)
    dom = {s["equipe"]: s for s in classement(matchs, "domicile", equipes)}
    ext = {s["equipe"]: s for s in classement(matchs, "exterieur", equipes)}
    rangs, simu = evolution(matchs), simuler(matchs, relegues, tirages)
    issues = Counter(points(m["buts_dom"], m["buts_ext"]) for m in matchs)
    buts = sum(m["buts_dom"] + m["buts_ext"] for m in matchs)
    journees = list(range(max(1, derniere - 9), derniere + 1))

    blocs = [
        f"# Saison {saison}, après la journée {derniere}",
        f"{n} matchs, {len(equipes)} équipes, {buts / n:.2f} buts par match.",
        "## Classement",
        tableau(["#", "Équipe", "J", "G", "N", "P", "BP", "BC", "Diff", "Pts", "Forme"],
                [[i, s["equipe"], s["j"], s["g"], s["n"], s["p"], s["bp"], s["bc"],
                  f"{s['bp'] - s['bc']:+d}", s["pts"], forme(matchs, s["equipe"])]
                 for i, s in enumerate(table, 1)]),
        "Départage : différence de buts, puis buts marqués. À comparer au règlement officiel.",
        "## Course au titre : rang par journée",
        tableau(["Équipe"] + [f"J{j}" for j in journees],
                [[e] + [rangs[e].get(j, "-") for j in journees] for e in equipes]),
        "## Domicile et extérieur",
        f"Victoires à domicile {100 * issues[3] / n:.0f} %, nuls {100 * issues[1] / n:.0f} %, "
        f"victoires à l'extérieur {100 * issues[0] / n:.0f} %.",
        tableau(["Équipe", "Pts/match dom.", "Pts/match ext."],
                [[e, ratio(dom[e]["pts"], dom[e]["j"]), ratio(ext[e]["pts"], ext[e]["j"])] for e in equipes]),
        "## Attaque et défense",
        tableau(["Équipe", "Buts marqués/match", "Buts encaissés/match"],
                [[s["equipe"], ratio(s["bp"], s["j"]), ratio(s["bc"], s["j"])] for s in table]),
        "## Fin de saison simulée",
        f"{tirages} simulations des matchs restants, {relegues} relégués. Ce sont des estimations "
        "fondées sur les seuls scores : ni blessures, ni transferts, ni pénalités.",
        tableau(["Équipe", "Titre", "Relégation", "Points moyens"],
                [[e, f"{simu[e][0]:.1f} %", f"{simu[e][1]:.1f} %", f"{simu[e][2]:.1f}"] for e in equipes]),
    ]
    return "\n\n".join(blocs) + "\n"


def main():
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Analyse d'un championnat de football")
    p.add_argument("fichier", nargs="?", default=str(Path(__file__).parent / "data" / "matchs.csv"))
    p.add_argument("--saison", help="par défaut, la plus récente du fichier")
    p.add_argument("--relegues", type=int, default=2, help="nombre de relégués (défaut : 2, à vérifier)")
    p.add_argument("--tirages", type=int, default=10000)
    p.add_argument("--sortie", default="rapport.md")
    a = p.parse_args()
    if a.tirages < 1:
        p.error("--tirages doit être au moins 1")
    try:
        tous = charger(a.fichier)
    except (ErreurDonnees, OSError) as e:
        sys.exit(str(e))
    if not tous:
        sys.exit(f"Aucun match joué dans {a.fichier}. Ajoutez des lignes, ou essayez data/exemple.csv.")
    saison = a.saison or max(m["saison"] for m in tous)
    matchs = [m for m in tous if m["saison"] == saison]
    if not matchs:
        sys.exit(f"Aucun match pour la saison {saison}.")
    if not 0 <= a.relegues < len(equipes_de(matchs)):
        sys.exit("--relegues doit être positif et inférieur au nombre d'équipes.")
    for x, y in noms_proches(equipes_de(matchs)):
        print(f"Attention : « {x} » et « {y} » sont-ils le même club ?", file=sys.stderr)
    texte = rapport(matchs, saison, a.relegues, a.tirages)
    Path(a.sortie).write_text(texte, encoding="utf-8")
    print(texte)
    print(f"Rapport enregistré : {Path(a.sortie).resolve()}")


if __name__ == "__main__":
    main()
