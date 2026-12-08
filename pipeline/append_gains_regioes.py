"""Passo do run_all.py: mantém data/gains_regioes.json.

Faz o diff dos snapshots consecutivos de club_regioes.json ainda não
cobertos (anda só nesses dias no histórico de origin/data). Sem
classificação nova, o club_regioes.json já traz o breakdown por região.
Idempotente entre as 12 corridas/dia (trigger externo) mais uma de reserva: recomputa o(s) dia(s) do topo e reescreve.

Fallback shallow (mesmo padrão do append_regioes.py): se o git log de
origin/data não der histórico, compara só o topo vs o snapshot novo.
"""
import json
import os
import subprocess
from datetime import datetime, timezone

import eventos
import gains_regioes
import retroativos
from util import iso_utc, load_json, dia_do_clube

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def main(out_dir):
    novo = load_json(os.path.join(out_dir, "club_regioes.json"))
    if not novo:
        print("append_gains_regioes: sem club_regioes.json novo, nada a fazer")
        return
    hoje = dia_do_clube(datetime.fromisoformat(novo["atualizado"]))

    existente = gains_regioes.carregar(out_dir)
    por_data = {x["data"]: x for x in existente["dias"]}
    ultimo = max(por_data, default=gains_regioes.DESDE)
    grupos = retroativos.carregar()

    try:
        # com o último snapshot antes de `ultimo`: o dia `ultimo` (que pode ser
        # hoje) recalcula-se todo, não só com a primeira corrida que teve ganhos.
        # A janela vai até ao dia real mais antigo dos retroativos.
        snaps, saltados = eventos.snapshots_por_dia(REPO, "origin/data", desde=retroativos.desde(ultimo, grupos),
                                                    com_anterior=True)
    except Exception as e:
        print(f"append_gains_regioes: histórico de origin/data indisponível ({e})")
        snaps, saltados = {}, []
    if saltados:
        # aqui o fallback shallow não escreve datas erradas (só evita mexer no
        # que já lá está), por isso basta o aviso; ver append_events para o
        # tratamento estrito do mesmo padrão.
        print(f"append_gains_regioes: {len(saltados)} snapshot(s) do histórico ilegível(is)")
    snaps[hoje] = novo
    dias = [d for d in sorted(snaps) if d <= hoje]

    # Checkout shallow (sem `snapshots_por_dia`): só se ADICIONA `hoje` se for
    # um dia ainda não coberto. O topo de origin/data pode ser um snapshot de
    # hoje mais cedo (2.º run do dia), usá-lo como baseline daria um delta
    # intra-dia que substituiria a entrada certa do dia. Nesse caso não se
    # toca no que já lá está; o run seguinte com histórico recomputa em
    # condições.
    if len(dias) < 2 and hoje not in por_data:
        raw = subprocess.run(
            ["git", "-C", REPO, "show", "origin/data:data/club_regioes.json"],
            capture_output=True, stdin=subprocess.DEVNULL, text=True, encoding="utf-8",
        )
        if raw.returncode == 0:
            try:
                snaps = {"_prev": json.loads(raw.stdout), hoje: novo}
                dias = ["_prev", hoje]
                print("append_gains_regioes: sem histórico, só topo de origin/data vs novo")
            except json.JSONDecodeError:
                pass

    diffs, shallow_keys = {}, set()
    for prev, d in zip(dias, dias[1:]):
        data_key = hoje if d == "_prev" else d
        diffs[data_key] = gains_regioes.diff_snapshots(snaps[prev], snaps[d])
        if d == "_prev":
            shallow_keys.add(data_key)
    # atividades carregadas com data passada: o ganho passa do dia detetado ao real
    pend = retroativos.mover_regioes(diffs, grupos)
    if pend:
        print(f"append_gains_regioes: retroativos por mover (dia detetado sem o ganho): {pend}")
    diffs = retroativos.so_dias_em_causa(diffs, ultimo, grupos)

    novos = 0
    for data_key, g in sorted(diffs.items()):
        if g:
            por_data[data_key] = {"data": data_key, "atletas": g}
            novos += 1
        elif data_key not in shallow_keys:
            # dia passado que deixou de ter ganho (re-scan): remove.
            # No fallback shallow não se apaga nada.
            por_data.pop(data_key, None)

    gerado = iso_utc(datetime.now(timezone.utc))
    dias_final = [por_data[k] for k in sorted(por_data)]
    gains_regioes.escrever(out_dir, dias_final, gerado)
    print(f"append_gains_regioes: {novos} dia(s) recomputado(s), {len(dias_final)} no total")
