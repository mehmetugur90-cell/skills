#!/usr/bin/env python3
"""EGM'nin herkese acik fon sepeti aracindan iki tarih arasi fon getirisi okur.

Listele : egm_getiri.py --liste 25
Getiri  : egm_getiri.py 31/12/2025 30/11/2026 25:25096 24:24217
Sirket no: 25 AgeSA, 95 Allianz Yasam, 52 Allianz Hayat, 24 Anadolu Hayat, 42 Garanti, 99 Turkiye Hayat
0.0 donen fonun verisi aracta yoktur, getirisi sifir degildir.
"""
import html, os, re, subprocess, sys, tempfile, urllib.parse
from concurrent.futures import ThreadPoolExecutor

KOK = "https://emeklilik.egm.org.tr"
OK = ("post_values", "ok")


class Oturum:
    def __init__(self, bas, son):
        fd, self.cerez = tempfile.mkstemp()
        os.close(fd)
        self.gonder(1)
        self.gonder(2, [("faizsiz", "T"), ("start", bas), ("end", son), OK])

    def gonder(self, adim, veri=None):
        k = ["curl", "-sL", "-m", "25", "-b", self.cerez, "-c", self.cerez]
        if veri:
            k += ["--data-raw", urllib.parse.urlencode(veri)]
        s = subprocess.run(k + [f"{KOK}/fon-sepeti-{adim}"], capture_output=True)
        return s.stdout.decode("utf8", "ignore")

    def fonlar(self, sirket):
        h = self.gonder(3, [("sirket_no", sirket), OK])
        out = {}
        for i, no in re.findall(r'id="(field-\d+)" name="secilen_fonlar\[\]" type="checkbox" value="\d+,(\d+)"', h):
            m = re.search(rf'for="{i}"[^>]*>([\s\S]*?)</label>', h)
            out[no] = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m[1])).split()) if m else "?"
        return out


def getiri(bas, son, sirket, fon):
    o = Oturum(bas, son)
    try:
        hepsi = o.fonlar(sirket)
        if fon not in hepsi:
            return fon, "fon bulunamadi", None
        diger = next(f for f in hepsi if f != fon)  # arac en az iki fon ister, agirligi 0
        o.gonder(4, [("secilen_fonlar[]", f"{sirket},{fon}"), ("secilen_fonlar[]", f"{sirket},{diger}"), OK])
        o.gonder(5, [(f"secilen_fon_agirliklari[{fon}]", "100"), (f"secilen_fon_agirliklari[{diger}]", "0"), OK])
        o.gonder(6, [("secilen_endeksler[]", "USDSATIS,TCMB USD Satış Kuru"), ("secilen_endeksler[]", "XU100,BIST - 100 Endeksi"), OK])
        h = o.gonder(7, [("secilen_endeks_agirliklari[]", "100"), ("secilen_endeks_agirliklari[]", "0"), OK])
        m = re.search(r"name: 'Değer',\s*data: \[(-?[\d.]+), (-?[\d.]+)", h)
        return fon, hepsi[fon], float(m[1]) if m else None
    finally:
        os.unlink(o.cerez)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "--liste":
        for no, ad in Oturum("31/12/2025", "30/01/2026").fonlar(a[1]).items():
            print(no, ad)
    elif len(a) >= 3:
        with ThreadPoolExecutor(4) as p:  # siteyi yormamak icin en fazla 4 istek
            for fon, ad, g in p.map(lambda x: getiri(a[0], a[1], *x.split(":")), a[2:]):
                print(fon, "veri yok" if not g else f"%{g:.2f}", ad)
    else:
        sys.exit(__doc__)
