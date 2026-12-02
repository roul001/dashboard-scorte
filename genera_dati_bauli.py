"""Genera le serie storiche settimanali della domanda per 4 articoli Bauli.

I dati sono GENERATI (non reali): seguono ipotesi coerenti con il tipo
di prodotto e sono riproducibili grazie al seed fisso.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42                      
DATA_INIZIO = "2023-01-02"     
N_SETTIMANE = 156              
FILE_USCITA = Path("data/processed/vendite_bauli.csv")

PASQUA = ["2023-04-09", "2024-03-31", "2025-04-20"]

def crea_settimane():
    """Restituisce le date (lunedi) delle settimane della serie."""
    return pd.date_range(start=DATA_INIZIO, periods=N_SETTIMANE, freq="W-MON")


def picco(settimane, data_picco, ampiezza, larghezza_sett, ultima_data):
    """Picco a campana centrato su data_picco, azzerato dopo ultima_data."""
    distanza = (settimane - pd.Timestamp(data_picco)).days.to_numpy() / 7
    valori = ampiezza * np.exp(-0.5 * (distanza / larghezza_sett) ** 2)
    valori[settimane > pd.Timestamp(ultima_data)] = 0
    return valori


def aggiungi_rumore(base, cv, rng):
    """Aggiunge variabilita casuale proporzionale al livello (cv = coeff. di variazione)."""
    rumore = rng.normal(loc=1.0, scale=cv, size=len(base))
    domanda = base * rumore
    return np.round(np.clip(domanda, 0, None)).astype(int)


def serie_buondi(settimane, rng):
    """P1 - Buondi: prodotto continuativo, domanda stazionaria."""
    base = np.full(len(settimane), 400.0)
    return aggiungi_rumore(base, cv=0.12, rng=rng)


def serie_senza_glutine(settimane, rng):
    """P2 - Croissant senza glutine: linea nuova in crescita (trend)."""
    t = np.arange(len(settimane))
    base = 40 + 0.6 * t
    return aggiungi_rumore(base, cv=0.15, rng=rng)


def serie_pandoro(settimane, rng):
    """P3 - Pandoro: stagionalita forte, picco a inizio dicembre."""
    base = np.zeros(len(settimane))
    for anno in settimane.year.unique():
        base += picco(settimane, f"{anno}-12-01", ampiezza=900,
                      larghezza_sett=3, ultima_data=f"{anno}-12-24")
    return aggiungi_rumore(base, cv=0.15, rng=rng)


def serie_colomba(settimane, rng):
    """P4 - Colomba: stagionalita con picco mobile (2 settimane prima di Pasqua)."""
    base = np.zeros(len(settimane))
    for data_pasqua in PASQUA:
        pasqua = pd.Timestamp(data_pasqua)
        base += picco(settimane, pasqua - pd.Timedelta(weeks=2), ampiezza=600,
                      larghezza_sett=2, ultima_data=pasqua)
    return aggiungi_rumore(base, cv=0.15, rng=rng)

# ---------------------------------------------------------------------------
# Blocco 4 - Costruzione del CSV
# ---------------------------------------------------------------------------
def main():
    rng = np.random.default_rng(SEED)
    settimane = crea_settimane()

    prodotti = {
        "P1_Buondi": serie_buondi(settimane, rng),
        "P2_Senza_glutine": serie_senza_glutine(settimane, rng),
        "P3_Pandoro": serie_pandoro(settimane, rng),
        "P4_Colomba": serie_colomba(settimane, rng),
    }

    tabelle = []
    for nome, domanda in prodotti.items():
        tabelle.append(pd.DataFrame({"settimana": settimane,
                                     "prodotto": nome,
                                     "quantita": domanda}))
    vendite = pd.concat(tabelle, ignore_index=True)

    FILE_USCITA.parent.mkdir(parents=True, exist_ok=True)
    vendite.to_csv(FILE_USCITA, index=False)

    print(f"Salvato {FILE_USCITA}: {len(vendite)} righe")
    print(vendite.groupby("prodotto")["quantita"].agg(["mean", "std", "min", "max"]).round(1))


if __name__ == "__main__":
    main()

