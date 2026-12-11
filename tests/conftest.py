"""Testlerde kullanılan uydurma klasör. Hiçbir değer gerçek bir kişiye ait değildir."""

import os
import time

import pytest


def tckn(govde: str) -> str:
    """9 haneli gövdeden kontrol haneleri doğru, uydurma bir T.C. kimlik no üretir."""
    r = [int(c) for c in govde]
    on = ((r[0] + r[2] + r[4] + r[6] + r[8]) * 7 - (r[1] + r[3] + r[5] + r[7])) % 10
    onbir = (sum(r) + on) % 10
    return govde + str(on) + str(onbir)


TC = [tckn(f"10000{i:04d}") for i in range(1, 13)]   # 12 farklı uydurma TC
IBAN = "TR33 0006 1005 1978 6457 8413 26"
TELEFON = "0532 111 22 33"
EPOSTA = "deneme.kisi@example.com"


@pytest.fixture
def klasor(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    docx = pytest.importorskip("docx")
    k = tmp_path / "Ortak"
    (k / "Muhasebe").mkdir(parents=True)
    (k / "Insan Kaynaklari" / "Eski").mkdir(parents=True)
    (k / ".gizli").mkdir()
    (k / "node_modules").mkdir()

    # 12 TC + IBAN + telefon içeren müşteri listesi: yüksek öncelik
    kitap = openpyxl.Workbook()
    s = kitap.active
    s.append(["Ad Soyad", "TC Kimlik No", "Telefon", "IBAN"])
    for i, tc in enumerate(TC):
        s.append(["Ahmet Yılmaz", tc, TELEFON, IBAN])
    kitap.save(k / "Muhasebe" / "musteriler.xlsx")

    # Sağlık ifadesi geçen yazı
    d = docx.Document()
    d.add_paragraph("Sayın Ayşe Demir,")
    d.add_paragraph(f"T.C. {TC[0]} kimlik numaralı personelin tanısı: diyabet. Sağlık raporu ektedir.")
    d.add_paragraph(f"İletişim: {EPOSTA}")
    d.save(k / "Insan Kaynaklari" / "rapor_yazisi.docx")

    # Metni olan PDF
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    c = canvas.Canvas(str(k / "Muhasebe" / "sozlesme.pdf"))
    c.drawString(40, 800, f"Kiraci TC {TC[3]}  IBAN {IBAN}")
    c.save()

    # Kişisel veri olmayan dosya
    (k / "Muhasebe" / "notlar.txt").write_bytes("Toplantı saat 14.00'te. Bütçe onaylandı.\n".encode("utf-8"))

    # Eski dosya (3 yıl önce değişmiş)
    eski = k / "Insan Kaynaklari" / "Eski" / "personel.csv"
    eski.write_bytes(f"Ad Soyad;Telefon\nMehmet Kaya;{TELEFON}\n".encode("utf-8"))
    uc_yil = time.time() - 3 * 365 * 86400
    os.utime(eski, (uc_yil, uc_yil))

    # Bulutla eşitlenen klasör
    (k / "OneDrive - Firma").mkdir()
    (k / "OneDrive - Firma" / "teklif.txt").write_bytes(f"Yetkili TC {TC[4]}".encode())

    # Atlanması gerekenler
    (k / ".gizli" / "gizli.txt").write_bytes(f"TC {TC[1]}".encode())
    (k / "node_modules" / "paket.txt").write_bytes(f"TC {TC[2]}".encode())
    (k / "Muhasebe" / "~$musteriler.xlsx").write_bytes(b"kilit")
    # Okunamayanlar
    (k / "Muhasebe" / "eski_liste.doc").write_bytes(b"\xd0\xcf\x11\xe0 eski word")
    (k / "Muhasebe" / "bozuk.pdf").write_bytes(b"%PDF-1.4 bozuk")
    (k / "Muhasebe" / "musteriler_maskeli.anahtar.json").write_bytes(b"{}")
    return k
