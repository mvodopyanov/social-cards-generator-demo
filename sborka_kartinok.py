# -*- coding: utf-8 -*-
"""
СБОРКА КАРТИНОК ДЛЯ СТОРИС И ПОСТОВ — общий скрипт.

Содержание картинок в этом файле НЕ хранится. Оно лежит в отдельном
файле-задании с расширением .json. Скрипт читает задание и собирает картинки.

Запуск:
    py sborka_kartinok.py storis_ismp.json
    py sborka_kartinok.py                     (возьмёт все .json в папке)

Что делает сам, без настройки:
  - подбирает высоту светлой карточки под объём текста;
  - если текст всё равно не влезает — уменьшает шрифты, пока не влезет;
  - следит за полями: 88 px по бокам, 250 px сверху и снизу свободны,
    там интерфейс Telegram;
  - пишет отчёт в окно: что собрано и осталось ли место.

Требуется: Pillow (уже стоит), шрифты Georgia и Calibri (есть в Windows).
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PAPKA = Path(__file__).resolve().parent
# Рабочая папка = папка файла-задания: оттуда берутся фото, туда кладутся PNG.
# Скрипт лежит в навыке и в рабочие папки ничего своего не пишет.
RABOCHAYA = Path.cwd()

# ------------------------------------------------------------------ РАЗМЕРЫ

FORMATY = {
    "storis": (1080, 1920),      # вертикальная сторис 9:16
    "post": (1080, 1350),        # пост в ленту 4:5
    "kvadrat": (1080, 1080),     # квадрат 1:1
}

POLE = 88                        # боковые поля
# Сверху и снизу у сторис оставляем по 250 px: там интерфейс Telegram.
# У поста и квадрата интерфейс не мешает, хватает небольшого отступа.
SVOBODNO = {"storis": (250, 250), "post": (60, 70), "kvadrat": (60, 70)}

# ------------------------------------------------------------------ ПАЛИТРЫ
# Чтобы добавить свою — допишите ещё один блок по образцу
# и укажите её имя в задании полем "palitra".

PALITRY = {
    # основная: глубокий сине-зелёный, тёплая слоновая кость, терракота
    "apteka": {
        "tekst": (23, 53, 61),
        "vtoroj": (92, 110, 114),
        "akcent": (193, 88, 60),
        "spokojnyj": (31, 122, 108),
        "kartochka": (247, 242, 233),
        "plashka": (207, 224, 216),
    },
    # запасная: те же принципы, но холоднее — синий вместо терракоты
    "more": {
        "tekst": (20, 45, 62),
        "vtoroj": (88, 106, 120),
        "akcent": (196, 106, 58),
        "spokojnyj": (33, 99, 132),
        "kartochka": (245, 243, 238),
        "plashka": (206, 221, 229),
    },
}

SHR_ZAG = r"C:\Windows\Fonts\georgiab.ttf"
SHR_KURSIV = r"C:\Windows\Fonts\georgiai.ttf"
SHR_TEKST = r"C:\Windows\Fonts\calibri.ttf"
SHR_ZHIRNYJ = r"C:\Windows\Fonts\calibrib.ttf"

# Базовые кегли. Масштаб уменьшается сам, если текста много.
KEGLI = {
    "nadzagolovok": 33,
    "zagolovok": 62,
    "punkty": 46,
    "spisok_nazvanie": 40,
    "spisok_opisanie": 32,
    "plashka_metka": 25,
    "plashka_tekst": 31,
    "tekst": 33,
    "akcent": 35,
    "cifra": 112,
    "cifra_podpis": 34,
    "citata": 40,
    "citata_podpis": 27,
    "podval": 29,
}


# ------------------------------------------------------------------ ПОМОЩНИКИ

def shrift(put, razmer):
    return ImageFont.truetype(put, max(12, int(razmer)))


def perenos(tekst, shr, shirina, ris):
    """Делит строку на строки по ширине."""
    stroki, tek = [], ""
    for slovo in tekst.split():
        proba = (tek + " " + slovo).strip()
        if ris.textlength(proba, font=shr) <= shirina:
            tek = proba
        else:
            if tek:
                stroki.append(tek)
            tek = slovo
    if tek:
        stroki.append(tek)
    return stroki


def s_razryadkoj(ris, x, y, tekst, shr, cvet, razryadka, risovat=True):
    for bukva in tekst:
        if risovat:
            ris.text((x, y), bukva, font=shr, fill=cvet)
        x += ris.textlength(bukva, font=shr) + razryadka


def obrezat(im, shirina, vysota, fokus=0.5):
    """Масштабирует и обрезает фото под размер кадра. fokus: 0 — верх, 1 — низ."""
    k = max(shirina / im.width, vysota / im.height)
    novyj = im.resize((int(im.width * k) + 1, int(im.height * k) + 1), Image.LANCZOS)
    left = (novyj.width - shirina) // 2
    top = int((novyj.height - vysota) * fokus)
    return novyj.crop((left, top, left + shirina, top + vysota))


# ------------------------------------------------------------------ РИСОВАНИЕ

def risovat_sekcii(ris, sekcii, y, shirina_kadra, cveta, masshtab, risovat=True):
    """Рисует все секции сверху вниз. Возвращает нижнюю границу текста.

    При risovat=False ничего не рисует, только считает высоту — так скрипт
    заранее узнаёт, влезет ли текст.
    """
    shir = shirina_kadra - 2 * POLE
    k = lambda imya: KEGLI[imya] * masshtab

    for sek in sekcii:
        vid = sek["vid"]
        dannye = sek.get("tekst")

        if vid == "nadzagolovok":
            shr = shrift(SHR_ZHIRNYJ, k("nadzagolovok"))
            s_razryadkoj(ris, POLE, y, dannye, shr, cveta["akcent"], 4, risovat)
            y += int(k("nadzagolovok") * 2.25)

        elif vid == "zagolovok":
            shr = shrift(SHR_ZAG, k("zagolovok"))
            stroki = dannye if isinstance(dannye, list) else perenos(dannye, shr, shir, ris)
            for stroka in stroki:
                if risovat:
                    ris.text((POLE, y), stroka, font=shr, fill=cveta["tekst"])
                y += int(shr.size * 1.2)
            y += int(40 * masshtab)

        elif vid == "punkty":                       # крупный список с точками
            shr = shrift(SHR_ZAG, k("punkty"))
            for punkt in dannye:
                if risovat:
                    r = int(11 * masshtab)
                    cy = y + int(shr.size * 0.55)
                    ris.ellipse([POLE + 4, cy - r, POLE + 4 + 2 * r, cy + r],
                                fill=cveta["akcent"])
                    ris.text((POLE + int(54 * masshtab), y), punkt, font=shr, fill=cveta["tekst"])
                y += int(shr.size * 1.6)
            y += int(24 * masshtab)

        elif vid == "spisok":                       # список с пояснениями
            shr_n = shrift(SHR_ZHIRNYJ, k("spisok_nazvanie"))
            shr_o = shrift(SHR_TEKST, k("spisok_opisanie"))
            otstup = int(48 * masshtab)
            for para in dannye:
                nazvanie, opisanie = (para + [""])[:2] if isinstance(para, list) else (para, "")
                if risovat:
                    r = int(9 * masshtab)
                    cy = y + int(shr_n.size * 0.6)
                    ris.ellipse([POLE + 4, cy - r, POLE + 4 + 2 * r, cy + r],
                                fill=cveta["akcent"])
                    ris.text((POLE + otstup, y), nazvanie, font=shr_n, fill=cveta["tekst"])
                y += int(shr_n.size * 1.15)
                for stroka in perenos(opisanie, shr_o, shir - otstup, ris):
                    if risovat:
                        ris.text((POLE + otstup, y), stroka, font=shr_o, fill=cveta["vtoroj"])
                    y += int(shr_o.size * 1.35)
                y += int(16 * masshtab)
            y += int(10 * masshtab)

        elif vid == "plashka":                      # цитата нормы, выделенный блок
            shr_m = shrift(SHR_ZHIRNYJ, k("plashka_metka"))
            shr_t = shrift(SHR_TEKST, k("plashka_tekst"))
            vnutr = shir - int(76 * masshtab)
            stroki = perenos(dannye, shr_t, vnutr, ris)
            vysota = int(34 * masshtab) + int(shr_m.size * 1.85) \
                + len(stroki) * int(shr_t.size * 1.35) + int(28 * masshtab)
            if risovat:
                ris.rounded_rectangle([POLE, y, shirina_kadra - POLE, y + vysota],
                                      radius=int(28 * masshtab), fill=cveta["plashka"])
                vy = y + int(32 * masshtab)
                s_razryadkoj(ris, POLE + int(38 * masshtab), vy, sek.get("metka", ""),
                             shr_m, cveta["spokojnyj"], 2)
                vy += int(shr_m.size * 1.85)
                for stroka in stroki:
                    ris.text((POLE + int(38 * masshtab), vy), stroka, font=shr_t, fill=cveta["tekst"])
                    vy += int(shr_t.size * 1.35)
            y += vysota + int(26 * masshtab)

        elif vid == "cifra":                        # крупная цифра с подписью
            shr_c = shrift(SHR_ZAG, k("cifra"))
            shr_p = shrift(SHR_TEKST, k("cifra_podpis"))
            if risovat:
                ris.text((POLE, y), dannye, font=shr_c, fill=cveta["akcent"])
            y += int(shr_c.size * 1.2)
            for stroka in perenos(sek.get("podpis", ""), shr_p, shir, ris):
                if risovat:
                    ris.text((POLE, y), stroka, font=shr_p, fill=cveta["tekst"])
                y += int(shr_p.size * 1.3)
            y += int(24 * masshtab)

        elif vid == "citata":                       # цитата или отзыв курсивом
            shr_c = shrift(SHR_KURSIV, k("citata"))
            shr_p = shrift(SHR_TEKST, k("citata_podpis"))
            for stroka in perenos(dannye, shr_c, shir, ris):
                if risovat:
                    ris.text((POLE, y), stroka, font=shr_c, fill=cveta["tekst"])
                y += int(shr_c.size * 1.3)
            podpis = sek.get("podpis", "")
            if podpis:
                y += int(10 * masshtab)
                if risovat:
                    ris.text((POLE, y), podpis, font=shr_p, fill=cveta["vtoroj"])
                y += int(shr_p.size * 1.3)
            y += int(22 * masshtab)

        elif vid in ("tekst", "akcent"):
            zhirno = vid == "akcent"
            shr = shrift(SHR_ZHIRNYJ if zhirno else SHR_TEKST, k(vid))
            cvet = cveta["akcent"] if zhirno else cveta["tekst"]
            for stroka in perenos(dannye, shr, shir, ris):
                if risovat:
                    ris.text((POLE, y), stroka, font=shr, fill=cvet)
                y += int(shr.size * 1.35)
            y += int(16 * masshtab)

        else:
            raise ValueError(f"неизвестный вид секции: {vid}")

    return y


# ------------------------------------------------------------------ СБОРКА КАДРА

def sobrat_kadr(kadr, zadanie, vyhod, nomer=1, vsego=1):
    vid_formata = zadanie.get("format", "storis")
    shirina, vysota = FORMATY[vid_formata]
    cveta = PALITRY[zadanie.get("palitra", "apteka")]
    verh_svoboden, niz_svoboden = SVOBODNO[vid_formata]

    niz_teksta = vysota - niz_svoboden - 10          # ниже — подвал и интерфейс
    predel_teksta = niz_teksta - int(70)             # место под подвал
    verh_predel = max(verh_svoboden + 120, int(vysota * 0.28))

    # черновой холст только для замеров
    chernovik = ImageDraw.Draw(Image.new("RGB", (shirina, vysota)))

    masshtab = 1.0
    while True:
        vysota_teksta = risovat_sekcii(chernovik, kadr["sekcii"], 0, shirina,
                                       cveta, masshtab, risovat=False)
        verh_kartochki = predel_teksta - vysota_teksta - int(72 * masshtab)
        if verh_kartochki >= verh_predel or masshtab <= 0.72:
            break
        masshtab -= 0.04

    # фон
    if kadr.get("foto"):
        foto = obrezat(Image.open(RABOCHAYA / kadr["foto"]).convert("RGB"),
                       shirina, vysota, kadr.get("fokus", 0.0))
        if kadr.get("razmytie"):        # размыть фон, если он спорит с текстом
            foto = foto.filter(ImageFilter.GaussianBlur(kadr["razmytie"]))
        osnova = foto.convert("RGBA")
    else:
        osnova = Image.new("RGBA", (shirina, vysota), cveta["plashka"] + (255,))

    # светлая карточка снизу
    sloj = Image.new("RGBA", (shirina, vysota), (0, 0, 0, 0))
    ImageDraw.Draw(sloj).rounded_rectangle(
        [0, verh_kartochki, shirina, vysota + 60], radius=56,
        fill=cveta["kartochka"] + (255,))
    osnova.alpha_composite(sloj)

    ris = ImageDraw.Draw(osnova)

    # индикатор серии: точки «какой это кадр из скольких»
    if zadanie.get("indikator") and vsego > 1:
        shag, tolshchina = 26, 8
        shirina_ind = vsego * shag - (shag - 22)
        x = (shirina - shirina_ind) // 2
        y_ind = verh_svoboden - 90
        for i in range(vsego):
            dlina = 34 if i == nomer - 1 else 16
            ris.rounded_rectangle([x, y_ind, x + dlina, y_ind + tolshchina],
                                  radius=tolshchina // 2,
                                  fill=cveta["kartochka"] if i == nomer - 1 else None,
                                  outline=cveta["kartochka"], width=2)
            x += dlina + 14

    konec = risovat_sekcii(ris, kadr["sekcii"], verh_kartochki + int(72 * masshtab),
                           shirina, cveta, masshtab, risovat=True)

    # подвал
    podval = kadr.get("podval") or zadanie.get("podval", "")
    if podval:
        ris.line([POLE, niz_teksta - 54, shirina - POLE, niz_teksta - 54],
                 fill=cveta["plashka"], width=3)
        ris.text((POLE, niz_teksta - 34), podval,
                 font=shrift(SHR_TEKST, KEGLI["podval"]), fill=cveta["spokojnyj"])

    put = vyhod / f"{kadr['imya']}.png"
    osnova.convert("RGB").save(put, quality=95)

    itog = "ОК" if konec <= predel_teksta else "ПЕРЕПОЛНЕНИЕ"
    print(f"  {kadr['imya']}.png — текст до {konec} px из {predel_teksta}, "
          f"карточка с {verh_kartochki} px, масштаб {masshtab:.2f} — {itog}")
    return itog == "ОК"


# ------------------------------------------------------------------ ЗАПУСК

def sobrat_zadanie(put_zadaniya):
    global RABOCHAYA
    RABOCHAYA = Path(put_zadaniya).resolve().parent
    zadanie = json.loads(Path(put_zadaniya).read_text(encoding="utf-8"))
    vyhod = RABOCHAYA / zadanie.get("papka_vyhoda", "Картинки")
    vyhod.mkdir(exist_ok=True)
    print(f"{Path(put_zadaniya).name} -> {vyhod.name}")
    vse_horosho = True
    vsego = len(zadanie["kadry"])
    for nomer, kadr in enumerate(zadanie["kadry"], start=1):
        vse_horosho &= sobrat_kadr(kadr, zadanie, vyhod, nomer, vsego)
    return vse_horosho


if __name__ == "__main__":
    zadaniya = [Path(a) for a in sys.argv[1:]] or sorted(Path.cwd().glob("*.json"))
    if not zadaniya:
        print("Не найдено ни одного файла-задания .json в текущей папке. "
              "Укажите путь к заданию: py sborka_kartinok.py <задание>.json")
        sys.exit(1)
    ok = True
    for z in zadaniya:
        ok &= sobrat_zadanie(z)
    print("готово" if ok else "готово, но есть переполнение — сократите текст")
