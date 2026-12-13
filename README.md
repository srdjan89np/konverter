# Konverter fajlova (web)

Besplatan konverter slika, videa, zvuka i dokumenata koji radi u pregledaču.
Fajlovi se ne šalju ni na jedan server — sve se obrađuje na uređaju korisnika.

**Sajt:** https://srdjan89np.github.io/konverter/

## Šta konvertuje

| Ulaz | Izlaz |
|---|---|
| Slike: jpg, png, webp, gif, bmp, avif, svg, heic | jpg, png, webp, bmp, ico, pdf (i više slika u jedan PDF) |
| Video: mp4, mkv, mov, avi, webm, 3gp… | mp4, webm, mkv, mov, avi, gif, mp3, wav, ogg, m4a, flac |
| Zvuk: mp3, wav, ogg, flac, m4a, aac, opus | mp3, wav, ogg, m4a, flac, opus |
| PDF | png, jpg (svaka stranica), txt |
| Word (docx) | pdf, html, txt |
| txt, md, html | pdf, html, txt |
| Tabele: xlsx, xls, ods, csv | xlsx, ods, csv, html, pdf |

## Kompresija

Režim **Kompresuj** smanjuje fajlove. Biraš jačinu (slabo, srednje ili jako) ili upišeš ciljnu veličinu u MB.

- Slike: JPG ostaje JPG, a ostale slike postaju WebP. Po potrebi se smanjuju i dimenzije.
- GIF animacije: manje dimenzije, manje boja i manje sličica u sekundi.
- Video postaje MP4 (H.264), a uz ciljnu veličinu se sam računa bitrate.
- Zvuk postaje MP3.
- PDF se pretvara u slike stranica, pa tekst više ne može da se označi.
- Word, Excel i PowerPoint (docx, xlsx, pptx, odt, ods, odp): smanjuju se ugrađene slike.
- Ostali fajlovi se pakuju u ZIP.

Ako rezultat nije manji od originala, zadržava se original.
Direktan link na ovaj režim: https://srdjan89np.github.io/konverter/#kompresuj

## Postavljanje na GitHub Pages

1. Na https://github.com/new napravi **javni** repozitorijum pod imenom `konverter`.
2. Klikni **uploading an existing file** i prevuci `index.html` i `README.md`, pa **Commit changes**.
3. Idi na **Settings → Pages**, pod *Branch* izaberi `main` i `/ (root)`, pa klikni **Save**.
4. Za minut-dva sajt je na `https://srdjan89np.github.io/konverter/`.

Za izmene samo ponovo otpremi novi `index.html`.

## Tehnologije

Sve biblioteke se učitavaju sa jsDelivr CDN-a tek kad zatrebaju:
FFmpeg.wasm (video/zvuk), pdf.js, jsPDF, html2pdf.js, mammoth (docx),
SheetJS (tabele), marked (Markdown), heic2any, JSZip.

## Ograničenja

- Prva konverzija videa preuzima FFmpeg (~30 MB). Video se konvertuje sporije nego
  u desktop programu; najbolje za fajlove do nekoliko stotina MB.
- PDF → Word i PowerPoint fajlovi nisu podržani u pregledaču. Za njih koristi desktop
  verziju (`konverter.py`).
- Word → PDF zadržava tekst, naslove, tabele i slike, ali složen raspored može malo da odstupi.
