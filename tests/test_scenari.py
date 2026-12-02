import unittest

import pandas as pd

from scenari import (
    applica_scenario,
    fattore_stagionale,
    scenario_attivo,
    scomponi,
)


def crea_dati(valori):
    """Serie settimanale che parte da lunedi 1 gennaio 2024 (settimana ISO 1)."""
    settimane = pd.date_range("2024-01-01", periods=len(valori), freq="7D")
    return pd.DataFrame({
        "settimana": settimane,
        "prodotto": "TEST",
        "quantita": valori,
    })


class TestScomponi(unittest.TestCase):
    def test_regolare_piu_residuo_uguale_serie(self):
        quantita = pd.Series([10.0, 30.0, 20.0, 50.0, 40.0, 60.0, 30.0])
        regolare, residuo = scomponi(quantita)
        pd.testing.assert_series_equal(regolare + residuo, quantita)

    def test_serie_costante_senza_residuo(self):
        regolare, residuo = scomponi(pd.Series([7.0] * 10))
        self.assertTrue((regolare == 7.0).all())
        self.assertTrue((residuo == 0.0).all())


class TestFattoreStagionale(unittest.TestCase):
    def test_picco_e_minimo(self):
        settimane = pd.Series(pd.date_range("2024-01-01", periods=52, freq="7D"))
        fattore = fattore_stagionale(settimane, 0.5, 52, settimana_picco=1)
        self.assertAlmostEqual(fattore[0], 1.5)    # settimana 1: picco
        self.assertAlmostEqual(fattore[26], 0.5)   # settimana 27: minimo

    def test_ampiezza_zero_fattore_neutro(self):
        settimane = pd.Series(pd.date_range("2024-01-01", periods=20, freq="7D"))
        fattore = fattore_stagionale(settimane, 0.0, 52, settimana_picco=10)
        self.assertTrue((fattore == 1.0).all())


class TestApplicaScenario(unittest.TestCase):
    def setUp(self):
        self.valori = [100, 120, 90, 110, 130, 80, 100, 115, 95, 105]
        self.dati = crea_dati(self.valori)

    def test_scenario_neutro_restituisce_la_serie_base(self):
        risultato = applica_scenario(self.dati)
        self.assertEqual(list(risultato["quantita"]), self.valori)

    def test_originale_non_modificato(self):
        copia = self.dati.copy()
        applica_scenario(self.dati, variabilita=2.0, crescita_annua=0.3,
                         ampiezza=0.4)
        pd.testing.assert_frame_equal(self.dati, copia)

    def test_colonne_e_settimane_invariate(self):
        risultato = applica_scenario(self.dati, variabilita=1.5)
        self.assertEqual(list(risultato.columns), list(self.dati.columns))
        pd.testing.assert_series_equal(
            risultato["settimana"], self.dati["settimana"]
        )

    def test_variabilita_zero_lascia_solo_la_parte_regolare(self):
        regolare, _ = scomponi(self.dati["quantita"].astype(float))
        risultato = applica_scenario(self.dati, variabilita=0.0)
        self.assertEqual(
            list(risultato["quantita"]), list(regolare.round().astype(int))
        )

    def test_variabilita_doppia_aumenta_la_dispersione(self):
        base = applica_scenario(self.dati)["quantita"].std()
        doppia = applica_scenario(self.dati, variabilita=2.0)["quantita"].std()
        self.assertGreater(doppia, base)

    def test_trend_annuo(self):
        # Serie costante 100, +50% all'anno: dopo 52 settimane vale 150
        dati = crea_dati([100] * 53)
        risultato = applica_scenario(dati, crescita_annua=0.5)
        self.assertEqual(risultato["quantita"].iloc[0], 100)
        self.assertEqual(risultato["quantita"].iloc[52], 150)

    def test_stagionalita(self):
        dati = crea_dati([100] * 52)
        risultato = applica_scenario(dati, ampiezza=0.5, settimana_picco=1)
        self.assertEqual(risultato["quantita"].iloc[0], 150)
        self.assertEqual(risultato["quantita"].iloc[26], 50)

    def test_nessuna_quantita_negativa(self):
        # Trend -200% all'anno: senza il limite a zero i valori sarebbero negativi
        dati = crea_dati([100] * 60)
        risultato = applica_scenario(dati, crescita_annua=-2.0)
        self.assertTrue((risultato["quantita"] >= 0).all())
        self.assertEqual(risultato["quantita"].iloc[52], 0)

    def test_quantita_intere(self):
        risultato = applica_scenario(self.dati, variabilita=1.3, ampiezza=0.2)
        self.assertTrue(pd.api.types.is_integer_dtype(risultato["quantita"]))


class TestScenarioAttivo(unittest.TestCase):
    def test_valori_neutri(self):
        self.assertFalse(scenario_attivo(1.0, 0.0, 0.0))

    def test_un_parametro_modificato(self):
        self.assertTrue(scenario_attivo(1.5, 0.0, 0.0))
        self.assertTrue(scenario_attivo(1.0, 0.1, 0.0))
        self.assertTrue(scenario_attivo(1.0, 0.0, 0.2))


if __name__ == "__main__":
    unittest.main()