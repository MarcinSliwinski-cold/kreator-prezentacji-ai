import os, re, tempfile
import streamlit as st
from PIL import Image
from google import genai
from google.genai import types
import silnik, pamiec

st.set_page_config(page_title="Kreator Prezentacji AI STUDIO 4.0", page_icon="📊", layout="centered")
st.title("📊 Kreator Prezentacji AI STUDIO 4.0")
st.caption("5 Agentów AI • Pamięć długotrwała • Lektor PL • Dokumenty, Zdjęcia i Audio")

# Pasek boczny - Konfiguracja i Mozg AI
with st.sidebar:
    st.header("⚙️ Ustawienia")
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
        st.success("✅ Klucz API połączony z chmurą")
    except Exception:
        api_key = st.text_input("Klucz Google Gemini API:", value=pamiec.wczytaj_klucz_api(), type="password")

    
    st.divider()
    p = pamiec.wczytaj_pamiec()
    st.subheader(f"🧠 Mózg AI ({p.get('liczba_prezentacji', 0)} prezentacji)")
    with st.expander("Zobacz wyuczone zasady agentów"):
        for i, z in enumerate(p.get("zasady", []), 1):
            st.write(f"{i}. {z}")

# Glowny formularz
temat = st.text_input("Temat prezentacji:", placeholder="np. Przyszłość energetyki wiatrowej w Polsce")

szablony = {
    "Własne wytyczne": "",
    "Pitch dla inwestorów": "Grupa docelowa: inwestorzy. Skup się na problemie rynkowym, przewadze konkurencyjnej, skali wzrostu i liczbach ROI.",
    "Raport dla zarządu": "Grupa docelowa: zarząd. Podaj kluczowe wnioski biznesowe, ryzyka, rekomendacje działań i twarde dane.",
    "Wykład / Szkolenie": "Grupa docelowa: uczestnicy szkolenia. Wyjaśniaj pojęcia na prostych analogiach, dodaj ciekawostki i podsumowania.",
    "Prezentacja sprzedażowa": "Grupa docelowa: klienci B2B. Skup się na korzyściach, oszczędności czasu i kosztów oraz wezwaniu do działania."
}

col_b1, col_b2 = st.columns([1, 2])
with col_b1:
    wybrany_brief = st.selectbox("Szybki szablon:", list(szablony.keys()))
with col_b2:
    wytyczne = st.text_area("Wytyczne / Instrukcja reżyserska:", value=szablony[wybrany_brief], height=80)

c1, c2, c3 = st.columns(3)
with c1:
    ile_slajdow = st.slider("Liczba slajdów:", 4, 12, 6)
with c2:
    motyw = st.selectbox("Motyw:", ["Auto (Dobierz AI)", "Ciemny Nowoczesny", "Jasny Biznesowy", "Akademicki Klasyczny", "Eko i Natura"])
with c3:
    lektor = st.selectbox("Lektor AI:", ["Zofia (Damski PL)", "Brak"])

f1, f2 = st.columns(2)
with f1:
    plik_zrodlowy = st.file_uploader("Materiał źródłowy (PDF, DOCX, TXT, Zdjęcie, Audio):", type=["pdf", "docx", "txt", "png", "jpg", "jpeg", "webp", "mp3", "wav", "m4a"])
with f2:
    plik_logo = st.file_uploader("Własne logo (PNG / JPG):", type=["png", "jpg", "jpeg"])

szukaj_online = st.checkbox("Przeszukaj internet w poszukiwaniu aktualnych danych", value=True)
import time

def zapytaj_ai(client, contents, config=None):
    modele = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
    ostatni_blad = None
    for proba in range(5):
        try:
            return client.models.generate_content(model=modele[proba % 2], contents=contents, config=config)
        except Exception as e:
            ostatni_blad = e
            if any(k in str(e).lower() for k in ["503", "429", "overloaded", "unavailable"]):
                st.toast(f"Serwer chwilowo zajęty – ponawiam próbę ({proba + 1}/5)...")
                time.sleep(3)
            else:
                raise e
    raise ostatni_blad

if st.button("🚀 Generuj prezentację STUDIO 4.0", type="primary", use_container_width=True):
    if not api_key:
        st.error("Wpisz klucz Google Gemini API w panelu po lewej stronie!")
    elif not temat and not plik_zrodlowy:
        st.warning("Wpisz temat lub wgraj materiał źródłowy!")
    else:
        temat_roboczy = temat or os.path.splitext(plik_zrodlowy.name)[0]
        with st.status("Agenci AI pracują nad prezentacją...", expanded=True) as status:
            try:
                client = genai.Client(api_key=api_key)
                doswiadczenie = pamiec.pobierz_tekst_zasad()
                brief_txt = f"WYTYCZNE: {wytyczne}" if wytyczne else ""
                mat = ""
                zalacznik = None
                tmp_dir = tempfile.mkdtemp()

                if plik_zrodlowy:
                    sciezka_tmp = os.path.join(tmp_dir, plik_zrodlowy.name)
                    with open(sciezka_tmp, "wb") as f:
                        f.write(plik_zrodlowy.getbuffer())
                    ext = os.path.splitext(plik_zrodlowy.name)[1].lower()
                    if ext in [".pdf", ".docx", ".txt"]:
                        st.write("📄 Odczytuję dokument...")
                        mat += "DOKUMENT:\n" + silnik.wczytaj_tekst_z_pliku(sciezka_tmp) + "\n\n"
                    elif ext in [".png", ".jpg", ".jpeg", ".webp"]:
                        st.write("🖼️ Analizuję obraz...")
                        zalacznik = Image.open(sciezka_tmp)
                    elif ext in [".mp3", ".wav", ".m4a"]:
                        st.write("🎙️ Odsłuchuję nagranie...")
                        zalacznik = client.files.upload(file=sciezka_tmp)

                sciezka_logo_tmp = ""
                if plik_logo:
                    sciezka_logo_tmp = os.path.join(tmp_dir, plik_logo.name)
                    with open(sciezka_logo_tmp, "wb") as f:
                        f.write(plik_logo.getbuffer())

                if szukaj_online:
                    st.write("🌐 Agent-Researcher przeszukuje internet...")
                    mat += "INTERNET:\n" + silnik.szukaj_w_internecie(f"{temat_roboczy} dane statystyki fakty")

                st.write("🧠 Agent-Strateg układa fabułę...")
                p_strat = f"Jesteś mistrzem storytellingu. Temat: '{temat_roboczy}'. {brief_txt}. {doswiadczenie}. Wygeneruj plan na {ile_slajdow} slajdów. Materiały: {mat}"
                r_strat = client.models.generate_content(model="gemini-3.5-flash-lite", contents=[zalacznik, p_strat] if zalacznik else p_strat)

                st.write("🎨 Dyrektor Kreatywny projektuje slajdy i czcionki...")
                p_plan = f"Jesteś Dyrektorem Kreatywnym. Temat: '{temat_roboczy}' ({ile_slajdow} slajdów). {brief_txt}. {doswiadczenie}. Plan: {r_strat.text}. Materiały: {mat}. ZASADY: 1) Dobierz DWIE różne czcionki. 2) Używaj układów: cytat, os_czasu, karty_3, karty_2, wykres_i_wnioski, wielka_liczba, zdjecie_i_tekst. 3) Opisy kart po 25-35 słów. 4) W notatki_prelegenta napisz tekst dla lektora."
                r1 = client.models.generate_content(model="gemini-3.5-flash-lite", contents=[zalacznik, p_plan] if zalacznik else p_plan, config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=silnik.PrezentacjaPro))
                szkic = silnik.PrezentacjaPro.model_validate_json(r1.text)

                st.write("✍️ Agent-Polonista dopracowuje styl i gramatykę...")
                p_pol = f"Jesteś profesorem języka polskiego. Popraw w poniższym JSON błędy gramatyczne, odmiany i interpunkcję. Zachowaj parę czcionek i {ile_slajdow} slajdów: {szkic.model_dump_json()}"
                r2 = client.models.generate_content(model="gemini-3.5-flash-lite", contents=p_pol, config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=silnik.PrezentacjaPro))
                dane = silnik.PrezentacjaPro.model_validate_json(r2.text)

                st.write("🎬 Nagrywanie lektora i składanie pliku PowerPoint...")
                nazwa = re.sub(r'[^a-zA-Z0-9_-]', '_', temat_roboczy).strip('_') or "prezentacja"
                sciezka_pptx = os.path.join(tmp_dir, f"{nazwa[:30]}_STUDIO4.pptx")
                silnik.zbuduj_pptx(dane, sciezka_pptx, temat_roboczy, motyw, sciezka_logo_tmp, lektor, False)

                r_aud = client.models.generate_content(model="gemini-3.5-flash-lite", contents=f"Sformułuj JEDNĄ krótką złotą zasadę (max 15 słów) na przyszłość po analizie tej prezentacji: {dane.model_dump_json()[:3000]}")
                pamiec.aktualizuj_pamiec_po_lekcji(r_aud.text.strip().replace('"', ''))

                with open(sciezka_pptx, "rb") as f:
                    st.session_state["gotowy_plik"] = f.read()
                    st.session_state["nazwa_pliku"] = f"{nazwa[:30]}_STUDIO4.pptx"

                status.update(label="✅ Prezentacja gotowa!", state="complete", expanded=False)
            except Exception as e:
                st.error(f"Wystąpił błąd: {e}")

if "gotowy_plik" in st.session_state:
    st.success("Prezentacja została wygenerowana! Możesz ją pobrać poniżej na dowolne urządzenie:")
    st.download_button(
        label="📥 Pobierz prezentację PowerPoint (.pptx)",
        data=st.session_state["gotowy_plik"],
        file_name=st.session_state["nazwa_pliku"],
        mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        use_container_width=True
    )
    uwaga = st.text_input("💡 Wpisz uwagę, czego agenci mają się nauczyć na przyszłość (opcjonalnie):")
    if st.button("Zapisz uwagę w Mózgu AI") and uwaga:
        pamiec.aktualizuj_pamiec_po_lekcji(f"Wskazówka użytkownika: {uwaga}", ocena=uwaga)
        st.toast("Zapisano nową zasadę w pamięci agentów!")
