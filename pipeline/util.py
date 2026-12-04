import json
from datetime import timedelta, timezone

# Um sync de madrugada apanha o que se fez ao fim do dia anterior (ninguém
# corre às 2h; o GitHub é que salta corridas e a seguinte "descobre" tudo).
# Por isso as corridas antes das CORTE_H UTC contam para o dia anterior.
CORTE_H = 6


def load_json(path, default=None):
    """JSON de `path`, ou `default` se o ficheiro não existir ou estiver corrompido."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def iso_utc(dt):
    """Datetime como "2026-09-01T10:07:00Z" (o formato dos JSON do pipeline)."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def dia_do_clube(dt):
    """Dia ("2026-12-03") a que pertencem os ganhos detectados em `dt`: a data
    UTC deslocada CORTE_H horas para trás. `dt` naive conta como UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (dt.astimezone(timezone.utc) - timedelta(hours=CORTE_H)).date().isoformat()
