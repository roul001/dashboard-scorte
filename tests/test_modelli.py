import unittest

from modelli import previsione_stagionale_moltiplicativa


class TestStagionale(unittest.TestCase):
    def test_serie_costante(self):
        self.assertAlmostEqual(
            previsione_stagionale_moltiplicativa([10] * 104), 10.0
        )

    def test_ciclo_ripetuto(self):
        # Ciclo [1, 2, 3, 6]: la prossima settimana è l'inizio del ciclo.
        serie = [1, 2, 3, 6] * 3
        self.assertAlmostEqual(
            previsione_stagionale_moltiplicativa(serie, periodo=4), 1.0
        )

    def test_storico_corto_usa_ultimo_valore(self):
        self.assertEqual(
            previsione_stagionale_moltiplicativa([5, 7, 9], periodo=52), 9.0
        )

    def test_serie_di_zeri(self):
        self.assertEqual(
            previsione_stagionale_moltiplicativa([0] * 104), 0.0
        )


if __name__ == "__main__":
    unittest.main()