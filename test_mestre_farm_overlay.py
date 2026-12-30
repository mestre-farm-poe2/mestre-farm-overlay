# -*- coding: utf-8 -*-
from mestre_farm_overlay import analyze_item, analyze_combo, OBJECTIVES

WAYSTONE_EN = """Item Class: Waystones
Rarity: Rare
Abandoned Bearings
Waystone (Tier 15)
--------
Monster Level: 79
Revives Available: 0 (augmented)
Item Rarity: +37% (augmented)
Pack Size: +9% (augmented)
Monster Rarity: +23% (augmented)
Monster Effectiveness: +44% (augmented)
Waystone Drop Chance: +125% (augmented)
--------
Item Level: 80
--------
25% more Monster Life
Monsters have 98% increased Stun Buildup
Monsters have 111% increased Elemental Ailment Application
Players have 25% less Cooldown Recovery Rate
Monsters deal 30% extra Fire Damage
Monsters are Armoured
--------
Can be used in a Map Device, allowing you to enter a Map. Waystones can only be used once.
--------
Corrupted
"""

WAYSTONE_DANGER = """Item Class: Waystones
Rarity: Rare
Bad Route
Waystone (Tier 15)
--------
Revives Available: 0
Item Rarity: +20%
Monster Effectiveness: +30%
Waystone Drop Chance: +90%
--------
Item Level: 80
--------
-10% to all maximum Resistances
Monsters Penetrate 12% Elemental Resistances
Players are Cursed with Elemental Weakness
Monsters have 400% increased Critical Hit Chance
Monsters deal 25% extra Chaos Damage
Monsters are faster
"""

TABLET_EN = """Item Class: Tablets
Rarity: Rare
Irradiated Tablet
--------
Adds an Irradiated effect to a Map
10 uses remaining
--------
Item Level: 79
--------
Monsters have 14% increased Effectiveness
Map has 32% increased number of Rare Monsters
18% increased Monster Rarity
Map has 1 additional Random Modifier
--------
Can be used in a personal Map Device to add modifiers to a Map.
"""

TABLET_PT = """Classe do Item: Tábuas
Raridade: Raro
Tábua Irradiada
--------
10 usos restantes
--------
Nível do Item: 79
--------
Monstros têm 12% de Efetividade aumentada
Mapa tem 30% de número aumentado de Monstros Raros
10% de Raridade de Itens aumentada
Mapa tem 1 Modificador Aleatório Adicional
"""

WAYSTONE_PT = """Classe do Item: Pedras-Guia
Raridade: Raro
Rota Desolada
Pedra-Guia (Nível 15)
--------
Revives Disponíveis: 1
Raridade de Itens: +30%
Tamanho do Grupo: +15%
Raridade dos Monstros: +35%
Efetividade dos Monstros: +28%
Chance de Pedra-Guia: +100%
--------
Nível do Item: 80
--------
Monstros têm mais Vida
Monstros são Blindados
Monstros têm mais Precisão
Jogadores têm menos Recuperação de Recarga
Monstros resistem a Atordoamento
"""


def main():
    stone = analyze_item(WAYSTONE_EN, OBJECTIVES[1], "Normal")
    print("WAYSTONE_EN", stone["score"], stone["verdict"], stone["mods"], stone["slots"], stone["warnings"])
    assert stone["kind"] == "waystone" and stone["tier"] == 15 and stone["slots"] == 3
    assert stone["score"] >= 60

    danger = analyze_item(WAYSTONE_DANGER, OBJECTIVES[0], "Normal")
    print("DANGER", danger["score"], danger["verdict"], danger["warnings"])
    assert "NÃO RODAR" in danger["verdict"]

    tablet = analyze_item(TABLET_EN, OBJECTIVES[1], "Normal")
    print("TABLET_EN", tablet["score"], tablet["verdict"], tablet["reasons"])
    assert tablet["kind"] == "tablet" and tablet["tablet_key"] == "irradiated"
    assert tablet["score"] >= 80

    tablet_pt = analyze_item(TABLET_PT, OBJECTIVES[0], "Normal")
    print("TABLET_PT", tablet_pt["score"], tablet_pt["verdict"], tablet_pt["reasons"])
    assert tablet_pt["kind"] == "tablet" and tablet_pt["score"] >= 75

    stone_pt = analyze_item(WAYSTONE_PT, OBJECTIVES[0], "Normal")
    print("WAYSTONE_PT", stone_pt["score"], stone_pt["verdict"], stone_pt["tier"], stone_pt["slots"])
    assert stone_pt["kind"] == "waystone" and stone_pt["tier"] == 15

    combo = analyze_combo([stone, tablet, tablet, tablet], OBJECTIVES[1])
    print("COMBO", combo["score"], combo["verdict"], combo["notes"])
    assert combo and combo["score"] >= 70

    empty = analyze_item("", OBJECTIVES[0], "Normal")
    assert empty["score"] == 0
    print("TODOS OS TESTES PASSARAM")


if __name__ == "__main__":
    main()

# --- v1.1: novos objetivos ---
RITUAL_TABLET = """Item Class: Tablets
Rarity: Rare
Ritual Tablet
--------
Adds Ritual Altars to a Map
10 uses remaining
--------
Item Level: 79
--------
18% increased Tribute from Monsters Sacrificed at Ritual Altars
35% increased chance for Omens
Map has 30% increased number of Rare Monsters
"""
_ritual = analyze_item(RITUAL_TABLET, OBJECTIVES[5], "Normal")
_irradiated = analyze_item(TABLET_EN, OBJECTIVES[5], "Normal")
print("RITUAL p/ UNICOS", _ritual["score"], _ritual["reasons"])
print("IRRADIADA p/ UNICOS", _irradiated["score"], _irradiated["warnings"])
assert _ritual["tablet_key"] == "ritual" and _ritual["score"] > _irradiated["score"]
for _obj in OBJECTIVES:
    _r = analyze_item(WAYSTONE_EN, _obj, "Normal")
    assert 0 <= _r["score"] <= 100, _obj
print("NOVOS OBJETIVOS OK:", len(OBJECTIVES))

# --- v1.2: receita + arquetipo ---
from mestre_farm_overlay import receita_texto, ARCHETYPES
for _obj in OBJECTIVES:
    assert "RECEITA IDEAL" in receita_texto(_obj)
_es = analyze_item(WAYSTONE_DANGER, OBJECTIVES[0], "Normal", "ES / Inoculação do Caos")
print("ARQUETIPOS OK", ARCHETYPES)
print("RECEITA UNICOS:", receita_texto(OBJECTIVES[5]).splitlines()[2])

# --- v1.3: ranking em lote ---
from mestre_farm_overlay import ranking_texto
_lote = [analyze_item(TABLET_EN, OBJECTIVES[1], "Normal"),
         analyze_item(RITUAL_TABLET, OBJECTIVES[1], "Normal"),
         analyze_item(WAYSTONE_EN, OBJECTIVES[1], "Normal"),
         analyze_item(WAYSTONE_DANGER, OBJECTIVES[1], "Normal")]
_rank = ranking_texto(_lote, 1, OBJECTIVES[1])
print(_rank)
assert "★ 1." in _rank and "corte" in _rank
print("RANKING OK")

# --- v1.4: medias do farm ---
from datetime import datetime, timedelta
from mestre_farm_overlay import farm_stats, stats_texto
_now = datetime(2026, 12, 29, 20, 0)
_entries = [
    {"divine": 2, "exalted": 30, "chaos": 60, "minutes": 30, "objective": OBJECTIVES[0],
     "combo_score": 80, "when": (_now - timedelta(minutes=20)).isoformat()},
    {"divine": 1, "exalted": 10, "chaos": 20, "minutes": 30, "objective": OBJECTIVES[1],
     "combo_score": 70, "when": (_now - timedelta(hours=3)).isoformat()},
]
_st = farm_stats(_entries, "Por hora (tudo)", _now)
assert _st["maps"] == 2 and abs(_st["divine_per_hour"] - 3.0) < 0.01, _st
assert farm_stats(_entries, "Última hora", _now)["maps"] == 1
print(stats_texto(_entries, "Por hora (tudo)", _now))
print("MEDIAS OK")

# --- v1.5: as 8 ideias ---
from mestre_farm_overlay import price_hint, compare_texto, queue_texto, summary_texto
_tab = analyze_item(TABLET_EN, OBJECTIVES[1], "Normal")
assert "PREÇO" in price_hint(_tab)
_cmp = compare_texto(analyze_item(WAYSTONE_DANGER, OBJECTIVES[0], "Normal"),
                     analyze_item(WAYSTONE_EN, OBJECTIVES[0], "Normal"))
assert "Vencedora" in _cmp
_fila = queue_texto(_lote, OBJECTIVES[1])
assert "FILA DA NOITE" in _fila and "combinação" in _fila
_resumo = summary_texto(_entries, "Por hora (tudo)", OBJECTIVES[0], 5)
assert "RESUMO DA SESSÃO" in _resumo and "faltam" in _resumo
print(_fila)
print("8 IDEIAS OK")

# --- v1.8: captura automatica de pedras por Ctrl+C ---
from mestre_farm_overlay import StoneCapture, is_waystone_text, capture_ranking_texto
assert is_waystone_text(WAYSTONE_EN) and is_waystone_text(WAYSTONE_PT)
assert not is_waystone_text(TABLET_EN) and not is_waystone_text("texto qualquer waystone tier 15")
_cap = StoneCapture(5)
assert _cap.add(TABLET_EN) == "ignored" and _cap.count == 0
assert _cap.add(WAYSTONE_EN) == "added" and _cap.count == 1
assert _cap.add(WAYSTONE_EN) == "duplicate" and _cap.count == 1
_cap.paused = True
assert _cap.add(WAYSTONE_PT) == "paused" and _cap.count == 1
_cap.paused = False
for _i in range(3):
    assert _cap.add(WAYSTONE_PT.replace("Rota Desolada", f"Rota {_i}")) == "added"
assert _cap.add(WAYSTONE_DANGER) == "complete" and _cap.count == 5 and _cap.complete
assert _cap.add(WAYSTONE_PT.replace("Rota Desolada", "Extra")) == "full"
_items = [analyze_item(r, OBJECTIVES[0], "Normal") for r in _cap.raws]
for _it, _r in zip(_items, _cap.raws):
    _it["raw"] = _r
_rank_cap = capture_ranking_texto(_items, OBJECTIVES[0])
assert "★ MELHOR" in _rank_cap and "Ordem de captura" in _rank_cap
_cap.clear(); assert _cap.count == 0 and not _cap.complete
print("CAPTURA AUTOMATICA OK")

# --- v1.8 consenso: 10 pedras, nivel romano e tooltip em portugues ---
from mestre_farm_overlay import stone_attributes, tooltip_line, roman
assert roman(15) == "XV" and roman(14) == "XIV" and roman(10) == "X"
_info = stone_attributes(WAYSTONE_EN)
assert _info["tier"] == 15 and _info["roman"] == "XV" and _info["name"] == "Abandoned Bearings"
assert tooltip_line("Monster Level: 79") == "Nível dos Monstros: 79"
assert tooltip_line("Item Rarity: +30% (augmented)") == "Raridade de Itens: +30%"
assert tooltip_line("Corrupted") == "Corrompido"
_cap10 = StoneCapture()
assert _cap10.target == 10
_cap10.set_target(20)
assert _cap10.target == 10  # teto de 10 espacos
print("10 PEDRAS + TOOLTIP OK")

# --- v1.9: ranking por objetivo, de cima pra baixo, com cores ---
from mestre_farm_overlay import rank_stones, score_color, SCORE_COLORS
assert score_color(85)[0] == "verde" and score_color(60)[0] == "intermediaria"
assert score_color(30)[0] == "vermelho"
assert score_color(90, "NÃO RODAR / MUITO PERIGOSA")[0] == "vermelho"
_raws = [WAYSTONE_DANGER, WAYSTONE_PT, WAYSTONE_EN]
for _obj in OBJECTIVES:
    _ranked = rank_stones(_raws, _obj, "Normal")
    assert [i["position"] for i in _ranked] == [1, 2, 3], _obj
    assert _ranked[0]["score"] >= _ranked[1]["score"] >= _ranked[2]["score"], _obj
    assert all(i["color"] == SCORE_COLORS[i["color_name"]] for i in _ranked), _obj
    assert sorted(i["capture_index"] for i in _ranked) == [0, 1, 2], _obj
_ranked_moedas = rank_stones(_raws, OBJECTIVES[0], "Normal")
assert _ranked_moedas[-1]["capture_index"] == 0  # perigosa por ultimo
assert _ranked_moedas[-1]["color_name"] == "vermelho"
# trocar o objetivo muda notas/ordem sem recopiar: pedra de drop alto sobe em sustentar
_drop_alto = WAYSTONE_PT.replace("Chance de Pedra-Guia: +100%", "Chance de Pedra-Guia: +140%") \
    .replace("Raridade de Itens: +30%", "Raridade de Itens: +5%")
_raridade_alta = WAYSTONE_PT.replace("Rota Desolada", "Rota Rica") \
    .replace("Raridade de Itens: +30%", "Raridade de Itens: +45%") \
    .replace("Chance de Pedra-Guia: +100%", "Chance de Pedra-Guia: +20%")
_par = [_drop_alto, _raridade_alta]
_top_moedas = rank_stones(_par, OBJECTIVES[0], "Normal")[0]["capture_index"]
_top_sustentar = rank_stones(_par, OBJECTIVES[3], "Normal")[0]["capture_index"]
print("RANKING v1.9 moedas top:", _top_moedas, "| sustentar top:", _top_sustentar)
assert _top_moedas == 1 and _top_sustentar == 0
print("RANKING POR OBJETIVO + CORES OK")

# --- v1.9 adicional: tablets ate 10, ranking e alocacao nas pedras ---
from mestre_farm_overlay import is_tablet_text, rank_tablets
assert is_tablet_text(TABLET_EN) and is_tablet_text(TABLET_PT)
assert not is_tablet_text(WAYSTONE_EN)
_cap_tab = StoneCapture(10, kind="tablet")
assert _cap_tab.add(WAYSTONE_EN) == "ignored" and _cap_tab.count == 0
assert _cap_tab.add(TABLET_EN) == "added"
assert _cap_tab.add(TABLET_EN) == "duplicate"
_pedras = rank_stones([WAYSTONE_EN, WAYSTONE_PT], OBJECTIVES[0], "Normal")
_tabs = rank_tablets([RITUAL_TABLET, TABLET_EN], OBJECTIVES[0], "Normal", _pedras)
assert [t["position"] for t in _tabs] == [1, 2]
assert _tabs[0]["combo_score"] >= _tabs[1]["combo_score"]
assert _tabs[0]["assigned_stone_position"] == 1 and _tabs[0]["assigned_stone_name"]
# objetivo Ritual/unicos: tablet de Ritual sobe
_tabs_ritual = rank_tablets([TABLET_EN, RITUAL_TABLET], OBJECTIVES[5], "Normal", _pedras)
assert _tabs_ritual[0]["tablet_key"] == "ritual", _tabs_ritual[0]["title"]
# sem pedras: ordena pela nota e nao aloca
_tabs_sem_pedra = rank_tablets([RITUAL_TABLET, TABLET_EN], OBJECTIVES[0], "Normal", [])
assert _tabs_sem_pedra[0]["assigned_stone_position"] is None
print("TABLETS RANKING + ALOCACAO OK",
      [(t["title"], t["score"], t["combo_score"], t["assigned_stone_position"]) for t in _tabs])

# --- v1.10: Layout C verde aprovado por Rafael ---
from mestre_farm_overlay import THEMES, DEFAULT_THEME, LAYOUT
assert LAYOUT == "C"
assert DEFAULT_THEME == "preto_amarelo" and DEFAULT_THEME in THEMES
assert "preto_amarelo" in THEMES
_theme = THEMES[DEFAULT_THEME]
assert all(v.startswith("#") and len(v) == 7 for k, v in _theme.items() if k != "label")
# referencia preto/amarelo: fundo escuro e destaque amarelo (R,G altos, B baixo)
_r, _g, _b = (int(_theme["bg"][i:i + 2], 16) for i in (1, 3, 5))
assert max(_r, _g, _b) < 40, _theme["bg"]
for _k in ("accent", "tab_active"):
    _r, _g, _b = (int(_theme[_k][i:i + 2], 16) for i in (1, 3, 5))
    assert _r > 200 and _g > 150 and _b < 80, (_k, _theme[_k])
print("LAYOUT PRETO AMARELO OK", list(THEMES))

# --- v1.12: Limpar/recomecar permite recopiar as MESMAS pedras/tablets ---
from mestre_farm_overlay import ClipboardGate
_cap_re = StoneCapture(10)
assert _cap_re.add(WAYSTONE_EN) == "added"
assert _cap_re.add(WAYSTONE_EN) == "duplicate"
_cap_re.clear()
assert _cap_re.count == 0
assert _cap_re.add(WAYSTONE_EN) == "added" and _cap_re.count == 1
_cap_tab_re = StoneCapture(10, kind="tablet")
assert _cap_tab_re.add(TABLET_EN) == "added"
_cap_tab_re.clear()
assert _cap_tab_re.add(TABLET_EN) == "added" and _cap_tab_re.count == 1
# Gate: mesmo texto, sequencia nova (Ctrl+C de novo) = copia nova.
_gate = ClipboardGate()
_gate.reset(WAYSTONE_EN, 100)          # foto ao abrir/limpar
assert not _gate.is_new_copy(WAYSTONE_EN, 100)   # nada copiado de novo
assert _gate.is_new_copy(WAYSTONE_EN, 101)       # recopiei a mesma pedra
assert not _gate.is_new_copy(WAYSTONE_EN, 101)
_gate.reset(WAYSTONE_EN, 101)          # Limpar com a pedra ainda copiada
assert not _gate.is_new_copy(WAYSTONE_EN, 101)   # nao entra sozinha
assert _gate.is_new_copy(WAYSTONE_EN, 102)       # Ctrl+C nela de novo entra
assert _gate.is_new_copy(WAYSTONE_PT, 103)       # outra pedra tambem
# Sem sequencia (fora do Windows): compara texto.
_gate2 = ClipboardGate()
_gate2.reset(WAYSTONE_EN)
assert not _gate2.is_new_copy(WAYSTONE_EN)
assert _gate2.is_new_copy(WAYSTONE_PT)
print("LIMPAR -> RECOPIAR MESMA PEDRA/TABLET OK")

# --- v1.13: atualizacoes via GitHub Releases ---
import os as _os, tempfile as _tf, zipfile as _zf
from mestre_farm_overlay import (APP_VERSION, parse_version, is_newer_version,
                                pick_update_asset, release_update_info,
                                check_for_update, apply_update_zip)
assert parse_version("v1.13.0") == (1, 13, 0)
assert parse_version("1.9") == (1, 9, 0)
assert is_newer_version("v9.9.9") and not is_newer_version(APP_VERSION)
assert not is_newer_version("v1.12.9") and not is_newer_version("lixo")
_rel = {"tag_name": "v9.9.9", "body": "novidades", "assets": [
    {"name": "completo.zip", "browser_download_url": "https://x/completo.zip"},
    {"name": "mestre-farm-overlay-v9-9-atualizacao.zip",
     "browser_download_url": "https://x/atualizacao.zip"}]}
_info = release_update_info(_rel)
assert _info["version"] == "9.9.9" and _info["download_url"].endswith("atualizacao.zip")
assert release_update_info({"tag_name": "v" + APP_VERSION, "assets": _rel["assets"]}) is None
assert release_update_info({"tag_name": "v9.9.9", "assets": []}) is None
assert check_for_update(fetch=lambda: _rel)["version"] == "9.9.9"
def _boom():
    raise RuntimeError("sem rede")
assert check_for_update(fetch=_boom) is None
with _tf.TemporaryDirectory() as _d:
    _target = _os.path.join(_d, "mestre_farm_overlay.py")
    open(_target, "w").write("# Mestre Farm antigo\n")
    _zip = _os.path.join(_d, "upd.zip")
    with _zf.ZipFile(_zip, "w") as _z:
        _z.writestr("MestreFarm/app/mestre_farm_overlay.py", "# Mestre Farm novo\n")
    _bak = apply_update_zip(_zip, _target)
    assert open(_target).read() == "# Mestre Farm novo\n"
    assert open(_bak).read() == "# Mestre Farm antigo\n"
    _bad = _os.path.join(_d, "bad.zip")
    with _zf.ZipFile(_bad, "w") as _z:
        _z.writestr("outra-coisa.txt", "oi")
    try:
        apply_update_zip(_bad, _target)
        raise AssertionError("zip invalido deveria falhar")
    except ValueError:
        pass
print("ATUALIZACAO GITHUB RELEASES OK", APP_VERSION)

# --- v1.14: icone final XV em destaque ---
from mestre_farm_overlay import ICON_PNG_B64
import base64 as _b64
assert APP_VERSION == "1.39.0"
assert _b64.b64decode(ICON_PNG_B64)[:8] == b"\x89PNG\r\n\x1a\n"
print("ICONE FINAL XV OK")

# --- v1.15: todos os tipos de farm visiveis como chips ---
from mestre_farm_overlay import OBJECTIVES, OBJECTIVE_CHIPS
assert [o for _l, o in OBJECTIVE_CHIPS] == OBJECTIVES
assert len(OBJECTIVE_CHIPS) == 13
print("CHIPS TODOS OS OBJETIVOS OK", [l for l, _o in OBJECTIVE_CHIPS])

# --- v1.15: duplicadas e remover abaixo de 50 ---
from mestre_farm_overlay import StoneCapture, item_fingerprint, low_score_capture_indexes
_cap = StoneCapture(10)
assert _cap.add(WAYSTONE_EN) == "added"
assert _cap.add(WAYSTONE_EN.replace("Abandoned Bearings", "  Abandoned   Bearings  ")) == "duplicate"
assert _cap.count == 1 and _cap.index_of(WAYSTONE_EN) == 0
assert item_fingerprint("A\nB") == item_fingerprint("b \n a")
_ranked_fake = [{"capture_index": 0, "score": 82}, {"capture_index": 1, "score": 49},
                {"capture_index": 2, "score": 50}, {"capture_index": 3, "score": 1}]
assert low_score_capture_indexes(_ranked_fake) == [1, 3]
_cap2 = StoneCapture(10); _cap2.raws = ["a", "b", "c", "d"]
assert _cap2.remove_indexes([1, 3]) == 2 and _cap2.raws == ["a", "c"]
print("DUPLICADA IGNORADA + REMOVER ABAIXO DE 50 OK")

# --- v1.15: tablet/pedra em portugues (formato do Rafael) ---
from mestre_farm_overlay import is_tablet_text, is_waystone_text, analyze_item, StoneCapture as _SC
TABLET_PT_RAFAEL = """Classe do Item: Tábuas
Raridade: Raro
Legendary Summons
Ritual Tablet
--------
TÁBUA
--------
Adiciona Altares Ritualísticos a um Mapa
Restam 10 utilizações
--------
Nível do Item: 79
--------
18% de aumento de Tributo de Monstros sacrificados em Altares Ritualísticos
35% de aumento da chance de Presságios
Mapa tem 30% de aumento no número de Monstros Raros
"""
assert is_tablet_text(TABLET_PT_RAFAEL), "tablet PT nao reconhecida"
_item = analyze_item(TABLET_PT_RAFAEL, OBJECTIVES[6])
assert _item["kind"] == "tablet" and _item["tablet_key"] == "ritual" and _item["uses"] == 10, _item
assert _SC(10, kind="tablet").add(TABLET_PT_RAFAEL) == "added"
WAYSTONE_PT_RAFAEL = """Classe do Item: Pedras-Guia
Raridade: Raro
Blasted Course
Pedra-Guia (Nível 15)
--------
Nível dos Monstros: 79
Renascimentos Disponíveis: 0
Raridade de Itens: +30%
Tamanho de Grupos de Monstros: +14%
Raridade de Monstros: +23%
Efetividade dos Monstros: +16%
Chance de obtenção de Pedra-Guia: +85%
--------
Nível do Item: 80
--------
+23% de vida de monstro
Monstros causam 15% do dano como dano de fogo adicional
Corrompido
"""
assert is_waystone_text(WAYSTONE_PT_RAFAEL), "pedra PT nao reconhecida"
_item2 = analyze_item(WAYSTONE_PT_RAFAEL, OBJECTIVES[0])
assert _item2["kind"] == "waystone" and _item2["score"] > 0, _item2
print("TABLET/PEDRA PT+EN OK", _item["title"], _item["score"], "|", _item2["title"], _item2["score"])

# --- v1.16: modo uma por uma (boa/ruim pelo corte de 50) ---
from mestre_farm_overlay import single_verdict, SINGLE_THRESHOLD, VIEW_MODES
assert SINGLE_THRESHOLD == 50 and VIEW_MODES == ["uma", "dez"]
_boa = single_verdict({"kind": "waystone", "score": 82,
                       "reasons": ["raridade de itens +45%"], "warnings": []},
                      OBJECTIVES[0])
assert _boa["good"] and _boa["quality"] == "muito boa"
assert "BOA" in _boa["headline"] and "taxas/chances melhores" in _boa["direction"]
assert "Acima de 50, as taxas/chances são melhores" in _boa["legend"]
assert "raridade" in _boa["legend"]
assert OBJECTIVES[0] in _boa["legend"]
_ruim = single_verdict({"kind": "tablet", "score": 32, "reasons": [],
                        "warnings": ["poucos mods de recompensa para esse farm"]},
                       OBJECTIVES[6])
assert not _ruim["good"] and _ruim["quality"] == "ruim"
assert "RUIM" in _ruim["headline"] and "taxas/chances piores" in _ruim["direction"]
assert "Abaixo de 50, as taxas/chances são piores" in _ruim["legend"]
assert "poucos mods" in _ruim["legend"]
assert single_verdict({"score": 50, "reasons": [], "warnings": []},
                      OBJECTIVES[0])["good"]
assert not single_verdict({"score": 49, "reasons": [], "warnings": []},
                          OBJECTIVES[0])["good"]
print("MODO UMA POR UMA OK", _boa["headline"], _boa["score"], "|",
      _ruim["headline"], _ruim["score"])


# --- v1.17: modo chamado 10 pedras, sem o nome antigo em texto visivel ---
for _fn in ("mestre_farm_overlay.py", "README.md", "LEIA-ME.txt",
            "instalador/instalador.zig"):
    _src = open(_fn, encoding="utf-8").read()
    assert "bolin" + "ha" not in _src.lower(), _fn
assert "● 10 pedras" in open("mestre_farm_overlay.py", encoding="utf-8").read()
print("NOME 10 PEDRAS OK")


# --- v1.17: legenda sem separar para o lado + cores por faixa ---
from mestre_farm_overlay import score_color
assert score_color(49)[0] == "vermelho"
assert score_color(50)[0] == "amarelo" and score_color(59)[0] == "amarelo"
assert score_color(60)[0] == "intermediaria"
assert score_color(69)[0] == "intermediaria"
assert score_color(70)[0] == "verde" and score_color(100)[0] == "verde"
assert score_color(90, "NÃO RODAR / MUITO PERIGOSA")[0] == "vermelho"
for _fn in ("mestre_farm_overlay.py", "README.md", "LEIA-ME.txt"):
    _src = open(_fn, encoding="utf-8").read().lower()
    assert "separa do lado" not in _src, _fn
    assert "esquerda da bag" not in _src, _fn
print("LEGENDA TAXAS/CHANCES + CORES POR FAIXA OK")

# --- v1.17: tablets PT/EN capturam e ranqueiam ---
from mestre_farm_overlay import rank_tablets as _rank_tablets
_tablet_cases = [
    ("Item Class: Tablets\nRarity: Rare\nIrradiated Tablet\n--------\n10 uses remaining\n", "irradiated"),
    ("Classe do Item: Tábuas\nRaridade: Raro\nTábua Irradiada\n--------\n10 usos restantes\n", "irradiated"),
    ("Item Class: Tablets\nRarity: Rare\nRitual Tablet\n--------\n10 uses remaining\n", "ritual"),
    ("Classe do Item: Tábuas\nRaridade: Raro\nLegendary Summons\nRitual Tablet\n--------\nTÁBUA\nAdiciona Altares Ritualísticos a um Mapa\nRestam 10 utilizações\n", "ritual"),
    ("Item Class: Tablets\nRarity: Rare\nBreach Tablet\n--------\n9 uses remaining\n", "breach"),
    ("Classe do Item: Tábuas\nRaridade: Raro\nTábua da Fenda\n--------\nRestam 9 utilizações\n", "breach"),
    ("Item Class: Tablets\nRarity: Rare\nAbyss Tablet\n--------\n8 uses remaining\n", "abyss"),
    ("Classe do Item: Tábuas\nRaridade: Raro\nTábua Abissal\n--------\n8 utilizações restantes\n", "abyss"),
    ("Item Class: Tablets\nRarity: Rare\nDelirium Tablet\n--------\n7 uses remaining\n", "delirium"),
    ("Classe do Item: Tábuas\nRaridade: Raro\nTábua do Delírio\n--------\n7 usos restantes\n", "delirium"),
]
_cap_tablets = StoneCapture(10, kind="tablet")
for _raw, _key in _tablet_cases:
    _item = analyze_item(_raw, OBJECTIVES[0])
    assert is_tablet_text(_raw) and _item["tablet_key"] == _key, (_raw, _item)
    assert _cap_tablets.add(_raw) in ("added", "complete")
assert _cap_tablets.count == 10
assert len(_rank_tablets(_cap_tablets.raws, OBJECTIVES[0])) == 10
print("TABLETS PT/EN CAPTURA + RANKING OK")

# --- v1.19: botao Atualizar na cor dourada de antes, so com atualizacao ---
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert 'text="⬆ Atualizar", bg="#b7791f", fg="#ffffff"' in _src
assert 'bg="#ffffff", fg="#1a1207"' not in _src
assert "Botao Atualizar so aparece se tiver atualizacao" in _src
assert "Atualizar agora" not in _src
assert "Atualizar v{info" not in _src
print("BOTAO ATUALIZAR DOURADO SO COM UPDATE OK")

# --- v1.19: pop-up de nota ao Ctrl+C com a telinha fechada ---
from mestre_farm_overlay import popup_notification, POPUP_MS, SCORE_COLORS as _SC2
_pop = popup_notification({"kind": "waystone", "score": 82, "title": "Rota Dourada",
                           "verdict": "RODAR", "reasons": [], "warnings": []},
                          OBJECTIVES[0])
assert _pop["good"] and _pop["score"] == 82 and _pop["color_name"] == "verde"
assert _pop["color"] == _SC2["verde"] and "BOA" in _pop["condition"]
assert "taxas/chances melhores" in _pop["direction"]
assert _pop["duration_ms"] == POPUP_MS > 0
_pop_ruim = popup_notification({"kind": "tablet", "score": 32, "title": "Tablet",
                                "verdict": "NAO RODAR", "reasons": [],
                                "warnings": []}, OBJECTIVES[6])
assert not _pop_ruim["good"] and _pop_ruim["color_name"] == "vermelho"
assert "RUIM" in _pop_ruim["condition"]
assert popup_notification({"score": 50, "title": "x", "reasons": [],
                           "warnings": []}, OBJECTIVES[0])["color_name"] == "amarelo"
assert popup_notification({"score": 65, "title": "x", "reasons": [],
                           "warnings": []}, OBJECTIVES[0])["color_name"] == "intermediaria"
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "show_popup(raw, \"waystone\")" in _src
assert "show_popup(raw, \"tablet\")" in _src
assert "root.after(duration, hide_popup)" in _src
print("POP-UP NOTA CTRL+C OK", _pop["condition"], _pop["score"], "|",
      _pop_ruim["condition"], _pop_ruim["score"])

# --- v1.19: aba Gerar melhor combinacao pedra + tablets ---
from mestre_farm_overlay import best_combination, rank_stones as _rs
assert best_combination([], [], OBJECTIVES[0]) is None
_stones = _rs([WAYSTONE_EN], OBJECTIVES[0])
_tablets = _rank_tablets([TABLET_EN, TABLET_PT_RAFAEL], OBJECTIVES[0],
                         ranked_stones=_stones)
_combo = best_combination(_stones, _tablets, OBJECTIVES[0])
assert _combo and _combo["stone"]["title"] == _stones[0]["title"]
assert 1 <= len(_combo["tablets"]) <= max(1, _stones[0].get("slots", 1))
assert _combo["score"] > 0 and _combo["color_name"] in (
    "verde", "intermediaria", "amarelo", "vermelho")
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert '"🧩 Combinação"' in _src and "Gerar melhor combinação" in _src
print("MELHOR COMBINACAO OK", _combo["score"], _combo["stone"]["title"],
      "+", [t["title"] for t in _combo["tablets"]])

_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "Copie a pedra desejada com Ctrl+C" in _src
assert "Melhores tablets para essa pedra" in _src
assert "Pedra desejada:" in _src
print("COMBINACAO PEDRA DESEJADA + OBJETIVO OK")


# --- v1.20: sugestoes para tablet verificada (exemplo do Rafael) ---
from mestre_farm_overlay import tablet_suggestions
TABLET_RAFAEL_2 = """Classe do Item: Tabuas
Raridade: Raro
Legendary Summons
Ritual Tablet
--------
TABUA
Adiciona Altares Ritualisticos a um Mapa
Restam 10 utilizacoes
--------
18% de aumento de experiencia
13% de aumento de efetividade dos monstros
25% de aumento de favores adiados
25% de reducao do custo de tributo
"""
_item = analyze_item(TABLET_RAFAEL_2, OBJECTIVES[6])
assert _item["kind"] == "tablet" and _item["tablet_key"] == "ritual"
assert any("favores adiados" in r for r in _item["reasons"]), _item
assert any("custo de tributo reduzido" in r for r in _item["reasons"]), _item
_sug = tablet_suggestions(TABLET_RAFAEL_2, OBJECTIVES[6])
assert any("Favores adiados +25%" in x for x in _sug), _sug
assert any("Custo de tributo -25%" in x for x in _sug), _sug
assert any("XP +18%" in x for x in _sug), _sug
assert any("Efetividade +13%" in x for x in _sug), _sug
assert _item["suggestions"] == _sug
print("SUGESTOES TABLET OK", _item["score"], _sug)


# --- v1.21: tablets meta da comunidade por objetivo ---
from mestre_farm_overlay import meta_tablet_suggestions, META_TABLETS
assert set(META_TABLETS) == set(OBJECTIVES)
assert "Irradiadas" in meta_tablet_suggestions(OBJECTIVES[1])[0]
assert "Freedom of Faith" in meta_tablet_suggestions(OBJECTIVES[6])[0]
assert "Wombgifts" in meta_tablet_suggestions(OBJECTIVES[7])[0]
assert "experiencia" in meta_tablet_suggestions(OBJECTIVES[2])[0]
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "Meta da comunidade para esse objetivo" in _src
print("TABLETS META COMUNIDADE OK")


# --- v1.22: pedra fraca na combinacao + idioma PT/EN ---
from mestre_farm_overlay import combination_lines, stone_shortcomings, tr, objective_text, LANGUAGES
_weak_stone = dict(_stones[0], score=31, tier=15, mods=6, slots=3,
                   props=dict(item_rarity=5, pack=4, monster_rarity=6,
                              effectiveness=5, waystone_drop=30),
                   warnings=["tamanho de grupo baixo"])
_weak_combo = dict(_combo, score=61, stone=_weak_stone)
_lines = combination_lines(_weak_combo, OBJECTIVES[5])
assert "PEDRA FRACA" in _lines[0] and "NÃO É UMA BOA COMBINAÇÃO" in _lines[0], _lines
assert not any("MELHOR COMBINAÇÃO" in l for l in _lines)
assert any("Troque ou rerrole" in l for l in _lines)
assert any("O que falta nela" in l for l in _lines)
assert any("raridade de itens" in l for l in _lines)
assert stone_shortcomings(_weak_stone, OBJECTIVES[5])
_lines_en = combination_lines(_weak_combo, OBJECTIVES[5], "en")
assert "WEAK WAYSTONE" in _lines_en[0], _lines_en
assert any("Replace or reroll" in l for l in _lines_en)
assert LANGUAGES == ("pt", "en")
assert tr("◆ Pedras", "en") == "◆ Stones"
assert tr("⚙ Opções", "en") == "⚙ Options"
assert objective_text(OBJECTIVES[0], "en").startswith("Currency")
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "Idioma / Language:" in _src and '"Português"' in _src and '"English"' in _src
assert 'settings["language"]' in _src
print("PEDRA FRACA + IDIOMA PT/EN OK", _lines[0], "|", _lines_en[0])

# --- v1.23: formula congelada (regressao de pontuacao) ---
from mestre_farm_overlay import SCORING_VERSION
assert SCORING_VERSION == "1.0"
_GOLD_STONE = """Classe do Item: Pedras-Guia
Raridade: Raro
Blasted Course
Pedra-Guia (Nível 15)
Nível dos Monstros: 79
Renascimentos Disponíveis: 0
Raridade de Itens: +30%
Tamanho de Grupos de Monstros: +14%
Raridade de Monstros: +23%
Efetividade dos Monstros: +16%
Chance de obtenção de Pedra-Guia: +85%
--------
Nível do Item: 80
--------
+23% de vida de monstro
Monstros causam 15% do dano como dano de fogo adicional
Monstros causam 15% do dano como dano de frio adicional
Monstros têm a precisão aumentada em 33%
Monsters have 31% chance to Poison on Hit
Dano dos monstros ignora 13% das resistências elementais
Corrompido"""
_GOLD_TABLET = """Classe do Item: Tábuas
Raridade: Raro
Legendary Summons
Ritual Tablet
TÁBUA
Adiciona Altares Ritualísticos a um Mapa
Restam 10 utilizações
--------
Ganho de experiência no mapa aumentado em 18%
Monstros têm a efetividade aumentada em 13%
Favores adiados em Altares Ritualísticos no mapa reaparecem 25% mais rápido
Favores recriados em Altares Ritualísticos no mapa têm o custo de tributo reduzido em 25%"""
assert [analyze_item(_GOLD_STONE, o)["score"] for o in OBJECTIVES] == [60,63,55,63,60,57,54,59,57,59,59,58,56]
assert [analyze_item(_GOLD_TABLET, o)["score"] for o in OBJECTIVES] == [81,80,80,79,80,92,92,56,56,56,56,57,56]
assert analyze_item(_GOLD_STONE, OBJECTIVES[0])["scoring_version"] == "1.0"
print("FORMULA CONGELADA v1.0 OK")

# --- v1.24: telinha melhores combinacoes por objetivo ---
from mestre_farm_overlay import BEST_FARM_COMBOS, best_farm_combos_lines
assert set(BEST_FARM_COMBOS) == set(OBJECTIVES)
for _obj, _combo in BEST_FARM_COMBOS.items():
    assert _combo["stone"] and len(_combo["tablets"]) == 3 and _combo["why"]
_lines = best_farm_combos_lines(OBJECTIVES[5])
assert _lines[0].startswith("🏆 MELHORES")
assert _lines[4].startswith("★ ") and "Únicos" in _lines[4], _lines[:6]
assert any("Freedom of Faith" in l for l in _lines)
assert any("Wombgifts" in l for l in _lines)
assert any("Irradiada" in l for l in best_farm_combos_lines(OBJECTIVES[0]))
_lines_en = best_farm_combos_lines(OBJECTIVES[0], "en")
assert _lines_en[0].startswith("🏆 BEST")
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert '"🏆 Melhores"' in _src and "draw_best_combos" in _src
print("MELHORES COMBINACOES OK")


# --- v1.25: calculadora de farm no mapa / Moedas lucro / conversao ---
from mestre_farm_overlay import (CURRENCY_TYPES, CURRENCY_KEYS,
    make_farm_entry, format_duration, parse_farm_number)
assert len(CURRENCY_TYPES) >= 35
for _key in ("divine", "exalted", "chaos", "mirror", "vaal", "regal",
             "annulment", "fracturing", "gold"):
    assert _key in CURRENCY_KEYS
assert parse_farm_number("1,5") == 1.5 and parse_farm_number("") == 0
assert format_duration(754) == "12:34"
_farm_entries = [
    make_farm_entry(OBJECTIVES[0], minutes=30,
                    currencies={"divine": 2, "exalted": 25, "chaos": 100, "vaal": 4},
                    loot_divine=0.5, cost_divine=0.5),
    make_farm_entry(OBJECTIVES[0], minutes=30,
                    currencies={"divine": 1, "chaos": 50},
                    loot_divine=0, cost_divine=0),
]
assert _farm_entries[0]["currencies"]["vaal"] == 4
assert _farm_entries[0]["divine"] == 2 and _farm_entries[0]["chaos"] == 100
_values = {"exalted": 0.04, "chaos": 0.01, "vaal": 0.05}
_fst = farm_stats(_farm_entries, "Por hora (tudo)", currency_values=_values,
                  divine_in_chaos=100, divine_in_exalted=25)
assert _fst["maps"] == 2 and _fst["minutes"] == 60
assert _fst["currencies"]["chaos"]["total"] == 150
assert abs(_fst["currencies"]["chaos"]["per_hour"] - 150) < 0.01
# convertido: 3 Divine + 25*0.04 + 150*0.01 + 4*0.05 = 5.7 Divine
assert abs(_fst["converted_divine"] - 5.7) < 0.001, _fst
assert abs(_fst["equivalent_chaos"] - 570) < 0.01
assert abs(_fst["equivalent_exalted"] - 142.5) < 0.01
assert abs(_fst["total_profit_divine"] - 5.7) < 0.001  # +0.5 loot -0.5 custo
assert abs(_fst["total_profit_divine_per_map"] - 2.85) < 0.001
_ftext = stats_texto(_farm_entries, "Por hora (tudo)", currency_values=_values,
                     divine_in_chaos=100, divine_in_exalted=25)
assert "Moedas farmadas" in _ftext and "equivale a 570 Chaos" in _ftext
assert "Lucro total convertido" in _ftext and "Divine/hora" in _ftext
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert '"💰 Farm"' in _src and "Moedas lucro" in _src
assert "Ctrl+C numa moeda soma a pilha" in _src
assert "Registrar mapa" in _src and "Iniciar mapa" in _src
assert "currency_values_divine" in _src
print("CALCULADORA FARM v1.25 OK")


# --- v1.26: Ctrl+C em moedas soma pilha / principais primeiro / pesquisa ---
from mestre_farm_overlay import parse_currency_text, is_currency_text
assert CURRENCY_KEYS[:7] == ["divine", "exalted", "greater_exalted",
    "perfect_exalted", "chaos", "greater_chaos", "perfect_chaos"], CURRENCY_KEYS[:7]
_c = parse_currency_text("Item Class: Stackable Currency\nRarity: Currency\n"
    "Divine Orb\n--------\nStack Size: 3/10\n")
assert _c["key"] == "divine" and _c["quantity"] == 3, _c
_c = parse_currency_text("Classe do Item: Moeda Empilhável\nRaridade: Moeda\n"
    "Orbe do Caos Perfeito\n--------\nTamanho da pilha: 5/20\n")
assert _c["key"] == "perfect_chaos" and _c["quantity"] == 5, _c
_c = parse_currency_text("Classe do Item: Moeda\nRaridade: Moeda\n"
    "Orbe Exaltado Maior\n--------\nTamanho da pilha: 7/20\n")
assert _c["key"] == "greater_exalted" and _c["quantity"] == 7, _c
_c = parse_currency_text("Item Class: Stackable Currency\nRarity: Currency\n"
    "Greater Chaos Orb\n--------\nStack Size: 12/20\n")
assert _c["key"] == "greater_chaos" and _c["quantity"] == 12, _c
# todo item-moeda: essencia, osso do Abismo e omen entram como moeda nova
for _name, _qty in (("Perfect Essence of Battle", 2),
                    ("Preserved Collarbone", 4),
                    ("Omen of Whittling", 1)):
    _c = parse_currency_text("Item Class: Stackable Currency\nRarity: Currency\n"
        f"{_name}\n--------\nStack Size: {_qty}/10\n")
    assert _c and _c["dynamic"] and _c["quantity"] == _qty, (_name, _c)
assert parse_currency_text("texto qualquer solto") is None
assert not is_currency_text("Item Class: Waystones\nRarity: Rare\n"
    "Rota\nWaystone (Tier 15)\n--------\nRevives Available: 0\n")
# moeda dinamica entra no registro e nas medias com o nome copiado
_dyn = parse_currency_text("Item Class: Stackable Currency\nRarity: Currency\n"
    "Preserved Collarbone\n--------\nStack Size: 4/10\n")
_entry = make_farm_entry(OBJECTIVES[8], minutes=10,
    currencies={_dyn["key"]: 4, "perfect_chaos": 5},
    currency_labels={_dyn["key"]: _dyn["label"]})
assert _entry["currencies"][_dyn["key"]] == 4
assert _entry["currency_labels"][_dyn["key"]] == "Preserved Collarbone"
_dst = farm_stats([_entry], "Por hora (tudo)")
assert _dst["currencies"][_dyn["key"]]["label"] == "Preserved Collarbone"
assert _dst["currencies"]["perfect_chaos"]["total"] == 5
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "register_currency" in _src and "is_currency_text(raw)" in _src
assert "currency_search_var" in _src and "filter_currency_rows" in _src
assert "pesquisar moeda" in _src and "MOEDA SOMADA" in _src
print("MOEDAS CTRL+C v1.26 OK")


# --- v1.27: sem caixinhas de moeda, Ctrl+C soma automatico ---
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "tracked_var" not in _src and "DEFAULT_TRACKED_CURRENCIES" not in _src
assert "moeda · Ctrl+C soma automático" in _src
assert "sem caixinha para marcar" in _src
# unica caixinha restante e a de pausar captura nas Opcoes
assert _src.count("tk.Checkbutton") == 1
assert "Pausar captura automática" in _src
print("SEM CAIXINHAS MOEDA v1.27 OK")


# --- v1.28: Ctrl+C repetido na mesma pilha nao soma de novo ---
from mestre_farm_overlay import CurrencyCapture
_cc = CurrencyCapture()
_pilha = ("Item Class: Stackable Currency\nRarity: Currency\n"
          "Divine Orb\n--------\nStack Size: 3/10\n")
assert _cc.add(_pilha)[0] == "added"
assert _cc.add(_pilha)[0] == "duplicate"  # Ctrl+C repetido: so uma vez
assert _cc.add(_pilha)[0] == "duplicate"
# pilha diferente (outra quantidade/moeda) soma normalmente
assert _cc.add(_pilha.replace("3/10", "5/10"))[0] == "added"
assert _cc.add("Classe do Item: Moeda Empilhavel\nRaridade: Moeda\n"
               "Orbe do Caos Perfeito\n--------\nTamanho da pilha: 5/20\n")[0] == "added"
assert _cc.add("texto qualquer solto")[0] == "ignored"
_cc.clear()  # registrar o mapa libera o proximo mapa
assert _cc.add(_pilha)[0] == "added"
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "MOEDA JÁ SOMADA" in _src and "currency_capture.clear()" in _src
assert "recopiar a mesma pilha soma" not in _src.lower()
print("MOEDA DUPLICADA v1.28 OK")

# Limpar na aba Farm zera a contagem de moedas e libera recopiar
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert 'if state["tab"] == "💰 Farm":' in _src
assert "Contagem de moedas limpa" in _src
print("LIMPAR MOEDAS FARM OK")

# Atualizacao automatica ao detectar versao nova, sem apertar botao
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "Atualizando automaticamente" in _src
assert "update_failed_version" in _src
assert "Clique em ⬆ Atualizar para baixar" not in _src
print("ATUALIZACAO AUTOMATICA OK")

# Sem lista fixa de moedas: so aparecem as copiadas (nome + quantidade)
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "for key, label in CURRENCY_TYPES:\n        add_currency_row" not in _src
assert "Nenhuma moeda ainda. Copie moedas com Ctrl+C" in _src
assert "só aparecem as moedas" in _src and "clear_currency_rows" in _src
print("SEM LISTA FIXA MOEDAS OK")

# Total embaixo na unidade escolhida, sem valor Div por linha
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert 'text="valor Div"' not in _src
assert "draw_currency_total" in _src and "set_total_unit" not in _src
assert 'text="Total: 0 Divine · 0 Chaos · 0 Exalted"' in _src
print("TOTAL UNIDADE ESCOLHIDA OK")


# --- v1.29: taxas automaticas, topo limpo no Farm, 5 abas, maximizar ---
from mestre_farm_overlay import (parse_poe_ninja_currency_rates,
    fetch_currency_rates, currency_rates_stale, currency_value_divine,
    DEFAULT_CURRENCY_VALUES_DIVINE)
# reserva ja converte as moedas da foto do Rafael sem digitar taxa
_foto = {"greater_augmentation": 3, "chaos": 3, "regal": 6,
         "perfect_transmutation": 1, "annulment": 1, "transmutation": 1,
         "greater_transmutation": 2, "alchemy": 2}
_entry_foto = make_farm_entry(OBJECTIVES[0], minutes=10, currencies=_foto)
_st_foto = farm_stats([_entry_foto], "Por hora (tudo)")
assert 0.79 < _st_foto["converted_divine"] < 0.82, _st_foto
assert 11 < _st_foto["equivalent_chaos"] < 12, _st_foto
assert 295 < _st_foto["equivalent_exalted"] < 315, _st_foto
# poe.ninja: base divine e base exalted dao a mesma conta
_payload_div = {"core": {"primary": "divine",
                         "rates": {"chaos": 14.42, "exalted": 376.9}},
                "items": [{"id": "chaos", "name": "Chaos Orb"},
                          {"id": "annul", "name": "Orb of Annulment"}],
                "lines": [{"id": "chaos", "primaryValue": 0.0694},
                          {"id": "annul", "primaryValue": 0.529}]}
_rates = parse_poe_ninja_currency_rates([_payload_div], league="Teste")
assert abs(_rates["values"]["chaos"] - 0.0694) < 1e-9
assert abs(_rates["values"]["annulment"] - 0.529) < 1e-9
assert abs(_rates["divine_in_chaos"] - 14.42) < 0.01
assert abs(_rates["divine_in_exalted"] - 376.9) < 0.1
_payload_ex = {"core": {"primary": "exalted",
                        "rates": {"divine": 0.00265, "chaos": 0.0382}},
               "items": [{"id": "chaos", "name": "Chaos Orb"}],
               "lines": [{"id": "chaos", "primaryValue": 26.2}]}
_rates_ex = parse_poe_ninja_currency_rates([_payload_ex])
assert abs(_rates_ex["values"]["chaos"] - 0.06943) < 0.001
assert abs(_rates_ex["divine_in_exalted"] - 377.4) < 1
assert currency_value_divine("chaos") == DEFAULT_CURRENCY_VALUES_DIVINE["chaos"]
assert currency_rates_stale(None) and currency_rates_stale({})
assert not currency_rates_stale(_rates)
# fetch com fonte falsa: liga vigente + tipos, sem rede
_calls = []
def _fake_fetch(url):
    _calls.append(url)
    if url.endswith("/leagues"):
        return [{"id": "Conquerors of Wraeclast", "name": "Conquerors"}]
    return _payload_div
_fetched = fetch_currency_rates(fetch_json=_fake_fetch)
assert _fetched["league"] == "Conquerors of Wraeclast"
assert any("type=Currency" in u for u in _calls)
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "Taxas automáticas" in _src and "refresh_currency_rates" in _src
assert "Copiado:" in _src and "divine_in_chaos" in _src
# topo some na aba Farm e volta nas outras
assert 'name not in ("💰 Farm", "⚙ Opções")' in _src and "top_frame.pack_forget()" in _src
# abas de baixo: so Uma por uma, Pedras, Tablets, Combo, Farm
assert '("🎯 Uma por uma", "🎯 Uma por uma")' in _src
assert '("🏆 Melhores", "🏆 Top")' not in _src
assert '("🔍 Detalhe", "🔍 Det.")' not in _src
assert '("⚙ Opções", "⚙")' not in _src
# Registrar mapa maior, com respiro
assert 'farm_action_row.pack(fill="x", pady=(12, 6))' in _src
assert 'font=(FONT, 13, "bold"), padx=14, pady=10' in _src
# maximizar/restaurar adaptando o conteudo
assert "toggle_maximize" in _src and "_panel_resized" in _src
assert "winfo_screenwidth" in _src and "maximize_btn" in _src
print("TAXAS AUTOMATICAS + FARM LIMPO + MAXIMIZAR v1.29 OK")

# --- v1.31: Expedicao, Templo, Overseer/Chefes ---
from mestre_farm_overlay import (expedition_remnant_lines, runic_ward_lines,
                                tablet_suggestions, meta_tablet_suggestions)
assert OBJECTIVES[10].startswith("Expedição") and OBJECTIVES[11].startswith("Templo")
assert OBJECTIVES[12].startswith("Overseer")
_exp = analyze_item("Classe do Item: Tábuas\nRaridade: Raro\nTeste\nExpedition Tablet\nRestam 10 utilizações\n--------\nAdds a Verisium Remnant to a Map\nMonsters from Expedition drop more Verisium", OBJECTIVES[10])
assert _exp["tablet_key"] == "expedition" and _exp["score"] >= 70, _exp
assert any("Scouring Flame" in l for l in expedition_remnant_lines("Gasp Fire Ward"))
assert any("Salvaguarda" in l for l in runic_ward_lines(0, {"peito": 180}))
assert "Remnant" in meta_tablet_suggestions(OBJECTIVES[10])[0]
print("EXPEDICAO TEMPLO OVERSEER v1.31 OK")

# --- v1.31 categorias: mecanica -> objetivo mais comum primeiro ---
from mestre_farm_overlay import MECHANICS, mechanic_goals, farm_label
assert MECHANICS == ["Geral", "Ritual", "Fenda", "Abismo", "Delírio",
                     "Expedição", "Templo", "Supervisor/Chefes"]
assert mechanic_goals("Ritual")[0][0] == "Itens raros"
assert mechanic_goals("Expedição")[1][0] == "Verísio/Remanescente"
assert farm_label("Ritual", "Itens raros") == "Ritual · Itens raros"
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "1) MECÂNICA" in _src and "2) O QUE FARMAR" in _src
print("CATEGORIAS MECANICA OBJETIVO v1.31 OK")

# --- v1.31 rotulos PT; EN so no idioma ingles ---
from mestre_farm_overlay import GOALS_EN, MECHANICS_EN, objective_text, OBJECTIVES as _OBJ
assert mechanic_goals("Expedição")[2][0] == "Diários/Runas"
assert GOALS_EN["Verísio/Remanescente"] == "Verisium/Remnant"
assert GOALS_EN["Diários/Runas"] == "Logbooks/Runes"
assert MECHANICS_EN["Supervisor/Chefes"] == "Overseer/Bosses"
assert "Verísio" in objective_text(_OBJ[10]) and "Verisium" in objective_text(_OBJ[10], "en")
print("ROTULOS PT v1.31 OK")

# --- v1.32 combinacao compacta: 3 tabuas reais por mecanica/objetivo ---
from mestre_farm_overlay import common_tablet_combo, TABLET_IMAGES_B64, MECHANIC_CATEGORIES
assert {"ritual","irradiada","fenda","abismo","delirio","expedicao","templo","supervisor","freedom_of_faith","wraeclast_besieged"} <= set(TABLET_IMAGES_B64)
for _mech, _goals in MECHANIC_CATEGORIES:
    for _goal, _idx in _goals:
        _combo = common_tablet_combo(_mech, _goal)
        assert len(_combo) == 3 and all(c[0] in TABLET_IMAGES_B64 for c in _combo), (_mech,_goal,_combo)
assert [c[0] for c in common_tablet_combo("Ritual","Itens raros")] == ["freedom_of_faith","ritual","ritual"]
print("COMBINACAO TABUAS COMPACTA v1.32 OK")

# --- v1.33 pedra mais comum junto da combinacao, por mecanica ---
from mestre_farm_overlay import common_stone_text
for _mech, _goals in MECHANIC_CATEGORIES:
    for _goal, _idx in _goals:
        _txt = common_stone_text(_mech, _goal)
        assert _txt.startswith("◆ Pedra mais comum: Pedra"), (_mech, _goal, _txt)
assert "tamanho de grupo" in common_stone_text("Ritual", "Itens raros")
assert common_stone_text("Ritual", "Itens raros") != common_stone_text("Expedição", "Moedas")
print("PEDRA MAIS COMUM v1.33 OK")

# --- v1.34 combinacoes validadas com referencias da comunidade ---
assert common_tablet_combo("Ritual","Únicos raros")[0][0] == "freedom_of_faith"
assert all("presságios" not in c[1] for c in common_tablet_combo("Ritual","Únicos raros"))
assert common_tablet_combo("Fenda","Dádivas/Sangue da Colmeia")[0][0] == "wraeclast_besieged"
assert [c[0] for c in common_tablet_combo("Expedição","Verísio/Remanescente")] == ["irradiada"]*3
assert [c[1] for c in common_tablet_combo("Abismo","Presságios")] == ["profundezas"]*3
assert [c[0] for c in common_tablet_combo("Delírio","Fragmentos/Simulacro")] == ["delirio"]*3
assert [c[0] for c in common_tablet_combo("Templo","Cristais/Infusores")] == ["templo"]*3
assert common_tablet_combo("Supervisor/Chefes","Saque do chefe")[2][0] == "supervisor"
assert all(c[1] == "experiência" for c in common_tablet_combo("Geral","XP"))
assert "6 mods" in common_stone_text("Geral","Moedas")
assert "sobrevivível" in common_stone_text("Templo","Cristais/Infusores")
print("COMBINACOES VALIDADAS v1.34 OK")

_src=open("mestre_farm_overlay.py",encoding="utf-8").read()
assert 'name not in ("💰 Farm", "⚙ Opções")' in _src
print("ENGRENAGEM OPCOES SEM COMBINACAO OK")

assert "Botao Atualizar so aparece se tiver atualizacao" in _src
print("BOTAO ATUALIZAR SO COM ATUALIZACAO OK")

# --- v1.36: botao Atualizar so aparece se tiver atualizacao ---
_src = open("mestre_farm_overlay.py", encoding="utf-8").read()
assert "Botao Atualizar so aparece se tiver atualizacao" in _src
assert "update_btn.pack_forget()" in _src
print("BOTAO ATUALIZAR SO COM ATUALIZACAO OK")

# --- v1.37: tipo de mapa, cada mecanica no seu lugar ---
from mestre_farm_overlay import mechanic_map_types, MECHANICS as _MECHS
for _m in _MECHS:
    _types = mechanic_map_types(_m)
    assert _types[0] == "Mapa normal" and len(_types) == 2, (_m, _types)
assert mechanic_map_types("Expedição") == ["Mapa normal", "Grande Expedição"]
assert mechanic_map_types("Abismo")[1] == "Cidade / Área purificada"
assert [c[0] for c in common_tablet_combo("Expedição","Moedas","Mapa normal")] == ["expedicao","expedicao","irradiada"]
assert [c[0] for c in common_tablet_combo("Expedição","Moedas","Grande Expedição")] == ["irradiada"]*3
assert "8 mods" in common_stone_text("Expedição","Moedas","pt","Grande Expedição")
assert "sobrevivível" in common_stone_text("Expedição","Moedas","pt","Mapa normal")
assert "3) TIPO DE MAPA" in _src and "4) COMBINAÇÃO MAIS COMUM" in _src
assert "build_map_chips" in _src
print("TIPO DE MAPA v1.37 OK")

assert TABLET_IMAGES_B64["freedom_of_faith"] != TABLET_IMAGES_B64["ritual"]
assert TABLET_IMAGES_B64["wraeclast_besieged"] != TABLET_IMAGES_B64["fenda"]
print("IMAGENS UNICAS v1.38 OK")
