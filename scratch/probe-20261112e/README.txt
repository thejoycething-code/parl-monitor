NWT Votes and Proceedings: mixed-raster scans (a background image plus text-mask layers per page, no text layer, no fonts).
src/ocr.py's page_images reads the layers one by one, which gives noise. Rendering the whole page first works:
  pdftoppm -r 300 -gray <pdf> <prefix>   (Poppler 26.11.0, installed on the Mini by Homebrew on 12 Nov 2026)
  tesseract <page>.pgm stdout -l eng --psm 6   (Tesseract 5.5.4, already installed, all language packs)
*.ocr.txt are that output. Each recorded vote is printed as 'Members for: <constituencies>. (N) / Members against: ... (N) / Members abstaining: ... (N)'.
Known OCR slip: 'Tu Nedhé-Wililideh' for Wiilideh on 2026-06-03.
