-- Muzey ma’lumotlar bazasi (SQLite). server.py ishga tushganda avtomatik yaratiladi.
CREATE TABLE IF NOT EXISTS prices(
  category TEXT PRIMARY KEY,
  price    INTEGER NOT NULL CHECK(price >= 0));
CREATE TABLE IF NOT EXISTS orders(
  id         TEXT PRIMARY KEY,
  visit_date TEXT NOT NULL,
  persons    INTEGER NOT NULL CHECK(persons > 0),
  amount     INTEGER NOT NULL CHECK(amount >= 0),
  phone      TEXT,
  status     TEXT NOT NULL CHECK(status IN ('To‘langan','Kutilmoqda','To‘lanmagan','Bekor qilindi')),
  channel    TEXT,
  provider   TEXT,
  ref        TEXT,
  used       INTEGER NOT NULL DEFAULT 0,
  created    INTEGER,
  items      TEXT);
CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(visit_date, status);
CREATE TABLE IF NOT EXISTS sessions(
  id         INTEGER PRIMARY KEY,
  visit_date TEXT NOT NULL,
  time       TEXT NOT NULL,
  lang       TEXT NOT NULL,
  cap        INTEGER NOT NULL CHECK(cap >= 1));
CREATE TABLE IF NOT EXISTS bookings(
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  visitor    TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS memories(
  id      INTEGER PRIMARY KEY AUTOINCREMENT,
  author  TEXT,
  mood    TEXT NOT NULL,
  body    TEXT NOT NULL CHECK(length(body) >= 10),
  created TEXT);
