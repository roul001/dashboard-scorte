"""Sezione 6: confronto delle scorte tra scenari diversi."""
import pandas as pd
import streamlit as st

from esportazioni import pulsante_csv
from scenari import applica_scenario
from scorte import componenti_scorte
from valutazione import descrivi_parametro, prevedi, seleziona_metodo

# Ogni scenario: parametri della domanda (per applica_scenario) e lead time.
SCENARI_PREDEFINITI = {
    "Base": {"domanda": {}, "lead_time": 1},
    "Alta variabilità (×2)": {"domanda": {"variabilita": 2.0}, "lead_time": 1},
    "Trend +30%/anno": {"domanda": {"crescita_annua": 0.30}, "lead_time": 1},
    "Stagionalità forte (±80%, picco a febbraio)": {
        "domanda": {"ampiezza": 0.80, "periodo": 52, "settimana_picco": 8},
        "lead_time": 1,
    },
    "Lead time lungo (3 settimane)": {"domanda": {}, "lead_time": 3},
}


@st.cache_data
def calcola_scenario(dati_base, parametri_domanda, lead_time):
    """Applica lo scenario e ripete selezione del metodo, previsione e scorte."""
    dati = applica_scenario(dati_base, **parametri_domanda)
    metodo, parametro, sigma = seleziona_metodo(dati)
    previsione = max(0.0, prevedi(dati["quantita"], metodo, parametro))
    componenti = componenti_scorte(previsione, sigma, dati, lead_time=lead_time)
    return {
        "Metodo": metodo if parametro is None
        else f"{metodo} ({descrivi_parametro(metodo, parametro)})",
        "Previsione": previsione,
        "Sigma errori": sigma,
        "Lead time": lead_time,
        **componenti,
        "Totale": sum(componenti.values()),
    }


def mostra_confronto_scenari(dati_base, prodotto, scenario_barra=None):
    st.divider()
    st.header("6. Confronto tra scenari")

    st.caption(
        "**A cosa serve:** confronta la composizione delle scorte in scenari "
        "diversi dello stesso prodotto. **Come leggerla:** più variabilità fa "
        "crescere la sicurezza, un lead time più lungo la pipeline, una "
        "stagionalità forte l'anticipata."
    )
    st.write(
        "Per ogni scenario la dashboard trasforma la serie base, ripete la "
        "selezione del metodo in validazione e ricalcola le quattro componenti "
        "delle scorte con regole fisse: livello di servizio 95%, revisione "
        "settimanale, capacità 150% della media, orizzonte di 13 settimane."
    )

    scenari = dict(SCENARI_PREDEFINITI)
    if scenario_barra is not None:
        scenari["Scenario della barra laterale"] = {
            "domanda": scenario_barra, "lead_time": 1,
        }

    righe = []
    for nome, impostazioni in scenari.items():
        risultato = calcola_scenario(
            dati_base, impostazioni["domanda"], impostazioni["lead_time"]
        )
        righe.append({"Scenario": nome, **risultato})
    tabella = pd.DataFrame(righe)

    st.subheader("Composizione delle scorte per scenario")
    st.bar_chart(
        tabella.set_index("Scenario")[["Ciclica", "Sicurezza", "Anticipata", "Pipeline"]],
        horizontal=True,
    )
    st.dataframe(tabella.round(2), hide_index=True, width="stretch")
    st.caption(
        "Le barre sono impilate: la lunghezza totale è la somma delle quattro "
        "componenti. Gli scenari sono dati simulati derivati dalla serie base."
    )

    report = tabella.copy()
    report.insert(0, "prodotto", prodotto)
    pulsante_csv(
        tabella=report,
        etichetta="Scarica confronto scenari CSV",
        nome_file=f"confronto_scenari_{prodotto}.csv",
        chiave="download_confronto_scenari",
    )