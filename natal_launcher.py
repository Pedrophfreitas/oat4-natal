"""Run the official teaching API and save the NATAL team's telemetry locally."""

import base64
import json
import os
import secrets
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request
from zoneinfo import ZoneInfo

from natal_analysis import HOUR, OPENER, export_results
from natal_dashboards import ERRORS, SUCCESS, provision


WORK = Path(__file__).resolve().parent
PROJECT = WORK / "oat4-src" / "app-monitoring-main"
NATIVE = WORK / "oat4-native"
COLLECTION = NATIVE / "collection"
GRAFANA_HOME = NATIVE / "grafana-13.3.2"
PROMETHEUS = NATIVE / "prometheus-3.16.0.windows-amd64" / "prometheus.exe"
OUT = WORK.parent / "outputs" / "coleta_NATAL"
PROCESSES = {}


def start(name, command, cwd, env=None):
    with (COLLECTION / f"{name}.log").open("ab") as log:
        proc = subprocess.Popen(
            command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=log, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    PROCESSES[name] = proc
    return proc


def request_json(url, auth=None):
    headers = {"Authorization": f"Basic {auth}"} if auth else {}
    with OPENER.open(Request(url, headers=headers), timeout=4) as response:
        return json.load(response)


def watch_processes():
    for name, proc in PROCESSES.items():
        if proc.poll() is not None:
            raise RuntimeError(f"{name} encerrou com código {proc.returncode}. Abra {COLLECTION / (name + '.log')}.")


def wait_for(label, check, seconds=120):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        watch_processes()
        try:
            if check():
                return
        except PermissionError:
            raise
        except (URLError, OSError) as error:
            if isinstance(getattr(error, "reason", None), PermissionError):
                raise error.reason from error
        time.sleep(2)
    raise RuntimeError(f"{label} não ficou disponível. Logs em {COLLECTION}.")


def query_values(expression):
    query_string = urlencode({"query": expression})
    payload = request_json(f"http://127.0.0.1:9090/api/v1/query?{query_string}")
    return [float(row["value"][1]) for row in payload["data"]["result"]]


def local_time(stamp):
    return datetime.fromtimestamp(stamp, tz=ZoneInfo("America/Bahia")).strftime("%d/%m/%Y %H:%M")


def launch():
    COLLECTION.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONPATH": str(NATIVE / "pydeps"), "DJANGO_DEBUG": "False",
           "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    start("api", [sys.executable, "-B", "manage.py", "runserver", "127.0.0.1:8000", "--noreload"],
          PROJECT / "api", env)
    wait_for("API Django", lambda: request_json("http://127.0.0.1:8000/health/")["service"] == "mecaniqa-oat4-api")
    print("API Django ativa.", flush=True)

    start("prometheus", [str(PROMETHEUS),
          f"--config.file={PROJECT / 'prometheus' / 'prometheus-windows.yml'}",
          f"--storage.tsdb.path={COLLECTION / 'prometheus-data'}",
          "--storage.tsdb.retention.time=15d", "--web.listen-address=127.0.0.1:9090"], COLLECTION)
    wait_for("Prometheus", lambda: query_values('up{job="mecaniqa-django-api"}') == [1])
    print("Prometheus coletando a cada 5 segundos.", flush=True)

    window_file = COLLECTION / "janela.json"
    saved_window = json.loads(window_file.read_text(encoding="utf-8")) if window_file.exists() else None
    first = int(saved_window["primeira_avaliacao_epoch"]) if saved_window else None
    if first is None or time.time() < first + 71 * HOUR:
        start("trafego", [sys.executable, "-B", str(PROJECT / "scripts" / "gerar_trafego.py"),
              "--url", "http://127.0.0.1:8000"], PROJECT, env)
    provision_dir = COLLECTION / "provisioning"
    provision(provision_dir)
    grafana_data = COLLECTION / "grafana-data"
    grafana_logs = COLLECTION / "grafana-logs"
    for directory in (grafana_data, grafana_logs):
        directory.mkdir(parents=True, exist_ok=True)
    password_file = COLLECTION / "grafana_admin.txt"
    if not password_file.exists():
        password_file.write_text(secrets.token_urlsafe(22) + "\n", encoding="utf-8")
    password = password_file.read_text(encoding="utf-8").strip()
    auth = base64.b64encode(f"admin:{password}".encode()).decode()
    grafana_env = {
        **os.environ,
        "GF_PATHS_DATA": str(grafana_data),
        "GF_PATHS_LOGS": str(grafana_logs),
        "GF_PATHS_PROVISIONING": str(provision_dir),
        "GF_SERVER_HTTP_ADDR": "127.0.0.1",
        "GF_SERVER_HTTP_PORT": "3000",
        "GF_SECURITY_ADMIN_PASSWORD": password,
        "GF_USERS_ALLOW_SIGN_UP": "false",
        "GF_ANALYTICS_REPORTING_ENABLED": "false",
        "GF_ANALYTICS_CHECK_FOR_UPDATES": "false",
    }
    grafana_bin = GRAFANA_HOME / "bin" / "grafana.exe"
    if grafana_bin.exists():
        grafana_command = [str(grafana_bin), "server"]
    else:
        grafana_command = [str(GRAFANA_HOME / "bin" / "grafana-server.exe")]
    start("grafana", grafana_command + ["--homepath", str(GRAFANA_HOME)], GRAFANA_HOME, grafana_env)
    for dashboard in ("natal-sucesso", "natal-erros"):
        wait_for("Dashboard Grafana", lambda: request_json(
            f"http://127.0.0.1:3000/api/dashboards/uid/{dashboard}", auth)["dashboard"]["uid"] == dashboard
        )
    print("Dois dashboards ativos no Grafana.", flush=True)
    if first is None:
        wait_for("Séries de sucesso e erro", lambda: bool(query_values(SUCCESS) and query_values(ERRORS)), 240)
        first = (int(time.time()) // 60 + 1) * 60 + HOUR
        window_file.write_text(json.dumps({
            "inicio_utc": datetime.fromtimestamp(first - HOUR, tz=timezone.utc).isoformat(),
            "fim_utc": datetime.fromtimestamp(first + 71 * HOUR, tz=timezone.utc).isoformat(),
            "primeira_avaliacao_epoch": first,
        }, indent=2) + "\n", encoding="utf-8")
    last = first + 71 * HOUR
    print(f"Coleta NATAL: {local_time(first - HOUR)} a {local_time(last)} (horário da Bahia).")
    print(f"Grafana: http://127.0.0.1:3000/ | usuário admin | senha em {password_file}")
    print(f"CSV e métricas serão gravados em {OUT}.")
    print("Mantenha rodando quando possível. Em caso de interrupção, reabra o inicializador para retomar a janela original.", flush=True)

    while time.time() < last + 12:
        watch_processes()
        time.sleep(min(15, max(0, last + 12 - time.time())))
    results = export_results(first, OUT)
    traffic = PROCESSES.pop("trafego", None)
    if traffic is not None:
        traffic.terminate()
        traffic.wait()
    gaps = results["janelas_ausentes"]
    print(f"Horas sem dados válidos: {gaps['sucesso_2xx']} para sucesso e {gaps['erro_4xx_5xx']} para erro.")
    print("CSV de 72 horas e métricas calculadas. A API e os painéis seguem disponíveis para as capturas.", flush=True)
    while True:
        watch_processes()
        time.sleep(10)


def main():
    try:
        launch()
    except KeyboardInterrupt:
        print("\nSessão de coleta encerrada.")
    except Exception as error:
        print(f"Falha: {error}", file=sys.stderr, flush=True)
        return 1
    finally:
        for proc in reversed(tuple(PROCESSES.values())):
            if proc.poll() is None:
                proc.terminate()
        for proc in PROCESSES.values():
            proc.wait()
    return 0


if __name__ == "__main__":
    sys.exit(main())
