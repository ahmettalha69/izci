import csv

from conftest import EPOSTA, IBAN, TC, TELEFON
from izci import csv_yaz, html_yaz, ozet, tara
from izci.cli import main


def _ham_degerler():
    return TC + [IBAN, IBAN.replace(" ", ""), TELEFON, TELEFON.replace(" ", ""), EPOSTA,
                 "Ahmet Yılmaz", "Ayşe Demir", "Mehmet Kaya"]


def test_raporda_ham_veri_yok(klasor, tmp_path):
    s = tara(str(klasor))
    h = open(html_yaz(s, str(tmp_path / "r.html")), encoding="utf-8").read()
    c = open(csv_yaz(s, str(tmp_path / "r.csv")), encoding="utf-8-sig").read()
    for deger in _ham_degerler():
        assert deger not in h, deger
        assert deger not in c, deger
    assert "musteriler.xlsx" in h and "musteriler.xlsx" in c
    assert "10*******" in h            # maskeli örnek var
    assert "Yüksek" in h
    assert "Bulutla eşitlenen klasörler" in h


def test_ornek_yok(klasor, tmp_path):
    s = tara(str(klasor), ornek=False)
    h = open(html_yaz(s, str(tmp_path / "r.html"), ornek=False), encoding="utf-8").read()
    assert "*******" not in h
    assert "Maskeli örnek" not in h


def test_csv_excel_uyumlu(klasor, tmp_path):
    s = tara(str(klasor))
    with open(csv_yaz(s, str(tmp_path / "r.csv")), encoding="utf-8-sig", newline="") as f:
        satirlar = list(csv.reader(f, delimiter=";"))
    assert satirlar[0][0] == "Dosya"
    ilk = satirlar[1]
    assert ilk[0].endswith("musteriler.xlsx") and ilk[3] == "Yüksek"
    assert any("eski_liste.doc" in s[0] and s[1] == "taranamadı" for s in satirlar)


def test_ozet(klasor):
    o = ozet(tara(str(klasor)))
    assert o["yuksek"] == 1
    assert o["eski_bulgulu"] == 1
    assert o["anahtar"] == 1
    assert o["okunamayan"] == 2


def test_komut_satiri(klasor, tmp_path, capsys):
    assert main([str(klasor), "--cikti", str(tmp_path / "r.html"), "--isci", "1"]) == 0
    cikti = capsys.readouterr().out
    assert "belgede kişisel veri var" in cikti
    assert (tmp_path / "r.html").exists() and (tmp_path / "r.csv").exists()
