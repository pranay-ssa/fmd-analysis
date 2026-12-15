"""Render the workbook to PDF through Excel COM, then each page to PNG."""
import os
import subprocess

import pymupdf

D = "reports/clear_tag_rates_20261215"
XLSX = os.path.join(D, "FMD_Clear_Pass_Fail_Rates_20261215.xlsx")
OUT = os.path.join(D, "_render")
os.makedirs(OUT, exist_ok=True)
PDF = os.path.abspath(os.path.join(OUT, "wb.pdf"))

ps = (
    '$x = New-Object -ComObject Excel.Application; $x.Visible=$false; $x.DisplayAlerts=$false; '
    'try { $wb = $x.Workbooks.Open("%s"); $wb.ExportAsFixedFormat(0, "%s"); $wb.Close($false) } '
    'finally { $x.Quit() }' % (os.path.abspath(XLSX), PDF)
)
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=False)

doc = pymupdf.open(PDF)
print("pages", doc.page_count)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=110).save(os.path.join(OUT, f"p{i+1}.png"))
print("rendered to", OUT)
