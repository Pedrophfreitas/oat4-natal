"""Export the checked slide renders to a widescreen presentation PDF."""

import sys
from pathlib import Path
import json

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


STEM = sys.argv[1] if len(sys.argv) > 1 else "mecaniQA_oat4_nome_da_equipe"
WIDTH, HEIGHT = 720, 405
TITLES = (
    "Observabilidade em nuvem e predição de requisições",
    "Agenda",
    "Ambiente de observabilidade",
    "Requisições com sucesso",
    "Requisições com erro",
    "Coleta e preparação",
    "Baselines e partições",
    "Árvore de regressão",
    "Métricas de sucesso (2xx)",
    "Métricas de erro (4xx + 5xx)",
    "Considerações finais",
    "Referências",
)
REFERENCES = (
    "https://github.com/mecaniQA/app-monitoring",
    "https://prometheus.io/docs/prometheus/latest/querying/functions/#increase",
    "https://grafana.com/docs/grafana/latest/datasources/prometheus/",
    "https://scikit-learn.org/stable/modules/generated/sklearn.tree.DecisionTreeRegressor.html",
)

dashboards = json.loads(Path("work/natal-entrega.json").read_text(encoding="utf-8"))["dashboards"]
pdf = Canvas(f"outputs/{STEM}.pdf", pagesize=(WIDTH, HEIGHT), pageCompression=1)
pdf.setTitle(TITLES[0])
pdf.setSubject("MecâniQA Automotive Tech, OAT 4")
for page, title in enumerate(TITLES, start=1):
    figure = ImageReader(Path(f"work/check-{page:02d}.png").as_posix())
    assert figure.getSize() == (1920, 1080), "Render must match the original slide proportions"
    pdf.drawImage(figure, 0, 0, WIDTH, HEIGHT)
    section = f"slide-{page}"
    pdf.bookmarkPage(section)
    pdf.addOutlineEntry(title, section, level=0)
    if page == 3:
        pdf.linkURL("http://127.0.0.1:9090/targets", (35, 146, 365, 185), relative=0)
    if page in (4, 5):
        uid = {4: "natal-sucesso", 5: "natal-erros"}[page]
        pdf.linkURL("http://127.0.0.1:3000" + dashboards[uid]["url"], (35, 51, 450, 67), relative=0)
    if page == len(TITLES):
        for index, url in enumerate(REFERENCES):
            top = HEIGHT - (155 + index * 74) * 0.75
            pdf.linkURL(url, (35, top - 18, 428, top), relative=0)
    pdf.showPage()
pdf.save()
