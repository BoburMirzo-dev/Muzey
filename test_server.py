"""Muzey serveri uchun unit testlar (oq quti, pytest)."""
import pytest, server


@pytest.fixture(autouse=True)
def tmpdb(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "DB", str(tmp_path / "t.db"))
    server.init()


def mem(text="Bobomni esladim", mood="Faxr"):
    return {"name": "Ali", "mood": mood, "text": text, "date": "2026-11-27"}


def count():
    with server.conn() as c:
        return c.execute("SELECT COUNT(*) FROM memories").fetchone()[0]


def order(i, st="To‘langan", n=2):
    return {"id": i, "date": "2026-12-01", "count": n, "amount": 100, "status": st}


def test_xotira_togri_yoziladi():
    server.add_memory(mem()); assert count() == 1


@pytest.mark.parametrize("n,ok", [(9, False), (10, True), (600, True), (601, False)])
def test_xotira_uzunligi_chegarasi(n, ok):
    if ok:
        server.add_memory(mem("a" * n)); assert count() == 1
    else:
        with pytest.raises(ValueError): server.add_memory(mem("a" * n))


def test_notogri_tuygu_rad_etiladi():
    with pytest.raises(ValueError): server.add_memory(mem(mood="Xafa"))


def test_sql_inyeksiya_matn_sifatida_saqlanadi():
    server.add_memory(mem("x'); DROP TABLE memories;--")); assert count() == 1


def test_dict_bolmagan_kirish_rad_etiladi():
    with pytest.raises(ValueError): server.add_memory("matn")


def test_holat_yozish_va_oqish():
    server.put_state({"prices": {"Kattalar": 40000}, "orders": [order("MZ-1")]})
    s = server.get_state()
    assert s["prices"] == {"Kattalar": 40000} and s["orders"][0]["count"] == 2


def test_xato_holat_rollback_qiladi():
    server.put_state({"prices": {"A": 1}})
    with pytest.raises(Exception):
        server.put_state({"prices": {"B": 2}, "orders": [order("X", n=0)]})
    assert server.get_state()["prices"] == {"A": 1}


def test_statistika_faqat_tolanganlarni_sanaydi():
    server.put_state({"prices": {"A": 1}, "orders": [order("1"), order("2", "Bekor qilindi")]})
    r = server.stats("m"); assert r[0]["orders"] == 1 and r[0]["revenue"] == 100
