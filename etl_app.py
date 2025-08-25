import os
import re
import subprocess
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv
import importlib.util
import openai

# Chargement clé OpenAI
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    st.error("❌ Ajoute ta clé OpenAI dans un fichier .env avec OPENAI_API_KEY=ta_cle")
    st.stop()
openai.api_key = OPENAI_API_KEY

# Répertoires
PROMPT_DIR = "Prompts"
OUTPUT_DIR = "generated_scripts"
os.makedirs(PROMPT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

def list_prompt_files():
    return [f for f in os.listdir(PROMPT_DIR) if f.endswith(".txt")]

def read_prompt_file(filename):
    with open(os.path.join(PROMPT_DIR, filename), encoding="utf-8") as f:
        return f.read()

def generate_code(prompt):
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role":"user", "content":prompt}],
        temperature=0.2
    )
    return response.choices[0].message.content.strip()

def extract_imports(code):
    pattern = r'^\s*(?:import|from)\s+([a-zA-Z0-9_\.]+)'
    libs = re.findall(pattern, code, re.MULTILINE)
    ignore = {"os", "sys", "re", "time", "math", "logging", "datetime"}
    return list(set(lib.split(".")[0] for lib in libs if lib.split(".")[0] not in ignore))

def check_missing_libs(libs):
    return [lib for lib in libs if importlib.util.find_spec(lib) is None]

def update_requirements(code):
    path = os.path.join(OUTPUT_DIR, "requirements.txt")
    new_libs = extract_imports(code)
    existing = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            existing = set(line.strip() for line in f if line.strip())
    updated = existing.union(new_libs)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(updated)))
    return new_libs

def run_script(path):
    try:
        result = subprocess.run(["python", path], capture_output=True, text=True, check=True)
        return result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.stdout, e.stderr

# === Fonctions Git ===
def git_init_and_checkout_branch(repo_path, remote_url, branch):
    if not os.path.exists(os.path.join(repo_path, ".git")):
        subprocess.run(["git", "init"], cwd=repo_path, check=True)
        subprocess.run(["git", "remote", "add", "origin", remote_url], cwd=repo_path, check=True)
    
    # Vérifie si la branche existe localement
    branches = subprocess.run(["git", "branch"], cwd=repo_path, capture_output=True, text=True)
    if branch not in branches.stdout:
        subprocess.run(["git", "checkout", "-b", branch], cwd=repo_path, check=True)
    else:
        subprocess.run(["git", "checkout", branch], cwd=repo_path, check=True)

def git_pull_rebase(repo_path):
    subprocess.run(["git", "pull", "--rebase", "origin", branch_name], cwd=repo_path)

def git_add_commit_push(repo_path, branch, message):
    subprocess.run(["git", "add", "."], cwd=repo_path, check=True)
    try:
        subprocess.run(["git", "commit", "-m", message], cwd=repo_path, check=True)
    except subprocess.CalledProcessError:
        pass  # rien à commit
    result = subprocess.run(["git", "push", "-u", "origin", branch], cwd=repo_path)
    return result.returncode == 0

# === UI Streamlit ===
st.title("🧠 Générateur ETL via Prompts OpenAI")

# --- Partie Git ---
repo_path = st.text_input("📂 Chemin local dépôt Git (ex: .)", value=os.getcwd())
remote_url = st.text_input("🔗 URL Git distant (HTTPS ou SSH)")
branch_name = st.text_input("🌿 Nom de la branche Git", value="master")

# --- Choix du prompt ---
prompts = list_prompt_files()
selected_prompt = st.selectbox("📌 Choisir un prompt", prompts)

# Variables dynamiques selon prompt sélectionné
params = {}

if selected_prompt == "01_create_database.txt":
    st.subheader("Paramètres création bases de données")
    params["DESTINATION_TYPE"] = st.radio("Type SGBD", ["mysql", "sqlite"])
    params["DESTINATION_CONN"] = st.text_input("Connexion SANS base (ex: mysql+mysqlconnector://user:pwd@host:3306/)")
    dbs = st.text_area("Noms des bases à créer (séparés par virgules)", "etl_db_1,etl_db_2")
    params["DATABASE_NAMES"] = str([db.strip() for db in dbs.split(",") if db.strip()])

elif selected_prompt == "02_create_tables.txt":
    st.subheader("Paramètres création des tables")
    uploaded_files = st.file_uploader("Importer fichiers (CSV, Excel)", accept_multiple_files=True)
    if uploaded_files:
        saved_paths = []
        for file in uploaded_files:
            save_path = os.path.join(OUTPUT_DIR, file.name)
            with open(save_path, "wb") as f:
                f.write(file.getbuffer())
            saved_paths.append(save_path)
        params["SOURCE_FILES"] = str(saved_paths)
    else:
        params["SOURCE_FILES"] = "[]"

    params["DESTINATION_CONN_DETAILS"] = st.text_input(
        "Connexion base destination (MySQL ou SQLite, ex: mysql+mysqlconnector://user:pwd@host:3306/ods_db ou sqlite:///ods.db)"
    )
    # Ajout : connexion base de logs + nom de la table de logs
    params["LOG_CONN_DETAILS"] = st.text_input(
        "Connexion base logs (MySQL ou SQLite, ex: mysql+mysqlconnector://user:pwd@host:3306/logs_db ou sqlite:///logs.db)"
    )
    params["LOG_TABLE_NAME"] = st.text_input("Nom table logs", "etl_log")

elif selected_prompt == "03_load_ods.txt":
    st.subheader("Paramètres import ODS")
    uploaded_files = st.file_uploader("Importer fichiers (CSV, Excel)", accept_multiple_files=True)
    if uploaded_files:
        saved_paths = []
        for file in uploaded_files:
            save_path = os.path.join(OUTPUT_DIR, file.name)
            with open(save_path, "wb") as f:
                f.write(file.getbuffer())
            saved_paths.append(save_path)
        params["SOURCE_FILES"] = str(saved_paths)
        if all(f.name.endswith(".csv") for f in uploaded_files):
            params["SOURCE_TYPE"] = "csv"
        elif all(f.name.endswith((".xls", ".xlsx")) for f in uploaded_files):
            params["SOURCE_TYPE"] = "excel"
        else:
            params["SOURCE_TYPE"] = "mixed"
    else:
        params["SOURCE_FILES"] = "[]"
        params["SOURCE_TYPE"] = "none"

    params["DESTINATION_CONN_DETAILS"] = st.text_input("Connexion base ODS (MySQL ou SQLite)")
    params["LOG_CONN_DETAILS"] = st.text_input("Connexion base logs (MySQL ou SQLite)")
    params["LOG_TABLE_NAME"] = st.text_input("Nom table logs", "etl_log")

else:
    st.info("Paramètres spécifiques pour ce prompt non définis. Le prompt sera envoyé brut à OpenAI.")

# --- Boutons ---
gen_button = st.button("🧠 Générer le script Python")
exec_button = st.button("▶️ Exécuter le script généré")
push_button = st.button("🚀 Commit & Push vers GitHub")

script_path = os.path.join(OUTPUT_DIR, "generated_script.py")

if gen_button:
    prompt_text = read_prompt_file(selected_prompt)
    try:
        filled_prompt = prompt_text.format(**params)
    except Exception as e:
        st.error(f"Erreur dans le formatage du prompt: {e}")
        filled_prompt = prompt_text

    code = generate_code(filled_prompt)
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(code)

    st.success("✅ Script généré !")
    st.code(code, language="python")

    libs = update_requirements(code)
    missing = check_missing_libs(libs)
    if missing:
        st.warning(f"Librairies manquantes détectées: {', '.join(missing)}")
        st.code(f"pip install {' '.join(missing)}")

if exec_button:
    if os.path.exists(script_path):
        out, err = run_script(script_path)
        if out:
            st.text_area("🟢 Sortie script", out, height=300)
        if err:
            st.text_area("🔴 Erreurs script", err, height=300)
    else:
        st.error("⚠️ Génère d'abord un script avant d'exécuter.")

if push_button:
    if not remote_url.strip():
        st.error("⚠️ Merci de saisir l'URL du dépôt Git distant.")
    else:
        try:
            git_init_and_checkout_branch(repo_path, remote_url, branch_name)
            git_pull_rebase(repo_path)
            msg = f"Auto commit {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            success = git_add_commit_push(repo_path, branch_name, msg)
            if success:
                st.success("✅ Push Git réussi !")
            else:
                st.error("❌ Échec du push Git.")
        except Exception as e:
            st.error(f"Erreur Git : {e}")
