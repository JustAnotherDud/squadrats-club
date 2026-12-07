"""gen_lugar_stubs: todos os concelhos e distritos de Portugal têm stub, com ou
sem actividade, e o stub sem actividade é igual ao dos outros (só muda a chave).

Correr: py -m pytest
"""
import json

import gen_lugar_stubs
from regioes import key_de


def _correr(tmp_path, ativos=("Lisboa",), distritos=(), velhos=()):
    dados, repo = tmp_path / "data", tmp_path / "repo"
    (dados / "regioes").mkdir(parents=True)
    (repo / "lugares").mkdir(parents=True)
    for nivel, nomes in (("concelho", ativos), ("distrito", distritos)):
        for nome in nomes:
            d = {"regiao": nome, "nivel": nivel}
            (dados / "regioes" / f"{key_de('PT', nivel, nome)}.json").write_text(json.dumps(d), encoding="utf-8")
    for v in velhos:
        (repo / "lugares" / v).write_text("x", encoding="utf-8")
    gen_lugar_stubs.main(str(repo), str(dados))
    return repo / "lugares"


def _lista(lugares):
    return {c["key"]: c for c in json.loads((lugares / "lugares-pt.json").read_text(encoding="utf-8"))}


def test_todos_os_concelhos_e_distritos_tem_stub(tmp_path):
    lugares = _correr(tmp_path)
    lista = _lista(lugares)
    assert len(lista) == 328
    assert sum(c["nivel"] == "distrito" for c in lista.values()) == 20
    for k in lista:
        assert (lugares / f"{k}.html").is_file()


def test_stub_sem_atividade_igual_ao_ativo(tmp_path):
    lugares = _correr(tmp_path, distritos=("Lisboa",))
    ativo = (lugares / "c-lisboa.html").read_text(encoding="utf-8")
    inativo = (lugares / "c-abrantes.html").read_text(encoding="utf-8")
    # mesmo <head>/estrutura: trocando nome e chave sai igual
    assert inativo == ativo.replace("Lisboa", "Abrantes").replace("c-lisboa", "c-abrantes")
    assert 'data-key="c-abrantes" data-nivel="concelho" data-nome="Abrantes"' in inativo


def test_stub_de_distrito_sem_atividade(tmp_path):
    lugares = _correr(tmp_path, distritos=("Lisboa",))
    ativo = (lugares / "d-lisboa.html").read_text(encoding="utf-8")
    inativo = (lugares / "d-beja.html").read_text(encoding="utf-8")
    assert inativo == ativo.replace("Lisboa", "Beja").replace("d-lisboa", "d-beja")
    assert 'data-key="d-beja" data-nivel="distrito" data-nome="Beja"' in inativo
    # os 5 que faltavam antes (sem atividade na branch data) passam a ter página
    for k in ("d-acores", "d-beja", "d-braganca", "d-viana-do-castelo", "d-viseu"):
        assert (lugares / f"{k}.html").is_file()


def test_lista_total_e_pai(tmp_path):
    lista = _lista(_correr(tmp_path))
    abr = lista["c-abrantes"]
    assert abr["regiao"] == "Abrantes" and abr["nivel"] == "concelho" and abr["total"] > 0
    assert abr["pai"] == "Santarém" and abr["pai_key"] == "d-santarem"
    beja = lista["d-beja"]
    assert beja["nivel"] == "distrito" and beja["total"] > 0 and beja["pai_key"] == "pais-pt"
    assert lista["c-lagoa-faro"]["regiao"] == "Lagoa (Faro)"


def test_so_stubs_sem_dados_de_outros_lugares_saem(tmp_path):
    lugares = _correr(tmp_path, velhos=["d-evora.html", "es-z-madrid.html"])
    assert (lugares / "d-evora.html").read_text(encoding="utf-8") != "x"  # reescrito, não apagado
    assert not (lugares / "es-z-madrid.html").exists()


def test_lugar_ativo_nao_duplica(tmp_path):
    lugares = _correr(tmp_path, ativos=("Lisboa", "Abrantes"), distritos=("Lisboa",))
    assert len(list(lugares.glob("c-*.html"))) == 308
    assert len(list(lugares.glob("d-*.html"))) == 20
