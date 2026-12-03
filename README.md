# Dashboard previsione della domanda e scorte – Caso Gruppo Bauli

Project work PW 24 – CdS Informatica per le Aziende Digitali (L-31).
Mini-dashboard Python/Streamlit che confronta metodi previsionali su quattro
articoli del Gruppo Bauli e stima le scorte cicliche, di sicurezza, anticipate
e pipeline in diversi scenari di domanda e lead time.

> I dati sono **generati** (non reali) con `genera_dati_bauli.py`, con seed
> fisso per la riproducibilità. Anche i parametri di magazzino sono ipotesi
> di simulazione.

## Articoli e andamenti

| Codice | Articolo | Andamento |
| --- | --- | --- |
| P1_Buondi | Buondì | Stazionario |
| P2_Senza_glutine | Croissant senza glutine | Trend crescente |
| P3_Pandoro | Pandoro | Stagionale, picco a dicembre |
| P4_Colomba | Colomba | Stagionale, picco mobile prima di Pasqua |

156 settimane (gennaio 2023 – dicembre 2025), domanda in cartoni.

## Funzionalità

- Storico della domanda e indicatori (coefficiente di variazione, pendenza, settimane a zero).
- Cinque metodi: naïve, media mobile, smoothing esponenziale, regressione lineare, stagionale moltiplicativo.
- Divisione in storico, validazione e test; scelta del metodo sull'errore medio a 13 settimane, verifica con MAE e RMSE.
- Scorte: ciclica, sicurezza (livello di servizio), anticipata (capacità produttiva), pipeline (lead time) e proposta di riordino.
- Scenari modificabili: variabilità, trend, stagionalità e lead time, con confronto della composizione delle scorte.
- Esportazione dei risultati in CSV.

## Struttura

app.py Dashboard Streamlit
dati.py Caricamento e controllo del CSV
modelli.py Metodi previsionali e indicatori della serie
valutazione.py Validazione, test e scelta del metodo
scorte.py Calcolo delle scorte e del riordino
scenari.py Trasformazioni di scenario della domanda
confronto.py Confronto delle scorte tra scenari
esportazioni.py Pulsanti di download CSV
genera_dati_bauli.py Generazione delle serie storiche
data/processed/ vendite_bauli.csv
tests/ Test unitari (68)


## Installazione

Richiede Python 3.11 o superiore (testato con Python 3.11.9). Da terminale, nella cartella del progetto:
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

Su macOS/Linux l'attivazione è `source .venv/bin/activate`.

## Uso

Avvio della dashboard:
streamlit run app.py
Rigenerazione dei dati (facoltativa, il CSV è già incluso):
python genera_dati_bauli.py

Esecuzione dei test:
python -m unittest discover -s tests -t . -v

## Autore

Raoul Pennetti – 0312301230