<p align="center"><img src="https://raw.githubusercontent.com/ahmettalha69/izci/main/docs/logo.png" width="96" alt="izci"></p>

# izci

**İnternetsiz veri hijyeni: bilgisayardaki belgelerde Türkçe kişisel veri (KVKK) ön testi.** Bir klasörü ya da tüm bilgisayarı tarar; Word, Excel, PowerPoint, PDF, CSV ve metin dosyalarında T.C. kimlik, IBAN, telefon, e-posta, adres, isim gibi verilerin **nerede, ne kadar ve ne zamandır** durduğunu gösteren bir rapor çıkarır.

Tamamen bilgisayarınızda çalışır. Hiçbir dosya değiştirilmez, hiçbir şey internete gönderilmez, raporda gerçek değer yazılmaz.

> **Önce verini bul, sonra maskele.** izci kişisel verinin nerede olduğunu bulur; bir belgeyi yapay zekâya ya da dışarıya göndermeniz gerekirse [maskeli](https://github.com/ahmettalha69/maskeli) onu maskeler. Tespit motoru ikisinde ortaktır.

<p align="center"><img src="https://raw.githubusercontent.com/ahmettalha69/izci/main/docs/panel.png" width="640" alt="izci paneli"></p>

## Bu bir ön testtir

izci, kişisel verinin nerede yoğunlaştığını hızlıca görmenizi sağlar. **Tam bir kişisel veri envanteri, VERBİS kaydı ya da KVKK uyum belgesi değildir ve hukuki tavsiye yerine geçmez.** Tespit kural tabanlıdır: bazı veriler kaçabilir, bazı bulgular yanlış olabilir. Sonuçları KVKK danışmanınız ya da veri sorumlunuzla birlikte değerlendirin.

**Yalnızca kendi bilgisayarınızı ve taramaya yetkili olduğunuz klasörleri tarayın.**

## İndir ve çalıştır (Windows)

1. Son sürümden **[Izci.exe](https://github.com/ahmettalha69/izci/releases/latest/download/Izci.exe)** dosyasını indirin. Kurulum gerekmez.
2. Açın, **Bir klasör** ya da **Tüm bilgisayar**ı seçin, **Taramayı başlat**a basın.
3. Bitince rapor tarayıcıda açılır. Aynı adla bir de Excel'de açılan CSV listesi yazılır.

İlk açılışta Windows SmartScreen uyarısı çıkabilir: imzasız yeni uygulamalarda olağandır. "Ek bilgi → Yine de çalıştır" ile açılır. İndirdiğiniz dosyanın değişmediğini sürümdeki `Izci.exe.sha256` özetiyle doğrulayabilirsiniz.

## Rapor neyi gösterir

<p align="center"><img src="https://raw.githubusercontent.com/ahmettalha69/izci/main/docs/rapor.png" width="640" alt="Örnek rapor (uydurma verilerle)"></p>

- **Özet:** kaç belge tarandı, kaçında kişisel veri var, kaçı yüksek öncelikli, kaçı uzun süredir değişmemiş.
- **Veri türleri:** T.C. kimlik, kart, IBAN, pasaport, vergi kimlik, telefon, e-posta, adres, kişi adı, plaka, IP ve özel nitelikli veri ifadeleri.
- **Belgeler, öncelik sırasıyla:** her belgede hangi türden kaç kayıt olduğu ve isteğe bağlı maskeli örnekler (`10*******46`, `A**** Y*****`).
- **Klasörler:** verinin hangi klasörlerde toplandığı.
- **Uzun süredir dokunulmamış belgeler:** varsayılan 2 yıl; saklama süresi gözden geçirilmesi gerekenler.
- **maskeli anahtar dosyaları:** gerçek değerleri içeren `*.anahtar.json` dosyaları nerede.
- **Okunamayanlar:** eski `.doc`/`.xls`, şifreli ya da taranmış PDF gibi elle bakılması gerekenler.

Öncelik basit ve açıklanabilir bir kuraldır: en az 10 hassas kayıt (T.C. kimlik, kart, IBAN, pasaport, özel nitelikli) ya da en az 100 kayıt **yüksek**; herhangi bir hassas kayıt ya da en az 10 kayıt **orta**; gerisi **düşük**.

**Raporda gerçek değer yoktur, ama dosya yolları vardır.** Dosya adlarında kişi adı geçebileceği için raporu kurum içinde tutun. Maskeli örnek bile istemiyorsanız paneldeki kutuyu kaldırın (`--ornek-yok`).

## Tüm bilgisayarı taramak

"Tüm bilgisayar" seçilince yerel sabit diskler taranır (ağ ve USB sürücüleri hariç). Hızlı ve güvenli kalması için:

- Windows, Program Files, ProgramData, AppData, geri dönüşüm kutusu, gizli ve sistem klasörleri atlanır.
- Dosyalar birkaç işlemci çekirdeğiyle aynı anda okunur.
- 100 MB'tan büyük dosyalar okunmaz, raporda listelenir.
- OneDrive gibi bulutta olup bilgisayara inmemiş dosyalara dokunulmaz; yoksa tarama hepsini indirirdi.
- İsterseniz OneDrive, Dropbox, Google Drive klasörleri tamamen atlanır (`--bulut-atla`).
- İstediğiniz an **Durdur**a basabilirsiniz; o ana kadarki rapor yine yazılır.

Ölçüm (uydurma verili 1.000 belge: Excel, Word, PDF, CSV, metin; 3 çekirdek): **~5 saniye**, yani saniyede ~200 belge. Gerçek bir bilgisayarda disk hızına ve belge boyutuna göre birkaç bin belge genellikle birkaç dakikada biter.

## Ağ klasörleri (sunucu, NAS)

Paneldeki **Ağ klasörü ekle…** ile `\\sunucu\muhasebe` gibi bir paylaşım yazılır ya da bağlı bir ağ sürücüsü (`Z:`) seçilir; birden çok yerel ve ağ klasörü birlikte taranabilir. Ağda okuma yavaş olabileceği için:

- Bir dosya 5 dakikada okunamazsa (yavaş ağ ya da kopan bağlantı) atlanır, tarama devam eder; raporda "okunamadı" olarak yazılır.
- Erişilemeyen klasörler (izin yok, sunucu kapalı, bağlantı koptu) taramayı durdurmaz; raporda ayrıca listelenir.
- Büyük paylaşımlarda rapor önce **ana klasörler** özetini (ilk düzey alt klasörler, altındakiler dahil), sonra tüm klasörleri gösterir.

Komut satırında: `izci "\\sunucu\muhasebe" Z:\ --zaman-asimi 120`. "Tüm bilgisayar" taraması ağ sürücülerini içermez.

## OneDrive ve bulut klasörleri

izci hiçbir bulut hizmetine bağlanmaz. OneDrive, Dropbox ya da Google Drive klasörlerindeki dosyaların bir kopyası bilgisayarda da durur; izci yalnızca bu yerel kopyayı okur. Windows'ta "Belgeler" ve "Masaüstü" çoğu zaman OneDrive'a bağlı olduğu için bu klasörler de taranır. Raporda bu belgeler *bulut* diye işaretlenir, çünkü aynı verinin bir kopyası bulut hizmetinin sunucularında da durur. Yalnızca bulutta olup bilgisayara inmemiş dosyalar okunmaz.

## Geliştiriciler için

```bash
pip install izci
izci Belgeler                                # bir klasör
izci "D:\Ortak" "C:\Users\ali\Desktop"       # birden çok klasör
izci "\\sunucu\muhasebe" Z:\                # ağ paylaşımları
izci --tum-bilgisayar                        # tüm yerel diskler
izci Belgeler --cikti rapor.html --eski-gun 365 --ornek-yok
izci-panel                                   # masaüstü paneli
```

```python
import izci

sonuc = izci.tara("Belgeler", eski_gun=730, isci=3)
izci.html_yaz(sonuc, "rapor.html")
izci.csv_yaz(sonuc, "rapor.csv")
print(izci.ozet(sonuc))
```

Tespit [maskeli](https://github.com/ahmettalha69/maskeli) ile yapılır: T.C. kimlik, VKN, IBAN ve kart numaraları matematiksel doğrulamadan geçer; isimler sözlük ve bağlamla, Excel/CSV/Word tablolarında kolon başlığıyla ("Ad Soyad", "GSM") bulunur. Özel nitelikli veriler (KVKK m.6: sağlık, adli sicil, din, sendika, biyometrik) kural tabanlı olarak kesin bulunamaz; izci yalnızca bu konulara işaret eden kelimeleri ("tanısı", "reçete", "adli sicil") sayar.

Desteklenen biçimler: `.docx .xlsx .xlsm .pptx .pdf .csv .tsv .txt .md .log`

## İlkeler

- **Yerel:** kaynakta hiçbir ağ kütüphanesi yoktur; `tests/test_ag_yok.py` bunu ve internet kapalıyken çalıştığını her değişiklikte doğrular. HTML rapor da internetten hiçbir şey yüklemez.
- **Salt okunur:** taranan dosyalar yalnızca okunur.
- **Ham veri yok:** bulunan değerler dosya bitince bellekten atılır; rapora yalnızca sayılar ve maskeli örnekler yazılır. Testler raporda ham değer olmadığını doğrular.
- **Uydurma veri:** testlerdeki tüm değerler uydurmadır.

## Sınırlar

- Taranmış (fotoğraf) PDF'ler okunmaz (OCR yok); raporda "metin yok" olarak listelenir.
- Eski `.doc`, `.xls`, `.ppt`, e-posta ve arşiv dosyalarının içi okunmaz; raporda listelenir.
- İsim ve adres tespiti %100 değildir; sayılar tahmindir.
- Ağ sürücüleri "Tüm bilgisayar"a dahil değildir; "Ağ klasörü ekle" ile ayrıca seçilir.

## Benzer araçlar

Kurumsal ölçekte veri keşfi için ücretli ürünler vardır (GEODI, VERİKET, Microsoft Purview gibi). Açık kaynak tarayıcılar (piidigger, Hawk-eye, Octopii) Türkiye'ye özgü kimlik ve IBAN doğrulaması içermez. izci küçük ofisler, serbest çalışanlar ve ilk adımı atmak isteyenler için ücretsiz, tek dosyalık, Türkçe bir ön testtir.

## English

**izci** is a free, fully local pre-check that scans a folder or the whole computer for Turkish personal data (national ID, IBAN, phone, e-mail, address, names, health terms) in Word, Excel, PowerPoint, PDF, CSV and text files, and writes an HTML/CSV report with counts per file and folder, stale files and a simple priority. The report never contains raw values. It uses [maskeli](https://github.com/ahmettalha69/maskeli)'s detection engine. Not legal advice; scan only folders you are authorised to scan.

## Lisans

MIT
