import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import sqlite3

app = FastAPI(title="Contacts API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "/tmp/contacts.db"

def init_db():
    """Инициализация базы данных при старте"""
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

class ContactBase(BaseModel):
    name: str
    phone: str

class ContactCreate(ContactBase):
    pass

class Contact(ContactBase):
    id: int

    class Config:
        from_attributes = True

@app.get("/")
def home():
    return {
        "status": "API работает!",
        "service": "Телефонная книга",
        "version": "1.0",
        "endpoints": {
            "GET /contacts": "Получить список контактов",
            "POST /contacts": "Добавить новый контакт",
            "DELETE /contacts/{id}": "Удалить контакт"
        },
        "docs_url": "/docs"
    }

@app.get("/contacts", response_model=List[Contact])
def get_contacts():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # ВАЖНО: для получения данных как словаря
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM contacts")
    contacts = cursor.fetchall()
    conn.close()
    return [dict(contact) for contact in contacts]

@app.post("/contacts", response_model=Contact, status_code=201)
def create_contact(contact: ContactCreate):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO contacts (name, phone) VALUES (?, ?)",
            (contact.name, contact.phone)
        )
        conn.commit()
        new_id = cursor.lastrowid
        
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM contacts WHERE id = ?", (new_id,))
        new_contact = cursor.fetchone()
        
        if new_contact:
            return dict(new_contact)
        else:
            raise HTTPException(status_code=404, detail="Контакт не найден после создания")
            
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=400, 
            detail="Номер телефона уже существует в базе"
        )
    finally:
        conn.close()

@app.delete("/contacts/{contact_id}")
def delete_contact(contact_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    
    if rows_affected == 0:
        raise HTTPException(
            status_code=404, 
            detail=f"Контакт с ID {contact_id} не найден"
        )
    
    return {
        "status": "success",
        "message": f"Контакт с ID {contact_id} успешно удален"
    }

@app.get("/health")
def health_check():
    return {"status": "ok", "database": "connected"}
