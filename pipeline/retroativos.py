"""Ganhos de atividades carregadas com data passada (ganhos_retroativos.json).

O scan só vê um tile quando ele entra no Squadrats, por isso uma atividade
carregada tarde conta no dia em que foi vista. Cada grupo do ficheiro diz que
tiles são, em que dia entraram (`detetado`) e a que dia pertencem (`data`).
Os consumidores movem o ganho do dia detetado para o dia real:

- ganhos_tiles e gains_regioes recomputam os dias a partir dos snapshots, por
  isso aplicam o movimento a cada recompute (`desde` alarga a janela até ao dia
  real mais antigo). O movimento só se faz se o dia detetado tiver mesmo o
  ganho; senão fica por mover e vai para o log.
- daily_gains acumula deltas e não recomputa: aplica cada grupo uma vez e
  regista o id em `retroativos` dentro do próprio daily_gains.json.

Totais, snapshots e `ultimo_total` não mudam, só o dia a que se atribui o ganho.
"""
import json
import os

FICHEIRO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ganhos_retroativos.json")


def carregar(path=FICHEIRO):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("grupos", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def desde(ultimo, grupos):
    """Primeiro dia a recomputar: o mais antigo entre `ultimo` e os dias reais."""
    return min([ultimo] + [g["data"] for g in grupos])


def so_dias_em_causa(por_dia, ultimo, grupos):
    """A janela alargada serve para ver os dias reais; só se reescrevem os dias
    >= `ultimo` (como antes) e os dias reais. O resto do histórico fica como está."""
    reais = {g["data"] for g in grupos}
    return {d: v for d, v in por_dia.items() if d >= ultimo or d in reais}


def _tem_tiles(dia_tiles, g):
    got = {tuple(t) for t in dia_tiles.get(g["atleta"], [])}
    return all(tuple(t) in got for t in g["z17"])


def mover_tiles(por_dia, grupos):
    """por_dia: {dia: {nome: [[x, y], ...]}} (ganhos de ganhos_tiles, em
    memória). Move os tiles de cada grupo do dia detetado para o dia real.
    Devolve os ids dos grupos que não puderam ser movidos."""
    pendentes = []
    for g in grupos:
        det = por_dia.get(g["detetado"], {})
        if not g["z17"] or not _tem_tiles(det, g):
            pendentes.append(g["id"])
            continue
        tiles = {tuple(t) for t in g["z17"]}
        resto = [t for t in det[g["atleta"]] if tuple(t) not in tiles]
        if resto:
            det[g["atleta"]] = resto
        else:
            del det[g["atleta"]]
        real = por_dia.setdefault(g["data"], {})
        real[g["atleta"]] = sorted([list(t) for t in tiles] + real.get(g["atleta"], []))
    return pendentes


def _tirar(dest, n):
    """dest[quem] -= n (nunca abaixo de 0, remove a chave a zero). True se havia chegado."""
    for k, v in n.items():
        if dest.get(k, 0) < v:
            return False
    for k, v in n.items():
        dest[k] -= v
        if not dest[k]:
            del dest[k]
    return True


def mover_regioes(por_dia, grupos):
    """por_dia: {dia: {nome: {"concelho": {...}, "distrito": {...}, "pais": {...}}}}
    (gains_regioes, em memória). Move as contagens por região. Devolve os ids
    pendentes (dia detetado sem contagem suficiente)."""
    pendentes = []
    for g in grupos:
        det = por_dia.get(g["detetado"], {}).get(g["atleta"], {})
        if any(det.get(n, {}).get(k, 0) < v for n in ("concelho", "distrito") for k, v in g.get(n, {}).items()):
            pendentes.append(g["id"])
            continue
        real = por_dia.setdefault(g["data"], {}).setdefault(g["atleta"], {})
        for n in ("concelho", "distrito"):
            if not g.get(n):
                continue
            _tirar(det[n], g[n])
            if not det[n]:
                del det[n]
            for k, v in g[n].items():
                real.setdefault(n, {})[k] = real.get(n, {}).get(k, 0) + v
        if not det:
            por_dia[g["detetado"]].pop(g["atleta"], None)
    return pendentes


def aplicar_daily(actual, grupos):
    """actual: conteúdo do daily_gains.json (alterado no sítio). Aplica uma vez
    cada grupo ainda não registado em actual["retroativos"]. Devolve os ids
    aplicados."""
    feitos = actual.setdefault("retroativos", [])
    dias = {d["data"]: d["atletas"] for d in actual.get("dias", [])}
    aplicados = []
    for g in grupos:
        if g["id"] in feitos:
            continue
        ganho = {"squadratinhos": len(g["z17"]), "squadrats": len(g["z14"])}
        ganho = {k: v for k, v in ganho.items() if v}
        det = dias.get(g["detetado"], {}).get(g["atleta"])
        if not det or any(det.get(k, 0) < v for k, v in ganho.items()):
            continue  # o dia detetado ainda não tem o ganho: fica para uma corrida seguinte
        _tirar(det, ganho)
        if not det:
            del dias[g["detetado"]][g["atleta"]]
            if not dias[g["detetado"]]:
                del dias[g["detetado"]]
        real = dias.setdefault(g["data"], {}).setdefault(g["atleta"], {})
        for k, v in ganho.items():
            real[k] = real.get(k, 0) + v
        feitos.append(g["id"])
        aplicados.append(g["id"])
    actual["dias"] = [{"data": d, "atletas": dias[d]} for d in sorted(dias)]
    return aplicados
