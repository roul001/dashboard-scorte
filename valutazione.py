import pandas as pd
import streamlit as st

from modelli import (
    previsione_smoothing,
    previsione_regressione,
    previsione_stagionale_moltiplicativa,
)

from esportazioni import pulsante_csv


def prevedi(storico, metodo, parametro):
    if metodo == "Media mobile":
        return float(storico.tail(int(parametro)).mean())

    if metodo == "Naïve":
        return float(storico.iloc[-1])

    if metodo == "Smoothing esponenziale":
        return float(previsione_smoothing(storico, parametro))

    if metodo == "Regressione lineare":
        return float(previsione_regressione(storico))
    if metodo == "Stagionale moltiplicativo":
        return float(previsione_stagionale_moltiplicativa(storico))
    raise ValueError(f"Metodo non riconosciuto: {metodo}")

def previsione_ricorsiva(storico, metodo, parametro, settimane):
    """Previsioni per piu settimane: ogni previsione entra nello storico."""
    storico = [float(valore) for valore in storico]
    previsioni = []
    for _ in range(settimane):
        valore = prevedi(pd.Series(storico), metodo, parametro)
        previsioni.append(valore)
        storico.append(valore)
    return previsioni


def valuta_periodo(dati, inizio, fine, metodo, parametro):
    risultati = []

    for posizione in range(inizio, fine):
        storico = dati.iloc[:posizione]["quantita"]

        previsione = prevedi(
            storico,
            metodo,
            parametro,
        )

        reale = float(dati.iloc[posizione]["quantita"])

        risultati.append(
            {
                "settimana": dati.iloc[posizione]["settimana"],
                "Vendite reali": reale,
                "Previsione": previsione,
                "Errore": reale - previsione,
            }
        )

    tabella = pd.DataFrame(risultati)

    mae = float(tabella["Errore"].abs().mean())
    rmse = float(tabella["Errore"].pow(2).mean() ** 0.5)

    return tabella, mae, rmse


def descrivi_parametro(metodo, parametro):
    if metodo == "Media mobile":
        return f"Finestra: {int(parametro)} settimane"

    if metodo == "Smoothing esponenziale":
        return f"Alpha: {parametro:.1f}"

    return "Nessun parametro da selezionare"

def dividi_periodi(numero_settimane):
    """Tre parti uguali: storico iniziale, validazione, test."""
    settimane_test = numero_settimane // 3
    settimane_validazione = numero_settimane // 3
    settimane_iniziali = numero_settimane - settimane_validazione - settimane_test
    inizio_validazione = settimane_iniziali
    inizio_test = settimane_iniziali + settimane_validazione
    return inizio_validazione, inizio_test


def crea_candidati():
    """Metodi e parametri confrontati in validazione."""
    candidati = [
        ("Naïve", None),
        ("Regressione lineare", None),
        ("Stagionale moltiplicativo", None),
    ]
    candidati.extend(("Media mobile", finestra) for finestra in [2, 3, 4, 6, 8, 12])
    candidati.extend(("Smoothing esponenziale", alpha) for alpha in [0.1, 0.3, 0.5, 0.7, 0.9])
    return candidati

def mae_orizzonte(dati, inizio, fine, metodo, parametro, orizzonte=13):
    """MAE medio delle previsioni a piu settimane, tutte dentro il periodo."""
    quantita = dati["quantita"].astype(float)
    errori = []
    for posizione in range(inizio, fine - orizzonte + 1):
        previste = previsione_ricorsiva(
            quantita.iloc[:posizione], metodo, parametro, orizzonte
        )
        reali = quantita.iloc[posizione:posizione + orizzonte]
        errori.extend(abs(r - p) for r, p in zip(reali, previste))
    return sum(errori) / len(errori) if errori else float("nan")

def classifica_validazione(dati, candidati, inizio, fine, orizzonte=13):
    """MAE, RMSE e MAE a piu settimane di ogni candidato, ordinati."""
    righe = []
    for indice, (metodo, parametro) in enumerate(candidati):
        _, mae, rmse = valuta_periodo(dati, inizio, fine, metodo, parametro)
        righe.append({
            "id_candidato": indice,
            "Metodo": metodo,
            "Parametro": descrivi_parametro(metodo, parametro),
            "MAE": mae,
            "RMSE": rmse,
            f"MAE {orizzonte} sett.": mae_orizzonte(
                dati, inizio, fine, metodo, parametro, orizzonte
            ),
        })
    return (
        pd.DataFrame(righe)
        .sort_values([f"MAE {orizzonte} sett.", "MAE", "RMSE", "id_candidato"])
        .reset_index(drop=True)
    )

def seleziona_metodo(dati):
    """Selezione senza interfaccia: metodo, parametro e sigma degli errori."""
    dati = dati.sort_values("settimana").reset_index(drop=True)
    inizio_validazione, inizio_test = dividi_periodi(len(dati))
    candidati = crea_candidati()
    classifica = classifica_validazione(
        dati, candidati, inizio_validazione, inizio_test
    )
    migliore = classifica.iloc[0]
    metodo, parametro = candidati[int(migliore["id_candidato"])]
    return metodo, parametro, float(migliore["RMSE"])



def mostra_validazione_test(dati):
    st.divider()
    st.header("4. Selezione del modello e test finale")

    st.caption(
        "**A cosa serve:** sceglie in automatico il metodo più adatto al "
        "prodotto e ne misura l'accuratezza. **Come leggerla:** MAE e RMSE "
        "più bassi indicano previsioni migliori; un MAE relativo al naïve "
        "minore di 1 indica che il metodo batte la previsione più semplice."
    )

    dati = (
        dati.sort_values("settimana")
        .reset_index(drop=True)
    )

    numero_settimane = len(dati)

    if numero_settimane < 30:
        st.warning(
            "Servono almeno 30 settimane per dividere la serie "
            f"in storico, validazione e test; ne sono disponibili {numero_settimane}."
        )
        return None


    inizio_validazione, inizio_test = dividi_periodi(numero_settimane)
    fine_test = numero_settimane
    settimane_iniziali = inizio_validazione
    settimane_validazione = inizio_test - inizio_validazione
    settimane_test = fine_test - inizio_test

    st.write(
        f"Prime {settimane_iniziali} settimane: storico iniziale. "
        f"Successive {settimane_validazione}: validazione. "
        f"Ultime {settimane_test}: test finale."
    )

    st.caption(
        "In validazione e nel test produciamo previsioni a una settimana "
        "con storico crescente: da queste derivano MAE e RMSE. "
        "Per scegliere il metodo usiamo invece l'errore medio delle "
        "previsioni a 13 settimane (colonna «MAE 13 sett.»). "
        "Ogni valore reale viene usato soltanto per le previsioni "
        "delle settimane successive."
    )

    candidati = crea_candidati()
    classifica = classifica_validazione(
    dati, candidati, inizio_validazione, inizio_test
    )

    st.subheader("Risultati della validazione")

    st.caption(
        "La scelta si basa sull'errore medio a 13 settimane, perché le scorte "
        "dipendono da previsioni su più settimane. MAE e RMSE a una settimana "
        "restano mostrati per confronto."
    )
    
    st.dataframe(
        classifica.drop(columns="id_candidato").round(2),
        hide_index=True,
        width="stretch",
    )

    migliori = classifica.groupby("Metodo", sort=False).head(1)

    st.subheader("Accuratezza dei metodi in validazione")
    st.bar_chart(
        migliori.set_index("Metodo")[["MAE", "RMSE"]],
        stack=False,
    )
    st.caption(
        "Per ogni metodo è mostrata la configurazione migliore "
        "(finestra o alpha) trovata in validazione."
    )

    id_scelto = int(classifica.iloc[0]["id_candidato"])
    metodo_scelto, parametro_scelto = candidati[id_scelto]

    st.success(
        f"Scelta basata sulla validazione: {metodo_scelto}. "
        f"{descrivi_parametro(metodo_scelto, parametro_scelto)}."
    )

    tabella_test, mae_test, rmse_test = valuta_periodo(
        dati,
        inizio=inizio_test,
        fine=fine_test,
        metodo=metodo_scelto,
        parametro=parametro_scelto,
    )

    st.subheader("Test finale della scelta effettuata")

    colonna1, colonna2 = st.columns(2)

    colonna1.metric("MAE sul test", f"{mae_test:.2f}")
    colonna2.metric("RMSE sul test", f"{rmse_test:.2f}")

    colonne_numeriche = tabella_test.select_dtypes(include="number").columns
    arrotondamenti = {colonna: 2 for colonna in colonne_numeriche}

    st.dataframe(
        tabella_test.round(arrotondamenti),
        hide_index=True,
        width="stretch",
    )

    st.line_chart(
        tabella_test.set_index("settimana")[
            ["Vendite reali", "Previsione"]
        ]
    )

    if tabella_test["Previsione"].lt(0).any():
        st.warning(
            "Sono presenti previsioni negative non corrette. "
            "Sono mantenute nel calcolo degli errori, "
            "ma non rappresentano quantità vendibili."
        )

    st.caption(
        f"Sono {settimane_test} previsioni consecutive a una settimana, "
        f"non una previsione fatta una sola volta per tutte le "
        f"{settimane_test} settimane future. "
        "Ogni vendita reale diventa disponibile soltanto per le "
        "previsioni successive. Metodo e parametro scelti in "
        "validazione restano fissi."
    )

    
    st.subheader("Confronto informativo sul test")
    righe_confronto = []
    for id_candidato in migliori["id_candidato"]:
        metodo, parametro = candidati[int(id_candidato)]
        _, mae, rmse = valuta_periodo(dati, inizio_test, fine_test, metodo, parametro)
        righe_confronto.append({
            "Metodo": metodo,
            "Parametro": descrivi_parametro(metodo, parametro),
            "MAE test": mae,
            "RMSE test": rmse,
        })
    confronto_test = pd.DataFrame(righe_confronto)
    mae_naive = float(
        confronto_test.loc[confronto_test["Metodo"].eq("Naïve"), "MAE test"].iloc[0]
    )
    confronto_test["MAE relativo al naïve"] = (
        confronto_test["MAE test"] / mae_naive if mae_naive > 0 else float("nan")
    )
    st.dataframe(confronto_test.round(2), hide_index=True, width="stretch")
    st.caption(
        "Solo a scopo informativo: la scelta resta quella fatta in validazione. "
        "MAE relativo al naïve < 1 significa che il metodo batte la previsione "
        "più semplice; è confrontabile tra prodotti con volumi diversi."
    )

    st.subheader("Andamento storico e previsto")
    settimane_future = 13
    previste = valuta_periodo(
        dati, inizio_validazione, fine_test, metodo_scelto, parametro_scelto
    )[0]
    future = previsione_ricorsiva(
        dati["quantita"], metodo_scelto, parametro_scelto, settimane_future
    )
    date_future = pd.date_range(
        dati["settimana"].iloc[-1] + pd.Timedelta(weeks=1),
        periods=settimane_future,
        freq="7D",
    )
    grafico = pd.concat([
        dati.set_index("settimana")[["quantita"]].rename(
            columns={"quantita": "Domanda"}
        ),
        previste.set_index("settimana")[["Previsione"]].rename(
            columns={"Previsione": "Previsione a 1 settimana"}
        ),
        pd.DataFrame({"Previsione futura": future}, index=date_future),
    ], axis=1)
    st.line_chart(grafico)
    st.caption(
        f"Metodo: {metodo_scelto}. La previsione a 1 settimana copre "
        f"validazione e test; la previsione futura copre {settimane_future} "
        "settimane ed è ricorsiva (ogni valore previsto entra nello storico). "
        "Il metodo stagionale moltiplicativo usa il ciclo di 52 settimane; "
        "gli altri metodi non riconoscono la stagionalità e danno una "
        "previsione quasi piatta."
    )

    st.warning(
        "Non cambiare griglia o regole di selezione per migliorare "
        "i risultati del test: il test diventerebbe parte dello sviluppo. "
        "Le serie sono dati generati per il caso Bauli; "
        "i parametri di magazzino restano ipotesi di simulazione."
    )

    prodotto_report = str(dati["prodotto"].iloc[0])

    report_validazione = classifica.drop(
        columns="id_candidato"
    ).copy()

    report_validazione.insert(
        0,
        "prodotto",
        prodotto_report,
    )

    report_validazione["inizio_validazione"] = (
        dati.iloc[inizio_validazione]["settimana"]
    )

    report_validazione["fine_validazione"] = (
        dati.iloc[inizio_test - 1]["settimana"]
    )

    pulsante_csv(
        tabella=report_validazione,
        etichetta="Scarica classifica validazione CSV",
        nome_file=f"validazione_{prodotto_report}.csv",
        chiave="download_validazione",
    )

    report_test = tabella_test.copy()

    report_test.insert(
        0,
        "prodotto",
        prodotto_report,
    )

    report_test["metodo"] = metodo_scelto

    report_test["parametro"] = descrivi_parametro(
        metodo_scelto,
        parametro_scelto,
    )

    pulsante_csv(
        tabella=report_test,
        etichetta="Scarica previsioni del test finale CSV",
        nome_file=f"test_finale_{prodotto_report}.csv",
        chiave="download_test_finale",
    )

    report_metriche = pd.DataFrame(
        [
            {
                "prodotto": prodotto_report,
                "metodo": metodo_scelto,
                "parametro": descrivi_parametro(
                    metodo_scelto,
                    parametro_scelto,
                ),
                "inizio_test": dati.iloc[inizio_test]["settimana"],
                "fine_test": dati.iloc[fine_test - 1]["settimana"],
                "numero_previsioni": len(tabella_test),
                "MAE": mae_test,
                "RMSE": rmse_test,
            }
        ]
    )

    pulsante_csv(
        tabella=report_metriche,
        etichetta="Scarica metriche del test finale CSV",
        nome_file=f"metriche_test_{prodotto_report}.csv",
        chiave="download_metriche_test",
    )

        
    sigma_errori = float(classifica.iloc[0]["RMSE"])

    return metodo_scelto, parametro_scelto, sigma_errori