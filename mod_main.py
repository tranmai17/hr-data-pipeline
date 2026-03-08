# test_connection.py
# ==================== IMPORTS ====================
import os
import streamlit as st
import pandas as pd
from snowflake.connector import connect
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend


###1. CHARGER LA CLÉ PRIVÉE RSA

def load_private_key_pem(path: str):
    """Charge UNE CLÉ PKCS#8 NON CHIFFRÉE"""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Clé introuvable : {path}")

    with open(path, "rb") as f:
        data = f.read()

    # Vérification rapide du format
    if b"ENCRYPTED" in data:
        raise ValueError("Clé chiffrée détectée ! Snowflake exige une clé NON CHIFFRÉE.")
    if b"RSA PRIVATE KEY" in data and b"PRIVATE KEY" not in data:
        raise ValueError(
            " Format PKCS#1 détecté !\n"
            "   Snowflake exige PKCS#8 (-----BEGIN PRIVATE KEY-----).\n"
            "   Regénérez la clé avec le script generate_valid_key.py"
        )

    return serialization.load_pem_private_key(
        data,
        password=None,  # Doit être None pour les clés non chiffrées
        backend=default_backend()
    )


# 2. CONFIGURATION SNOWFLAKE
ACCOUNT = "HAB33465"  # SANS .snowflakecomputing.com
USER = "puma"  # Ou votre email si clé associée à votre compte
PRIVATE_KEY_PATH = "rsa_key.p8"
WAREHOUSE = "PUMA_WH_M"
DATABASE = "TP_ANALYSE_RH_MAI"
SCHEMA = "PUBLIC"

# 3. CONNEXION SNOWFLAKE
@st.cache_resource
def get_connection():
    private_key = load_private_key_pem(PRIVATE_KEY_PATH)

    return connect(
        user=USER,
        account=ACCOUNT,
        private_key=private_key,
        warehouse=WAREHOUSE,
        database=DATABASE,
        schema=SCHEMA
    )

conn = get_connection()

#4. CHARGEMENT DES DONNÉES RH (TABLE FINALE)
@st.cache_data
def load_data():
    query = "SELECT * FROM employee_profiles"
    return pd.read_sql(query, conn)

df = load_data()

#==================== STREAMLIT UI ====================
#5. TITRE DE L’APPLICATION
st.title("HR Analytics Dashboard")


#6. LISTE FILTRABLE DES EMPLOYÉS (QUESTION 1)
st.subheader("Liste des employés")

departments = ["ALL"] + sorted(df["DEPARTMENT_DESC"].dropna().unique())
selected_dep = st.selectbox("Choisir un département", departments)

if selected_dep != "ALL":
    df_filtered = df[df["DEPARTMENT_DESC"] == selected_dep]
else:
    df_filtered = df

st.dataframe(df_filtered)

#7. HISTOGRAMME DES EMBAUCHES PAR ANNÉE (QUESTION 2)
st.subheader("Embauches par année")

df["YEAR"] = pd.to_datetime(df["RECRUTE_DATE"]).dt.year
hires_by_year = df.groupby("YEAR").size()

st.bar_chart(hires_by_year)


#8. GRAPHIQUE DES EFFECTIFS PAR DÉPARTEMENT (QUESTION 3)

st.subheader("Effectifs par département")

employees_by_dep = df.groupby("DEPARTMENT_DESC").size()
st.bar_chart(employees_by_dep)


#9. BONUS — BONUS MOYEN PAR TYPE DE CONTRAT (QUESTION 4)
if "BONUS_AMOUNT" in df.columns:
    st.subheader("Bonus moyen par type de contrat")

    bonus_by_contract = df.groupby("CONTRACT_TYPE")["BONUS_AMOUNT"].mean()
    st.bar_chart(bonus_by_contract)


#10. BONUS — FILTRE PAR ANCIENNETÉ (QUESTION 6)
    st.subheader("Analyse par ancienneté")

    levels = sorted(df["NIVEAU_ANCIENNETE"].dropna().unique())
    selected_level = st.selectbox("Choisir un niveau d'ancienneté", levels)

    avg_bonus = (
        df[df["NIVEAU_ANCIENNETE"] == selected_level]["BONUS_AMOUNT"]
        .mean()
    )

    st.metric(
        label=f"Bonus moyen – {selected_level}",
        value=f"{avg_bonus:.2f}" if pd.notna(avg_bonus) else "N/A"
    )
