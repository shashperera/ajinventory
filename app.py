from flask import Flask, request, jsonify, send_from_directory
import sqlite3, json, subprocess, os, re

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "inventory.db")

MODEL = "llama3.2:3b"
DEFAULT_BRAND = "AJ Leather Shoes"

CODE_RE = re.compile(r"^AJ\d{3}$", re.IGNORECASE)
ALLOWED_TYPES = {"office", "casual"}

app = Flask(__name__, static_folder="static")


# ---------- DATABASE ----------
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS stock (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL,
        brand TEXT NOT NULL,
        shoe_type TEXT NOT NULL,
        size TEXT NOT NULL,
        qty INTEGER NOT NULL DEFAULT 0,
        note TEXT
    )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_code_size ON stock(code, size)")
    conn.commit()
    conn.close()


# ---------- DB OPERATIONS ----------
def add_stock(code, brand, shoe_type, size, qty, note):
    conn = db()
    cur = conn.cursor()
    cur.execute("SELECT id, qty FROM stock WHERE code=? AND size=?", (code, size))
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE stock SET qty=?, shoe_type=?, note=COALESCE(?, note) WHERE id=?",
            (row["qty"] + qty, shoe_type, note, row["id"])
        )
    else:
        cur.execute(
            "INSERT INTO stock(code, brand, shoe_type, size, qty, note) VALUES(?,?,?,?,?,?)",
            (code, brand, shoe_type, size, qty, note)
        )
    conn.commit()
    conn.close()


def set_stock(code, brand, shoe_type, size, qty, note):
    conn = db()
    cur = conn.cursor()
    cur.execute("DELETE FROM stock WHERE code=? AND size=?", (code, size))
    cur.execute(
        "INSERT INTO stock(code, brand, shoe_type, size, qty, note) VALUES(?,?,?,?,?,?)",
        (code, brand, shoe_type, size, qty, note)
    )
    conn.commit()
    conn.close()


def remove_stock(code, size, qty):
    conn = db()
    cur = conn.cursor()
    cur.execute("SELECT id, qty FROM stock WHERE code=? AND size=?", (code, size))
    row = cur.fetchone()
    if not row:
        conn.close()
        return False, "Item not found."
    new_qty = max(0, row["qty"] - qty)
    cur.execute("UPDATE stock SET qty=? WHERE id=?", (new_qty, row["id"]))
    conn.commit()
    conn.close()
    return True, f"Removed {qty}. New qty: {new_qty}"


def search_items(q):
    q = f"%{q}%"
    conn = db()
    cur = conn.cursor()
    cur.execute("""
        SELECT code, brand, shoe_type, size, qty, note
        FROM stock
        WHERE code LIKE ? OR shoe_type LIKE ? OR size LIKE ? OR note LIKE ?
        ORDER BY code, size
    """, (q, q, q, q))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def low_stock(threshold):
    conn = db()
    cur = conn.cursor()

    cur.execute("""
        SELECT code, shoe_type, size, qty
        FROM stock
        WHERE qty <= ?
        ORDER BY qty ASC
    """, (threshold,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def summary():
    conn = db()
    cur = conn.cursor()
    #Full summary
    cur.execute("SELECT COUNT(*) lines, SUM(qty) units FROM stock")
    total = cur.fetchone()

    # Summary by shoe type
    cur.execute("""
        SELECT shoe_type, COUNT(*) lines, SUM(qty) units
        FROM stock
        GROUP BY shoe_type
    """)
    by_type = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {
        "overall": {
            "lines": total["lines"] or 0,
            "units": total["units"] or 0
        },
        "by_type": by_type
    }

# ---------- LLM ----------
SYSTEM_PROMPT = f"""
You are an offline inventory chatbot for {DEFAULT_BRAND}.

Return ONLY valid JSON:

{{
  "intent": "add_stock|set_stock|remove_stock|search|low_stock|summary|help|unknown",
  "data": {{
    "code": "AJ035",
    "shoe_type": "office|casual",
    "size": "40",
    "qty": 10,
    "threshold": 5,
    "query": "AJ035",
    "note": "optional"
  }},
  "reply": "short message"
}}

Rules:
- Use CODE names only like AJ035
- shoe_type must be office or casual
- add/received/restock → add_stock
- set/change → set_stock
- sold/remove → remove_stock
"""


def call_llm(text):
    p = subprocess.run(
        ["ollama", "run", MODEL],
        input=f"{SYSTEM_PROMPT}\nUser: {text}\nAssistant:",
        text=True,
        capture_output=True
    )
    out = p.stdout.strip()
    try:
        return json.loads(out[out.find("{"):out.rfind("}")+1])
    except:
        return {"intent": "unknown", "data": {}, "reply": "Try again with code + size."}


# ---------- WEB ----------
@app.get("/")
def home():
    return send_from_directory("static", "index.html")


@app.post("/chat")
def chat():
    user = request.json.get("message", "").strip()
    parsed = call_llm(user)

    intent = parsed["intent"]
    d = parsed.get("data", {})
    reply = parsed.get("reply", "")
    results = None

    try:
        if intent == "add_stock":
            add_stock(d["code"], DEFAULT_BRAND, d["shoe_type"], d["size"], int(d["qty"]), d.get("note"))
            reply = reply or f"Added {d['qty']} to {d['code']}."

        elif intent == "set_stock":
            set_stock(d["code"], DEFAULT_BRAND, d["shoe_type"], d["size"], int(d["qty"]), d.get("note"))
            reply = reply or f"Set {d['code']} to {d['qty']}."

        elif intent == "remove_stock":
            ok, msg = remove_stock(d["code"], d["size"], int(d["qty"]))
            reply = reply or msg

        elif intent == "search":
            results = search_items(d.get("query", user))
            reply = reply or "Search results."

        elif intent == "low_stock":
            results = low_stock(int(d.get("threshold", 5)))
            reply = reply or "Low stock items."

        elif intent == "summary":
            results = summary()
            reply = reply or "Inventory summary."

        elif intent == "help":
            reply = (
                "Examples: "
                "add 10 AJ035 office size 40 | "
                "sold 2 AJ035 size 40 | "
                "low stock under 5 | "
                "search AJ035 | summary"
            )
        else:
            reply = "Try: add / sold / set / search / low stock / summary"

    except Exception as e:
        reply = f"Error: {e}"

    return jsonify({"reply": reply, "results": results})


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
