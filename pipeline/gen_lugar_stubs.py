"""Gera os stubs HTML das páginas de lugar: lugares/<key>.html, um por
ficheiro em data/regioes/ (concelho/distrito PT, região/zona estrangeira,
país). Cada stub é só casca: comum.js e regiao.js lêem
data/regioes/<key>.json da branch `data`.

Corre no fetch-map-data.yml a seguir ao append_regioes; commita para o `main`
só se a lista de lugares tiver mudado (padrão do gen_profile_stubs.py).
Todos os distritos e concelhos de Portugal têm stub, com ou sem actividade;
escreve também lugares/lugares-pt.json (lista deles, para o interruptor do
índice e para a página sem actividade). Apaga os outros stubs sem ficheiro de dados.

Uso: py gen_lugar_stubs.py [pasta_repo] [pasta_dados]
"""
import argparse
import glob
import json
import os

from regioes import key_de

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(HERE)


def cabeca(titulo, css):
    """<head> comum aos stubs (lugares e perfis). `titulo` pode ser um campo
    de str.format, como "{nome}"."""
    return f"""<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="UTF-8">
<link rel="manifest" href="../manifest.json">
<link rel="icon" href="../favicon.ico" sizes="32x32">
<link rel="icon" href="../icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<meta name="theme-color" content="#14131b">
<title>{titulo} · Squadrats Club</title>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="preload" as="font" type="font/woff2" crossorigin href="../fonts/bricolage-grotesque.woff2">
<link rel="preload" as="font" type="font/woff2" crossorigin href="../fonts/ibm-plex-sans-400.woff2">
<link rel="stylesheet" href="../site.css">
<link rel="stylesheet" href="{css}">
</head>
"""


STUB = cabeca("{nome}", "regiao.css") + """<body>
<main id="regiao" data-key="{key}" data-nivel="{nivel}" data-nome="{nome}">
  <p class="reg-estado">A carregar {nome}…</p>
</main>
<script src="../nav.js"></script>
<script src="../shared.js"></script>
<script src="comum.js"></script>
<script src="regiao.js"></script>
</body>
</html>
"""


def escrever_stub(destino, key, nome, nivel):
    with open(os.path.join(destino, key + ".html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(STUB.format(nome=nome, key=key, nivel=nivel))
    print(f"stub: lugares/{key}.html")


def main(repo_dir, dados_dir):
    destino = os.path.join(repo_dir, "lugares")
    os.makedirs(destino, exist_ok=True)

    # só o index.html é à mão
    escritos = {"index.html"}
    for p in sorted(glob.glob(os.path.join(dados_dir, "regioes", "*.json"))):
        key = os.path.splitext(os.path.basename(p))[0]  # <key>.json -> <key>
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        escrever_stub(destino, key, d["regiao"], d["nivel"])
        escritos.add(key + ".html")

    # Distritos (e regiões autónomas) e concelhos de Portugal sem actividade: o
    # stub é igual (o regiao.js vê que não há regioes/<key>.json e pinta a
    # página sem actividade). Nunca se apagam, ao contrário dos outros lugares.
    def ler(nome):
        with open(os.path.join(HERE, "refdata", nome), encoding="utf-8") as f:
            return json.load(f)
    totais = ler("grid_totals.json")
    lista = []
    for nivel, geo, prop, tot in (("distrito", "distritos_pt.geojson", "district", "by_distrito"),
                                  ("concelho", "concelhos_pt.geojson", "NAME_2", "by_concelho")):
        for ft in sorted(ler(geo)["features"], key=lambda x: x["properties"][prop]):
            nome, pai = ft["properties"][prop], ft["properties"].get("parent")
            key = key_de("PT", nivel, nome)
            if key + ".html" not in escritos:
                escrever_stub(destino, key, nome, nivel)
                escritos.add(key + ".html")
            lista.append({"key": key, "regiao": nome, "nivel": nivel,
                          "pai": pai or "Portugal",
                          "pai_key": key_de("PT", "distrito", pai) if pai else "pais-pt",
                          "total": totais[tot].get(nome, {}).get("z17")})
    # lista para o índice (interruptor) e para a página sem actividade
    with open(os.path.join(destino, "lugares-pt.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(lista, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

    for ficheiro in os.listdir(destino):
        if ficheiro.endswith(".html") and ficheiro not in escritos:
            os.remove(os.path.join(destino, ficheiro))
            print(f"removido (lugar sem dados): lugares/{ficheiro}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("repo_dir", nargs="?", default=REPO_DIR)
    p.add_argument("dados_dir", nargs="?", default=os.path.join(REPO_DIR, "data"))
    a = p.parse_args()
    main(a.repo_dir, a.dados_dir)
