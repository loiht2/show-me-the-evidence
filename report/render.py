import sys, re, markdown
from pathlib import Path
import weasyprint
src = Path(sys.argv[1]); out = Path(sys.argv[2])
text = src.read_text(encoding="utf-8")
text = re.sub(r" · [가-힣]+", "", text)  # no Korean font installed: drop Korean labels in the PDF only
html = markdown.markdown(text, extensions=["tables"])
css = """
@page { size: A4; margin: 13mm 14mm 13mm 14mm;
  @bottom-right { content: counter(page) " / " counter(pages); font: 7.5pt 'DejaVu Sans'; color: #666; } }
body { font-family: 'DejaVu Sans Condensed', 'DejaVu Sans', sans-serif; font-size: 8.6pt; line-height: 1.32; color: #111; }
h1 { font-size: 12.5pt; margin: 0 0 5pt; }
h2 { font-size: 10pt; margin: 8pt 0 3pt; border-bottom: 0.6pt solid #999; padding-bottom: 1pt; break-after: avoid; }
p { margin: 2.5pt 0; }
ul, ol { margin: 2pt 0; padding-left: 13pt; } li { margin: 1pt 0; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0; font-size: 7.9pt; break-inside: auto; }
th, td { border: 0.5pt solid #aaa; padding: 1.6pt 3.5pt; vertical-align: top; text-align: left; }
h2 + p { break-after: avoid; } p:has(+ table) { break-after: avoid; }
th { background: #eee; } tr { break-inside: avoid; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 7.6pt; }
a { color: #1a4f9c; text-decoration: none; }
img { display: block; width: 72%; margin: 3pt auto; }
"""
weasyprint.HTML(string=f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{html}</body></html>",
                base_url=str(src.parent)).write_pdf(str(out))
print("pages:", len(weasyprint.HTML(string='x').render().pages) if False else "", out)
