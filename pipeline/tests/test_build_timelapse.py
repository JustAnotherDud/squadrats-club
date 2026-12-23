"""build_timelapse: junta os ganhos_tiles num só ficheiro."""
import json

import build_timelapse


def _dia(pasta, data, atletas):
    (pasta / f"{data}.json").write_text(
        json.dumps({"data": data, "zoom": 17, "atletas": atletas}), encoding="utf-8")


def _ler(tmp_path):
    return json.loads((tmp_path / "timelapse.json").read_text(encoding="utf-8"))


def test_junta_por_ordem_e_achata_os_pares(tmp_path):
    pasta = tmp_path / "ganhos_tiles"
    pasta.mkdir()
    _dia(pasta, "2026-09-03", {"Zé": [[5, 6]]})
    _dia(pasta, "2026-09-01", {"B": [[3, 4]], "A": [[1, 2], [7, 8]]})
    (pasta / "notas.txt").write_text("ignorado", encoding="utf-8")
    build_timelapse.main(str(tmp_path))
    assert _ler(tmp_path) == {"zoom": 17, "dias": [
        {"data": "2026-09-01", "atletas": {"A": [1, 2, 7, 8], "B": [3, 4]}},
        {"data": "2026-09-03", "atletas": {"Zé": [5, 6]}},
    ]}


def test_idempotente_e_reconstroi_tudo(tmp_path):
    pasta = tmp_path / "ganhos_tiles"
    pasta.mkdir()
    _dia(pasta, "2026-09-01", {"A": [[1, 2]]})
    _dia(pasta, "2026-09-02", {"A": [[3, 4]]})
    build_timelapse.main(str(tmp_path))
    antes = (tmp_path / "timelapse.json").read_bytes()
    build_timelapse.main(str(tmp_path))
    assert (tmp_path / "timelapse.json").read_bytes() == antes
    (pasta / "2026-09-02.json").unlink()  # dia que deixou de ter ganhos
    build_timelapse.main(str(tmp_path))
    assert [d["data"] for d in _ler(tmp_path)["dias"]] == ["2026-09-01"]


def test_sem_pasta_nao_escreve(tmp_path):
    build_timelapse.main(str(tmp_path))
    assert not (tmp_path / "timelapse.json").exists()


def test_dia_ilegivel_nao_rebenta_e_fica_o_anterior(tmp_path, capsys):
    pasta = tmp_path / "ganhos_tiles"
    pasta.mkdir()
    _dia(pasta, "2026-09-01", {"A": [[1, 2]]})
    build_timelapse.main(str(tmp_path))
    antes = (tmp_path / "timelapse.json").read_bytes()
    (pasta / "2026-09-02.json").write_text("{partido", encoding="utf-8")
    build_timelapse.main(str(tmp_path))
    assert (tmp_path / "timelapse.json").read_bytes() == antes
    assert "AVISO" in capsys.readouterr().out
