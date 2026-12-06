import json
import os

PLIK_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
PLIK_PAMIECI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pamiec_agentow.json")

DOMYSLNE_ZASADY = [
    "Unikaj ogolnikow - na kazdym slajdzie podawaj konkretne liczby, przyklady lub mechanizmy.",
    "Tytuly slajdow maja intrygowac lub stawiac teze, zamiast uzywac nudnych naglowkow typu Wprowadzenie.",
    "Utrzymuj roznorodnosc ukladow - przeplataj kafelki, cytaty, wielkie liczby, wykresy i zdjecia."
]

def wczytaj_klucz_api() -> str:
    if os.path.exists(PLIK_CONFIG):
        try:
            with open(PLIK_CONFIG, "r", encoding="utf-8") as f:
                return json.load(f).get("api_key", "")
        except Exception:
            pass
    return ""

def zapisz_klucz_api(klucz: str):
    try:
        with open(PLIK_CONFIG, "w", encoding="utf-8") as f:
            json.dump({"api_key": klucz.strip()}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def wczytaj_pamiec() -> dict:
    if os.path.exists(PLIK_PAMIECI):
        try:
            with open(PLIK_PAMIECI, "r", encoding="utf-8") as f:
                dane = json.load(f)
                if "zasady" in dane:
                    return dane
        except Exception:
            pass
    return {"liczba_prezentacji": 0, "zasady": list(DOMYSLNE_ZASADY), "historia_ocen": []}

def zapisz_pamiec(dane: dict):
    try:
        with open(PLIK_PAMIECI, "w", encoding="utf-8") as f:
            json.dump(dane, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def pobierz_tekst_zasad() -> str:
    p = wczytaj_pamiec()
    lista = "\n".join(f"- {z}" for z in p.get("zasady", []))
    return f"WYUCZONE ZASADY Z POPRZEDNICH {p.get('liczba_prezentacji', 0)} PREZENTACJI:\n{lista}"

def aktualizuj_pamiec_po_lekcji(nowa_lekcja: str, ocena: str = ""):
    p = wczytaj_pamiec()
    p["liczba_prezentacji"] = p.get("liczba_prezentacji", 0) + 1
    if ocena:
        p.setdefault("historia_ocen", []).append(ocena)
    if nowa_lekcja and nowa_lekcja.strip():
        zasady = p.get("zasady", [])
        zasady.append(nowa_lekcja.strip())
        # Zachowaj 12 najwazniejszych i najnowszych zasad, aby prompt nie byl przeladowany
        p["zasady"] = zasady[-12:]
    zapisz_pamiec(p)
