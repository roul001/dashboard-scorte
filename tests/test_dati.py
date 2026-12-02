import os
import tempfile
import unittest
from pathlib import Path

from dati import carica_vendite


class TestCaricaVendite(unittest.TestCase):
    def scrivi_csv(self, contenuto):
        """Crea un CSV temporaneo e restituisce il percorso."""
        file = tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        )
        file.write(contenuto)
        file.close()
        self.addCleanup(os.remove, file.name)
        return file.name

    def test_file_valido_ordinato(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n"
            "2024-01-08,B,5\n"
            "2024-01-01,B,3\n"
            "2024-01-01, A ,7\n"
        )
        dati = carica_vendite(percorso)
        self.assertEqual(list(dati["prodotto"]), ["A", "B", "B"])
        self.assertEqual(list(dati["quantita"]), [7, 3, 5])
        self.assertEqual(str(dati["settimana"].dtype)[:10], "datetime64")

    def test_colonna_mancante(self):
        percorso = self.scrivi_csv("settimana,prodotto\n2024-01-01,A\n")
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_file_senza_righe(self):
        percorso = self.scrivi_csv("settimana,prodotto,quantita\n")
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_valore_mancante(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n2024-01-01,A,\n"
        )
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_prodotto_vuoto(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n2024-01-01,   ,4\n"
        )
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_data_formato_errato(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n01/01/2024,A,4\n"
        )
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_quantita_infinita(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n2024-01-01,A,inf\n"
        )
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_quantita_negativa(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n2024-01-01,A,-1\n"
        )
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_righe_duplicate(self):
        percorso = self.scrivi_csv(
            "settimana,prodotto,quantita\n"
            "2024-01-01,A,4\n"
            "2024-01-01,A,6\n"
        )
        with self.assertRaises(ValueError):
            carica_vendite(percorso)

    def test_file_del_progetto(self):
        dati = carica_vendite(
            Path(__file__).resolve().parent.parent
            / "data" / "processed" / "vendite_bauli.csv"
        )
        self.assertEqual(dati.shape, (624, 3))
        self.assertEqual(dati["prodotto"].nunique(), 4)


if __name__ == "__main__":
    unittest.main()