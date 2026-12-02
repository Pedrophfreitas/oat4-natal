"""Exporta evidências do Prometheus local para uma pasta nova, sem tocar na coleta."""
import argparse
import csv
import gzip
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

from natal_analysis import HOUR, MIN_SCRAPES_PER_HOUR, OPENER
from natal_dashboards import COVERAGE, ERROR_CLASSES, ERRORS, SUCCESS


BAHIA = timezone(timedelta(hours=-3))
QUERY = {"sucesso": SUCCESS, "erros": ERRORS, "classes": ERROR_CLASSES, **COVERAGE}
RAW_SELECTOR = '{job="mecaniqa-django-api",__name__=~"up|mecaniqa_api_requests_(success_|error_)?total"}'


def local(stamp):
    return datetime.fromtimestamp(stamp, BAHIA).isoformat(timespec="seconds")


def query(method, **params):
    url = "http://127.0.0.1:9090/api/v1/" + method + "?" + urlencode(params)
    with OPENER.open(url, timeout=90) as response:
        payload = json.load(response)
    if payload["status"] != "success":
        raise ValueError(f"Consulta sem sucesso: {method}")
    return payload["data"]["result"]


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export(start, stop, out):
    last_hour = start + ((stop - start) // HOUR) * HOUR
    if last_hour <= start:
        raise ValueError("Escolha pelo menos uma hora completa")
    out.mkdir(parents=True, exist_ok=False)
    original = {name: query("query_range", query=expr, start=start + HOUR,
                            end=last_hour, step=HOUR) for name, expr in QUERY.items()}
    dump(out / "consultas-prometheus.json", {"consultas": QUERY, "respostas": original})
    fields = {}
    for name, series in original.items():
        for item in series:
            field = item["metric"]["error_class"] if name == "classes" else name
            fields[field] = {int(t): float(v) for t, v in item["values"]}
    hours = list(range(start + HOUR, last_hour + 1, HOUR))
    with (out / "horas.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["fim_hora", "min_up", "amostras_up", "cobertura_ok", "sucesso_2xx",
                         "erro_4xx_5xx", "erro_4xx", "erro_5xx"])
        for t in hours:
            up = fields.get("up", {}).get(t)
            n = fields.get("scrapes", {}).get(t)
            covered = up == 1 and n is not None and n >= MIN_SCRAPES_PER_HOUR
            values = [fields.get(f, {}).get(t) for f in ("sucesso", "erros", "4xx", "5xx")]
            writer.writerow([local(t), up, n, int(covered),
                             *[v if covered and v is not None and math.isfinite(v) and v >= 0
                               else None for v in values]])

    raw_rows = 0
    with gzip.open(out / "amostras.csv.gz", "wt", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["epoch", "metrica", "endpoint", "status_code", "error_class", "status_class", "valor"])
        cursor = start
        while cursor < stop:
            end = min(stop, cursor + HOUR)
            result = query("query", query=RAW_SELECTOR + f"[{end-cursor}s]", time=end)
            for item in result:
                metric = item["metric"]
                labels = [metric.get(k, "") for k in ("__name__", "endpoint", "status_code", "error_class", "status_class")]
                for t, value in item["values"]:
                    if cursor < t <= end:
                        writer.writerow([t, *labels, value])
                        raw_rows += 1
            cursor = end
    dump(out / "origem.json", {"inicio": local(start), "fim_amostras": local(stop),
        "ultima_hora_completa": local(last_hour), "horas_decorridas": len(hours),
        "amostras_brutas": raw_rows, "seletor_bruto": RAW_SELECTOR,
        "job": "mecaniqa-django-api", "instancia": "127.0.0.1:8000", "intervalo_segundos": 5})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inicio", required=True, help="ISO 8601 com fuso da coleta original")
    parser.add_argument("--fim", help="ISO 8601 com fuso, até o instante presente")
    parser.add_argument("--saida", required=True, type=Path, help="Diretório novo")
    args = parser.parse_args()
    begin = datetime.fromisoformat(args.inicio)
    end = datetime.fromisoformat(args.fim) if args.fim else datetime.now(BAHIA)
    if begin.tzinfo is None or end.tzinfo is None or end > datetime.now(BAHIA):
        parser.error("Informe instantes com fuso e um fim que já tenha ocorrido")
    export(int(begin.timestamp()), int(end.timestamp()), args.saida)
