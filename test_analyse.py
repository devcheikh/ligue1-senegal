import tempfile
import unittest
from pathlib import Path

import analyse

ENTETE = ",".join(analyse.COLONNES) + "\n"


class TestAnalyse(unittest.TestCase):
    def charger(self, texte, encodage="utf-8"):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.csv"
            f.write_text(texte, encoding=encodage)
            return analyse.charger(f)

    def test_classement_et_forme(self):
        m = self.charger(ENTETE + "S,1,2026-01-01,A,B,2,0,x\nS,2,2026-01-08,B,A,1,1,x\n")
        a, b = analyse.classement(m)
        self.assertEqual((a["equipe"], a["pts"], a["bp"], a["bc"]), ("A", 4, 3, 1))
        self.assertEqual((b["g"], b["n"], b["p"], b["pts"]), (0, 1, 1, 1))
        self.assertEqual(analyse.forme(m, "A"), "VN")
        self.assertEqual(analyse.classement(m, "domicile")[0]["pts"], 3)

    def test_format_excel_et_match_non_joue(self):
        m = self.charger(ENTETE.replace(",", ";") + "S;1;01/02/2026;Thiès;B;0;0;x\nS;2;;B;Thiès;;;\n", "cp1252")
        self.assertEqual(len(m), 1)
        self.assertEqual((m[0]["domicile"], m[0]["date"].month), ("Thiès", 2))

    def test_erreurs_signalees(self):
        for lignes, attendu in [
            ("S,1,2026-01-01,A,B,1,0,x\nS,2,2026-01-02,A,B,1,0,x\n", "double"),
            ("S,1,2026-01-01,A,B,1,0,x\nS,1,2026-01-01,A,C,1,0,x\n", "deux fois"),
            ("S,1,2026-01-01,A,B,1,,x\n", "buts_ext"),
            ("S,1,hier,A,B,1,0,x\n", "date"),
        ]:
            with self.subTest(attendu), self.assertRaisesRegex(analyse.ErreurDonnees, attendu):
                self.charger(ENTETE + lignes)

    def test_simulation(self):
        m = self.charger(ENTETE + "S,1,2026-01-01,A,B,2,0,x\nS,2,2026-01-08,B,C,1,1,x\n")
        s = analyse.simuler(m, 1, 500)
        self.assertAlmostEqual(sum(v[0] for v in s.values()), 100)
        self.assertAlmostEqual(sum(v[1] for v in s.values()), 100)

    def test_saison_terminee(self):
        m = self.charger(ENTETE + "S,1,2026-01-01,A,B,2,0,x\nS,2,2026-01-08,B,A,1,1,x\n")
        self.assertEqual(analyse.simuler(m, 1, 50), {"A": (100, 0, 4), "B": (0, 100, 1)})

    def test_noms_proches(self):
        self.assertTrue(analyse.noms_proches(["Casa Sport", "Casa Sports"]))


if __name__ == "__main__":
    unittest.main()
