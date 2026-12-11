"""Tarama sonucunu HTML ve CSV rapora çevirir.

Raporda gerçek kişisel veri yer almaz: yalnızca sayılar ve isteğe bağlı
maskeli örnekler ("10*******46", "A**** Y*****"). Dosya yolları ise yer
alır, çünkü neyin nerede olduğunu bilmek raporun amacıdır; dosya adlarında
kişi adı geçebileceği için rapor kurum içinde tutulmalıdır.
"""

from __future__ import annotations

import csv
import html
import time

from . import __version__
from .tarayici import TUR_ADLARI, TaramaSonucu

RISK_ADI = {"yuksek": "Yüksek", "orta": "Orta", "dusuk": "Düşük", "yok": "-"}
_RISK_SIRA = {"yuksek": 0, "orta": 1, "dusuk": 2, "yok": 3}
LISTE_SINIRI = 200


def _tarih(t: float) -> str:
    return time.strftime("%d.%m.%Y", time.localtime(t))


def _sure(sn: float) -> str:
    if sn < 1:
        return "1 sn'den kısa"
    sn = int(sn)
    if sn < 60:
        return f"{sn} sn"
    if sn < 3600:
        return f"{sn // 60} dk {sn % 60} sn"
    return f"{sn // 3600} sa {sn % 3600 // 60} dk"


def _yas(gun: int) -> str:
    if gun >= 365:
        return f"{gun // 365} yıl"
    if gun >= 30:
        return f"{gun // 30} ay"
    return f"{gun} gün"


def _sayi(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _turler(sayilar: dict[str, int]) -> str:
    return ", ".join(f"{TUR_ADLARI[t]} {_sayi(sayilar[t])}" for t in TUR_ADLARI if sayilar.get(t))


def ozet(s: TaramaSonucu) -> dict:
    """Panel ve komut satırı için kısa özet."""
    taranan = [d for d in s.dosyalar if d.durum == "tarandi"]
    bulgulu = s.bulgulu
    return {
        "taranan": len(taranan),
        "bulgulu": len(bulgulu),
        "yuksek": sum(d.risk == "yuksek" for d in bulgulu),
        "orta": sum(d.risk == "orta" for d in bulgulu),
        "dusuk": sum(d.risk == "dusuk" for d in bulgulu),
        "eski_bulgulu": sum(s.eski_mi(d) for d in bulgulu),
        "okunamayan": sum(d.durum != "tarandi" for d in s.dosyalar) + len(s.taranamayan),
        "anahtar": len(s.anahtar_dosyalari),
        "bulut_bulgulu": sum(d.bulut for d in bulgulu),
        "atlanan_bulut": len(s.atlanan_bulut),
        "erisilemeyen": len(s.erisilemeyen),
        "sure": s.bitis - s.baslangic,
        "turler": s.tur_toplamlari(),
    }


# ------------------------------------------------------------------ CSV

def csv_yaz(s: TaramaSonucu, yol: str) -> str:
    """Dosya başına bir satır. Örnek değer içermez; Excel'de açılır (; ayraçlı)."""
    turler = list(TUR_ADLARI)
    simdi = s.bitis or time.time()
    with open(yol, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Dosya", "Durum", "Açıklama", "Öncelik", "Toplam kayıt",
                    *[TUR_ADLARI[t] for t in turler], "Boyut (KB)", "Son değişiklik", "Yaş (gün)", "Bulut klasörü"])
        for d in sorted(s.dosyalar, key=lambda d: (_RISK_SIRA[d.risk], -d.toplam, d.yol)):
            w.writerow([d.yol, {"tarandi": "tarandı", "atlandi": "atlandı", "hata": "okunamadı"}.get(d.durum, d.durum),
                        d.aciklama, RISK_ADI[d.risk], d.toplam, *[d.sayilar.get(t, 0) for t in turler],
                        round(d.boyut / 1024), _tarih(d.degisme), d.yas_gun(simdi), "evet" if d.bulut else ""])
        for y, bicim in s.taranamayan:
            w.writerow([y, "taranamadı", f"{bicim} desteklenmiyor", "", "", *[""] * len(turler), "", "", "", ""])
    return yol


# ------------------------------------------------------------------ HTML

_STIL = """
body{font:15px/1.55 "Segoe UI",system-ui,-apple-system,sans-serif;color:#1c1b19;background:#fff;margin:0}
main{max-width:1060px;margin:0 auto;padding:40px 32px 64px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:40px 0 8px;padding-bottom:6px;border-bottom:1px solid #d8d5cf}
p{margin:6px 0}.soluk{color:#6b6862}.kucuk{font-size:13px}
.not{background:#f4f2ee;border-left:3px solid #1c1b19;padding:10px 14px;margin:18px 0;font-size:14px}
.ozet{display:grid;grid-template-columns:repeat(4,1fr);gap:0;border:1px solid #d8d5cf;margin:18px 0}
.ozet div{padding:12px 14px;border-right:1px solid #d8d5cf}.ozet div:last-child{border-right:0}
.ozet b{display:block;font-size:24px;font-weight:600}.ozet span{font-size:13px;color:#6b6862}
table{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #e6e3de;vertical-align:top}
th{font-weight:600;border-bottom:1px solid #1c1b19;white-space:nowrap}
td.s{text-align:right;white-space:nowrap}th.s{text-align:right}
td.yol{word-break:break-all;min-width:180px;max-width:420px}
.yuksek{color:#9b1c1c;font-weight:600}.orta{color:#8a5a00;font-weight:600}
code{font:13px Consolas,monospace;color:#4a4843}
ul{margin:6px 0;padding-left:22px}
footer{margin-top:48px;font-size:13px;color:#6b6862;border-top:1px solid #d8d5cf;padding-top:10px}
@media print{main{padding:0}h2{break-after:avoid}tr{break-inside:avoid}}
"""


def _e(x) -> str:
    return html.escape(str(x))


def _tablo(basliklar: list[tuple[str, bool]], satirlar: list[list[tuple[str, str]]]) -> str:
    th = "".join(f'<th{" class=s" if sag else ""}>{_e(b)}</th>' for b, sag in basliklar)
    tr = "".join("<tr>" + "".join(f"<td{f' class={c}' if c else ''}>{h}</td>" for h, c in satir) + "</tr>"
                 for satir in satirlar)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>"


def _fazlasi(toplam: int) -> str:
    if toplam <= LISTE_SINIRI:
        return ""
    return f'<p class="soluk kucuk">İlk {LISTE_SINIRI} satır gösteriliyor; tamamı CSV dosyasında ({_sayi(toplam)}).</p>'


def html_yaz(s: TaramaSonucu, yol: str, ornek: bool = True) -> str:
    o = ozet(s)
    simdi = s.bitis or time.time()
    p: list[str] = []
    a = p.append
    a(f'<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">'
      f'<meta name="viewport" content="width=device-width,initial-scale=1">'
      f"<title>izci — KVKK ön test raporu</title><style>{_STIL}</style></head><body><main>")
    a("<h1>KVKK ön test raporu</h1>")
    a(f'<p class="soluk">{_e(_tarih(s.baslangic))} · Taranan yer: <code>{_e(s.kok)}</code> · '
      f"Süre: {_e(_sure(o['sure']))}</p>")
    if s.iptal:
        a('<div class="not"><b>Tarama yarıda durduruldu.</b> Bu rapor yalnızca o ana kadar okunan dosyaları içerir.</div>')
    a('<div class="not">Bu bir <b>ön testtir</b>: kişisel verinin nerede yoğunlaştığını gösterir. '
      "Tam bir kişisel veri envanteri, VERBİS kaydı ya da KVKK uyum belgesi değildir ve hukuki tavsiye yerine geçmez. "
      "Tespit kural tabanlıdır; bazı veriler kaçabilir, bazı bulgular yanlış olabilir. "
      "Raporda gerçek değer yazılmaz, ancak dosya yolları yazılır; raporu kurum içinde tutun.</div>")

    a('<div class="ozet">'
      f"<div><b>{_sayi(o['taranan'])}</b><span>belge tarandı</span></div>"
      f"<div><b>{_sayi(o['bulgulu'])}</b><span>belgede kişisel veri var</span></div>"
      f"<div><b>{_sayi(o['yuksek'])}</b><span>yüksek öncelikli belge</span></div>"
      f"<div><b>{_sayi(o['eski_bulgulu'])}</b><span>{_e(_yas(s.eski_gun))}dır değişmemiş, veri içeren belge</span></div>"
      "</div>")

    # Türler
    a("<h2>Bulunan veri türleri</h2>")
    if o["turler"]:
        a(_tablo([("Tür", False), ("Kayıt", True), ("Belge", True)],
                 [[(_e(TUR_ADLARI[t]), ""), (_sayi(n), "s"),
                   (_sayi(sum(1 for d in s.dosyalar if d.sayilar.get(t))), "s")]
                  for t, n in o["turler"].items()]))
        a('<p class="soluk kucuk">Kayıt: bir belgede aynı değer kaç kez geçerse geçsin bir kez sayılır; '
          "farklı belgelerdeki aynı değer ayrı sayılır. Özel nitelikli ifade (sağlık, adli sicil, din, sendika, "
          "biyometrik konulara işaret eden kelimeler) her geçişte sayılır ve yalnızca bir işarettir.</p>")
    else:
        a("<p>Taranan belgelerde kişisel veri bulunmadı.</p>")

    # Öncelikli belgeler
    sirali = sorted(s.bulgulu, key=lambda d: (_RISK_SIRA[d.risk], -d.toplam, d.yol))
    if sirali:
        a("<h2>Belgeler, öncelik sırasıyla</h2>")
        a('<p class="soluk kucuk">Yüksek: en az 10 hassas kayıt (T.C. kimlik, kart, IBAN, pasaport, özel nitelikli) '
          "ya da en az 100 kayıt. Orta: herhangi bir hassas kayıt ya da en az 10 kayıt. Düşük: diğerleri.</p>")
        bas = [("Belge", False), ("Öncelik", False), ("Kayıt", True), ("Türler", False), ("Son değişiklik", False)]
        if ornek:
            bas.append(("Maskeli örnek", False))
        satirlar = []
        for d in sirali[:LISTE_SINIRI]:
            satir = [(_e(d.yol) + (' <span class="soluk kucuk">· bulut</span>' if d.bulut else ""), "yol"), (RISK_ADI[d.risk], d.risk), (_sayi(d.toplam), "s"),
                     (_e(_turler(d.sayilar)), ""),
                     (_e(_tarih(d.degisme)) + (f' <span class="soluk">({_e(_yas(d.yas_gun(simdi)))})</span>'
                                               if s.eski_mi(d) else ""), "")]
            if ornek:
                ilk = [f"<code>{_e(v)}</code>" for t in TUR_ADLARI for v in d.ornekler.get(t, [])[:1]][:3]
                satir.append(("<br>".join(ilk), ""))
            satirlar.append(satir)
        a(_tablo(bas, satirlar))
        a(_fazlasi(len(sirali)))

    # Ana klasörler (büyük paylaşımlarda önce genel tablo)
    klasorler = s.klasorler()
    ana = s.ana_klasorler()
    if ana and len(ana) < len(klasorler):
        a("<h2>Ana klasörler</h2>")
        a('<p class="soluk kucuk">Taranan yerin ilk düzey alt klasörleri; altındaki tüm klasörler dahil.</p>')
        a(_tablo([("Klasör", False), ("Veri içeren belge", True), ("Kayıt", True), ("Türler", False)],
                 [[(_e(k), "yol"), (_sayi(n), "s"), (_sayi(t), "s"), (_e(_turler(tr)), "")]
                  for k, n, t, tr in ana[:LISTE_SINIRI]]))
        a(_fazlasi(len(ana)))
    if klasorler:
        a("<h2>Klasörler</h2>" if not (ana and len(ana) < len(klasorler)) else "<h2>Tüm klasörler</h2>")
        a(_tablo([("Klasör", False), ("Veri içeren belge", True), ("Kayıt", True), ("Türler", False)],
                 [[(_e(k), "yol"), (_sayi(n), "s"), (_sayi(t), "s"), (_e(_turler(tr)), "")]
                  for k, n, t, tr in klasorler[:LISTE_SINIRI]]))
        a(_fazlasi(len(klasorler)))

    # Eski belgeler
    eski = sorted((d for d in s.bulgulu if s.eski_mi(d)), key=lambda d: d.degisme)
    if eski:
        a(f"<h2>Uzun süredir dokunulmamış belgeler ({_e(_yas(s.eski_gun))} ve üstü)</h2>")
        a('<p class="soluk kucuk">Kişisel veri, işlendiği amaç için gerekli süreden uzun saklanmamalıdır. '
          "Bu belgelerin hâlâ gerekli olup olmadığına bakın.</p>")
        a(_tablo([("Belge", False), ("Son değişiklik", False), ("Kayıt", True), ("Türler", False)],
                 [[(_e(d.yol), "yol"), (f"{_e(_tarih(d.degisme))} ({_e(_yas(d.yas_gun(simdi)))})", ""),
                   (_sayi(d.toplam), "s"), (_e(_turler(d.sayilar)), "")] for d in eski[:LISTE_SINIRI]]))
        a(_fazlasi(len(eski)))

    # Bulut klasörleri
    if o["bulut_bulgulu"] or s.atlanan_bulut:
        a("<h2>Bulutla eşitlenen klasörler</h2>")
        if o["bulut_bulgulu"]:
            a(f"<p>Kişisel veri içeren {_sayi(o['bulut_bulgulu'])} belge OneDrive, Dropbox, Google Drive gibi "
              "bulutla eşitlenen bir klasörde (listede <i>bulut</i> diye işaretli). izci bu belgeleri "
              "bilgisayardaki kopyalarından okudu, buluta bağlanmadı; ancak aynı belgelerin bir kopyası da "
              "bulut hizmetinin sunucularında duruyor. Bulut hizmetinin sunucuları yurt dışındaysa bu, "
              "kişisel verinin yurt dışına aktarımı açısından ayrıca değerlendirilmelidir.</p>")
            a('<p class="soluk kucuk">Bulutta olup bilgisayara inmemiş dosyalar okunmadı; '
              "okunsaydı bulut hizmeti onları indirirdi. Bunlar aşağıda \"atlanan\" olarak listelenir.</p>")
        if s.atlanan_bulut:
            a(f"<p>İsteğiniz üzerine şu bulut klasörlerine hiç girilmedi:</p><ul>"
              + "".join(f"<li><code>{_e(y)}</code></li>" for y in s.atlanan_bulut[:LISTE_SINIRI]) + "</ul>")

    # maskeli anahtar dosyaları
    if s.anahtar_dosyalari:
        a("<h2>maskeli anahtar dosyaları</h2>")
        a("<p>Bu dosyalar maskelenmiş belgelerin <b>gerçek değerlerini</b> içerir. Gerekli değilse silin, "
          "gerekliyse erişimi kısıtlı bir yerde tutun.</p>")
        a("<ul>" + "".join(f"<li><code>{_e(y)}</code></li>" for y in s.anahtar_dosyalari[:LISTE_SINIRI]) + "</ul>")

    # Okunamayanlar
    okunamayan = [d for d in s.dosyalar if d.durum != "tarandi"]
    if s.erisilemeyen:
        a("<h2>Erişilemeyen klasörler</h2>")
        a('<p class="soluk kucuk">Erişim izni yok, ağ bağlantısı koptu ya da paylaşım kapalı. '
          "Bu klasörlerin içi taranmadı.</p>")
        a("<ul>" + "".join(f"<li><code>{_e(y)}</code></li>" for y in s.erisilemeyen[:LISTE_SINIRI]) + "</ul>")
        a(_fazlasi(len(s.erisilemeyen)))

    if okunamayan or s.taranamayan:
        a("<h2>Okunamayan ya da atlanan belgeler</h2>")
        a('<p class="soluk kucuk">Bu dosyalarda da kişisel veri olabilir; elle kontrol edin.</p>')
        satirlar = [[(_e(d.yol), "yol"), (_e(d.aciklama), "")] for d in okunamayan]
        satirlar += [[(_e(y), "yol"), (_e(f"{b} biçimi okunamıyor"), "")] for y, b in s.taranamayan]
        a(_tablo([("Dosya", False), ("Neden", False)], satirlar[:LISTE_SINIRI]))
        a(_fazlasi(len(satirlar)))

    a("<h2>Ne yapabilirsiniz</h2><ul>"
      "<li>Artık gerekmeyen belgeleri silin ya da imha politikanıza göre arşivleyin.</li>"
      "<li>Gerekli olanları herkesin erişebildiği ortak klasörlerden, masaüstünden ve indirilenlerden "
      "erişimi kısıtlı bir yere taşıyın.</li>"
      "<li>Bir belgeyi yapay zekâya ya da dışarıya göndermeniz gerekiyorsa önce "
      "<b>maskeli</b> ile maskeleyin: github.com/ahmettalha69/maskeli</li>"
      "<li>Bulguları KVKK danışmanınız ya da veri sorumlunuzla birlikte değerlendirin.</li></ul>")
    a(f"<footer>izci {_e(__version__)} · bu rapor bilgisayarınızda üretildi, hiçbir yere gönderilmedi · "
      f"{_sayi(s.gorulen_dosya)} dosyaya bakıldı, {_sayi(s.atlanan_klasor)} sistem/gizli klasör atlandı.</footer>")
    a("</main></body></html>")
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(p))
    return yol
