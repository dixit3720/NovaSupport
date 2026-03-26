"""
setup_db.py
One-time script to:
  1. Load customers.json + tickets.json into SQLite
  2. Embed policy text files into ChromaDB
Run: python setup_db.py
"""

import json
import os
import sqlite3

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "db")
DATA_DIR = os.path.join(BASE_DIR, "data")
SQLITE_PATH = os.path.join(DB_DIR, "customer_support.db")
CHROMA_PATH = os.path.join(DB_DIR, "chroma")
POLICIES_DIR = os.path.join(DATA_DIR, "policies")

os.makedirs(DB_DIR, exist_ok=True)


# ─── SQLite Setup ────────────────────────────────────────────────────────────

def setup_sqlite():
    print("Setting up SQLite database...")
    conn = sqlite3.connect(SQLITE_PATH)
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS customers;

        CREATE TABLE customers (
            id          INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            email       TEXT NOT NULL,
            phone       TEXT,
            plan        TEXT,
            status      TEXT,
            location    TEXT,
            join_date   TEXT,
            total_spent REAL
        );

        CREATE TABLE tickets (
            id           INTEGER PRIMARY KEY,
            customer_id  INTEGER NOT NULL,
            subject      TEXT NOT NULL,
            description  TEXT,
            status       TEXT,
            priority     TEXT,
            category     TEXT,
            created_at   TEXT,
            resolved_at  TEXT,
            resolution   TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );
    """)

    with open(os.path.join(DATA_DIR, "customers.json")) as f:
        customers = json.load(f)
    cur.executemany(
        "INSERT INTO customers VALUES (:id,:name,:email,:phone,:plan,:status,:location,:join_date,:total_spent)",
        customers,
    )

    with open(os.path.join(DATA_DIR, "tickets.json")) as f:
        tickets = json.load(f)
    cur.executemany(
        "INSERT INTO tickets VALUES (:id,:customer_id,:subject,:description,:status,:priority,:category,:created_at,:resolved_at,:resolution)",
        tickets,
    )

    conn.commit()
    conn.close()
    print(f"  SQLite ready at {SQLITE_PATH}")
    print(f"  Loaded {len(customers)} customers and {len(tickets)} tickets.")


# ─── ChromaDB Setup ───────────────────────────────────────────────────────────

def setup_chroma():
    print("Setting up ChromaDB...")
    embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
    )

    splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
    docs: list[Document] = []

    for fname in os.listdir(POLICIES_DIR):
        if not fname.endswith(".txt"):
            continue
        fpath = os.path.join(POLICIES_DIR, fname)
        with open(fpath) as f:
            text = f.read()
        policy_name = fname.replace("_", " ").replace(".txt", "").title()
        chunks = splitter.split_text(text)
        for i, chunk in enumerate(chunks):
            docs.append(Document(
                page_content=chunk,
                metadata={"source": fname, "policy": policy_name, "chunk": i},
            ))

    # Wipe and recreate
    import shutil
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)

    Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=CHROMA_PATH,
        collection_name="policies",
    )
    print(f"  ChromaDB ready at {CHROMA_PATH}")
    print(f"  Indexed {len(docs)} chunks from {len(os.listdir(POLICIES_DIR))} policy files.")


if __name__ == "__main__":
    setup_sqlite()
    setup_chroma()
    print("\nAll databases ready. You can now run: streamlit run app.py")
