from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


root = Path(__file__).resolve().parents[1]
destination = root / "outputs" / "Roteiro_OAT4_NATAL.pdf"
for family, file in [("Segoe", "segoeui"), ("SegoeBold", "segoeuib")]:
    pdfmetrics.registerFont(TTFont(family, f"C:/Windows/Fonts/{file}.ttf"))

parts = [
    ("Pessoa 1", "Ambiente e coleta", [
        ("Slides 1 e 2", "Boa noite! Somos a equipe NATAL. Nosso objetivo foi acompanhar a API da MecâniQA e prever, para a hora seguinte, quantas requisições teriam sucesso e quantas apresentariam erro."),
        ("Slide 3", "A API, feita em Django, informa quantas requisições recebe. O Prometheus lê esses contadores a cada cinco segundos, e o Grafana mostra os resultados em gráficos. Na verificação, o status UP indicava que o Prometheus conseguia ler a API."),
        ("Slides 4 e 5", "O primeiro gráfico mostra os sucessos por hora, as respostas 2xx. O segundo mostra os erros e permite distinguir os problemas na requisição, classificados como 4xx, das falhas no servidor, classificadas como 5xx."),
        ("Slide 6", "A coleta foi planejada para 72 horas. Até o fechamento dos slides, tinham passado 28 horas. Em cada série, 19 tinham dados válidos e 9 ficaram em branco. Assim, uma hora sem medição não foi contada como zero. Agora, vamos ver como usamos esses dados para fazer as previsões."),
    ]),
    ("Pessoa 2", "Previsões e resultados", [
        ("Slides 7 e 8", "Comparamos sete formas simples de prever a próxima hora. Uma delas, chamada Lag 1h, repete o valor da hora anterior. Outras usam a média de várias horas. Também testamos uma árvore de regressão que usa a hora do dia e o tráfego recente para estimar o próximo valor."),
        ("Slides 9 e 10", "O MAE mostra quanto a previsão se afastou do valor observado, em média. O MSE dá mais peso aos desvios grandes. Nas primeiras 18 horas, o Lag 1h teve o menor MAE nas duas tabelas. O desvio médio foi de cerca de 297 requisições por hora para os sucessos e 61 para os erros."),
        ("Slides 11 e 12", "Nesse recorte, repetir a hora anterior funcionou melhor do que usar a árvore. A comparação teve apenas três horários válidos em comum, então o resultado ainda é parcial. Com mais dados, poderíamos verificar se essa vantagem continua. Agradecemos pela atenção!"),
    ])
]

pdf = canvas.Canvas(str(destination), pagesize=A4)
pdf.setTitle("Roteiro de apresentação | Equipe NATAL")
pdf.setAuthor("Equipe NATAL")
w, h = A4
left, right = 39, w - 39
ink = HexColor("#172F3B")
teal = HexColor("#0C635F")
muted = HexColor("#445B66")
rule = HexColor("#CEDAD8")

def label(x, y, content, size=10, bold=False, color=ink):
    pdf.setFillColor(color)
    pdf.setFont("SegoeBold" if bold else "Segoe", size)
    pdf.drawString(x, y, content)

def paragraph(x, top, width, words):
    p = Paragraph(escape(words), ParagraphStyle(
        "speech", fontName="Segoe", fontSize=11.7, leading=16,
        alignment=TA_LEFT, textColor=ink, splitLongWords=False,
    ))
    _, height = p.wrap(width, h)
    p.drawOn(pdf, x, top-height)
    return top-height

label(left, h-44, "OAT 4   /   EQUIPE NATAL", 10, True, teal)
label(left, h-84, "Roteiro de apresentação", 28, True)
label(left, h-108, "Observabilidade em nuvem e predição de requisições", 13, color=muted)
pdf.setStrokeColor(rule)
pdf.line(left, h-126, right, h-126)
top = h-148
for name, topic, blocks in parts:
    pdf.setFillColor(HexColor("#E9F3F0"))
    pdf.roundRect(left, top-25, right-left, 29, 4, fill=1, stroke=0)
    label(left+10, top-15, name, 13, True, teal)
    label(left+91, top-15, topic, 13, True)
    top -= 39
    for cue, words in blocks:
        label(left+2, top-11, cue, 10, True, teal)
        start = left+90
        top = paragraph(start, top, right-start-4, words) - 10
    top -= 7

if top < 37:
    raise ValueError(f"Body overlaps footer: {top}")
pdf.setStrokeColor(rule)
pdf.line(left, 37, right, 37)
label(left, 21, "Tempo estimado de fala: 3 minutos", 9.4, color=muted)
pdf.showPage()
pdf.save()
print(f"{destination} (bottom {top:.1f})")
