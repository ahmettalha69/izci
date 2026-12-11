"""izci'nin hiçbir koşulda ağa çıkmadığını doğrular.

Kişisel veri arayan bir aracın kendisinin veri sızdırmadığını kanıtlaması gerekir:
1. Kaynak kodda hiçbir ağ kütüphanesi içe aktarılmaz.
2. İnternet tamamen kapatılsa bile tarama ve rapor çalışır.
"""

import ast
import pathlib
import socket

import pytest

import izci

KAYNAK = pathlib.Path(izci.__file__).parent
AG_MODULLERI = {
    "socket", "ssl", "urllib", "urllib3", "http", "requests", "httpx", "aiohttp", "ftplib",
    "smtplib", "telnetlib", "xmlrpc", "websocket", "websockets", "asyncio", "subprocess",
    "webbrowser",
}
# panel.py, ürettiği raporu işletim sisteminde açmak için subprocess kullanır
# ("open"/"xdg-open"); bu bir ağ işlemi değildir. Başka hiçbir istisna yoktur.
ISTISNALAR = {("panel.py", "subprocess")}


def test_kaynakta_ag_kutuphanesi_yok():
    bulunan = []
    for dosya in KAYNAK.rglob("*.py"):
        for dugum in ast.walk(ast.parse(dosya.read_text(encoding="utf-8"))):
            if isinstance(dugum, ast.Import):
                adlar = [a.name for a in dugum.names]
            elif isinstance(dugum, ast.ImportFrom):
                adlar = [dugum.module or ""]
            else:
                continue
            bulunan += [f"{dosya.name}: {a}" for a in adlar
                        if a.split(".")[0] in AG_MODULLERI and (dosya.name, a) not in ISTISNALAR]
    assert not bulunan, f"Ağ/dış süreç kütüphanesi bulundu: {bulunan}"


def test_raporda_dis_kaynak_yok(klasor, tmp_path):
    """HTML rapor açıldığında da internetten hiçbir şey yüklenmez (yazı tipi, betik, resim)."""
    h = open(izci.html_yaz(izci.tara(str(klasor)), str(tmp_path / "r.html")), encoding="utf-8").read()
    for iz in ("http://", "https://", "<script", "<link", "<img", "@import", "url("):
        assert iz not in h, iz


@pytest.fixture
def internet_kapali(monkeypatch):
    def engelle(*a, **k):
        raise AssertionError("izci ağ bağlantısı açmaya çalıştı!")

    for ad in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, ad, engelle)


def test_internet_kapaliyken_tarar(internet_kapali, klasor, tmp_path):
    s = izci.tara(str(klasor))
    assert s.tur_toplamlari()["TCKN"] == 15
    izci.html_yaz(s, str(tmp_path / "r.html"))
    izci.csv_yaz(s, str(tmp_path / "r.csv"))
