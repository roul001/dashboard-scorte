import math

from statistics import NormalDist

import streamlit as st

import pandas as pd

from esportazioni import pulsante_csv


def calcola_ordine(
    domanda_settimanale,
    giacenza,
    in_arrivo,
    arretrati,
    lead_time,
    sicurezza,
    anticipata=0,
):
    revisione = 1

    periodo_copertura = lead_time + revisione
    domanda_copertura = domanda_settimanale * periodo_copertura

    posizione = giacenza + in_arrivo - arretrati
    obiettivo = domanda_copertura + sicurezza + anticipata

    ordine = max(0, math.ceil(obiettivo - posizione))

    return {
        "periodo_copertura": periodo_copertura,
        "domanda_copertura": domanda_copertura,
        "posizione": posizione,
        "obiettivo": obiettivo,
        "ordine": ordine,
    }

def calcola_giacenza_iniziale(previsione, settimane_copertura):
    """Giacenza di partenza = settimane di copertura x domanda prevista (per eccesso)."""
    if settimane_copertura < 0:
        raise ValueError("Le settimane di copertura non possono essere negative.")
    return math.ceil(max(0.0, previsione) * settimane_copertura)



def calcola_scorta_sicurezza(sigma_errori, livello_servizio, lead_time, revisione=1):
    """Scorta di sicurezza = z * sigma_errori * radice(lead_time + revisione)."""
    z = NormalDist().inv_cdf(livello_servizio)
    return z * sigma_errori * math.sqrt(lead_time + revisione)


def profilo_stagionale(dati):
    """Domanda media per settimana dell'anno (1-53) calcolata sullo storico."""
    settimana_anno = dati["settimana"].dt.isocalendar().week.astype(int)
    return dati.groupby(settimana_anno)["quantita"].mean()


def calcola_scorta_anticipata(dati, orizzonte, capacita):
    """Somma, sulle prossime settimane, della domanda stagionale oltre la capacita."""
    profilo = profilo_stagionale(dati)
    media = float(dati["quantita"].mean())

    ultima = dati["settimana"].iloc[-1]
    future = pd.date_range(
        ultima + pd.Timedelta(weeks=1), periods=orizzonte, freq="7D"
    )

    righe = []
    for data in future:
        settimana_anno = int(data.isocalendar().week)
        domanda = float(profilo.get(settimana_anno, media))
        righe.append({
            "settimana": data,
            "Domanda stagionale attesa": domanda,
            "Eccesso sulla capacità": max(0.0, domanda - capacita),
        })

    tabella = pd.DataFrame(righe)
    return float(tabella["Eccesso sulla capacità"].sum()), tabella

def componenti_scorte(previsione, sigma_errori, dati, lead_time=1,
                      livello_servizio=0.95, orizzonte=13,
                      capacita_percentuale=150, revisione=1):
    """Le quattro componenti delle scorte, senza interfaccia grafica."""
    capacita = float(dati["quantita"].mean()) * capacita_percentuale / 100
    anticipata, _ = calcola_scorta_anticipata(dati, orizzonte, capacita)
    return {
        "Ciclica": previsione * revisione / 2,
        "Sicurezza": calcola_scorta_sicurezza(
            sigma_errori, livello_servizio, lead_time, revisione
        ),
        "Anticipata": anticipata,
        "Pipeline": previsione * lead_time,
    }



def mostra_scorte(prodotto, metodo, previsione, dati, sigma_errori):
    st.divider()
    st.header("5. Pianificazione delle scorte")

    st.caption(
        "**A cosa serve:** usa la previsione del metodo scelto per calcolare "
        "le quattro scorte e i cartoni da ordinare. **Come leggerla:** modifica "
        "giacenza, lead time, livello di servizio e capacità e osserva come "
        "cambiano il livello obiettivo e l'ordine suggerito."
    )

    st.write(f"Prodotto: {prodotto}")
    st.write(f"Metodo scelto nella validazione: {metodo}")

    st.metric(
        "Domanda prevista per la prossima settimana",
        f"{previsione:.2f} cartoni",
    )

    if not math.isfinite(previsione) or previsione < 0:
        st.error(
            "La previsione non è utilizzabile per il riordino. "
            "Serve una stima finita e non negativa."
        )
        return

    st.caption(
        "Scenario dimostrativo con revisione settimanale. "
        "La domanda prevista viene mantenuta costante per tutto "
        "il periodo di copertura."
    )

    colonna1, colonna2 = st.columns(2)

    with colonna1:
        criterio_giacenza = st.radio(
            "Criterio per la giacenza iniziale",
            ["Settimane di copertura", "Manuale"],
            key=f"criterio_giacenza_{prodotto}",
        )
        if criterio_giacenza == "Manuale":
            giacenza = st.number_input(
                "Giacenza fisica attuale",
                min_value=0,
                value=math.ceil(previsione),
                step=1,
                key=f"giacenza_{prodotto}",
            )
            settimane_copertura = None
        else:
            settimane_copertura = st.slider(
                "Copertura della giacenza (settimane di domanda prevista)",
                0.0, 4.0, 1.0, 0.5,
                key=f"copertura_{prodotto}",
            )
            giacenza = calcola_giacenza_iniziale(previsione, settimane_copertura)
            st.caption(
                f"Giacenza = {settimane_copertura:g} × {previsione:.2f} "
                f"= {giacenza} cartoni (arrotondata per eccesso)."
            )

        in_arrivo = st.number_input(
            "Cartoni già ordinati e in arrivo",
            min_value=0,
            value=0,
            step=1,
            key=f"arrivi_{prodotto}",
        )

        arretrati = st.number_input(
            "Ordini clienti arretrati da soddisfare",
            min_value=0,
            value=0,
            step=1,
            key=f"arretrati_{prodotto}",
        )

    with colonna2:
        lead_time = st.number_input(
            "Tempo di consegna in settimane",
            min_value=1,
            value=1,
            step=1,
            key=f"lead_time_{prodotto}",
        )

        criterio_sicurezza = st.radio(
            "Criterio per la scorta di sicurezza",
            ["Calcolata dal livello di servizio", "Manuale"],
            key=f"criterio_ss_{prodotto}",
        )
        if criterio_sicurezza == "Manuale":
            sicurezza = float(st.number_input(
                "Scorta di sicurezza in cartoni",
                min_value=0,
                value=10,
                step=1,
                key=f"sicurezza_{prodotto}",
            ))
            livello_servizio = None
        else:
            livello_servizio = st.select_slider(
                "Livello di servizio",
                options=[0.90, 0.95, 0.98, 0.99],
                value=0.95,
                format_func=lambda x: f"{x:.0%}",
                key=f"servizio_{prodotto}",
            )
            sicurezza = calcola_scorta_sicurezza(
                sigma_errori, livello_servizio, lead_time
            )
            st.caption(
                f"SS = z · σ · √(L + R) = "
                f"{NormalDist().inv_cdf(livello_servizio):.2f} · "
                f"{sigma_errori:.2f} · √({lead_time} + 1) = {sicurezza:.2f}. "
                "σ è l'RMSE del metodo scelto in validazione."
            )

        orizzonte = st.slider(
            "Orizzonte per la scorta anticipata (settimane)",
            4, 26, 13,
            key=f"orizzonte_{prodotto}",
        )
        capacita_percentuale = st.slider(
            "Capacità produttiva settimanale (% della domanda media)",
            100, 300, 150, 10,
            key=f"capacita_{prodotto}",
        )
        capacita = float(dati["quantita"].mean()) * capacita_percentuale / 100
        anticipata, tabella_anticipata = calcola_scorta_anticipata(
            dati, orizzonte, capacita
        )
        st.caption(
            f"Capacità: {capacita:.1f} cartoni/settimana. "
            "Anticipata = somma, sulle prossime settimane, della domanda "
            "stagionale attesa che supera la capacità."
        )


        st.write("Intervallo tra revisioni: 1 settimana")

    risultato = calcola_ordine(
        domanda_settimanale=previsione,
        giacenza=giacenza,
        in_arrivo=in_arrivo,
        arretrati=arretrati,
        lead_time=lead_time,
        sicurezza=sicurezza,
        anticipata=anticipata,
    )

    st.subheader("Risultato del calcolo")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Posizione di magazzino",
        risultato["posizione"],
    )

    c2.metric(
        "Livello obiettivo",
        f"{risultato['obiettivo']:.2f}",
    )

    c3.metric(
        "Cartoni da ordinare",
        risultato["ordine"],
    )

    st.write(
        f"Periodo di copertura: "
        f"{risultato['periodo_copertura']} settimane."
    )

    st.write(
        f"Domanda prevista nel periodo: "
        f"{risultato['domanda_copertura']:.2f} cartoni."
    )

    st.warning(
        "Questo è un suggerimento dimostrativo, non un ordine inviato. "
        "La scorta di sicurezza calcolata assume errori di previsione "
        "con distribuzione normale. Il calcolo assume tempi di consegna "
        "certi e ordini in arrivo utilizzabili nei tempi necessari; "
        "non simula le date di arrivo né eventuali esaurimenti intermedi."
    )

    st.caption(
        "I valori inseriti servono alla simulazione nella sessione: "
        "non vengono salvati in un archivio di magazzino."
    )
    st.subheader("Componenti delle scorte nello scenario")

    revisione = 1

    ciclica_media = previsione * revisione / 2
    pipeline_media = previsione * lead_time

    componenti = pd.DataFrame(
        [
            {
                "Componente": "Ciclica media",
                "Cartoni": ciclica_media,
                "Criterio": "Previsione × revisione / 2",
            },
            {
                "Componente": "Sicurezza",
                "Cartoni": float(sicurezza),
                "Criterio": "z · σ errori · √(lead time + revisione)",
            },
            {
                "Componente": "Anticipata",
                "Cartoni": float(anticipata),
                "Criterio": "Σ max(0, domanda stagionale − capacità)",
            },
            {
                "Componente": "Pipeline media attesa",
                "Cartoni": pipeline_media,
                "Criterio": "Previsione × lead time",
            },
        ]
    )

    st.dataframe(
        componenti.round(2),
        hide_index=True,
        width="stretch",
    )

    st.bar_chart(
        componenti.set_index("Componente")[["Cartoni"]]
    )

    st.caption(
        "Le componenti sono stime e riserve di pianificazione: "
        "non sono una scomposizione della giacenza fisica attuale. "
        "La ciclica media assume consumi uniformi e reintegri regolari. "
        "La pipeline media attesa non coincide necessariamente con "
        "gli ordini attualmente in arrivo. "
        "Non viene sommata di nuovo al livello obiettivo."
    )
    
    st.subheader("Calcolo della scorta anticipata")
    st.line_chart(
        tabella_anticipata.set_index("settimana")[
            ["Domanda stagionale attesa"]
        ].assign(**{"Capacità": capacita})
    )
    st.caption(
        "La domanda stagionale attesa è la media, sugli anni disponibili, "
        "della stessa settimana dell'anno. La scorta anticipata va accumulata "
        "gradualmente prima del picco, quando la domanda è sotto la capacità."
    )


    st.write(
        f"Ordini attualmente in arrivo nello scenario: "
        f"{in_arrivo} cartoni."
    )

    report_ordine = pd.DataFrame(
        [
            {
                "prodotto": prodotto,
                "metodo": metodo,
                "domanda_settimanale_prevista": previsione,
                "criterio_giacenza": criterio_giacenza,
                "settimane_copertura_giacenza": settimane_copertura,
                "giacenza": giacenza,
                "ordini_in_arrivo": in_arrivo,
                "arretrati": arretrati,
                "lead_time_settimane": lead_time,
                "revisione_settimane": 1,
                "livello_servizio": livello_servizio,
                "sigma_errori": sigma_errori,
                "capacita_settimanale": capacita,
                "orizzonte_anticipata": orizzonte,
                "scorta_sicurezza": sicurezza,
                "scorta_anticipata": anticipata,
                "scorta_ciclica_media": ciclica_media,
                "pipeline_media_attesa": pipeline_media,
                "copertura_settimane": risultato[
                    "periodo_copertura"
                ],
                "domanda_copertura": risultato[
                    "domanda_copertura"
                ],
                "posizione_magazzino": risultato[
                    "posizione"
                ],
                "livello_obiettivo": risultato[
                    "obiettivo"
                ],
                "ordine_suggerito": risultato["ordine"],
                "ipotesi_domanda": (
                    "Costante nel periodo di copertura"
                ),
                "tipo_report": "Simulazione di riordino",
            }
        ]
    )

    pulsante_csv(
        tabella=report_ordine,
        etichetta="Scarica proposta di riordino CSV",
        nome_file=f"riordino_{prodotto}.csv",
        chiave="download_riordino",
    )