#!/usr/bin/env python3
"""
Konverter multimedija fajlova — slike, video/audio i dokumenta.

Pokretanje:
  python konverter.py                         -> grafički interfejs
  python konverter.py fajl1 fajl2 -f pdf      -> komandna linija
  python konverter.py --formati               -> spisak podržanih formata

Zavisnosti:
  - Python 3.9+ i Pillow          (pip install pillow)          -> slike
  - FFmpeg                        (https://ffmpeg.org)           -> video i audio
  - LibreOffice                   (https://libreoffice.org)      -> dokumenta
  - Poppler (pdftoppm, pdftotext) (opciono)                      -> PDF u sliku/tekst
  - pandoc                        (opciono)                      -> Markdown
  - pillow-heif                   (opciono, pip install pillow-heif) -> HEIC slike
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

# ----------------------------------------------------------------------------
# Formati
# ----------------------------------------------------------------------------

SLIKE = {"jpg", "jpeg", "png", "webp", "bmp", "gif", "tiff", "tif", "ico", "heic", "heif", "avif"}
VIDEO = {"mp4", "mkv", "avi", "mov", "webm", "flv", "wmv", "m4v", "mpeg", "mpg", "3gp", "ts"}
AUDIO = {"mp3", "wav", "ogg", "flac", "m4a", "aac", "opus", "wma"}
DOKUMENTA = {"pdf", "docx", "doc", "odt", "rtf", "txt", "html", "htm", "md",
             "xlsx", "xls", "ods", "csv", "pptx", "ppt", "odp", "epub"}

# U šta se koja vrsta ulaza može pretvoriti
CILJEVI = {
    "slika":    ["jpg", "png", "webp", "bmp", "gif", "tiff", "ico", "pdf"],
    "video":    ["mp4", "mkv", "webm", "avi", "mov", "gif", "mp3", "wav", "ogg", "flac", "m4a"],
    "audio":    ["mp3", "wav", "ogg", "flac", "m4a", "opus"],
    "tekst":    ["pdf", "docx", "odt", "rtf", "txt", "html", "md", "epub"],
    "tabela":   ["pdf", "xlsx", "ods", "csv", "html"],
    "prezent":  ["pdf", "pptx", "odp", "png", "jpg"],
    "pdf":      ["png", "jpg", "txt", "docx", "html"],
}

TEKST_DOK = {"docx", "doc", "odt", "rtf", "txt", "html", "htm", "md", "epub"}
TABELE = {"xlsx", "xls", "ods", "csv"}
PREZENT = {"pptx", "ppt", "odp"}


def ext(p: Path | str) -> str:
    return Path(p).suffix.lower().lstrip(".")


def vrsta(p: Path | str) -> str | None:
    e = ext(p)
    if e in SLIKE:
        return "slika"
    if e in VIDEO:
        return "video"
    if e in AUDIO:
        return "audio"
    if e == "pdf":
        return "pdf"
    if e in TEKST_DOK:
        return "tekst"
    if e in TABELE:
        return "tabela"
    if e in PREZENT:
        return "prezent"
    return None


def moguci_ciljevi(fajlovi) -> list[str]:
    """Formati u koje se mogu pretvoriti SVI izabrani fajlovi."""
    skup = None
    for f in fajlovi:
        v = vrsta(f)
        c = set(CILJEVI.get(v, []))
        skup = c if skup is None else skup & c
    if not skup:
        return []
    redosled = [x for lst in CILJEVI.values() for x in lst]
    return sorted(skup, key=redosled.index)


# ----------------------------------------------------------------------------
# Pronalaženje alata
# ----------------------------------------------------------------------------

def nadji(ime: str, windows_putanje=()) -> str | None:
    p = shutil.which(ime)
    if p:
        return p
    if platform.system() == "Windows":
        for kand in windows_putanje:
            if Path(kand).exists():
                return kand
    if platform.system() == "Darwin" and ime == "soffice":
        mac = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
        if Path(mac).exists():
            return mac
    return None


def ffmpeg():
    return nadji("ffmpeg", [r"C:\ffmpeg\bin\ffmpeg.exe"])


def soffice():
    return nadji("soffice", [
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    ])


class GreskaKonverzije(Exception):
    pass


def pokreni(cmd: list[str]):
    kw = {}
    if platform.system() == "Windows":
        kw["creationflags"] = 0x08000000  # bez crnog prozora konzole
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", **kw)
    if r.returncode != 0:
        poruka = (r.stderr or r.stdout).strip().splitlines()[-5:]
        raise GreskaKonverzije("\n".join(poruka) or f"Komanda nije uspela: {cmd[0]}")
    return r


def slobodno_ime(putanja: Path) -> Path:
    """Ne prepisuje postojeći fajl: slika.png -> slika (1).png"""
    if not putanja.exists():
        return putanja
    i = 1
    while True:
        p = putanja.with_name(f"{putanja.stem} ({i}){putanja.suffix}")
        if not p.exists():
            return p
        i += 1


# ----------------------------------------------------------------------------
# Konverzija slika (Pillow)
# ----------------------------------------------------------------------------

def konvertuj_sliku(ulaz: Path, cilj: str, izlaz: Path, kvalitet: int, max_sirina: int | None):
    try:
        from PIL import Image, ImageOps
    except ImportError:
        raise GreskaKonverzije("Nedostaje Pillow. Instaliraj: pip install pillow")
    if ext(ulaz) in ("heic", "heif"):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            raise GreskaKonverzije("Za HEIC slike instaliraj: pip install pillow-heif")

    with Image.open(ulaz) as img:
        img = ImageOps.exif_transpose(img)  # ispravna rotacija sa telefona
        if max_sirina and img.width > max_sirina:
            visina = round(img.height * max_sirina / img.width)
            img = img.resize((max_sirina, visina), Image.LANCZOS)

        if cilj in ("jpg", "jpeg", "pdf", "bmp"):
            if img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGBA")
                pozadina = Image.new("RGB", img.size, (255, 255, 255))
                pozadina.paste(img, mask=img.split()[-1])
                img = pozadina
            elif img.mode != "RGB":
                img = img.convert("RGB")

        opcije = {}
        fmt = {"jpg": "JPEG", "tif": "TIFF"}.get(cilj, cilj.upper())
        if cilj in ("jpg", "jpeg"):
            opcije = {"quality": kvalitet, "optimize": True}
        elif cilj == "webp":
            opcije = {"quality": kvalitet}
        elif cilj == "png":
            opcije = {"optimize": True}
        elif cilj == "pdf":
            opcije = {"resolution": 150}
        elif cilj == "ico":
            opcije = {"sizes": [(s, s) for s in (16, 32, 48, 64, 128, 256) if s <= max(img.size)]}
        img.save(izlaz, fmt, **opcije)


def slike_u_jedan_pdf(ulazi: list[Path], izlaz: Path):
    from PIL import Image, ImageOps
    stranice = []
    for u in ulazi:
        im = ImageOps.exif_transpose(Image.open(u)).convert("RGB")
        stranice.append(im)
    stranice[0].save(izlaz, "PDF", resolution=150, save_all=True, append_images=stranice[1:])


# ----------------------------------------------------------------------------
# Konverzija videa i zvuka (FFmpeg)
# ----------------------------------------------------------------------------

def konvertuj_media(ulaz: Path, cilj: str, izlaz: Path, kvalitet: int, max_sirina: int | None):
    ff = ffmpeg()
    if not ff:
        raise GreskaKonverzije("FFmpeg nije pronađen. Instaliraj ga sa https://ffmpeg.org i dodaj u PATH.")

    # kvalitet 1-100 -> CRF (manji CRF = bolji kvalitet)
    crf = round(35 - (kvalitet / 100) * 17)          # 100 -> 18, 50 -> 26, 1 -> 35
    audio_kbps = 96 + round(kvalitet / 100 * 224)     # 96–320 kbps
    skala = f"scale='min({max_sirina},iw)':-2" if max_sirina else None

    cmd = [ff, "-hide_banner", "-y", "-i", str(ulaz)]

    if cilj == "gif":
        sirina = max_sirina or 480
        filt = (f"fps=12,scale='min({sirina},iw)':-1:flags=lanczos,split[a][b];"
                f"[a]palettegen[p];[b][p]paletteuse")
        cmd += ["-filter_complex", filt, "-loop", "0"]
    elif cilj in AUDIO:
        cmd += ["-vn"]
        cmd += {
            "mp3":  ["-c:a", "libmp3lame", "-b:a", f"{audio_kbps}k"],
            "ogg":  ["-c:a", "libvorbis", "-q:a", str(round(kvalitet / 10))],
            "opus": ["-c:a", "libopus", "-b:a", f"{min(audio_kbps, 256)}k"],
            "m4a":  ["-c:a", "aac", "-b:a", f"{audio_kbps}k"],
            "flac": ["-c:a", "flac"],
            "wav":  ["-c:a", "pcm_s16le"],
        }[cilj]
    else:
        if skala:
            cmd += ["-vf", skala]
        if cilj == "webm":
            cmd += ["-c:v", "libvpx-vp9", "-crf", str(crf + 6), "-b:v", "0",
                    "-c:a", "libopus", "-b:a", "128k"]
        elif cilj == "avi":
            cmd += ["-c:v", "mpeg4", "-q:v", str(max(2, round(10 - kvalitet / 12))),
                    "-c:a", "libmp3lame", "-b:a", "192k"]
        else:  # mp4, mkv, mov
            cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
            if cilj in ("mp4", "mov"):
                cmd += ["-movflags", "+faststart"]

    cmd.append(str(izlaz))
    pokreni(cmd)


# ----------------------------------------------------------------------------
# Konverzija dokumenata (LibreOffice / Poppler / pandoc)
# ----------------------------------------------------------------------------

LO_FILTERI = {
    "pdf": "pdf", "docx": "docx:MS Word 2007 XML", "odt": "odt", "rtf": "rtf",
    "txt": "txt:Text (encoded):UTF8", "html": "html", "xlsx": "xlsx:Calc MS Excel 2007 XML",
    "ods": "ods", "csv": "csv:Text - txt - csv (StarCalc):44,34,76", "pptx": "pptx",
    "odp": "odp", "png": "png", "jpg": "jpg", "epub": "epub",
}


def libreoffice(ulaz: Path, cilj: str, izlaz: Path, dodatno: list[str] = ()):
    so = soffice()
    if not so:
        raise GreskaKonverzije("LibreOffice nije pronađen. Instaliraj ga sa https://libreoffice.org")
    with tempfile.TemporaryDirectory() as tmp:
        # poseban profil da konverzija radi i kad je LibreOffice već otvoren
        profil = Path(tmp, "profil").as_uri()
        cmd = [so, f"-env:UserInstallation={profil}", "--headless", *dodatno,
               "--convert-to", LO_FILTERI.get(cilj, cilj), "--outdir", tmp, str(ulaz)]
        pokreni(cmd)
        rezultati = [p for p in Path(tmp).iterdir() if p.is_file()]
        if not rezultati:
            raise GreskaKonverzije("LibreOffice nije napravio izlazni fajl.")
        shutil.move(str(rezultati[0]), izlaz)


def konvertuj_dokument(ulaz: Path, cilj: str, izlaz: Path, kvalitet: int):
    ue = ext(ulaz)

    # Markdown (ulaz ili izlaz) -> pandoc
    if ue == "md" or cilj == "md":
        pd = shutil.which("pandoc")
        if not pd:
            raise GreskaKonverzije("Za Markdown je potreban pandoc: https://pandoc.org")
        if cilj == "pdf":  # md -> docx -> pdf preko LibreOffice
            with tempfile.TemporaryDirectory() as tmp:
                med = Path(tmp, ulaz.stem + ".docx")
                pokreni([pd, str(ulaz), "-o", str(med)])
                libreoffice(med, "pdf", izlaz)
            return
        pokreni([pd, str(ulaz), "-o", str(izlaz)])
        return

    if ue == "pdf":
        if cilj in ("png", "jpg"):
            pp = shutil.which("pdftoppm")
            if not pp:
                raise GreskaKonverzije("Za PDF u sliku je potreban Poppler (pdftoppm).")
            dpi = 72 + round(kvalitet / 100 * 228)  # 72–300 dpi
            prefiks = izlaz.with_suffix("")
            pokreni([pp, "-r", str(dpi), "-png" if cilj == "png" else "-jpeg", str(ulaz), str(prefiks)])
            return  # pravi stranica-1.png, stranica-2.png ...
        if cilj == "txt" and shutil.which("pdftotext"):
            pokreni([shutil.which("pdftotext"), "-layout", str(ulaz), str(izlaz)])
            return
        # PDF -> docx/html preko LibreOffice PDF uvoza
        libreoffice(ulaz, cilj, izlaz, ["--infilter=writer_pdf_import"])
        return

    libreoffice(ulaz, cilj, izlaz)


# ----------------------------------------------------------------------------
# Glavna funkcija
# ----------------------------------------------------------------------------

def konvertuj(ulaz, cilj: str, izlazni_folder=None, kvalitet: int = 85,
              max_sirina: int | None = None) -> Path:
    ulaz = Path(ulaz).resolve()
    cilj = cilj.lower().lstrip(".")
    if not ulaz.exists():
        raise GreskaKonverzije(f"Fajl ne postoji: {ulaz}")
    v = vrsta(ulaz)
    if v is None:
        raise GreskaKonverzije(f"Nepodržan format: .{ext(ulaz)}")
    if cilj not in CILJEVI[v]:
        raise GreskaKonverzije(f".{ext(ulaz)} ne može u .{cilj}. Moguće: {', '.join(CILJEVI[v])}")

    folder = Path(izlazni_folder) if izlazni_folder else ulaz.parent
    folder.mkdir(parents=True, exist_ok=True)
    izlaz = slobodno_ime(folder / f"{ulaz.stem}.{cilj}")

    if v == "slika":
        konvertuj_sliku(ulaz, cilj, izlaz, kvalitet, max_sirina)
    elif v in ("video", "audio"):
        konvertuj_media(ulaz, cilj, izlaz, kvalitet, max_sirina)
    else:
        konvertuj_dokument(ulaz, cilj, izlaz, kvalitet)
    return izlaz


# ----------------------------------------------------------------------------
# Grafički interfejs (tkinter)
# ----------------------------------------------------------------------------

def pokreni_gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    root = tk.Tk()
    root.title("Konverter fajlova — slike, video, dokumenta")
    root.geometry("760x560")
    root.minsize(620, 460)

    fajlovi: list[Path] = []
    folder_var = tk.StringVar(value="")
    format_var = tk.StringVar()
    kvalitet_var = tk.IntVar(value=85)
    sirina_var = tk.StringVar(value="")
    jedan_pdf_var = tk.BooleanVar(value=False)

    gl = ttk.Frame(root, padding=12)
    gl.pack(fill="both", expand=True)

    # --- lista fajlova
    ttk.Label(gl, text="Fajlovi za konverziju:", font=("", 10, "bold")).pack(anchor="w")
    okvir_liste = ttk.Frame(gl)
    okvir_liste.pack(fill="both", expand=True, pady=(4, 6))
    lista = tk.Listbox(okvir_liste, selectmode="extended", height=8)
    sb = ttk.Scrollbar(okvir_liste, orient="vertical", command=lista.yview)
    lista.configure(yscrollcommand=sb.set)
    lista.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    dugmad = ttk.Frame(gl)
    dugmad.pack(fill="x")

    def osvezi():
        lista.delete(0, "end")
        for f in fajlovi:
            lista.insert("end", f"[{vrsta(f) or '?'}]  {f.name}")
        opcije = moguci_ciljevi(fajlovi)
        cb["values"] = opcije
        if format_var.get() not in opcije:
            format_var.set(opcije[0] if opcije else "")
        azuriraj_pdf_opciju()
        status.set(f"{len(fajlovi)} fajl(ova)" if fajlovi else "Dodaj fajlove.")

    def dodaj():
        izabrani = filedialog.askopenfilenames(title="Izaberi fajlove")
        for p in izabrani:
            p = Path(p)
            if vrsta(p) and p not in fajlovi:
                fajlovi.append(p)
        osvezi()

    def ukloni():
        for i in reversed(lista.curselection()):
            fajlovi.pop(i)
        osvezi()

    def ocisti():
        fajlovi.clear()
        osvezi()

    ttk.Button(dugmad, text="➕ Dodaj fajlove", command=dodaj).pack(side="left")
    ttk.Button(dugmad, text="Ukloni izabrane", command=ukloni).pack(side="left", padx=6)
    ttk.Button(dugmad, text="Očisti listu", command=ocisti).pack(side="left")

    # --- podešavanja
    pod = ttk.LabelFrame(gl, text="Podešavanja", padding=10)
    pod.pack(fill="x", pady=10)
    pod.columnconfigure(1, weight=1)

    ttk.Label(pod, text="Pretvori u:").grid(row=0, column=0, sticky="w")
    cb = ttk.Combobox(pod, textvariable=format_var, state="readonly", width=12)
    cb.grid(row=0, column=1, sticky="w", padx=6)

    pdf_chk = ttk.Checkbutton(pod, text="Sve slike spoji u jedan PDF", variable=jedan_pdf_var)
    pdf_chk.grid(row=0, column=2, sticky="w")

    def azuriraj_pdf_opciju(*_):
        sve_slike = fajlovi and all(vrsta(f) == "slika" for f in fajlovi)
        if sve_slike and format_var.get() == "pdf" and len(fajlovi) > 1:
            pdf_chk.state(["!disabled"])
        else:
            jedan_pdf_var.set(False)
            pdf_chk.state(["disabled"])
    format_var.trace_add("write", azuriraj_pdf_opciju)

    ttk.Label(pod, text="Kvalitet:").grid(row=1, column=0, sticky="w", pady=6)
    kv_lbl = ttk.Label(pod, text="85")
    ttk.Scale(pod, from_=10, to=100, variable=kvalitet_var,
              command=lambda v: kv_lbl.config(text=str(int(float(v))))).grid(
        row=1, column=1, sticky="ew", padx=6)
    kv_lbl.grid(row=1, column=2, sticky="w")

    ttk.Label(pod, text="Maks. širina (px):").grid(row=2, column=0, sticky="w")
    ttk.Entry(pod, textvariable=sirina_var, width=10).grid(row=2, column=1, sticky="w", padx=6)
    ttk.Label(pod, text="prazno = originalna veličina (slike i video)",
              foreground="gray").grid(row=2, column=2, sticky="w")

    ttk.Label(pod, text="Izlazni folder:").grid(row=3, column=0, sticky="w", pady=6)
    ttk.Entry(pod, textvariable=folder_var).grid(row=3, column=1, sticky="ew", padx=6)

    def izaberi_folder():
        d = filedialog.askdirectory()
        if d:
            folder_var.set(d)
    ttk.Button(pod, text="Izaberi…", command=izaberi_folder).grid(row=3, column=2, sticky="w")
    ttk.Label(pod, text="prazno = isti folder kao original", foreground="gray").grid(
        row=4, column=1, sticky="w", padx=6)

    # --- napredak i log
    progres = ttk.Progressbar(gl, mode="determinate")
    progres.pack(fill="x")
    status = tk.StringVar(value="Dodaj fajlove.")
    ttk.Label(gl, textvariable=status).pack(anchor="w", pady=(4, 0))
    log = tk.Text(gl, height=6, state="disabled", wrap="word")
    log.pack(fill="both", expand=False, pady=6)

    def upisi(tekst):
        log.configure(state="normal")
        log.insert("end", tekst + "\n")
        log.see("end")
        log.configure(state="disabled")

    def rad(lista_f, cilj, folder, kval, sirina, jedan_pdf):
        uspeh = 0
        if jedan_pdf:
            try:
                fold = Path(folder) if folder else lista_f[0].parent
                izl = slobodno_ime(fold / "spojene_slike.pdf")
                slike_u_jedan_pdf(lista_f, izl)
                root.after(0, upisi, f"✔ {len(lista_f)} slika → {izl.name}")
                uspeh = len(lista_f)
            except Exception as e:
                root.after(0, upisi, f"✘ Greška: {e}")
            root.after(0, kraj, uspeh, len(lista_f))
            return
        for i, f in enumerate(lista_f, 1):
            root.after(0, status.set, f"Konvertujem {i}/{len(lista_f)}: {f.name}")
            try:
                izl = konvertuj(f, cilj, folder or None, kval, sirina)
                root.after(0, upisi, f"✔ {f.name} → {izl.name}")
                uspeh += 1
            except Exception as e:
                root.after(0, upisi, f"✘ {f.name}: {e}")
            root.after(0, progres.configure, {"value": i})
        root.after(0, kraj, uspeh, len(lista_f))

    def kraj(uspeh, ukupno):
        dugme.state(["!disabled"])
        status.set(f"Gotovo: {uspeh}/{ukupno} uspešno.")
        if uspeh < ukupno:
            messagebox.showwarning("Konverter", f"Neki fajlovi nisu konvertovani ({ukupno - uspeh}). Pogledaj log.")

    def start():
        if not fajlovi:
            messagebox.showinfo("Konverter", "Prvo dodaj fajlove.")
            return
        cilj = format_var.get()
        if not cilj:
            messagebox.showerror("Konverter", "Izabrani fajlovi nemaju zajednički izlazni format. "
                                 "Konvertuj ih u odvojenim grupama.")
            return
        sirina = None
        if sirina_var.get().strip():
            try:
                sirina = int(sirina_var.get())
            except ValueError:
                messagebox.showerror("Konverter", "Širina mora biti broj.")
                return
        dugme.state(["disabled"])
        progres.configure(maximum=len(fajlovi), value=0)
        threading.Thread(target=rad, daemon=True, args=(
            list(fajlovi), cilj, folder_var.get().strip(), kvalitet_var.get(),
            sirina, jedan_pdf_var.get())).start()

    dugme = ttk.Button(gl, text="▶  Konvertuj", command=start)
    dugme.pack(pady=4)

    # upozorenje za alate koji fale
    fali = []
    try:
        import PIL  # noqa
    except ImportError:
        fali.append("Pillow (slike): pip install pillow")
    if not ffmpeg():
        fali.append("FFmpeg (video/audio)")
    if not soffice():
        fali.append("LibreOffice (dokumenta)")
    if fali:
        upisi("⚠ Nije pronađeno: " + "; ".join(fali))

    # prevlačenje fajlova (ako je instaliran tkinterdnd2) — opciono
    osvezi()
    root.mainloop()


# ----------------------------------------------------------------------------
# Komandna linija
# ----------------------------------------------------------------------------

def main():
    if len(sys.argv) == 1:
        try:
            pokreni_gui()
            return
        except ImportError:
            print("tkinter nije dostupan — koristi komandnu liniju (python konverter.py -h).")
            return

    ap = argparse.ArgumentParser(description="Konverter slika, videa, zvuka i dokumenata.")
    ap.add_argument("fajlovi", nargs="*", help="ulazni fajlovi")
    ap.add_argument("-f", "--format", help="ciljni format, npr. jpg, mp4, mp3, pdf, docx")
    ap.add_argument("-o", "--izlaz", help="izlazni folder (podrazumevano: isti kao original)")
    ap.add_argument("-q", "--kvalitet", type=int, default=85, help="kvalitet 10–100 (podrazumevano 85)")
    ap.add_argument("-w", "--sirina", type=int, help="maksimalna širina u pikselima")
    ap.add_argument("--jedan-pdf", action="store_true", help="spoji sve slike u jedan PDF")
    ap.add_argument("--formati", action="store_true", help="prikaži podržane formate")
    a = ap.parse_args()

    if a.formati:
        for v, c in CILJEVI.items():
            print(f"{v:8} → {', '.join(c)}")
        print(f"\nFFmpeg: {ffmpeg() or 'NIJE pronađen'}")
        print(f"LibreOffice: {soffice() or 'NIJE pronađen'}")
        return
    if not a.fajlovi or not (a.format or a.jedan_pdf):
        ap.error("navedi fajlove i -f FORMAT")

    if a.jedan_pdf:
        ulazi = [Path(f) for f in a.fajlovi]
        fold = Path(a.izlaz) if a.izlaz else ulazi[0].parent
        fold.mkdir(parents=True, exist_ok=True)
        izl = slobodno_ime(fold / "spojene_slike.pdf")
        slike_u_jedan_pdf(ulazi, izl)
        print(f"✔ {len(ulazi)} slika → {izl}")
        return

    greske = 0
    for f in a.fajlovi:
        try:
            izl = konvertuj(f, a.format, a.izlaz, a.kvalitet, a.sirina)
            print(f"✔ {f} → {izl}")
        except Exception as e:
            greske += 1
            print(f"✘ {f}: {e}", file=sys.stderr)
    sys.exit(1 if greske else 0)


if __name__ == "__main__":
    main()
