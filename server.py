#!/usr/bin/env python3
"""Muzey backend: Python (standart kutubxona) + SQLite.
Ishga tushirish:  python server.py   ->  http://127.0.0.1:8000
"""
import datetime, json, os, sqlite3, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "muzey.db")
MAX_BODY = 1_000_000
MOODS = ("Faxr", "Hayrat", "Sog‘inch", "Ilhom")


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init():
    with conn() as c, open(os.path.join(HERE, "schema.sql"), encoding="utf-8") as f:
        c.executescript(f.read())


def get_state():
    with conn() as c:
        prices = {r["category"]: r["price"] for r in c.execute("SELECT * FROM prices")}
        if not prices:
            return {}
        orders = [dict(id=r["id"], date=r["visit_date"], count=r["persons"], amount=r["amount"],
                       phone=r["phone"], status=r["status"], channel=r["channel"],
                       provider=r["provider"], ref=r["ref"], used=bool(r["used"]),
                       created=r["created"], items=json.loads(r["items"] or "{}"))
                  for r in c.execute("SELECT * FROM orders ORDER BY created")]
        sessions = []
        for r in c.execute("SELECT * FROM sessions ORDER BY id"):
            booked = [b["visitor"] for b in
                      c.execute("SELECT visitor FROM bookings WHERE session_id=?", (r["id"],))]
            sessions.append(dict(id=r["id"], date=r["visit_date"], time=r["time"],
                                 lang=r["lang"], cap=r["cap"], booked=booked))
        memories = [dict(name=r["author"], mood=r["mood"], text=r["body"], date=r["created"])
                    for r in c.execute("SELECT * FROM memories ORDER BY id")]
        return dict(prices=prices, orders=orders, sessions=sessions, memories=memories, seed={})


def put_state(d):
    if not isinstance(d, dict) or not isinstance(d.get("prices"), dict):
        raise ValueError("prices maydoni kerak")
    with conn() as c:  # xato bo‘lsa, butun o‘zgarish bekor qilinadi (rollback)
        for t in ("bookings", "sessions", "orders", "prices", "memories"):
            c.execute("DELETE FROM " + t)
        c.executemany("INSERT INTO prices VALUES (?,?)",
                      [(k, int(v)) for k, v in d["prices"].items()])
        c.executemany(
            "INSERT INTO orders(id,visit_date,persons,amount,phone,status,channel,provider,ref,used,created,items)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            [(o["id"], o["date"], int(o["count"]), int(o["amount"]), o.get("phone", ""), o["status"],
              o.get("channel"), o.get("provider"), o.get("ref"), 1 if o.get("used") else 0,
              o.get("created"), json.dumps(o.get("items", {}), ensure_ascii=False))
             for o in d.get("orders", [])])
        for s in d.get("sessions", []):
            c.execute("INSERT INTO sessions(id,visit_date,time,lang,cap) VALUES (?,?,?,?,?)",
                      (int(s["id"]), s["date"], s["time"], s["lang"], int(s["cap"])))
            c.executemany("INSERT INTO bookings(session_id,visitor) VALUES (?,?)",
                          [(int(s["id"]), str(v)) for v in s.get("booked", [])])
        c.executemany("INSERT INTO memories(author,mood,body,created) VALUES (?,?,?,?)",
                      [clean_memory(m) for m in d.get("memories", [])])


def _iso_date(v):
    """Sana YYYY-MM-DD bo‘lmasa, bugungi sana olinadi."""
    try:
        return datetime.date.fromisoformat(str(v)[:10]).isoformat()
    except ValueError:
        return datetime.date.today().isoformat()


def clean_memory(d):
    """Xotirani tekshiradi va (author, mood, body, created) qaytaradi."""
    if not isinstance(d, dict):
        raise ValueError("noto‘g‘ri so‘rov")
    mood, text = d.get("mood"), str(d.get("text", "")).strip()
    if mood not in MOODS:
        raise ValueError("tuyg‘u noto‘g‘ri")
    if not 10 <= len(text) <= 600:
        raise ValueError("matn 10–600 belgi bo‘lishi kerak")
    return (str(d.get("name", ""))[:40], mood, text, _iso_date(d.get("date")))


def add_memory(d):
    """Yangi xotirani tekshirib, SQL ga parametrli so‘rov bilan yozadi."""
    row = clean_memory(d)
    with conn() as c:
        c.execute("INSERT INTO memories(author,mood,body,created) VALUES (?,?,?,?)", row)


def stats(period):
    n = 7 if period == "m" else 10   # oy (YYYY-MM) yoki kun (YYYY-MM-DD)
    sql = ("SELECT substr(visit_date,1,%d) AS period, COUNT(*) AS orders, SUM(persons) AS tickets,"
           " SUM(CASE WHEN used THEN persons ELSE 0 END) AS visited, SUM(amount) AS revenue"
           " FROM orders WHERE status='To‘langan' GROUP BY period ORDER BY period" % n)
    with conn() as c:
        return [dict(r) for r in c.execute(sql)]


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        raw = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _length(self):
        """Content-Length ni xavfsiz o‘qiydi; noto‘g‘ri bo‘lsa -1 qaytaradi."""
        try:
            return int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return -1

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/muzey.html"):
            with open(os.path.join(HERE, "muzey.html"), "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        if u.path == "/api/state":
            return self._send(200, get_state())
        if u.path == "/api/stats":
            return self._send(200, stats(parse_qs(u.query).get("period", ["d"])[0]))
        if u.path == "/api/health":
            return self._send(200, {"ok": True})
        self._send(404, {"error": "topilmadi"})

    def do_POST(self):
        if urlparse(self.path).path != "/api/memories":
            return self._send(404, {"error": "topilmadi"})
        n = self._length()
        if not 0 < n <= 10_000:
            return self._send(413, {"error": "so‘rov hajmi noto‘g‘ri"})
        try:
            add_memory(json.loads(self.rfile.read(n)))
            self._send(201, {"ok": True})
        except (ValueError, TypeError, sqlite3.Error) as e:
            self._send(400, {"error": str(e)})

    def do_PUT(self):
        if urlparse(self.path).path != "/api/state":
            return self._send(404, {"error": "topilmadi"})
        n = self._length()
        if not 0 < n <= MAX_BODY:
            return self._send(413, {"error": "so‘rov hajmi noto‘g‘ri"})
        try:
            put_state(json.loads(self.rfile.read(n)))
            self._send(200, {"ok": True})
        except (ValueError, KeyError, TypeError, sqlite3.Error) as e:
            self._send(400, {"error": str(e)})

    def log_message(self, *a):
        pass


def lan_ip():
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as x:
            x.connect(("10.255.255.255", 1))
            return x.getsockname()[0]
    except OSError:
        return "kompyuter-IP"


if __name__ == "__main__":
    # Faqat shu kompyuterda:  python server.py
    # Telefondan ham ochish:  python server.py --lan   (bir xil Wi-Fi kerak)
    lan = "--lan" in sys.argv
    host, port = ("0.0.0.0" if lan else "127.0.0.1"), 8000
    init()
    print("Kompyuterda:  http://127.0.0.1:%d" % port)
    if lan:
        print("Telefonda:    http://%s:%d" % (lan_ip(), port))
        print("Diqqat: server tarmoqdagi hamma qurilmaga ochiq — faqat ishonchli Wi-Fi da ishlating.")
    print("(to‘xtatish: Ctrl+C)")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
