from pathlib import Path

import pandas as pd
import streamlit as st

from modelli import (
    descrivi_serie,
    previsione_smoothing,
    previsione_regressione,
    previsione_stagionale_moltiplicativa,
)

from valutazione import (
    mostra_validazione_test,
    prevedi,
)

from scorte import mostra_scorte

from esportazioni import pulsante_csv

from scenari import applica_scenario, scenario_attivo

from confronto import mostra_confronto_scenari

from dati import carica_vendite



def calcola_previsioni(valori, finestra, alpha):
    return {
        "Media mobile": float(valori.tail(finestra).mean()),
        "Naïve": float(valori.iloc[-1]),
        "Smoothing esponenziale": float(previsione_smoothing(valori, alpha)),
        "Regressione lineare": float(previsione_regressione(valori)),
    }


st.set_page_config(
    page_title="Previsione domanda e scorte",
    page_icon="📦",
    layout="wide",
)
st.title("Previsione della domanda e gestione scorte")
st.write(
    "Project work: previsione della domanda e simulazione delle scorte "
    "su quattro articoli del Gruppo Bauli."
)

st.info(
    "Le serie sono dati GENERATI (non reali) con lo script genera_dati_bauli.py. "
    "Rappresentano la domanda settimanale, in cartoni, che il magazzino centrale "
    "di Castel d'Azzano riceve dai centri distributivi della GDO. "
    "Gli andamenti (stazionario, trend, stagionalità natalizia e pasquale) "
    "sono ipotesi coerenti con il tipo di prodotto. "
    "Anche i parametri di magazzino sono ipotesi di simulazione."
)

percorso_csv = (
    Path(__file__).resolve().parent
    / "data"
    / "processed"
    / "vendite_bauli.csv"
)

try:
    vendite = carica_vendite(percorso_csv)
except (OSError, ValueError, OverflowError) as errore:
    st.error(f"Impossibile caricare le vendite: {errore}")
    st.stop()

st.caption(
    f"Periodo analizzato: {vendite['settimana'].min():%d/%m/%Y}–"
    f"{vendite['settimana'].max():%d/%m/%Y}, "
    f"per {vendite['settimana'].nunique()} settimane."
)

st.sidebar.header("Prodotto e parametri")
prodotto = st.sidebar.selectbox(
    "Seleziona un prodotto", sorted(vendite["prodotto"].unique())
)
dati = vendite.loc[vendite["prodotto"] == prodotto].copy()
dati = dati.sort_values("settimana").reset_index(drop=True)

if len(dati) < 2:
    st.warning("Servono almeno due settimane per calcolare tutti i metodi.")
    st.stop()

intervalli = dati["settimana"].diff().dropna()
if not intervalli.eq(pd.Timedelta(weeks=1)).all():
    st.error(
        "Per questo prodotto le date non sono tutte distanziate di sette giorni. "
        "Correggi il CSV: i modelli richiedono una riga per settimana consecutiva. "
        "Non inserire automaticamente zero per settimane di cui non conosci le vendite."
    )
    st.stop()

finestra = st.sidebar.number_input(
    "Settimane per la media mobile",
    min_value=1,
    max_value=len(dati),
    value=min(3, len(dati)),
    step=1,
)
alpha = st.sidebar.slider(
    "Alpha dello smoothing esponenziale", 0.0, 1.0, 0.3, 0.1
)
st.sidebar.caption(
    "La finestra riguarda solo la media mobile. Alpha riguarda solo lo smoothing. "
    "Smoothing e regressione usano tutto lo storico disponibile."
)

st.sidebar.header("Scenario della domanda")
variabilita = st.sidebar.slider(
    "Moltiplicatore della variabilità", 0.0, 2.0, 1.0, 0.1,
    help="1 = variabilità originale, 0 = solo andamento regolare, 2 = rumore doppio.",
)
crescita_annua = st.sidebar.slider(
    "Trend aggiuntivo (% all'anno)", -30, 30, 0, 5,
) / 100
ampiezza = st.sidebar.slider(
    "Intensità stagionale (± %)", 0, 50, 0, 5,
) / 100
periodo = st.sidebar.selectbox(
    "Periodo della stagionalità", [52, 4],
    format_func=lambda p: f"{p} settimane",
)
settimana_picco = st.sidebar.slider(
    "Settimana del picco stagionale", 1, periodo, 1,
)

dati_base = dati.copy()
dati = applica_scenario(
    dati_base,
    variabilita=variabilita,
    crescita_annua=crescita_annua,
    ampiezza=ampiezza,
    periodo=periodo,
    settimana_picco=settimana_picco,
)
in_scenario = scenario_attivo(variabilita, crescita_annua, ampiezza)

st.header(f"1. Storico vendite: {prodotto}")


if in_scenario:
    st.warning(
        "Scenario attivo: le sezioni 1–5 usano una serie SIMULATA, "
        "ottenuta trasformando la serie base con i parametri della barra laterale. "
        "Il file CSV originale non viene modificato."
    )

c1, c2, c3 = st.columns(3)

c1.metric(
    "Cartoni totali",
    f"{dati['quantita'].sum():g}",
)

c2.metric(
    "Media settimanale (cartoni)",
    f"{dati['quantita'].mean():.2f}",
)

c3.metric(
    "Settimane disponibili",
    len(dati),
)


descrizione = descrivi_serie(dati["quantita"])
c4, c5, c6 = st.columns(3)
c4.metric("Coefficiente di variazione", f"{descrizione['CV']:.2f}")
c5.metric(
    "Pendenza (cartoni/settimana)",
    f"{descrizione['Pendenza (cartoni/sett.)']:.2f}",
)
c6.metric("Settimane a zero", descrizione["Settimane a zero"])

st.dataframe(
    dati,
    hide_index=True,
    width="stretch",
)

confronto_serie = pd.DataFrame({
    "settimana": dati["settimana"],
    "Serie base": dati_base["quantita"],
    "Scenario": dati["quantita"],
}).set_index("settimana")

if in_scenario:
    st.line_chart(confronto_serie)
else:
    st.line_chart(confronto_serie[["Serie base"]])


with st.expander("Caratteristiche delle quattro serie base"):
    righe_descrizione = []
    for nome, gruppo in vendite.groupby("prodotto"):
        righe_descrizione.append({"Prodotto": nome, **descrivi_serie(gruppo["quantita"])})
    st.dataframe(
        pd.DataFrame(righe_descrizione).round(2),
        hide_index=True,
        width="stretch",
    )
    st.caption(
        "CV = deviazione standard / media (variabilità relativa). "
        "Pendenza = coefficiente della retta di regressione. "
        "Molte settimane a zero indicano una domanda stagionale o intermittente."
    )    

st.divider()
st.header("2. Previsioni per la prossima settimana")
prossima_settimana = dati["settimana"].iloc[-1] + pd.Timedelta(weeks=1)
st.write(f"Settimana prevista: {prossima_settimana:%d/%m/%Y}")
previsioni = calcola_previsioni(dati["quantita"], finestra, alpha)
tabella_future = pd.DataFrame(
    [{"Metodo": nome, "Previsione": valore} for nome, valore in previsioni.items()]
)
st.dataframe(tabella_future.round(2), hide_index=True, width="stretch")

report_previsioni = tabella_future.copy()

report_previsioni.insert(
    0,
    "prodotto",
    prodotto,
)

report_previsioni.insert(
    1,
    "settimana_prevista",
    prossima_settimana,
)

report_previsioni["finestra_media_mobile"] = finestra
report_previsioni["alpha_smoothing"] = alpha

pulsante_csv(
    tabella=report_previsioni,
    etichetta="Scarica previsioni future CSV",
    nome_file=f"previsioni_{prodotto}.csv",
    chiave="download_previsioni",
)

st.caption(
    "Le previsioni sono stime non arrotondate a cartoni interi. "
    "Lo smoothing inizializza il livello con la prima vendita disponibile."
)
if any(valore < 0 for valore in previsioni.values()):
    st.warning(
        "Un modello produce una previsione negativa. Il valore è mostrato senza "
        "correzioni per trasparenza, ma non è una quantità vendibile o ordinabile."
    )

st.divider()
st.header("3. Protocollo di valutazione")

st.info(
    f"Le {len(dati)} settimane sono suddivise in tre parti uguali: "
    "storico iniziale, validazione e test finale. "
    "Con 156 settimane ogni parte copre un anno intero, "
    "quindi contiene sia il periodo di Natale sia quello di Pasqua. "
    "La scelta automatica usa soltanto la validazione. "
    "I parametri nella barra laterale servono alle "
    "previsioni esplorative della sezione 2."
)

scelta = mostra_validazione_test(dati)

if scelta is not None:
    metodo_scelto, parametro_scelto, sigma_errori = scelta

    previsione_operativa = prevedi(
        dati["quantita"],
        metodo_scelto,
        parametro_scelto,
    )

    mostra_scorte(
        prodotto=prodotto,
        metodo=metodo_scelto,
        previsione=previsione_operativa,
        dati=dati,
        sigma_errori=sigma_errori,
    )


mostra_confronto_scenari(
    dati_base,
    prodotto,
    scenario_barra={
        "variabilita": variabilita,
        "crescita_annua": crescita_annua,
        "ampiezza": ampiezza,
        "periodo": periodo,
        "settimana_picco": settimana_picco,
    } if in_scenario else None,
)