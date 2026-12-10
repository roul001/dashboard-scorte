from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from modelli import descrivi_serie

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
        "Media mobile": prevedi(valori, "Media mobile", finestra),
        "Naïve": prevedi(valori, "Naïve", None),
        "Smoothing esponenziale": prevedi(valori, "Smoothing esponenziale", alpha),
        "Regressione lineare": prevedi(valori, "Regressione lineare", None),
        "Stagionale moltiplicativo": prevedi(valori, "Stagionale moltiplicativo", None),
    }


st.set_page_config(
    page_title="Previsione domanda e scorte",
    page_icon="📦",
    layout="wide",
)

components.html(
    """
    <script>
      const d = window.parent.document;
      d.documentElement.setAttribute("lang", "it");
      d.documentElement.setAttribute("translate", "no");
      if (!d.querySelector('meta[name="google"]')) {
        const m = d.createElement("meta");
        m.name = "google";
        m.content = "notranslate";
        d.head.appendChild(m);
      }
    </script>
    """,
    height=0,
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

with st.expander("Come usare questa dashboard", expanded=False):
    st.markdown(
        """
**A cosa serve.** La dashboard prevede la domanda settimanale di quattro
articoli Bauli e calcola le scorte necessarie (ciclica, di sicurezza,
anticipata e pipeline) e la quantità da ordinare.

**Come muoversi**
1. Nella **barra laterale** scegli il prodotto. I cursori di *Scenario
   della domanda* simulano più variabilità, un trend o una stagionalità:
   i dati originali non cambiano.
2. **Sezione 1:** dati storici e loro caratteristiche (variabilità, trend,
   settimane a zero).
3. **Sezione 2:** previsione della prossima settimana con tutti i metodi,
   per confrontarli. Finestra e alpha della barra laterale valgono solo qui.
4. **Sezioni 3–4:** la dashboard sceglie da sola il metodo migliore
   sull'anno di validazione e lo verifica sull'anno di test.
5. **Sezione 5:** scorte e ordine suggerito con il metodo scelto. Puoi
   cambiare giacenza, lead time, livello di servizio e capacità.
6. **Sezione 6:** composizione delle scorte in cinque scenari predefiniti
   (più quello della barra laterale, se attivo).

**I metodi previsionali**
- *Naïve* (ultima vendita): metodo di riferimento per giudicare gli altri.
- *Media mobile*: adatta a una domanda stabile.
- *Smoothing esponenziale*: media che pesa di più le settimane recenti.
- *Regressione lineare*: adatta a una domanda con trend.
- *Stagionale moltiplicativo*: adatto a prodotti con picchi stagionali.

**Prova consigliata:** scegli P1_Buondi, guarda le sezioni 5 e 6, poi porta
la variabilità a 2 e osserva come crescono le scorte di sicurezza.
Ripeti con P4_Colomba per vedere la scorta anticipata prima di Pasqua.
"""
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
    "Seleziona un prodotto",
    sorted(vendite["prodotto"].unique()),
    help="Tutte le sezioni si aggiornano sul prodotto scelto.",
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
    help="Numero di settimane recenti di cui si fa la media. Vale solo per la "
         "sezione 2: la sezione 4 prova da sola le finestre 2, 3, 4, 6, 8 e 12.",
)
alpha = st.sidebar.slider(
    "Alpha dello smoothing esponenziale", 0.0, 1.0, 0.3, 0.1,
    help="Peso dell'ultima vendita: vicino a 1 la previsione segue subito i "
         "cambiamenti, vicino a 0 è più stabile. Vale solo per la sezione 2.",
)
st.sidebar.caption(
    "La finestra riguarda solo la media mobile. Alpha riguarda solo lo smoothing. "
    "Smoothing e regressione usano tutto lo storico disponibile."
)

st.sidebar.header("Scenario della domanda")
variabilita = st.sidebar.slider(
    "Moltiplicatore della variabilità", 0.0, 2.0, 1.0, 0.1,
    help="1 = variabilità originale, 0 = solo andamento regolare, 2 = rumore doppio. "
         "Più variabilità fa crescere la scorta di sicurezza.",
)
crescita_annua = st.sidebar.slider(
    "Trend aggiuntivo (% all'anno)", -30, 30, 0, 5,
    help="Fa crescere (valori positivi) o calare (valori negativi) la domanda "
         "nel tempo. 0 = nessun trend aggiuntivo.",
) / 100
ampiezza = st.sidebar.slider(
    "Intensità stagionale (± %)", 0, 50, 0, 5,
    help="Aggiunge un'onda stagionale: con 30 la domanda sale fino a +30% nel "
         "picco e scende fino a −30% nel minimo. 0 = nessuna stagionalità aggiuntiva.",
) / 100
periodo = st.sidebar.selectbox(
    "Periodo della stagionalità", [52, 4],
    format_func=lambda p: f"{p} settimane",
    help="Durata di un ciclo: 52 settimane = stagionalità annuale, "
         "4 settimane = ciclo mensile.",
)
settimana_picco = st.sidebar.slider(
    "Settimana del picco stagionale", 1, periodo, 1,
    help="Settimana del ciclo in cui la domanda è più alta "
         "(con 52 settimane: 1 = inizio gennaio, 51 = dicembre).",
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
st.caption(
    "**A cosa serve:** mostra la domanda settimanale osservata del prodotto. "
    "**Come leggerla:** il CV indica quanto è irregolare la domanda, la "
    "pendenza se cresce o cala, le settimane a zero se il prodotto è stagionale."
)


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
st.caption(
    "**A cosa serve:** confronta la previsione della prossima settimana con "
    "tutti i metodi. **Come leggerla:** è un confronto esplorativo, perché la "
    "scelta del metodo avviene nella sezione 4. Finestra e alpha della barra "
    "laterale valgono solo qui."
)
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

st.caption(
    "**A cosa serve:** spiega come vengono giudicati i metodi. "
    "**Come leggerla:** il primo anno è la base di partenza, il secondo serve "
    "a scegliere il metodo, il terzo a verificarlo su dati mai usati."
)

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