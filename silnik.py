import io, os, subprocess, docx, pypdf, requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ddgs import DDGS
from PIL import Image, ImageOps
from pydantic import BaseModel, Field
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

class StylPrezentacji(BaseModel):
    czcionka_naglowkow: str = Field(description="Wyrazista czcionka: Georgia, Trebuchet MS, Palatino Linotype, Arial Black lub Segoe UI")
    czcionka_tekstu: str = Field(description="Czytelna czcionka: Segoe UI, Calibri, Verdana lub Tahoma")
    kolor_tla_hex: str
    kolor_karty_hex: str
    kolor_tytulu_hex: str
    kolor_tekstu_hex: str
    kolor_akcentu_hex: str

class DaneWykresu(BaseModel):
    tytul_wykresu: str
    typ: str = Field(description="'slupkowy' lub 'kolowy'")
    etykiety: list[str]
    wartosci: list[float]

class Karta(BaseModel):
    naglowek_karty: str
    opis_karty: str

class SlajdPro(BaseModel):
    tytul: str
    podtytul_slajdu: str
    uklad: str = Field(description="'karty_3', 'karty_2', 'wykres_i_wnioski', 'wielka_liczba', 'os_czasu', 'cytat', 'zdjecie_i_tekst'")
    karty: list[Karta] = Field(default=[])
    wielka_liczba: str = Field(default="")
    opis_liczby: str = Field(default="")
    cytat_tekst: str = Field(default="")
    cytat_autor: str = Field(default="")
    wykres: DaneWykresu | None = Field(default=None)
    wnioski_do_wykresu: list[str] = Field(default=[])
    haslo_zdjecia: str = Field(default="")
    notatki_prelegenta: str

class PrezentacjaPro(BaseModel):
    tytul_glowny: str
    podtytul: str
    styl: StylPrezentacji
    slajdy: list[SlajdPro]

MOTYWY_PREDEFINIOWANE = {
    "Ciemny Nowoczesny": StylPrezentacji(czcionka_naglowkow="Trebuchet MS", czcionka_tekstu="Segoe UI", kolor_tla_hex="#0F172A", kolor_karty_hex="#1E293B", kolor_tytulu_hex="#F8FAFC", kolor_tekstu_hex="#CBD5E1", kolor_akcentu_hex="#38BDF8"),
    "Jasny Biznesowy": StylPrezentacji(czcionka_naglowkow="Georgia", czcionka_tekstu="Calibri", kolor_tla_hex="#F8FAFC", kolor_karty_hex="#FFFFFF", kolor_tytulu_hex="#0F172A", kolor_tekstu_hex="#334155", kolor_akcentu_hex="#2563EB"),
    "Akademicki Klasyczny": StylPrezentacji(czcionka_naglowkow="Palatino Linotype", czcionka_tekstu="Georgia", kolor_tla_hex="#FAF8F5", kolor_karty_hex="#FFFFFF", kolor_tytulu_hex="#4A151B", kolor_tekstu_hex="#292524", kolor_akcentu_hex="#991B1B"),
    "Eko i Natura": StylPrezentacji(czcionka_naglowkow="Trebuchet MS", czcionka_tekstu="Verdana", kolor_tla_hex="#06281E", kolor_karty_hex="#0D3B2E", kolor_tytulu_hex="#ECFDF5", kolor_tekstu_hex="#A7F3D0", kolor_akcentu_hex="#10B981"),
}

def generuj_lektor_wav(tekst: str, sciezka_audio: str, glos_wybor: str) -> bool:
    if not tekst or not tekst.strip() or glos_wybor == "Brak":
        return False
    try:
        from gtts import gTTS
        tts = gTTS(text=tekst.strip(), lang="pl")
        tts.save(sciezka_audio)
        return os.path.exists(sciezka_audio) and os.path.getsize(sciezka_audio) > 100
    except Exception:
        return False

def wczytaj_tekst_z_pliku(sciezka: str) -> str:
    ext = os.path.splitext(sciezka)[1].lower()
    tekst = ""
    try:
        if ext == ".pdf":
            reader = pypdf.PdfReader(sciezka)
            for page in reader.pages[:25]: tekst += (page.extract_text() or "") + "\n"
        elif ext == ".docx":
            doc = docx.Document(sciezka)
            tekst = "\n".join(p.text for p in doc.paragraphs)
        else:
            with open(sciezka, "r", encoding="utf-8", errors="ignore") as f: tekst = f.read()
        return tekst[:35000]
    except Exception as e:
        return f"Blad odczytu pliku: {e}"

def szukaj_w_internecie(zapytanie: str, ile_wynikow: int = 6) -> str:
    try:
        wyniki_tekst = []
        with DDGS() as ddgs:
            wyniki = list(ddgs.text(zapytanie, region="pl-pl", max_results=ile_wynikow))
            for r in wyniki: wyniki_tekst.append(f"- {r.get('title', '')}: {r.get('body', '')}")
        return "\n".join(wyniki_tekst) if wyniki_tekst else "Brak dodatkowych wynikow z sieci."
    except Exception:
        return "Brak polaczenia z wyszukiwarka."

def pobierz_zdjecie_z_sieci(zapytanie: str, sciezka_docelowa: str, docelowe_px: tuple[int, int]) -> bool:
    try:
        with DDGS() as ddgs:
            wyniki = list(ddgs.images(zapytanie, region="pl-pl", max_results=6))
            for img_info in wyniki:
                url = img_info.get("image")
                if not url: continue
                try:
                    resp = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
                    if resp.status_code == 200:
                        img = Image.open(io.BytesIO(resp.content)).convert("RGB")
                        ImageOps.fit(img, docelowe_px, Image.Resampling.LANCZOS).save(sciezka_docelowa, "JPEG", quality=88)
                        return True
                except Exception: continue
        return False
    except Exception:
        return False

def hex_to_rgb(hex_str) -> RGBColor:
    if isinstance(hex_str, RGBColor): return hex_str
    try:
        s = str(hex_str).strip().lstrip('#')
        if len(s) == 6: return RGBColor(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except Exception: pass
    return RGBColor(30, 41, 59)
def generuj_wykres_png(dane_wykresu: DaneWykresu, styl: StylPrezentacji, sciezka: str):
    fig, ax = plt.subplots(figsize=(6, 4.5), dpi=300)
    fig.patch.set_alpha(0.0)
    ax.patch.set_alpha(0.0)
    k_txt, k_akc = styl.kolor_tekstu_hex, styl.kolor_akcentu_hex
    if dane_wykresu.typ == 'kolowy':
        wedges, texts, autotexts = ax.pie(dane_wykresu.wartosci, labels=dane_wykresu.etykiety, autopct='%1.0f%%', startangle=140, textprops=dict(color=k_txt, fontsize=11, fontweight='bold'))
        for at in autotexts: at.set_color('#FFFFFF')
    else:
        bars = ax.bar(dane_wykresu.etykiety, dane_wykresu.wartosci, color=k_akc, width=0.55)
        ax.tick_params(colors=k_txt, labelsize=10)
        for s in ['top', 'right']: ax.spines[s].set_visible(False)
        for s in ['left', 'bottom']: ax.spines[s].set_color(k_txt)
        for bar in bars:
            yval = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2.0, yval, f'{yval:g}', va='bottom', ha='center', color=k_txt, fontweight='bold')
    ax.set_title(dane_wykresu.tytul_wykresu, color=styl.kolor_tytulu_hex, fontsize=13, fontweight='bold', pad=15)
    plt.tight_layout()
    plt.savefig(sciezka, transparent=True)
    plt.close('all')

def wstaw_logo(slajd, sciezka_logo: str, na_okladce: bool = False):
    if sciezka_logo and os.path.exists(sciezka_logo):
        try: slajd.shapes.add_picture(sciezka_logo, Inches(0.9 if na_okladce else 11.6), Inches(0.5 if na_okladce else 0.4), height=Inches(0.65))
        except Exception: pass

def dodaj_naglowek(slajd, tytul, podtytul, numer, c_tlo, c_akcent, c_tytul, c_tekst, f_nag, f_txt, logo=""):
    slajd.background.fill.solid()
    slajd.background.fill.fore_color.rgb = c_tlo
    pasek = slajd.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.45), Inches(0.8), Inches(0.08))
    pasek.fill.solid()
    pasek.fill.fore_color.rgb = c_akcent
    pasek.line.fill.background()
    tb = slajd.shapes.add_textbox(Inches(0.8), Inches(0.6), Inches(10.5), Inches(0.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text, p.font.name, p.font.size, p.font.bold, p.font.color.rgb = tytul, f_nag, Pt(28), True, c_tytul
    tb_sub = slajd.shapes.add_textbox(Inches(0.8), Inches(1.25), Inches(10.5), Inches(0.5))
    tf_sub = tb_sub.text_frame
    tf_sub.word_wrap = True
    ps = tf_sub.paragraphs[0]
    ps.text, ps.font.name, ps.font.size, ps.font.color.rgb = podtytul, f_txt, Pt(15), c_tekst
    tb_num = slajd.shapes.add_textbox(Inches(12.1), Inches(6.95), Inches(0.6), Inches(0.3))
    pn = tb_num.text_frame.paragraphs[0]
    pn.text, pn.font.name, pn.font.size, pn.font.bold, pn.font.color.rgb = f"{numer:02d}", f_nag, Pt(12), True, c_akcent
    wstaw_logo(slajd, logo, False)

def rysuj_karte(slajd, left, top, width, height, naglowek, opis, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt, krok=None):
    karta = slajd.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    karta.adjustments[0] = 0.04
    karta.fill.solid()
    karta.fill.fore_color.rgb = c_karta
    karta.line.color.rgb = c_akcent
    karta.line.width = Pt(1.2)
    belka = slajd.shapes.add_shape(MSO_SHAPE.RECTANGLE, left + Inches(0.22), top, width - Inches(0.44), Inches(0.06))
    belka.fill.solid()
    belka.fill.fore_color.rgb = c_akcent
    belka.line.fill.background()
    tb = slajd.shapes.add_textbox(left + Inches(0.22), top + Inches(0.22), width - Inches(0.44), height - Inches(0.44))
    tf = tb.text_frame
    tf.word_wrap = True
    if krok:
        pk = tf.paragraphs[0]
        pk.text, pk.font.name, pk.font.size, pk.font.bold, pk.font.color.rgb = f"ETAP {krok}", f_nag, Pt(11), True, c_akcent
        pn = tf.add_paragraph()
    else:
        pn = tf.paragraphs[0]
    pn.text, pn.font.name, pn.font.size, pn.font.bold, pn.font.color.rgb = naglowek, f_nag, Pt(18), True, c_tytul
    pn.space_after = Pt(10)
    po = tf.add_paragraph()
    po.text, po.font.name, po.font.size, po.font.color.rgb = opis, f_txt, Pt(13.5), c_tekst

def eksportuj_do_mp4(sciezka_pptx: str, sciezka_mp4: str):
    try:
        import win32com.client
        ppt = win32com.client.Dispatch("PowerPoint.Application")
        pres = ppt.Presentations.Open(os.path.abspath(sciezka_pptx), WithWindow=False)
        pres.CreateVideo(os.path.abspath(sciezka_mp4), True, 5, 720, 24, 85)
        while pres.CreateVideoStatus in [1, 2]:
            import time
            time.sleep(1)
        pres.Close()
        ppt.Quit()
    except Exception as e:
        print(f"[INFO MP4]: {e}")

def zbuduj_pptx(dane: PrezentacjaPro, sciezka_zapisu: str, temat: str, motyw_wybor: str = "Auto (Dobierz AI)", sciezka_logo: str = "", glos_lektor: str = "Brak", rob_mp4: bool = False):
    if motyw_wybor in MOTYWY_PREDEFINIOWANE: dane.styl = MOTYWY_PREDEFINIOWANE[motyw_wybor]
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    pusty = prs.slide_layouts[6]
    c_tlo, c_karta, c_tytul, c_tekst, c_akcent = hex_to_rgb(dane.styl.kolor_tla_hex), hex_to_rgb(dane.styl.kolor_karty_hex), hex_to_rgb(dane.styl.kolor_tytulu_hex), hex_to_rgb(dane.styl.kolor_tekstu_hex), hex_to_rgb(dane.styl.kolor_akcentu_hex)
    f_nag, f_txt = dane.styl.czcionka_naglowkow, dane.styl.czcionka_tekstu
    tymczasowe, folder = [], os.path.dirname(sciezka_zapisu)

    s0 = prs.slides.add_slide(pusty)
    s0.background.fill.solid()
    s0.background.fill.fore_color.rgb = c_tlo
    wstaw_logo(s0, sciezka_logo, True)
    zdj_okl = os.path.join(folder, "temp_cover.jpg")
    if pobierz_zdjecie_z_sieci(temat, zdj_okl, (906, 1500)):
        tymczasowe.append(zdj_okl)
        try: s0.shapes.add_picture(zdj_okl, Inches(8.8), Inches(0), width=Inches(4.533), height=Inches(7.5))
        except Exception: pass
    else:
        dek = s0.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.8), Inches(0), Inches(4.533), Inches(7.5))
        dek.fill.solid()
        dek.fill.fore_color.rgb = c_karta
        dek.line.fill.background()
    pion = s0.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.8), Inches(0), Inches(0.14), Inches(7.5))
    pion.fill.solid()
    pion.fill.fore_color.rgb = c_akcent
    pion.line.fill.background()
    tb_t = s0.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(7.5), Inches(2.4))
    tf_t = tb_t.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    pt.text, pt.font.name, pt.font.size, pt.font.bold, pt.font.color.rgb = dane.tytul_glowny, f_nag, Pt(42), True, c_tytul
    tb_p = s0.shapes.add_textbox(Inches(0.9), Inches(4.6), Inches(7.5), Inches(1.3))
    tf_p = tb_p.text_frame
    tf_p.word_wrap = True
    pp = tf_p.paragraphs[0]
    pp.text, pp.font.name, pp.font.size, pp.font.color.rgb = dane.podtytul, f_txt, Pt(19), c_tekst

    aud0 = os.path.join(folder, "temp_aud_0.wav")
    if generuj_lektor_wav(f"{dane.tytul_glowny}. {dane.podtytul}", aud0, glos_lektor):
        tymczasowe.append(aud0)
        try: s0.shapes.add_movie(aud0, Inches(0.9), Inches(6.6), Inches(0.45), Inches(0.45), mime_type="audio/wav")
        except Exception: pass

    for idx, s in enumerate(dane.slajdy, start=1):
        slajd = prs.slides.add_slide(pusty)
        dodaj_naglowek(slajd, s.tytul, s.podtytul_slajdu, idx, c_tlo, c_akcent, c_tytul, c_tekst, f_nag, f_txt, sciezka_logo)
        slajd.notes_slide.notes_text_frame.text = s.notatki_prelegenta
        if s.uklad == 'karty_3' and len(s.karty) >= 3:
            szer, ods = Inches(3.65), Inches(0.39)
            for i in range(3): rysuj_karte(slajd, Inches(0.8) + i*(szer+ods), Inches(2.05), szer, Inches(4.5), s.karty[i].naglowek_karty, s.karty[i].opis_karty, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt)
        elif s.uklad == 'karty_2' and len(s.karty) >= 2:
            szer, ods = Inches(5.6), Inches(0.53)
            for i in range(2): rysuj_karte(slajd, Inches(0.8) + i*(szer+ods), Inches(2.05), szer, Inches(4.5), s.karty[i].naglowek_karty, s.karty[i].opis_karty, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt)
        elif s.uklad == 'os_czasu' and len(s.karty) > 0:
            ile = min(len(s.karty), 4)
            linia = slajd.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.35), Inches(11.733), Inches(0.06))
            linia.fill.solid()
            linia.fill.fore_color.rgb = c_akcent
            linia.line.fill.background()
            ods = Inches(0.3)
            szer = (Inches(11.733) - (ile - 1) * ods) / ile
            for i in range(ile):
                x = Inches(0.8) + i*(szer+ods)
                kolo = slajd.shapes.add_shape(MSO_SHAPE.OVAL, x + szer/2 - Inches(0.22), Inches(2.16), Inches(0.44), Inches(0.44))
                kolo.fill.solid()
                kolo.fill.fore_color.rgb = c_akcent
                kolo.line.fill.background()
                rysuj_karte(slajd, x, Inches(2.75), szer, Inches(3.8), s.karty[i].naglowek_karty, s.karty[i].opis_karty, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt, krok=i+1)
        elif s.uklad == 'cytat' and (s.cytat_tekst or s.opis_liczby):
            tlo_c = slajd.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.2), Inches(2.2), Inches(10.9), Inches(4.1))
            tlo_c.fill.solid()
            tlo_c.fill.fore_color.rgb = c_karta
            tlo_c.line.color.rgb = c_akcent
            tbc = slajd.shapes.add_textbox(Inches(1.8), Inches(2.6), Inches(9.7), Inches(3.3))
            tfc = tbc.text_frame
            tfc.word_wrap = True
            pc = tfc.paragraphs[0]
            pc.alignment = PP_ALIGN.CENTER
            pc.text = f'"{s.cytat_tekst or s.opis_liczby}"'
            pc.font.name, pc.font.size, pc.font.italic, pc.font.color.rgb = f_nag, Pt(24), True, c_tytul
            if s.cytat_autor:
                pa = tfc.add_paragraph()
                pa.alignment = PP_ALIGN.CENTER
                pa.space_before = Pt(18)
                pa.text = f"- {s.cytat_autor}"
                pa.font.name, pa.font.size, pa.font.bold, pa.font.color.rgb = f_txt, Pt(16), True, c_akcent
        elif s.uklad == 'wielka_liczba' and s.wielka_liczba:
            kl = slajd.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(2.1), Inches(4.8), Inches(4.4))
            kl.fill.solid()
            kl.fill.fore_color.rgb = c_karta
            kl.line.color.rgb = c_akcent
            tbn = slajd.shapes.add_textbox(Inches(0.8), Inches(3.1), Inches(4.8), Inches(2.0))
            pb = tbn.text_frame.paragraphs[0]
            pb.alignment, pb.text = PP_ALIGN.CENTER, s.wielka_liczba
            pb.font.name, pb.font.size, pb.font.bold, pb.font.color.rgb = f_nag, Pt(74), True, c_akcent
            rysuj_karte(slajd, Inches(5.9), Inches(2.1), Inches(6.6), Inches(4.4), "Kontekst i znaczenie", s.opis_liczby, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt)
        elif s.uklad == 'wykres_i_wnioski' and s.wykres and len(s.wykres.etykiety) == len(s.wykres.wartosci):
            p_wyk = os.path.join(folder, f"temp_chart_{idx}.png")
            tymczasowe.append(p_wyk)
            generuj_wykres_png(s.wykres, dane.styl, p_wyk)
            slajd.shapes.add_picture(p_wyk, Inches(0.8), Inches(2.0), width=Inches(6.2))
            wnioski = "\n\n".join(f"â–Ş  {w}" for w in s.wnioski_do_wykresu)
            rysuj_karte(slajd, Inches(7.3), Inches(2.1), Inches(5.2), Inches(4.4), "Kluczowe wnioski", wnioski, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt)
        else:
            tresc = "\n".join(f"â€˘  {k.naglowek_karty}: {k.opis_karty}" for k in s.karty) or s.opis_liczby or "\n".join(s.wnioski_do_wykresu)
            fraza = s.haslo_zdjecia if s.haslo_zdjecia else f"{temat} {s.tytul}"
            p_zdj = os.path.join(folder, f"temp_slide_{idx}.jpg")
            dodano = False
            if pobierz_zdjecie_z_sieci(fraza, p_zdj, (980, 880)):
                tymczasowe.append(p_zdj)
                try:
                    slajd.shapes.add_picture(p_zdj, Inches(7.6), Inches(2.1), width=Inches(4.9), height=Inches(4.4))
                    rysuj_karte(slajd, Inches(0.8), Inches(2.1), Inches(6.5), Inches(4.4), "Szczegolowa analiza", tresc, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt)
                    dodano = True
                except Exception: pass
            if not dodano: rysuj_karte(slajd, Inches(0.8), Inches(2.1), Inches(11.7), Inches(4.4), "Kluczowe wnioski", tresc, c_karta, c_akcent, c_tytul, c_tekst, f_nag, f_txt)

        aud_s = os.path.join(folder, f"temp_aud_{idx}.wav")
        if generuj_lektor_wav(s.notatki_prelegenta, aud_s, glos_lektor):
            tymczasowe.append(aud_s)
            try: slajd.shapes.add_movie(aud_s, Inches(0.8), Inches(6.8), Inches(0.45), Inches(0.45), mime_type="audio/wav")
            except Exception: pass

    prs.save(sciezka_zapisu)
    if rob_mp4:
        eksportuj_do_mp4(sciezka_zapisu, os.path.splitext(sciezka_zapisu)[0] + ".mp4")
    for f in tymczasowe:
        if os.path.exists(f):
            try: os.remove(f)
            except Exception: pass

