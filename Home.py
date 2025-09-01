import streamlit as st

# Configuration de la page
st.set_page_config(page_title="Divitae Capital", page_icon="💎", layout="wide")

# Page d'accueil simple avec seulement du texte et du style
st.markdown(
    """
    <div style="text-align: center; padding-top: 80px;">
        <h1>Bienvenue sur le Pricing <span style="color:#4F46E5;">DIVITAE CAPITAL</span></h1>
        <br><br>
        <h3>🚀 Étapes à suivre :</h3>
        <p style="font-size:18px;">1️⃣ Big Picture</p>
        <p style="font-size:18px;">2️⃣ Leading</p>
        <p style="font-size:18px;">3️⃣ Classement Secteur</p>
        <p style="font-size:18px;">4️⃣ Classement Entreprise</p>
        <p style="font-size:18px;">5️⃣ Black-Scholes / ATR</p>
        <p style="font-size:18px;">6️⃣ IVRank</p>
        <p style="font-size:18px;">7️⃣ Monte Carlo</p>
    </div>
    """,
    unsafe_allow_html=True
)
