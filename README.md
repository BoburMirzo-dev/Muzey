# Muzey — meros, xotira va hissiyot

Muzey chiptalari, ekskursiya, xotira daftari va yaqindagi muzeylar uchun veb-loyiha.
Interfeys: `muzey.html`. Server: Python (standart kutubxona) + SQLite.

## Ishga tushirish
```
python server.py            # http://127.0.0.1:8000
python server.py --lan      # telefondan ochish (bir xil Wi-Fi)
```

## Testlar
```
pip install -r requirements.txt
python -m pytest -v
python -m coverage run --branch -m pytest
python -m coverage report -m
```
