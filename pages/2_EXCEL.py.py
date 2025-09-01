#!/usr/bin/env python
# coding: utf-8

# In[ ]:


import io
from typing import Optional, List

import numpy as np
import pandas as pd
import streamlit as st

# ------------------------------
# Page config
# ------------------------------
st.set_page_config(
    page_title="Watchlist Enrichment (Zax)",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Watchlist Enrichment — Zax Screener → Ratios automatiques")
st.caption(
    "Upload ton export Zax (CSV ou Excel). L'app : 1️⃣ remet les colonnes dans l'ordre standard, 2️⃣ filtre uniquement NYSE et NSDQ, 3️⃣ calcule eg1, eg2, pe1, pe2, peg1, peg2 avec la même logique que dans Excel."
)

# ------------------------------
# Sidebar — Upload & Options
# ------------------------------
with st.sidebar:
    st.header("⚙️ Import")
    file = st.file_uploader("Fichier CSV ou Excel (XLSX)", type=["csv", "xlsx"])  

    filetype = None
    if file is not None:
        filetype = file.name.split(".")[-1].lower()

    if filetype == "csv":
        sep = st.selectbox("Séparateur", options=[",", ";", "\t", "|"], index=0)
        decimal = st.selectbox("Décimales", options=[".", ","], index=0)
        encoding = st.selectbox("Encodage", options=["utf-8", "latin-1", "cp1252"], index=0)
        sheet_name = None
    elif filetype == "xlsx":
        sep = ","
        decimal = st.selectbox("Décimales (à l'import)", options=[".", ","], index=0)
        encoding = None
        sheet_name = st.text_input("Nom de feuille (optionnel)")
    else:
        sep = ","; decimal = "."; encoding = "utf-8"; sheet_name = None

    st.divider()
    st.header("🧮 Paramètres des calculs")
    precision_num = st.number_input("Arrondi (nombres)", min_value=0, max_value=8, value=2, step=1)

    st.divider()
    st.header("🧰 Nettoyage")
    drop_inf = st.checkbox("Remplacer divisions impossibles (±∞) par NaN", value=True)
    clip_peg = st.checkbox("Clipper PEG à [-100, 100]", value=False)

# ------------------------------
# Load data
# ------------------------------
@st.cache_data(show_spinner=False)
def load_dataframe(_file, _filetype, _sep, _decimal, _encoding, _sheet) -> pd.DataFrame:
    if _filetype == "csv":
        return pd.read_csv(_file, sep=_sep, decimal=_decimal, encoding=_encoding)
    elif _filetype == "xlsx":
        return pd.read_excel(_file, sheet_name=_sheet if _sheet else 0, engine="openpyxl")
    else:
        raise ValueError("Type de fichier non supporté")

if file is None:
    st.info("⬅️ Upload ton fichier (CSV/XLSX).")
    st.stop()

try:
    df = load_dataframe(file, filetype, sep, decimal, encoding, sheet_name)
except Exception as e:
    st.error(f"Erreur de lecture : {e}")
    st.stop()

if df.empty:
    st.warning("Le fichier est vide.")
    st.stop()

# ------------------------------
# Reformat columns + Filter Exchanges
# ------------------------------
expected_order = [
    "Company Name", "Ticker", "Exchange", "Sector", "Industry",
    "Market Cap (mil)", "Month of Fiscal Yr End", "Last Reported Fiscal Yr (yyyymm)",
    "Last Close", "Last Yr`s EPS (F0) Before NRI", "F1 Consensus Est.", "F2 Consensus Est."
]

cols_present = [c for c in expected_order if c in df.columns]
df = df[cols_present]

if "Exchange" in df.columns:
    df = df[df["Exchange"].isin(["NYSE", "NSDQ"])]

st.success(f"Fichier chargé ✔️ — {df.shape[0]} lignes × {df.shape[1]} colonnes (après filtrage NYSE/NSDQ)")
st.dataframe(df.head(20), use_container_width=True)

st.divider()

# ------------------------------
# Calculs
# ------------------------------
st.subheader("🧮 Calcul des ratios")
calc_btn = st.button("Calculer eg1, eg2, pe1, pe2, peg1, peg2")

if calc_btn:
    out = df.copy()
    
    price = pd.to_numeric(out["Last Close"], errors="coerce")
    eps_f0 = pd.to_numeric(out["Last Yr`s EPS (F0) Before NRI"], errors="coerce")
    eps_f1 = pd.to_numeric(out["F1 Consensus Est."], errors="coerce")
    eps_f2 = pd.to_numeric(out["F2 Consensus Est."], errors="coerce")

    # pe1, pe2
    pe1 = price / eps_f1
    pe2 = price / eps_f2

    # eg en logique Excel :
    #  - eg_ratio = variation en ratio (0.0548)
    #  - eg_points = eg_ratio * 100 (5.48) — affiché dans la colonne eg
    eg1_ratio = (eps_f1 - eps_f0) / eps_f0.replace(0, np.nan).abs()
    eg2_ratio = (eps_f2 - eps_f1) / eps_f1.replace(0, np.nan).abs()

    eg1_points = eg1_ratio * 100.0
    eg2_points = eg2_ratio * 100.0

    # peg en logique Excel : pe / (eg * 100)
    # Ici, comme eg_points = eg*100, on fait : peg = pe / eg_points
    peg1 = pe1 / eg1_points
    peg2 = pe2 / eg2_points

    # Nettoyage
    for s in [pe1, pe2, eg1_points, eg2_points, peg1, peg2]:
        s.replace([np.inf, -np.inf], np.nan, inplace=True)

    if clip_peg:
        peg1 = peg1.clip(-100, 100)
        peg2 = peg2.clip(-100, 100)

    # Ajout des colonnes calculées à la suite (eg en points, sans symbole %)
    out["eg1"] = eg1_points.round(precision_num)
    out["eg2"] = eg2_points.round(precision_num)
    out["pe1"] = pe1.round(precision_num)
    out["pe2"] = pe2.round(precision_num)
    out["peg1"] = peg1.round(precision_num)
    out["peg2"] = peg2.round(precision_num)

    # Réorganiser les colonnes dans l'ordre demandé
    final_order = [
        "Company Name", "Ticker", "Exchange", "Sector", "Industry",
        "Market Cap (mil)", "Month of Fiscal Yr End", "Last Reported Fiscal Yr (yyyymm)",
        "Last Close", "Last Yr`s EPS (F0) Before NRI", "F1 Consensus Est.", "F2 Consensus Est.",
        "eg1", "eg2", "pe1", "pe2", "peg1", "peg2"
    ]
    out = out[[c for c in final_order if c in out.columns]]

    st.success("Calcul terminé ✅ (logique Excel)")
    st.dataframe(out.head(20), use_container_width=True)

    # Export
    csv_bytes = out.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Télécharger CSV", data=csv_bytes, file_name="watchlist_enriched.csv", mime="text/csv")

    xlsx_buf = io.BytesIO()
    engine = "openpyxl"
    try:
        import xlsxwriter  # type: ignore
        engine = "xlsxwriter"
    except Exception:
        pass
    with pd.ExcelWriter(xlsx_buf, engine=engine) as writer:
        out.to_excel(writer, sheet_name="Enriched", index=False)
    st.download_button("⬇️ Télécharger Excel", data=xlsx_buf.getvalue(), file_name="watchlist_enriched.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

