"""dia_do_clube: corridas de madrugada contam para o dia anterior."""
from datetime import datetime, timezone

from util import dia_do_clube


def _d(s):
    return datetime.fromisoformat(s)


def test_madrugada_conta_para_o_dia_anterior():
    assert dia_do_clube(_d("2026-12-04T01:56:55+00:00")) == "2026-12-03"
    assert dia_do_clube(_d("2026-12-04T03:59:59+00:00")) == "2026-12-03"


def test_a_partir_do_corte_conta_para_o_proprio_dia():
    assert dia_do_clube(_d("2026-12-04T04:00:00+00:00")) == "2026-12-04"
    assert dia_do_clube(_d("2026-12-04T23:43:00+00:00")) == "2026-12-04"


def test_fuso_diferente_e_naive():
    assert dia_do_clube(_d("2026-12-04T02:30:00+01:00")) == "2026-12-03"  # 01:30 UTC
    assert dia_do_clube(_d("2026-12-04T02:30:00")) == "2026-12-03"  # naive = UTC
