import pytest

from izci.ozel import ozel_ifadeler


@pytest.mark.parametrize("metin", [
    "Hastanın tanısı: hipertansiyon", "TEŞHİS: grip", "Reçete no 123", "Engellilik oranı %40",
    "Adli sicil kaydı yoktur", "Sendika üyesidir", "Kan grubu A Rh+", "Parmak izi alındı",
    "istirahat raporu verildi", "ameliyatı yapıldı",
])
def test_bulur(metin):
    assert ozel_ifadeler(metin)


@pytest.mark.parametrize("metin", [
    "Ürün tanıtımı yapıldı", "Tanım: müşteri", "ilaç sektöründe satış", "Rapor ektedir",
    "Hastane caddesi No 5", "Sendikanın adresi", "", "Kronikleşmiş bir gecikme",
])
def test_bulmaz(metin):
    assert not ozel_ifadeler(metin)
