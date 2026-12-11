"""API testlari (qora quti): server HTTP orqali tekshiriladi."""
import http.client, json, re, threading
from http.server import ThreadingHTTPServer
import pytest, server


@pytest.fixture()
def port(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB", str(tmp_path / "t.db"))
    server.init()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown(); srv.server_close()


def call(port, method, path, body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    c.request(method, path, None if body is None else json.dumps(body),
              {"Content-Type": "application/json"})
    r = c.getresponse()
    return r.status, r.headers, r.read()


def mem(text="Bobomni esladim", mood="Faxr", date="2026-11-27"):
    return {"name": "Ali", "mood": mood, "text": text, "date": date}


def test_health(port):
    assert call(port, "GET", "/api/health")[0] == 200


def test_notogri_yol_404(port):
    assert call(port, "GET", "/api/yoq")[0] == 404


def test_xavfsizlik_sarlavhasi(port):
    assert call(port, "GET", "/api/health")[1]["X-Content-Type-Options"] == "nosniff"


def test_xotira_post_201(port):
    assert call(port, "POST", "/api/memories", mem())[0] == 201


def test_xotira_post_qisqa_400(port):
    assert call(port, "POST", "/api/memories", mem("qisqa"))[0] == 400


def test_content_length_notogri_javob_beradi(port):          # NUQSON-1
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    c.putrequest("POST", "/api/memories")
    c.putheader("Content-Length", "abc")
    c.endheaders()
    assert c.getresponse().status in (400, 413)


def test_xotira_sanasi_notogri_bolsa_bugungi_sana(port):      # NUQSON-2
    call(port, "POST", "/api/memories", mem(date="abc"))
    with server.conn() as c:
        created = c.execute("SELECT created FROM memories").fetchone()[0]
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", created)


def test_put_notogri_tuygu_400(port):                         # NUQSON-3
    p = {"prices": {"A": 1}, "orders": [], "sessions": [], "memories": [mem(mood="Xafa")]}
    assert call(port, "PUT", "/api/state", p)[0] == 400


def test_put_togri_xotira_saqlanadi(port):
    p = {"prices": {"A": 1}, "orders": [], "sessions": [], "memories": [mem()]}
    assert call(port, "PUT", "/api/state", p)[0] == 200
    assert json.loads(call(port, "GET", "/api/state")[2])["memories"][0]["mood"] == "Faxr"
