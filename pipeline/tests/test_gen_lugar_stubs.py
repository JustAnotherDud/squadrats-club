"""gen_lugar_stubs: todos os concelhos de Portugal têm stub, com ou sem
actividade, e o stub sem actividade é igual ao dos outros (só muda a chave).

Correr: py -m pytest
"""
import json

import gen_lugar_stubs
from regioes import key_de


def _correr(tmp_path, ativos=("Lisboa",), velhos=()):
    dados, repo = tmp_path / "data", tmp_path / "repo"
    (dados / "regioes").mkdir(parents=True)
    (repo / "lugares").mkdir(parents=True)
    for nome in ativos:
        d = {"regiao": nome, "nivel": "concelho"}
        (dados / "regioes" / f"{key_de('PT', 'concelho', nome)}.json").write_text(json.dumps(d), encoding="utf-8")
    for v in velhos:
        (repo / "lugares" / v).write_text("x", encoding="utf-8")
    gen_lugar_stubs.main(str(repo), str(dados))
    return repo / "lugares"


def test_todos_os_concelhos_tem_stub(tmp_path):
    lugares = _correr(tmp_path)
    lista = json.loads((lugares / "concelhos.json").read_text(encoding="utf-8"))
    assert len(lista) == 308
    for c in lista:
        assert (lugares / f"{c['key']}.html").is_file()


def test_stub_sem_atividade_igual_ao_ativo(tmp_path):
    lugares = _correr(tmp_path)
    ativo = (lugares / "c-lisboa.html").read_text(encoding="utf-8")
    inativo = (lugares / "c-abrantes.html").read_text(encoding="utf-8")
    # mesmo <head>/estrutura: trocando nome e chave sai igual
    assert inativo == ativo.replace("Lisboa", "Abrantes").replace("c-lisboa", "c-abrantes")
    assert 'data-key="c-abrantes" data-nivel="concelho" data-nome="Abrantes"' in inativo


def test_concelhos_json_total_e_pai(tmp_path):
    lugares = _correr(tmp_path, velhos=["d-evora.html"])
    lista = {c["key"]: c for c in json.loads((lugares / "concelhos.json").read_text(encoding="utf-8"))}
    abr = lista["c-abrantes"]
    assert abr["regiao"] == "Abrantes" and abr["pai"] == "Santarém" and abr["total"] > 0
    # sem página de distrito (só há dados do concelho de Lisboa): o pai não liga
    assert abr["pai_key"] is None
    assert lista["c-lagoa-faro"]["regiao"] == "Lagoa (Faro)"


def test_so_stubs_sem_dados_que_nao_sao_concelhos_saem(tmp_path):
    lugares = _correr(tmp_path, velhos=["d-evora.html", "es-z-madrid.html"])
    assert not (lugares / "d-evora.html").exists()
    assert not (lugares / "es-z-madrid.html").exists()
    assert (lugares / "c-abrantes.html").exists()


def test_concelho_ativo_nao_duplica(tmp_path):
    lugares = _correr(tmp_path, ativos=("Lisboa", "Abrantes"))
    assert len(list(lugares.glob("c-*.html"))) == 308
