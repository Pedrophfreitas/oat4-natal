import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";

const runtimeModules = process.argv[2];
const team = process.argv[3] ?? "";
const authors = process.argv.slice(4);
const results = JSON.parse(await fs.readFile("work/natal-entrega.json", "utf-8"));
const number = (value, places = 0) => value.toLocaleString("pt-BR", {
  minimumFractionDigits: places, maximumFractionDigits: places,
});
const dateTime = (stamp) => `${stamp.slice(8,10)}/${stamp.slice(5,7)} às ${stamp.slice(11,16)}`;
const period = `${dateTime(results.start)} a ${dateTime(results.end)} (Bahia)`;
const lengths = [18, 36, 54, 72];
const ready = lengths.filter(hours => hours <= results.expected);
const teamFile = team
  ? team.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "")
  : "nome_da_equipe";
const stem = `mecaniQA_oat4_${teamFile}`;
const { FileBlob, PresentationFile } = await import(pathToFileURL(path.join(
  runtimeModules, "@oai", "artifact-tool", "dist", "artifact_tool.mjs"
)).href);
const deck = await PresentationFile.importPptx(await FileBlob.load("work/modelo.pptx"));
const logo = await fs.readFile("work/logo-on-white.png");
const [cover, agenda, infra, successDashboard, errorDashboard, data, conclusions, references] = deck.slides.items;
const baselines = conclusions.duplicate();
const model = baselines.duplicate();
const successScores = model.duplicate();
const errorScores = successScores.duplicate();
const ordered = [cover, agenda, infra, successDashboard, errorDashboard, data, baselines, model,
  successScores, errorScores, conclusions, references];
if (deck.slides.items.some((slide, index) => slide.id !== ordered[index].id)) {
  deck.slides.reorder(ordered.map(slide => slide.id));
}
for (const slide of ordered) {
  const image = slide.images.items[0];
  if (!image) continue;
  const { frame, crop, fit } = image;
  image.replace({ blob: logo, contentType: "image/png", alt: "UNEX" });
  image.fit = fit;
  image.frame = frame;
  if (crop) image.crop = crop;
}

const ink = "#151421";
const gray = "#505054";
const muted = "#575763";
const navy = "#16143C";
const line = "#DCDCE4";
const shade = "#F5F5F8";
const red = "#A52124";
const green = "#6B990B";
const font = "Poppins";
const caption = "MecâniQA Automotive Tech  |  OAT 4";
const brief = "Enunciado OAT 4, Observabilidade em Nuvem e Predição de Requisições";
const github = "https://github.com/mecaniQA/app-monitoring";
const prom = "https://prometheus.io/docs/prometheus/latest/querying/functions/#increase";
const grafana = "https://grafana.com/docs/grafana/latest/datasources/prometheus/";
const sklearn = "https://scikit-learn.org/stable/modules/generated/sklearn.tree.DecisionTreeRegressor.html";

function style(options = {}) {
  const { size = 15, color = gray, bold = false, align = "left", vertical = "top" } = options;
  return { typeface: font, fontSize: `${size}pt`, color, bold, alignment: align,
    verticalAlignment: vertical, wrap: "square", autoFit: "none", insets: 0 };
}

function write(shape, value, options) {
  shape.text = value;
  shape.text.style = style(options);
  return shape;
}

function text(slide, name, value, x, y, w, h, options) {
  const shape = slide.shapes.add({
    name,
    geometry: "textbox",
    position: { left: x, top: y, width: w, height: h },
    fill: "none",
    line: { fill: "none", width: 0, style: "solid" },
  });
  return write(shape, value, options);
}

function rect(slide, name, x, y, w, h, fill, stroke = "none") {
  return slide.shapes.add({ name, geometry: "rect",
    position: { left: x, top: y, width: w, height: h }, fill,
    line: { fill: stroke, width: stroke === "none" ? 0 : 1, style: "solid" } });
}

function existing(slide, value) {
  const matches = slide.shapes.items.filter(shape => shape.text.toString().trim() === value.trim());
  if (matches.length !== 1) throw new Error(`Expected one original textbox for "${value}" on slide ${slide.id}`);
  return matches[0];
}

function setHeader(slide, from, to) {
  existing(slide, from).text.replace(from, to);
  const footer = existing(slide, "Título da Apresentação");
  footer.text.replace("Título da Apresentação", caption);
  const page = existing(slide, "‹#›");
  const index = ordered.indexOf(slide);
  page.text = String(index + 1);
  page.text.style = style({ size: 9, color: "#727276", align: "right", vertical: "middle" });
}

function clearExampleBodies(slide) {
  for (const shape of slide.shapes.items) {
    if (shape.placeholder?.type === "body") shape.text = "";
  }
  const images = slide.images.items;
  for (const image of images.slice(1)) {
    if (typeof image.delete === "function") {
      image.delete();
    } else {
      // The body logo is the first picture. Hide only the model's sample photo.
      image.position = { left: 0, top: 0, width: 0, height: 0 };
    }
  }
}

function notes(slide, source, ...bullets) {
  slide.speakerNotes.text = [bullets.join("\n"), `Fontes\n${brief}`, ...source].join("\n");
}

function paragraphBlock(slide, { head, body, x = 47, y, w = 855 }) {
  text(slide, head, head, x, y, w, 26, { size: 15.5, color: ink, bold: true });
  text(slide, `${head} — detalhe`, body, x, y + 30, w, 56, { size: 14.5 });
}

function evidence(slide, x, y, w, h, label, detail) {
  rect(slide, "Área para a captura real", x, y, w, h, shade, line);
  text(slide, "Captura a inserir", label, x + 14, y + h / 2 - 32, w - 28, 33,
    { size: 17, color: navy, bold: true, align: "center" });
  text(slide, "O que deve aparecer na captura", detail, x + 22, y + h / 2 + 10, w - 44, 50,
    { size: 11, align: "center" });
}

function tables(slide, config) {
  const { values, widths, top, left = 47, rowHeights } = config;
  const width = widths.reduce((total, value) => total + value, 0);
  const height = rowHeights.reduce((total, value) => total + value, 0);
  const table = slide.tables.add({ rows: values.length, columns: widths.length,
    left, top, width, height, columnWidths: widths, values });
  table.styleOptions = { headerRow: false, firstColumn: false, bandedRows: false };
  const range = table.cells.block({ row: 0, column: 0, rowCount: values.length, columnCount: widths.length });
  range.assign({ margins: { left: 9, right: 6, top: 2, bottom: 2 }, anchor: "center" });
  table.borders.assign({ style: "solid", fill: line, width: 0.75 });
  for (let row = 0; row < values.length; row++) {
    table.rows[row].height = rowHeights[row];
    for (let column = 0; column < widths.length; column++) {
      const cell = table.getCell(row, column);
      cell.fill = row === 0 ? navy : row % 2 === 0 ? shade : "#FFFFFF";
      cell.text.style = style({ size: config.fontSize ?? 11.5, color: row === 0 ? "#FFFFFF" : ink,
        align: column === 0 ? "left" : "center", vertical: "middle", bold: row === 0 });
    }
  }
  return table;
}

const coverTitle = existing(cover, "Título da Apresentação");
coverTitle.position = { left: 27, top: 155, width: 906, height: 128 };
write(coverTitle, ["Observabilidade em nuvem", "e predição de requisições"],
  { size: 32, color: "#000000", bold: true, align: "center", vertical: "middle" });
text(cover, "Identificação da atividade", "MecâniQA Automotive Tech  |  OAT 4", 116, 296, 728, 35,
  { size: 16, color: navy, bold: true, align: "center" });
const coverAuthors = cover.shapes.items.find(shape => shape.text.toString().includes("Nome completo autor 1"));
coverAuthors.position = { left: 80, top: 343, width: 813, height: 25 };
write(coverAuthors, team ? `Equipe ${team}` : "Integrantes", { size: 13.5, color: ink, bold: true });
const listedAuthors = authors.length ? authors : ["Nomes completos dos integrantes a confirmar"];
const firstColumnLength = Math.max(1, Math.floor(listedAuthors.length / 2));
text(cover, "Integrantes — coluna esquerda", listedAuthors.slice(0, firstColumnLength),
  80, 372, 384, 88, { size: 13.5, color: ink });
if (listedAuthors.length > 1) {
  text(cover, "Integrantes — coluna direita", listedAuthors.slice(firstColumnLength),
    482, 372, 400, 88, { size: 13.5, color: ink });
}
text(cover, "Recorte dos resultados", `Resultados até ${dateTime(results.end)}`, 80, 466, 375, 23, { size: 11, color: muted });
existing(cover, "Feira de Santana, 2026").text.replace("Feira de Santana, 2026", "Itabuna, BA, 2026");
notes(cover, [], "Disciplina de Sistemas de Informação. Apresentação integrada de Computação em Nuvem e Modelos de Aprendizagem de Máquina.");

text(agenda, "Objetivo do MVP",
  "Monitorar o tráfego e antecipar o volume de sucessos e erros da API da MecâniQA.",
  29, 351, 270, 118, { size: 13, color: ink });
agenda.shapes.items.find(shape => shape.text.toString().includes("O objetivo dessa apresentação")).text = "";
const topics = [
  ["1. Ambiente", "API Django, Prometheus e Grafana"],
  ["2. Dashboards", "Sucesso (2xx) e erro (4xx e 5xx)"],
  ["3. Coleta", "Série de 72 horas com contagens horárias"],
  ["4. Predição", "Sete baselines e uma árvore de regressão"],
  ["5. Avaliação", "MAE e MSE em quatro partições cumulativas"],
];
const agendaShapes = agenda.shapes.items.filter(shape => shape.text.toString().includes("Resumo item"));
for (let i = 0; i < topics.length; i++) {
  const source = agendaShapes[i];
  const { left, top } = source.position;
  const [head, body] = topics[i];
  source.text = "";
  text(agenda, head, head, left + 7, top + 9, 260, 26, { size: 13.5, bold: true, color: ink });
  text(agenda, `${head} — detalhe`, body, left + 7, top + 39, 247, 65, { size: 11.5 });
}

setHeader(infra, "Título da Página", "Ambiente de observabilidade");
clearExampleBodies(infra);
text(infra, "Contexto da API",
  "Picos de tráfego e falhas nos endpoints da API afetam o atendimento das oficinas parceiras.",
  47, 127, 860, 56, { size: 15.5 });
const nodes = [
  ["API Django", "Expõe os contadores"],
  ["Prometheus", "Coleta e armazena métricas"],
  ["Grafana", "Consulta e exibe as séries"],
];
nodes.forEach(([head, body], i) => {
  const x = 47 + i * 298;
  rect(infra, head, x, 190, 264, 67, shade, line);
  text(infra, `${head} — nome`, head, x + 12, 201, 239, 24, { size: 14.5, color: navy, bold: true, align: "center" });
  text(infra, `${head} — função`, body, x + 8, 229, 247, 20, { size: 10.5, align: "center" });
  if (i < 2) text(infra, "Conexão", "→", x + 266, 204, 28, 33, { size: 19, color: green, align: "center" });
});
tables(infra, { values: [["Alvo verificado no Prometheus", "Estado", "Intervalo de raspagem"],
  [results.target.scrapeUrl, results.target.health.toUpperCase(), results.target.scrapeInterval]],
  widths: [475, 155, 230], top: 293, rowHeights: [42, 45], fontSize: 12 });
text(infra, "Origem da evidência", `Status consultado na API do Prometheus em ${dateTime(results.target.lastScrape)}.`,
  47, 396, 860, 32, { size: 12, color: muted });
notes(infra, [github, grafana], "Durante a banca, mostrar a tela Targets e a fonte Prometheus do Grafana, usando a instância da equipe.");

async function dashboard(slide, header, file, uid, subtitle) {
  setHeader(slide, "Título da Página", header);
  clearExampleBodies(slide);
  text(slide, "Séries consultadas", subtitle, 47, 118, 860, 29, { size: 14 });
  const bytes = await fs.readFile(file);
  slide.images.add({
    blob: new Uint8Array(bytes), contentType: "image/png", alt: subtitle, fit: "contain",
    position: { left: 55, top: 150, width: 850, height: 290 },
  });
  const label = `Abrir dashboard no Grafana  |  ${period}`;
  const source = text(slide, "Dashboard original", label, 47, 453, 860, 26, { size: 11.5 });
  source.text.get(label).link = { uri: "http://127.0.0.1:3000" + results.dashboards[uid].url, isExternal: true };
  notes(slide, [prom, grafana], "Gráfico elaborado a partir da consulta do dashboard ao Prometheus. O link abre a visualização local da equipe na máquina que executa o Grafana.");
}

await dashboard(successDashboard, "Requisições com sucesso", "work/natal-sucesso.png", "natal-sucesso",
  "Respostas HTTP 2xx por hora, com a mesma consulta do Grafana");
await dashboard(errorDashboard, "Requisições com erro", "work/natal-erros.png", "natal-erros",
  "Total de erros e séries 4xx e 5xx por hora, com as consultas do Grafana");

setHeader(data, "Preparação e Limpeza", "Coleta e preparação");
clearExampleBodies(data);
paragraphBlock(data, { head: "Recorte disponível da janela de 72 horas",
  body: `${period}. Das ${results.expected} horas decorridas, ${results.valid_success} válidas para sucesso e ${results.valid_errors} para erros.`, y: 123 });
const missing = results.series.find(row => row.success === null || row.errors === null);
const examples = [...new Set([results.series[0], missing, ...results.series.slice(-2)].filter(Boolean))];
tables(data, { values: [["Fim da janela (Bahia)", "Sucesso 2xx", "Erros 4xx e 5xx"],
  ...examples.map(row => [dateTime(row.time), ...[row.success, row.errors].map(value => value === null ? "Sem dado" : number(value, 1))])],
  widths: [336, 262, 262], top: 206, rowHeights: [32, ...examples.map(() => 31)], fontSize: 12 });
text(data, "Lacunas observadas",
  `${results.expected - results.valid_success} horas sem dados válidos de sucesso e ${results.expected - results.valid_errors} de erro. Contagens ausentes ficaram em branco no CSV.`,
  47, 386, 860, 42, { size: 13.5 });
text(data, "Método da contagem", "As contagens horárias são estimadas pelo incremento dos contadores do Prometheus.",
  47, 446, 860, 29, { size: 11.5, color: muted });
notes(data, [prom, "Comunicado do professor Lucas Almeida Silva sobre dados ausentes na OAT 4."], "Gerar 72 posições horárias. Marcar como ausente toda hora com menos de 95% das raspagens esperadas, falha registrada do alvo ou contagem indisponível. O increase estima o incremento dos contadores e ajusta reinicializações.");

setHeader(baselines, "Considerações finais", "Baselines e partições");
clearExampleBodies(baselines);
paragraphBlock(baselines, { head: "Sete baselines para cada série",
  body: "Lags de 1h, 3h, 12h e 24h. Médias móveis simples das últimas 3h, 12h e 24h. Cada modelo prevê a próxima hora.",
  y: 122 });
tables(baselines, { values: [
  ["Avaliação cumulativa", "P1  ·  18h", "P2  ·  36h", "P3  ·  54h", "P4  ·  72h"],
  ["Horas avaliáveis em comum*", "13–18", "25–36", "25–54", "25–72"],
  ["Máximo de previsões*", "6", "12", "30", "48"]
], widths: [284, 144, 144, 144, 144], top: 227, rowHeights: [34, 36, 36] });
text(baselines, "Janelas elegíveis", "* Com uma série completa. Lag 24h e média 24h ficam sem avaliação em P1.",
  47, 355, 860, 28, { size: 11.5 });
text(baselines, "Protocolo e métricas",
  "Prever com dados anteriores. Calcular MAE e MSE nos horários com valor observado e previsão disponível para todos os modelos elegíveis.",
  47, 398, 860, 68, { size: 14.5 });
notes(baselines, [], "Para cada hora, computar o lag com o valor observado na defasagem exata e a média móvel com a janela histórica completa. A quantidade usada em cada partição pode cair se houver lacunas. Informar o número de observações comparadas.");

setHeader(model, "Considerações finais", "Árvore de regressão");
clearExampleBodies(model);
paragraphBlock(model, { head: "Atributos de calendário", body:
  "Hora do dia em seno e cosseno para representar o ciclo diário, inclusive a passagem de 23h para 0h.", y: 126 });
paragraphBlock(model, { head: "Atributos do histórico da série", body:
  "Lags 1h e 3h, média e desvio das últimas 3h e diferença entre as duas últimas horas para captar tendência.", y: 233 });
paragraphBlock(model, { head: "Dois modelos para a próxima hora", body:
  "Ajustar uma árvore para cada série. A cada hora, usar no treino os registros anteriores com alvo e atributos disponíveis.", y: 340 });
text(model, "Configuração proposta",
  "Profundidade máxima 3, mínimo de 3 amostras por folha e pelo menos 8 exemplos de treino.",
  47, 435, 860, 38, { size: 11.5, color: muted });
notes(model, [sklearn], "A árvore usa uma divisão determinística que minimiza o erro quadrático. Os atributos históricos usam as horas anteriores e o treino inclui apenas exemplos com alvo e atributos completos. A profundidade e as folhas foram limitadas devido à janela curta.");

const modelNames = ["Lag 1h", "Lag 3h", "Lag 12h", "Lag 24h", "Média móvel 3h", "Média móvel 12h",
  "Média móvel 24h", "Árvore de regressão"];
function scoreTable(slide, title, target) {
  setHeader(slide, "Considerações finais", title);
  clearExampleBodies(slide);
  text(slide, "Unidades das métricas", "Cada célula mostra MAE / MSE, em requisições por hora e requisições por hora ao quadrado.",
    47, 118, 860, 37, { size: 12.5 });
  const rows = modelNames.map(name => [name, ...lengths.map(hours => {
    if (!ready.includes(hours)) return "Em coleta";
    const point = results[target][name][hours];
    return point ? `${number(point.mae, 1)} / ${number(point.mse)}` : "N/A";
  })]);
  const headers = lengths.map((hours, i) => `P${i+1} · ${hours}h`);
  tables(slide, { values: [["Modelo", ...headers], ...rows],
    widths: [250, 214, 132, 132, 132], top: 160, rowHeights: [31, ...Array(8).fill(28)], fontSize: 11.5 });
  const count = Object.values(results[target]).find(model => model[18])?.[18].n ?? 0;
  text(slide, "Legenda de disponibilidade",
    `P1: ${count} horários válidos em comum. N/A: histórico insuficiente. Em coleta: partição ainda aberta no recorte.`,
    47, 436, 860, 35, { size: 11.5, color: muted });
  notes(slide, [], "MAE arredondado a uma casa decimal e MSE arredondado à unidade. O cálculo usa as contagens com precisão integral.");
}
scoreTable(successScores, "Métricas de sucesso (2xx)", "success");
scoreTable(errorScores, "Métricas de erro (4xx + 5xx)", "errors");

setHeader(conclusions, "Considerações finais", "Considerações finais");
clearExampleBodies(conclusions);
text(conclusions, "Métrica comparada", "P1 · MAE em requisições por hora (escalas separadas)", 47, 121, 860, 34,
  {size: 14.5, bold: true});
for (const [index, target] of ["success", "errors"].entries()) {
  const x = 47 + index * 445;
  const series = Object.entries(results[target]).filter(([name, metrics]) => name !== "Árvore de regressão" && metrics[18]);
  const ranked = series.sort((a,b) => a[1][18].mae - b[1][18].mae);
  const [bestName, runs] = ranked[0];
  const best = runs[18];
  const tree = results[target]["Árvore de regressão"][18];
  const axis = Math.max(best.mae, tree.mae, 1);
  const heading = index === 0 ? "Sucesso (2xx)" : "Erros (4xx + 5xx)";
  text(conclusions, heading, heading, x, 174, 410, 30, {size: 15.5, bold: true, color: navy});
  for (const [i, [label, point, color]] of [
    [bestName, best, "#26836E"], ["Árvore de regressão", tree, "#57549C"],
  ].entries()) {
    const y = 223 + i*59;
    text(conclusions, label, label, x, y, 365, 24, {size: 12.5});
    rect(conclusions, `MAE - ${heading} - ${label}`, x, y+26, Math.max(1, 294*point.mae/axis), 16, color);
    text(conclusions, "Valor do MAE", number(point.mae,1), x+309, y+19, 97, 28, {size: 12.5, bold: true});
  }
  const winner = tree.mae < best.mae ? "A árvore obteve o menor MAE." :
    tree.mae > best.mae ? `${bestName} obteve o menor MAE.` : "A árvore empatou com o melhor baseline.";
  text(conclusions, "Resultado observado", winner, x, 359, 410, 35, {size: 12.5, bold: true});
}
text(conclusions, "Limite da amostra",
  "A comparação usa três horários válidos por série. A coleta parcial ainda é insuficiente para concluir qual modelo funciona melhor em três dias.",
  47, 417, 860, 66, {size: 13.5});
notes(conclusions, [], "Cada gráfico tem escala própria. A comparação é entre o melhor baseline por MAE e a árvore na mesma série. As tabelas anteriores mostram MAE e MSE de todos os modelos avaliáveis.");

setHeader(references, "Referências", "Referências");
clearExampleBodies(references);
const sources = [
  ["MecâniQA Automotive Tech", "Enunciado OAT 4 e repositório da API Django fornecida", github],
  ["Prometheus", "Função increase() em PromQL", prom],
  ["Grafana", "Documentação da fonte de dados Prometheus", grafana],
  ["scikit-learn", "Documentação da árvore de regressão", sklearn],
];
sources.forEach(([heading, title, url], i) => {
  const y = 125 + 74 * i;
  text(references, heading, heading, 47, y, 860, 29, { size: 15.5, color: ink, bold: true });
  const link = text(references, title, title, 47, y + 30, 860, 33, { size: 13.5, color: navy });
  link.text.get(title).link = { uri: url, isExternal: true };
});
notes(references, [github, prom, grafana, sklearn], "Documentação técnica usada para a proposta de implementação e avaliação.");

for (const [index, slide] of deck.slides.items.entries()) {
  const preview = await deck.export({ slide, format: "png", scale: 2 });
  await fs.writeFile(`work/check-${String(index + 1).padStart(2, "0")}.png`, new Uint8Array(await preview.arrayBuffer()));
}
const pptx = await PresentationFile.exportPptx(deck);
await pptx.save(`work/${stem}.pptx`);
await fs.copyFile(`work/${stem}.pptx`, `outputs/${stem}.pptx`);
console.log(`Exported ${deck.slides.items.length} slides as ${stem}.`);
