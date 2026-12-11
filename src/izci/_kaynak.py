"""Dosyaları maskeli'nin belge okuyucularıyla açar.

izci kendi okuyucusunu yazmaz: Excel, Word, PowerPoint, PDF, CSV ve düz
metin maskeli ile aynı şekilde okunur, böylece iki araç aynı veriyi görür.
Dosyalar yalnızca okunur; hiçbir şey kaydedilmez.
"""

from __future__ import annotations

import os

# Uzantı -> maskeli okuyucusu
DESTEKLENEN = {
    ".txt": "metin", ".md": "metin", ".log": "metin",
    ".csv": "tablo", ".tsv": "tablo",
    ".xlsx": "excel", ".xlsm": "excel",
    ".docx": "word",
    ".pptx": "sunum",
    ".pdf": "pdf",
}

# Okunamayan ama kişisel veri içermesi muhtemel belge biçimleri.
# Raporda "taranamadı" olarak ayrıca listelenir.
TARANAMAYAN = {
    ".doc": "eski Word", ".xls": "eski Excel", ".ppt": "eski PowerPoint",
    ".rtf": "RTF", ".odt": "OpenDocument metin", ".ods": "OpenDocument tablo",
    ".odp": "OpenDocument sunum", ".pages": "Pages", ".numbers": "Numbers",
    ".msg": "Outlook iletisi", ".eml": "e-posta", ".pst": "Outlook arşivi",
    ".zip": "zip arşivi", ".rar": "rar arşivi", ".7z": "7z arşivi",
}


def birimler(yol: str):
    """Dosyadaki metin parçalarını (metin, ipucu) olarak verir.

    ipucu: Excel/CSV/Word tablosunda kolon başlığından tahmin edilen tür
    ("Telefon" kolonu gibi) ya da None.
    """
    tur = DESTEKLENEN.get(os.path.splitext(yol)[1].lower())
    if tur is None:
        raise ValueError("desteklenmeyen dosya türü")
    try:
        if tur == "metin":
            from maskeli.belgeler.metin import MetinBelgesi
            belge = MetinBelgesi(yol)
        elif tur == "tablo":
            from maskeli.belgeler.tablo import TabloBelgesi
            belge = TabloBelgesi(yol)
        elif tur == "excel":
            from maskeli.belgeler.excel import ExcelBelgesi
            # Akış modu salt okunur açar: büyük dosyada bile bellek düşük kalır.
            belge = ExcelBelgesi(yol, akis=True)
        elif tur == "word":
            from maskeli.belgeler.word import WordBelgesi
            belge = WordBelgesi(yol)
        elif tur == "sunum":
            from maskeli.belgeler.sunum import SunumBelgesi
            belge = SunumBelgesi(yol)
        else:
            from maskeli.belgeler.pdf import PdfBelgesi
            belge = PdfBelgesi(yol)
    except ImportError as e:
        raise RuntimeError(f"ek paket gerekli: pip install izci  ({e.name})") from e
    for b in belge.birimler(yazilacak=False):
        yield b.metin, b.ipucu
