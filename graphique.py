"""Image LinkedIn : points par match à domicile et à l'extérieur (nécessite Pillow, polices Windows).

    python graphique.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import analyse

DOSSIER = Path(__file__).parent
E = 2  # facteur d'échelle : image finale 2160 x 2700
L, H = 1080, 1350
FOND, ENCRE, GRIS, GRILLE, LIEN = "#ffffff", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
DOM, EXT = "#257de0", "#f47230"
X0, X1, MAXI = 350, 1000, 2.5
Y0, PAS, ECART_GROUPES = 392, 48, 44


def police(taille, gras=False):
    return ImageFont.truetype("seguisb.ttf" if gras else "segoeui.ttf", taille * E)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tous = analyse.charger(DOSSIER / "data" / "matchs.csv")
    saison = max(m["saison"] for m in tous)
    matchs = [m for m in tous if m["saison"] == saison]
    moyennes = [{s["equipe"]: s["pts"] / s["j"] for s in analyse.classement(matchs, lieu) if s["j"]}
                for lieu in ("domicile", "exterieur")]
    lignes = sorted(((e, moyennes[0][e], moyennes[1][e]) for e in moyennes[0] if e in moyennes[1]),
                    key=lambda l: l[2] - l[1])
    n = len(matchs)
    vd = sum(m["buts_dom"] > m["buts_ext"] for m in matchs)
    ve = sum(m["buts_dom"] < m["buts_ext"] for m in matchs)

    img = Image.new("RGB", (L * E, H * E), FOND)
    d = ImageDraw.Draw(img)

    def texte(x, y, t, taille, couleur=ENCRE, gras=False, ancre="ls"):
        d.text((x * E, y * E), t, font=police(taille, gras), fill=couleur, anchor=ancre)

    def point(x, y, couleur):
        for r, c in ((13, FOND), (11, couleur)):  # anneau blanc puis point
            d.ellipse([(x - r) * E, (y - r) * E, (x + r) * E, (y + r) * E], fill=c)

    def abscisse(v):
        return X0 + v / MAXI * (X1 - X0)

    texte(60, 104, "Recevoir n'aide presque pas", 52, gras=True)
    texte(60, 156, f"Ligue 1 sénégalaise {saison} : points par match à domicile et à l'extérieur", 28, GRIS)
    texte(60, 222, f"{n} matchs : {vd} victoires à domicile, {n - vd - ve} nuls, "
                   f"{ve} victoires à l'extérieur", 28, gras=True)
    point(72, 272, DOM)
    texte(94, 281, "À domicile", 26)
    point(262, 272, EXT)
    texte(284, 281, "À l'extérieur", 26)

    groupes = [("Mieux à domicile", [l for l in lignes if l[1] >= l[2]]),
               ("Mieux à l'extérieur", [l for l in lignes if l[1] < l[2]])]
    bas = Y0 + len(lignes) * PAS + ECART_GROUPES
    for i in range(6):
        x = abscisse(i * 0.5)
        d.line([x * E, 350 * E, x * E, (bas - 20) * E], fill=GRILLE, width=E)
        texte(x, bas + 12, f"{i * 0.5:g}".replace(".", ","), 22, GRIS, ancre="ms")

    y = Y0
    for titre, equipes in groupes:
        if not equipes:
            continue
        texte(60, y - 30, titre, 24, GRIS, gras=True)
        for nom, dom, ext in equipes:
            texte(60, y + 9, nom, 26)
            d.line([abscisse(dom) * E, y * E, abscisse(ext) * E, y * E], fill=LIEN, width=4 * E)
            point(abscisse(dom), y, DOM)
            point(abscisse(ext), y, EXT)
            mini, maxi = sorted((dom, ext))
            texte(abscisse(mini) - 18, y + 8, f"{mini:.1f}".replace(".", ","), 22, GRIS, ancre="rs")
            texte(abscisse(maxi) + 18, y + 8, f"{maxi:.1f}".replace(".", ","), 22, GRIS)
            y += PAS
        y += ECART_GROUPES

    derniere, date = max(m["journee"] for m in matchs), max(m["date"] for m in matchs)
    texte(60, H - 66, f"Journées 1 à {derniere}, au {date:%d/%m/%Y}.", 22, GRIS)
    texte(60, H - 34, "Sources : RSSSF (Karel Stokkermans) et Futbol24. Calculs personnels.", 22, GRIS)
    sortie = DOSSIER / "domicile_exterieur.png"
    img.save(sortie)
    print(sortie, img.size)


if __name__ == "__main__":
    main()
