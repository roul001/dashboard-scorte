import unittest

from scorte import calcola_ordine


class TestCalcoloOrdine(unittest.TestCase):
    def calcola(self, **modifiche):
        parametri = {
            "domanda_settimanale": 30,
            "giacenza": 20,
            "in_arrivo": 10,
            "arretrati": 0,
            "lead_time": 1,
            "sicurezza": 10,
        }

        parametri.update(modifiche)

        return calcola_ordine(**parametri)

    def test_scenario_base(self):
        risultato = self.calcola()

        self.assertEqual(risultato["periodo_copertura"], 2)
        self.assertEqual(risultato["domanda_copertura"], 60)
        self.assertEqual(risultato["posizione"], 30)
        self.assertEqual(risultato["obiettivo"], 70)
        self.assertEqual(risultato["ordine"], 40)

    def test_giacenza_elevata_ordine_zero(self):
        risultato = self.calcola(giacenza=1000)

        self.assertEqual(risultato["ordine"], 0)

    def test_arrivi_riducono_ordine(self):
        base = self.calcola()
        con_piu_arrivi = self.calcola(in_arrivo=25)

        self.assertEqual(
            con_piu_arrivi["ordine"],
            base["ordine"] - 15,
        )

    def test_arrivi_sufficienti_ordine_zero(self):
        risultato = self.calcola(in_arrivo=100)

        self.assertEqual(risultato["ordine"], 0)

    def test_arretrati_aumentano_ordine(self):
        base = self.calcola()
        con_arretrati = self.calcola(arretrati=7)

        self.assertEqual(
            con_arretrati["ordine"],
            base["ordine"] + 7,
        )

    def test_lead_time_maggiore(self):
        risultato = self.calcola(lead_time=2)

        self.assertEqual(risultato["periodo_copertura"], 3)
        self.assertEqual(risultato["domanda_copertura"], 90)
        self.assertEqual(risultato["ordine"], 70)

    def test_sicurezza_maggiore(self):
        base = self.calcola()
        con_piu_sicurezza = self.calcola(sicurezza=15)

        self.assertEqual(
            con_piu_sicurezza["ordine"],
            base["ordine"] + 5,
        )

    def test_arrotondamento_per_eccesso(self):
        risultato = self.calcola(
            domanda_settimanale=30.2
        )

        self.assertAlmostEqual(
            risultato["obiettivo"],
            70.4,
        )
        self.assertEqual(risultato["ordine"], 41)

    def test_posizione_uguale_obiettivo(self):
        risultato = self.calcola(
            giacenza=60,
            in_arrivo=10,
        )

        self.assertEqual(risultato["posizione"], 70)
        self.assertEqual(risultato["ordine"], 0)

    def test_posizione_negativa_per_arretrati(self):
        risultato = self.calcola(
            giacenza=0,
            in_arrivo=0,
            arretrati=5,
        )

        self.assertEqual(risultato["posizione"], -5)
        self.assertEqual(risultato["ordine"], 75)

    def test_domanda_e_sicurezza_zero(self):
        risultato = self.calcola(
            domanda_settimanale=0,
            giacenza=0,
            in_arrivo=0,
            arretrati=0,
            sicurezza=0,
        )

        self.assertEqual(risultato["ordine"], 0)


if __name__ == "__main__":
    unittest.main()