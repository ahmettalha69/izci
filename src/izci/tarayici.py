"""Bir klasörü gezer, belgelerdeki kişisel verileri sayar.

Hiçbir dosya değiştirilmez, hiçbir değer saklanmaz: her dosya için yalnızca
tür başına kaç farklı değer bulunduğu ve isteğe bağlı birkaç maskeli örnek
("10*******46" gibi) tutulur. Gerçek değerler dosya bitince bellekten atılır.
"""

from __future__ import annotations

import os
import re
import stat
import time
from dataclasses import dataclass, field

from maskeli import kismi_gizle, tespit_et
from maskeli.tespit import TUR_ADLARI as _MASKELI_ADLARI

from ._kaynak import DESTEKLENEN, TARANAMAYAN, birimler
from .ozel import katla, ozel_ifadeler

# Raporda gösterilen tür adları; sıra rapordaki kolon sırasıdır.
TUR_ADLARI = {
    "TCKN": _MASKELI_ADLARI["TCKN"], "KART": _MASKELI_ADLARI["KART"], "IBAN": "IBAN",
    "PASAPORT": _MASKELI_ADLARI["PASAPORT"], "OZEL": "Özel nitelikli ifade",
    "VKN": _MASKELI_ADLARI["VKN"], "TELEFON": "Telefon", "EPOSTA": "E-posta",
    "ADRES": "Adres", "KISI": "Kişi adı", "PLAKA": "Plaka", "IP": "IP adresi",
}
# Kimlik, finans ve sağlık gibi sızınca en çok zarar veren türler
HASSAS = {"TCKN", "KART", "IBAN", "PASAPORT", "OZEL"}

# Girilmeyen klasörler: sistem, program ve geliştirici klasörleri
ATLANAN_KLASORLER = {
    "$recycle.bin", "system volume information", "windows", "program files",
    "program files (x86)", "programdata", "appdata", "node_modules", "__pycache__",
    "site-packages", "venv", ".venv", "$windows.~bt", "$windows.~ws", "recovery",
}
_HUCRE_SINIRI = 2_000_000  # bir dosyada en fazla bu kadar metin parçası okunur
ORNEK_SAYISI = 3


@dataclass
class DosyaSonucu:
    yol: str                     # taranan köke göre
    boyut: int
    degisme: float               # son değişiklik (epoch saniye)
    durum: str = "tarandi"       # "tarandi" | "atlandi" | "hata" | "bekliyor"
    aciklama: str = ""
    sayilar: dict[str, int] = field(default_factory=dict)
    ornekler: dict[str, list[str]] = field(default_factory=dict)
    sure: float = 0.0
    bulut: bool = False          # OneDrive/Dropbox gibi bulutla eşitlenen bir klasörde mi

    @property
    def toplam(self) -> int:
        return sum(self.sayilar.values())

    @property
    def klasor(self) -> str:
        return os.path.dirname(self.yol) or "."

    @property
    def risk(self) -> str:
        return risk_duzeyi(self.sayilar)

    def yas_gun(self, simdi: float) -> int:
        return max(0, int((simdi - self.degisme) // 86400))


@dataclass
class TaramaSonucu:
    kok: str
    baslangic: float
    bitis: float = 0.0
    eski_gun: int = 730
    dosyalar: list[DosyaSonucu] = field(default_factory=list)   # okunmaya çalışılan belgeler
    taranamayan: list[tuple[str, str]] = field(default_factory=list)  # (yol, biçim)
    anahtar_dosyalari: list[str] = field(default_factory=list)  # maskeli *.anahtar.json
    gorulen_dosya: int = 0
    atlanan_klasor: int = 0
    atlanan_bulut: list[str] = field(default_factory=list)  # bulut_atla ile girilmeyen klasörler
    iptal: bool = False

    @property
    def bulgulu(self) -> list[DosyaSonucu]:
        return [d for d in self.dosyalar if d.toplam]

    def eski_mi(self, d: DosyaSonucu) -> bool:
        return d.yas_gun(self.bitis or time.time()) >= self.eski_gun

    def tur_toplamlari(self) -> dict[str, int]:
        t: dict[str, int] = {}
        for d in self.dosyalar:
            for k, v in d.sayilar.items():
                t[k] = t.get(k, 0) + v
        return {k: t[k] for k in TUR_ADLARI if t.get(k)}

    def klasorler(self) -> list[tuple[str, int, int, dict[str, int]]]:
        """(klasör, bulgulu dosya sayısı, toplam kayıt, tür sayıları), çoktan aza."""
        k: dict[str, list] = {}
        for d in self.bulgulu:
            satir = k.setdefault(d.klasor, [0, 0, {}])
            satir[0] += 1
            satir[1] += d.toplam
            for t, v in d.sayilar.items():
                satir[2][t] = satir[2].get(t, 0) + v
        return sorted(((a, *v) for a, v in k.items()), key=lambda s: -s[2])


def risk_duzeyi(sayilar: dict[str, int]) -> str:
    """Basit, açıklanabilir bir öncelik: "yuksek" | "orta" | "dusuk" | "yok".

    Yüksek: en az 10 hassas kayıt (TC, kart, IBAN, pasaport, sağlık vb.) ya da
    en az 100 kişisel veri kaydı. Orta: herhangi bir hassas kayıt ya da en az
    10 kayıt. Düşük: geri kalan bulgular.

    >>> risk_duzeyi({"TCKN": 12}), risk_duzeyi({"TELEFON": 3, "IBAN": 1}), risk_duzeyi({"KISI": 2})
    ('yuksek', 'orta', 'dusuk')
    """
    toplam = sum(sayilar.values())
    if not toplam:
        return "yok"
    hassas = sum(v for t, v in sayilar.items() if t in HASSAS)
    if hassas >= 10 or toplam >= 100:
        return "yuksek"
    if hassas or toplam >= 10:
        return "orta"
    return "dusuk"


_RAKAM = re.compile(r"\D")


def _anahtar(tur: str, deger: str) -> str:
    """Aynı değerin farklı yazımlarını bir kez saymak için karşılaştırma anahtarı."""
    if tur in {"TCKN", "VKN", "KART", "IBAN", "TELEFON"}:
        r = _RAKAM.sub("", deger)
        return r[-10:] if tur == "TELEFON" else r
    return " ".join(katla(deger).split())


def _gizli_mi(ad: str, yol: str) -> bool:
    if ad.startswith("."):
        return True
    try:
        nit = getattr(os.stat(yol, follow_symlinks=False), "st_file_attributes", 0)
    except OSError:
        return True
    return bool(nit & (getattr(stat, "FILE_ATTRIBUTE_HIDDEN", 2) | getattr(stat, "FILE_ATTRIBUTE_SYSTEM", 4)))


def dosya_tara(yol: str, ornek: bool = True) -> tuple[dict[str, int], dict[str, list[str]]]:
    """Tek bir dosyadaki kişisel verileri sayar: ({tür: farklı değer sayısı}, {tür: örnekler})."""
    gorulen: dict[str, set[str]] = {}
    ornekler: dict[str, list[str]] = {}
    ozel_sayi = 0

    def ekle(tur: str, deger: str) -> None:
        kume = gorulen.setdefault(tur, set())
        a = _anahtar(tur, deger)
        if a in kume:
            return
        kume.add(a)
        if ornek and len(ornekler.setdefault(tur, [])) < ORNEK_SAYISI:
            ornekler[tur].append(kismi_gizle(tur, deger))

    for n, (metin, ipucu) in enumerate(birimler(yol)):
        if n >= _HUCRE_SINIRI:
            break
        for b in tespit_et(metin, ipucu):
            ekle(b.tur, b.deger)
        for _konu, ifade in ozel_ifadeler(metin):
            # Özel nitelikli ifadeler her geçişte sayılır (her hasta kaydında "tanı" geçer).
            ozel_sayi += 1
            if ornek and len(ornekler.setdefault("OZEL", [])) < ORNEK_SAYISI \
                    and ifade.lower() not in [o.lower() for o in ornekler["OZEL"]]:
                ornekler["OZEL"].append(ifade)

    sayilar = {t: len(k) for t, k in gorulen.items() if k}
    if ozel_sayi:
        sayilar["OZEL"] = ozel_sayi
    ornekler = {t: o for t, o in ornekler.items() if o}
    return sayilar, ornekler


def tum_bilgisayar() -> list[str]:
    """"Tüm bilgisayar" taramasının kökleri: Windows'ta yerel sabit diskler
    (ağ ve USB sürücüleri hariç), diğer sistemlerde ``/``."""
    if os.name != "nt":
        return ["/"]
    import ctypes  # yalnızca sürücü türünü sormak için (ağ işlemi değildir)
    kokler = []
    for harf in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        kok = f"{harf}:\\"
        if os.path.exists(kok) and ctypes.windll.kernel32.GetDriveTypeW(kok) == 3:  # DRIVE_FIXED
            kokler.append(kok)
    return kokler


# Windows'ta bulutta duran (bilgisayara inmemiş) dosya nitelikleri. Okunursa
# OneDrive onları indirir; izci bu dosyalara dokunmaz.
_BULUT = 0x1000 | 0x40000 | 0x400000  # OFFLINE | RECALL_ON_OPEN | RECALL_ON_DATA_ACCESS
# Bulutla eşitlenen klasör adları (katlanmış). Bu klasörlerdeki dosyalar
# bilgisayarda da durur; izci onları diskten okur, buluta bağlanmaz.
_BULUT_ADLARI = {"google drive", "my drive", "dropbox", "icloud drive", "iclouddrive", "yandex.disk", "box", "mega"}


def bulut_klasoru_mu(ad: str) -> bool:
    """OneDrive, Dropbox, Google Drive gibi bulutla eşitlenen bir klasör adı mı?

    >>> bulut_klasoru_mu("OneDrive - Firma A.Ş."), bulut_klasoru_mu("Dropbox"), bulut_klasoru_mu("Belgeler")
    (True, True, False)
    """
    k = katla(ad).strip()
    return k.startswith("onedrive") or k in _BULUT_ADLARI


# Linux/macOS'ta "/" taranırken kökte girilmeyen sistem klasörleri
_KOK_SISTEM = {
    "proc", "sys", "dev", "run", "usr", "bin", "sbin", "lib", "lib32", "lib64", "boot", "etc",
    "var", "snap", "opt", "tmp", "srv", "lost+found", "System", "Library", "Applications",
    "Volumes", "private", "cores",
}


def _oku(tam: str, ornek: bool):
    """Tek dosyayı okur; ayrı bir işlemde de çalışabilir."""
    bas = time.perf_counter()
    try:
        sayilar, ornekler = dosya_tara(tam, ornek)
        return sayilar, ornekler, "", time.perf_counter() - bas
    except Exception as e:  # bozuk, şifreli ya da metinsiz dosya taramayı durdurmaz
        return {}, {}, _hata_metni(e), time.perf_counter() - bas


def tara(
    kok: str | list[str],
    eski_gun: int = 730,
    boyut_siniri_mb: int = 100,
    ornek: bool = True,
    isci: int = 1,
    bulut_atla: bool = False,
    ilerleme=None,
    durdur=None,
) -> TaramaSonucu:
    """Klasör(ler)i ve alt klasörlerini tarar. Hiçbir dosya değiştirilmez.

    kok: tek klasör ya da klasör listesi (ör. :func:`tum_bilgisayar`).
    isci: aynı anda okunacak dosya sayısı (işlemci çekirdeği). 1 ise tek işlem.
    bulut_atla: OneDrive, Dropbox, Google Drive gibi bulutla eşitlenen klasörlere hiç girilmez.
    ilerleme(okunan, bulunan, yol) her belge bittiğinde çağrılır.
    durdur() True dönerse tarama o anda biter; o ana kadarki sonuç döner (``iptal=True``).
    """
    kokler = [os.path.abspath(k) for k in ([kok] if isinstance(kok, str) else kok)]
    for k in kokler:
        if not os.path.isdir(k):
            raise NotADirectoryError(f"Klasör bulunamadı: {k}")
    sonuc = TaramaSonucu(kok=kokler[0] if len(kokler) == 1 else ", ".join(kokler),
                         baslangic=time.time(), eski_gun=eski_gun)
    bildir = ilerleme or (lambda okunan, bulunan, yol: None)
    durmali = durdur or (lambda: False)

    is_listesi = _belgeleri_bul(kokler, sonuc, boyut_siniri_mb, bulut_atla)
    okunan = 0

    def bitti(d: DosyaSonucu, tam: str, cikti) -> None:
        nonlocal okunan
        d.sayilar, d.ornekler, hata, d.sure = cikti
        d.durum = "hata" if hata else "tarandi"
        d.aciklama = hata
        okunan += 1
        bildir(okunan, len(sonuc.dosyalar), d.yol)

    if isci <= 1:
        for d, tam in is_listesi:
            if durmali():
                sonuc.iptal = True
                break
            bitti(d, tam, _oku(tam, ornek))
    else:
        from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
        bekleyen: dict = {}
        with ProcessPoolExecutor(max_workers=isci) as havuz:
            try:
                for d, tam in is_listesi:
                    if durmali():
                        sonuc.iptal = True
                        break
                    bekleyen[havuz.submit(_oku, tam, ornek)] = (d, tam)
                    # Kuyruk kısa tutulur: durdurunca hemen biter, bellek şişmez
                    while len(bekleyen) >= isci * 2:
                        biten, _ = wait(bekleyen, return_when=FIRST_COMPLETED)
                        for f in biten:
                            bitti(*bekleyen.pop(f), f.result())
                        if durmali():
                            sonuc.iptal = True
                            break
                    if sonuc.iptal:
                        break
                if sonuc.iptal:
                    for f in bekleyen:
                        f.cancel()
                for f in list(bekleyen):
                    if not f.cancelled():
                        bitti(*bekleyen[f], f.result())
            finally:
                havuz.shutdown(wait=True, cancel_futures=True)

    if sonuc.iptal:
        sonuc.dosyalar = [d for d in sonuc.dosyalar if d.durum != "bekliyor"]
    sonuc.bitis = time.time()
    return sonuc


def _belgeleri_bul(kokler: list[str], sonuc: TaramaSonucu, boyut_siniri_mb: int, bulut_atla: bool = False):
    """Okunacak belgeleri (DosyaSonucu, tam yol) olarak verir; geri kalanını sonuca yazar."""
    sinir = boyut_siniri_mb * 1024 * 1024
    tek = len(kokler) == 1

    def hata(_e):
        sonuc.atlanan_klasor += 1

    for kok in kokler:
        kok_bulut = any(bulut_klasoru_mu(p) for p in os.path.normpath(kok).split(os.sep) if p)
        bulutta: dict[str, bool] = {kok: kok_bulut}
        for klasor, alt, dosyalar in os.walk(kok, onerror=hata):
            bu_bulut = bulutta.get(klasor, False)
            kalan = []
            for a in sorted(alt):
                tam = os.path.join(klasor, a)
                if bulut_klasoru_mu(a):
                    if bulut_atla:
                        sonuc.atlanan_bulut.append(os.path.relpath(tam, kok) if tek else tam)
                        continue
                    bulutta[tam] = True
                else:
                    bulutta[tam] = bu_bulut
                if (a.lower() in ATLANAN_KLASORLER or os.path.islink(tam) or _gizli_mi(a, tam)
                        or (klasor == "/" and a in _KOK_SISTEM)):
                    sonuc.atlanan_klasor += 1
                else:
                    kalan.append(a)
            alt[:] = kalan

            for ad in sorted(dosyalar):
                tam = os.path.join(klasor, ad)
                goreli = os.path.relpath(tam, kok) if tek else tam
                sonuc.gorulen_dosya += 1
                kucuk = ad.lower()
                if ad.startswith("~$"):
                    continue
                if kucuk.endswith(".anahtar.json"):
                    sonuc.anahtar_dosyalari.append(goreli)
                    continue
                uzanti = os.path.splitext(kucuk)[1]
                if uzanti not in DESTEKLENEN and uzanti not in TARANAMAYAN:
                    continue
                try:
                    st = os.lstat(tam)
                except OSError:
                    continue
                if stat.S_ISLNK(st.st_mode):
                    continue
                if uzanti in TARANAMAYAN:
                    sonuc.taranamayan.append((goreli, TARANAMAYAN[uzanti]))
                    continue
                d = DosyaSonucu(goreli, st.st_size, st.st_mtime, durum="bekliyor", bulut=bu_bulut)
                sonuc.dosyalar.append(d)
                if getattr(st, "st_file_attributes", 0) & _BULUT:
                    d.durum, d.aciklama = "atlandi", "bulutta, bilgisayara inmemiş"
                elif st.st_size > sinir:
                    d.durum, d.aciklama = "atlandi", f"{boyut_siniri_mb} MB'tan büyük"
                else:
                    yield d, tam  # okununca "tarandi" olur
def _hata_metni(e: Exception) -> str:
    m = str(e)
    if "okunabilir metin bulunamadı" in m:
        return "metin yok (taranmış belge olabilir)"
    if "şifreli" in m or "encrypted" in m.lower() or "password" in m.lower():
        return "açılamadı (şifreli ya da bozuk)"
    if isinstance(e, PermissionError):
        return "erişim izni yok"
    return f"açılamadı ({type(e).__name__})"
