"""
update_data.py — récupère les données de marché et écrit data.json.

Lancé automatiquement par GitHub Actions (.github/workflows/update.yml).
La page index.html lit data.json et affiche tout.

Règle : on n'invente jamais un chiffre. Si une source plante, on garde
l'ancienne valeur et on la marque "STALE".
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import feedparser
import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data.json"
NOW = datetime.now(timezone.utc)

# ─────────────────────────────────────────────────────────────
# 1. L'UNIVERS : symbole affiché → (ticker Yahoo, nom, groupe, décimales)
#    Pour ajouter un instrument, ajoute juste une ligne ici.
# ─────────────────────────────────────────────────────────────
UNIVERSE = {
    # FX G10
    "EURUSD": ("EURUSD=X", "Euro / Dollar",         "FX G10", 4),
    "USDJPY": ("JPY=X",    "Dollar / Yen",          "FX G10", 2),
    "GBPUSD": ("GBPUSD=X", "Livre / Dollar",        "FX G10", 4),
    "AUDUSD": ("AUDUSD=X", "Aussie / Dollar",       "FX G10", 4),
    "USDCHF": ("CHF=X",    "Dollar / Franc suisse", "FX G10", 4),
    "USDCAD": ("CAD=X",    "Dollar / Loonie",       "FX G10", 4),
    "EURJPY": ("EURJPY=X", "Euro / Yen",            "FX G10", 2),
    "DXY":    ("DX-Y.NYB", "Dollar Index",          "FX G10", 2),
    # FX Asie
    "USDSGD": ("SGD=X",    "Dollar / Dollar SG",    "FX Asie", 4),
    "USDHKD": ("HKD=X",    "Dollar / Dollar HK",    "FX Asie", 4),
    "USDCNH": ("CNH=X",    "Dollar / Yuan offshore","FX Asie", 4),
    "USDKRW": ("KRW=X",    "Dollar / Won",          "FX Asie", 1),
    "USDINR": ("INR=X",    "Dollar / Roupie",       "FX Asie", 2),
    # Actions Asie-Pacifique
    "STI":    ("^STI",      "Straits Times",        "Actions Asie", 2),
    "HSI":    ("^HSI",      "Hang Seng",            "Actions Asie", 2),
    "N225":   ("^N225",     "Nikkei 225",           "Actions Asie", 2),
    "SHCOMP": ("000001.SS", "Shanghai Composite",   "Actions Asie", 2),
    "KOSPI":  ("^KS11",     "KOSPI",                "Actions Asie", 2),
    "AS51":   ("^AXJO",     "ASX 200",              "Actions Asie", 2),
    # Actions US / Europe
    "SPX":    ("^GSPC",     "S&P 500",              "Actions US/EU", 2),
    "NDX":    ("^NDX",      "Nasdaq 100",           "Actions US/EU", 2),
    "SX5E":   ("^STOXX50E", "Euro Stoxx 50",        "Actions US/EU", 2),
    "CAC":    ("^FCHI",     "CAC 40",               "Actions US/EU", 2),
    "DAX":    ("^GDAXI",    "DAX",                  "Actions US/EU", 2),
    "UKX":    ("^FTSE",     "FTSE 100",             "Actions US/EU", 2),
    "VIX":    ("^VIX",      "Volatilité S&P",       "Actions US/EU", 2),
    # Taux US (rendements en %)
    "US3M":   ("^IRX",      "T-Bill 3 mois",        "Taux US", 3),
    "US5Y":   ("^FVX",      "Treasury 5 ans",       "Taux US", 3),
    "US10Y":  ("^TNX",      "Treasury 10 ans",      "Taux US", 3),
    "US30Y":  ("^TYX",      "Treasury 30 ans",      "Taux US", 3),
    # Matières premières & crypto
    "XAU":    ("GC=F",      "Or",                   "Commos & Crypto", 2),
    "BRENT":  ("BZ=F",      "Pétrole Brent",        "Commos & Crypto", 2),
    "WTI":    ("CL=F",      "Pétrole WTI",          "Commos & Crypto", 2),
    "HG":     ("HG=F",      "Cuivre",               "Commos & Crypto", 3),
    "BTC":    ("BTC-USD",   "Bitcoin",              "Commos & Crypto", 0),
}

# Courbe des taux US : symbole → maturité en années (pour le graphique)
CURVE = {"US3M": 0.25, "US5Y": 5, "US10Y": 10, "US30Y": 30}

NEWS_FEEDS = {
    "CNBC Markets": "https://www.cnbc.com/id/15839069/device/rss/rss.html",
    "BBC Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "Le Monde Éco": "https://www.lemonde.fr/economie/rss_full.xml",
}


def load_previous() -> dict:
    """Relit l'ancien data.json (pour garder les valeurs si une source plante)."""
    try:
        return json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        return {}


def fetch_quotes(previous: dict) -> dict:
    """Télécharge 1 mois d'historique journalier pour tout l'univers d'un coup."""
    tickers = [v[0] for v in UNIVERSE.values()]
    data = yf.download(tickers, period="1mo", interval="1d",
                       group_by="ticker", progress=False, threads=True)
    out = {}
    for sym, (yahoo, name, group, dec) in UNIVERSE.items():
        base = {"name": name, "group": group, "dec": dec, "src": f"Yahoo Finance ({yahoo})"}
        try:
            try:
                closes = data[yahoo]["Close"].dropna()
            except Exception:
                closes = []
            if len(closes) < 2:  # 2e essai : ticker par ticker (Yahoo rate parfois le lot)
                closes = yf.Ticker(yahoo).history(period="1mo", interval="1d")["Close"].dropna()
            if len(closes) < 2:
                raise ValueError("pas assez de données")
            last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
            out[sym] = {
                **base,
                "p": round(last, 6),
                "prev": round(prev, 6),
                "chg": round(last - prev, 6),
                "pct": round((last / prev - 1) * 100, 2),
                "ts": closes.index[-1].strftime("%Y-%m-%d"),
                "st": "OK",
                "h": [round(float(x), 6) for x in closes.tolist()],  # historique pour la sparkline
            }
        except Exception as e:
            old = previous.get("quotes", {}).get(sym)
            if old:
                out[sym] = {**old, "st": "STALE"}
            else:
                out[sym] = {**base, "p": None, "st": "ERR", "err": str(e)[:80]}
    return out


def fetch_news() -> list:
    items = []
    for src, url in NEWS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            for e in feed.entries[:12]:
                t = e.get("published_parsed") or e.get("updated_parsed")
                ts = datetime(*t[:6], tzinfo=timezone.utc).isoformat() if t else None
                items.append({"title": e.get("title", "").strip(), "url": e.get("link"),
                              "src": src, "ts": ts})
        except Exception:
            pass  # une source qui plante ne casse pas les autres
    items.sort(key=lambda x: x["ts"] or "", reverse=True)
    return items[:40]


def main():
    previous = load_previous()
    quotes = fetch_quotes(previous)
    news = fetch_news() or previous.get("news", [])
    payload = {
        "generated_at": NOW.isoformat(timespec="seconds"),
        "quotes": quotes,
        "curve": [{"sym": s, "years": y} for s, y in CURVE.items()],
        "news": news,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = sum(1 for q in quotes.values() if q.get("st") == "OK")
    print(f"data.json écrit — {ok}/{len(quotes)} instruments OK, {len(news)} news")


if __name__ == "__main__":
    main()
