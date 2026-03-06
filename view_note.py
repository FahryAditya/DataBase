"""
╔══════════════════════════════════════════════════════════════╗
║           Couple Profile — MongoDB Notes Viewer             ║
║     Jalankan: python view_notes.py                          ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
from datetime import datetime
from pymongo import MongoClient, DESCENDING
from bson import ObjectId

# ── Konfigurasi ───────────────────────────────────────────────
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME   = "couple_profile"
COL_NAME  = "notes"

# ── ANSI Colors ───────────────────────────────────────────────
class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    BLUE    = "\033[34m"
    CYAN    = "\033[36m"
    GREEN   = "\033[32m"
    YELLOW  = "\033[33m"
    RED     = "\033[31m"
    MAGENTA = "\033[35m"
    WHITE   = "\033[97m"
    BG_BLUE = "\033[44m"

def c(text, *codes):
    return "".join(codes) + str(text) + C.RESET

def hr(char="─", width=60, color=C.DIM):
    return c(char * width, color)

# ── Koneksi MongoDB ───────────────────────────────────────────
def connect():
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        client.server_info()  # test koneksi
        return client
    except Exception as e:
        print(c(f"\n  ✗ Tidak bisa terhubung ke MongoDB: {e}", C.RED, C.BOLD))
        print(c(f"    URI: {MONGO_URI}\n", C.DIM))
        sys.exit(1)

# ── Tampilkan satu catatan ────────────────────────────────────
def print_note(note: dict, index: int):
    nid      = str(note.get("_id", "—"))
    text     = note.get("text", "")
    date     = note.get("date", "—")
    category = note.get("category") or "—"
    mood     = note.get("mood")     or "—"

    print(f"\n  {c(f' #{index} ', C.BG_BLUE, C.WHITE, C.BOLD)}  "
          f"{c(category, C.CYAN, C.BOLD)}  "
          f"{c(date, C.DIM)}")
    print(hr("·", 56))

    # Text — wrap tiap 54 karakter
    words, line = text.split(), ""
    lines = []
    for word in words:
        if len(line) + len(word) + 1 > 54:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)

    for l in lines:
        print(f"  {c(l, C.WHITE)}")

    print(f"\n  {c('ID      :', C.DIM)} {c(nid, C.DIM)}")
    print(f"  {c('Mood    :', C.DIM)} {c(mood, C.MAGENTA)}")

# ── Tampilkan ringkasan statistik ─────────────────────────────
def print_stats(col):
    total = col.count_documents({})

    # Hitung per kategori
    pipeline = [
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": DESCENDING}},
    ]
    cat_counts = list(col.aggregate(pipeline))

    print(f"\n{hr('═', 60, C.BLUE)}")
    print(c("  📊  STATISTIK CATATAN", C.BOLD, C.CYAN))
    print(hr('═', 60, C.BLUE))
    print(f"  {c('Total catatan  :', C.DIM)} {c(total, C.GREEN, C.BOLD)}")

    if cat_counts:
        print(f"  {c('Per kategori   :', C.DIM)}")
        for item in cat_counts:
            cat   = item["_id"] or "Tanpa Kategori"
            count = item["count"]
            bar   = c("█" * count, C.BLUE)
            print(f"    {c(cat, C.CYAN):<28} {bar} {c(count, C.BOLD)}")

# ── Mode interaktif ───────────────────────────────────────────
def menu(col):
    while True:
        print(f"\n{hr('─', 60)}")
        print(c("  MENU", C.BOLD))
        print(f"  {c('[1]', C.YELLOW)} Tampilkan semua catatan")
        print(f"  {c('[2]', C.YELLOW)} Cari catatan (teks)")
        print(f"  {c('[3]', C.YELLOW)} Filter berdasarkan kategori")
        print(f"  {c('[4]', C.YELLOW)} Lihat catatan terbaru (5 terakhir)")
        print(f"  {c('[5]', C.YELLOW)} Statistik")
        print(f"  {c('[0]', C.RED  )} Keluar")
        print(hr('─', 60))

        pilihan = input(c("  Pilihan: ", C.BOLD)).strip()

        if pilihan == "1":
            show_all(col)
        elif pilihan == "2":
            show_search(col)
        elif pilihan == "3":
            show_by_category(col)
        elif pilihan == "4":
            show_recent(col)
        elif pilihan == "5":
            print_stats(col)
        elif pilihan == "0":
            print(c("\n  Sampai jumpa! 💕\n", C.MAGENTA, C.BOLD))
            break
        else:
            print(c("  Pilihan tidak valid.", C.RED))

# ── Fungsi tampilan ───────────────────────────────────────────
def show_all(col):
    notes = list(col.find().sort("_id", DESCENDING))
    if not notes:
        print(c("\n  Belum ada catatan tersimpan.", C.YELLOW))
        return
    print(f"\n{hr('═', 60, C.BLUE)}")
    print(c(f"  📝  SEMUA CATATAN  ({len(notes)} total)", C.BOLD, C.CYAN))
    print(hr('═', 60, C.BLUE))
    for i, note in enumerate(notes, 1):
        print_note(note, i)
    print(f"\n{hr('─', 60)}")

def show_recent(col, n=5):
    notes = list(col.find().sort("_id", DESCENDING).limit(n))
    if not notes:
        print(c("\n  Belum ada catatan tersimpan.", C.YELLOW))
        return
    print(f"\n{hr('═', 60, C.BLUE)}")
    print(c(f"  🕐  {n} CATATAN TERBARU", C.BOLD, C.CYAN))
    print(hr('═', 60, C.BLUE))
    for i, note in enumerate(notes, 1):
        print_note(note, i)
    print(f"\n{hr('─', 60)}")

def show_search(col):
    keyword = input(c("  Kata kunci: ", C.BOLD)).strip()
    if not keyword:
        print(c("  Kata kunci tidak boleh kosong.", C.RED))
        return
    notes = list(col.find(
        {"text": {"$regex": keyword, "$options": "i"}},
    ).sort("_id", DESCENDING))
    print(f"\n{hr('═', 60, C.BLUE)}")
    print(c(f"  🔍  HASIL PENCARIAN: \"{keyword}\"  ({len(notes)} ditemukan)",
            C.BOLD, C.CYAN))
    print(hr('═', 60, C.BLUE))
    if not notes:
        print(c(f"\n  Tidak ada catatan yang cocok dengan '{keyword}'.", C.YELLOW))
    else:
        for i, note in enumerate(notes, 1):
            print_note(note, i)
    print(f"\n{hr('─', 60)}")

def show_by_category(col):
    # Ambil daftar kategori unik
    cats = col.distinct("category")
    cats = [c for c in cats if c]
    if not cats:
        print(c("\n  Belum ada kategori tersimpan.", C.YELLOW))
        return

    print(c("\n  Kategori tersedia:", C.BOLD))
    for i, cat in enumerate(cats, 1):
        print(f"    {c(f'[{i}]', C.YELLOW)} {cat}")

    pilihan = input(c("  Pilih nomor kategori: ", C.BOLD)).strip()
    try:
        idx = int(pilihan) - 1
        selected = cats[idx]
    except (ValueError, IndexError):
        print(c("  Pilihan tidak valid.", C.RED))
        return

    notes = list(col.find({"category": selected}).sort("_id", DESCENDING))
    print(f"\n{hr('═', 60, C.BLUE)}")
    print(c(f"  🏷️  KATEGORI: {selected}  ({len(notes)} catatan)", C.BOLD, C.CYAN))
    print(hr('═', 60, C.BLUE))
    for i, note in enumerate(notes, 1):
        print_note(note, i)
    print(f"\n{hr('─', 60)}")

# ── Main ──────────────────────────────────────────────────────
def main():
    print(f"\n{hr('═', 60, C.BLUE)}")
    print(c("  💕  COUPLE PROFILE — MONGODB VIEWER", C.BOLD, C.CYAN))
    print(hr('═', 60, C.BLUE))
    print(f"  {c('URI :', C.DIM)} {MONGO_URI}")
    print(f"  {c('DB  :', C.DIM)} {DB_NAME}  »  {COL_NAME}")

    client = connect()
    col    = client[DB_NAME][COL_NAME]
    total  = col.count_documents({})

    print(f"  {c('✓ Terhubung!', C.GREEN, C.BOLD)}  "
          f"{c(f'{total} catatan ditemukan.', C.DIM)}")

    # Jika ada argumen CLI, jalankan langsung tanpa menu
    if len(sys.argv) > 1:
        arg = sys.argv[1].lower()
        if arg in ("all", "semua"):
            show_all(col)
        elif arg in ("recent", "baru"):
            show_recent(col)
        elif arg in ("stats", "statistik"):
            print_stats(col)
        else:
            show_search(col)
        client.close()
        return

    # Mode interaktif
    menu(col)
    client.close()

if __name__ == "__main__":
    main()