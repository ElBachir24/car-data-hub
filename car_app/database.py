"""Base de données SQLite : une table par source (comme dans le cours)."""
import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "Cars.db"

# nom affiché -> nom de la table SQL
TABLES = {"Dakar-Auto": "Dakar_auto_table", "Gaaraas": "Gaaraas_table"}


def save_table(df, table, mode="replace"):
    """Enregistre un DataFrame dans la base.
    mode = 'replace' : on remplace la table
    mode = 'append'  : on ajoute aux données existantes (doublons supprimés)
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        if mode == "append":
            try:
                old = pd.read_sql_query(f"SELECT * FROM {table}", conn)
            except Exception:
                old = pd.DataFrame()
            df = pd.concat([old, df], axis=0).drop_duplicates().reset_index(drop=True)
        df.to_sql(table, conn, index=False, if_exists="replace")
    finally:
        conn.close()
    return len(df)


def load_table(table):
    """Lit une table de la base (DataFrame vide si elle n'existe pas encore)."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(f"SELECT * FROM {table}", conn)
    except Exception:
        return pd.DataFrame()
    finally:
        conn.close()
