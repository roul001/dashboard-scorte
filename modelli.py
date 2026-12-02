def previsione_smoothing(valori, alpha):
    """Prevede il prossimo valore con smoothing esponenziale semplice."""
    if not 0 <= alpha <= 1:
        raise ValueError("Alpha deve essere compreso tra 0 e 1.")

    valori = [float(valore) for valore in valori]

    if not valori:
        raise ValueError("Serve almeno una vendita per la previsione.")

    livello = valori[0]

    for vendita in valori[1:]:
        livello = alpha * vendita + (1 - alpha) * livello

    return livello

def previsione_regressione(valori):
    """Prevede il prossimo periodo con una retta stimata sullo storico."""
    valori = [float(valore) for valore in valori]

    if len(valori) < 2:
        raise ValueError(
            "Servono almeno due osservazioni per la regressione."
        )

    numero_osservazioni = len(valori)

    # Le settimane sono numerate da 0 a n - 1.
    tempi = list(range(numero_osservazioni))

    media_tempo = sum(tempi) / numero_osservazioni
    media_vendite = sum(valori) / numero_osservazioni

    numeratore = sum(
        (tempo - media_tempo) * (vendita - media_vendite)
        for tempo, vendita in zip(tempi, valori)
    )

    denominatore = sum(
        (tempo - media_tempo) ** 2
        for tempo in tempi
    )

    pendenza = numeratore / denominatore
    intercetta = media_vendite - pendenza * media_tempo

    # Dopo le posizioni 0, ..., n - 1, il periodo futuro è n.
    previsione = intercetta + pendenza * numero_osservazioni

    return previsione

def pendenza(valori):
    """Pendenza della retta di regressione: variazione media per settimana."""
    valori = [float(valore) for valore in valori]
    n = len(valori)
    tempi = range(n)
    media_tempo = (n - 1) / 2
    media_valori = sum(valori) / n
    numeratore = sum((t - media_tempo) * (v - media_valori) for t, v in zip(tempi, valori))
    denominatore = sum((t - media_tempo) ** 2 for t in tempi)
    return numeratore / denominatore


def descrivi_serie(quantita):
    """Indicatori sintetici dell'andamento di una serie settimanale."""
    valori = [float(valore) for valore in quantita]
    media = sum(valori) / len(valori)
    varianza = sum((v - media) ** 2 for v in valori) / (len(valori) - 1)
    deviazione = varianza ** 0.5

    return {
        "Media": media,
        "CV": deviazione / media if media > 0 else float("nan"),
        "Pendenza (cartoni/sett.)": pendenza(valori),
        "Settimane a zero": sum(1 for v in valori if v == 0),
    }

def previsione_stagionale_moltiplicativa(valori, periodo=52):
    """Prossima settimana = livello recente x indice stagionale della settimana."""
    valori = [float(valore) for valore in valori]

    if not valori:
        raise ValueError("Serve almeno una vendita per la previsione.")

    if len(valori) < periodo:
        return valori[-1]

    cicli_completi = len(valori) // periodo
    blocco = valori[len(valori) - cicli_completi * periodo:]
    cicli = [
        blocco[i * periodo:(i + 1) * periodo]
        for i in range(cicli_completi)
    ]

    rapporti = []
    for ciclo in cicli:
        media_ciclo = sum(ciclo) / periodo
        if media_ciclo > 0:
            rapporti.append(ciclo[0] / media_ciclo)

    if not rapporti:
        return 0.0

    indice = sum(rapporti) / len(rapporti)
    livello = sum(valori[-periodo:]) / periodo

    return max(0.0, livello * indice)