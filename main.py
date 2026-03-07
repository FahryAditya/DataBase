from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import sqlite3, uuid, json
from datetime import datetime

app = FastAPI(title="Our Little World API", version="4.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

DB_PATH = "couple.db"

QUOTES = [
    "Cinta bukan tentang seberapa sering kamu bilang 'aku cinta kamu', tapi seberapa banyak kamu membuktikannya.",
    "Kamu adalah rumah yang selalu ingin aku pulangi.",
    "Bersama kamu, setiap hari terasa seperti hadiah.",
    "Kamu bukan hanya pasanganku, kamu adalah sahabat terbaikku.",
    "Dalam setiap versi hidupku, aku selalu memilihmu.",
    "Cintamu adalah cahaya yang menerangi hari-hariku.",
    "Bersamamu, aku merasa lengkap.",
    "Kamu adalah alasan terbaik untuk tersenyum setiap pagi.",
    "Jarak tidak pernah bisa memisahkan dua hati yang saling mencintai.",
    "Terima kasih sudah menjadi bagian terbaik dari hidupku.",
    "Aku tidak butuh surga, karena aku sudah punya kamu.",
    "Cinta sejati adalah saat kamu bahagia karena kebahagiaannya.",
    "Bersama kamu, aku belajar arti kebahagiaan yang sesungguhnya.",
    "Setiap hari bersamamu adalah petualangan yang indah.",
    "Kamu adalah melodi terindah dalam symphony hidupku.",
]

def init_db():
    conn = sqlite3.connect(DB_PATH); c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS notes (
        id TEXT PRIMARY KEY, text TEXT NOT NULL, date TEXT NOT NULL,
        author TEXT DEFAULT 'me', color TEXT DEFAULT '#395886',
        pinned INTEGER DEFAULT 0, tags TEXT DEFAULT '[]', mood TEXT DEFAULT 'normal')""")
    c.execute("""CREATE TABLE IF NOT EXISTS profiles (
        id TEXT PRIMARY KEY, type TEXT UNIQUE NOT NULL,
        name TEXT DEFAULT '', hobby TEXT DEFAULT '', school TEXT DEFAULT '',
        favorite_food TEXT DEFAULT '', favorite_game TEXT DEFAULT '',
        photo_url TEXT DEFAULT '', bio TEXT DEFAULT '',
        birthdate TEXT DEFAULT '', love_language TEXT DEFAULT '', instagram TEXT DEFAULT '')""")
    c.execute("""CREATE TABLE IF NOT EXISTS love_counter (
        id TEXT PRIMARY KEY DEFAULT 'main', start_date TEXT NOT NULL, label TEXT DEFAULT 'Bersama Sejak')""")
    c.execute("""CREATE TABLE IF NOT EXISTS moods (
        id TEXT PRIMARY KEY, date TEXT NOT NULL, author TEXT NOT NULL, mood TEXT NOT NULL, note TEXT DEFAULT '')""")
    c.execute("""CREATE TABLE IF NOT EXISTS memories (
        id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT DEFAULT '',
        date TEXT NOT NULL, photo_url TEXT DEFAULT '', location TEXT DEFAULT '',
        mood TEXT DEFAULT 'happy', created_at TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS special_dates (
        id TEXT PRIMARY KEY, title TEXT NOT NULL, date TEXT NOT NULL,
        emoji TEXT DEFAULT '🎉', color TEXT DEFAULT '#395886',
        repeat_yearly INTEGER DEFAULT 1, note TEXT DEFAULT '')""")
    for t in ["me","partner"]:
        c.execute("SELECT id FROM profiles WHERE type=?", (t,))
        if not c.fetchone():
            c.execute("INSERT INTO profiles (id,type,name,hobby,school,favorite_food,favorite_game,bio) VALUES (?,?,?,?,?,?,?,?)",
                (str(uuid.uuid4()), t,
                 "Nama Kamu" if t=="me" else "Nama Pasangan",
                 "Coding, Music", "Universitas Indonesia", "Ramen", "Genshin Impact", "Just someone who loves"))
    c.execute("SELECT id FROM love_counter WHERE id='main'")
    if not c.fetchone():
        c.execute("INSERT INTO love_counter (id,start_date,label) VALUES ('main',?,'Bersama Sejak')",
                  (datetime.now().strftime("%Y-%m-%d"),))
    conn.commit(); conn.close()

def db():
    conn = sqlite3.connect(DB_PATH); conn.row_factory = sqlite3.Row; return conn

init_db()

# Models
class NoteCreate(BaseModel):
    text: str; author: Optional[str]="me"; color: Optional[str]="#395886"
    tags: Optional[List[str]]=[]; mood: Optional[str]="normal"
class NoteUpdate(BaseModel):
    text: Optional[str]=None; author: Optional[str]=None; color: Optional[str]=None
    pinned: Optional[bool]=None; tags: Optional[List[str]]=None; mood: Optional[str]=None
class ProfileUpdate(BaseModel):
    name: Optional[str]=None; hobby: Optional[str]=None; school: Optional[str]=None
    favorite_food: Optional[str]=None; favorite_game: Optional[str]=None
    photo_url: Optional[str]=None; bio: Optional[str]=None
    birthdate: Optional[str]=None; love_language: Optional[str]=None; instagram: Optional[str]=None
class LoveCounterUpdate(BaseModel):
    start_date: str; label: Optional[str]="Bersama Sejak"
class MoodCreate(BaseModel):
    author: str; mood: str; note: Optional[str]=""
class MemoryCreate(BaseModel):
    title: str; description: Optional[str]=""; date: str
    photo_url: Optional[str]=""; location: Optional[str]=""; mood: Optional[str]="happy"
class MemoryUpdate(BaseModel):
    title: Optional[str]=None; description: Optional[str]=None; date: Optional[str]=None
    photo_url: Optional[str]=None; location: Optional[str]=None; mood: Optional[str]=None
class SpecialDateCreate(BaseModel):
    title: str; date: str; emoji: Optional[str]="🎉"
    color: Optional[str]="#395886"; repeat_yearly: Optional[bool]=True; note: Optional[str]=""
class SpecialDateUpdate(BaseModel):
    title: Optional[str]=None; date: Optional[str]=None; emoji: Optional[str]=None
    color: Optional[str]=None; repeat_yearly: Optional[bool]=None; note: Optional[str]=None

# Notes
@app.get("/notes")
def get_notes():
    c = db(); rows = c.execute("SELECT * FROM notes ORDER BY pinned DESC, date DESC").fetchall()
    c.close(); return [dict(r) for r in rows]
@app.post("/notes", status_code=201)
def create_note(note: NoteCreate):
    c = db(); nid = str(uuid.uuid4()); date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO notes (id,text,date,author,color,pinned,tags,mood) VALUES (?,?,?,?,?,0,?,?)",
              (nid,note.text,date,note.author,note.color,json.dumps(note.tags),note.mood))
    c.commit(); row = c.execute("SELECT * FROM notes WHERE id=?", (nid,)).fetchone()
    c.close(); return dict(row)
@app.put("/notes/{nid}")
def update_note(nid: str, note: NoteUpdate):
    c = db()
    if not c.execute("SELECT id FROM notes WHERE id=?", (nid,)).fetchone():
        c.close(); raise HTTPException(404,"Not found")
    fields, vals = [], []
    if note.text is not None: fields.append("text=?"); vals.append(note.text)
    if note.author is not None: fields.append("author=?"); vals.append(note.author)
    if note.color is not None: fields.append("color=?"); vals.append(note.color)
    if note.pinned is not None: fields.append("pinned=?"); vals.append(1 if note.pinned else 0)
    if note.tags is not None: fields.append("tags=?"); vals.append(json.dumps(note.tags))
    if note.mood is not None: fields.append("mood=?"); vals.append(note.mood)
    if fields: vals.append(nid); c.execute(f"UPDATE notes SET {', '.join(fields)} WHERE id=?", vals); c.commit()
    row = c.execute("SELECT * FROM notes WHERE id=?", (nid,)).fetchone()
    c.close(); return dict(row)
@app.delete("/notes/{nid}")
def delete_note(nid: str):
    c = db()
    if not c.execute("SELECT id FROM notes WHERE id=?", (nid,)).fetchone():
        c.close(); raise HTTPException(404,"Not found")
    c.execute("DELETE FROM notes WHERE id=?", (nid,)); c.commit(); c.close()
    return {"message":"deleted","id":nid}

# Profiles
@app.get("/profiles/{ptype}")
def get_profile(ptype: str):
    if ptype not in ["me","partner"]: raise HTTPException(400,"Invalid")
    c = db(); row = c.execute("SELECT * FROM profiles WHERE type=?", (ptype,)).fetchone()
    c.close()
    if not row: raise HTTPException(404,"Not found")
    return dict(row)
@app.put("/profiles/{ptype}")
def update_profile(ptype: str, profile: ProfileUpdate):
    if ptype not in ["me","partner"]: raise HTTPException(400,"Invalid")
    c = db(); fields, vals = [], []
    for f, v in profile.model_dump(exclude_none=True).items():
        fields.append(f"{f}=?"); vals.append(v)
    if fields: vals.append(ptype); c.execute(f"UPDATE profiles SET {', '.join(fields)} WHERE type=?", vals); c.commit()
    row = c.execute("SELECT * FROM profiles WHERE type=?", (ptype,)).fetchone()
    c.close(); return dict(row)

# Love Counter
@app.get("/love-counter")
def get_counter():
    c = db(); row = c.execute("SELECT * FROM love_counter WHERE id='main'").fetchone()
    c.close(); return dict(row) if row else {}
@app.put("/love-counter")
def update_counter(data: LoveCounterUpdate):
    c = db()
    c.execute("UPDATE love_counter SET start_date=?,label=? WHERE id='main'", (data.start_date,data.label))
    c.commit(); row = c.execute("SELECT * FROM love_counter WHERE id='main'").fetchone()
    c.close(); return dict(row)

# Moods
@app.get("/moods")
def get_moods():
    c = db(); rows = c.execute("SELECT * FROM moods ORDER BY date DESC LIMIT 14").fetchall()
    c.close(); return [dict(r) for r in rows]
@app.post("/moods", status_code=201)
def create_mood(mood: MoodCreate):
    c = db(); mid = str(uuid.uuid4()); date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO moods (id,date,author,mood,note) VALUES (?,?,?,?,?)",
              (mid,date,mood.author,mood.mood,mood.note))
    c.commit(); row = c.execute("SELECT * FROM moods WHERE id=?", (mid,)).fetchone()
    c.close(); return dict(row)

# Memories
@app.get("/memories")
def get_memories():
    c = db(); rows = c.execute("SELECT * FROM memories ORDER BY date DESC").fetchall()
    c.close(); return [dict(r) for r in rows]
@app.post("/memories", status_code=201)
def create_memory(mem: MemoryCreate):
    c = db(); mid = str(uuid.uuid4()); now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO memories (id,title,description,date,photo_url,location,mood,created_at) VALUES (?,?,?,?,?,?,?,?)",
              (mid,mem.title,mem.description,mem.date,mem.photo_url,mem.location,mem.mood,now))
    c.commit(); row = c.execute("SELECT * FROM memories WHERE id=?", (mid,)).fetchone()
    c.close(); return dict(row)
@app.put("/memories/{mid}")
def update_memory(mid: str, mem: MemoryUpdate):
    c = db()
    if not c.execute("SELECT id FROM memories WHERE id=?", (mid,)).fetchone():
        c.close(); raise HTTPException(404,"Not found")
    fields, vals = [], []
    for f, v in mem.model_dump(exclude_none=True).items():
        fields.append(f"{f}=?"); vals.append(v)
    if fields: vals.append(mid); c.execute(f"UPDATE memories SET {', '.join(fields)} WHERE id=?", vals); c.commit()
    row = c.execute("SELECT * FROM memories WHERE id=?", (mid,)).fetchone()
    c.close(); return dict(row)
@app.delete("/memories/{mid}")
def delete_memory(mid: str):
    c = db()
    if not c.execute("SELECT id FROM memories WHERE id=?", (mid,)).fetchone():
        c.close(); raise HTTPException(404,"Not found")
    c.execute("DELETE FROM memories WHERE id=?", (mid,)); c.commit(); c.close()
    return {"message":"deleted"}

# Special Dates
@app.get("/special-dates")
def get_special_dates():
    c = db(); rows = c.execute("SELECT * FROM special_dates ORDER BY date").fetchall()
    c.close(); return [dict(r) for r in rows]
@app.post("/special-dates", status_code=201)
def create_special_date(sd: SpecialDateCreate):
    c = db(); sid = str(uuid.uuid4())
    c.execute("INSERT INTO special_dates (id,title,date,emoji,color,repeat_yearly,note) VALUES (?,?,?,?,?,?,?)",
              (sid,sd.title,sd.date,sd.emoji,sd.color,1 if sd.repeat_yearly else 0,sd.note))
    c.commit(); row = c.execute("SELECT * FROM special_dates WHERE id=?", (sid,)).fetchone()
    c.close(); return dict(row)
@app.delete("/special-dates/{sid}")
def delete_special_date(sid: str):
    c = db()
    if not c.execute("SELECT id FROM special_dates WHERE id=?", (sid,)).fetchone():
        c.close(); raise HTTPException(404,"Not found")
    c.execute("DELETE FROM special_dates WHERE id=?", (sid,)); c.commit(); c.close()
    return {"message":"deleted"}

# Stats
@app.get("/stats")
def get_stats():
    c = db()
    total   = c.execute("SELECT COUNT(*) as n FROM notes").fetchone()["n"]
    pinned  = c.execute("SELECT COUNT(*) as n FROM notes WHERE pinned=1").fetchone()["n"]
    me_c    = c.execute("SELECT COUNT(*) as n FROM notes WHERE author='me'").fetchone()["n"]
    par_c   = c.execute("SELECT COUNT(*) as n FROM notes WHERE author='partner'").fetchone()["n"]
    mem_c   = c.execute("SELECT COUNT(*) as n FROM memories").fetchone()["n"]
    c.close()
    return {"total_notes":total,"pinned_notes":pinned,"me_notes":me_c,"partner_notes":par_c,"memories":mem_c}

# Quote of the day
@app.get("/quote")
def get_quote():
    day = datetime.now().timetuple().tm_yday
    return {"quote": QUOTES[day % len(QUOTES)], "date": datetime.now().strftime("%Y-%m-%d")}

@app.get("/health")
def health(): return {"status":"ok","version":"4.0.0"}
