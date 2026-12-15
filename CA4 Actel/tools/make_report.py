#!/usr/bin/env python3
"""docs/report.md -> docs/report.html (self-contained, RTL) [-> docs/report.pdf with --pdf]"""
import base64
import os
import re
import subprocess
import sys
import time

import markdown

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
md = open(os.path.join(DOCS, "report.md"), encoding="utf-8").read()
body = markdown.markdown(md, extensions=["tables", "fenced_code"])


def inline(m):
    path = os.path.join(DOCS, m.group(1))
    data = base64.b64encode(open(path, "rb").read()).decode()
    return 'src="data:image/png;base64,%s"' % data


body = re.sub(r'src="(diagrams/[^"]+\.png)"', inline, body)
html = """<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>گزارش CA4</title><style>
body{font-family:'Noto Naskh Arabic','DejaVu Sans',sans-serif;line-height:1.9;max-width:980px;margin:auto;padding:20px;font-size:15px}
table{border-collapse:collapse;width:100%%;margin:10px 0}th,td{border:1px solid #999;padding:4px 8px;text-align:right}
th{background:#eef}code,pre{direction:ltr;unicode-bidi:plaintext;font-family:'DejaVu Sans Mono',monospace;font-size:12px}
pre{background:#f5f5f5;padding:8px;text-align:left;overflow-x:auto}img{max-width:100%%;max-height:620px;display:block;margin:10px auto}
h1,h2,h3{color:#1a3a6a}
</style></head><body>%s</body></html>""" % body
out = os.path.join(DOCS, "report.html")
open(out, "w", encoding="utf-8").write(html)
print("wrote", os.path.normpath(out))
if "--pdf" in sys.argv:
    pdf = os.path.join(DOCS, "report.pdf")
    if os.path.exists(pdf):
        os.remove(pdf)
    p = subprocess.Popen(["google-chrome", "--headless", "--no-sandbox", "--disable-gpu",
                          "--no-pdf-header-footer", "--print-to-pdf=" + pdf, "file://" + os.path.abspath(out)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        time.sleep(1)
        if os.path.exists(pdf) and os.path.getsize(pdf) > 0:
            time.sleep(1)
            break
    p.kill()
    print("wrote", os.path.normpath(pdf))
