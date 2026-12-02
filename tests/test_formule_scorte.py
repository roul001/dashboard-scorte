import unittest

import pandas as pd

from scorte import (
    calcola_giacenza_iniziale,
    calcola_scorta_anticipata,
    calcola_scorta_sicurezza,
)


class TestScortaSicurezza(unittest.TestCase):
    def test_valore_noto(self):
        # z(95%) = 1,645; 1,645 * 10 * radice(2) = 23,26
        ss = calcola_scorta_sicurezza(10, 0.95, lead_time=1)
        self.assertAlmostEqual(ss, 23.26, places=2)

    def test_cresce_con_lead_time(self):
        corta = calcola_scorta_sicurezza(10, 0.95, lead_time=1)
        lunga = calcola_scorta_sicurezza(10, 0.95, lead_time=3)
        self.assertGreater(lunga, corta)

    def test_sigma_zero(self):
        self.assertEqual(calcola_scorta_sicurezza(0, 0.98, lead_time=2), 0)


class TestScortaAnticipata(unittest.TestCase):
    def setUp(self):
        settimane = pd.date_range("2024-01-01", periods=52, freq="7D")
        self.dati = pd.DataFrame({"settimana": settimane, "quantita": 10.0})

    def test_domanda_piatta_nessuna_anticipata(self):
        anticipata, _ = calcola_scorta_anticipata(self.dati, 8, capacita=15)
        self.assertEqual(anticipata, 0)

    def test_picco_sopra_capacita(self):
        # Prima settimana dell'anno con domanda 40: eccesso 40 - 15 = 25
        self.dati.loc[0, "quantita"] = 40.0
        anticipata, tabella = calcola_scorta_anticipata(self.dati, 8, capacita=15)
        self.assertAlmostEqual(anticipata, 25)
        self.assertEqual(len(tabella), 8)


class TestGiacenzaIniziale(unittest.TestCase):
    def test_una_settimana(self):
        self.assertEqual(calcola_giacenza_iniziale(419.7, 1.0), 420)

    def test_mezza_settimana(self):
        self.assertEqual(calcola_giacenza_iniziale(100, 0.5), 50)

    def test_previsione_negativa(self):
        self.assertEqual(calcola_giacenza_iniziale(-5, 2.0), 0)

    def test_copertura_negativa(self):
        with self.assertRaises(ValueError):
            calcola_giacenza_iniziale(100, -1)


if __name__ == "__main__":
    unittest.main()