"""retroativos.py: mover ganhos do dia detetado para o dia real, sem perder nem duplicar."""
import copy

import retroativos

G = [{"id": "g1", "atleta": "A", "data": "2026-11-06", "detetado": "2026-12-08",
      "z17": [[1, 1], [2, 2]], "z14": [[0, 0]], "concelho": {"X": 2}, "distrito": {"D": 2}}]


def test_mover_tiles_conserva_e_e_idempotente():
    base = {"2026-12-08": {"A": [[1, 1], [2, 2], [3, 3]], "B": [[9, 9]]}}
    d = copy.deepcopy(base)
    assert retroativos.mover_tiles(d, G) == []
    assert d["2026-12-08"] == {"A": [[3, 3]], "B": [[9, 9]]}
    assert d["2026-11-06"] == {"A": [[1, 1], [2, 2]]}
    # recomputar do zero dá o mesmo (os consumidores recomputam a cada corrida)
    d2 = copy.deepcopy(base)
    retroativos.mover_tiles(d2, G)
    assert d2 == d


def test_mover_tiles_sem_ganho_no_dia_detetado_nao_mexe():
    d = {"2026-12-08": {"A": [[1, 1]]}}  # falta o [2, 2]
    assert retroativos.mover_tiles(d, G) == ["g1"]
    assert d == {"2026-12-08": {"A": [[1, 1]]}}


def test_mover_regioes_remove_dia_vazio_e_conserva():
    d = {"2026-12-08": {"A": {"concelho": {"X": 2}, "distrito": {"D": 2}}}}
    assert retroativos.mover_regioes(d, G) == []
    assert d["2026-12-08"] == {}
    assert d["2026-11-06"] == {"A": {"concelho": {"X": 2}, "distrito": {"D": 2}}}


def test_mover_regioes_insuficiente_fica_pendente():
    d = {"2026-12-08": {"A": {"concelho": {"X": 1}, "distrito": {"D": 2}}}}
    assert retroativos.mover_regioes(d, G) == ["g1"]
    assert d == {"2026-12-08": {"A": {"concelho": {"X": 1}, "distrito": {"D": 2}}}}


def test_aplicar_daily_uma_vez_so():
    a = {"dias": [{"data": "2026-12-08", "atletas": {"A": {"squadratinhos": 3, "squadrats": 1}, "B": {"squadratinhos": 1}}}]}
    assert retroativos.aplicar_daily(a, G) == ["g1"]
    dias = {d["data"]: d["atletas"] for d in a["dias"]}
    assert dias["2026-12-08"] == {"A": {"squadratinhos": 1}, "B": {"squadratinhos": 1}}
    assert dias["2026-11-06"] == {"A": {"squadratinhos": 2, "squadrats": 1}}
    antes = copy.deepcopy(a)
    assert retroativos.aplicar_daily(a, G) == [] and a == antes


def test_aplicar_daily_espera_pelo_ganho():
    a = {"dias": [{"data": "2026-12-08", "atletas": {"A": {"squadratinhos": 1}}}]}
    assert retroativos.aplicar_daily(a, G) == []
    assert a["retroativos"] == []


def test_so_dias_em_causa():
    d = {"2026-10-01": 1, "2026-11-06": 2, "2026-11-20": 3, "2026-12-08": 4}
    assert retroativos.so_dias_em_causa(d, "2026-12-01", G) == {"2026-11-06": 2, "2026-12-08": 4}
