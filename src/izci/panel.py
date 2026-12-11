"""izci paneli — terminal kullanmayanlar için masaüstü arayüzü.

    izci-panel            (pip install izci)
    python -m izci.panel

Bir klasör ya da tüm bilgisayar seçilir, "Taramayı başlat"a basılır;
bitince rapor tarayıcıda açılır. Panel internete bağlanmaz.
"""

from __future__ import annotations

import os
import queue
import subprocess  # yalnızca raporu/klasörü işletim sisteminde açmak için
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .cli import rapor_adi, varsayilan_isci
from .rapor import csv_yaz, html_yaz, ozet
from .tarayici import TUR_ADLARI, ag_suruculeri, tara, tum_bilgisayar

# ------------------------------------------------------------------ görünüm (sade, belge gibi)
ZEMIN = "#f7f6f3"
KART = "#ffffff"
METIN = "#1c1b19"
SOLUK = "#6b6862"
CIZGI = "#d8d5cf"
KIRMIZI = "#9b1c1c"
YAZI = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"
ESKI_SECENEKLERI = {"1 yıl": 365, "2 yıl": 730, "3 yıl": 1095, "5 yıl": 1825}


def _ac(yol: str) -> None:
    if sys.platform.startswith("win"):
        os.startfile(yol)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", yol])
    else:
        subprocess.Popen(["xdg-open", yol])


def _belgeler_klasoru() -> str:
    ev = os.path.expanduser("~")
    for ad in ("Documents", "Belgeler"):
        if os.path.isdir(os.path.join(ev, ad)):
            return os.path.join(ev, ad)
    return ev


def _sayi(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _stiller(kok: tk.Misc) -> None:
    st = ttk.Style(kok)
    st.theme_use("clam")
    st.configure(".", background=ZEMIN, foreground=METIN, font=(YAZI, 10))
    st.configure("TFrame", background=ZEMIN)
    st.configure("TLabel", background=ZEMIN)
    st.configure("Soluk.TLabel", foreground=SOLUK, font=(YAZI, 9))
    st.configure("Bolum.TLabel", font=(YAZI, 10, "bold"))
    st.configure("Baslik.TLabel", font=(YAZI, 17, "bold"))
    st.configure("Ozet.TLabel", font=(YAZI, 10), background=KART)
    st.configure("OzetSoluk.TLabel", font=(YAZI, 9), foreground=SOLUK, background=KART)
    st.configure("OzetBuyuk.TLabel", font=(YAZI, 13, "bold"), background=KART)
    st.configure("Kart.TFrame", background=KART)
    st.configure("TRadiobutton", background=ZEMIN)
    st.configure("TCheckbutton", background=ZEMIN)
    st.configure("Ana.TButton", background=METIN, foreground="#efece6", borderwidth=0,
                 font=(YAZI, 10, "bold"), padding=(16, 8), focuscolor=METIN)
    st.map("Ana.TButton", background=[("disabled", "#a9a59d"), ("active", "#3a3833")])
    st.configure("TButton", padding=(10, 6), background="#e9e6e0", borderwidth=0, focuscolor="#e9e6e0")
    st.map("TButton", background=[("active", CIZGI), ("disabled", "#f0eee9")])
    st.configure("Horizontal.TProgressbar", troughcolor="#e9e6e0", background=METIN, borderwidth=0,
                 lightcolor=METIN, darkcolor=METIN)


class Panel(ttk.Frame):
    def __init__(self, kok: tk.Tk):
        super().__init__(kok, padding=(24, 18, 24, 12))
        self.kok = kok
        self.kuyruk: queue.Queue = queue.Queue()
        self.dur = threading.Event()
        self.calisiyor = False
        self.son_rapor: str | None = None
        self.son_csv: str | None = None
        self.pack(fill="both", expand=True)

        # Başlık
        b = ttk.Frame(self)
        b.pack(fill="x")
        ttk.Label(b, text="izci", style="Baslik.TLabel").pack(side="left")
        ttk.Label(b, text="   Belgelerde kişisel veri nerede? KVKK ön testi",
                  style="Soluk.TLabel").pack(side="left", pady=(8, 0))
        ttk.Label(b, text="İnternete bağlanmaz", style="Soluk.TLabel").pack(side="right", pady=(8, 0))
        tk.Frame(self, bg=CIZGI, height=1).pack(fill="x", pady=(10, 14))

        # Alt bilgi
        a = ttk.Frame(self)
        a.pack(fill="x", side="bottom", pady=(10, 0))
        ttk.Label(a, text="Ön testtir, hukuki tavsiye değildir. Yalnızca kendi bilgisayarınızı ve "
                          "yetkili olduğunuz klasörleri tarayın.", style="Soluk.TLabel").pack(side="left")
        ttk.Label(a, text=f"v{__version__}", style="Soluk.TLabel").pack(side="right")

        # Nereyi
        ttk.Label(self, text="Nereyi tarayalım?", style="Bolum.TLabel").pack(anchor="w")
        self.kapsam = tk.StringVar(value="klasor")
        s1 = ttk.Frame(self)
        s1.pack(fill="x", pady=(6, 2))
        ttk.Radiobutton(s1, text="Klasörler", variable=self.kapsam, value="klasor",
                        command=self._kapsam_degisti).pack(side="left", anchor="n")
        self.liste = tk.Listbox(s1, height=3, relief="flat", bg=KART, fg=METIN, font=(YAZI, 10),
                                highlightthickness=1, highlightbackground=CIZGI, highlightcolor=METIN,
                                selectbackground="#e9e6e0", selectforeground=METIN, activestyle="none")
        self.liste.pack(side="left", fill="x", expand=True, padx=(12, 6))
        self.liste.insert("end", _belgeler_klasoru())
        dugmeler = ttk.Frame(s1)
        dugmeler.pack(side="left", anchor="n")
        self.klasor_dugmeleri = [
            ttk.Button(dugmeler, text="Klasör ekle…", command=self._klasor_sec),
            ttk.Button(dugmeler, text="Ağ klasörü ekle…", command=self._ag_klasoru),
            ttk.Button(dugmeler, text="Kaldır", command=self._kaldir),
        ]
        for d in self.klasor_dugmeleri:
            d.pack(fill="x", pady=(0, 3))
        s2 = ttk.Frame(self)
        s2.pack(fill="x", pady=(2, 0))
        ttk.Radiobutton(s2, text="Tüm bilgisayar", variable=self.kapsam, value="tum",
                        command=self._kapsam_degisti).pack(side="left")
        ttk.Label(s2, text="   yerel diskler; Windows, Program Files ve AppData atlanır, uzun sürebilir",
                  style="Soluk.TLabel").pack(side="left")

        # Ayarlar
        s3 = ttk.Frame(self)
        s3.pack(fill="x", pady=(14, 0))
        ttk.Label(s3, text="Eski sayılsın:").pack(side="left")
        self.eski = tk.StringVar(value="2 yıl")
        ttk.Combobox(s3, textvariable=self.eski, values=list(ESKI_SECENEKLERI), width=7,
                     state="readonly").pack(side="left", padx=(6, 6))
        ttk.Label(s3, text="ve üstü değişmemiş belgeler", style="Soluk.TLabel").pack(side="left")
        self.ornek = tk.BooleanVar(value=True)
        ttk.Checkbutton(s3, text="Rapora maskeli örnek ekle (10*******46 gibi)",
                        variable=self.ornek).pack(side="right")

        s35 = ttk.Frame(self)
        s35.pack(fill="x", pady=(8, 0))
        self.bulut_atla = tk.BooleanVar(value=False)
        ttk.Checkbutton(s35, text="OneDrive, Dropbox, Google Drive klasörlerini atla",
                        variable=self.bulut_atla).pack(side="left")
        ttk.Label(s35, text="   (atlanmazsa diskteki kopyaları okunur)",
                  style="Soluk.TLabel").pack(side="left")

        s4 = ttk.Frame(self)
        s4.pack(fill="x", pady=(8, 0))
        ttk.Label(s4, text="Rapor nereye:").pack(side="left")
        self.rapor_klasoru = tk.StringVar(value=_belgeler_klasoru())
        ttk.Entry(s4, textvariable=self.rapor_klasoru).pack(side="left", fill="x", expand=True, padx=(6, 6))
        ttk.Button(s4, text="Seç…", command=self._rapor_klasoru_sec).pack(side="left")

        # Başlat / durdur
        s5 = ttk.Frame(self)
        s5.pack(fill="x", pady=(18, 0))
        self.basla = ttk.Button(s5, text="Taramayı başlat", style="Ana.TButton", command=self.baslat)
        self.basla.pack(side="left")
        self.durdur = ttk.Button(s5, text="Durdur", command=self._durdur, state="disabled")
        self.durdur.pack(side="left", padx=(8, 0))
        self.cubuk = ttk.Progressbar(self, mode="determinate")
        self.cubuk.pack(fill="x", pady=(14, 4))
        self.ilerleme = ttk.Label(self, text="", style="Soluk.TLabel")
        self.ilerleme.pack(anchor="w")

        # Sonuç
        self.sonuc = ttk.Frame(self, style="Kart.TFrame", padding=(16, 12))
        self.sonuc.pack(fill="both", expand=True, pady=(12, 0))
        self.sonuc_yazi = ttk.Label(self.sonuc, text="Tarama sonucu burada görünecek.",
                                    style="OzetSoluk.TLabel", justify="left", wraplength=720)
        self.sonuc_yazi.pack(anchor="w")
        self.turler_yazi = ttk.Label(self.sonuc, text="", style="Ozet.TLabel", justify="left", wraplength=720)
        self.turler_yazi.pack(anchor="w", pady=(6, 0))
        d = ttk.Frame(self.sonuc, style="Kart.TFrame")
        d.pack(anchor="w", pady=(12, 0))
        self.rapor_dugmesi = ttk.Button(d, text="Raporu aç", state="disabled",
                                        command=lambda: self.son_rapor and _ac(self.son_rapor))
        self.rapor_dugmesi.pack(side="left")
        self.csv_dugmesi = ttk.Button(d, text="Listeyi Excel'de aç", state="disabled",
                                      command=lambda: self.son_csv and _ac(self.son_csv))
        self.csv_dugmesi.pack(side="left", padx=(8, 0))
        self.klasor_ac = ttk.Button(d, text="Rapor klasörünü aç", state="disabled",
                                    command=lambda: self.son_rapor and _ac(os.path.dirname(self.son_rapor)))
        self.klasor_ac.pack(side="left", padx=(8, 0))

    # ------------------------------------------------------------ seçimler
    def _kapsam_degisti(self) -> None:
        durum = "normal" if self.kapsam.get() == "klasor" else "disabled"
        self.liste.configure(state=durum)
        for d in self.klasor_dugmeleri:
            d.configure(state=durum)

    def _klasorler(self) -> list[str]:
        return list(self.liste.get(0, "end"))

    def _ekle(self, yol: str) -> None:
        yol = os.path.normpath(yol)
        if yol not in self._klasorler():
            self.liste.insert("end", yol)

    def _klasor_sec(self) -> None:
        k = filedialog.askdirectory(title="Taranacak klasör")
        if k:
            self._ekle(k)

    def _kaldir(self) -> None:
        for i in reversed(self.liste.curselection()):
            self.liste.delete(i)

    def _ag_klasoru(self) -> None:
        AgPenceresi(self.kok, self._ekle)

    def _rapor_klasoru_sec(self) -> None:
        k = filedialog.askdirectory(initialdir=self.rapor_klasoru.get() or None, title="Raporun kaydedileceği klasör")
        if k:
            self.rapor_klasoru.set(os.path.normpath(k))

    # ------------------------------------------------------------ tarama
    def baslat(self) -> None:
        if self.calisiyor:
            return
        if self.kapsam.get() == "tum":
            kokler = tum_bilgisayar()
            if not messagebox.askokcancel(
                    "Tüm bilgisayar",
                    "Şu diskler taranacak: " + ", ".join(kokler) + "\n\n"
                    "Belge sayısına göre 10 dakikadan bir saate kadar sürebilir. "
                    "Bu sırada bilgisayarı kullanmaya devam edebilirsiniz; istediğiniz an durdurabilirsiniz.",
                    parent=self.kok):
                return
        else:
            kokler = self._klasorler()
            if not kokler:
                messagebox.showerror("Klasör seçilmedi", "Taranacak en az bir klasör ekleyin.", parent=self.kok)
                return
        hedef = self.rapor_klasoru.get().strip().strip('"') or _belgeler_klasoru()
        if not os.path.isdir(hedef):
            messagebox.showerror("Rapor klasörü bulunamadı", f"Böyle bir klasör yok:\n{hedef}", parent=self.kok)
            return

        self.calisiyor = True
        self.dur.clear()
        self.basla.configure(state="disabled")
        self.durdur.configure(state="normal")
        for d in (self.rapor_dugmesi, self.csv_dugmesi, self.klasor_ac):
            d.configure(state="disabled")
        self.sonuc_yazi.configure(text="Taranıyor…")
        self.turler_yazi.configure(text="")
        self.ilerleme.configure(text="Dosyalar aranıyor…")
        self.cubuk.configure(mode="indeterminate")
        self.cubuk.start(12)
        ayar = dict(eski_gun=ESKI_SECENEKLERI.get(self.eski.get(), 730), ornek=self.ornek.get(),
                    bulut_atla=self.bulut_atla.get())
        threading.Thread(target=self._calis, args=(kokler, hedef, ayar), daemon=True).start()
        self.after(150, self._dinle)

    def _calis(self, kokler, hedef, ayar) -> None:
        try:
            sonuc = tara(kokler, eski_gun=ayar["eski_gun"], ornek=ayar["ornek"], isci=varsayilan_isci(),
                         bulut_atla=ayar["bulut_atla"], ilerleme=lambda n, b, y: self.kuyruk.put(("ilerleme", n, y)),
                         durdur=self.dur.is_set)
            rapor = html_yaz(sonuc, rapor_adi(hedef), ornek=ayar["ornek"])
            liste = csv_yaz(sonuc, os.path.splitext(rapor)[0] + ".csv")
            self.kuyruk.put(("bitti", sonuc, rapor, liste))
        except Exception as e:  # pragma: no cover
            self.kuyruk.put(("hata", f"{type(e).__name__}: {e}"))

    def _durdur(self) -> None:
        self.dur.set()
        self.durdur.configure(state="disabled")
        self.ilerleme.configure(text="Durduruluyor, okunmakta olan dosyalar bitiriliyor…")

    def _dinle(self) -> None:
        son = None
        try:
            while True:
                son = self.kuyruk.get_nowait()
                if son[0] != "ilerleme":
                    break
        except queue.Empty:
            pass
        if son and son[0] == "ilerleme":
            yol = son[2] if len(son[2]) < 90 else "…" + son[2][-88:]
            self.ilerleme.configure(text=f"{_sayi(son[1])} belge okundu · {yol}")
        elif son and son[0] == "bitti":
            self._bitti(*son[1:])
            return
        elif son and son[0] == "hata":
            self._sifirla()
            self.sonuc_yazi.configure(text="Tarama tamamlanamadı.")
            messagebox.showerror("Hata", son[1], parent=self.kok)
            return
        self.after(150, self._dinle)

    def _sifirla(self) -> None:
        self.calisiyor = False
        self.cubuk.stop()
        self.cubuk.configure(mode="determinate", value=0)
        self.basla.configure(state="normal")
        self.durdur.configure(state="disabled")

    def _bitti(self, sonuc, rapor, liste) -> None:
        self._sifirla()
        self.son_rapor, self.son_csv = rapor, liste
        o = ozet(sonuc)
        dk = int(o["sure"] // 60)
        sure = f"{dk} dk {int(o['sure'] % 60)} sn" if dk else f"{int(o['sure'])} sn"
        bas = "Tarama durduruldu. " if sonuc.iptal else ""
        self.ilerleme.configure(text=f"{bas}{_sayi(o['taranan'])} belge {sure} içinde tarandı.")
        satirlar = [
            f"{_sayi(o['bulgulu'])} belgede kişisel veri var: "
            f"{_sayi(o['yuksek'])} yüksek, {_sayi(o['orta'])} orta, {_sayi(o['dusuk'])} düşük öncelikli.",
        ]
        if o["eski_bulgulu"]:
            satirlar.append(f"{_sayi(o['eski_bulgulu'])} tanesi {self.eski.get()} ve daha uzun süredir değişmemiş.")
        if o["bulut_bulgulu"]:
            satirlar.append(f"{_sayi(o['bulut_bulgulu'])} tanesi OneDrive gibi bulutla eşitlenen klasörlerde.")
        if o["anahtar"]:
            satirlar.append(f"{o['anahtar']} maskeli anahtar dosyası bulundu (gerçek değer içerir).")
        if o["erisilemeyen"]:
            satirlar.append(f"{_sayi(o['erisilemeyen'])} klasöre erişilemedi; raporda listelendi.")
        if o["okunamayan"]:
            satirlar.append(f"{_sayi(o['okunamayan'])} dosya okunamadı ya da atlandı; raporda listelendi.")
        self.sonuc_yazi.configure(text="\n".join(satirlar), style="Ozet.TLabel")
        self.turler_yazi.configure(
            text="  ·  ".join(f"{TUR_ADLARI[t]} {_sayi(n)}" for t, n in o["turler"].items()) or
                 "Kişisel veri bulunmadı.", style="OzetSoluk.TLabel")
        for d in (self.rapor_dugmesi, self.csv_dugmesi, self.klasor_ac):
            d.configure(state="normal")
        _ac(rapor)


class AgPenceresi(tk.Toplevel):
    """Ağ paylaşımı ekleme: \\\\sunucu\\paylaşım yazılır ya da bağlı bir ağ sürücüsü seçilir."""

    def __init__(self, ust: tk.Misc, ekle):
        super().__init__(ust, bg=ZEMIN, padx=20, pady=16)
        self.title("Ağ klasörü ekle")
        self.transient(ust)
        self.resizable(False, False)
        self.ekle = ekle
        ttk.Label(self, text="Paylaşım yolu", style="Bolum.TLabel").pack(anchor="w")
        ttk.Label(self, text="Örnek: \\\\sunucu\\muhasebe  ya da  \\\\192.168.1.10\\ortak",
                  style="Soluk.TLabel").pack(anchor="w")
        self.yol = tk.StringVar()
        kutu = ttk.Entry(self, textvariable=self.yol, width=52)
        kutu.pack(fill="x", pady=(6, 12))
        kutu.focus_set()
        suruculer = ag_suruculeri()
        if suruculer:
            ttk.Label(self, text="ya da bağlı bir ağ sürücüsü seçin", style="Soluk.TLabel").pack(anchor="w")
            satir = ttk.Frame(self)
            satir.pack(anchor="w", pady=(4, 12))
            for s in suruculer:
                ttk.Button(satir, text=s, width=5, command=lambda s=s: self.yol.set(s)).pack(side="left", padx=(0, 4))
        self.durum = ttk.Label(self, text="", style="Soluk.TLabel")
        self.durum.pack(anchor="w")
        d = ttk.Frame(self)
        d.pack(fill="x", pady=(10, 0))
        self.tamam = ttk.Button(d, text="Ekle", style="Ana.TButton", command=self._kontrol)
        self.tamam.pack(side="right")
        ttk.Button(d, text="Vazgeç", command=self.destroy).pack(side="right", padx=(0, 8))
        self.bind("<Return>", lambda _e: self._kontrol())
        self.bind("<Escape>", lambda _e: self.destroy())

    def _kontrol(self) -> None:
        yol = self.yol.get().strip().strip('"').replace("/", "\\") if os.name == "nt" else self.yol.get().strip()
        if not yol:
            return
        self.tamam.configure(state="disabled")
        self.durum.configure(text="Bağlantı kontrol ediliyor…", foreground=SOLUK)
        sonuc: list = []
        # Erişilemeyen bir sunucuda Windows uzun süre bekleyebilir; panel donmasın diye ayrı iş parçacığında.
        threading.Thread(target=lambda: sonuc.append(os.path.isdir(yol)), daemon=True).start()
        self._bekle(yol, sonuc, 0)

    def _bekle(self, yol: str, sonuc: list, gecen: int) -> None:
        if not sonuc and gecen < 15000:
            self.after(200, self._bekle, yol, sonuc, gecen + 200)
            return
        if sonuc and sonuc[0]:
            self.ekle(yol)
            self.destroy()
            return
        self.tamam.configure(state="normal")
        self.durum.configure(
            text="Bu paylaşıma ulaşılamadı. Yolu, ağ bağlantısını ve erişim izninizi kontrol edin."
            if sonuc else "Sunucu 15 saniyede yanıt vermedi.", foreground=KIRMIZI)


def main() -> None:
    kok = tk.Tk()
    kok.title("izci — KVKK ön testi")
    kok.geometry("820x750")
    kok.minsize(720, 720)
    kok.configure(bg=ZEMIN)
    simge = os.path.join(os.path.dirname(__file__), "simge.png")
    if os.path.exists(simge):
        try:
            kok.iconphoto(True, tk.PhotoImage(file=simge))
        except tk.TclError:
            pass
    _stiller(kok)
    Panel(kok)
    kok.mainloop()


if __name__ == "__main__":
    main()
