"""Resumo do índice dos perfis (resumoAtleta / fraseUltimoGanho / ordenarResumos /
hojeLisboa do shared.js), corrido em node. Salta se não houver node."""
import json
import os
import shutil
import subprocess

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="sem node")

JS = r"""
const fs = require('fs'), vm = require('vm');
const ctx = { location: { pathname: '/', hostname: 'x' }, document: {}, Intl };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8') + `
;globalThis.out = (c) => ({
  resumos: c.atletas.map(a => resumoAtleta(a, c.hoje)),
  frases: c.atletas.map(a => fraseUltimoGanho(resumoAtleta(a, c.hoje).ultimo, c.hoje)),
  ordem: ordenarResumos(c.atletas.map(a => resumoAtleta(a, c.hoje))).map(r => r.nome),
  lisboa: (c.instantes || []).map(i => hojeLisboa(new Date(i))),
});`, ctx);
process.stdout.write(JSON.stringify(ctx.out(JSON.parse(fs.readFileSync(0, 'utf8')))));
"""


def _correr(caso):
    r = subprocess.run(["node", "-e", JS, os.path.join(RAIZ, "shared.js")],
                       input=json.dumps(caso), capture_output=True, text=True,
                       encoding="utf-8", check=True)
    return json.loads(r.stdout)


HOJE = "2026-12-18"


def _atleta(nome, total, dias):
    """dias: [(data, n, regioes|None)] -> perfil mínimo (data/atletas/<slug>.json)."""
    return {"nome": nome, "slug": nome.lower(), "totais": {"squadratinhos": total, "squadrats": 999},
            "ganhos_diarios": [{"data": d, "squadratinhos": n, **({"regioes": r} if r else {})}
                               for d, n, r in dias]}


def _frase(dias, hoje=HOJE):
    return _correr({"hoje": hoje, "atletas": [_atleta("A", 10, dias)]})["frases"][0]


# --- texto do último ganho ---

def test_hoje_e_ontem():
    assert _frase([("2026-12-18", 3, {"concelho": {"Rio Maior": 3}})]) == "Último ganho hoje em Rio Maior"
    assert _frase([("2026-12-17", 3, {"concelho": {"Rio Maior": 3}})]) == "Último ganho ontem em Rio Maior"


def test_ha_n_dias_um_concelho():
    assert _frase([("2026-12-15", 5, {"concelho": {"Rio Maior": 5}})]) == "Último ganho há 3 dias em Rio Maior"


def test_varios_concelhos_o_maior_e_os_outros():
    reg = {"concelho": {"Lisboa": 3, "Rio Maior": 9, "Almeirim": 3}}
    assert _frase([("2026-12-15", 15, reg)]) == "Último ganho há 3 dias em Rio Maior +2"


def test_ultimo_ganho_e_o_dia_mais_recente_com_ganho():
    dias = [("2026-12-10", 4, {"concelho": {"Tomar": 4}}),
            ("2026-12-16", 2, {"concelho": {"Lisboa": 2}}),
            ("2026-12-17", -4, None),   # re-scan: líquido negativo não é ganho
            ("2026-12-18", 0, None)]
    assert _frase(dias) == "Último ganho há 2 dias em Lisboa"


def test_estrangeiro_usa_nome_do_pais_e_conta_como_outro_sitio():
    assert _frase([("2026-12-17", 64, {"pais": {"ES": 64}})]) == "Último ganho ontem em Espanha"
    # concelho PT + país: ganha o que teve mais squadratinhos
    reg = {"concelho": {"Lisboa": 1}, "pais": {"ES": 64}}
    assert _frase([("2026-12-17", 65, reg)]) == "Último ganho ontem em Espanha +1"


def test_sem_regioes_ou_sem_ganhos():
    assert _frase([("2026-12-17", 4, None)]) == "Último ganho ontem"
    assert _frase([]) == "Sem ganhos registados"


def test_data_no_futuro_conta_como_hoje():
    assert _frase([("2026-12-19", 1, {"concelho": {"Tomar": 1}})]) == "Último ganho hoje em Tomar"


# --- janela de 7 dias ---

def test_janela_de_7_dias_de_calendario_inclui_hoje():
    # hoje (18) e os 6 dias anteriores (12..17) entram; dia 11 já não
    dias = [("2026-12-11", 100, None), ("2026-12-12", 1, None), ("2026-12-17", 2, None),
            ("2026-12-18", 4, None), ("2026-12-19", 50, None)]   # 19 = futuro, fora
    r = _correr({"hoje": HOJE, "atletas": [_atleta("A", 500, dias)]})["resumos"][0]
    assert r["g7"] == 7
    assert r["total"] == 500   # só squadratinhos, não squadrats


def test_dias_negativos_nao_entram_nos_7d():
    dias = [("2026-12-17", 6, None), ("2026-12-18", -4, None)]
    assert _correr({"hoje": HOJE, "atletas": [_atleta("A", 1, dias)]})["resumos"][0]["g7"] == 6


def test_hoje_em_lisboa_nao_em_utc():
    # 23:30 UTC de 17/12 já é 18/12 em verão? não: em dezembro Lisboa = UTC; em julho = UTC+1
    r = _correr({"hoje": HOJE, "atletas": [], "instantes": [
        "2026-12-17T23:30:00Z", "2026-12-18T00:00:00Z", "2026-07-17T23:30:00Z"]})
    assert r["lisboa"] == ["2026-12-17", "2026-12-18", "2026-07-18"]


# --- ordenação ---

def _ordem(*atletas):
    return _correr({"hoje": HOJE, "atletas": list(atletas)})["ordem"]


def test_ordena_por_ganhos_7d_desc():
    a = _atleta("A", 1000, [("2026-12-18", 2, None)])
    b = _atleta("B", 10, [("2026-12-17", 9, None)])
    c = _atleta("C", 500, [("2026-12-01", 99, None)])   # fora da janela: 0
    assert _ordem(a, c, b) == ["B", "A", "C"]


def test_empate_nos_7d_desempata_pelo_total_desc():
    a = _atleta("A", 100, [("2026-12-18", 5, None)])
    b = _atleta("B", 300, [("2026-12-16", 2, None), ("2026-12-17", 3, None)])
    c = _atleta("C", 200, [("2026-12-15", 5, None)])
    assert _ordem(a, c, b) == ["B", "C", "A"]


def test_todos_a_zero_ordena_so_pelo_total():
    a = _atleta("A", 100, [])
    b = _atleta("B", 300, [("2026-11-01", 4, None)])
    c = _atleta("C", 200, [])
    assert _ordem(a, c, b) == ["B", "C", "A"]


def test_empate_total_e_ganhos_ordena_por_nome_estavel():
    assert _ordem(_atleta("Zé", 5, []), _atleta("Ana", 5, [])) == ["Ana", "Zé"]
