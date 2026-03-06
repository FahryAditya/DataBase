from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
import os

app = FastAPI(title="Couple Profile API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://user:password@cluster.mongodb.net/couple_profile")
client = MongoClient(MONGO_URI)
db = client["couple_profile"]
notes_col = db["notes"]

class NoteCreate(BaseModel):
    text: str
    category: Optional[str] = None
    mood: Optional[str] = None

class NoteUpdate(BaseModel):
    text: str
    category: Optional[str] = None
    mood: Optional[str] = None

class NoteOut(BaseModel):
    id: str
    text: str
    date: str
    category: Optional[str] = None
    mood: Optional[str] = None

def serialize(note: dict) -> NoteOut:
    return NoteOut(
        id=str(note["_id"]),
        text=note["text"],
        date=note["date"],
        category=note.get("category"),
        mood=note.get("mood"),
    )

@app.get("/")
def root():
    return {"message": "Couple Profile API v2 💕", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.now().isoformat()}

@app.get("/notes", response_model=list[NoteOut])
def get_notes():
    notes = list(notes_col.find().sort("_id", -1))
    return [serialize(n) for n in notes]

@app.post("/notes", response_model=NoteOut, status_code=201)
def create_note(body: NoteCreate):
    doc = {
        "text": body.text,
        "date": datetime.now().strftime("%d %b %Y, %H:%M"),
        "category": body.category,
        "mood": body.mood,
    }
    result = notes_col.insert_one(doc)
    doc["_id"] = result.inserted_id
    return serialize(doc)

@app.put("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: str, body: NoteUpdate):
    try:
        oid = ObjectId(note_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ID")
    update_data = {"text": body.text}
    if body.category is not None:
        update_data["category"] = body.category
    if body.mood is not None:
        update_data["mood"] = body.mood
    result = notes_col.find_one_and_update(
        {"_id": oid},
        {"$set": update_data},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Note not found")
    return serialize(result)

@app.delete("/notes/{note_id}")
def delete_note(note_id: str):
    try:
        oid = ObjectId(note_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid ID")
    result = notes_col.delete_one({"_id": oid})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"message": "Note deleted", "id": note_id}

@app.get("/notes/stats")
def get_stats():
    total = notes_col.count_documents({})
    return {"total_notes": total}