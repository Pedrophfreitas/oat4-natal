"""Provision the two Grafana dashboards for the MecâniQA teaching API."""

import json
from pathlib import Path


DATASOURCE = {"type": "prometheus", "uid": "mecaniqa-prom"}
ENDPOINT = 'endpoint="/api/manutencoes/"'
SUCCESS = f'sum(increase(mecaniqa_api_requests_success_total{{{ENDPOINT}}}[1h]))'
ERRORS = f'sum(increase(mecaniqa_api_requests_error_total{{{ENDPOINT}}}[1h]))'
ERROR_CLASSES = f'sum by (error_class) (increase(mecaniqa_api_requests_error_total{{{ENDPOINT}}}[1h]))'
COVERAGE = {
    "up": 'min(min_over_time(up{job="mecaniqa-django-api"}[1h]))',
    "scrapes": 'min(count_over_time(up{job="mecaniqa-django-api"}[1h]))',
}


def make_panel(panel_id, title, unit, y, series, hourly):
    return {
        "id": panel_id,
        "title": title,
        "type": "timeseries",
        "datasource": DATASOURCE,
        "gridPos": {"x": 0, "y": y, "w": 24, "h": 10},
        "fieldConfig": {
            "defaults": {
                "unit": "short",
                "min": 0,
                "custom": {"axisLabel": unit, "lineWidth": 2, "spanNulls": False},
            },
            "overrides": [],
        },
        "options": {"legend": {"displayMode": "list", "placement": "bottom"}},
        "targets": [
            {
                "refId": chr(65 + index),
                "datasource": DATASOURCE,
                "editorMode": "code",
                "expr": expression,
                "legendFormat": label,
                "range": True,
                **({"interval": "1h"} if hourly else {}),
            }
            for index, (label, expression) in enumerate(series)
        ],
    }


def dashboard(uid, title, hourly, live):
    return {
        "id": None,
        "uid": uid,
        "title": title,
        "tags": ["MecâniQA", "OAT 4", "Equipe NATAL"],
        "timezone": "America/Bahia",
        "schemaVersion": 39,
        "version": 1,
        "refresh": "30s",
        "time": {"from": "now-6h", "to": "now"},
        "panels": [
            make_panel(1, "Contagem por hora", "Requisições por hora", 0, hourly, True),
            make_panel(2, "Últimos 5 minutos", "Requisições por minuto", 10, live, False),
        ],
    }


def provision(root: Path):
    data_sources = root / "datasources"
    providers = root / "dashboards"
    models = root / "models"
    for folder in (data_sources, providers, models):
        folder.mkdir(parents=True, exist_ok=True)

    (data_sources / "prometheus.yml").write_text(
        "apiVersion: 1\ndatasources:\n"
        "  - name: Prometheus\n    type: prometheus\n    uid: mecaniqa-prom\n"
        "    access: proxy\n    url: http://127.0.0.1:9090\n"
        "    isDefault: true\n    jsonData:\n      timeInterval: 5s\n",
        encoding="utf-8",
    )
    dashboard_path = json.dumps(models.resolve().as_posix(), ensure_ascii=False)
    (providers / "natal.yml").write_text(
        "apiVersion: 1\nproviders:\n"
        "  - name: Equipe NATAL\n    type: file\n    allowUiUpdates: true\n"
        f"    options:\n      path: {dashboard_path}\n",
        encoding="utf-8",
    )
    live_success = f'sum(rate(mecaniqa_api_requests_success_total{{{ENDPOINT}}}[5m])) * 60'
    live_error = f'sum by (error_class) (rate(mecaniqa_api_requests_error_total{{{ENDPOINT}}}[5m])) * 60'
    items = [
        dashboard("natal-sucesso", "MecâniQA — Requisições com sucesso (2xx)",
                  [("HTTP 2xx", SUCCESS)], [("HTTP 2xx", live_success)]),
        dashboard("natal-erros", "MecâniQA — Requisições com erro (4xx e 5xx)",
                  [("Total de erros", ERRORS), ("HTTP {{error_class}}", ERROR_CLASSES)],
                  [("HTTP {{error_class}}", live_error)]),
    ]
    for item in items:
        (models / f'{item["uid"]}.json').write_text(
            json.dumps(item, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
