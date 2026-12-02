"""Export a 72-hour series, preserving gaps, and score the eight models."""

import csv
import json
import math
from datetime import datetime, timezone
from statistics import mean, pstdev
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

from natal_dashboards import COVERAGE, ERRORS, SUCCESS


HOUR = 3600
PARTITIONS = (18, 36, 54, 72)
LAGS = (1, 3, 12, 24)
WINDOWS = (3, 12, 24)
OPENER = build_opener(ProxyHandler({}))
MIN_SCRAPES_PER_HOUR = 684  # 95% of the expected scrapes at 5-second intervals.


def fetch_series(query, first, last):
    query_string = urlencode({"query": query, "start": first, "end": last, "step": HOUR})
    url = f"http://127.0.0.1:9090/api/v1/query_range?{query_string}"
    with OPENER.open(url, timeout=25) as response:
        payload = json.load(response)
    result = payload["data"]["result"]
    if not result:
        return {}
    if len(result) != 1:
        raise ValueError(f"Era esperada uma série em {query}. Recebidas: {len(result)}.")
    return {int(stamp): float(value) for stamp, value in result[0]["values"]}


def valid_count(value):
    return value is not None and math.isfinite(value) and value >= 0


def collect(first, last=None):
    if last is None:
        last = first + 71 * HOUR
    times = list(range(first, last + 1, HOUR))
    success = fetch_series(SUCCESS, first, last)
    errors = fetch_series(ERRORS, first, last)
    up = fetch_series(COVERAGE["up"], first, last)
    scrapes = fetch_series(COVERAGE["scrapes"], first, last)
    covered = {t for t in times if up.get(t) == 1 and scrapes.get(t, 0) >= MIN_SCRAPES_PER_HOUR}
    values = [
        [series.get(t) if t in covered and valid_count(series.get(t)) else None for t in times]
        for series in (success, errors)
    ]
    return times, *values


def attributes(values, index, timestamp):
    angle = (timestamp // HOUR - 3) % 24 * math.tau / 24
    history = values[index - 3:index]
    return (math.sin(angle), math.cos(angle), history[-1], history[0],
            mean(history), pstdev(history), history[-1] - history[-2])


def tree(features, targets, depth=3):
    estimate = mean(targets)
    best = None
    best_loss = sum((target - estimate) ** 2 for target in targets)
    if depth == 0 or len(targets) < 6:
        return estimate
    for column in range(len(features[0])):
        order = sorted(range(len(features)), key=lambda index: features[index][column])
        for split in range(3, len(order) - 2):
            left = order[:split]
            right = order[split:]
            low = features[left[-1]][column]
            high = features[right[0]][column]
            if low == high:
                continue
            loss = 0.0
            for group in (left, right):
                group_mean = mean(targets[index] for index in group)
                loss += sum((targets[index] - group_mean) ** 2 for index in group)
            if loss < best_loss - 1e-10:
                best_loss = loss
                best = (column, (low + high) / 2, left, right)
    if best is None:
        return estimate
    column, cutoff, left, right = best
    children = [
        tree([features[index] for index in group], [targets[index] for index in group], depth - 1)
        for group in (left, right)
    ]
    return column, cutoff, *children


def predict(model, feature):
    while isinstance(model, tuple):
        column, cutoff, left, right = model
        model = left if feature[column] <= cutoff else right
    return model


def forecasts(values, timestamps):
    predictions = {}
    for lag in LAGS:
        predictions[f"Lag {lag}h"] = {
            i: values[i - lag] for i in range(lag, len(values)) if values[i - lag] is not None
        }
    for window in WINDOWS:
        predictions[f"Média móvel {window}h"] = {
            i: mean(values[i - window:i]) for i in range(window, len(values))
            if None not in values[i - window:i]
        }
    features = []
    targets = []
    tree_forecasts = {}
    for i in range(3, len(values)):
        if None in values[i - 3:i]:
            continue
        feature = attributes(values, i, timestamps[i])
        if len(targets) >= 8:
            tree_forecasts[i] = predict(tree(features, targets), feature)
        if values[i] is not None:
            features.append(feature)
            targets.append(values[i])
    predictions["Árvore de regressão"] = tree_forecasts
    return predictions


def scores(values, timestamps):
    predictions = forecasts(values, timestamps)
    metrics = {name: {} for name in predictions}
    for partition in PARTITIONS:
        part = str(partition)
        start_index = 12 if partition == 18 else 24
        observed = {i for i in range(start_index, min(partition, len(values))) if values[i] is not None}
        scored_hours = {name: observed.intersection(model_forecasts) for name, model_forecasts in predictions.items()}
        eligible = {name: indices for name, indices in scored_hours.items() if indices}
        common = sorted(set.intersection(*eligible.values())) if eligible else []
        for name, model_forecasts in predictions.items():
            metrics[name][part] = None
            if name in eligible and common:
                errors = [model_forecasts[i] - values[i] for i in common]
                metrics[name][part] = {
                    "mae": mean(abs(error) for error in errors),
                    "mse": mean(error * error for error in errors),
                    "n": len(errors),
                }
    return metrics


def export_results(first, out):
    times, success, errors = collect(first)
    missing_success = success.count(None)
    missing_errors = errors.count(None)
    if missing_success == len(times) and missing_errors == len(times):
        raise ValueError("Nenhuma hora com telemetria válida na janela de coleta.")
    out.mkdir(parents=True, exist_ok=True)
    with (out / "telemetria_NATAL_72h.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("timestamp", "sucesso_2xx", "erro_4xx_5xx"))
        writer.writerows(
            (datetime.fromtimestamp(t, tz=timezone.utc).isoformat(), ok, error)
            for t, ok, error in zip(times, success, errors)
        )
    results = {"inicio_utc": datetime.fromtimestamp(first - HOUR, tz=timezone.utc).isoformat(),
               "fim_utc": datetime.fromtimestamp(times[-1], tz=timezone.utc).isoformat(),
               "janelas_esperadas": len(times),
               "janelas_ausentes": {"sucesso_2xx": missing_success, "erro_4xx_5xx": missing_errors},
               "sucesso_2xx": scores(success, times), "erro_4xx_5xx": scores(errors, times)}
    (out / "metricas_NATAL.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return results
