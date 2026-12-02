"""Caricamento e controllo del CSV delle vendite settimanali."""
import math
import pandas as pd


def carica_vendite(percorso):
    dati = pd.read_csv(percorso)
    richieste = {"settimana", "prodotto", "quantita"}
    if not richieste.issubset(dati.columns):
        raise ValueError("Il CSV deve contenere settimana, prodotto e quantita.")
    if dati.empty:
        raise ValueError("Il CSV non contiene vendite.")
    if dati[list(richieste)].isna().any().any():
        raise ValueError("Il CSV contiene valori mancanti nelle colonne richieste.")
    dati["prodotto"] = dati["prodotto"].astype(str).str.strip()
    if dati["prodotto"].eq("").any():
        raise ValueError("Sono presenti nomi di prodotto vuoti.")
    dati["settimana"] = pd.to_datetime(
        dati["settimana"], format="%Y-%m-%d", errors="raise"
    )
    dati["quantita"] = pd.to_numeric(dati["quantita"], errors="raise")
    if not dati["quantita"].map(math.isfinite).all():
        raise ValueError("Le quantità devono essere numeri finiti.")
    if dati["quantita"].lt(0).any():
        raise ValueError("Le quantità vendute non possono essere negative.")
    if dati.duplicated(["prodotto", "settimana"]).any():
        raise ValueError("Sono presenti righe duplicate per prodotto e settimana.")
    return dati.sort_values(["prodotto", "settimana"]).reset_index(drop=True)