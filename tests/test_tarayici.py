import os

import pytest

from izci.tarayici import dosya_tara, risk_duzeyi, tara


def _bul(sonuc, ad):
    return next(d for d in sonuc.dosyalar if os.path.basename(d.yol) == ad)


def test_sayilar(klasor):
    s = tara(str(klasor))
    m = _bul(s, "musteriler.xlsx")
    assert m.sayilar["TCKN"] == 12
    # aynı IBAN ve telefon 12 satırda geçse de bir kez sayılır
    assert m.sayilar["IBAN"] == 1
    assert m.sayilar["TELEFON"] == 1
    assert m.risk == "yuksek"

    r = _bul(s, "rapor_yazisi.docx")
    assert r.sayilar["TCKN"] == 1
    assert r.sayilar["EPOSTA"] == 1
    assert r.sayilar["OZEL"] >= 2          # "tanısı", "diyabet", "Sağlık raporu"
    assert r.risk == "orta"

    assert _bul(s, "notlar.txt").toplam == 0
    p = _bul(s, "sozlesme.pdf")
    assert p.sayilar["TCKN"] == 1 and p.sayilar["IBAN"] == 1


def test_atlananlar(klasor):
    s = tara(str(klasor))
    adlar = {os.path.basename(d.yol) for d in s.dosyalar}
    assert "gizli.txt" not in adlar
    assert "paket.txt" not in adlar
    assert "~$musteriler.xlsx" not in adlar
    assert s.atlanan_klasor >= 2


def test_okunamayan_ve_anahtar(klasor):
    s = tara(str(klasor))
    assert [os.path.basename(y) for y, _ in s.taranamayan] == ["eski_liste.doc"]
    assert _bul(s, "bozuk.pdf").durum == "hata"
    assert [os.path.basename(y) for y in s.anahtar_dosyalari] == ["musteriler_maskeli.anahtar.json"]


def test_eski_dosya(klasor):
    s = tara(str(klasor), eski_gun=730)
    assert s.eski_mi(_bul(s, "personel.csv"))
    assert not s.eski_mi(_bul(s, "musteriler.xlsx"))


def test_boyut_siniri(klasor):
    s = tara(str(klasor), boyut_siniri_mb=0)
    assert all(d.durum == "atlandi" for d in s.dosyalar)


def test_paralel_ayni_sonuc(klasor):
    tek = tara(str(klasor), isci=1)
    cok = tara(str(klasor), isci=2)
    assert {d.yol: d.sayilar for d in tek.dosyalar} == {d.yol: d.sayilar for d in cok.dosyalar}


@pytest.mark.parametrize("isci", [1, 2])
def test_durdurma(klasor, isci):
    s = tara(str(klasor), isci=isci, durdur=lambda: True)
    assert s.iptal
    assert all(d.durum != "bekliyor" for d in s.dosyalar)


def test_birden_cok_kok(klasor):
    s = tara([str(klasor / "Muhasebe"), str(klasor / "Insan Kaynaklari")])
    assert all(os.path.isabs(d.yol) for d in s.dosyalar)
    assert s.tur_toplamlari()["TCKN"] == 14  # OneDrive klasörü kökler dışında


def test_ornekler_maskeli(klasor):
    sayilar, ornekler = dosya_tara(str(klasor / "Muhasebe" / "musteriler.xlsx"))
    assert len(ornekler["TCKN"]) == 3
    assert all("*" in o for o in ornekler["TCKN"])
    _, yok = dosya_tara(str(klasor / "Muhasebe" / "musteriler.xlsx"), ornek=False)
    assert yok == {}


def test_klasor_yoksa():
    with pytest.raises(NotADirectoryError):
        tara("/olmayan/klasor/izci")


def test_risk():
    assert risk_duzeyi({}) == "yok"
    assert risk_duzeyi({"KISI": 150}) == "yuksek"
    assert risk_duzeyi({"OZEL": 1}) == "orta"


def test_bulut_klasoru_isaretlenir(klasor):
    s = tara(str(klasor))
    t = _bul(s, "teklif.txt")
    assert t.bulut and t.sayilar["TCKN"] == 1
    assert not _bul(s, "musteriler.xlsx").bulut


def test_bulut_atla(klasor):
    s = tara(str(klasor), bulut_atla=True)
    assert "teklif.txt" not in {os.path.basename(d.yol) for d in s.dosyalar}
    assert s.atlanan_bulut == ["OneDrive - Firma"]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFO yalnızca Linux/macOS'ta")
def test_takilan_dosya_zaman_asimiyla_atlanir(klasor):
    # Yazanı olmayan bir FIFO açılınca sonsuza kadar bekler: kopan ağ bağlantısının benzeri.
    os.mkfifo(klasor / "Muhasebe" / "takilan.txt")
    s = tara(str(klasor), isci=2, zaman_asimi=3)
    t = _bul(s, "takilan.txt")
    assert t.durum == "hata" and "okunamadı" in t.aciklama
    assert _bul(s, "musteriler.xlsx").sayilar["TCKN"] == 12   # tarama devam etti


def test_erisilemeyen_kok(klasor):
    s = tara([str(klasor / "Muhasebe"), str(klasor / "yok_boyle_paylasim")])
    assert s.erisilemeyen == [str(klasor / "yok_boyle_paylasim")]
    assert s.tur_toplamlari()["TCKN"] >= 12


def test_ana_klasorler(klasor):
    s = tara(str(klasor))
    ana = {k: n for k, n, _t, _tr in s.ana_klasorler()}
    assert ana["Insan Kaynaklari"] == 2      # alt klasör "Eski" dahil
    assert ana["Muhasebe"] == 2
    cok = tara([str(klasor / "Muhasebe"), str(klasor / "Insan Kaynaklari")])
    assert {k for k, *_ in cok.ana_klasorler()} == {str(klasor / "Muhasebe"), str(klasor / "Insan Kaynaklari" / "Eski"),
                                                     str(klasor / "Insan Kaynaklari")}


def test_ag_yolu():
    from izci.tarayici import ag_yolu_mu
    assert ag_yolu_mu("\\\\sunucu\\muhasebe")
    assert not ag_yolu_mu(str(os.getcwd()))
