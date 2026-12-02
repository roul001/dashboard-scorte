import math
import unittest

import pandas as pd

from valutazione import (
    classifica_validazione,
    crea_candidati,
    descrivi_parametro,
    dividi_periodi,
    mae_orizzonte,
    prevedi,
    previsione_ricorsiva,
    seleziona_metodo,
    valuta_periodo,
)


def crea_dati(valori):
    """Tabella settimanale con le colonne usate dalla dashboard."""
    settimane = pd.date_range("2024-01-01", periods=len(valori), freq="7D")
    return pd.DataFrame({
        "settimana": settimane,
        "prodotto": "TEST",
        "quantita": [float(v) for v in valori],
    })


class TestPrevedi(unittest.TestCase):
    def setUp(self):
        self.storico = pd.Series([10.0, 20.0, 30.0, 40.0])

    def test_media_mobile(self):
        # Media delle ultime 2 settimane: (30 + 40) / 2
        self.assertEqual(prevedi(self.storico, "Media mobile", 2), 35.0)

    def test_naive(self):
        self.assertEqual(prevedi(self.storico, "Naïve", None), 40.0)

    def test_smoothing_alpha_uno(self):
        # Con alpha = 1 lo smoothing coincide con l'ultima vendita
        self.assertEqual(
            prevedi(self.storico, "Smoothing esponenziale", 1.0), 40.0
        )

    def test_regressione_retta_perfetta(self):
        # Retta 10, 20, 30, 40: la settimana successiva vale 50
        self.assertAlmostEqual(
            prevedi(self.storico, "Regressione lineare", None), 50.0
        )

    def test_metodo_sconosciuto(self):
        with self.assertRaises(ValueError):
            prevedi(self.storico, "Metodo inventato", None)


class TestPrevisioneRicorsiva(unittest.TestCase):
    def test_numero_previsioni(self):
        previsioni = previsione_ricorsiva([5, 6, 7], "Naïve", None, 4)
        self.assertEqual(previsioni, [7.0, 7.0, 7.0, 7.0])

    def test_regressione_prosegue_la_retta(self):
        previsioni = previsione_ricorsiva(
            [10, 20, 30], "Regressione lineare", None, 3
        )
        for ottenuto, atteso in zip(previsioni, [40, 50, 60]):
            self.assertAlmostEqual(ottenuto, atteso)

    def test_storico_originale_non_modificato(self):
        storico = [1.0, 2.0, 3.0]
        previsione_ricorsiva(storico, "Naïve", None, 5)
        self.assertEqual(storico, [1.0, 2.0, 3.0])


class TestValutaPeriodo(unittest.TestCase):
    def test_errori_naive(self):
        dati = crea_dati([10, 12, 9, 15])
        tabella, mae, rmse = valuta_periodo(dati, 1, 4, "Naïve", None)
        # Errori: 12-10 = 2, 9-12 = -3, 15-9 = 6
        self.assertEqual(list(tabella["Errore"]), [2.0, -3.0, 6.0])
        self.assertAlmostEqual(mae, 11 / 3)
        self.assertAlmostEqual(rmse, math.sqrt(49 / 3))

    def test_nessun_dato_futuro(self):
        # La previsione della settimana 2 usa solo le settimane 0 e 1
        dati = crea_dati([10, 20, 1000])
        tabella, _, _ = valuta_periodo(dati, 2, 3, "Media mobile", 2)
        self.assertEqual(tabella["Previsione"].iloc[0], 15.0)

    def test_serie_costante_errore_zero(self):
        dati = crea_dati([8] * 10)
        _, mae, rmse = valuta_periodo(dati, 3, 10, "Media mobile", 3)
        self.assertEqual(mae, 0.0)
        self.assertEqual(rmse, 0.0)


class TestSuddivisioneECandidati(unittest.TestCase):
    def test_tre_parti_uguali(self):
        self.assertEqual(dividi_periodi(156), (52, 104))

    def test_resto_allo_storico_iniziale(self):
        # 31 settimane: 11 iniziali, 10 validazione, 10 test
        self.assertEqual(dividi_periodi(31), (11, 21))

    def test_candidati(self):
        candidati = crea_candidati()
        self.assertEqual(len(candidati), 14)
        self.assertEqual(len(set(candidati)), 14)
        self.assertIn(("Media mobile", 12), candidati)
        self.assertIn(("Smoothing esponenziale", 0.5), candidati)

    def test_descrivi_parametro(self):
        self.assertEqual(
            descrivi_parametro("Media mobile", 4), "Finestra: 4 settimane"
        )
        self.assertEqual(
            descrivi_parametro("Smoothing esponenziale", 0.3), "Alpha: 0.3"
        )
        self.assertEqual(
            descrivi_parametro("Naïve", None), "Nessun parametro da selezionare"
        )


class TestOrizzonteEClassifica(unittest.TestCase):
    def test_mae_orizzonte_serie_costante(self):
        dati = crea_dati([20] * 40)
        self.assertEqual(mae_orizzonte(dati, 10, 40, "Naïve", None), 0.0)

    def test_mae_orizzonte_periodo_troppo_corto(self):
        # 5 settimane di validazione non bastano per un orizzonte di 13
        dati = crea_dati([20] * 40)
        self.assertTrue(math.isnan(mae_orizzonte(dati, 10, 15, "Naïve", None)))

    def test_classifica_premia_la_regressione_sul_trend(self):
        dati = crea_dati([10 + 2 * t for t in range(60)])
        candidati = [("Naïve", None), ("Regressione lineare", None)]
        classifica = classifica_validazione(dati, candidati, 20, 40)
        self.assertEqual(classifica.iloc[0]["Metodo"], "Regressione lineare")
        self.assertEqual(len(classifica), 2)

    def test_seleziona_metodo_su_trend(self):
        dati = crea_dati([10 + 2 * t for t in range(60)])
        metodo, parametro, sigma = seleziona_metodo(dati)
        self.assertEqual(metodo, "Regressione lineare")
        self.assertIsNone(parametro)
        self.assertAlmostEqual(sigma, 0.0, places=6)


if __name__ == "__main__":
    unittest.main()