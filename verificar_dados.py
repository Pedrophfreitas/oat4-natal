"""Audita os contadores, o CSV dos slides e os resultados publicados. Somente biblioteca padrão."""
import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from natal_analysis import HOUR, MIN_SCRAPES_PER_HOUR, PARTITIONS, forecasts, scores


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dados" / "prometheus"
WORK = ROOT / "work"


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def timestamp(text):
    return int(datetime.fromisoformat(text).timestamp())


def compare(a, b, where):
    if a is None or b is None:
        equal = a is b
    else:
        equal = math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-7)
    if not equal:
        raise ValueError(f"{where}: {a} versus {b}")


def counter_increase(points, start):
    """Extrapolação de contadores usada por increase nas janelas de uma hora."""
    if len(points) < 2:
        return None
    t0, v0 = points[0]
    t1, v1 = points[-1]
    resets = sum(last for (_, last), (_, nxt) in zip(points, points[1:]) if nxt < last)
    difference = v1 - v0 + resets
    sampled = t1 - t0
    mean_step = sampled / (len(points) - 1)
    left = t0 - start
    right = start + HOUR - t1
    if left >= 1.1 * mean_step:
        left = mean_step / 2
    if difference > 0:
        left = min(left, sampled * v0 / difference)
    if right >= 1.1 * mean_step:
        right = mean_step / 2
    return difference * (sampled + left + right) / sampled


def audit():
    metadata = json.loads((DATA / "origem.json").read_text(encoding="utf-8"))
    start = timestamp(metadata["inicio"])
    raw = defaultdict(lambda: defaultdict(list))
    raw_count = 0
    with gzip.open(DATA / "amostras.csv.gz", "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            stamp = float(row["epoch"])
            index = math.ceil((stamp - start) / HOUR) - 1
            raw_count += 1
            name = row["metrica"]
            if name == "up" or name in ("mecaniqa_api_requests_success_total", "mecaniqa_api_requests_error_total"):
                key = name, row["status_code"], row["error_class"]
                raw[index][key].append((stamp, float(row["valor"])))
    compare(raw_count, metadata["amostras_brutas"], "Total de amostras")
    hours = csv_rows(DATA / "horas.csv")
    for i, row in enumerate(hours):
        samples = raw[i]
        up = [v for t, v in samples.get(("up", "", ""), [])]
        recorded = row["amostras_up"]
        compare(len(up), int(float(recorded)) if recorded else 0, row["fim_hora"])
        coverage = bool(up) and min(up) == 1 and len(up) >= MIN_SCRAPES_PER_HOUR
        if coverage != bool(int(row["cobertura_ok"])):
            raise ValueError("Cobertura divergente em " + row["fim_hora"])
        totals = defaultdict(list)
        for (name, code, category), points in samples.items():
            if name == "up":
                continue
            value = counter_increase(points, start + i * HOUR)
            if value is None:
                continue
            if name == "mecaniqa_api_requests_success_total":
                totals["sucesso_2xx"].append(value)
            else:
                totals["erro_4xx_5xx"].append(value)
                totals["erro_" + category].append(value)
        for key in ("sucesso_2xx", "erro_4xx_5xx", "erro_4xx", "erro_5xx"):
            actual = sum(totals[key]) if coverage and totals[key] else None
            expected = float(row[key]) if row[key] else None
            compare(actual, expected, row["fim_hora"] + " " + key)

    slides = csv_rows(WORK / "natal-telemetria-entrega.csv")
    by_time = {r["fim_hora"]: r for r in hours}
    original = json.loads((WORK / "natal-entrega.json").read_text(encoding="utf-8"))
    if len(slides) != original["expected"] or slides[-1]["timestamp"] != original["end"]:
        raise ValueError("Intervalo do CSV divergente")
    times = [timestamp(r["timestamp"]) for r in slides]
    score_rows, prediction_rows = [], []
    for target, name in (("sucesso_2xx", "success"), ("erro_4xx_5xx", "errors")):
        values = [float(r[target]) if r[target] else None for r in slides]
        for i, row in enumerate(slides):
            item = by_time[row["timestamp"]][target]
            compare(values[i], float(item) if item else None, row["timestamp"] + " " + target)
            compare(values[i], original["series"][i][name], row["timestamp"] + " JSON")
        metrics = scores(values, times)
        predictions = forecasts(values, times)
        for h in PARTITIONS:
            eligible = [m for m in metrics if h <= len(slides) and metrics[m][str(h)] is not None]
            minimum = 12 if h == 18 else 24
            common = [i for i in range(minimum, min(h, len(slides))) if values[i] is not None
                      and eligible and all(i in predictions[m] for m in eligible)]
            for model in metrics:
                score = metrics[model][str(h)] if h <= len(slides) else None
                status = "em coleta" if h > len(slides) else "histórico insuficiente" if score is None else "avaliado"
                score_rows.append([target, h, model, status, *(score[k] if score else "" for k in ("n","mae","mse"))])
                if h <= len(slides):
                    reference = original[name][model][str(h)]
                    if score is None or reference is None:
                        compare(score, reference, model)
                    else:
                        for key in ("mae", "mse", "n"):
                            compare(score[key], reference[key], model + " " + key)
                        for i in common:
                            prediction_rows.append([target, h, model, slides[i]["timestamp"], values[i], predictions[model][i]])
    print(f"{raw_count} amostras brutas, {len(hours)} horas completas auditadas, {len(slides)} horas no CSV da apresentação.")
    print("Datas, lacunas, incrementos dos contadores e métricas da apresentação conferidos.")
    return score_rows, prediction_rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gravar-tabelas", action="store_true")
    args = parser.parse_args()
    scores_out, predictions_out = audit()
    if args.gravar_tabelas:
        for file, header, rows in [
            ("metricas-slides.csv", ["alvo","particao_h","modelo","estado","n","mae","mse"], scores_out),
            ("previsoes-avaliadas.csv", ["alvo","particao_h","modelo","fim_hora","observado","previsto"], predictions_out),
        ]:
            with (ROOT / "dados" / file).open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(header)
                writer.writerows(rows)
