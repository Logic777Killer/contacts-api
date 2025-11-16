import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import sqlite3

app = FastAPI(title="Contacts API")

# Используем /tmp для SQLite (данные сохранятся между перезапусками в Render)
DB_PATH = "/tmp/contacts.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE
    )
    """)
    conn.commit()
    conn.close()

init_db()

class Contact(BaseModel):
    id: Optional[int] = None
    name: str
    phone: str

@app.get("/contacts", response_model=List[Contact])
def get_contacts():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM contacts")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.post("/contacts", response_model=Contact, status_code=201)
def add_contact(contact: Contact):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO contacts (name, phone) VALUES (?, ?)",
            (contact.name, contact.phone)
        )
        conn.commit()
        contact.id = cursor.lastrowid
        return contact
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Phone number already exists")
    finally:
        conn.close()

@app.delete("/contacts/{contact_id}")
def delete_contact(contact_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    conn.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Contact not found")
    conn.close()
    return {"message": "Contact deleted"}