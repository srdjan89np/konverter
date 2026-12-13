# Konverter fajlova — slike, video, dokumenta

Jedan Python program sa grafičkim interfejsom i komandnom linijom.

## Instalacija

1. **Python 3.9+** — https://python.org (na Windowsu čekiraj „Add Python to PATH”)
2. **Pillow** (slike): `pip install pillow`
   - za HEIC slike sa iPhone-a još: `pip install pillow-heif`
3. **FFmpeg** (video i zvuk) — https://ffmpeg.org
   - Windows: `winget install ffmpeg`  ·  Mac: `brew install ffmpeg`  ·  Linux: `sudo apt install ffmpeg`
4. **LibreOffice** (dokumenta) — https://libreoffice.org
5. Opciono: **Poppler** (PDF → slika/tekst), **pandoc** (Markdown)

Ne treba ti sve — ako fali neki alat, rade samo konverzije kojima on ne treba.

## Korišćenje

**Grafički interfejs:** dupli klik na `konverter.py` ili `python konverter.py`
→ Dodaj fajlove → izaberi format → Konvertuj.

**Komandna linija:**

```
python konverter.py slika.png -f jpg -q 80 -w 1920
python konverter.py *.heic -f jpg -o konvertovano
python konverter.py film.mkv -f mp4
python konverter.py snimak.mp4 -f mp3
python konverter.py klip.mp4 -f gif -w 480
python konverter.py ugovor.docx -f pdf
python konverter.py dokument.pdf -f png       (svaka stranica posebna slika)
python konverter.py s1.jpg s2.jpg s3.jpg --jedan-pdf
python konverter.py --formati
```

| Opcija | Značenje |
|---|---|
| `-f` | ciljni format |
| `-o` | izlazni folder (podrazumevano isti kao original) |
| `-q` | kvalitet 10–100 (JPG/WebP kvalitet, CRF za video, bitrate za zvuk, DPI za PDF→slika) |
| `-w` | maksimalna širina u pikselima (slike, video, GIF) |

## Podržani formati

| Ulaz | Izlaz |
|---|---|
| Slike: jpg, png, webp, bmp, gif, tiff, ico, heic, avif | jpg, png, webp, bmp, gif, tiff, ico, pdf |
| Video: mp4, mkv, avi, mov, webm, flv, wmv, 3gp… | mp4, mkv, webm, avi, mov, gif, mp3, wav, ogg, flac, m4a |
| Zvuk: mp3, wav, ogg, flac, m4a, aac, opus, wma | mp3, wav, ogg, flac, m4a, opus |
| Tekst: docx, doc, odt, rtf, txt, html, md, epub | pdf, docx, odt, rtf, txt, html, md, epub |
| Tabele: xlsx, xls, ods, csv | pdf, xlsx, ods, csv, html |
| Prezentacije: pptx, ppt, odp | pdf, pptx, odp, png, jpg |
| PDF | png, jpg, txt, docx, html |

Postojeći fajlovi se nikad ne prepisuju — novi dobija ime `ime (1).ext`.
