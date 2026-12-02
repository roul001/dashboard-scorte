import streamlit as st


def pulsante_csv(tabella, etichetta, nome_file, chiave):
    contenuto = tabella.to_csv(
        index=False,
        sep=";",
        decimal=",",
        date_format="%Y-%m-%d",
    ).encode("utf-8-sig")

    st.download_button(
        label=etichetta,
        data=contenuto,
        file_name=nome_file,
        mime="text/csv",
        key=chiave,
    )