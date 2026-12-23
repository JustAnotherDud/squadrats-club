"""Passo do run_all.py: junta data/ganhos_tiles/<dia>.json num só
data/timelapse.json, para o timelapse.html não pedir um ficheiro por dia.

{"zoom": 17, "dias": [{"data": "AAAA-MM-DD", "atletas": {nome: [x, y, x, y, ...]}}]}

Só os dias com ganhos, por ordem. O estado inicial não vai aqui: a página
tira-o do club.json (o que cada um tem hoje menos o que ganhou nestes dias).

Reconstrói tudo de cada vez e não leva hora de geração, por isso sem ganhos
novos o ficheiro fica igual e nada se publica. Se algo falhar (ex. um dia
ilegível) fica o ficheiro anterior e o resto do pipeline segue.
"""
import json
import os
import re

_FICHEIRO = re.compile(r"\d{4}-\d\d-\d\d\.json")
SAIDA = "timelapse.json"


def _gerar(out_dir):
    pasta = os.path.join(out_dir, "ganhos_tiles")
    ficheiros = sorted(f for f in (os.listdir(pasta) if os.path.isdir(pasta) else [])
                       if _FICHEIRO.fullmatch(f))
    if not ficheiros:
        print("build_timelapse: sem ganhos_tiles, nada a fazer")
        return
    zoom, dias = 17, []
    for f in ficheiros:
        with open(os.path.join(pasta, f), encoding="utf-8") as h:
            d = json.load(h)
        zoom = d.get("zoom", zoom)
        dias.append({"data": d["data"], "atletas": {
            nome: [n for par in tiles for n in par]
            for nome, tiles in sorted(d["atletas"].items())}})
    destino = os.path.join(out_dir, SAIDA)
    with open(destino + ".tmp", "w", encoding="utf-8") as h:
        json.dump({"zoom": zoom, "dias": dias}, h, ensure_ascii=False, separators=(",", ":"))
    os.replace(destino + ".tmp", destino)
    print(f"build_timelapse: {len(dias)} dia(s), {os.path.getsize(destino)} bytes em {SAIDA}")


def main(out_dir):
    try:
        _gerar(out_dir)
    except Exception as e:
        print(f"build_timelapse: AVISO, falhou e o {SAIDA} fica como estava ({e!r})")
