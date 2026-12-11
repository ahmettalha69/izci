"""izci komut satırı.

    izci Belgeler                         # bir klasörü tara
    izci "D:\\Ortak" "C:\\Users\\ali\\Desktop"
    izci --tum-bilgisayar                 # tüm yerel diskler (sistem klasörleri hariç)
    izci "\\\\sunucu\\muhasebe" Z:\\           # ağ paylaşımları
    izci Belgeler --cikti rapor.html --eski-gun 365 --ornek-yok

Rapor (HTML) ve dosya listesi (CSV) çalışılan klasöre yazılır.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

from . import __version__
from .rapor import RISK_ADI, csv_yaz, html_yaz, ozet
from .tarayici import TUR_ADLARI, tara, tum_bilgisayar


def varsayilan_isci() -> int:
    return max(2, min(4, (os.cpu_count() or 2) - 1))


def rapor_adi(klasor: str = ".") -> str:
    return os.path.join(klasor, time.strftime("izci_rapor_%Y%m%d_%H%M.html"))


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:
            pass
    p = argparse.ArgumentParser(
        prog="izci", description="Belgelerde Türkçe kişisel veri (KVKK) ön testi. Tamamen yerel çalışır.")
    p.add_argument("klasorler", nargs="*", help="taranacak klasör(ler)")
    p.add_argument("--tum-bilgisayar", action="store_true", help="tüm yerel diskleri tara (sistem klasörleri hariç)")
    p.add_argument("--cikti", help="HTML raporun yolu (CSV aynı adla yanına yazılır)")
    p.add_argument("--eski-gun", type=int, default=730, help="kaç gündür değişmeyen dosya 'eski' sayılsın (730)")
    p.add_argument("--boyut-siniri", type=int, default=100, help="bundan büyük dosyaları atla, MB (100)")
    p.add_argument("--zaman-asimi", type=int, default=300,
                   help="bir dosya bu kadar saniyede okunamazsa atla (yavaş ağ için), sn (300)")
    p.add_argument("--isci", type=int, default=varsayilan_isci(), help="aynı anda okunacak dosya sayısı")
    p.add_argument("--bulut-atla", action="store_true",
                   help="OneDrive, Dropbox, Google Drive gibi bulutla eşitlenen klasörlere girme")
    p.add_argument("--ornek-yok", action="store_true", help="rapora maskeli örnek bile yazma")
    p.add_argument("--version", action="version", version=f"izci {__version__}")
    a = p.parse_args(argv)

    if a.tum_bilgisayar:
        kokler = tum_bilgisayar()
    elif a.klasorler:
        kokler = a.klasorler
    else:
        p.error("bir klasör verin ya da --tum-bilgisayar kullanın")

    son = [0.0]

    def ilerleme(okunan, bulunan, yol):
        if time.monotonic() - son[0] > 0.5:
            son[0] = time.monotonic()
            sys.stderr.write(f"\r{okunan} belge okundu  {yol[-60:]:<60}")
            sys.stderr.flush()

    try:
        sonuc = tara(kokler, eski_gun=a.eski_gun, boyut_siniri_mb=a.boyut_siniri, ornek=not a.ornek_yok,
                     isci=a.isci, bulut_atla=a.bulut_atla, zaman_asimi=a.zaman_asimi, ilerleme=ilerleme)
    except KeyboardInterrupt:
        print("\nDurduruldu.", file=sys.stderr)
        return 1
    except NotADirectoryError as e:
        print(e, file=sys.stderr)
        return 2
    sys.stderr.write("\r" + " " * 80 + "\r")

    cikti = a.cikti or rapor_adi()
    html_yaz(sonuc, cikti, ornek=not a.ornek_yok)
    csv_yolu = csv_yaz(sonuc, os.path.splitext(cikti)[0] + ".csv")
    o = ozet(sonuc)
    print(f"{o['taranan']} belge tarandı, {o['bulgulu']} belgede kişisel veri var "
          f"({RISK_ADI['yuksek']}: {o['yuksek']}, {RISK_ADI['orta']}: {o['orta']}, {RISK_ADI['dusuk']}: {o['dusuk']}).")
    for t, n in o["turler"].items():
        print(f"  {TUR_ADLARI[t]:<22}{n:>8}")
    if o["erisilemeyen"]:
        print(f"{o['erisilemeyen']} klasöre erişilemedi (raporda listelendi).")
    if o["okunamayan"]:
        print(f"{o['okunamayan']} dosya okunamadı ya da atlandı (raporda listelendi).")
    print(f"Rapor: {os.path.abspath(cikti)}\nListe: {os.path.abspath(csv_yolu)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
