"""Trasformazioni di scenario applicate alla serie della domanda.

La serie originale non viene mai modificata: le funzioni restituiscono
una NUOVA serie, da usare solo per la simulazione nella dashboard.
"""
import numpy as np

FINESTRA_REGOLARE = 5  


def scomponi(quantita):
    """Divide la serie in componente regolare e residuo casuale."""
    regolare = quantita.rolling(
        window=FINESTRA_REGOLARE, center=True, min_periods=1
    ).mean()
    residuo = quantita - regolare
    return regolare, residuo

def fattore_stagionale(settimane, ampiezza, periodo, settimana_picco):
    """Fattore moltiplicativo: 1 + ampiezza nel picco, 1 - ampiezza nel minimo."""
    settimana_anno = settimane.dt.isocalendar().week.astype(int).to_numpy()
    angolo = 2 * np.pi * (settimana_anno - settimana_picco) / periodo
    return 1 + ampiezza * np.cos(angolo)

def applica_scenario(dati, variabilita=1.0, crescita_annua=0.0,
                     ampiezza=0.0, periodo=52, settimana_picco=1):
    """Restituisce una copia di dati con la colonna quantita trasformata."""
    risultato = dati.copy()
    quantita = risultato["quantita"].astype(float)

    regolare, residuo = scomponi(quantita)
    t = np.arange(len(quantita))
    fattore = fattore_stagionale(
        risultato["settimana"], ampiezza, periodo, settimana_picco
    )

    fattore_trend = 1 + crescita_annua * t / 52

    nuova = (regolare + variabilita * residuo) * fattore * fattore_trend
    risultato["quantita"] = np.round(np.clip(nuova, 0, None)).astype(int)
    return risultato


def scenario_attivo(variabilita, crescita_annua, ampiezza):
    """True se almeno un parametro e diverso dal valore neutro."""
    return variabilita != 1.0 or crescita_annua != 0.0 or ampiezza != 0.0

