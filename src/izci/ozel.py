"""Özel nitelikli kişisel veriye işaret eden ifadeler (KVKK m.6).

Sağlık, adli sicil, din/inanç, sendika ve biyometrik veri kural tabanlı
olarak kesin tespit edilemez. izci bu yüzden yalnızca bu konulara işaret
eden kelimeleri sayar: "tanı", "reçete", "adli sicil" gibi. Bulunan şey
kişinin kendisi değil, konunun geçtiğidir; raporda örnek olarak kelimenin
kendisi gösterilir.
"""

from __future__ import annotations

import re
import unicodedata

_ASCII = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def katla(s: str) -> str:
    """Küçük harf, Türkçe karakterler ASCII ("TEŞHİS" -> "teshis").

    Uzunluk korunur, böylece bulunan konum asıl metinde de geçerlidir.

    >>> katla("TEŞHİS Işık")
    'teshis isik'
    """
    s = unicodedata.normalize("NFC", s)
    return "".join(
        "i" if c == "İ" else "ı" if c == "I" else c.lower() if len(c.lower()) == 1 else c
        for c in s
    ).translate(_ASCII)


# Konu -> katlanmış (ASCII, küçük harf) kalıplar. Kelime sonundaki ekler serbest.
KONULAR: dict[str, list[str]] = {
    "sağlık": [
        r"teshis\w*", r"tanisi", r"tanilari", r"tani kon\w*", r"on tani\w*",
        r"hastalig\w*", r"hastalik\w*", r"kronik", r"recete\w*", r"ameliyat\w*",
        r"epikriz\w*", r"saglik rapor\w*", r"heyet rapor\w*", r"istirahat rapor\w*",
        r"engel(?:li(?:lik)?)? oran\w*", r"engelli rapor\w*", r"kan grubu",
        r"psikiyatri\w*", r"depresyon\w*", r"diyabet\w*", r"kanser\w*", r"hamile\w*",
        r"gebelik\w*", r"hiv", r"hepatit\w*", r"alerji\w*", r"tedavi\w*",
    ],
    "adli sicil": [r"adli sicil\w*", r"sabika\w*", r"mahkumiyet\w*", r"hukumlu\w*"],
    "din / inanç": [r"dini inanc\w*", r"mezheb\w*", r"mezhep\w*", r"dini:"],
    "sendika": [r"sendika uye\w*", r"sendikal\w*"],
    "biyometrik": [r"parmak izi", r"biyometri\w*", r"retina", r"yuz tanima"],
}

_KALIP = re.compile(
    r"(?<![\w])(" + "|".join(k for ks in KONULAR.values() for k in ks) + r")(?![\w])"
)
_KONU = [(re.compile(r"(?:" + "|".join(ks) + r")\Z"), konu) for konu, ks in KONULAR.items()]


def ozel_ifadeler(metin: str) -> list[tuple[str, str]]:
    """Metindeki özel nitelikli veri ifadelerini (konu, ifade) olarak verir.

    >>> ozel_ifadeler("Hastanın TANISI: diyabet. Adli sicil kaydı yok.")
    [('sağlık', 'TANISI'), ('sağlık', 'diyabet'), ('adli sicil', 'Adli sicil')]
    """
    if not metin:
        return []
    k = katla(metin)
    sonuc = []
    for m in _KALIP.finditer(k):
        konu = next((ad for kalip, ad in _KONU if kalip.match(m.group(1))), "sağlık")
        sonuc.append((konu, metin[m.start(1):m.end(1)]))
    return sonuc
