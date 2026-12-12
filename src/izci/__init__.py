"""izci — bilgisayardaki belgelerde Türkçe kişisel veri (KVKK) ön testi.

Klasörleri gezer; Word, Excel, PowerPoint, PDF, CSV ve metin dosyalarında
T.C. kimlik, IBAN, telefon, e-posta, adres, isim gibi verileri sayar ve
gerçek değer içermeyen bir rapor üretir. Tespit motoru maskeli'dir.
Tamamen yerelde çalışır; hiçbir şey internete gönderilmez.

>>> import izci
>>> sonuc = izci.tara("ornek_klasor")            # doctest: +SKIP
>>> izci.html_yaz(sonuc, "rapor.html")           # doctest: +SKIP
"""

__version__ = "0.1.1"

from .rapor import csv_yaz, html_yaz, ozet  # noqa: E402
from .tarayici import TaramaSonucu, dosya_tara, tara, tum_bilgisayar  # noqa: E402

__all__ = ["tara", "tum_bilgisayar", "dosya_tara", "TaramaSonucu", "html_yaz", "csv_yaz", "ozet"]
