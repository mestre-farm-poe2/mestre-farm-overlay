#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mestre Farm Overlay v1.35 - Path of Exile 2
Overlay simples para analisar pedras-guia (Waystones) e tablets de farming.

Seguranca da conta:
- Nao le memoria do jogo, nao modifica o cliente e nao automatiza o personagem.
- Observa a area de transferencia so para registrar pedra-guia copiada com
  Ctrl+C (captura automatica, pausavel no menu Opcoes); F9 continua manual.
- Uso: clique no icone, copie cada pedra da bag com Ctrl+C e ela preenche
  uma das 10 pedras; passe o mouse na pedra para ver os atributos.
"""
import json
import time
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta

META_DATE = "29/12/2026"
# No .exe (PyInstaller), __file__ aponta para a pasta temporaria de extracao;
# logs/configuracoes devem ficar ao lado do executavel.
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    # Pacote .exe v1.6: script em app\, dados ao lado do MestreFarm.exe.
    if os.path.basename(APP_DIR) == "app" and os.path.isdir(
            os.path.join(os.path.dirname(APP_DIR), "runtime")):
        APP_DIR = os.path.dirname(APP_DIR)
LOG_PATH = os.path.join(APP_DIR, "farm_log.json")

OBJECTIVES = [
    "Moedas (Divine/Chaos/Exalted)",
    "Tablets para vender",
    "XP / subir nível",
    "Sustentar pedras-guia",
    "Itens raros para vender",
    "Únicos raros (Headhunter/Mageblood)",
    "Altares do Ritual (tributo/omens)",
    "Fenda (Breach)",
    "Abismo (Abyss)",
    "Delírio",
    "Expedição (Verisium/Remnant)",
    "Templo (Vaal)",
    "Overseer / Chefes",
]
PROFILES = ["Normal", "Cauteloso", "Forte (aceita 6 mods)"]
PERIODS = ["Por hora (tudo)", "Última hora", "Hoje", "Últimos 10 mapas"]
# Moedas do PoE2 para a calculadora: Ctrl+C identifica e soma automatico,
# sem caixinha; quantidade farmada de cada uma entra no registro do mapa.
CURRENCY_TYPES = [
    # Moedas principais primeiro: Divine, Exalted e Chaos (com niveis).
    ("divine", "Divine Orb"),
    ("exalted", "Exalted Orb"), ("greater_exalted", "Greater Exalted Orb"),
    ("perfect_exalted", "Perfect Exalted Orb"),
    ("chaos", "Chaos Orb"), ("greater_chaos", "Greater Chaos Orb"),
    ("perfect_chaos", "Perfect Chaos Orb"),
    ("mirror", "Mirror of Kalandra"),
    ("annulment", "Orb of Annulment"), ("fracturing", "Fracturing Orb"),
    ("vaal", "Vaal Orb"),
    ("regal", "Regal Orb"), ("greater_regal", "Greater Regal Orb"),
    ("perfect_regal", "Perfect Regal Orb"),
    ("alchemy", "Orb of Alchemy"), ("chance", "Orb of Chance"),
    ("transmutation", "Orb of Transmutation"),
    ("greater_transmutation", "Greater Orb of Transmutation"),
    ("perfect_transmutation", "Perfect Orb of Transmutation"),
    ("augmentation", "Orb of Augmentation"),
    ("greater_augmentation", "Greater Orb of Augmentation"),
    ("perfect_augmentation", "Perfect Orb of Augmentation"),
    ("lesser_jewellers", "Lesser Jeweller's Orb"),
    ("greater_jewellers", "Greater Jeweller's Orb"),
    ("perfect_jewellers", "Perfect Jeweller's Orb"),
    ("gemcutters", "Gemcutter's Prism"),
    ("glassblowers", "Glassblower's Bauble"),
    ("armourers", "Armourer's Scrap"),
    ("blacksmiths", "Blacksmith's Whetstone"),
    ("arcanists", "Arcanist's Etcher"),
    ("artificers", "Artificer's Orb"),
    ("wisdom", "Scroll of Wisdom"),
    ("transmutation_shard", "Transmutation Shard"),
    ("regal_shard", "Regal Shard"), ("chance_shard", "Chance Shard"),
    ("artificers_shard", "Artificer's Shard"),
    ("simulacrum_splinter", "Simulacrum Splinter"),
    ("breach_splinter", "Breach Splinter"),
    ("hiveblood", "Hiveblood"), ("wombgift", "Wombgift"),
    ("verisium", "Verisium"),
    ("astragali", "Astragali"), ("scrap_metal", "Scrap Metal"),
    ("burial_medallion", "Burial Medallion"),
    ("exotic_coinage", "Exotic Coinage"),
    ("broken_circle_artifact", "Broken Circle Artifact"),
    ("black_scythe_artifact", "Black Scythe Artifact"),
    ("order_artifact", "Order Artifact"), ("sun_artifact", "Sun Artifact"),
    ("ritual_tribute", "Tributo do Ritual"),
    ("gold", "Ouro (Gold)"),
]
CURRENCY_KEYS = [key for key, _label in CURRENCY_TYPES]
CURRENCY_LABELS = dict(CURRENCY_TYPES)
# Taxas de reserva (valor de 1 unidade em Divine), lidas em 30/12/2026
# da liga Conquerors of Wraeclast. Servem para a conversao ja nascer
# somando; ao abrir, o programa busca taxas novas no poe.ninja (1x/hora,
# com cache) e substitui estes valores. Sem rede, usa a reserva/cache.
DEFAULT_CURRENCY_VALUES_DIVINE = {
    "divine": 1.0, "exalted": 0.00265, "greater_exalted": 0.0162,
    "perfect_exalted": 2.52, "chaos": 0.0694, "greater_chaos": 0.203,
    "perfect_chaos": 4.18, "mirror": 3440.0, "annulment": 0.529,
    "fracturing": 3.74, "vaal": 0.00978, "regal": 0.00248,
    "greater_regal": 0.00653, "perfect_regal": 0.064,
    "alchemy": 0.003, "chance": 0.032, "transmutation": 0.000813,
    "greater_transmutation": 0.000631, "perfect_transmutation": 0.0424,
    "augmentation": 0.000734, "greater_augmentation": 0.00119,
    "perfect_augmentation": 0.173, "lesser_jewellers": 0.000125,
    "greater_jewellers": 0.00531, "perfect_jewellers": 0.304,
    "gemcutters": 0.0118, "glassblowers": 0.00853,
    "armourers": 0.00604, "blacksmiths": 0.00472,
    "arcanists": 0.00557, "artificers": 0.00257,
    "wisdom": 0.0000522, "transmutation_shard": 0.00133,
    "regal_shard": 0.000379, "chance_shard": 0.00352,
    "artificers_shard": 0.0015,
}
DEFAULT_DIVINE_IN_CHAOS = 14.42
DEFAULT_DIVINE_IN_EXALTED = 376.9
POE_NINJA_LEAGUES_API = "https://poe.ninja/poe2/api/economy/leagues"
POE_NINJA_OVERVIEW_API = (
    "https://poe.ninja/poe2/api/economy/exchange/current/overview")
POE_NINJA_RATE_TYPES = ["Currency", "Fragments", "Abyss", "Essences",
                        "SoulCores", "Runes", "Ritual", "Expedition",
                        "Delirium", "Breach", "Verisium"]
ARCHETYPES = ["Genérico", "Vida / Armadura", "ES / Inoculação do Caos", "Evasão", "Corpo a corpo"]
SETTINGS_PATH = os.path.join(APP_DIR, "settings.json")
APP_VERSION = "1.39.0"
# Formula de pontuacao congelada: so muda com nova SCORING_VERSION
# e atualizacao dos testes dourados (docs/PONTUACAO.md).
SCORING_VERSION = "1.0"
GITHUB_REPO = "mestre-farm-poe2/mestre-farm-overlay"
GITHUB_RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"

# Layout C verde, aprovado por Rafael: 10 pedras grandes
# (melhor -> pior, esq. p/ dir., cima p/ baixo) e tablets embaixo,
# ordenadas com a pedra indicada. Paleta verde escura da foto aprovada.
# Referência visual do Rafael: painel lateral compacto preto, detalhes
# amarelos, chips coloridos, linhas limpas e abas embaixo.
THEMES = {
    "preto_amarelo": {"label": "Preto e amarelo", "bg": "#0b0d10", "panel": "#12151a",
        "panel2": "#171b21", "bar": "#0b0d10", "btn": "#1c2129", "btn_active": "#262d38",
        "tab_bg": "#0b0d10", "tab_active": "#f5b921", "border": "#2a3038",
        "accent": "#f5b921", "accent_light": "#ffd35c", "cream": "#f4f6f8",
        "muted": "#9aa3ad", "tip": "#0b0d10", "row_sel": "#1c2129",
        "score_fg": "#14100a", "ball": "#14181e"},
    "verde": {"label": "Verde (Layout C)", "bg": "#03130a", "panel": "#07220f",
        "panel2": "#0a2f18", "bar": "#06240f", "btn": "#0a2f18", "btn_active": "#14532d",
        "tab_bg": "#06240f", "tab_active": "#1e9e4f", "border": "#2e7d46",
        "accent": "#63e38b", "accent_light": "#a9f2bc", "cream": "#eaffef",
        "muted": "#8fc79c", "tip": "#02100a", "row_sel": "#0f3d20",
        "score_fg": "#06150c", "ball": "#0a2a16"},
}
DEFAULT_THEME = "preto_amarelo"
CHIP_COLORS = ["#f5b921", "#e5484d", "#30a46c", "#3e8ef7", "#8e6cc8",
               "#f76b15", "#12a594", "#e93d82", "#6e56cf", "#46a758",
               "#b7791f", "#7c3aed", "#dc2626"]
# Todos os tipos de farm visiveis como chips (sem esconder no "+").
OBJECTIVES_PT = ["Moedas (Divino/Caos/Exaltado)", "Tábuas para vender",
                 "XP / subir nível", "Sustentar pedras-guia",
                 "Itens raros para vender", "Únicos raros (Headhunter/Mageblood)",
                 "Altares do Ritual (tributo/presságios)", "Fenda", "Abismo",
                 "Delírio", "Expedição (Verísio/Remanescente)",
                 "Templo (Vaal)", "Supervisor / Chefes"]
OBJECTIVE_CHIPS = [("Moedas", OBJECTIVES[0]), ("Tábuas venda", OBJECTIVES[1]),
                   ("XP", OBJECTIVES[2]), ("Sustentar pedras", OBJECTIVES[3]),
                   ("Itens raros", OBJECTIVES[4]), ("Únicos", OBJECTIVES[5]),
                   ("Ritual", OBJECTIVES[6]), ("Fenda", OBJECTIVES[7]),
                   ("Abismo", OBJECTIVES[8]), ("Delírio", OBJECTIVES[9]),
                   ("Expedição", OBJECTIVES[10]), ("Templo", OBJECTIVES[11]),
                   ("Supervisor/Chefes", OBJECTIVES[12])]
LANGUAGES = ("pt", "en")
OBJECTIVES_EN = ["Currency (Divine/Chaos/Exalted)", "Tablets to sell",
                 "XP / leveling", "Sustain waystones", "Rare items to sell",
                 "Rare uniques (Headhunter/Mageblood)",
                 "Ritual altars (tribute/omens)", "Breach", "Abyss",
                 "Delirium", "Expedition (Verisium/Remnant)",
                 "Temple (Vaal)", "Overseer / Bosses"]
OBJECTIVE_CHIPS_EN = [("Currency", OBJECTIVES[0]), ("Sell tablets", OBJECTIVES[1]),
                      ("XP", OBJECTIVES[2]), ("Sustain stones", OBJECTIVES[3]),
                      ("Rare items", OBJECTIVES[4]), ("Uniques", OBJECTIVES[5]),
                      ("Ritual", OBJECTIVES[6]), ("Breach", OBJECTIVES[7]),
                      ("Abyss", OBJECTIVES[8]), ("Delirium", OBJECTIVES[9]),
                      ("Expedition", OBJECTIVES[10]), ("Temple", OBJECTIVES[11]),
                      ("Overseer/Bosses", OBJECTIVES[12])]

# Categorias v2 aprovadas por Rafael: 1) mecanica, 2) dentro dela o
# objetivo mais comum primeiro. O indice aponta para OBJECTIVES
# (pontuacao existente, sem mudar nota/cor da mesma pedra).
MECHANIC_CATEGORIES = [
    ("Geral", [("Moedas", 0), ("Itens raros", 4), ("Tábuas p/ vender", 1),
               ("XP", 2), ("Sustentar pedras", 3)]),
    ("Ritual", [("Itens raros", 6), ("Únicos raros", 5), ("Presságios/Tributo", 6),
                ("Moedas", 0), ("XP", 2), ("Tábuas p/ vender", 1)]),
    ("Fenda", [("Dádivas/Sangue da Colmeia", 7), ("Moedas", 0), ("Itens raros", 4), ("XP", 2)]),
    ("Abismo", [("Presságios", 8), ("Moedas", 0), ("Ossos/Profundezas", 8),
                ("Itens raros", 4), ("XP", 2)]),
    ("Delírio", [("Fragmentos/Simulacro", 9), ("Moedas", 0), ("Itens raros", 4), ("XP", 2)]),
    ("Expedição", [("Moedas", 0), ("Verísio/Remanescente", 10),
                   ("Diários/Runas", 10), ("XP", 2)]),
    ("Templo", [("Moedas", 0), ("Cristais/Infusores", 11), ("Itens raros", 4), ("XP", 2)]),
    ("Supervisor/Chefes", [("Saque do chefe", 12), ("Moedas", 0),
                         ("Sustentar pedras", 3), ("XP", 2)]),
]
MECHANICS = [name for name, _goals in MECHANIC_CATEGORIES]
MECHANIC_ALIASES = {"Overseer/Chefes": "Supervisor/Chefes", "Overseer": "Supervisor/Chefes"}
GOAL_ALIASES = {"Omens/Tributo": "Presságios/Tributo", "Omens": "Presságios",
                "Verisium/Remnant": "Verísio/Remanescente", "Logbooks/Runas": "Diários/Runas"}
MECHANIC_GOALS = dict(MECHANIC_CATEGORIES)
MECHANICS_EN = {"Geral": "General", "Ritual": "Ritual", "Fenda": "Breach",
                "Abismo": "Abyss", "Delírio": "Delirium", "Expedição": "Expedition",
                "Templo": "Temple", "Supervisor/Chefes": "Overseer/Bosses"}
GOALS_EN = {"Moedas": "Currency", "Itens raros": "Rare items",
            "Tábuas p/ vender": "Sell tablets", "XP": "XP",
            "Sustentar pedras": "Sustain stones", "Únicos raros": "Rare uniques",
            "Presságios/Tributo": "Omens/Tribute", "Presságios": "Omens",
            "Ossos/Profundezas": "Bones/Depths",
            "Fragmentos/Simulacro": "Fragments/Simulacrum",
            "Verísio/Remanescente": "Verisium/Remnant", "Diários/Runas": "Logbooks/Runes",
            "Cristais/Infusores": "Crystals/Infusers", "Saque do chefe": "Boss loot",
            "Dádivas/Sangue da Colmeia": "Wombgifts/Hiveblood"}


# Combinacao de tabuas mais comum por mecanica/objetivo (foto aprovada,
# versao compacta: parte de cima pequena como a de baixo da proposta).
# Imagens reais das tabuas do jogo (icones PrecursorTablet do PoE2),
# embutidas para a atualizacao viajar num arquivo so.
TABLET_IMAGES_B64 = {
    "ritual": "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",  # (36, 43)
    "irradiada": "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",  # (36, 43)
    "fenda": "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",  # (36, 39)
    "abismo": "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",  # (36, 41)
    "delirio": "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",  # (36, 41)
    "expedicao": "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",  # (36, 41)
    "templo": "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",  # (36, 39)
    "supervisor": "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",  # (36, 43)
    "freedom_of_faith": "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",  # unica Ritual
    "wraeclast_besieged": "iVBORw0KGgoAAAANSUhEUgAAACQAAAArCAYAAAAQVipNAAAOOklEQVR42qWYSYxlV3nHf+dO7w5vrqpX89Sju6u77W4PkW2EHZokYHBIYhwgyBIZlpGziSIFKWLBIlmwiJRFpCBFkRI5ESQBAQkEMGBj7KZx46a7q8eq6ppf1ZvqjXe+92RTjpp2Y7mds7mbe8/539/3nW8SvI8lpRRCCB3IAxNAAegCm/vPSFUV0lT+3/t3fv5ue4v71CKEEFJKWZqdnf2jY8eP/RrIY8ePHSvW6o3O2urK5c3Nrcu3b6+9CSwBDaArhLjzZ+4+V/4/BEmhKKqcmZn5xMc//pv/YWQ0ddAegAzYbfqc/cAZLt64SrM16Ojo13/4yg+uqUbmwm519xJwG6gDvqIIQCClvJOevF9BQlEUmaZp7tmPP/OPj505/Mnq5kZk2mXVj3wRBaGsN1t0uq6o7+6Jz3zmozz59Gm+9Lf/QuQp20tLN5cQxs/XV2//PIr868AasAdEQoi3yaHdp/Ng2/YTUxOjHxFJItfrHQ3hCjUIUDUh9ryIS4vLfOgDp+UHH52Vx+YKTE5WlMsXVyceefzJie3btz44O/9EkNHVam/Qv9zr9N+6tnjjzTAM30CIBlKi3hcdKe3fOPv0X1YqpUffvHRFRq6rzB+YZnNri8dOP4CiSBYePcUX//y3ReP1n4idxq74yrffoLPnpfNzM7LT3JXV5o4+OzZcHJ+aPqoI9amJqamPjU1NFzfX1s4LIbz3LAggk8l84OzZJ/9q4PatfqPL1PiUWFpZ4/MvvkDOiPFkyp9+7rd4+d9eQm1tsPDEGdY7gka1ITbXVkUYI2wzI3VNyFu3tuXq2paM08Q8eOrMY4maudTY3ris3sfNypw69fBfRKn3ZOwHqZoYysUbl/iTF54nKxK+9OV/JwHcaz/F7NRRs2Wu7CY8dmqBE6fP8NWvf4/ycJGx4ZLYrO6KRqcvRkcrot/txZWF02qSxP7m9cVvKffhQQ+NjuSfFWlMIlTRDzw+89yz+G6Hr3z9+wSaTW2rzmy5jCZNOtKk1dxhSuxwc3UFNBuvXWe3Vqc9iCiVS3h+gJbLK+bwCCrJUaCkvEc6+sKpE58qlTNj6aCXvvnmoiiOZjFESH13k616nY8cHyYTuzQ7fVQHDLdNPrG5vNWhH8X4Xp8PPnkGz48xTQdF0QjihOHpaWS2gJHL54DceyW0cOTg/HNr21UCPcPQZIWF4wdZvnGR0GshkpTjWsCvn5mj02uxXa2TajmuVQeUHAPL1jh5qMjnP/chTp8+jlBj3CCgmLUoj80RN3qsLN50Affdrr2QUiKEUA8enH+u2W7PnDwylY6MVJQLV25x++YSJcPh6PQUwoX1Tgsv9QmClKHyBKs1n07iofIAr7/+FkcmhrjyxhvEgcTthxiWjhtKYqsgjThg+8bVnwG1dyWkKIoEjpTypU9NFjTOTA3zzy99ndbmJpHfpy8VfFdi9zuguKS+T87UaaYZmvkKmqFx4eoa3Wqfk3NjXFmuY9t5ND1H4PlYlUk5PDGpri9dTkO3/QOhKLHyLgkUKaVy7NjJZ0fGi4ePTw/J5eV1pTQ+TxpA0dDBVKjVaizvunQijVo/YnziCMWhYV4/f4GKMPjpWsCUFdCr1/E7Ib1Ew8hrKLrO+OF5KUjprK8uAecFAuXdAiEwky1Ynz10oELDjaTMmLhdj9mxEn3XZWPLY60RomUy4Ieoqk5te4/G1WWmHYsoTnnt9Z/zxMI8F27XaMWCQRijhjFmNoNdqtBt7rJ+/dqrT/HURpom9xa0T4exsYlnDKIT+IG8+IsryuRUiW67wfR4icsbLUbiiBNDGWQcoKYK0SBgo+3TNByK2Sxf/sZP+MOPPcJWc5dysUQvO011dZWxfJ7RsWlpjE8ruys3Y6/b+u6PlR/HgLiXIKGqqgQmjx1/4AXPSxTfV2S17dNqpzx8coqd3RquH5P2G/zsF5fJGAFVP8Yy8pQKNjgWugj5wouf5tZuixubNeaOPMS5210UNcQsFPG0vHRrNdYWF28C5/dz670JpWlKpVJ5RibJY41GQ7p7O8p4ucgrr15kYcThrVtbmJZNNptDs7OQunR7LsMjk+x1Bly9VcU1DP7hpW8xaLR44MBhzm20aK5fRLcl1nCBqQcfIq03aS4v/QjYlDK9pyAhhJBAZW5u7g+yOUfpdPsyDkIySsxas8Pi4i4nDsyAlGQdhzTcI1azTI3McHG9zrlahwMnT9Dvhvze0w/j5Ib45vk1fnruNQq5LFmnxM8uXJT9Vldp7WxFvt/7vlCUZD9fSu1e/uM4zoeFqj555dpViaKKfLnCteUNwlhh3RdU3BTcASKxGBsZpR0YfO3iGvlSmbGZGXpry0zldL78tR8Sm1kK+SJj5TLZjEO3usPkoQel26qK2uqVq8D5Xwo196BTXlg48UKz0dCjIJbZnCN6vR5CaCAhjCO2WnsMfJdWa8BuXfJfr90kOzJKrpjjxpUrlAyFnyw2KI/Oc3B6CscyUBQFw4CtxoC5h86QhrB65dIrwI5M03sKQkpJuVx+StWUp3u9jtQ1RbjugHa7jRCSJE0YDAb4foSt6jSDgFdXtyjPTWGoGtvbW0xNjjMwcoRWkVgkhCnYjoNt29zerDF66JCs913FazX7gR98505z3SnobTq5YrH42b29llkqFqVpZkSv7yIAy7bwvJiElDCMKFsm1UgSGhl6gw5xGJIvlggHLQKjgqoEFAsmjmMQBDGtVpvC8DBmpZKWi3l2N5cu3W2uuwhJgAenpic+XCzZNJoN0Wo1MB2brWafI9PTxImkHyTESUo7MtjqCSxVhRS6gx61ZouxrIOdH0YKBVvRqO00CZOYKIrouwFOZVL49Sq1levngNad5npb0H6JgTk5PvM7S0vrhZWldVkuFEUum6eUK7GyuYOQHr979nEKdgbNcdiLPGwdUhQMwyAFzNhjbHaWfjSgP+ix3epSHBoijlKcfBFdFTKTKSgrl64GUeC9vJ8NxJ2tkHZHr/RosVT4nG3rSEqsrW1h6Cq2ZZFzDJa2Wgy6GxQdgz3XxYtCmu0Bqmph2lnCMOLRkQKF+Uf5wX9/G11KQlVDCgXHtsjmcyTZYUmvJeprK9eBy/fqGLW3y9NHHnnks4WsM7S8spz6QaDYjo1MU2qtNqWMQGoaq+0+dtbBHQzI2haf/sRHqe02uLm6QWGswNGHznL+4jJJc50wSHDKJQa9LjPzh9lqtnCMhM7ONlnHDoD4nhUGgKZpjwjBc9duXEcIIYaHR0jihChOIIg4Pj1Jt+sjFYU4CkEq6JrFzau3GC6anF6YJzsyy1sbNa5f+C6xopGmCYN+F0VTWF1ZBlVDEVLkKmNMHjh8XFUzx5HvZKRJKa3x8dE/btSbw6qipIZuKJ7nI6XAMgwWFibRTdAMQSnn0Om7RBJi3eD82i7bzRboKterA0oFm6GSTRTGGOUheoGLrhlEgUd5eIiR6VlhlQpy+ReXspqRPRp4zZfv9iEFmLfM7FnXDWSKwl63je91GHJ0jo7nCTWH165t4/U7FCyDMIg5ODHKyck8pkiw8kXW6z2KtoJt6vhhTBhFxEmMIsEbuCQCiuUyI5VxqmtVoQqSyNtrIt7ZOGuAtrPTQNUQCB0jY3CgUkCXMSutmGqzi5UI8iPz7FbXmR/JoYcurUaAjDy0wiSVioqedukGEaSSUrlM6IXkcjmcXBazVEbTdaRMpaEKIVXRSklvCqEg5S/bTQNW4iS8EATxTK8XpZVKWV3e2cMdhFg6ZImZPXqCje0m0aDHiQMP8MbiKpWiSc62cOwiXb1D7A7QVHDyDp7rYmgGuWyWnZ0astNjWNFItIwsFB0RFnOrwLYQ4h2zGQXoR5H/VSdfRCiGsr1dSzudPqZukiagaibrm6sM+nXK+SLOxAnCVKNW71IeGcVIXEzdRioajmUThxG2ZVEql6nXGyhCkMvmUITKxu1lOX/4MJ3q5irQupdTq/v1z3aSJiPF0tgZU7dEv9tKe25feH5Ad+DS77sYQnL04BEWV6uknkfP84gVyXTeoDw2y7WlRVQg8AMcy6bd7tBptymWS+TLZQZxwuj8IRHU67zyzf/8eyE4l6apuHs+9HYr7SdxfMHtdwLTzh+38iVHEalMhZC6ppEkidANnb3egJ2tVRApZkZlr9VmMBgwOzWMH0kajRqWaaKqKn4QEEcxhmni+gFuFKdHTzys/Oir//rWoNv6IogOSHFPQvurC7zue70bSRIeMs3ChJExhaJoIkmT1Pc9EcUhghQ/CFEEmIbBXn/A5vYWtppi2ll0I4Nl2+zu1oiTlHx5CJkkjE7PyY1r18Ta9Yt/IxTlu1K+k87dgtiPnjeTOH7F93rbMo2KEm3IyeZ1M6ODSFPNMEAidEMjY2aQqQShstcdoGoalmUC0Ot2yBSHsIoFIs9PTMNWL73x4/+xrMxfR1HU+1XDMvUeY5d0fzZ4LkmSl+PIf0umsaNnnAPl8piikBFJItMwiKWqCmEYGpqmY1omIOj3e2xXdxCKIEEBM5s6Tlm9dfnNG1Ho/VmcJNfvDobvJuhOYQnQAi7Fcfyq7/WX3UGYUVVlImNkdU0xhExDqemqDPwA27GE53n0+gOkTJFAkiJzw6PK+s0bS8Fg78Xnn3/+tauLi5L3ucSdWL/wBRRgEvi0qmr/5Fj5taHSlBwbnZWV4VE5NzubVCqjiWU6iabqqaaIuDQxHU8vnO4Bz+8PN8V7moy9R3Fyv7RESpkHjoF4Rjft37et7ANOroyuQrfbRtM0ojhGM/NEg/b3Ou3dTwpBV8pfbar3Pae+a8MMcBR4HDil6tYpQzcnFRU9joN+6PsrUqZ/B3znfg54v+bkLmo2MA6M7gvtA9tADYje68b/C00HOIF4TJ+nAAAAAElFTkSuQmCC",  # unica Fenda
}
TABLET_NAMES = {"ritual": ("Ritual", "Ritual"), "irradiada": ("Irradiada", "Irradiated"),
 "fenda": ("Fenda", "Breach"), "abismo": ("Abismo", "Abyss"),
 "delirio": ("Delírio", "Delirium"), "expedicao": ("Expedição", "Expedition"),
 "templo": ("Templo", "Temple"), "supervisor": ("Supervisor", "Overseer"),
 "freedom_of_faith": ("Liberdade da Fé", "Freedom of Faith"),
 "wraeclast_besieged": ("Wraeclast Sitiada", "Wraeclast Besieged")}
# (tipo, detalhe PT, detalhe EN) x3
COMMON_TABLET_COMBOS = {
 ("Geral", "Moedas"): [("irradiada","mod. adicional","extra mod"),("irradiada","monstros raros","rare monsters"),("irradiada","efetividade/raridade","effectiveness/rarity")],
 ("Geral", "Itens raros"): [("irradiada","mod. adicional","extra mod"),("irradiada","monstros raros","rare monsters"),("irradiada","raridade","rarity")],
 ("Ritual", "Itens raros"): [("freedom_of_faith","única · rerrolagens x2","unique · rerolls x2"),("ritual","presságios","omens"),("ritual","tributo/rerrolagem barata","tribute/cheap reroll")],
 ("Ritual", "Únicos raros"): [("freedom_of_faith","única · rerrolagens x2","unique · rerolls x2"),("ritual","rerrolagens","rerolls"),("ritual","rerrolagens/custo menor","rerolls/lower cost")],
 ("Ritual", "Presságios/Tributo"): [("freedom_of_faith","única · rerrolagens x2","unique · rerolls x2"),("ritual","presságios","omens"),("ritual","tributo/rerrolagem barata","tribute/cheap reroll")],
 ("Fenda", "Dádivas/Sangue da Colmeia"): [("wraeclast_besieged","única · raros/ondas","unique · rares/waves"),("fenda","raros ao estabilizar","rares on stabilise"),("fenda","raros ao estabilizar","rares on stabilise")],
 ("Abismo", "Presságios"): [("abismo","profundezas","depths"),("abismo","profundezas","depths"),("abismo","profundezas","depths")],
 ("Abismo", "Ossos/Profundezas"): [("abismo","profundezas","depths"),("abismo","profundezas","depths"),("abismo","raros adicionais","extra rares")],
 ("Delírio", "Fragmentos/Simulacro"): [("delirio","fragmentos","fragments"),("delirio","espelhos","mirrors"),("delirio","tamanho de grupo","pack size")],
 ("Expedição", "Moedas"): [("irradiada","mod. adicional","extra mod"),("irradiada","mod. adicional","extra mod"),("irradiada","mod. adicional","extra mod")],
 ("Expedição", "Verísio/Remanescente"): [("irradiada","mod. adicional","extra mod"),("irradiada","mod. adicional","extra mod"),("irradiada","mod. adicional","extra mod")],
 ("Expedição", "Diários/Runas"): [("irradiada","mod. adicional","extra mod"),("irradiada","mod. adicional","extra mod"),("irradiada","mod. adicional","extra mod")],
 ("Templo", "Moedas"): [("templo","cristal adicional","extra crystal"),("templo","cristal adicional","extra crystal"),("templo","cristal adicional","extra crystal")],
 ("Templo", "Cristais/Infusores"): [("templo","cristal adicional","extra crystal"),("templo","cristal adicional","extra crystal"),("templo","cristal adicional","extra crystal")],
 ("Supervisor/Chefes", "Saque do chefe"): [("irradiada","efetividade","effectiveness"),("irradiada","monstros raros","rare monsters"),("supervisor","qtd. do chefe","boss quantity")],
}
_MECHANIC_TABLET = {"Ritual":"ritual","Fenda":"fenda","Abismo":"abismo","Delírio":"delirio",
 "Expedição":"expedicao","Templo":"templo","Supervisor/Chefes":"supervisor"}
def common_tablet_combo(mechanic, goal, map_type=None):
    """3 tabuas da combinacao mais comum da mecanica/objetivo."""
    combo = MAP_TYPE_COMBOS.get((mechanic, map_type)) or COMMON_TABLET_COMBOS.get((mechanic, goal))
    if combo:
        return list(combo)
    main = _MECHANIC_TABLET.get(mechanic)
    if goal == "Tábuas p/ vender":
        return [("irradiada","qtd. pedras + efetividade","waystone qty + effectiveness")]*3
    if goal == "Sustentar pedras":
        return [("irradiada","qtd. de pedras","waystone qty"),("irradiada","efetividade","effectiveness"),("irradiada","monstros raros","rare monsters")]
    if goal == "XP":
        return [(main or "irradiada","experiência","experience"),("irradiada","experiência","experience"),("delirio","experiência","experience")]
    if main:
        return [(main,"monstros raros","rare monsters"),(main,"raridade","rarity"),("irradiada","monstros raros","rare monsters")]
    return [("irradiada","monstros raros","rare monsters"),("fenda","densidade","density"),("abismo","monstros raros","rare monsters")]


# Tipo de mapa por mecanica (aprovado por Rafael): cada mecanica no seu
# lugar -- escolher Expedicao mostra so tipos de Expedicao, Abismo so
# Abismo, etc. Mapa normal ou mapa especifico mais comum da comunidade
# (consenso fontes atuais dez/2026: Exiles Base, ConquestCapped, D2
# Hustlers, WGE). Abaixo aparecem so tabuas/pedra daquele tipo.
MECHANIC_MAP_TYPES = {
 "Geral": ["Mapa normal", "Cidade (4 tábuas)"],
 "Ritual": ["Mapa normal", "Cidade / Cabeça do Rei"],
 "Fenda": ["Mapa normal", "Colônia da Colmeia"],
 "Abismo": ["Mapa normal", "Cidade / Área purificada"],
 "Delírio": ["Mapa normal", "Grande Espelho / Simulacro"],
 "Expedição": ["Mapa normal", "Grande Expedição"],
 "Templo": ["Mapa normal", "Cidade Vaal"],
 "Supervisor/Chefes": ["Mapa normal", "Cidadela / Pináculo"],
}
MAP_TYPES_EN = {"Mapa normal": "Normal map", "Cidade (4 tábuas)": "City (4 tablets)",
 "Cidade / Cabeça do Rei": "City / King head", "Colônia da Colmeia": "Hive Colony",
 "Cidade / Área purificada": "City / Purified area",
 "Grande Espelho / Simulacro": "Grand Mirror / Simulacrum",
 "Grande Expedição": "Grand Expedition", "Cidade Vaal": "Vaal City",
 "Cidadela / Pináculo": "Citadel / Pinnacle"}
def mechanic_map_types(mechanic):
    return list(MECHANIC_MAP_TYPES.get(mechanic, MECHANIC_MAP_TYPES["Geral"]))
def _is_specific_map(map_type):
    return bool(map_type) and map_type != "Mapa normal"
# Combinacao do mapa especifico (quando difere da do objetivo) e do
# mapa normal de Expedicao (tabua de Expedicao, nao Irradiada: as 3
# Irradiadas sao da Grande Expedicao).
MAP_TYPE_COMBOS = {
 ("Expedição", "Mapa normal"): [("expedicao","remanescente/verísio","remnant/verisium"),("expedicao","diários/runas","logbooks/runes"),("irradiada","monstros raros","rare monsters")],
 ("Geral", "Cidade (4 tábuas)"): [("irradiada","mod. adicional","extra mod"),("irradiada","monstros raros","rare monsters"),("irradiada","efetividade/raridade","effectiveness/rarity")],
 ("Delírio", "Grande Espelho / Simulacro"): [("delirio","fragmentos","fragments"),("delirio","espelhos","mirrors"),("delirio","tamanho de grupo","pack size")],
 ("Supervisor/Chefes", "Cidadela / Pináculo"): [("irradiada","efetividade","effectiveness"),("irradiada","monstros raros","rare monsters"),("supervisor","qtd. do chefe","boss quantity")],
}
MAP_TYPE_STONE = {
 ("Geral", "Cidade (4 tábuas)"): "Cidade aberta e densa (montanha/oceano): pedra 15, 6 mods, tamanho de grupo e raridade; cabe a 4ª tábua",
 ("Ritual", "Cidade / Cabeça do Rei"): "Guarde Freedom of Faith para mapa com Cabeça do Rei; pedra 15 com tamanho de grupo e monstros raros",
 ("Fenda", "Colônia da Colmeia"): "Mapa aberto para a Fenda estabilizar: pedra 15, tamanho de grupo e raridade dos monstros",
 ("Abismo", "Cidade / Área purificada"): "Pedra 15 de 8 mods: efetividade, raridade dos monstros e quantidade (presságios/orbes)",
 ("Delírio", "Grande Espelho / Simulacro"): "Pedra 15: tamanho de grupo alto e clear rápido sem parar; chefe no fim do espelho",
 ("Expedição", "Mapa normal"): "Pedra 15 sobrevivível: efetividade e raridade dos monstros para remanescentes e diários",
 ("Expedição", "Grande Expedição"): "Pedra 15, 8 mods: efetividade e raridade dos monstros; evitar tamanho de grupo",
 ("Templo", "Cidade Vaal"): "Sinalizadores Vaal: pedra rápida e sobrevivível, cristais rápido; não precisa raridade máxima",
 ("Supervisor/Chefes", "Cidadela / Pináculo"): "Chefe poderoso: pedra 15 que você termina e mata o chefe sem morrer; Supervisor só no 3º slot",
}

COMMON_STONE_OVERRIDES = {
 ("Geral","Moedas"): "Pedra 15, 6 mods: tamanho de grupo, raridade dos monstros, efetividade e raridade de itens",
 ("Ritual","Itens raros"): "Pedra 15: tamanho de grupo e monstros raros para encher o altar",
 ("Ritual","Únicos raros"): "Pedra 15: tamanho de grupo e monstros raros; sem presságios ocupando favores",
 ("Fenda","Dádivas/Sangue da Colmeia"): "Pedra 15 em mapa aberto: tamanho de grupo e raridade dos monstros",
 ("Abismo","Presságios"): "Pedra 15: efetividade, raridade dos monstros e quantidade",
 ("Abismo","Ossos/Profundezas"): "Pedra 15: efetividade, raridade dos monstros e quantidade",
 ("Delírio","Fragmentos/Simulacro"): "Pedra 15: tamanho de grupo alto e clear rápido sem parar",
 ("Expedição","Moedas"): "Pedra 15, 8 mods: efetividade e raridade dos monstros; evitar tamanho de grupo",
 ("Expedição","Verísio/Remanescente"): "Pedra 15, 8 mods: efetividade e raridade dos monstros; evitar tamanho de grupo",
 ("Expedição","Diários/Runas"): "Pedra 15, 8 mods: efetividade e raridade dos monstros; evitar tamanho de grupo",
 ("Templo","Moedas"): "Pedra rápida e sobrevivível; não precisa ser a mais forte em raridade",
 ("Templo","Cristais/Infusores"): "Pedra rápida e sobrevivível; não precisa ser a mais forte em raridade",
 ("Supervisor/Chefes","Saque do chefe"): "Pedra 15: efetividade alta que você termina e mata o chefe sem morrer",
}
def common_stone_text(mechanic, goal, language="pt", map_type=None):
    """Pedra mais comum da mecanica/objetivo, com caracteristicas.

    Reaproveita a pedra ideal meta do objetivo correspondente, para a
    faixa 3) mostrar, ao clicar na mecanica, a combinacao de tabuas e
    a pedra mais comum daquele farm.
    """
    obj_idx = dict(mechanic_goals(mechanic)).get(goal, 0)
    stone = MAP_TYPE_STONE.get((mechanic, map_type)) or COMMON_STONE_OVERRIDES.get((mechanic, goal)) or BEST_FARM_COMBOS[OBJECTIVES[obj_idx]]["stone"]
    label = "Most common stone" if language == "en" else "Pedra mais comum"
    return f"◆ {label}: {stone}"

def mechanic_goals(mechanic):
    return list(MECHANIC_GOALS.get(mechanic, MECHANIC_GOALS["Geral"]))

def farm_label(mechanic, goal):
    return f"{mechanic} · {goal}"


def objective_text(objective, language="pt"):
    if objective in OBJECTIVES:
        return (OBJECTIVES_EN if language == "en" else OBJECTIVES_PT)[OBJECTIVES.index(objective)]
    return objective

_EN_EXACT = {
 "🎯 Uma": "🎯 One", "◆ Pedras": "◆ Stones", "▦ Tábuas": "▦ Tablets", "🧩 Combinação": "🧩 Combination", "🧩 Combo": "🧩 Combo",
 "🔍 Detalhe": "🔍 Detail", "🏆 Melhores": "🏆 Best", "💰 Farm": "💰 Farm",
 "Calculadora de farm no mapa": "Map farm calculator",
 "Melhores combinações de farm": "Best farm combinations", "⚙ Opções": "⚙ Options", "⬆ Atualizar": "⬆ Update",
 "TIPO DE FARM / OBJETIVO": "FARM TYPE / OBJECTIVE", "1) MECÂNICA": "1) MECHANIC", "2) O QUE FARMAR": "2) WHAT TO FARM", "3) TIPO DE MAPA": "3) MAP TYPE", "4) COMBINAÇÃO MAIS COMUM": "4) MOST COMMON COMBINATION", "MODO": "MODE",
 "🎯 Uma por uma": "🎯 One by one", "● 10 pedras": "● 10 stones",
 "Copie as pedras que você tem na sua bag": "Copy the waystones in your bag",
 "Copie as tábuas que você tem na sua bag": "Copy the tablets in your bag",
 "Ctrl+C numa pedra: ela entra já ordenada.": "Ctrl+C a waystone: it is added already ranked.",
 "aguardando": "waiting", "— aguardando Ctrl+C —": "— waiting for Ctrl+C —",
 "Copie uma pedra ou tábua com Ctrl+C": "Copy a waystone or tablet with Ctrl+C",
 "Copie a próxima pedra ou tábua com Ctrl+C.": "Copy the next waystone or tablet with Ctrl+C.",
 "🧩 Gerar melhor combinação": "🧩 Generate best combination",
 "Perfil de risco:": "Risk profile:", "Tipo de personagem:": "Character type:",
 "Idioma / Language:": "Language / Idioma:",
 "Pausar captura automática (Ctrl+C)": "Pause automatic capture (Ctrl+C)",
 "↻  Verificar atualizações": "↻  Check for updates",
 "✕  Sair do aplicativo": "✕  Exit app", "↻  Limpar": "↻  Clear",
 "RODAR": "RUN", "RODAR COM CUIDADO": "RUN WITH CARE",
 "FRACA — GUARDAR/RERROLAR": "WEAK — KEEP/REROLL",
 "NÃO RODAR — VENDER/RERROLAR": "DON'T RUN — SELL/REROLL",
 "NÃO RODAR / MUITO PERIGOSA": "DON'T RUN / VERY DANGEROUS",
 "Uma por uma: copie e veja a nota": "One by one: copy and see the score",
 "Melhores tábuas para a pedra desejada": "Best tablets for the desired waystone",
 "Opções do Mestre Farm": "Mestre Farm options",
 "Detalhe da pedra/tábua selecionada": "Selected waystone/tablet detail",
 "Perfil e tipo de personagem ajustam o peso do perigo no ranking.":
 "Risk profile and character type adjust how much danger weighs in the ranking.",
}
_EN_PARTS = [
 ("⚠ PEDRA FRACA — NÃO É UMA BOA COMBINAÇÃO", "⚠ WEAK WAYSTONE — NOT A GOOD COMBINATION"),
 ("★ MELHOR COMBINAÇÃO", "★ BEST COMBINATION"),
 ("Troque ou rerrole a pedra antes de gastar tablet boa nela: tablet forte não salva pedra fraca.",
  "Replace or reroll the waystone before spending a good tablet on it: a strong tablet cannot save a weak waystone."),
 ("O que falta nela:", "What it is missing:"),
 ("Copie outra pedra com Ctrl+C (nota 50+) e gere de novo.",
  "Copy another waystone with Ctrl+C (score 50+) and generate again."),
 ("Melhores tablets para essa pedra:", "Best tablets for this waystone:"),
 ("Tablets copiadas (guarde para uma pedra melhor):", "Copied tablets (save them for a better waystone):"),
 ("Tablets: nenhuma copiada ainda — copie com Ctrl+C para completar a combinação.",
  "Tablets: none copied yet — copy with Ctrl+C to complete the combination."),
 ("Meta da comunidade para esse objetivo:", "Community meta for this objective:"),
 ("Pedra desejada:", "Desired waystone:"), ("abaixo de 50; abre", "below 50; opens"),
 ("tablet(s))", "tablet(s))"), ("nota", "score"), ("Para:", "For:"),
 ("Obs.:", "Notes:"), ("Acima de 50: taxas/chances melhores para esse objetivo",
  "Above 50: better rates/chances for this objective"),
 ("Abaixo de 50: taxas/chances piores para esse objetivo",
  "Below 50: worse rates/chances for this objective"),
 ("✅ BOA", "✅ GOOD"), ("❌ RUIM", "❌ BAD"),
 ("excelente", "excellent"), ("muito boa", "very good"), ("boa para o objetivo", "good for the objective"),
 ("fraca para o objetivo", "weak for the objective"), ("ruim para o objetivo", "bad for the objective"),
 ("para o objetivo", "for the objective"), ("Por que é boa:", "Why it is good:"),
 ("Por que é ruim:", "Why it is bad:"), ("Cuidado:", "Careful:"),
 ("Acima de 50, as taxas/chances são melhores.", "Above 50, rates/chances are better."),
 ("Abaixo de 50, as taxas/chances são piores.", "Below 50, rates/chances are worse."),
 ("10 PEDRAS — melhor → pior (esq. p/ dir., cima p/ baixo)",
  "10 WAYSTONES — best → worst (left to right, top to bottom)"),
 ("TÁBUAS — melhores primeiro, com a pedra indicada",
  "TABLETS — best first, with the suggested waystone"),
 ("pedras", "stones"), ("pedra", "waystone"), ("Pedra-guia nível", "Waystone tier"),
 ("Pedra-Guia (Nível", "Waystone (Tier"), ("Atributos:", "Attributes:"),
 ("combinação", "combination"), ("vai na", "goes on"), ("ª pedra", " waystone"),
 ("sobra: sem slot nas pedras copiadas — guardar/vender",
  "leftover: no slot on copied waystones — keep/sell"),
 ("copie pedras para eu indicar onde ela combina",
  "copy waystones so I can suggest where it fits"),
 ("raridade de itens", "item rarity"), ("tamanho de grupo", "pack size"),
 ("raridade dos monstros", "monster rarity"),
 ("efetividade dos monstros", "monster effectiveness"),
 ("chance de pedra-guia", "waystone drop chance"), ("mire", "aim for"),
 ("só", "only"), ("abre", "opens"),
 ("Troque ou rerrole a pedra antes de gastar tábua boa nela: tábua forte não salva pedra fraca.", "Replace or reroll the waystone before spending a good tablet on it: a strong tablet cannot save a weak waystone."),
 ("Tábuas", "Tablets"), ("Tábua", "Tablet"), ("tábuas", "tablets"), ("tábua", "tablet"),
 ("Liberdade da Fé", "Freedom of Faith"), ("Wraeclast Sitiada", "Wraeclast Besieged"),
 ("Céu Limpo", "Clear Skies"), ("Grande Expedição", "Grand Expedition"),
 ("Chama Expurgadora", "Scouring Flame"), ("Suspiro + Fogo + Proteção", "Gasp + Fire + Ward"),
 ("Dádivas", "Wombgifts"), ("Sangue da Colmeia", "Hiveblood"),
 ("Remanescente de Verísio", "Verisium Remnant"), ("Remanescente", "Remnant"),
 ("Verísio", "Verisium"), ("Supervisor", "Overseer"), ("presságios", "omens"),
 ("Expedição", "Expedition"), ("Delírio", "Delirium"), ("Fenda", "Breach"), ("Abismo", "Abyss"),
]
def tr(text, language="pt"):
    """Traduz textos da interface; PT mantem acentuacao via pt()."""
    if language == "en" and str(text) in _EN_EXACT:
        return _EN_EXACT[str(text)]
    out = pt(str(text))
    if language != "en":
        for objective, portugues in zip(OBJECTIVES, OBJECTIVES_PT):
            out = out.replace(objective, portugues)
        return out
    if out in _EN_EXACT:
        return _EN_EXACT[out]
    for objective, english in zip(OBJECTIVES, OBJECTIVES_EN):
        out = out.replace(objective, english)
    for a, b in sorted(_EN_PARTS, key=lambda x: -len(x[0])):
        out = out.replace(a, b)
    return out

LAYOUT = "C"  # grade de pedras + tablets embaixo, aprovado por Rafael



def norm(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.lower()


def clamp(v, lo=0, hi=100):
    return max(lo, min(hi, v))


def first_number(patterns, text):
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            try:
                return float(m.group(1).replace(",", "."))
            except Exception:
                pass
    return None


def prop_value(text_n, names):
    """Le linhas tipo 'Item Rarity: +37%' / 'Raridade de Itens: +37%'."""
    for name in names:
        m = re.search(re.escape(name) + r"\s*:\s*\+?(-?\d+(?:[.,]\d+)?)\s*%", text_n)
        if m:
            return float(m.group(1).replace(",", "."))
    return 0.0


def count_mod_lines(raw):
    parts = re.split(r"-{4,}", raw)
    # Em texto copiado, os mods ficam depois das propriedades/nivel do item.
    candidates = []
    for part in parts[1:]:
        for line in part.strip().splitlines():
            s = line.strip()
            sn = norm(s)
            if not s:
                continue
            if any(x in sn for x in [
                "item level", "nivel do item", "can be used", "pode ser usado",
                "corrupted", "corrompido", "uses remaining", "usos restantes", "utilizacoes", "restam ",
                "adds ", "adiciona ", "map device", "dispositivo de mapa",
                "rarity:", "raridade:", "item class", "classe do item",
                "monster level", "nivel dos monstros", "revives available",
                "revives disponiveis", "item rarity:", "pack size:",
                "monster rarity:", "monster effectiveness:", "waystone drop chance:",
                "raridade de itens:", "tamanho do grupo:", "raridade dos monstros:",
                "efetividade dos monstros:", "chance de pedra-guia:",
            ]):
                continue
            candidates.append(s)
    # Remove nome/base repetidos no inicio quando nao ha separadores suficientes.
    return candidates


DANGER_PATTERNS = [
    (r"maximum resistance|resistencia maxima|resistencias maximas", 18, "baixa sua resistencia maxima (perigoso)"),
    (r"penetrate.*resistance|penetra.*resistencia", 15, "monstros penetram resistencia (perigoso)"),
    (r"elemental weakness|fraqueza elemental", 14, "maldição Fraqueza Elemental (perigoso)"),
    (r"critical|critico|critica", 10, "critico dos monstros aumentado"),
    (r"extra .*damage|dano extra|additional .*damage", 6, "dano extra dos monstros"),
    (r"monsters deal .*more damage|more monster damage|monstros causam .*mais dano|dano dos monstros aumentado", 9, "monstros causam mais dano"),
    (r"attack, cast and movement speed|velocidade de ataque.*conjuracao.*movimento|monsters are faster|monstros.*mais rapidos", 11, "monstros mais rapidos"),
    (r"shocked ground|chao chocado|solo chocado", 8, "chao chocado aumenta dano recebido"),
    (r"temporal chains|correntes temporais", 8, "Correntes Temporais deixa voce lento"),
    (r"less recovery|menos recuperacao|reduced recovery|recuperacao reduzida", 8, "recuperacao de vida/ES reduzida"),
    (r"cannot regenerate|nao pode regenerar|no regeneration", 12, "sem regeneracao"),
    (r"less cooldown|menos recuperacao de recarga|cooldown recovery", 3, "recarga das habilidades mais lenta"),
    (r"monster life|vida dos monstros|more life|mais vida", 3, "monstros com mais vida (mapa mais lento)"),
    (r"chaos damage|dano de caos", 6, "dano de caos no mapa: confira sua resistencia a caos"),
]

TABLET_TYPES = [
    ("irradiated", "Irradiada", ["irradiated", "irradiada", "irradiado"]),
    ("breach", "Fenda (Breach)", ["breach", "fenda"]),
    ("abyss", "Abissal (Abyss)", ["abyss", "abissal", "abismo"]),
    ("delirium", "Delírio", ["delirium", "delirio"]),
    ("ritual", "Ritual", ["ritual", "ritualisticos", "altares"]),
    ("expedition", "Expedição", ["expedition", "expedicao"]),
    ("overseer", "Supervisor (Overseer)", ["overseer", "supervisor"]),
    ("temple", "Templo", ["temple", "templo"]),
]

GOOD_TABLET_PATTERNS = [
    (r"additional random modifier|modificador aleatorio adicional|modificadores aleatorios adicionais", 22, "modificador aleatorio adicional (top)"),
    (r"effectiveness|efetividade", 16, "efetividade dos monstros"),
    (r"rare monsters|monstros raros", 15, "mais monstros raros"),
    (r"monster rarity|raridade dos monstros", 13, "raridade dos monstros"),
    (r"rarity of items|item rarity|raridade de itens|raridade dos itens", 13, "raridade de itens"),
    (r"pack size|tamanho do grupo|tamanho de grupo", 10, "tamanho de grupo/densidade"),
    (r"magic monsters|monstros magicos", 9, "mais monstros magicos"),
    (r"rogue exile|exilado renegado", 10, "Exilado Renegado adicional"),
    (r"waystones found|pedras-guia encontradas|quantidade de pedras", 8, "mais pedras-guia"),
    (r"hiveblood|wombgift|sangue da colmeia|dadiva", 10, "recompensa de Fenda aumentada"),
    (r"deferred favours|deferred favors|favores adiados|favor adiado", 14, "favores adiados aumentados (guardar item raro no Ritual)"),
    (r"reduced tribute cost|tribute cost.*reduced|reducao do custo de tributo|custo de tributo reduzido|custo do tributo reduzido|tributo.*custo reduzido", 12, "custo de tributo reduzido (comprar/adiar mais barato)"),
    (r"tribute|tributo", 10, "mais tributo no Ritual"),
    (r"omens|pressagios", 10, "mais chance de omens"),
    (r"reroll.*favour|rerrolar.*favor|additional reroll|rerrolagens adicionais", 14, "mais rerrolagens no Ritual"),
    (r"reduced.*reroll|rerrolar.*custo reduzido|defer|adiar.*favor", 10, "rerrolar/adiar mais barato no Ritual"),
    (r"freedom of faith|liberdade da fe", 18, "Freedom of Faith: dobra rerrolagens do Ritual"),
    (r"additional.*altar|altar adicional|altares adicionais|adiciona .*altares|altares ritualisticos|altares do ritual", 12, "altar adicional"),
    (r"simulacrum|fragmentos do simulacro", 10, "fragmentos de Delirio aumentados"),
    (r"verisium", 8, "Verisium aumentado"),
    (r"verisium remnant|remnant.*verisium|remanescente.*verisium|additional.*remnant|remnant adicional", 16, "Remnant de Verisium adicional"),
    (r"expedition.*monster|monstros da expedicao|monsters.*expedition", 10, "monstros da Expedicao recompensam mais"),
    (r"vaal temple|templo vaal|temple.*room|sala.*templo|beacon|sinalizador", 12, "Templo Vaal / sinalizadores"),
    (r"map boss|chefe do mapa|boss.*rarity|raridade.*chefe|overseer|supervisor", 12, "chefe do mapa recompensa mais"),
    (r"boss.*quantity|quantidade.*chefe|boss.*experience|experiencia.*chefe", 10, "quantidade/XP do chefe"),
    (r"additional abyss|abismos adicionais|quatro abismos|four additional", 14, "abismos adicionais"),
    (r"experience|experiencia", 6, "experiencia aumentada"),
    (r"rare chests|baus raros", 6, "baus raros adicionais"),
]


def detect_kind(raw):
    n = norm(raw)
    if any(x in n for x in ["tablet", "tabua", "precursor", "uses remaining",
                            "usos restantes", "utilizacoes", "altares ritualisticos"]):
        return "tablet"
    if any(x in n for x in ["waystone", "pedra-guia", "pedra guia",
                            "renascimentos disponiveis", "revives available"]):
        return "waystone"
    return "unknown"


USES_PATTERNS = [r"(\d+)\s*uses remaining", r"(\d+)\s*usos restantes",
                 r"usos restantes:\s*(\d+)", r"restam\s*(\d+)\s*utilizacoes",
                 r"(\d+)\s*utilizacoes restantes", r"utilizacoes restantes:\s*(\d+)",
                 r"restam\s*(\d+)\s*usos", r"(\d+)\s*uses left"]


def tablet_type(raw):
    n = norm(raw)
    # O nome/base costuma vir nas primeiras linhas; procura nelas primeiro.
    head = "\n".join(n.splitlines()[:8])
    for key, label, words in TABLET_TYPES:
        if any(w in head for w in words):
            return key, label
    for key, label, words in TABLET_TYPES:
        if any(w in n for w in words):
            return key, label
    return "unknown", "Tablet"


def parse_item_name(raw):
    lines = [ln.strip() for ln in (raw or "").splitlines() if ln.strip()]
    skip = ("item class:", "classe do item:", "rarity:", "raridade:")
    body = [ln for ln in lines if not norm(ln).startswith(skip)]
    return body[0] if body else "Item sem nome"


def verdict_for(score, danger=0):
    if danger >= 28:
        return "NÃO RODAR / MUITO PERIGOSA"
    if score >= 78:
        return "RODAR"
    if score >= 62:
        return "RODAR COM CUIDADO"
    if score >= 45:
        return "FRACA — GUARDAR/RERROLAR"
    return "NÃO RODAR — VENDER/RERROLAR"


def analyze_waystone(raw, objective, profile, archetype="Genérico"):
    n = norm(raw)
    tier = first_number([r"tier\s*(\d+)", r"nivel\s*(\d+)\s*\)", r"pedra-guia\s*\(?(\d+)"], n)
    tier = int(tier) if tier else 0
    revives = first_number([r"revives available:\s*(\d+)", r"revives disponiveis:\s*(\d+)", r"ressurreicoes disponiveis:\s*(\d+)", r"renascimentos disponiveis:\s*(\d+)"], n)
    item_rarity = prop_value(n, ["item rarity", "raridade de itens", "raridade dos itens"])
    pack = prop_value(n, ["pack size", "tamanho do grupo", "tamanho de grupo", "tamanho de grupos de monstros", "tamanho do grupo de monstros"])
    monster_rarity = prop_value(n, ["monster rarity", "raridade dos monstros"])
    effectiveness = prop_value(n, ["monster effectiveness", "efetividade dos monstros"])
    waystone_drop = prop_value(n, ["waystone drop chance", "chance de pedra-guia", "chance de cair pedra-guia", "chance de pedras-guia", "chance de obtencao de pedra-guia", "chance de obtencao de pedras-guia"])
    mods = count_mod_lines(raw)
    mod_count = len(mods)
    # Se o texto veio sem separadores, estima pelos revives quando possivel.
    if mod_count == 0 and revives is not None:
        mod_count = max(0, 6 - int(revives))
    slots = 3 if mod_count >= 6 else (2 if mod_count >= 3 else 1)

    reasons, warnings = [], []
    score = 0.0
    if tier >= 15:
        score += 24; reasons.append(f"pedra tier {tier} (endgame)")
    elif tier >= 13:
        score += 18; reasons.append(f"pedra tier {tier}")
    elif tier >= 11:
        score += 12; reasons.append(f"pedra tier {tier} (ainda subindo)")
    elif tier:
        score += 6; warnings.append(f"tier {tier} baixo para farm de moeda")
    else:
        warnings.append("nao consegui ler o tier; copie com Ctrl+C sobre a pedra")

    if mod_count >= 6:
        score += 14; reasons.append("6+ mods: abre 3 tablets")
        if profile.startswith("Cauteloso"):
            score -= 12; warnings.append("perfil cauteloso: 6 mods costuma deixar 0 revive")
        elif profile.startswith("Normal"):
            score -= 5; warnings.append("6 mods: confira os revives antes de entrar")
    elif mod_count == 5:
        score += 12; reasons.append("5 mods: 2 tablets com algum revive (ponto seguro)")
    elif mod_count >= 3:
        score += 8; reasons.append(f"{mod_count} mods: abre 2 tablets")
    elif mod_count:
        score += 3; warnings.append("poucos mods: so 1 tablet e pouco bonus")

    weights = {
        OBJECTIVES[0]: dict(rarity=18, pack=10, mrarity=14, eff=10, drop=8),
        OBJECTIVES[1]: dict(rarity=8, pack=8, mrarity=10, eff=14, drop=20),
        OBJECTIVES[2]: dict(rarity=4, pack=18, mrarity=8, eff=12, drop=6),
        OBJECTIVES[3]: dict(rarity=6, pack=8, mrarity=6, eff=8, drop=26),
        OBJECTIVES[4]: dict(rarity=22, pack=10, mrarity=16, eff=10, drop=4),
        OBJECTIVES[5]: dict(rarity=14, pack=16, mrarity=12, eff=8, drop=4),
        OBJECTIVES[6]: dict(rarity=4, pack=22, mrarity=14, eff=8, drop=4),
        OBJECTIVES[7]: dict(rarity=12, pack=20, mrarity=12, eff=10, drop=4),
        OBJECTIVES[8]: dict(rarity=12, pack=16, mrarity=14, eff=10, drop=4),
        OBJECTIVES[9]: dict(rarity=12, pack=20, mrarity=12, eff=10, drop=4),
        OBJECTIVES[10]: dict(rarity=14, pack=18, mrarity=14, eff=10, drop=4),
        OBJECTIVES[11]: dict(rarity=14, pack=14, mrarity=16, eff=10, drop=6),
        OBJECTIVES[12]: dict(rarity=10, pack=8, mrarity=12, eff=16, drop=8),
    }[objective]
    score += weights["rarity"] * clamp(item_rarity / 45, 0, 1)
    score += weights["pack"] * clamp(pack / 25, 0, 1)
    score += weights["mrarity"] * clamp(monster_rarity / 55, 0, 1)
    score += weights["eff"] * clamp(effectiveness / 40, 0, 1)
    score += weights["drop"] * clamp(waystone_drop / 120, 0, 1)
    if item_rarity >= 25: reasons.append(f"raridade de itens +{item_rarity:.0f}%")
    if pack >= 12: reasons.append(f"tamanho de grupo +{pack:.0f}%")
    if monster_rarity >= 25: reasons.append(f"raridade dos monstros +{monster_rarity:.0f}%")
    if effectiveness >= 25: reasons.append(f"efetividade +{effectiveness:.0f}% (mais recompensa e mais perigo)")
    if waystone_drop >= 90: reasons.append(f"chance de pedra-guia +{waystone_drop:.0f}%")
    if objective == OBJECTIVES[3] and waystone_drop < 60:
        warnings.append("para sustentar pedras, a chance de pedra-guia esta baixa")
    if objective == OBJECTIVES[1] and waystone_drop < 80:
        warnings.append("para farm de tablets, busque chance de pedra-guia mais alta")
    if objective in (OBJECTIVES[4], OBJECTIVES[5]) and item_rarity < 20:
        warnings.append("para item raro/unico, busque mais raridade de itens na pedra e no equipamento")
    if objective == OBJECTIVES[6] and pack < 10:
        warnings.append("para Ritual, tamanho de grupo baixo = menos monstros no circulo e menos tributo")
    if objective == OBJECTIVES[10] and pack < 10:
        warnings.append("para Expedicao, tamanho de grupo baixo = menos monstros nas explosoes e menos Verisium")
    if objective == OBJECTIVES[12] and effectiveness < 15:
        warnings.append("para Overseer/Chefes, efetividade baixa rende pouco do chefe")
    if objective in (OBJECTIVES[7], OBJECTIVES[9]) and pack < 10:
        warnings.append("para esse farm, densidade/tamanho de grupo esta baixo")

    danger = 0
    for pat, pts, label in DANGER_PATTERNS:
        if re.search(pat, n):
            danger += pts
            warnings.append(label)
    if effectiveness >= 40:
        danger += 4; warnings.append("efetividade muito alta: so rode se a build aguenta")
    # Ajuste pelo tipo de personagem: o mesmo mod nao pesa igual para todo mundo.
    arch_rules = [
        ("ES / Inoculação do Caos", r"less recovery|menos recuperacao|reduced recovery|cannot regenerate|nao pode regenerar", 8,
         "para ES/Inoculacao, recuperacao reduzida e bem mais perigosa"),
        ("Corpo a corpo", r"shocked ground|chao chocado|monsters are faster|monstros.*mais rapidos", 6,
         "corpo a corpo sofre mais com chao chocado/monstro rapido"),
        ("Evasão", r"critical|critico|accuracy|precisao", 6,
         "evasao sofre mais quando o monstro acerta/crita mais"),
        ("Vida / Armadura", r"penetrate.*resistance|penetra.*resistencia|maximum resistance|resistencia maxima", 6,
         "penetrar/baixar resistencia fura sua defesa principal"),
    ]
    for arch, pat, pts, label in arch_rules:
        if archetype == arch and re.search(pat, n):
            danger += pts; warnings.append(label)
    score -= danger * (1.25 if profile.startswith("Cauteloso") else 1.0)
    score = round(clamp(score))
    return {
        "kind": "waystone", "title": f"{parse_item_name(raw)} · Pedra-guia nível {tier or '?'}",
        "score": score, "verdict": verdict_for(score, danger),
        "reasons": reasons[:6], "warnings": warnings[:6],
        "tier": tier, "mods": mod_count, "slots": slots, "revives": revives,
        "scoring_version": SCORING_VERSION,
        "props": dict(item_rarity=item_rarity, pack=pack, monster_rarity=monster_rarity,
                      effectiveness=effectiveness, waystone_drop=waystone_drop),
        "raw": raw,
    }


def analyze_tablet(raw, objective, profile):
    n = norm(raw)
    key, label = tablet_type(raw)
    uses = first_number(USES_PATTERNS, n)
    uses = int(uses) if uses is not None else 10
    reasons, warnings = [], []
    base_by_objective = {
        OBJECTIVES[0]: dict(irradiated=18, breach=16, abyss=15, delirium=14, ritual=13, expedition=11, overseer=9, temple=11, unknown=8),
        OBJECTIVES[1]: dict(irradiated=22, breach=10, abyss=11, delirium=12, ritual=12, expedition=10, overseer=8, temple=10, unknown=8),
        OBJECTIVES[2]: dict(irradiated=16, breach=15, abyss=14, delirium=13, ritual=10, expedition=10, overseer=9, temple=10, unknown=8),
        OBJECTIVES[3]: dict(irradiated=18, breach=12, abyss=12, delirium=11, ritual=11, expedition=10, overseer=9, temple=10, unknown=8),
        OBJECTIVES[4]: dict(irradiated=18, breach=16, abyss=16, delirium=14, ritual=12, expedition=11, overseer=10, temple=11, unknown=8),
        OBJECTIVES[5]: dict(irradiated=10, breach=9, abyss=9, delirium=9, ritual=24, expedition=8, overseer=8, temple=8, unknown=6),
        OBJECTIVES[6]: dict(irradiated=12, breach=9, abyss=9, delirium=9, ritual=24, expedition=8, overseer=8, temple=8, unknown=6),
        OBJECTIVES[7]: dict(irradiated=12, breach=24, abyss=10, delirium=10, ritual=8, expedition=8, overseer=8, temple=8, unknown=6),
        OBJECTIVES[8]: dict(irradiated=12, breach=10, abyss=24, delirium=10, ritual=8, expedition=8, overseer=8, temple=8, unknown=6),
        OBJECTIVES[9]: dict(irradiated=12, breach=10, abyss=10, delirium=24, ritual=8, expedition=8, overseer=8, temple=8, unknown=6),
        OBJECTIVES[10]: dict(irradiated=12, breach=9, abyss=9, delirium=9, ritual=8, expedition=24, overseer=8, temple=8, unknown=6),
        OBJECTIVES[11]: dict(irradiated=12, breach=9, abyss=9, delirium=9, ritual=9, expedition=8, overseer=9, temple=24, unknown=6),
        OBJECTIVES[12]: dict(irradiated=14, breach=9, abyss=10, delirium=9, ritual=8, expedition=8, overseer=24, temple=9, unknown=6),
    }
    score = float(base_by_objective[objective].get(key, 8))
    reasons.append(f"tablet {label}")
    if objective == OBJECTIVES[1] and key == "irradiated":
        reasons.append("Irradiada e a base do farm de tablets em alta")
    if objective in (OBJECTIVES[5], OBJECTIVES[6]) and key == "ritual":
        reasons.append("tablet de Ritual: e o caminho dos altares/tributo")
    if objective in (OBJECTIVES[5], OBJECTIVES[6]) and key != "ritual":
        warnings.append("para altares/unico raro, prefira tablet de Ritual")
    if objective == OBJECTIVES[10] and key == "expedition":
        reasons.append("tablet de Expedicao: Remnant de Verisium, runas e Salvaguarda Runica")
    if objective == OBJECTIVES[11] and key == "temple":
        reasons.append("tablet de Templo: caminho do Templo Vaal/sinalizadores")
    if objective == OBJECTIVES[12] and key == "overseer":
        reasons.append("tablet Overseer: chefe do mapa mais forte e recompensador")
    score += 12 * clamp(uses / 10, 0, 1)
    if uses >= 10:
        reasons.append("10 usos (cheia)")
    elif uses <= 3:
        warnings.append(f"so {uses} uso(s) restante(s)")
    good = 0
    for pat, pts, label_good in GOOD_TABLET_PATTERNS:
        if label_good == "mais tributo no Ritual" and not re.search(
                r"increased tribute|tributo de monstros|aumento de tributo|"
                r"mais tributo|tribute from", n):
            continue
        if re.search(pat, n):
            # Experiencia so pesa de verdade no objetivo XP.
            if "experiencia" in label_good and objective != OBJECTIVES[2]:
                pts = 2
            good += pts
            reasons.append(label_good)
    score += min(58, good)
    # Tablet da mecanica errada nao serve para objetivo focado, mesmo sendo boa no geral.
    focused = {OBJECTIVES[5]: "ritual", OBJECTIVES[6]: "ritual", OBJECTIVES[7]: "breach",
               OBJECTIVES[8]: "abyss", OBJECTIVES[9]: "delirium",
               OBJECTIVES[10]: "expedition", OBJECTIVES[11]: "temple",
               OBJECTIVES[12]: "overseer"}
    if objective in focused and key != focused[objective]:
        score -= 20
        warnings.append("tablet de outra mecanica: nota reduzida para esse objetivo")
    if good < 12:
        warnings.append("poucos mods de recompensa para esse farm")
    if key in ("delirium", "ritual", "abyss") and uses >= 10 and good < 20:
        warnings.append("tablet cheia desse tipo pode valer mais vendendo do que rerrolando")
    score = round(clamp(score))
    verdict = verdict_for(score)
    if score >= 85:
        verdict = "RODAR (ou conferir preço: pode valer bem)"
    return {
        "kind": "tablet", "title": f"{parse_item_name(raw)} · Tablet {label} ({uses} usos)",
        "score": score, "verdict": verdict,
        "reasons": reasons[:7], "warnings": warnings[:5],
        "tablet_key": key, "uses": uses, "raw": raw,
        "scoring_version": SCORING_VERSION,
        "suggestions": tablet_suggestions(raw, objective),
    }


def tablet_suggestions(raw, objective=OBJECTIVES[0]):
    """Sugestoes de uso para a tablet verificada, pelos mods dela."""
    n = norm(raw)
    key, _label = tablet_type(raw)
    out = []
    def num(pats):
        v = first_number(pats, n)
        return int(v) if v is not None else None
    xp = num([r"(\d+)%[^\n]*(?:experience|experiencia)",
              r"(?:experience|experiencia)[^\n]*(\d+)%"])
    eff = num([r"(\d+)%[^\n]*(?:effectiveness|efetividade)",
               r"(?:effectiveness|efetividade)[^\n]*(\d+)%"])
    deferred = num([r"(\d+)%[^\n]*(?:deferred favours|deferred favors|favores adiados)",
                    r"(?:deferred favours|deferred favors|favores adiados)[^\n]*(\d+)%"])
    tribute_cost = num([r"(\d+)%[^\n]*(?:tribute cost|custo de tributo|custo do tributo)",
                        r"(?:tribute cost|custo de tributo|custo do tributo)[^\n]*(\d+)%"])
    if deferred:
        out.append(f"Favores adiados +{deferred}%: guarde para adiar item "
                   "raro/caro no Ritual (ex.: cinto) sem perder a oferta.")
    if tribute_cost:
        out.append(f"Custo de tributo -{tribute_cost}%: compre/adie mais "
                   "barato; termine os altares antes de gastar o tributo.")
    if xp:
        out.append(f"XP +{xp}%: melhor no objetivo XP, com pedra de "
                   "tamanho de grupo/densidade alto.")
    if eff:
        out.append(f"Efetividade +{eff}%: mais recompensa e mais perigo; "
                   "use em pedra que sua build termina sem morrer.")
    if re.search(r"omens|pressagios", n):
        out.append("Chance de omens: priorize em Ritual/unicos raros e "
                   "confira preco de omen antes de gastar.")
    if re.search(r"reroll|rerrolar|rerrolagens", n):
        out.append("Rerrolagens: rerrole oferta fraca cedo, com tributo "
                   "sobrando para adiar o que prestar.")
    if key == "expedition":
        out.append("Remnant: confira recompensas e runas antes de detonar "
                   "(Gasp + Fire + Ward = Scouring Flame). Verisium reforja "
                   "armadura na Bigorna e da Salvaguarda Runica.")
    if key == "temple":
        out.append("Templo: guarde para pedra forte; confira sinalizadores "
                   "e recompensa antes de gastar a tablet.")
    if key == "overseer":
        out.append("Overseer/Chefes: so rode se mata o chefe sem morrer; "
                   "efetividade na pedra aumenta a recompensa.")
    if key == "ritual" and objective not in (OBJECTIVES[5], OBJECTIVES[6]):
        out.append("Tablet de Ritual rende mais nos objetivos Unicos "
                   "raros ou Altares do Ritual.")
    if not out:
        out.append("Use na pedra com mais tamanho de grupo/monstros "
                   "raros para esse objetivo.")
    return out[:4]


RUNE_GEM_COMBOS = {
    frozenset(("gasp", "fire", "ward")): "Scouring Flame",
}


def expedition_remnant_lines(raw):
    """Linhas de ajuda p/ Remnant de Verisium copiado/conferido."""
    n = norm(raw)
    runes = [r for r in ("gasp", "fire", "ward") if r in n]
    lines = ["Remnant de Verisium: confira recompensas e runas antes de detonar."]
    combo = RUNE_GEM_COMBOS.get(frozenset(runes))
    if combo:
        lines.append(f"Runas {' + '.join(r.title() for r in runes)} = gema {combo}.")
    lines.append("Verisium: Ctrl+C soma na aba Farm; na Bigorna reforja "
                 "armadura e da Salvaguarda Runica.")
    return lines


def runic_ward_lines(have=0, costs=None):
    """Calculadora simples de Salvaguarda Runica (quanto falta)."""
    have = max(0, float(have or 0))
    lines = []
    if have <= 0:
        lines.append("⚠ Salvaguarda Runica 0: gema que cobra salvaguarda "
                     "(ex.: Scouring Flame) nao funciona. Reforce uma "
                     "armadura na Bigorna de Verisium.")
    for label, cost in (costs or {}).items():
        falta = max(0.0, float(cost) - have)
        lines.append(f"{label}: custo {float(cost):.0f}, voce tem {have:.0f}, "
                     f"faltam {falta:.0f} de Verisium/salvaguarda.")
    return lines


def analyze_item(raw, objective=OBJECTIVES[0], profile=PROFILES[0], archetype="Genérico"):
    raw = (raw or "").strip()
    if not raw:
        return {"kind": "unknown", "title": "Nada copiado", "score": 0,
                "verdict": "COPIE UM ITEM", "reasons": [],
                "warnings": ["Passe o mouse na pedra/tablet, aperte Ctrl+C e depois F9."]}
    kind = detect_kind(raw)
    if kind == "waystone":
        return analyze_waystone(raw, objective, profile, archetype)
    if kind == "tablet":
        return analyze_tablet(raw, objective, profile)
    return {"kind": "unknown", "title": "Item não reconhecido", "score": 0,
            "verdict": "NÃO É PEDRA/TABLET", "reasons": [],
            "warnings": ["Copie uma pedra-guia ou tablet com Ctrl+C e aperte F9 de novo."]}


CAPTURE_QUANTITIES = [5, 10]
CAPTURE_MAX = 10


def is_waystone_text(raw):
    """Texto copiado de pedra-guia de verdade (nao tablet, nao texto qualquer)."""
    raw = (raw or "").strip()
    if not raw or detect_kind(raw) != "waystone":
        return False
    n = norm(raw)
    has_header = any(x in n for x in ["item class:", "classe do item:", "classe:",
                                      "rarity:", "raridade:"]) or bool(
        re.search(r"waystone\s*\(tier\s*\d+\)|pedra-guia\s*\(nivel\s*\d+\)", n))
    has_tier = bool(re.search(r"waystone\s*\(tier\s*\d+\)|pedra-guia\s*\(nivel\s*\d+\)"
                              r"|tier\s*\d+|nivel\s*\d+\s*\)", n))
    return has_header and has_tier


def is_tablet_text(raw):
    """Texto copiado de tablet de verdade (nao pedra, nao texto qualquer)."""
    raw = (raw or "").strip()
    if not raw or detect_kind(raw) != "tablet":
        return False
    n = norm(raw)
    has_header = any(x in n for x in ["item class:", "classe do item:", "classe:",
                                      "rarity:", "raridade:"]) or bool(
        re.search(r"(?m)^(tablet|tabua|ritual tablet|.* tablet|tabua .*)$", n))
    has_uses = first_number(USES_PATTERNS, n) is not None
    return has_header and has_uses



# Aliases PT/EN das moedas: nome copiado no jogo -> chave do catalogo.
# Niveis: menor/maior/perfeito (lesser/greater/perfect) em qualquer ordem.
_CURRENCY_ALIASES = {
    "divine": ["divine orb", "orbe divino", "divino"],
    "exalted": ["exalted orb", "orbe exaltado", "exaltado"],
    "greater_exalted": ["greater exalted orb", "orbe exaltado maior",
                        "orbe maior exaltado", "maior orbe exaltado"],
    "perfect_exalted": ["perfect exalted orb", "orbe exaltado perfeito",
                        "orbe perfeito exaltado", "perfeito orbe exaltado"],
    "chaos": ["chaos orb", "orbe do caos", "orbe de caos"],
    "greater_chaos": ["greater chaos orb", "orbe do caos maior",
                      "orbe maior do caos", "maior orbe do caos"],
    "perfect_chaos": ["perfect chaos orb", "orbe do caos perfeito",
                      "orbe perfeito do caos", "perfeito orbe do caos"],
    "mirror": ["mirror of kalandra", "espelho de kalandra"],
    "annulment": ["orb of annulment", "orbe de anulacao", "orbe da anulacao"],
    "fracturing": ["fracturing orb", "orbe de fratura", "orbe fraturante"],
    "vaal": ["vaal orb", "orbe vaal"],
    "regal": ["regal orb", "orbe real", "orbe regio"],
    "greater_regal": ["greater regal orb", "orbe real maior", "orbe regio maior"],
    "perfect_regal": ["perfect regal orb", "orbe real perfeito", "orbe regio perfeito"],
    "alchemy": ["orb of alchemy", "orbe de alquimia", "orbe da alquimia"],
    "chance": ["orb of chance", "orbe da chance", "orbe de chance"],
    "transmutation": ["orb of transmutation", "orbe de transmutacao"],
    "greater_transmutation": ["greater orb of transmutation",
                              "orbe maior de transmutacao", "orbe de transmutacao maior"],
    "perfect_transmutation": ["perfect orb of transmutation",
                              "orbe perfeito de transmutacao", "orbe de transmutacao perfeito"],
    "augmentation": ["orb of augmentation", "orbe de aumento", "orbe de augmentacao"],
    "greater_augmentation": ["greater orb of augmentation",
                             "orbe maior de aumento", "orbe de aumento maior"],
    "perfect_augmentation": ["perfect orb of augmentation",
                             "orbe perfeito de aumento", "orbe de aumento perfeito"],
    "lesser_jewellers": ["lesser jeweller's orb", "orbe do joalheiro menor",
                         "orbe menor do joalheiro"],
    "greater_jewellers": ["greater jeweller's orb", "orbe do joalheiro maior",
                          "orbe maior do joalheiro"],
    "perfect_jewellers": ["perfect jeweller's orb", "orbe do joalheiro perfeito",
                          "orbe perfeito do joalheiro"],
    "gemcutters": ["gemcutter's prism", "prisma do lapidario",
                   "prisma do cortador de gemas"],
    "glassblowers": ["glassblower's bauble", "bugiganga do soprador de vidro"],
    "armourers": ["armourer's scrap", "sucata do armeiro"],
    "blacksmiths": ["blacksmith's whetstone", "pedra de amolar do ferreiro"],
    "arcanists": ["arcanist's etcher", "gravador do arcanista"],
    "artificers": ["artificer's orb", "orbe do artifice"],
    "wisdom": ["scroll of wisdom", "pergaminho de sabedoria"],
    "transmutation_shard": ["transmutation shard", "fragmento de transmutacao"],
    "regal_shard": ["regal shard", "fragmento real", "fragmento regio"],
    "chance_shard": ["chance shard", "fragmento de chance", "fragmento da chance"],
    "artificers_shard": ["artificer's shard", "fragmento do artifice"],
    "simulacrum_splinter": ["simulacrum splinter", "lasca do simulacro",
                            "fragmento do simulacro"],
    "breach_splinter": ["breach splinter", "lasca da fenda", "fragmento da fenda"],
    "hiveblood": ["hiveblood", "sangue da colmeia"],
    "wombgift": ["wombgift", "dadiva do ventre"],
    "verisium": ["verisium"],
    "astragali": ["astragali", "astragalo"],
    "scrap_metal": ["scrap metal", "sucata de metal"],
    "burial_medallion": ["burial medallion", "medalhao funerario"],
    "exotic_coinage": ["exotic coinage", "moeda exotica", "moedas exoticas"],
    "broken_circle_artifact": ["broken circle artifact", "artefato do circulo quebrado"],
    "black_scythe_artifact": ["black scythe artifact", "artefato da foice negra"],
    "order_artifact": ["order artifact", "artefato da ordem"],
    "sun_artifact": ["sun artifact", "artefato do sol"],
    "gold": ["gold", "ouro"],
}
# Familias com nivel: palavra-base -> (normal, menor, maior, perfeito)
_CURRENCY_FAMILIES = [
    (("exalted", "exaltado"), "exalted", None, "greater_exalted", "perfect_exalted"),
    (("chaos", "caos"), "chaos", None, "greater_chaos", "perfect_chaos"),
    (("regal", "real", "regio"), "regal", None, "greater_regal", "perfect_regal"),
    (("transmutation", "transmutacao"), "transmutation", None,
     "greater_transmutation", "perfect_transmutation"),
    (("augmentation", "aumento", "augmentacao"), "augmentation", None,
     "greater_augmentation", "perfect_augmentation"),
    (("jeweller", "joalheiro"), None, "lesser_jewellers",
     "greater_jewellers", "perfect_jewellers"),
]
# Itens-moeda de todo tipo (essencia, omen, runa, osso do Abismo etc.):
# entram como moeda nova com o nome copiado, sem precisar estar no catalogo.
_CURRENCY_DYNAMIC_WORDS = (
    "essence", "essencia", "omen", "pressagio", "rune", "runa",
    "soul core", "nucleo de alma", "catalyst", "catalisador",
    "distilled", "destilado", "abyssal bone", "osso abissal",
    "collarbone", "jawbone", "rib bone", "osso de costela",
    "splinter", "lasca", "shard", "fragmento", "artifact", "artefato",
    "talisman", "talisma", "amulet coin",
)


def currency_slug(name):
    slug = re.sub(r"[^a-z0-9]+", "_", norm(name)).strip("_")
    return "dyn_" + (slug or "moeda")


def parse_currency_text(raw):
    """Moeda/item-moeda copiado com Ctrl+C -> {key,label,quantity,name}.

    Le a pilha (Stack Size / Tamanho da pilha) e soma essa quantidade.
    Reconhece PT e EN, niveis menor/maior/perfeito e qualquer item da
    classe moeda (essencia, omen, runa, osso do Abismo...), que entra
    como moeda nova. Pedra/tablet e texto qualquer retornam None.
    """
    raw = (raw or "").strip()
    if not raw or is_waystone_text(raw) or is_tablet_text(raw):
        return None
    n = norm(raw)
    name = parse_item_name(raw)
    name_n = " ".join(norm(name).split())
    header = "\n".join(n.splitlines()[:6])
    is_currency_class = any(x in header for x in (
        "stackable currency", "currency", "moeda empilhavel", "moeda",
        "item class: essences", "classe do item: essencias",
        "item class: omens", "item class: runes", "classe do item: runas"))
    qty = first_number([
        r"stack size:\s*([\d.,]+)", r"tamanho da pilha:\s*([\d.,]+)",
        r"pilha:\s*([\d.,]+)", r"quantity:\s*([\d.,]+)",
        r"quantidade:\s*([\d.,]+)"], n)
    quantity = int(qty) if qty else 1
    # 1) nome exato do catalogo/alias
    for key, label in CURRENCY_TYPES:
        aliases = [norm(label)] + _CURRENCY_ALIASES.get(key, [])
        if name_n in aliases:
            return {"key": key, "label": label, "quantity": quantity,
                    "name": name, "dynamic": False}
    # 2) familia com nivel (maior/perfeito/menor em qualquer ordem)
    words = set(re.findall(r"[a-z]+", name_n))
    if "orb" in words or "orbe" in words:
        tier = ("perfect" if words & {"perfect", "perfeito"} else
                "greater" if words & {"greater", "maior"} else
                "lesser" if words & {"lesser", "menor"} else "normal")
        for bases, normal, lesser, greater, perfect in _CURRENCY_FAMILIES:
            if words & set(bases):
                key = {"normal": normal, "lesser": lesser,
                       "greater": greater, "perfect": perfect}[tier]
                if key:
                    return {"key": key, "label": CURRENCY_LABELS[key],
                            "quantity": quantity, "name": name,
                            "dynamic": False}
        if words & {"divine", "divino"}:
            return {"key": "divine", "label": CURRENCY_LABELS["divine"],
                    "quantity": quantity, "name": name, "dynamic": False}
    # 3) qualquer item-moeda: classe moeda ou nome de item-moeda conhecido
    if is_currency_class or any(w in name_n for w in _CURRENCY_DYNAMIC_WORDS):
        # Sem classe moeda e sem pilha, nome solto nao basta (texto qualquer).
        if is_currency_class or qty:
            return {"key": currency_slug(name), "label": name,
                    "quantity": quantity, "name": name, "dynamic": True}
    return None


def is_currency_text(raw):
    return parse_currency_text(raw) is not None


def item_fingerprint(raw):
    """Identidade do item copiado, ignorando espacos/caixa/ordem das linhas."""
    lines = [" ".join(norm(line).split()) for line in (raw or "").splitlines()]
    lines = [line for line in lines if line and set(line) != {"-"}]
    return "\n".join(sorted(lines))


class CurrencyCapture:
    """Ctrl+C em moeda: a mesma pilha soma uma unica vez por mapa.

    Identidade = moeda + quantidade da pilha (item_fingerprint do texto
    copiado, ignorando espacos/caixa/ordem). Apertar Ctrl+C repetido no
    mesmo item nao soma de novo; pilha diferente (outra moeda ou outra
    quantidade) soma normalmente. clear() ao registrar o mapa libera
    copiar as mesmas pilhas no proximo mapa.
    """

    def __init__(self):
        self.seen = set()

    def clear(self):
        self.seen = set()

    def add(self, raw):
        """Retorna (status, parsed): added/duplicate/ignored."""
        parsed = parse_currency_text(raw)
        if not parsed:
            return "ignored", None
        fp = item_fingerprint(raw)
        if fp in self.seen:
            return "duplicate", parsed
        self.seen.add(fp)
        return "added", parsed


def low_score_capture_indexes(ranked, threshold=50):
    """Indices de captura das pedras com nota abaixo do limite."""
    return [item["capture_index"] for item in ranked if item["score"] < threshold]


SINGLE_THRESHOLD = 50
VIEW_MODES = ["uma", "dez"]


def single_verdict(item, objective, language="pt"):
    """Modo uma por uma: boa/ruim pelo corte de 50.

    Devolve veredito, qualidade para o objetivo e a legenda (por que e
    boa/ruim), montada dos motivos/cuidados que o motor ja calculou.
    """
    score = int(item.get("score", 0))
    good = score >= SINGLE_THRESHOLD
    if score >= 85:
        quality = "excelente"
    elif score >= 70:
        quality = "muito boa"
    elif score >= SINGLE_THRESHOLD:
        quality = "boa"
    elif score >= 35:
        quality = "fraca"
    else:
        quality = "ruim"
    kind_label = "tablet" if item.get("kind") == "tablet" else "pedra"
    reasons = [pt(r) for r in item.get("reasons", [])[:4]]
    warnings = [pt(w) for w in item.get("warnings", [])[:3]]
    if good:
        headline = "✅ BOA"
        direction = "Acima de 50: taxas/chances melhores para esse objetivo"
        why = ("; ".join(reasons) if reasons else
               "passou do corte de 50 para esse objetivo")
        legend = (f"Para {objective}: {quality} ({score}/100). "
                  "Acima de 50, as taxas/chances são melhores. "
                  f"Por que é boa: {why}.")
        if warnings:
            legend += " Cuidado: " + "; ".join(warnings) + "."
    else:
        headline = "❌ RUIM"
        direction = "Abaixo de 50: taxas/chances piores para esse objetivo"
        why = ("; ".join(warnings) if warnings else
               "não passou do corte de 50 para esse objetivo")
        legend = (f"Para {objective}: {quality} ({score}/100). "
                  "Abaixo de 50, as taxas/chances são piores. "
                  f"Por que é ruim: {why}.")
        if reasons:
            legend += " A favor: " + "; ".join(reasons) + "."
    return {"good": good, "score": score, "quality": quality,
            "headline": headline, "direction": direction, "legend": legend,
            "kind_label": kind_label, "threshold": SINGLE_THRESHOLD}


POPUP_MS = 4500


def popup_notification(item, objective, language="pt"):
    """Pop-up ao Ctrl+C (painel fechado, so o icone): nota, cor por
    faixa e condicao boa/ruim, sem precisar abrir a telinha."""
    v = single_verdict(item, objective, language)
    color_name, color = score_color(v["score"], item.get("verdict", ""))
    return {"score": v["score"], "good": v["good"],
            "headline": v["headline"], "quality": v["quality"],
            "condition": f"{v['headline']} · {v['quality']} " + ("for the objective" if language == "en" else "para o objetivo"),
            "direction": v["direction"], "title": item.get("title", ""),
            "kind_label": v["kind_label"], "objective": objective,
            "color_name": color_name, "color": color,
            "duration_ms": POPUP_MS}


class StoneCapture:
    """Registra itens copiados um a um ate completar a quantidade escolhida."""

    def __init__(self, target=10, kind="waystone"):
        self.target = max(1, min(CAPTURE_MAX, int(target))) if str(target).isdigit() else 10
        self.kind = kind
        self.raws = []
        self.paused = False

    @property
    def count(self):
        return len(self.raws)

    @property
    def complete(self):
        return self.count >= self.target

    def set_target(self, target):
        if str(target).isdigit():
            self.target = max(1, min(CAPTURE_MAX, int(target)))
        return self.target

    def clear(self):
        self.raws = []

    def index_of(self, raw):
        fp = item_fingerprint(raw)
        for idx, existing in enumerate(self.raws):
            if item_fingerprint(existing) == fp:
                return idx
        return -1

    def remove_indexes(self, indexes):
        drop = set(indexes)
        before = len(self.raws)
        self.raws = [raw for idx, raw in enumerate(self.raws) if idx not in drop]
        return before - len(self.raws)

    def add(self, raw):
        """Retorna: added/complete/duplicate/ignored/paused/full."""
        if self.paused:
            return "paused"
        valid = is_tablet_text(raw) if self.kind == "tablet" else is_waystone_text(raw)
        if not valid:
            return "ignored"
        raw = raw.strip()
        if self.index_of(raw) >= 0:
            return "duplicate"
        if self.complete:
            return "full"
        self.raws.append(raw)
        return "complete" if self.complete else "added"


def clipboard_sequence():
    """Numero de sequencia da area de transferencia no Windows.

    Sobe a cada Ctrl+C, mesmo copiando o MESMO texto de novo. E isso que
    permite recopiar a mesma pedra/tablet depois de Limpar/recomecar:
    comparando so o texto, a recopia era invisivel. Fora do Windows
    retorna None e a deteccao cai para comparacao de texto.
    """
    try:
        import ctypes
        return int(ctypes.windll.user32.GetClipboardSequenceNumber())
    except Exception:
        return None


class ClipboardGate:
    """Decide se o conteudo atual da area de transferencia e uma copia nova.

    reset(raw, seq) guarda a foto atual como referencia (ao abrir e ao
    Limpar/recomecar): o que ja estava copiado nao entra sozinho, mas um
    Ctrl+C novo na mesma pedra muda a sequencia e registra de novo.
    """

    def __init__(self):
        self.last_raw = None
        self.last_seq = None
        self.primed = False

    def reset(self, raw, seq=None):
        self.last_raw = raw
        self.last_seq = seq
        self.primed = True

    def is_new_copy(self, raw, seq=None):
        if not self.primed:
            self.reset(raw, seq)
            return False
        if seq is not None and self.last_seq is not None:
            changed = seq != self.last_seq
        else:
            changed = raw != self.last_raw
        if changed:
            self.last_raw = raw
            self.last_seq = seq
        return changed


def capture_ranking_texto(items, objective):
    ordered = sorted(items, key=lambda i: i["score"], reverse=True)
    lines = [f"RANKING DAS {len(items)} PEDRAS — {objective}", ""]
    for idx, item in enumerate(ordered, 1):
        mark = "★ MELHOR" if idx == 1 else f"{idx}ª"
        lines.append(f"{mark}  {item['title']}\t{item['score']}/100 · {item['verdict']}")
        if item.get("warnings"):
            lines.append(f"     ⚠ {item['warnings'][0]}")
    lines += ["", "Ordem de captura: " + " → ".join(
        f"{i + 1}. {parse_item_name(it.get('raw', ''))}" for i, it in enumerate(items)),
        "", "Rode a ★ primeiro. Para outra leva: menu Opções → Recomeçar captura."]
    return "\n".join(lines)


SCORE_COLORS = {"verde": "#7fc96b", "intermediaria": "#a8c256",
                "amarelo": "#e8c84a", "vermelho": "#e06c5a"}


def score_color(score, verdict=""):
    """Cor por faixa: <50 vermelho, 50-59 amarelo, 60-69 intermediária,
    70+ verde (melhor). Muito perigosa é sempre vermelho."""
    if "MUITO PERIGOSA" in (verdict or "") or score < 50:
        return "vermelho", SCORE_COLORS["vermelho"]
    if score >= 70:
        return "verde", SCORE_COLORS["verde"]
    if score >= 60:
        return "intermediaria", SCORE_COLORS["intermediaria"]
    return "amarelo", SCORE_COLORS["amarelo"]


def rank_stones(raws, objective=OBJECTIVES[0], profile=PROFILES[0], archetype="Genérico"):
    """Pedras copiadas ordenadas de cima pra baixo: melhor -> pior p/ o objetivo."""
    if objective not in OBJECTIVES:
        objective = OBJECTIVES[0]
    ranked = []
    for capture_index, raw in enumerate(raws or []):
        item = analyze_item(raw, objective, profile, archetype)
        item["raw"] = raw
        item["capture_index"] = capture_index
        item["color_name"], item["color"] = score_color(item["score"], item["verdict"])
        ranked.append(item)
    ranked.sort(key=lambda i: (-i["score"], i["capture_index"]))
    for position, item in enumerate(ranked, 1):
        item["position"] = position
    return ranked


def rank_tablets(raws, objective=OBJECTIVES[0], profile=PROFILES[0], ranked_stones=None):
    """Tablets ordenados p/ o objetivo e alocados nas melhores pedras (slots)."""
    if objective not in OBJECTIVES:
        objective = OBJECTIVES[0]
    ranked_stones = ranked_stones or []
    ranked = []
    for capture_index, raw in enumerate(raws or []):
        item = analyze_item(raw, objective, profile)
        item["raw"] = raw
        item["capture_index"] = capture_index
        item["color_name"], item["color"] = score_color(item["score"], item["verdict"])
        combos = []
        for stone in ranked_stones[:3]:
            combo = analyze_combo([stone, item], objective)
            if combo:
                combos.append(combo["score"])
        item["combo_score"] = round(sum(combos) / len(combos)) if combos else item["score"]
        item["assigned_stone_position"] = None
        item["assigned_stone_name"] = None
        ranked.append(item)
    ranked.sort(key=lambda i: (-i["combo_score"], -i["score"], i["capture_index"]))
    for position, item in enumerate(ranked, 1):
        item["position"] = position
    # Aloca as melhores tablets nas melhores pedras, respeitando os slots.
    queue = list(ranked)
    for stone in ranked_stones:
        for _ in range(stone.get("slots", 1)):
            if not queue:
                break
            tablet = queue.pop(0)
            tablet["assigned_stone_position"] = stone["position"]
            tablet["assigned_stone_name"] = parse_item_name(stone.get("raw", ""))
    return ranked


def analyze_combo(items, objective):
    stones = [i for i in items if i.get("kind") == "waystone"]
    tablets = [i for i in items if i.get("kind") == "tablet"]
    if not stones:
        return None
    stone = stones[-1]
    notes = []
    if tablets:
        avg_tablet = sum(t["score"] for t in tablets) / len(tablets)
        score = round(0.55 * stone["score"] + 0.45 * avg_tablet)
    else:
        score = stone["score"]
        notes.append("sem tablet: voce esta deixando recompensa na mesa")
    if len(tablets) > stone.get("slots", 1):
        notes.append(f"essa pedra abre {stone.get('slots',1)} tablet(s), mas voce colocou {len(tablets)} na combinacao")
        score -= 8
    if len(tablets) < stone.get("slots", 1):
        notes.append(f"ainda cabe tablet: pedra abre {stone.get('slots',1)} slot(s)")
    keys = [t.get("tablet_key") for t in tablets]
    if objective == OBJECTIVES[1] and keys.count("irradiated") >= 2:
        score += 6; notes.append("sinergia do meta: Irradiadas para farmar tablets")
    if len(keys) >= 3 and len(set(keys)) == 1 and keys[0] not in ("irradiated", "unknown"):
        score += 4; notes.append("3 tablets da mesma mecanica: mapa focado")
    if objective in (OBJECTIVES[5], OBJECTIVES[6]) and keys.count("ritual") >= 2:
        score += 6; notes.append("sinergia: tablets de Ritual para altares, tributo e rerrolagens")
    if objective == OBJECTIVES[7] and keys.count("breach") >= 2:
        score += 5; notes.append("sinergia: Fendas empilhadas")
    if objective == OBJECTIVES[8] and keys.count("abyss") >= 2:
        score += 5; notes.append("sinergia: Abismos empilhados")
    if objective == OBJECTIVES[9] and keys.count("delirium") >= 2:
        score += 5; notes.append("sinergia: Delirio empilhado")
    if objective == OBJECTIVES[10] and keys.count("expedition") >= 2:
        score += 5; notes.append("sinergia: Expedicoes empilhadas (mais Remnant/Verisium)")
    if objective == OBJECTIVES[11] and keys.count("temple") >= 2:
        score += 5; notes.append("sinergia: Templos empilhados")
    if objective == OBJECTIVES[12] and keys.count("overseer") >= 2:
        score += 5; notes.append("sinergia: Overseer empilhado no chefe")
    score = round(clamp(score))
    return {"score": score, "verdict": verdict_for(score), "notes": notes,
            "stone": stone, "tablets": tablets}


def best_combination(ranked_stones, ranked_tablets, objective):
    """Melhor combinacao pedra + tablets entre as copiadas.

    Para cada pedra testa os conjuntos de tablets que cabem nos slots
    dela e fica com o de maior nota de combinacao; devolve a melhor
    geral (com as alternativas seguintes) ou None sem pedra copiada.
    """
    import itertools
    stones = list(ranked_stones or [])
    tablets = list(ranked_tablets or [])
    if not stones:
        return None
    options = []
    for stone in stones:
        slots = max(0, int(stone.get("slots", 1) or 0))
        take = min(slots, len(tablets))
        subsets = itertools.combinations(tablets, take) if take else [()]
        best = None
        for subset in subsets:
            combo = analyze_combo([stone] + list(subset), objective)
            if combo and (best is None or combo["score"] > best["score"]):
                best = combo
        if best:
            best["color_name"], best["color"] = score_color(
                best["score"], best["verdict"])
            options.append(best)
    if not options:
        return None
    options.sort(key=lambda c: (-c["score"], -c["stone"].get("score", 0)))
    result = dict(options[0])
    result["alternatives"] = options[1:3]
    result["objective"] = objective
    return result


def stone_shortcomings(stone, objective):
    """O que falta numa pedra fraca para o objetivo (texto sem acentos)."""
    props = stone.get("props") or {}
    missing = []
    if stone.get("tier", 0) and stone["tier"] < 15:
        missing.append(f"tier {stone['tier']} (mire pedra 15)")
    if stone.get("mods", 0) < 6:
        missing.append(f"so {stone.get('mods', 0)} mods / "
                       f"{stone.get('slots', 1)} tablet(s) (6 mods abre 3)")
    checks = [
        ("item_rarity", 25, "raridade de itens"),
        ("pack", 12, "tamanho de grupo"),
        ("monster_rarity", 25, "raridade dos monstros"),
        ("effectiveness", 25, "efetividade dos monstros"),
        ("waystone_drop", 90, "chance de pedra-guia"),
    ]
    # Prioriza o que mais importa para o objetivo escolhido.
    priority = {
        OBJECTIVES[0]: ["item_rarity", "monster_rarity", "pack"],
        OBJECTIVES[1]: ["waystone_drop", "effectiveness"],
        OBJECTIVES[2]: ["pack", "effectiveness"],
        OBJECTIVES[3]: ["waystone_drop"],
        OBJECTIVES[4]: ["item_rarity", "monster_rarity"],
        OBJECTIVES[5]: ["pack", "item_rarity", "monster_rarity"],
        OBJECTIVES[6]: ["pack", "monster_rarity"],
        OBJECTIVES[7]: ["pack", "item_rarity"],
        OBJECTIVES[8]: ["pack", "monster_rarity"],
        OBJECTIVES[9]: ["pack", "item_rarity"],
        OBJECTIVES[10]: ["pack", "monster_rarity", "item_rarity"],
        OBJECTIVES[11]: ["monster_rarity", "item_rarity", "pack"],
        OBJECTIVES[12]: ["effectiveness", "monster_rarity"],
    }.get(objective, [])
    checks.sort(key=lambda c: (priority.index(c[0])
                               if c[0] in priority else len(priority)))
    for key, target, label in checks:
        value = props.get(key, 0) or 0
        if value < target:
            missing.append(f"{label} +{value:.0f}% (mire {target}%+)")
    for warning in stone.get("warnings", []):
        if warning not in missing:
            missing.append(warning)
    return missing[:6]


def combination_lines(combo, objective, language="pt"):
    """Linhas da aba Combinacao; pedra <50 nao vira 'melhor combinacao'."""
    stone = combo["stone"]
    weak = stone.get("score", 0) < 50
    if weak:
        lines = [f"⚠ PEDRA FRACA — NÃO É UMA BOA COMBINAÇÃO "
                 f"({combo['score']}/100)",
                 f"Para: {objective}", "",
                 f"◆ Pedra desejada: {stone['title']} — nota "
                 f"{stone['score']}/100 (abaixo de 50; abre "
                 f"{stone.get('slots', 1)} tablet(s))",
                 "✕ Troque ou rerrole a pedra antes de gastar tablet boa "
                 "nela: tablet forte não salva pedra fraca.",
                 "O que falta nela:"]
        lines += [f"   • {item}" for item in
                  stone_shortcomings(stone, objective)]
        lines.append("Copie outra pedra com Ctrl+C (nota 50+) e gere de novo.")
    else:
        lines = [f"★ MELHOR COMBINAÇÃO — {combo['score']}/100 · "
                 f"{combo['verdict']}",
                 f"Para: {objective}", "",
                 f"◆ Pedra desejada: {stone['title']} — nota "
                 f"{stone['score']}/100 (abre {stone.get('slots', 1)} "
                 "tablet(s))"]
    if combo["tablets"]:
        lines.append("▦ Melhores tablets para essa pedra:" if not weak else
                     "▦ Tablets copiadas (guarde para uma pedra melhor):")
        for tablet in combo["tablets"]:
            lines.append(f"   • {tablet['title']} — nota "
                         f"{tablet['score']}/100")
    else:
        lines.append("▦ Tablets: nenhuma copiada ainda — copie com "
                     "Ctrl+C para completar a combinação.")
    notes = list(combo.get("notes", []))
    if notes:
        lines += ["", "Obs.: " + "; ".join(notes) + "."]
    lines += ["", "Meta da comunidade para esse objetivo:"]
    lines += ["   • " + tip for tip in meta_tablet_suggestions(objective)]
    return [tr(line, language) for line in lines]


META_TABLETS = {
    OBJECTIVES[0]: ["Irradiada/Fenda/Abismo com monstros raros (25-35%), "
                    "raridade de itens e efetividade; modificador aleatorio "
                    "adicional e o topo."],
    OBJECTIVES[1]: ["3 Irradiadas com quantidade de pedras-guia (30-40%) + "
                    "efetividade (10-15%), pedra 15 com chance de pedra "
                    "100%+ e efetividade 29%+, mapas de Montanha/Oceano."],
    OBJECTIVES[2]: ["Tablet com experiencia (12-18%), tamanho de grupo e "
                    "monstros magicos; Fenda/Delirio pela densidade."],
    OBJECTIVES[3]: ["Tablet com quantidade de pedras-guia (30-40%, "
                    "Cartographer), de preferencia Irradiada."],
    OBJECTIVES[4]: ["Raridade de itens + monstros raros + raridade dos "
                    "monstros; baus raros como bonus sem perigo."],
    OBJECTIVES[5]: ["Ritual: Freedom of Faith, rerrolagens adicionais "
                    "(1-3), chance de omens (35-70%), tributo (18-30%), "
                    "favores adiados e custo de tributo reduzido."],
    OBJECTIVES[6]: ["Ritual: Freedom of Faith, rerrolagens adicionais "
                    "(1-3), chance de omens (35-70%), tributo (18-30%), "
                    "favores adiados e custo de tributo reduzido."],
    OBJECTIVES[7]: ["Fenda: quantidade de Wombgifts (30-60%), Hiveblood, "
                    "monstros raros ao estabilizar e tamanho de grupo."],
    OBJECTIVES[8]: ["Abismo: chance de Profundezas Abissais, monstros "
                    "raros dos abismos e quatro abismos adicionais."],
    OBJECTIVES[9]: ["Delirio: pilhas de fragmentos maiores (15-30%), "
                    "nevoa dissipando mais devagar e tamanho de grupo."],
    OBJECTIVES[10]: ["Expedicao: Remnant de Verisium adicional, monstros "
                     "da Expedicao dropando mais Verisium e efetividade; "
                     "4 tablets de Expedicao abrem Remnant extra."],
    OBJECTIVES[11]: ["Templo: tablet de Templo com efetividade, monstros "
                     "raros e raridade; guardar para pedra forte."],
    OBJECTIVES[12]: ["Overseer: recompensa/quantidade do chefe, efetividade "
                     "e raridade; so com build que mata o chefe rapido."],
}


def meta_tablet_suggestions(objective):
    """Tablets meta mais usadas pela comunidade para o objetivo."""
    return list(META_TABLETS.get(objective, META_TABLETS[OBJECTIVES[0]]))


# Telinha de referencia: combinacao meta pronta para cada objetivo.
# Nao depende das pedras/tablets copiadas; serve para a pessoa ver o alvo
# (pedra ideal + 3 tablets + por que) antes de montar o farm.
BEST_FARM_COMBOS = {
    OBJECTIVES[0]: dict(
        stone="Pedra 15, 6 mods: raridade de itens, raridade dos monstros, tamanho de grupo e efetividade altas",
        tablets=["Irradiada: monstros raros + efetividade/raridade",
                 "Fenda: monstros raros + tamanho de grupo",
                 "Abismo ou Ritual: monstros raros/raridade (Ritual se quiser favores junto)"],
        why="Densidade + monstros raros + raridade e o que faz Divine/Chaos/Exalted cair; modificador aleatorio adicional e o topo."),
    OBJECTIVES[1]: dict(
        stone="Pedra 15, 6 mods: chance de pedra-guia 100%+ e efetividade 29%+",
        tablets=["Irradiada: quantidade de pedras-guia + efetividade",
                 "Irradiada: quantidade de pedras-guia + efetividade",
                 "Irradiada: quantidade de pedras-guia + efetividade"],
        why="3 Irradiadas em mapa de Montanha/Oceano e a meta para dropar tablet para vender."),
    OBJECTIVES[2]: dict(
        stone="Pedra do tier mais alto que voce termina sem morrer, tamanho de grupo alto",
        tablets=["Tablet com prefixo de experiencia + tamanho de grupo",
                 "Tablet com prefixo de experiencia + densidade",
                 "Tablet com prefixo de experiencia + densidade"],
        why="XP vem de densidade e de nao morrer; raridade importa menos aqui."),
    OBJECTIVES[3]: dict(
        stone="Pedra 15 com chance de pedra-guia 90%+ (numero principal)",
        tablets=["Irradiada: quantidade de pedras-guia (Cartographer)",
                 "Irradiada: quantidade de pedras-guia",
                 "Tablet barata com efetividade (nao gastar tablet cara so para sustentar)"],
        why="Chance de pedra na pedra + quantidade nas tablets mantem o estoque de pedras 15."),
    OBJECTIVES[4]: dict(
        stone="Pedra 15/16: raridade de itens alta, raridade dos monstros e monstros raros",
        tablets=["Irradiada: raridade + monstros raros",
                 "Fenda: monstros raros + raridade",
                 "Abismo: monstros raros + raridade"],
        why="Raridade empilhada (pedra + tablets + equipamento) e o que gera item raro vendavel; velocidade conta."),
    OBJECTIVES[5]: dict(
        stone="Pedra 15: tamanho de grupo e monstros raros para encher o circulo do altar",
        tablets=["Ritual: Freedom of Faith (unica; guardar para mapa buffado)",
                 "Ritual: rerrolagens adicionais",
                 "Ritual: rerrolagens adicionais + custo de tributo reduzido (sem presságios)"],
        why="Unico raro mirado sai do Ritual: Freedom of Faith + rerrolagens e custo menor; sem pressagios ocupando favores."),
    OBJECTIVES[6]: dict(
        stone="Pedra 15: tamanho de grupo e monstros raros",
        tablets=["Ritual: Freedom of Faith (unica)",
                 "Ritual: chance de pressagios",
                 "Ritual: tributo ou rerrolagem mais barata"],
        why="Mais tributo e mais rerrolagens = mais chance de favor caro/omen; termine os altares antes de gastar."),
    OBJECTIVES[7]: dict(
        stone="Pedra 15 em mapa aberto: tamanho de grupo e raridade altos",
        tablets=["Fenda: quantidade de Dadivas (barato: 3 iguais)",
                 "Fenda: quantidade de Dadivas",
                 "Fenda: quantidade de Dadivas (forte: Wraeclast Besieged + raros ao estabilizar)"],
        why="Fenda cresce com densidade; Wombgifts/Hiveblood sao o lucro direto da mecanica."),
    OBJECTIVES[8]: dict(
        stone="Pedra 15: efetividade, raridade dos monstros e quantidade",
        tablets=["Abismo: chance de Profundezas Abissais",
                 "Abismo: chance de Profundezas Abissais",
                 "Abismo: chance de Profundezas (forte: misturar raros adicionais)"],
        why="Profundezas e monstros raros do Abismo concentram o loot; cuidado com dano de caos."),
    OBJECTIVES[9]: dict(
        stone="Pedra 15: tamanho de grupo alto e clear rapido",
        tablets=["Delirio: pilhas de fragmentos maiores",
                 "Delirio: espelhos adicionais",
                 "Delirio: tamanho de grupo (barato: Clear Skies + 2 Delirio)"],
        why="Fragmentos do Simulacro pagam o farm; nao pare no meio da nevoa."),
    OBJECTIVES[10]: dict(
        stone="Pedra 15: tamanho de grupo, monstros raros e raridade altos",
        tablets=["Expedicao: Remanescente/Verisio/diarios",
                 "Expedicao: Remanescente/Verisio/diarios",
                 "Irradiada: modificador adicional, efetividade e monstros raros (Grand Expedition)"],
        why="Verisium e runas do Remnant pagam: Gasp + Fire + Ward = Scouring Flame; Verisium reforja armadura na Bigorna (Salvaguarda Runica). Nao detone sem conferir as runas."),
    OBJECTIVES[11]: dict(
        stone="Pedra rapida e sobrevivivel; nao precisa ser a mais forte em raridade",
        tablets=["Templo: chance de cristal adicional",
                 "Templo: chance de cristal adicional",
                 "Templo: chance de cristal adicional"],
        why="Templo Vaal concentra recompensa; nao gaste tablet de Templo em pedra fraca."),
    OBJECTIVES[12]: dict(
        stone="Pedra 15: efetividade alta que voce termina sem morrer",
        tablets=["Irradiada: efetividade/monstros raros",
                 "Irradiada: efetividade/monstros raros",
                 "Supervisor: quantidade de itens/pedras do chefe (3o slot)"],
        why="O lucro vem do chefe: se ele demora ou mata voce, o farm nao paga."),
}


def best_farm_combos_lines(objective=None, language="pt"):
    """Linhas da telinha Melhores combinacoes (todos os objetivos).

    O objetivo atual vem primeiro, marcado; os demais seguem na ordem
    dos chips. Texto de referencia meta, sem depender de copia.
    """
    order = list(OBJECTIVES)
    if objective in OBJECTIVES:
        order.remove(objective)
        order.insert(0, objective)
    lines = ["🏆 MELHORES COMBINAÇÕES DE FARM",
             "Meta da comunidade por objetivo: pedra ideal + 3 tablets.",
             "O objetivo escolhido nos chips vem primeiro.", ""]
    for obj in order:
        combo = BEST_FARM_COMBOS[obj]
        mark = "★ " if obj == objective else ""
        lines.append(f"{mark}{objective_text(obj, language)}")
        lines.append(f"   ◆ Pedra: {combo['stone']}")
        for i, tablet in enumerate(combo["tablets"], 1):
            lines.append(f"   {i}. {tablet}")
        lines.append(f"   Por que: {combo['why']}")
        lines.append("")
    if language == "en":
        lines[0] = "🏆 BEST FARM COMBINATIONS"
        lines[1] = "Community meta per objective: ideal waystone + 3 tablets."
        lines[2] = "The objective chosen in the chips comes first."
    return lines


META_TIPS = {
    OBJECTIVES[0]: [
        "Meta atual: pedra 15 com raridade/efetividade e tablets com efetividade, monstros raros e raridade.",
        "Tablet com modificador aleatorio adicional e a mais valiosa; confira preco antes de gastar.",
        "Se a pedra tiver 2 mods de perigo juntos, nao force: vender/rerrolar sai mais barato que morrer.",
    ],
    OBJECTIVES[1]: [
        "Meta atual: 3 Irradiadas em pedra 15 de 6 mods, mapas de Montanha/Oceano quando der.",
        "Busque chance de pedra-guia alta + efetividade na pedra; e isso que faz tablet cair.",
        "Delirium/Ritual/Abyss cheias e fracas: considere vender em vez de rerrolar.",
    ],
    OBJECTIVES[2]: [
        "XP: priorize tier alto, tamanho de grupo e densidade; raridade importa menos.",
        "Evite mod que mata voce: morte apaga o ganho de XP do mapa.",
    ],
    OBJECTIVES[3]: [
        "Sustentar pedras: chance de pedra-guia e o numero principal; mire 90%+.",
        "Efetividade ajuda, mas nao adianta se voce nao termina o mapa.",
    ],
    OBJECTIVES[4]: [
        "Item raro: raridade de itens (pedra + equipamento), raridade dos monstros, monstros raros e densidade.",
        "Pedra 15/16 com raridade alta e tablets de raridade/monstros raros/modificador adicional.",
        "Velocidade conta: mapa perfeito que voce demora demais rende menos que mapa bom e rapido.",
    ],
    OBJECTIVES[5]: [
        "Headhunter/Mageblood nao tem drop garantido: o caminho mirado e Ritual Tainted com Spreading Darkness (cintos/patuas/frascos).",
        "Use tablets de Ritual com tributo, rerrolagens e omens; Freedom of Faith dobra as rerrolagens.",
        "Guarde tributo sobrando para adiar o cinto quando ele aparecer; nao gaste tudo em item fraco.",
        "Pedra: tier 15, tamanho de grupo e monstros raros para encher o circulo do altar.",
        "Loteria paralela: Orbe da Chance em Cinto Pesado (Headhunter) e Cinto de Utilidade (Mageblood), com teto definido.",
    ],
    OBJECTIVES[6]: [
        "Altares: termine todos os altares antes de comprar/rerrolar, porque o tributo soma.",
        "Pedra com tamanho de grupo e monstros raros; tablet de Ritual com tributo, rerrolagens e omens.",
        "Sobra de tributo: ofereca para avancar Uma Audiencia com o Rei; Cabeca do Rei abre o Rito.",
        "Arraste grupos fortes para dentro do circulo antes de matar: eles voltam e dao mais tributo.",
    ],
    OBJECTIVES[7]: [
        "Fenda: densidade e tamanho de grupo primeiro; tablets de Fenda com monstros raros/raridade.",
        "Mapa aberto ajuda a Fenda crescer; evite mod que deixa voce lento ou mata rapido.",
    ],
    OBJECTIVES[8]: [
        "Abismo: tablets com abismos adicionais, monstros raros e efetividade.",
        "Pedra com raridade/densidade; cuidado com dano de caos se sua resistencia estiver baixa.",
    ],
    OBJECTIVES[9]: [
        "Delirio: densidade e velocidade; tablet com fragmentos do Simulacro e monstros raros.",
        "Nao pare no meio da neblina: mapa rapido e continuo rende mais.",
    ],
    OBJECTIVES[10]: [
        "Expedicao: confira recompensas e runas do Remnant antes de detonar (Gasp + Fire + Ward = Scouring Flame).",
        "Verisium soma na aba Farm com Ctrl+C; na Bigorna ele reforja armadura e da Salvaguarda Runica.",
        "Gema que cobra Salvaguarda Runica nao funciona com 0 de salvaguarda: reforce uma peca antes.",
        "Pedra com tamanho de grupo/monstros raros: mais monstros nas explosoes, mais Verisium.",
    ],
    OBJECTIVES[11]: [
        "Templo: guarde tablet de Templo para pedra forte e confira a recompensa antes de gastar.",
        "Raridade e monstros raros na pedra aumentam o retorno do Templo Vaal.",
    ],
    OBJECTIVES[12]: [
        "Overseer/Chefes: efetividade na pedra e recompensa do chefe na tablet.",
        "So rode se mata o chefe sem morrer; morte apaga o lucro do mapa.",
    ],
}


RECEITAS = {
    OBJECTIVES[0]: ("Moedas (Divine/Chaos/Exalted)",
        ["Pedra 15, 5-6 mods", "Raridade de itens e raridade dos monstros altas",
         "Efetividade 25%+ se a build aguenta", "Tablets: efetividade, monstros raros, raridade",
         "Evitar: 2 mods de perigo juntos"]),
    OBJECTIVES[1]: ("Tablets para vender",
        ["Pedra 15 de 6 mods (3 tablets)", "Chance de pedra-guia 90%+ e efetividade alta",
         "3 tablets Irradiadas com efetividade/raridade", "Mapas de Montanha/Oceano quando der",
         "Delirium/Ritual/Abyss cheias e fracas: vender em vez de rerrolar"]),
    OBJECTIVES[2]: ("XP",
        ["Tier alto que voce termina sem morrer", "Tamanho de grupo e densidade",
         "Tablets com experiencia/densidade", "Evitar mod que mata: morte apaga o XP"]),
    OBJECTIVES[3]: ("Sustentar pedras-guia",
        ["Chance de pedra-guia 90%+ e o numero principal", "Efetividade ajuda a cair pedra/tablet",
         "Tablet com quantidade de pedras-guia", "Nao gastar tablet cara so para sustentar"]),
    OBJECTIVES[4]: ("Itens raros para vender",
        ["Pedra 15/16: raridade de itens alta", "Raridade dos monstros + monstros raros + densidade",
         "Tablets: raridade, monstros raros, modificador adicional",
         "Raridade tambem no equipamento, sem quebrar a build",
         "Velocidade: mapa bom e rapido > mapa perfeito e lento"]),
    OBJECTIVES[5]: ("Únicos raros (Headhunter/Mageblood)",
        ["Caminho mirado: Ritual Tainted + Spreading Darkness (cintos/patuas/frascos)",
         "Tablets de Ritual: tributo, rerrolagens, omens; Freedom of Faith se tiver",
         "Pedra 15 com tamanho de grupo e monstros raros",
         "Guardar tributo para adiar o cinto quando aparecer",
         "Rite of the Nameless / Hour of the Nameless para Mageblood",
         "Loteria paralela com teto: Chance em Cinto Pesado e Cinto de Utilidade"]),
    OBJECTIVES[6]: ("Altares do Ritual",
        ["Tablets de Ritual: tributo, rerrolagens, omens",
         "Pedra com tamanho de grupo e monstros raros",
         "Terminar todos os altares antes de comprar/rerrolar",
         "Sobra de tributo: oferecer para Uma Audiencia com o Rei",
         "Cabeca do Rei abre o Rito em Caer Tarth"]),
    OBJECTIVES[7]: ("Fenda (Breach)",
        ["Tablets de Fenda com densidade/monstros raros", "Pedra com tamanho de grupo alto",
         "Mapa aberto ajuda a Fenda crescer", "Evitar mod que deixa voce lento"]),
    OBJECTIVES[8]: ("Abismo (Abyss)",
        ["Tablets com abismos adicionais", "Monstros raros, efetividade e raridade",
         "Cuidado com dano de caos se a resistencia estiver baixa"]),
    OBJECTIVES[9]: ("Delírio",
        ["Tablet com fragmentos do Simulacro", "Densidade e velocidade de clear",
         "Nao parar no meio da neblina"]),
    OBJECTIVES[10]: ("Expedição (Verisium/Remnant)",
        ["Tablets de Expedicao: Remnant adicional e mais Verisium",
         "Pedra com tamanho de grupo, monstros raros e raridade",
         "Remnant: conferir runas antes de detonar (Gasp + Fire + Ward = Scouring Flame)",
         "Verisium na Bigorna: reforjar armadura p/ Salvaguarda Runica",
         "Aviso: gema que cobra Salvaguarda nao atira com salvaguarda 0"]),
    OBJECTIVES[11]: ("Templo (Vaal)",
        ["Tablets de Templo em pedra forte", "Raridade, monstros raros e efetividade",
         "Conferir recompensa/sinalizadores antes de gastar"]),
    OBJECTIVES[12]: ("Overseer / Chefes",
        ["Tablets Overseer: recompensa do chefe", "Pedra com efetividade alta",
         "So rodar se mata o chefe sem morrer"]),
}


def _entry_when(entry):
    try:
        return datetime.fromisoformat(str(entry.get("when")))
    except Exception:
        return None


def filter_entries(entries, period, now=None):
    now = now or datetime.now()
    entries = list(entries or [])
    if period == "Última hora":
        return [e for e in entries if (_entry_when(e) or now) >= now - timedelta(hours=1)]
    if period == "Hoje":
        return [e for e in entries if (_entry_when(e) or now).date() == now.date()]
    if period == "Últimos 10 mapas":
        return entries[-10:]
    return entries


def farm_stats(entries, period="Por hora (tudo)", now=None,
               currency_values=None, divine_in_chaos=0, divine_in_exalted=0):
    sel = filter_entries(entries, period, now)
    minutes = sum(float(e.get("minutes") or 0) for e in sel)
    hours = minutes / 60 if minutes else 0
    out = {"period": period, "maps": len(sel), "minutes": minutes,
           "avg_minutes": (minutes / len(sel)) if sel else 0}
    for key in ("divine", "exalted", "chaos", "loot_divine", "cost_divine"):
        total = sum(float(e.get(key) or 0) for e in sel)
        out[key] = total
        out[key + "_per_hour"] = (total / hours) if hours else 0
        out[key + "_per_map"] = (total / len(sel)) if sel else 0
    # Lucro em Divine: Divine dropado + loot vendido (valor em Divine)
    # menos o custo do mapa (pedra/tablets, em Divine). Exalted/Chaos
    # ficam separados porque a cotacao muda e nao inventamos preco.
    out["profit_divine"] = out["divine"] + out["loot_divine"] - out["cost_divine"]
    out["profit_divine_per_hour"] = (out["profit_divine"] / hours) if hours else 0
    out["profit_divine_per_map"] = (out["profit_divine"] / len(sel)) if sel else 0
    out["best_profit_map"] = max(
        (float(e.get("divine") or 0) + float(e.get("loot_divine") or 0)
         - float(e.get("cost_divine") or 0) for e in sel), default=0)
    currencies = {}
    dynamic_labels = {}
    for e in sel:
        if isinstance(e.get("currency_labels"), dict):
            dynamic_labels.update(e["currency_labels"])
    all_keys = list(CURRENCY_KEYS) + [k for k in dynamic_labels
                                      if k not in CURRENCY_LABELS]
    for key in all_keys:
        total = sum(float((e.get("currencies") or {}).get(key) or 0)
                    if isinstance(e.get("currencies"), dict)
                    else float(e.get(key) or 0) for e in sel)
        if total:
            currencies[key] = {
                "label": CURRENCY_LABELS.get(key) or dynamic_labels.get(key, key),
                "total": total,
                "per_hour": (total / hours) if hours else 0,
                "per_map": (total / len(sel)) if sel else 0}
    out["currencies"] = currencies
    # Conversao automatica: reserva/cache entram por baixo e qualquer
    # valor informado (taxa buscada ou ajuste manual) vence.
    values = dict(DEFAULT_CURRENCY_VALUES_DIVINE)
    for key, value in (currency_values or {}).items():
        if parse_farm_number(value):
            values[key] = parse_farm_number(value)
    converted = sum(c["total"] * values.get(key, 0)
                    for key, c in currencies.items())
    out["converted_divine"] = converted
    out["converted_divine_per_hour"] = (converted / hours) if hours else 0
    out["converted_divine_per_map"] = (converted / len(sel)) if sel else 0
    chaos_rate = parse_farm_number(divine_in_chaos) or DEFAULT_DIVINE_IN_CHAOS
    exalted_rate = (parse_farm_number(divine_in_exalted)
                    or DEFAULT_DIVINE_IN_EXALTED)
    out["divine_in_chaos"] = chaos_rate
    out["divine_in_exalted"] = exalted_rate
    out["equivalent_chaos"] = converted * chaos_rate
    out["equivalent_exalted"] = converted * exalted_rate
    out["equivalent_chaos_per_hour"] = (out["equivalent_chaos"] / hours) if hours else 0
    out["equivalent_exalted_per_hour"] = (out["equivalent_exalted"] / hours) if hours else 0
    # Lucro total convertido: moedas convertidas + loot - custo.
    out["total_profit_divine"] = converted + out["loot_divine"] - out["cost_divine"]
    out["total_profit_divine_per_hour"] = (out["total_profit_divine"] / hours) if hours else 0
    out["total_profit_divine_per_map"] = (out["total_profit_divine"] / len(sel)) if sel else 0
    scores = [float(e["combo_score"]) for e in sel if e.get("combo_score") is not None]
    out["avg_combo_score"] = (sum(scores) / len(scores)) if scores else None
    out["best_divine_map"] = max((float(e.get("divine") or 0) for e in sel), default=0)
    by_objective = {}
    for e in sel:
        obj = e.get("objective") or "sem objetivo"
        bucket = by_objective.setdefault(obj, {"maps": 0, "minutes": 0.0, "divine": 0.0,
                                               "exalted": 0.0, "chaos": 0.0,
                                               "loot_divine": 0.0, "cost_divine": 0.0})
        bucket["maps"] += 1
        bucket["minutes"] += float(e.get("minutes") or 0)
        for key in ("divine", "exalted", "chaos", "loot_divine", "cost_divine"):
            bucket[key] += float(e.get(key) or 0)
    for bucket in by_objective.values():
        h = bucket["minutes"] / 60 if bucket["minutes"] else 0
        bucket["divine_per_hour"] = (bucket["divine"] / h) if h else 0
        bucket["profit_divine"] = (bucket["divine"] + bucket["loot_divine"]
                                   - bucket["cost_divine"])
        bucket["profit_divine_per_hour"] = (bucket["profit_divine"] / h) if h else 0
    out["by_objective"] = by_objective
    return out


def stats_texto(entries, period="Por hora (tudo)", now=None,
                currency_values=None, divine_in_chaos=0, divine_in_exalted=0):
    st = farm_stats(entries, period, now, currency_values,
                    divine_in_chaos, divine_in_exalted)
    if not st["maps"]:
        return ("MÉDIAS DO FARM - " + period + "\n\nNenhum mapa registrado nesse periodo.\n"
                "Depois de cada mapa, registre Divine/Exalted/Chaos e os minutos.")
    lines = [f"MÉDIAS DO FARM - {period}", "",
             f"Mapas: {st['maps']}  •  tempo total: {st['minutes']:.0f} min  •  "
             f"media: {st['avg_minutes']:.1f} min/mapa", "",
             f"Loot vendido: {st['loot_divine']:.2f} Divine  •  custo: {st['cost_divine']:.2f} Divine", "",
             f"💰 LUCRO: {st['profit_divine']:.2f} Divine  •  {st['profit_divine_per_hour']:.2f}/hora  •  {st['profit_divine_per_map']:.2f}/mapa",
             f"Melhor mapa: {st['best_profit_map']:.2f} Divine de lucro"]
    tracked = [k for k in CURRENCY_KEYS if k in st.get("currencies", {})]
    tracked += [k for k in st.get("currencies", {}) if k not in CURRENCY_LABELS]
    if tracked:
        lines += ["", f"🔁 Conversão das moedas: {st['converted_divine']:.2f} Divine"
                  f"  •  {st['converted_divine_per_hour']:.2f}/hora"
                  f"  •  {st['converted_divine_per_map']:.2f}/mapa"]
        if st["equivalent_chaos"]:
            lines.append(f"   equivale a {st['equivalent_chaos']:.0f} Chaos"
                         f"  •  {st['equivalent_chaos_per_hour']:.1f}/hora")
        if st["equivalent_exalted"]:
            lines.append(f"   equivale a {st['equivalent_exalted']:.1f} Exalted"
                         f"  •  {st['equivalent_exalted_per_hour']:.2f}/hora")
        lines.append(f"💰 Lucro total convertido: {st['total_profit_divine']:.2f} Divine"
                     f"  •  {st['total_profit_divine_per_hour']:.2f}/hora"
                     f"  •  {st['total_profit_divine_per_map']:.2f}/mapa")
        lines.append("Taxas automáticas do poe.ninja (reserva offline se não houver rede); moeda sem taxa conhecida não entra na conversão.")
        lines += ["", "Moedas farmadas:"]
        for key in tracked:
            c = st["currencies"][key]
            lines.append(f"  • {c['label']}: {c['total']:.0f} total  •  "
                         f"{c['per_hour']:.2f}/hora  •  {c['per_map']:.2f}/mapa")
    if st["avg_combo_score"] is not None:
        lines.append(f"Nota media das combinacoes: {st['avg_combo_score']:.0f}/100")
    if len(st["by_objective"]) > 1 or st["maps"] > 1:
        lines += ["", "Por objetivo:"]
        for obj, b in sorted(st["by_objective"].items(),
                             key=lambda kv: kv[1]["profit_divine_per_hour"], reverse=True):
            lines.append(f"  • {obj}: {b['maps']} mapa(s), lucro {b['profit_divine_per_hour']:.2f} Divine/hora, "
                         f"{b['exalted']:.0f} Exalted, {b['chaos']:.0f} Chaos")
    lines += ["", "Leitura: compare o lucro Divine/hora entre objetivos para saber qual farm esta pagando melhor para voce."]
    return "\n".join(lines)




def parse_farm_number(value):
    """Numero digitado (aceita virgula) -> float >= 0; vazio/invalido -> 0."""
    try:
        return max(0.0, float(str(value or "").strip().replace(",", ".") or 0))
    except Exception:
        return 0.0


def currency_value_divine(key, label=None, values=None, values_by_name=None):
    """Valor de 1 unidade em Divine: taxa buscada, reserva ou nome."""
    values = values or {}
    if parse_farm_number(values.get(key)):
        return parse_farm_number(values.get(key))
    if label and values_by_name:
        value = parse_farm_number(values_by_name.get(norm(label)))
        if value:
            return value
    return DEFAULT_CURRENCY_VALUES_DIVINE.get(key, 0.0)


def parse_poe_ninja_currency_rates(payloads, league=""):
    """Respostas do poe.ninja -> taxas em Divine + Divine/Chaos/Exalted.

    Cada overview traz lines[].primaryValue na moeda base da liga
    (core.primary) e core.rates = quantas de cada outra moeda 1 unidade
    da base compra. Convertendo pela base, a conta vale mesmo se a base
    mudar de Divine para Exalted/Chaos.
    """
    if isinstance(payloads, dict):
        payloads = list(payloads.values())
    label_to_key = {norm(label): key for key, label in CURRENCY_TYPES}
    values = {}
    values_by_name = {}
    divine_in_chaos = 0.0
    divine_in_exalted = 0.0
    for payload in payloads or []:
        if not isinstance(payload, dict):
            continue
        core = payload.get("core") or {}
        primary = str(core.get("primary") or "divine").lower()
        rates = core.get("rates") or {}

        def per_primary(currency):
            if currency == primary:
                return 1.0
            return parse_farm_number(rates.get(currency))

        divine_per_primary = per_primary("divine")
        if not divine_per_primary:
            continue
        if per_primary("chaos"):
            divine_in_chaos = per_primary("chaos") / divine_per_primary
        if per_primary("exalted"):
            divine_in_exalted = per_primary("exalted") / divine_per_primary
        items = payload.get("items") or core.get("items") or []
        if isinstance(items, dict):
            items = [{"id": k, **(v if isinstance(v, dict) else {"name": v})}
                     for k, v in items.items()]
        name_by_id = {}
        for item in items or []:
            if isinstance(item, dict) and item.get("id") is not None:
                name_by_id[str(item["id"])] = str(
                    item.get("name") or item.get("detailsId") or "")
        for line in payload.get("lines") or []:
            if not isinstance(line, dict):
                continue
            primary_value = parse_farm_number(line.get("primaryValue"))
            if not primary_value:
                continue
            value_divine = primary_value * divine_per_primary
            line_id = str(line.get("id") or "")
            name = (line.get("name") or name_by_id.get(line_id)
                    or line.get("detailsId") or line_id)
            name = str(name).replace("-", " ").strip()
            if name:
                values_by_name[norm(name)] = value_divine
            key = label_to_key.get(norm(name))
            if key:
                values[key] = value_divine
            elif line_id in CURRENCY_LABELS:
                values[line_id] = value_divine
    if not values:
        return None
    values.setdefault("divine", 1.0)
    return {
        "league": league,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "values": values,
        "values_by_name": values_by_name,
        "divine_in_chaos": divine_in_chaos or DEFAULT_DIVINE_IN_CHAOS,
        "divine_in_exalted": divine_in_exalted or DEFAULT_DIVINE_IN_EXALTED,
        "source": "poe.ninja",
    }


def fetch_currency_rates(fetch_json=None):
    """Busca taxas atuais da liga vigente no poe.ninja (1x, com cache)."""
    fetch = fetch_json or fetch_json_url
    leagues = fetch(POE_NINJA_LEAGUES_API)
    league = ""
    if isinstance(leagues, list) and leagues:
        first = leagues[0] if isinstance(leagues[0], dict) else {}
        league = str(first.get("id") or first.get("name") or "")
    if not league:
        league = "Conquerors of Wraeclast"
    from urllib.parse import quote
    payloads = []
    for rate_type in POE_NINJA_RATE_TYPES:
        url = (f"{POE_NINJA_OVERVIEW_API}?league={quote(league)}"
               f"&type={quote(rate_type)}")
        try:
            payloads.append(fetch(url))
        except Exception:
            if rate_type == "Currency":
                raise
    return parse_poe_ninja_currency_rates(payloads, league=league)


def currency_rates_stale(cache, max_age_seconds=3600, now=None):
    """True se nao ha cache de taxas ou ele passou de 1 hora."""
    if not isinstance(cache, dict) or not cache.get("values"):
        return True
    try:
        fetched = datetime.fromisoformat(str(cache.get("fetched_at")))
    except Exception:
        return True
    return ((now or datetime.now()) - fetched).total_seconds() > max_age_seconds


def make_farm_entry(objective, minutes=0, divine=0, exalted=0, chaos=0,
                    loot_divine=0, cost_divine=0, combo_score=None, when=None,
                    currencies=None, currency_labels=None):
    """Registro de um mapa para a calculadora de farm."""
    entry = {
        "when": (when or datetime.now()).isoformat(timespec="seconds"),
        "objective": objective or OBJECTIVES[0],
        "minutes": round(parse_farm_number(minutes), 2),
        "divine": parse_farm_number(divine),
        "exalted": parse_farm_number(exalted),
        "chaos": parse_farm_number(chaos),
        "loot_divine": parse_farm_number(loot_divine),
        "cost_divine": parse_farm_number(cost_divine),
    }
    tracked = {}
    labels = {}
    for key, value in (currencies or {}).items():
        amount = parse_farm_number(value)
        if amount:
            tracked[key] = amount
            if key not in CURRENCY_LABELS:
                labels[key] = str((currency_labels or {}).get(key) or key)
    for key in ("divine", "exalted", "chaos"):
        if entry[key] and key not in tracked:
            tracked[key] = entry[key]
        elif key in tracked:
            entry[key] = tracked[key]
    entry["currencies"] = tracked
    if labels:
        entry["currency_labels"] = labels
    if combo_score is not None:
        entry["combo_score"] = combo_score
    entry["profit_divine"] = (entry["divine"] + entry["loot_divine"]
                              - entry["cost_divine"])
    return entry


def format_duration(seconds):
    seconds = max(0, int(seconds or 0))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def price_hint(result):
    """Faixa qualitativa de preco: nao inventa valor de mercado, so sinaliza conferir."""
    if result.get("kind") != "tablet":
        return None
    score = result["score"]
    if score >= 90:
        return "PREÇO: tablet top - confira o preco antes de rodar, pode valer bem"
    if score >= 80:
        return "PREÇO: tablet forte - vale conferir preco, pode render venda boa"
    if score >= 65:
        return "PREÇO: tablet boa para rodar; venda so se o preco estiver alto"
    if score >= 45:
        return "PREÇO: tablet comum - rode ou venda barato, sem perder tempo"
    return "PREÇO: tablet fraca - rerrolar/guardar tende a valer mais que vender"


def compare_texto(a, b):
    if not a or not b:
        return "Copie e analise dois itens do mesmo tipo primeiro (Ctrl+C + F9 em cada um)."
    winner, loser = (a, b) if a["score"] >= b["score"] else (b, a)
    lines = ["COMPARAÇÃO LADO A LADO", "",
             f"A) {a['title']} - {a['score']}/100 - {a['verdict']}",
             f"B) {b['title']} - {b['score']}/100 - {b['verdict']}", "",
             f"Vencedora: {winner['title']} (+{winner['score'] - loser['score']} pontos)", "",
             "Pontos bons da vencedora:"]
    lines += [f"  + {x}" for x in winner.get("reasons", [])] or ["  nenhum destaque"]
    if winner.get("warnings"):
        lines += ["", "Cuidado mesmo na vencedora:"] + [f"  ! {x}" for x in winner["warnings"]]
    lines += ["", "Ordem: rode a vencedora primeiro; a outra guarda, rerrola ou vende."]
    return "\n".join(lines)


def queue_texto(items, objective, limit=10):
    stones = sorted([i for i in items if i.get("kind") == "waystone"],
                    key=lambda i: i["score"], reverse=True)
    tablets = sorted([i for i in items if i.get("kind") == "tablet"],
                     key=lambda i: i["score"], reverse=True)
    if not stones:
        return ("FILA DA NOITE\n\nNenhuma pedra no lote ainda. Ligue 'F9 adiciona ao lote', "
                "copie suas pedras/tablets com Ctrl+C e aperte F9 em cada uma.")
    lines = [f"FILA DA NOITE - {objective}", "Ordem sugerida dos proximos mapas:", ""]
    used = 0
    for idx, stone in enumerate(stones[:limit], 1):
        slots = stone.get("slots", 1)
        group = tablets[used:used + slots]
        used += len(group)
        combo = analyze_combo([stone] + group, objective)
        score = combo["score"] if combo else stone["score"]
        lines.append(f"{idx}. {stone['title']} ({stone['score']}/100) + "
                     f"{len(group)} tablet(s) = combinação {score}/100")
        for t in group:
            lines.append(f"     - {t['title']} ({t['score']}/100)")
        if len(group) < slots:
            lines.append(f"     ! faltam {slots - len(group)} tablet(s) para encher essa pedra")
    if used < len(tablets):
        lines += ["", f"Sobram {len(tablets) - used} tablet(s) fora da fila: guardar ou vender."]
    return "\n".join(lines)


def summary_texto(entries, period, objective, goal_divine=0):
    lines = ["RESUMO DA SESSÃO - MESTRE FARM", f"Objetivo atual: {objective}", "",
             stats_texto(entries, period)]
    if goal_divine:
        st = farm_stats(entries, "Hoje")
        falta = max(0.0, float(goal_divine) - st["divine"])
        lines += ["", f"Meta de hoje: {float(goal_divine):.0f} Divine - feito {st['divine']:.0f}, faltam {falta:.0f}"]
    lines += ["", "Gerado pelo Mestre Farm Overlay (ferramenta de fa, sem automacao)."]
    return "\n".join(lines)


def ranking_texto(items, top_n, objective):
    top_n = max(1, int(top_n or 5))
    lines = [f"RANKING DO LOTE - {objective}", f"Mostrando as {top_n} melhores de cada tipo.", ""]
    for kind, titulo in [("waystone", "PEDRAS-GUIA"), ("tablet", "TABLETS")]:
        group = sorted([i for i in items if i.get("kind") == kind],
                       key=lambda i: i["score"], reverse=True)
        lines.append(f"{titulo} ({len(group)} copiadas)")
        if not group:
            lines.append("  nenhuma ainda: Ctrl+C no item e F9 com o lote ligado")
        for idx, item in enumerate(group, 1):
            mark = "★" if idx <= top_n else " "
            lines.append(f"{mark} {idx}. {item['title']} - {item['score']}/100 - {item['verdict']}")
            if idx == top_n and len(group) > top_n:
                lines.append("  ----- corte: acima sao as escolhidas -----")
        lines.append("")
    lines.append("Dica: rode as ★ primeiro; as de baixo voce guarda, rerrola ou vende.")
    return "\n".join(lines)


def receita_texto(objective):
    title, lines = RECEITAS[objective]
    return "RECEITA IDEAL - " + title + "\n\n" + "\n".join("• " + x for x in lines) + \
           "\n\nDepois copie sua pedra/tablet com Ctrl+C e aperte F9 para comparar com a receita."



# ----------------------------- Atualizações (GitHub Releases) -----------------------------
def parse_version(text):
    """'v1.13.0' -> (1, 13, 0); inválido -> ()."""
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", str(text or ""))
    if not m:
        return ()
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))


def is_newer_version(candidate, current=APP_VERSION):
    c, cur = parse_version(candidate), parse_version(current)
    return bool(c) and bool(cur) and c > cur


def pick_update_asset(assets):
    """Escolhe o ZIP de atualização da release (preferência: *atualizacao*.zip)."""
    zips = [a for a in (assets or [])
            if str(a.get("name", "")).lower().endswith(".zip")
            and a.get("browser_download_url")]
    for a in zips:
        if "atualiza" in norm(a.get("name", "")):
            return a
    return zips[0] if zips else None


def release_update_info(release, current=APP_VERSION):
    """Dict da API do GitHub -> info de atualização ou None se já atual."""
    if not isinstance(release, dict):
        return None
    tag = release.get("tag_name") or release.get("name") or ""
    if not is_newer_version(tag, current):
        return None
    asset = pick_update_asset(release.get("assets"))
    if not asset:
        return None
    return {"version": ".".join(str(x) for x in parse_version(tag)),
            "tag": tag, "asset_name": asset.get("name"),
            "download_url": asset.get("browser_download_url"),
            "notes": (release.get("body") or "").strip()}


def _powershell_json(url):
    """GET JSON via PowerShell (TLS do Windows; runtime embutido não tem _ssl)."""
    import subprocess
    cmd = ("$ProgressPreference='SilentlyContinue'; "
           f"Invoke-RestMethod -Uri '{url}' -Headers @{{'User-Agent'='MestreFarm'}} "
           "| ConvertTo-Json -Depth 8 -Compress")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                         capture_output=True, text=True, timeout=30,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if out.returncode != 0 or not out.stdout.strip():
        raise RuntimeError((out.stderr or "sem resposta").strip()[:200])
    return json.loads(out.stdout)


def fetch_json_url(url):
    """GET JSON (urllib; no Windows sem _ssl, PowerShell com TLS)."""
    try:
        import urllib.request
        req = urllib.request.Request(
            url, headers={"User-Agent": "MestreFarm/1.29 (+github.com/"
                          "mestre-farm-poe2/mestre-farm-overlay)",
                          "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        if sys.platform.startswith("win"):
            return _powershell_json(url)
        raise


def fetch_latest_release(url=GITHUB_RELEASES_API):
    return fetch_json_url(url)


def check_for_update(current=APP_VERSION, fetch=None):
    """Retorna info da versão nova ou None (sem atualização / sem rede)."""
    try:
        release = (fetch or fetch_latest_release)()
    except Exception:
        return None
    return release_update_info(release, current)


def download_file(url, dest):
    try:
        import urllib.request
        req = urllib.request.Request(url, headers={"User-Agent": "MestreFarm"})
        with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                f.write(chunk)
        return dest
    except Exception:
        if not sys.platform.startswith("win"):
            raise
    import subprocess
    cmd = ("$ProgressPreference='SilentlyContinue'; "
           f"Invoke-WebRequest -Uri '{url}' -OutFile '{dest}' "
           "-Headers @{'User-Agent'='MestreFarm'}")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                         capture_output=True, text=True, timeout=120,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if out.returncode != 0 or not os.path.isfile(dest):
        raise RuntimeError((out.stderr or "download falhou").strip()[:200])
    return dest


def apply_update_zip(zip_path, target_script=None):
    """Aplica o ZIP de atualização: troca só mestre_farm_overlay.py, com backup.

    Aceita o script em app/mestre_farm_overlay.py ou na raiz do ZIP.
    Retorna o caminho do backup. Levanta ValueError se o ZIP não servir.
    """
    import shutil
    import zipfile
    target = target_script or os.path.abspath(__file__)
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        member = next((n for n in names
                       if n.replace("\\", "/").endswith("app/mestre_farm_overlay.py")), None)
        if member is None:
            member = next((n for n in names
                           if os.path.basename(n) == "mestre_farm_overlay.py"), None)
        if member is None:
            raise ValueError("ZIP sem mestre_farm_overlay.py")
        data = z.read(member)
    if b"Mestre Farm" not in data[:2000]:
        raise ValueError("arquivo do ZIP não parece o Mestre Farm")
    backup = target + ".bak"
    if os.path.isfile(target):
        shutil.copy2(target, backup)
    tmp = target + ".novo"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, target)
    return backup


# ----------------------------- Interface (overlay) -----------------------------
def load_settings():
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_settings(data):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_log():
    try:
        with open(LOG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_log(entries):
    try:
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
    except Exception:
        pass



# ----------------------------- Interface v1.7 -----------------------------
_PT_FIXES = [
    ("NAO RODAR", "NÃO RODAR"), ("combinacao", "combinação"), ("Combinacao", "Combinação"),
    ("COMBINACAO", "COMBINAÇÃO"), ("preco", "preço"), ("PRECO", "PREÇO"),
    ("nao ", "não "), ("Nao ", "Não "), ("voce", "você"), ("Voce", "Você"),
    ("mecanica", "mecânica"), ("resistencia", "resistência"), ("resistencias", "resistências"),
    ("recuperacao", "recuperação"), ("efetividade", "efetividade"), ("aleatorio", "aleatório"),
    ("aleatorios", "aleatórios"), ("magicos", "mágicos"), ("experiencia", "experiência"),
    ("baus", "baús"), ("dadiva", "dádiva"), ("pressagios", "presságios"), ("fe:", "fé:"),
    ("Delirio", "Delírio"), ("delirio", "delírio"), ("unico", "único"), ("unicos", "únicos"),
    ("Unicos", "Únicos"), ("circulo", "círculo"), ("numero", "número"), ("tambem", "também"),
    ("patuas", "patuás"), ("Audiencia", "Audiência"), ("Cabeca", "Cabeça"),
    ("media", "média"), ("medias", "médias"), ("MEDIAS", "MÉDIAS"), ("periodo", "período"),
    ("sessao", "sessão"), ("SESSAO", "SESSÃO"), ("automacao", "automação"), ("fa,", "fã,"),
    ("proximos", "próximos"), ("ultimos", "últimos"), ("Ultimo", "Último"),
    ("critico", "crítico"), ("chao", "chão"), ("rapido", "rápido"), ("rapidos", "rápidos"),
    ("conjuracao", "conjuração"), ("maldição", "maldição"), ("so ", "só "), ("esta ", "está "),
    ("estao", "estão"), ("sao ", "são "), ("bonus", "bônus"), ("tier", "nível"),
    ("rerrolagens", "rerrolagens"), ("ofereca", "ofereça"), ("avancar", "avançar"),
    ("comecou", "começou"), ("Comecou", "Começou"), ("seguranca", "segurança"),
    ("Seguranca", "Segurança"), ("memoria", "memória"), ("area de transferencia", "área de transferência"),
    ("botao", "botão"), ("analise", "análise"), ("varias", "várias"), ("opcao", "opção"),
    ("Tablets", "Tábuas"), ("Tablet", "Tábua"), ("tablets", "tábuas"), ("tablet", "tábua"),
    ("Freedom of Faith", "Liberdade da Fé"), ("Wraeclast Besieged", "Wraeclast Sitiada"),
    ("Clear Skies", "Céu Limpo"), ("Grand Expedition", "Grande Expedição"),
    ("Scouring Flame", "Chama Expurgadora"), ("Gasp + Fire + Ward", "Suspiro + Fogo + Proteção"),
    ("Wombgifts", "Dádivas"), ("Wombgift", "Dádiva"), ("Hiveblood", "Sangue da Colmeia"),
    ("Remnant de Verisium", "Remanescente de Verísio"), ("Remnant", "Remanescente"),
    ("Verisium", "Verísio"), ("Overseer", "Supervisor"), ("omens", "presságios"),
    ("Expedicao", "Expedição"), ("expedicao", "expedição"), ("Delirium", "Delírio"),
    ("Breach", "Fenda"), ("Abyss", "Abismo"), ("Salvaguarda Runica", "Salvaguarda Rúnica"),
    ("explosoes", "explosões"), ("Dadivas", "Dádivas"), ("pressagios", "presságios"),
    ("Unico", "Único"), ("unica", "única"), ("buffado", "fortalecido"),
]


def pt(text):
    """Acentua textos do motor (que roda sem acentos por dentro) só na exibição."""
    out = str(text)
    for a, b in _PT_FIXES:
        out = out.replace(a, b)
    return out



# Imagenzinha da pedra-guia (referencia enviada pelo Rafael), embutida.
STONE_PNG_B64 = (
    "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"
    "j0vIAAAAAElFTkSuQmCC"
)

# Icone final escolhido por Rafael (realista do meio de cima, XV em destaque).
ICON_PNG_B64 = (
    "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"
)


def stone_tier(raw):
    n = norm(raw)
    tier = first_number([r"waystone\s*\(tier\s*(\d+)\)", r"pedra-guia\s*\(nivel\s*(\d+)\)",
                         r"tier\s*(\d+)", r"nivel\s*(\d+)\s*\)"], n)
    return int(tier) if tier else 0


def roman(num):
    table = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = ""
    for value, glyph in table:
        while num >= value:
            out += glyph
            num -= value
    return out or "?"


def stone_attributes(raw):
    """Nome, nivel e linhas de atributos da pedra copiada (para hover/clique)."""
    lines = [ln.strip() for ln in (raw or "").splitlines() if ln.strip()]
    skip_prefix = ("item class:", "classe do item:", "rarity:", "raridade:")
    body = [ln for ln in lines if not norm(ln).startswith(skip_prefix)
            and set(ln) != {"-"}]
    name = body[0] if body else "Pedra-guia"
    tier = stone_tier(raw)
    attrs = []
    for ln in body[1:]:
        if re.search(r"waystone\s*\(tier|pedra-guia\s*\(nivel", norm(ln)):
            continue
        if "map device" in norm(ln) or "dispositivo de mapas" in norm(ln):
            continue
        attrs.append(ln)
    return {"name": name, "tier": tier, "roman": roman(tier), "attrs": attrs}


TOOLTIP_PT = [
    ("Monster Level:", "Nível dos Monstros:"),
    ("Revives Available:", "Renascimentos Disponíveis:"),
    ("Item Rarity:", "Raridade de Itens:"),
    ("Pack Size:", "Tamanho dos Grupos:"),
    ("Monster Rarity:", "Raridade dos Monstros:"),
    ("Monster Effectiveness:", "Efetividade dos Monstros:"),
    ("Waystone Drop Chance:", "Chance de Pedra-Guia:"),
    ("Item Level:", "Nível do Item:"),
    ("Corrupted", "Corrompido"),
]


def tooltip_line(line):
    out = line
    for en, pt_ in TOOLTIP_PT:
        out = out.replace(en, pt_)
    return out.replace(" (augmented)", "").replace(" (aumentado)", "")


def main():
    import base64
    import tkinter as tk
    from tkinter import messagebox

    _settings0 = load_settings()
    theme_name = os.environ.get("MESTRE_THEME") or _settings0.get("theme") or DEFAULT_THEME
    if theme_name not in THEMES:
        theme_name = DEFAULT_THEME
    THEME = THEMES[theme_name]
    BG, PANEL, PANEL2 = THEME["bg"], THEME["panel"], THEME["panel2"]
    GOLD, CREAM, MUTED = THEME["accent"], THEME["cream"], THEME["muted"]
    BORDER, BAR, BTN = THEME["border"], THEME["bar"], THEME["btn"]
    BTN_ACTIVE, TAB_BG, TAB_ACTIVE = THEME["btn_active"], THEME["tab_bg"], THEME["tab_active"]
    ACCENT_LIGHT, TIP_BG = THEME["accent_light"], THEME["tip"]
    ROW_SEL, SCORE_FG, BALL_BG = THEME["row_sel"], THEME["score_fg"], THEME["ball"]
    GREEN, AMBER, RED = "#7fc96b", "#e8c84a", "#e06c5a"
    INTERMEDIATE = SCORE_COLORS["intermediaria"]
    FONT = "Segoe UI"
    KEY = "#010203"  # cor-chave de transparencia no Windows
    SLOTS = 10

    root = tk.Tk()
    root.title("Mestre Farm")
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.configure(bg=KEY)
    try:
        root.attributes("-transparentcolor", KEY)
    except Exception:
        pass
    root.geometry("64x64+40+40")

    capture = StoneCapture(SLOTS)
    capture_tablets = StoneCapture(SLOTS, kind="tablet")
    settings = load_settings()
    saved_objective = settings.get("objective")
    if saved_objective == "Moedas (Divine/Exalted)":
        saved_objective = OBJECTIVES[0]
    clipboard_gate = ClipboardGate()
    state = {"selected": None, "panel_open": False,
             "objective": saved_objective if saved_objective in OBJECTIVES else OBJECTIVES[0],
             "profile": settings.get("profile") if settings.get("profile") in PROFILES else PROFILES[0],
             "archetype": settings.get("archetype") if settings.get("archetype") in ARCHETYPES else "Genérico",
             "ranked": [], "ranked_tablets": [], "tab": "◆ Pedras",
             "selected_tablet": None, "update": None, "update_busy": False,
             "farm_period": settings.get("farm_period") if settings.get("farm_period") in PERIODS else PERIODS[0],
             "farm_entries": load_log(), "farm_view": "moedas",
             "timer_running": False, "timer_started": None, "timer_elapsed": 0,
             "mode": settings.get("view_mode") if settings.get("view_mode") in VIEW_MODES else "uma",
             "language": os.environ.get("MESTRE_DEMO_LANG") if os.environ.get("MESTRE_DEMO_LANG") in LANGUAGES else (settings.get("language") if settings.get("language") in LANGUAGES else "pt"),
             "mechanic": MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) if MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) in MECHANICS else "Geral",
             "goal": GOAL_ALIASES.get(settings.get("goal"), settings.get("goal")) if GOAL_ALIASES.get(settings.get("goal"), settings.get("goal")) in [g for g, _i in mechanic_goals(MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) if MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) in MECHANICS else "Geral")] else mechanic_goals(MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) if MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) in MECHANICS else "Geral")[0][0],
             "map_type": settings.get("map_type") if settings.get("map_type") in mechanic_map_types(MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) if MECHANIC_ALIASES.get(settings.get("mechanic"), settings.get("mechanic")) in MECHANICS else "Geral") else "Mapa normal",
             "last_single": None}
    def T(text):
        return tr(text, state["language"])
    try:
        stone_img = tk.PhotoImage(data=STONE_PNG_B64)
        stone_small = stone_img.subsample(2, 2)  # 64 -> 32px
    except Exception:
        stone_img = stone_small = None
    try:
        icon_img = tk.PhotoImage(data=ICON_PNG_B64)
        root.iconphoto(True, icon_img)
    except Exception:
        icon_img = None

    # ---------- icone pequeno arrastavel ----------
    icon = tk.Canvas(root, width=64, height=64, bg=KEY, highlightthickness=0, cursor="hand2")
    icon.pack(fill="both", expand=True)
    drag = {"x": 0, "y": 0, "moved": False}

    def draw_icon():
        icon.delete("all")
        ring = GREEN if capture.complete else GOLD
        if icon_img is not None:
            icon.create_image(32, 32, image=icon_img)
            icon.create_oval(2, 2, 62, 62, outline=ring, width=2)
        else:
            icon.create_oval(3, 3, 61, 61, fill=BAR, outline=ring, width=3)
            icon.create_text(32, 24, text="XV", fill=GOLD, font=(FONT, 13, "bold"))
        icon.create_rectangle(14, 48, 50, 62, fill=BAR, outline=ring, width=1)
        icon.create_text(32, 55, text=f"{capture.count}◆{capture_tablets.count}",
                         fill=GREEN if capture.complete else CREAM,
                         font=(FONT, 9, "bold"))
        if state.get("update"):
            icon.create_oval(46, 2, 62, 18, fill="#e06c5a", outline="#ffffff", width=2)
            icon.create_text(54, 10, text="⬆", fill="#ffffff", font=(FONT, 9, "bold"))


    # ---------- pop-up de nota ao Ctrl+C (sem abrir a telinha) ----------
    popup = tk.Toplevel(root)
    popup.overrideredirect(True)
    popup.attributes("-topmost", True)
    popup.configure(bg=PANEL, highlightbackground=BORDER, highlightthickness=2)
    popup.withdraw()
    popup_inner = tk.Frame(popup, bg=PANEL, padx=10, pady=8)
    popup_inner.pack(fill="both", expand=True)
    popup_score = tk.Label(popup_inner, text="—", width=5, bg=PANEL, fg=MUTED,
                           font=(FONT, 20, "bold"), padx=6, pady=8)
    popup_score.pack(side="left", padx=(0, 10))
    popup_side = tk.Frame(popup_inner, bg=PANEL)
    popup_side.pack(side="left", fill="both", expand=True)
    popup_headline = tk.Label(popup_side, text="", bg=PANEL, fg=CREAM,
                              anchor="w", font=(FONT, 12, "bold"))
    popup_headline.pack(fill="x")
    popup_name = tk.Label(popup_side, text="", bg=PANEL, fg=CREAM, anchor="w",
                          justify="left", wraplength=230, font=(FONT, 10, "bold"))
    popup_name.pack(fill="x", pady=(2, 0))
    popup_direction = tk.Label(popup_side, text="", bg=PANEL, fg=MUTED,
                               anchor="w", justify="left", wraplength=230,
                               font=(FONT, 9))
    popup_direction.pack(fill="x", pady=(2, 0))
    popup_state = {"after": None, "kind": None}

    def hide_popup():
        if popup_state["after"] is not None:
            try:
                root.after_cancel(popup_state["after"])
            except Exception:
                pass
            popup_state["after"] = None
        popup.withdraw()

    def show_popup(raw, kind):
        """Notificacao rapida ao Ctrl+C: nota + cor da faixa + boa/ruim.

        Aparece ao lado do icone mesmo com a telinha fechada, nao rouba
        o foco do jogo e some sozinha (novo Ctrl+C troca o conteudo e
        reinicia o tempo). Clicar no pop-up abre a telinha.
        """
        popup_state["kind"] = kind
        item = analyze_item(raw, state["objective"], state["profile"],
                            state["archetype"])
        note = popup_notification(item, state["objective"], state["language"])
        color = note["color"]
        popup.configure(highlightbackground=color)
        popup_score.configure(text=str(note["score"]), bg=color, fg=SCORE_FG)
        popup_headline.configure(text=note["condition"], fg=color)
        popup_name.configure(text=note["title"])
        direction = note["direction"]
        suggestions = item.get("suggestions") or []
        if suggestions:
            direction += "\n💡 " + suggestions[0]
        popup_direction.configure(text=direction)
        popup.update_idletasks()
        width = max(300, popup.winfo_reqwidth())
        height = popup.winfo_reqheight()
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = root.winfo_x() + 72
        if x + width > screen_w - 8:
            x = root.winfo_x() - width - 8
        x = max(8, min(x, screen_w - width - 8))
        y = max(8, min(root.winfo_y(), screen_h - height - 8))
        popup.geometry(f"{width}x{height}+{x}+{y}")
        popup.deiconify()
        popup.lift()
        popup.attributes("-topmost", True)
        if popup_state["after"] is not None:
            try:
                root.after_cancel(popup_state["after"])
            except Exception:
                pass
        duration = 60000 if os.environ.get("MESTRE_DEMO_POPUP") else note["duration_ms"]
        popup_state["after"] = root.after(duration, hide_popup)
        return note

    def _popup_click(_event=None):
        kind = popup_state.get("kind")
        hide_popup()
        toggle_panel(True)
        if kind == "currency":
            show_tab("💰 Farm")
            show_farm_view("moedas")
        elif state["mode"] == "uma":
            show_tab("🎯 Uma por uma")

    for _wd in (popup, popup_inner, popup_score, popup_side,
                popup_headline, popup_name, popup_direction):
        _wd.bind("<Button-1>", _popup_click)

    # ---------- telinha compacta ----------
    panel = tk.Toplevel(root)
    panel.title("Mestre Farm — Pedras")
    panel.overrideredirect(True)
    panel.attributes("-topmost", True)
    panel.configure(bg=BG, highlightbackground=BORDER, highlightthickness=1)
    panel.geometry("460x812+116+20")
    panel.withdraw()

    bar = tk.Frame(panel, bg=BAR)
    bar.pack(fill="x")
    title = tk.Label(bar, text="⚒ MESTRE FARM", bg=BAR, fg=GOLD,
                     font=(FONT, 10, "bold"), padx=8, pady=3)
    title.pack(side="left")
    def quit_app():
        """Fecha o aplicativo inteiro (ícone + telinha)."""
        try:
            save_settings(settings)
        except Exception:
            pass
        root.destroy()

    # X fecha o app. O "—" só esconde a telinha (ícone fica).
    close_btn = tk.Button(bar, text="✕", command=quit_app,
                          bg="#8c2f26", fg="#ffffff", relief="flat", cursor="hand2",
                          activebackground="#b03a2e", activeforeground="#ffffff",
                          font=(FONT, 10, "bold"), padx=7, pady=1)
    close_btn.pack(side="right", padx=(2, 5), pady=3)
    hide_btn = tk.Button(bar, text="—", command=lambda: toggle_panel(False),
                         bg=BTN, fg=GOLD, relief="flat", cursor="hand2",
                         activebackground=BTN_ACTIVE, font=(FONT, 9, "bold"),
                         padx=7, pady=1)
    panel_max = {"on": False, "geometry": "460x812+116+20"}
    def toggle_maximize():
        """Maximiza/restaura a telinha; o conteudo se adapta organizado."""
        if panel_max["on"]:
            panel.geometry(panel_max["geometry"])
            panel_max["on"] = False
            maximize_btn.configure(text="⛶")
        else:
            panel_max["geometry"] = panel.geometry()
            width = max(460, panel.winfo_screenwidth() - 24)
            height = max(812, panel.winfo_screenheight() - 48)
            panel.geometry(f"{width}x{height}+12+12")
            panel_max["on"] = True
            maximize_btn.configure(text="🗗")
        panel.lift(); panel.attributes("-topmost", True)
    maximize_btn = tk.Button(bar, text="⛶", command=toggle_maximize,
                             bg=BTN, fg=GOLD, relief="flat", cursor="hand2",
                             activebackground=BTN_ACTIVE,
                             font=(FONT, 10, "bold"), padx=7, pady=1)
    maximize_btn.pack(side="right", padx=2, pady=3)
    hide_btn.pack(side="right", padx=2, pady=3)
    options_btn = tk.Button(bar, text="⚙", bg=BTN, fg=GOLD, relief="flat",
                            cursor="hand2", activebackground=BTN_ACTIVE,
                            font=(FONT, 10, "bold"), padx=7, pady=1,
                            command=lambda: show_tab("⚙ Opções"))
    options_btn.pack(side="right", padx=2, pady=3)
    # Botão Atualizar: cor dourada de antes e só aparece quando há
    # atualização disponível (ver _draw_update_btn).
    update_btn = tk.Button(bar, text="⬆ Atualizar", bg="#b7791f", fg="#ffffff",
                           relief="flat", cursor="hand2", bd=0,
                           activebackground=BTN_ACTIVE,
                           activeforeground="#ffffff",
                           font=(FONT, 9, "bold"), padx=9, pady=3)
    # Versãozinha simples: só o número, pequeno e sem destaque colorido.
    layout_lbl = tk.Label(bar, text=f"v{APP_VERSION}", bg=BAR, fg=MUTED,
                          font=(FONT, 8), padx=4, pady=4)
    layout_lbl.pack(side="right")

    tabbar = tk.Frame(panel, bg=TAB_BG, highlightbackground=BORDER, highlightthickness=1)
    tabbar.pack(side="bottom", fill="x", padx=10, pady=(0, 8))
    tab_btns = {}
    # Abas de baixo: so estas cinco.
    for name, label in (("🎯 Uma por uma", "🎯 Uma por uma"),
                        ("◆ Pedras", "◆ Pedras"),
                        ("▦ Tablets", "▦ Tábuas"),
                        ("🧩 Combinação", "🧩 Combo"),
                        ("💰 Farm", "💰 Farm")):
        b = tk.Button(tabbar, text=label, relief="flat", cursor="hand2",
                      activebackground=BTN_ACTIVE, activeforeground=ACCENT_LIGHT,
                      font=(FONT, 8, "bold"), padx=1, pady=5)
        b.pack(side="left", expand=True, fill="x", padx=2, pady=2)
        tab_btns[name] = b

    content = tk.Frame(panel, bg=BG, padx=10, pady=7)
    content.pack(fill="both", expand=True)

    # Topo (titulo + objetivos + modo + status): some na aba Farm/moedas,
    # onde so interessa a calculadora.
    top_frame = tk.Frame(content, bg=BG)
    top_frame.pack(fill="x")
    msg = tk.Label(top_frame, text="Copie as pedras que você tem na sua bag",
                   bg=BG, fg=CREAM, anchor="w", justify="left", wraplength=430,
                   font=(FONT, 11, "bold"))
    msg.pack(fill="x")

    # Categorias v2: 1) mecanica, 2) objetivo mais comum primeiro,
    # mantendo cores/padrao dos chips ja implementados.
    objective_head = tk.Label(top_frame, text="1) MECÂNICA", bg=BG, fg=GOLD,
             anchor="w", font=(FONT, 9, "bold"))
    objective_head.pack(fill="x", pady=(6, 2))
    objective_var = tk.StringVar(value=state["objective"])
    mechanic_btns = {}
    for _i, _mech in enumerate(MECHANICS):
        if _i % 4 == 0:
            mech_row = tk.Frame(top_frame, bg=BG)
            mech_row.pack(fill="x", pady=(0, 4))
        _color = CHIP_COLORS[_i % len(CHIP_COLORS)]
        b = tk.Button(mech_row, text=_mech, relief="flat", cursor="hand2",
                      activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                      font=(FONT, 9, "bold"), padx=4, pady=4,
                      command=lambda m=_mech: set_mechanic(m))
        b.pack(side="left", expand=True, fill="x", padx=(0 if _i % 4 == 0 else 4, 0))
        mechanic_btns[_mech] = (b, _color)
    goal_head = tk.Label(top_frame, text="2) O QUE FARMAR", bg=BG, fg=GOLD,
             anchor="w", font=(FONT, 9, "bold"))
    goal_head.pack(fill="x", pady=(2, 2))
    goal_frame = tk.Frame(top_frame, bg=BG)
    goal_frame.pack(fill="x")
    goal_btns = {}
    # 3) Combinacao mais comum: faixa compacta (pequena como a parte de
    # baixo da foto aprovada), 3 tabuas reais lado a lado, nome pequenininho.
    map_head = tk.Label(top_frame, text="3) TIPO DE MAPA", bg=BG, fg=GOLD,
             anchor="w", font=(FONT, 9, "bold"))
    map_head.pack(fill="x", pady=(2, 2))
    map_frame = tk.Frame(top_frame, bg=BG)
    map_frame.pack(fill="x")
    map_btns = {}
    combo_head = tk.Label(top_frame, text="4) COMBINAÇÃO MAIS COMUM", bg=BG, fg=GOLD,
             anchor="w", font=(FONT, 8, "bold"))
    combo_head.pack(fill="x", pady=(4, 1))
    common_frame = tk.Frame(top_frame, bg=PANEL, highlightbackground=BORDER,
                            highlightthickness=1, padx=6, pady=3)
    common_frame.pack(fill="x")
    _tablet_imgs = {}
    def _tablet_img(key):
        if key not in _tablet_imgs:
            try:
                _tablet_imgs[key] = tk.PhotoImage(data=TABLET_IMAGES_B64[key])
            except Exception:
                _tablet_imgs[key] = None
        return _tablet_imgs[key]
    def draw_common_combo():
        for child in common_frame.winfo_children():
            child.destroy()
        en = state["language"] == "en"
        row = tk.Frame(common_frame, bg=PANEL)
        row.pack(fill="x")
        for i, (key, detail_pt, detail_en) in enumerate(
                common_tablet_combo(state["mechanic"], state["goal"], state["map_type"])):
            if i:
                tk.Label(row, text="+", bg=PANEL, fg=GOLD,
                         font=(FONT, 11, "bold")).pack(side="left", padx=1)
            cell = tk.Frame(row, bg=PANEL)
            cell.pack(side="left", expand=True)
            img = _tablet_img(key)
            tk.Label(cell, image=img, bg=PANEL).pack()
            tk.Label(cell, text=TABLET_NAMES[key][1 if en else 0], bg=PANEL,
                     fg=CREAM, font=(FONT, 7, "bold")).pack()
            tk.Label(cell, text=detail_en if en else detail_pt, bg=PANEL,
                     fg=MUTED, font=(FONT, 6)).pack()
        tk.Label(common_frame, bg=PANEL, fg=CREAM, anchor="w",
                 justify="left", wraplength=430, font=(FONT, 7),
                 text=common_stone_text(state["mechanic"], state["goal"],
                                        state["language"], state["map_type"])).pack(fill="x", pady=(2, 0))

    def draw_chips():
        for mech, (b, color) in mechanic_btns.items():
            active = state["mechanic"] == mech
            b.configure(bg=color if active else BTN,
                        fg="#14100a" if active else color,
                        text=MECHANICS_EN[mech] if state["language"] == "en" else mech)
        for goal, (b, color) in goal_btns.items():
            active = state["goal"] == goal
            b.configure(bg=color if active else BTN,
                        fg="#14100a" if active else color,
                        text=GOALS_EN.get(goal, goal) if state["language"] == "en" else goal)
        for map_type, (b, color) in map_btns.items():
            active = state["map_type"] == map_type
            b.configure(bg=color if active else BTN,
                        fg="#14100a" if active else color,
                        text=MAP_TYPES_EN.get(map_type, map_type) if state["language"] == "en" else map_type)
        draw_common_combo()

    def build_map_chips():
        # So os tipos da mecanica escolhida: Expedicao so Expedicao,
        # Abismo so Abismo, e assim sucessivamente.
        for child in map_frame.winfo_children():
            child.destroy()
        map_btns.clear()
        if state["map_type"] not in mechanic_map_types(state["mechanic"]):
            state["map_type"] = "Mapa normal"
        for _i, map_type in enumerate(mechanic_map_types(state["mechanic"])):
            color = CHIP_COLORS[(_i + 5) % len(CHIP_COLORS)]
            b = tk.Button(map_frame, text=map_type, relief="flat", cursor="hand2",
                          activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                          font=(FONT, 9, "bold"), padx=4, pady=4,
                          command=lambda m=map_type: set_map_type(m))
            b.pack(side="left", expand=True, fill="x", padx=(0 if _i == 0 else 4, 0))
            map_btns[map_type] = (b, color)

    def set_map_type(map_type):
        state["map_type"] = map_type
        settings["map_type"] = map_type
        save_settings(settings)
        draw_chips()
        refresh(f"Farm: {farm_label(state['mechanic'], state['goal'])} · {map_type}. Combinação do tipo de mapa abaixo.")

    def build_goal_chips():
        for child in goal_frame.winfo_children():
            child.destroy()
        goal_btns.clear()
        for _i, (goal, obj_idx) in enumerate(mechanic_goals(state["mechanic"])):
            if _i % 3 == 0:
                row = tk.Frame(goal_frame, bg=BG)
                row.pack(fill="x", pady=(0, 4))
            color = CHIP_COLORS[(_i + 2) % len(CHIP_COLORS)]
            b = tk.Button(row, text=goal, relief="flat", cursor="hand2",
                          activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                          font=(FONT, 9, "bold"), padx=4, pady=4,
                          command=lambda g=goal, o=OBJECTIVES[obj_idx]: set_goal(g, o))
            b.pack(side="left", expand=True, fill="x", padx=(0 if _i % 3 == 0 else 4, 0))
            goal_btns[goal] = (b, color)
        draw_chips()

    def set_goal(goal, objective):
        state["goal"] = goal
        settings["mechanic"] = state["mechanic"]
        settings["goal"] = goal
        save_settings(settings)
        if objective_var.get() == objective:
            draw_chips()
            refresh(f"Farm: {farm_label(state['mechanic'], goal)}. Pedras e tábuas reordenadas — melhor em cima.")
        else:
            objective_var.set(objective)

    def set_mechanic(mechanic):
        state["mechanic"] = mechanic
        state["map_type"] = "Mapa normal"
        settings["map_type"] = state["map_type"]
        build_map_chips()
        goal, obj_idx = mechanic_goals(mechanic)[0]
        build_goal_chips()
        set_goal(goal, OBJECTIVES[obj_idx])

    build_map_chips()
    build_goal_chips()

    # Modo de visualizacao: uma por uma ou 10 pedras.
    mode_row = tk.Frame(top_frame, bg=BG)
    mode_row.pack(fill="x", pady=(2, 0))
    mode_head = tk.Label(mode_row, text="MODO", bg=BG, fg=GOLD, font=(FONT, 9, "bold"), padx=2)
    mode_head.pack(side="left")
    mode_btns = {}
    for _mode, _label in (("uma", "🎯 Uma por uma"), ("dez", "● 10 pedras")):
        _b = tk.Button(mode_row, text=_label, relief="flat", cursor="hand2",
                       activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                       font=(FONT, 10, "bold"), padx=10, pady=4,
                       command=lambda m=_mode: set_mode(m))
        _b.pack(side="left", expand=True, fill="x", padx=3)
        mode_btns[_mode] = _b

    def draw_mode_btns():
        for _mode, _b in mode_btns.items():
            _active = state["mode"] == _mode
            _b.configure(bg=GOLD if _active else BTN,
                         fg="#14100a" if _active else GOLD)

    counter = tk.Label(top_frame, text=f"0/{SLOTS} pedras", bg=BG, fg=GOLD,
                       anchor="w", font=(FONT, 11, "bold"))
    status = tk.Label(top_frame, text="Ctrl+C numa pedra: ela entra já ordenada.",
                      bg=BG, fg=MUTED, anchor="w", justify="left", wraplength=430,
                      font=(FONT, 9))
    status.pack(fill="x", pady=(4, 1))

    # Layout C: grade 5x2 de pedras grandes + tablets embaixo.
    stones_head = tk.Label(content, bg=BG, fg=GOLD, anchor="w",
                           font=(FONT, 10, "bold"),
                           text="10 PEDRAS — melhor → pior "
                                "(esq. p/ dir., cima p/ baixo)")
    stones_head.pack(fill="x", pady=(5, 2))
    stones_frame = tk.Frame(content, bg=BG)
    stones_frame.pack(fill="x")
    tablets_head = tk.Label(content, bg=BG, fg=GOLD, anchor="w",
                            font=(FONT, 10, "bold"),
                            text="TÁBUAS — melhores primeiro, com a pedra indicada")
    tablets_head.pack(fill="x", pady=(6, 2))
    tablets_frame = tk.Frame(content, bg=BG)
    tablets_frame.pack(fill="x")
    options_frame = tk.Frame(content, bg=BG)

    # Modo uma por uma: pontuacao em tamanho normal a esquerda e, ao lado,
    # nome + veredito + legenda com as caracteristicas (por que e boa/ruim).
    single_frame = tk.Frame(content, bg=PANEL, highlightbackground=BORDER,
                            highlightthickness=1, padx=12, pady=12)
    single_top = tk.Frame(single_frame, bg=PANEL)
    single_top.pack(fill="x")
    single_score = tk.Label(single_top, text="—", width=6, bg=PANEL, fg=MUTED,
                            font=(FONT, 18, "bold"), padx=6, pady=8)
    single_score.pack(side="left", padx=(0, 12))
    single_side = tk.Frame(single_top, bg=PANEL)
    single_side.pack(side="left", fill="x", expand=True)
    single_name = tk.Label(single_side, text="Copie uma pedra ou tábua com Ctrl+C",
                           bg=PANEL, fg=CREAM, anchor="w", justify="left",
                           wraplength=270, font=(FONT, 12, "bold"))
    single_name.pack(fill="x")
    single_headline = tk.Label(single_side, text="", bg=PANEL, fg=MUTED,
                               anchor="w", wraplength=270, justify="left", font=(FONT, 14, "bold"))
    single_headline.pack(fill="x", pady=(2, 0))
    single_direction = tk.Label(single_side, text="", bg=PANEL, fg=MUTED,
                                anchor="w", justify="left", wraplength=270,
                                font=(FONT, 11, "bold"))
    single_direction.pack(fill="x", pady=(2, 0))
    single_gauge = tk.Canvas(single_frame, width=410, height=34, bg=PANEL,
                             highlightthickness=0)
    single_gauge.pack(fill="x", pady=(10, 2))
    single_legend = tk.Label(single_frame, text="", bg=PANEL, fg=CREAM,
                             anchor="w", justify="left", wraplength=410,
                             font=(FONT, 11))
    single_legend.pack(fill="x", pady=(4, 0))
    single_next = tk.Label(single_frame, bg=PANEL, fg=MUTED, anchor="w",
                           justify="left", wraplength=410, font=(FONT, 10),
                           text="Copie a próxima pedra ou tábua com Ctrl+C.")
    single_next.pack(fill="x", pady=(8, 0))

    # Aba Combinação: gera a melhor pedra + tablets entre as copiadas.
    combo_frame = tk.Frame(content, bg=PANEL, highlightbackground=BORDER,
                           highlightthickness=1, padx=12, pady=12)
    combo_intro = tk.Label(combo_frame,
             text="1) Copie a pedra desejada com Ctrl+C.\n"
                  "2) Escolha a mecânica e o objetivo nos chips acima.\n"
                  "3) Copie as tábuas e gere as melhores para essa pedra.",
             bg=PANEL, fg=MUTED, anchor="w", justify="left",
             wraplength=410, font=(FONT, 9))
    combo_intro.pack(fill="x", pady=(0, 6))
    combo_btn = tk.Button(combo_frame, text="🧩 Gerar melhor combinação",
                          bg=GOLD, fg="#14100a", relief="flat", cursor="hand2",
                          activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                          font=(FONT, 12, "bold"), padx=12, pady=6)
    combo_btn.pack(fill="x")
    combo_result = tk.Label(combo_frame, text="", bg=PANEL, fg=CREAM,
                            anchor="nw", justify="left", wraplength=410,
                            font=(FONT, 10))
    combo_result.pack(fill="x", pady=(10, 0))
    best_btn = tk.Button(combo_frame, text="🏆 Melhores combinações",
                         bg=BTN, fg=GOLD, relief="flat", cursor="hand2",
                         activebackground=BTN_ACTIVE,
                         font=(FONT, 10, "bold"), padx=10, pady=5,
                         command=lambda: show_tab("🏆 Melhores"))
    best_btn.pack(fill="x", pady=(10, 0))

    # Aba Melhores: telinha de referencia com a combinacao meta de cada
    # objetivo (pedra ideal + 3 tablets), rolavel.
    best_frame = tk.Frame(content, bg=PANEL, highlightbackground=BORDER,
                          highlightthickness=1, padx=8, pady=8)
    best_scroll = tk.Scrollbar(best_frame, orient="vertical")
    best_text = tk.Text(best_frame, bg=PANEL, fg=CREAM, relief="flat",
                        wrap="word", font=(FONT, 10), height=17,
                        yscrollcommand=best_scroll.set, padx=6, pady=4)
    best_scroll.configure(command=best_text.yview)
    best_scroll.pack(side="right", fill="y")
    best_text.pack(side="left", fill="both", expand=True)
    best_text.configure(state="disabled")

    def draw_best_combos():
        lines = best_farm_combos_lines(state["objective"], state["language"])
        best_text.configure(state="normal")
        best_text.delete("1.0", "end")
        best_text.insert("1.0", "\n".join(lines))
        best_text.configure(state="disabled")
        best_text.yview_moveto(0)


    # Aba Farm: calculadora de farm no mapa. Primeira tela: Moedas lucro,
    # com todas as moedas e quantidade farmada; Ctrl+C soma automatico,
    # sem caixinha para marcar.
    farm_frame = tk.Frame(content, bg=PANEL, highlightbackground=BORDER,
                          highlightthickness=1, padx=8, pady=8)
    farm_sub_row = tk.Frame(farm_frame, bg=PANEL)
    farm_sub_row.pack(fill="x")
    farm_sub_btns = {}
    for _view, _label in (("moedas", "💰 Moedas lucro"), ("medias", "📊 Médias")):
        _b = tk.Button(farm_sub_row, text=_label, relief="flat", cursor="hand2",
                       activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                       font=(FONT, 10, "bold"), padx=8, pady=4,
                       command=lambda v=_view: show_farm_view(v))
        _b.pack(side="left", expand=True, fill="x", padx=2)
        farm_sub_btns[_view] = _b
    timer_row = tk.Frame(farm_frame, bg=PANEL)
    timer_row.pack(fill="x", pady=(6, 2))
    timer_lbl = tk.Label(timer_row, text="⏱ 00:00", bg=PANEL, fg=GOLD,
                         font=(FONT, 15, "bold"))
    timer_lbl.pack(side="left", padx=(2, 6))
    timer_btn = tk.Button(timer_row, text="▶ Iniciar mapa", relief="flat",
                          cursor="hand2", bg=GOLD, fg="#14100a",
                          activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                          font=(FONT, 9, "bold"), padx=8, pady=4)
    timer_btn.pack(side="left", expand=True, fill="x", padx=2)
    timer_reset_btn = tk.Button(timer_row, text="↻ Zerar", relief="flat",
                                cursor="hand2", bg=BTN, fg=GOLD,
                                activebackground=BTN_ACTIVE,
                                font=(FONT, 9, "bold"), padx=8, pady=4)
    timer_reset_btn.pack(side="left", padx=2)
    tk.Label(timer_row, text="min:", bg=PANEL, fg=MUTED,
             font=(FONT, 9, "bold")).pack(side="left", padx=(4, 2))
    farm_minutes_var = tk.StringVar(value="")
    tk.Entry(timer_row, textvariable=farm_minutes_var, width=5, bg=BTN,
             fg=CREAM, insertbackground=CREAM, relief="flat",
             font=(FONT, 10, "bold"), justify="center").pack(side="left")

    moedas_frame = tk.Frame(farm_frame, bg=PANEL)
    tk.Label(moedas_frame,
             text="Ctrl+C numa moeda soma a pilha aqui: só aparecem as moedas "
                  "copiadas, com nome e quantidade. A mesma pilha soma "
                  "uma unica vez: Ctrl+C repetido nela nao soma de novo.",
             bg=PANEL, fg=MUTED, anchor="w", justify="left", wraplength=410,
             font=(FONT, 8)).pack(fill="x", pady=(2, 4))
    search_row = tk.Frame(moedas_frame, bg=PANEL)
    search_row.pack(fill="x", pady=(0, 4))
    tk.Label(search_row, text="🔎", bg=PANEL, fg=GOLD,
             font=(FONT, 11, "bold")).pack(side="left", padx=(2, 4))
    currency_search_var = tk.StringVar(value="")
    currency_search_entry = tk.Entry(
        search_row, textvariable=currency_search_var, bg=BTN, fg=CREAM,
        insertbackground=CREAM, relief="flat", font=(FONT, 10))
    currency_search_entry.pack(side="left", expand=True, fill="x", ipady=3)
    search_hint = tk.Label(search_row, text="pesquisar moeda",
                           bg=PANEL, fg=MUTED, font=(FONT, 8))
    search_hint.pack(side="left", padx=(6, 2))
    moedas_head = tk.Frame(moedas_frame, bg=PANEL)
    moedas_head.pack(fill="x")
    tk.Label(moedas_head, text="moeda · Ctrl+C soma automático", bg=PANEL, fg=GOLD,
             anchor="w", font=(FONT, 8, "bold")).pack(side="left", expand=True, fill="x")
    tk.Label(moedas_head, text="qtd.", bg=PANEL, fg=GOLD, width=7,
             font=(FONT, 8, "bold")).pack(side="left")
    total_row = tk.Frame(moedas_frame, bg=PANEL)
    total_row.pack(side="bottom", fill="x", pady=(6, 2))
    total_lbl = tk.Label(total_row, text="Total: 0 Divine · 0 Chaos · 0 Exalted", bg=PANEL,
                         fg=GOLD, anchor="w", justify="left", wraplength=420,
                         font=(FONT, 12, "bold"))
    total_lbl.pack(fill="x")
    moedas_canvas = tk.Canvas(moedas_frame, bg=PANEL, highlightthickness=0,
                              height=175)
    moedas_scroll = tk.Scrollbar(moedas_frame, orient="vertical",
                                 command=moedas_canvas.yview)
    moedas_canvas.configure(yscrollcommand=moedas_scroll.set)
    moedas_scroll.pack(side="right", fill="y")
    moedas_canvas.pack(side="left", fill="both", expand=True)
    moedas_inner = tk.Frame(moedas_canvas, bg=PANEL)
    moedas_win = moedas_canvas.create_window((0, 0), window=moedas_inner,
                                             anchor="nw")
    def _moedas_resize(_e=None):
        moedas_canvas.configure(scrollregion=moedas_canvas.bbox("all"))
        moedas_canvas.itemconfigure(moedas_win, width=moedas_canvas.winfo_width())
    moedas_inner.bind("<Configure>", _moedas_resize)
    moedas_canvas.bind("<Configure>", _moedas_resize)
    def _moedas_wheel(event):
        moedas_canvas.yview_scroll(int(-event.delta / 120) or (-1 if event.delta > 0 else 1), "units")
    moedas_canvas.bind("<MouseWheel>", _moedas_wheel)
    currency_values_saved = settings.get("currency_values_divine") or {}
    # Taxas automaticas: cache do poe.ninja se houver; senao reserva.
    # Valor manual antigo so entra em moeda sem taxa conhecida.
    currency_rates = settings.get("currency_rates_cache") or {}
    if not isinstance(currency_rates, dict):
        currency_rates = {}
    currency_rate_values = dict(DEFAULT_CURRENCY_VALUES_DIVINE)
    currency_rate_values.update({
        k: parse_farm_number(v) for k, v in
        (currency_rates.get("values") or {}).items()
        if parse_farm_number(v)})
    currency_rate_names = {
        norm(k): parse_farm_number(v) for k, v in
        (currency_rates.get("values_by_name") or {}).items()
        if parse_farm_number(v)}
    for _k, _v in currency_values_saved.items():
        if _k not in currency_rate_values and parse_farm_number(_v):
            currency_rate_values[_k] = parse_farm_number(_v)
    farm_currency_vars = {}
    farm_currency_rows = {}
    farm_currency_labels = {}
    currency_capture = CurrencyCapture()
    dynamic_saved = settings.get("farm_currency_labels") or {}
    if isinstance(dynamic_saved, dict):
        farm_currency_labels.update({str(k): str(v) for k, v in dynamic_saved.items()})
    for _entry in state.get("farm_entries", []):
        if isinstance(_entry.get("currency_labels"), dict):
            farm_currency_labels.update(_entry["currency_labels"])

    moedas_empty = tk.Label(
        moedas_inner, bg=PANEL, fg=MUTED, anchor="w", justify="left",
        wraplength=400, font=(FONT, 9),
        text="Nenhuma moeda ainda. Copie moedas com Ctrl+C na bag: "
             "só aparecem aqui as copiadas, com nome e quantidade.")
    moedas_empty.pack(fill="x", pady=6)

    def add_currency_row(key, label):
        # Sem lista fixa: a linha so nasce quando a moeda e copiada.
        if key in farm_currency_vars:
            return farm_currency_vars[key]
        moedas_empty.pack_forget()
        row = tk.Frame(moedas_inner, bg=PANEL)
        row.pack(fill="x", pady=1)
        qty_var = tk.StringVar(value="")
        _rate = currency_value_divine(key, label, currency_rate_values,
                                      currency_rate_names)
        default_value = f"{_rate:g}" if _rate else ""
        value_var = tk.StringVar(value=default_value)
        name_lbl = tk.Label(row, text=label, bg=PANEL, fg=CREAM,
                            font=(FONT, 9), anchor="w")
        name_lbl.pack(side="left", expand=True, fill="x")
        name_lbl.bind("<MouseWheel>", _moedas_wheel)
        tk.Entry(row, textvariable=qty_var, width=7, bg=BTN, fg=CREAM,
                 insertbackground=CREAM, relief="flat", justify="center",
                 font=(FONT, 9, "bold")).pack(side="left", padx=2)
        qty_var.trace_add("write", lambda *_a: draw_currency_total())
        farm_currency_vars[key] = (qty_var, value_var)
        farm_currency_rows[key] = row
        if key not in CURRENCY_LABELS:
            farm_currency_labels[key] = label
        return farm_currency_vars[key]

    def clear_currency_rows():
        """Some com as linhas: volta a mostrar so o que for copiado."""
        for row in farm_currency_rows.values():
            row.destroy()
        farm_currency_rows.clear()
        farm_currency_vars.clear()
        moedas_empty.pack(fill="x", pady=6)
        _moedas_resize()
        draw_currency_total()

    def filter_currency_rows(*_args):
        """Pesquisa de moeda especifica: filtra a lista pelo nome."""
        term = norm(currency_search_var.get()).strip()
        shown = 0
        for key, row in farm_currency_rows.items():
            label = CURRENCY_LABELS.get(key) or farm_currency_labels.get(key, key)
            match = (not term or term in norm(label) or term in norm(key)
                     or term in norm(label.replace("Orb", "Orbe")))
            if match:
                row.pack(fill="x", pady=1)
                shown += 1
            else:
                row.pack_forget()
        search_hint.configure(
            text=f"{shown} moeda(s)" if term else "pesquisar moeda")
        _moedas_resize()
        moedas_canvas.yview_moveto(0)

    currency_search_var.trace_add("write", filter_currency_rows)
    rates_row = tk.Frame(farm_frame, bg=PANEL)
    rates_row.pack(fill="x", pady=(6, 2))
    tk.Label(rates_row, text="Taxas automáticas · 1 Divine =", bg=PANEL, fg=GOLD,
             font=(FONT, 9, "bold")).pack(side="left")
    divine_chaos_var = tk.StringVar(value=f"{parse_farm_number(currency_rates.get('divine_in_chaos')) or parse_farm_number(settings.get('divine_in_chaos')) or DEFAULT_DIVINE_IN_CHAOS:g}")
    divine_exalted_var = tk.StringVar(value=f"{parse_farm_number(currency_rates.get('divine_in_exalted')) or parse_farm_number(settings.get('divine_in_exalted')) or DEFAULT_DIVINE_IN_EXALTED:g}")
    tk.Entry(rates_row, textvariable=divine_chaos_var, width=6, bg=BTN,
             fg=CREAM, insertbackground=CREAM, relief="flat", justify="center",
             font=(FONT, 9, "bold")).pack(side="left", padx=2)
    tk.Label(rates_row, text="Chaos ·", bg=PANEL, fg=MUTED,
             font=(FONT, 9)).pack(side="left")
    tk.Entry(rates_row, textvariable=divine_exalted_var, width=6, bg=BTN,
             fg=CREAM, insertbackground=CREAM, relief="flat", justify="center",
             font=(FONT, 9, "bold")).pack(side="left", padx=2)
    tk.Label(rates_row, text="Exalted", bg=PANEL, fg=MUTED,
             font=(FONT, 9)).pack(side="left")
    rates_status = tk.Label(
        farm_frame, bg=PANEL, fg=MUTED, anchor="w", justify="left",
        wraplength=420, font=(FONT, 8),
        text=("Taxas do poe.ninja salvas; atualiza sozinho de hora em hora."
              if currency_rates.get("values") else
              "Conversão automática com taxas de reserva; atualiza do "
              "poe.ninja de hora em hora."))
    rates_status.pack(fill="x", pady=(0, 2))
    def draw_currency_total(*_args):
        """Soma e converte automatico: total Divine/Chaos/Exalted."""
        total_div = 0.0
        sem_valor = 0
        counts = {"divine": 0.0, "chaos": 0.0, "exalted": 0.0}
        for key, (qty_var, value_var) in farm_currency_vars.items():
            qty = parse_farm_number(qty_var.get())
            if not qty:
                continue
            if key in counts:
                counts[key] += qty
            label = CURRENCY_LABELS.get(key) or farm_currency_labels.get(key)
            value = (parse_farm_number(value_var.get())
                     or currency_value_divine(key, label,
                                              currency_rate_values,
                                              currency_rate_names))
            if value:
                total_div += qty * value
            else:
                sem_valor += 1
        chaos_rate = (parse_farm_number(divine_chaos_var.get())
                      or DEFAULT_DIVINE_IN_CHAOS)
        exalted_rate = (parse_farm_number(divine_exalted_var.get())
                        or DEFAULT_DIVINE_IN_EXALTED)
        extra = " · moeda sem taxa fora" if sem_valor else ""
        total_lbl.configure(text=(
            f"Total: {total_div:.2f} Divine · "
            f"{total_div * chaos_rate:.1f} Chaos · "
            f"{total_div * exalted_rate:.0f} Exalted{extra}\n"
            f"Copiado: {counts['divine']:g} Divine · "
            f"{counts['chaos']:g} Chaos · {counts['exalted']:g} Exalted"))

    divine_chaos_var.trace_add("write", draw_currency_total)
    divine_exalted_var.trace_add("write", draw_currency_total)
    draw_currency_total()

    def apply_currency_rates(rates):
        """Taxas novas do poe.ninja: soma/converte tudo de novo."""
        if not rates or not rates.get("values"):
            rates_status.configure(
                text="Sem rede para taxas novas: usando reserva/cache.")
            return
        currency_rates.clear(); currency_rates.update(rates)
        currency_rate_values.update({
            k: parse_farm_number(v) for k, v in rates["values"].items()
            if parse_farm_number(v)})
        currency_rate_names.update({
            norm(k): parse_farm_number(v)
            for k, v in (rates.get("values_by_name") or {}).items()
            if parse_farm_number(v)})
        for key, (_qty_var, value_var) in farm_currency_vars.items():
            label = CURRENCY_LABELS.get(key) or farm_currency_labels.get(key)
            value = currency_value_divine(key, label, currency_rate_values,
                                          currency_rate_names)
            if value:
                value_var.set(f"{value:g}")
        divine_chaos_var.set(f"{rates['divine_in_chaos']:g}")
        divine_exalted_var.set(f"{rates['divine_in_exalted']:g}")
        rates_status.configure(text=(
            f"Taxas automáticas do poe.ninja · {rates.get('league') or 'liga atual'}"
            f" · 1 Divine = {rates['divine_in_chaos']:.1f} Chaos = "
            f"{rates['divine_in_exalted']:.0f} Exalted."))
        save_farm_currency_settings()
        draw_currency_total()

    def refresh_currency_rates():
        """Busca taxas em segundo plano, no maximo de hora em hora."""
        if os.environ.get("MESTRE_DEMO"):
            return
        if not currency_rates_stale(currency_rates):
            root.after(60 * 60 * 1000, refresh_currency_rates)
            return
        def _work():
            try:
                rates = fetch_currency_rates()
            except Exception:
                rates = None
            root.after(0, lambda: apply_currency_rates(rates))
        import threading
        threading.Thread(target=_work, daemon=True).start()
        root.after(60 * 60 * 1000, refresh_currency_rates)

    loot_row = tk.Frame(farm_frame, bg=PANEL)
    loot_row.pack(fill="x", pady=2)
    tk.Label(loot_row, text="Loot vendido (Div):", bg=PANEL, fg=MUTED,
             font=(FONT, 9)).pack(side="left")
    farm_loot_var = tk.StringVar(value="")
    tk.Entry(loot_row, textvariable=farm_loot_var, width=7, bg=BTN, fg=CREAM,
             insertbackground=CREAM, relief="flat", justify="center",
             font=(FONT, 9, "bold")).pack(side="left", padx=3)
    tk.Label(loot_row, text="Custo mapa (Div):", bg=PANEL, fg=MUTED,
             font=(FONT, 9)).pack(side="left", padx=(6, 0))
    farm_cost_var = tk.StringVar(value="")
    tk.Entry(loot_row, textvariable=farm_cost_var, width=7, bg=BTN, fg=CREAM,
             insertbackground=CREAM, relief="flat", justify="center",
             font=(FONT, 9, "bold")).pack(side="left", padx=3)
    farm_action_row = tk.Frame(farm_frame, bg=PANEL)
    farm_action_row.pack(fill="x", pady=(12, 6))
    farm_register_btn = tk.Button(farm_action_row, text="✔ Registrar mapa",
                                  relief="flat", cursor="hand2", bg=GOLD,
                                  fg="#14100a", activebackground=BTN_ACTIVE,
                                  activeforeground="#ffffff",
                                  font=(FONT, 13, "bold"), padx=14, pady=10)
    farm_register_btn.pack(side="left", expand=True, fill="x", padx=2)
    farm_undo_btn = tk.Button(farm_action_row, text="↩ Apagar último",
                              relief="flat", cursor="hand2", bg=BTN, fg=GOLD,
                              activebackground=BTN_ACTIVE,
                              font=(FONT, 10, "bold"), padx=10, pady=10)
    farm_undo_btn.pack(side="left", padx=2)

    medias_frame = tk.Frame(farm_frame, bg=PANEL)
    period_row = tk.Frame(medias_frame, bg=PANEL)
    period_row.pack(fill="x", pady=(2, 4))
    farm_period_btns = {}
    for period in PERIODS:
        _b = tk.Button(period_row, text=period.replace("Por hora (tudo)", "Tudo"),
                       relief="flat", cursor="hand2",
                       activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                       font=(FONT, 8, "bold"), padx=4, pady=4,
                       command=lambda p=period: set_farm_period(p))
        _b.pack(side="left", expand=True, fill="x", padx=2)
        farm_period_btns[period] = _b
    farm_stats_scroll = tk.Scrollbar(medias_frame, orient="vertical")
    farm_stats_text = tk.Text(medias_frame, bg=PANEL, fg=CREAM, relief="flat",
                              wrap="word", font=(FONT, 9), height=12,
                              yscrollcommand=farm_stats_scroll.set,
                              padx=6, pady=4)
    farm_stats_scroll.configure(command=farm_stats_text.yview)
    farm_stats_scroll.pack(side="right", fill="y")
    farm_stats_text.pack(side="left", fill="both", expand=True)
    farm_stats_text.configure(state="disabled")

    def farm_currency_values():
        values = dict(currency_rate_values)
        for key, vars_ in farm_currency_vars.items():
            label = CURRENCY_LABELS.get(key) or farm_currency_labels.get(key)
            value = (parse_farm_number(vars_[1].get())
                     or currency_value_divine(key, label,
                                              currency_rate_values,
                                              currency_rate_names))
            if value:
                values[key] = value
        return values

    def save_farm_currency_settings():
        settings.pop("farm_currencies", None)
        settings["currency_values_divine"] = {
            key: vars_[1].get() for key, vars_ in farm_currency_vars.items()
            if vars_[1].get().strip() and key != "divine"}
        settings["farm_currency_labels"] = dict(farm_currency_labels)
        settings["divine_in_chaos"] = divine_chaos_var.get()
        settings["divine_in_exalted"] = divine_exalted_var.get()
        if currency_rates.get("values"):
            settings["currency_rates_cache"] = currency_rates
        save_settings(settings)

    def draw_farm_stats():
        for period, b in farm_period_btns.items():
            active = state["farm_period"] == period
            b.configure(bg=GOLD if active else BTN,
                        fg="#14100a" if active else GOLD)
        text = stats_texto(state["farm_entries"], state["farm_period"],
                           currency_values=farm_currency_values(),
                           divine_in_chaos=divine_chaos_var.get(),
                           divine_in_exalted=divine_exalted_var.get())
        farm_stats_text.configure(state="normal")
        farm_stats_text.delete("1.0", "end")
        farm_stats_text.insert("1.0", text)
        farm_stats_text.configure(state="disabled")
        farm_stats_text.yview_moveto(0)

    def show_farm_view(view):
        state["farm_view"] = view
        for name, b in farm_sub_btns.items():
            active = name == view
            b.configure(bg=GOLD if active else BTN,
                        fg="#14100a" if active else GOLD)
        moedas_frame.pack_forget(); medias_frame.pack_forget()
        if view == "medias":
            medias_frame.pack(fill="both", expand=True, before=rates_row)
            draw_farm_stats()
        else:
            moedas_frame.pack(fill="both", expand=True, before=rates_row)

    def set_farm_period(period):
        state["farm_period"] = period
        settings["farm_period"] = period
        save_settings(settings)
        draw_farm_stats()

    def timer_seconds():
        elapsed = state["timer_elapsed"]
        if state["timer_running"] and state["timer_started"]:
            elapsed += time.time() - state["timer_started"]
        return elapsed

    def draw_timer():
        timer_lbl.configure(text="⏱ " + format_duration(timer_seconds()))
        timer_btn.configure(text="⏸ Pausar" if state["timer_running"]
                            else "▶ Iniciar mapa")

    def toggle_timer():
        if state["timer_running"]:
            state["timer_elapsed"] = timer_seconds()
            state["timer_running"] = False
            state["timer_started"] = None
        else:
            state["timer_started"] = time.time()
            state["timer_running"] = True
        draw_timer()

    def reset_timer():
        state["timer_running"] = False
        state["timer_started"] = None
        state["timer_elapsed"] = 0
        farm_minutes_var.set("")
        draw_timer()

    def timer_tick():
        if state["timer_running"]:
            draw_timer()
        root.after(1000, timer_tick)

    timer_btn.configure(command=toggle_timer)
    timer_reset_btn.configure(command=reset_timer)

    def register_farm_map():
        save_farm_currency_settings()
        minutes = parse_farm_number(farm_minutes_var.get())
        if not minutes:
            minutes = timer_seconds() / 60.0
        currencies = {key: vars_[0].get()
                      for key, vars_ in farm_currency_vars.items()
                      if parse_farm_number(vars_[0].get())}
        if not minutes and not currencies and not parse_farm_number(farm_loot_var.get()):
            refresh("Calculadora: inicie o cronômetro ou digite minutos e a quantidade das moedas.")
            return
        entry = make_farm_entry(state["objective"], minutes=minutes,
                                currencies=currencies,
                                currency_labels=farm_currency_labels,
                                loot_divine=farm_loot_var.get(),
                                cost_divine=farm_cost_var.get())
        state["farm_entries"].append(entry)
        if not os.environ.get("MESTRE_DEMO"):
            save_log(state["farm_entries"])
        clear_currency_rows()
        currency_capture.clear()
        farm_loot_var.set(""); farm_cost_var.set("")
        reset_timer()
        draw_farm_stats()
        show_farm_view("medias")
        refresh(f"✔ Mapa registrado: lucro convertido nas médias "
                f"({len(state['farm_entries'])} mapa(s) no histórico).")

    def undo_farm_map():
        if not state["farm_entries"]:
            refresh("Nenhum mapa registrado para apagar.")
            return
        state["farm_entries"].pop()
        if not os.environ.get("MESTRE_DEMO"):
            save_log(state["farm_entries"])
        draw_farm_stats()
        refresh("Último mapa apagado do histórico.")

    farm_register_btn.configure(command=register_farm_map)
    farm_undo_btn.configure(command=undo_farm_map)
    show_farm_view("moedas")
    root.after(1000, timer_tick)

    def make_rows(parent):
        made = []
        for idx in range(SLOTS):
            row = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER,
                           highlightthickness=1, cursor="hand2")
            row.pack(fill="x", pady=1)
            ball = tk.Canvas(row, width=24, height=24, bg=PANEL, highlightthickness=0)
            ball.pack(side="left", padx=4, pady=1)
            pos_lbl = tk.Label(row, text=f"{idx + 1}ª", width=4, bg=PANEL, fg=MUTED,
                               font=(FONT, 11, "bold"))
            pos_lbl.pack(side="left")
            texts = tk.Frame(row, bg=PANEL)
            texts.pack(side="left", fill="x", expand=True)
            name_lbl = tk.Label(texts, text="—", bg=PANEL, fg=MUTED, anchor="w",
                                font=(FONT, 11))
            name_lbl.pack(side="left", pady=3)
            sub_lbl = tk.Label(texts, text="", bg=PANEL, fg=MUTED, anchor="w",
                               font=(FONT, 10))
            sub_lbl.pack(side="left", padx=(8, 0), pady=3)
            score_lbl = tk.Label(row, text="", width=7, bg=PANEL, fg=MUTED,
                                 font=(FONT, 10, "bold"), padx=4, pady=2)
            score_lbl.pack(side="right", padx=4)
            made.append({"frame": row, "ball": ball, "pos": pos_lbl, "texts": texts,
                         "name": name_lbl, "sub": sub_lbl, "score": score_lbl,
                         "capture_index": None})
        return made

    def make_balls(parent):
        """Grade 5x2 de pedras grandes (Layout C)."""
        made = []
        for idx in range(SLOTS):
            cell = tk.Frame(parent, bg=BG, width=84, cursor="hand2")
            cell.grid(row=idx // 5, column=idx % 5, padx=1, pady=1, sticky="nsew")
            ball = tk.Canvas(cell, width=56, height=56, bg=BG,
                             highlightthickness=0)
            ball.pack()
            badge = tk.Label(cell, text="", bg=BG, fg=SCORE_FG, width=7,
                             font=(FONT, 10, "bold"), padx=3, pady=1)
            badge.pack(pady=(1, 0))
            name_lbl = tk.Label(cell, text="aguardando", bg=BG, fg=MUTED,
                                width=11, font=(FONT, 9))
            name_lbl.pack()
            made.append({"frame": cell, "ball": ball, "badge": badge,
                         "name": name_lbl, "capture_index": None})
        return made

    for _col in range(5):
        stones_frame.columnconfigure(_col, weight=1)
    rows = make_balls(stones_frame)
    tablet_rows = make_rows(tablets_frame)

    # Detalhe fica na aba propria (🔍 Detalhe), grande e sem rolar apertado.
    attr_box = tk.Frame(content, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
    attr_text = tk.Text(attr_box, wrap="word", bg=PANEL, fg=CREAM, relief="flat",
                        font=(FONT, 11), padx=10, pady=6, width=48, height=18)
    attr_text.pack(fill="both", expand=True)
    attr_text.tag_configure("head", foreground=GOLD, font=(FONT, 11, "bold"))
    attr_text.tag_configure("muted", foreground=MUTED)
    attr_text.tag_configure("verde", foreground=GREEN, font=(FONT, 11, "bold"))
    attr_text.tag_configure("amarelo", foreground=AMBER, font=(FONT, 11, "bold"))
    attr_text.tag_configure("intermediaria", foreground=INTERMEDIATE,
                            font=(FONT, 11, "bold"))
    attr_text.tag_configure("vermelho", foreground=RED, font=(FONT, 11, "bold"))

    # Botao Limpar pequeno, clean e arredondado (pilula), so icone + nome.
    clear_row = tk.Frame(content, bg=BG)
    clear_row.pack(fill="x", pady=(6, 0))
    clear_btn = tk.Canvas(clear_row, width=124, height=34, bg=BG,
                          highlightthickness=0, cursor="hand2")
    clear_btn.pack()
    _clear_cb = {"fn": None}
    def _draw_clear(hover=False):
        clear_btn.delete("all")
        fill = ACCENT_LIGHT if hover else GOLD
        r, w, h = 17, 124, 34
        clear_btn.create_arc(0, 0, 2*r, h, start=90, extent=180, fill=fill, outline=fill)
        clear_btn.create_arc(w-2*r, 0, w, h, start=270, extent=180, fill=fill, outline=fill)
        clear_btn.create_rectangle(r, 0, w-r, h, fill=fill, outline=fill)
        clear_btn.create_text(w//2, h//2+1, text=T("↻  Limpar"), fill="#14100a",
                              font=(FONT, 11, "bold"))
    _draw_clear()
    clear_btn.bind("<Enter>", lambda e: _draw_clear(True))
    clear_btn.bind("<Leave>", lambda e: _draw_clear(False))
    clear_btn.bind("<Button-1>", lambda e: _clear_cb["fn"] and _clear_cb["fn"]())

    tip = {"win": None}

    def hide_tip():
        if tip["win"] is not None:
            tip["win"].destroy()
            tip["win"] = None

    def ranked_item(capture_index):
        for item in state["ranked"]:
            if item["capture_index"] == capture_index:
                return item
        return None

    def show_attrs(capture_index):
        item = ranked_item(capture_index)
        if item is None:
            return
        info = stone_attributes(capture.raws[capture_index])
        state["selected"] = capture_index
        attr_text.configure(state="normal")
        attr_text.delete("1.0", "end")
        attr_text.insert("end", f"{item['position']}ª de {capture.count} — {info['name']}\n", "head")
        attr_text.insert("end", f"Nota {item['score']}/100 · {pt(item['verdict'])}"
                                f"  (para: {state['objective']})\n", item["color_name"])
        attr_text.insert("end", f"Pedra-guia nível {info['tier']} ({info['roman']})\n", "muted")
        for reason in item.get("reasons", [])[:4]:
            attr_text.insert("end", f"✓ {pt(reason)}\n")
        for warning in item.get("warnings", [])[:4]:
            attr_text.insert("end", f"⚠ {pt(warning)}\n")
        attr_text.insert("end", "\nAtributos:\n", "muted")
        for ln in info["attrs"]:
            attr_text.insert("end", f"• {tooltip_line(ln)}\n")
        attr_text.configure(state="disabled")
        draw_rows()

    def show_tip(capture_index, event):
        item = ranked_item(capture_index)
        if item is None:
            return
        hide_tip()
        info = stone_attributes(capture.raws[capture_index])
        win = tk.Toplevel(panel)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=TIP_BG, highlightbackground=item["color"], highlightthickness=1)
        tk.Label(win, text=info["name"], bg=TIP_BG, fg=GOLD, anchor="w",
                 font=(FONT, 11, "bold"), padx=10, pady=4).pack(fill="x")
        tk.Label(win, text=f"Pedra-Guia (Nível {info['tier']}) · {item['position']}ª de "
                           f"{capture.count} · nota {item['score']}/100",
                 bg=TIP_BG, fg=item["color"], anchor="w",
                 font=(FONT, 10, "bold"), padx=10).pack(fill="x")
        tk.Label(win, text=f"{pt(item['verdict'])} — para {state['objective']}",
                 bg=TIP_BG, fg=CREAM, anchor="w", wraplength=320,
                 font=(FONT, 9), padx=10).pack(fill="x")
        for ln in info["attrs"][:14]:
            txt = tooltip_line(ln)
            color = "#e06c5a" if txt == "Corrompido" else (
                CREAM if ":" in txt else "#8ab6e8")
            tk.Label(win, text=txt, bg=TIP_BG, fg=color, anchor="w",
                     justify="left", wraplength=320, font=(FONT, 9),
                     padx=10).pack(fill="x")
        tk.Frame(win, bg=TIP_BG, height=6).pack(fill="x")
        win.update_idletasks()
        x = max(0, min(event.x_root - 120, panel.winfo_screenwidth() - win.winfo_reqwidth() - 8))
        y = event.y_root + 22  # abaixo da linha, igual tooltip do jogo
        if y + win.winfo_reqheight() > panel.winfo_screenheight() - 8:
            y = max(0, event.y_root - win.winfo_reqheight() - 10)
        win.geometry(f"+{x}+{y}")
        tip["win"] = win

    def draw_rows():
        stones_head.configure(
            text=T("10 PEDRAS — melhor → pior (esq. p/ dir., cima p/ baixo)") + f" · {capture.count}/{SLOTS}")
        for idx, row in enumerate(rows):
            ball = row["ball"]
            ball.delete("all")
            if idx < len(state["ranked"]):
                item = state["ranked"][idx]
                row["capture_index"] = item["capture_index"]
                info = stone_attributes(item["raw"])
                selected = state["selected"] == item["capture_index"]
                ball.create_oval(3, 3, 53, 53, fill=BALL_BG,
                                 outline=item["color"],
                                 width=3 if selected else 2)
                if stone_small is not None:
                    ball.create_image(28, 25, image=stone_small)
                ball.create_rectangle(15, 41, 41, 54, fill=BG, outline="")
                ball.create_text(28, 47, text=info["roman"],
                                 fill=item["color"], font=(FONT, 8, "bold"))
                row["badge"].configure(
                    text=f"{item['position']}\u00aa \u00b7 {item['score']}",
                    bg=item["color"], fg=SCORE_FG)
                nome = info["name"]
                row["name"].configure(
                    text=nome if len(nome) <= 13 else nome[:12] + "\u2026",
                    fg=CREAM, font=(FONT, 9, "bold" if idx == 0 else "normal"))
            else:
                row["capture_index"] = None
                ball.create_oval(4, 4, 52, 52, fill=PANEL, outline=BORDER,
                                 width=1)
                ball.create_text(28, 28, text=str(idx + 1), fill=MUTED,
                                 font=(FONT, 13, "bold"))
                row["badge"].configure(text="", bg=BG, fg=MUTED)
                row["name"].configure(text=T("aguardando"), fg=MUTED,
                                      font=(FONT, 9))

    for row in rows:
        for wd in (row["frame"], row["ball"], row["badge"], row["name"]):
            wd.bind("<Button-1>", lambda e, r=row: r["capture_index"] is not None
                    and (show_attrs(r["capture_index"]), show_tab("🔍 Detalhe")))
            wd.bind("<Enter>", lambda e, r=row: r["capture_index"] is not None
                    and show_tip(r["capture_index"], e))
            wd.bind("<Leave>", lambda e: hide_tip())

    TABLET_COLORS = {"irradiated": "#e8b45a", "breach": "#e06c5a", "abyss": "#4ab8a8",
                     "delirium": "#8ab6e8", "ritual": "#b48ae8", "expedition": "#7fc96b",
                     "overseer": "#e88a4a", "temple": "#c9b48c", "unknown": "#c9b48c"}

    def ranked_tablet(capture_index):
        for item in state["ranked_tablets"]:
            if item["capture_index"] == capture_index:
                return item
        return None

    def tablet_assignment_text(item):
        if item.get("assigned_stone_position"):
            return T(f"→ vai na {item['assigned_stone_position']}ª pedra "
                    f"({item['assigned_stone_name']})")
        if state["ranked"]:
            return T("sobra: sem slot nas pedras copiadas — guardar/vender")
        return T("copie pedras para eu indicar onde ela combina")

    def show_tablet_attrs(capture_index):
        item = ranked_tablet(capture_index)
        if item is None:
            return
        info = stone_attributes(capture_tablets.raws[capture_index])
        state["selected_tablet"] = capture_index
        attr_text.configure(state="normal")
        attr_text.delete("1.0", "end")
        attr_text.insert("end", f"{item['position']}ª de {capture_tablets.count} — "
                                f"{info['name']}\n", "head")
        attr_text.insert("end", f"Nota {item['score']}/100 · combinação "
                                f"{item['combo_score']}/100 · {pt(item['verdict'])}\n",
                         item["color_name"])
        attr_text.insert("end", tablet_assignment_text(item) + "\n", "muted")
        for suggestion in item.get("suggestions", []):
            attr_text.insert("end", f"💡 {suggestion}\n", "good")
        for reason in item.get("reasons", [])[:4]:
            attr_text.insert("end", f"✓ {pt(reason)}\n")
        for warning in item.get("warnings", [])[:4]:
            attr_text.insert("end", f"⚠ {pt(warning)}\n")
        attr_text.insert("end", "\nAtributos:\n", "muted")
        for ln in info["attrs"]:
            attr_text.insert("end", f"• {tooltip_line(ln)}\n")
        attr_text.configure(state="disabled")
        draw_tablet_rows()

    def show_tablet_tip(capture_index, event):
        item = ranked_tablet(capture_index)
        if item is None:
            return
        hide_tip()
        info = stone_attributes(capture_tablets.raws[capture_index])
        win = tk.Toplevel(panel)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg=TIP_BG, highlightbackground=item["color"], highlightthickness=1)
        tk.Label(win, text=info["name"], bg=TIP_BG, fg=GOLD, anchor="w",
                 font=(FONT, 11, "bold"), padx=10, pady=4).pack(fill="x")
        tk.Label(win, text=f"{item['position']}ª de {capture_tablets.count} · nota "
                           f"{item['score']}/100 · combinação {item['combo_score']}/100",
                 bg=TIP_BG, fg=item["color"], anchor="w",
                 font=(FONT, 10, "bold"), padx=10).pack(fill="x")
        tk.Label(win, text=tablet_assignment_text(item), bg=TIP_BG, fg=CREAM,
                 anchor="w", wraplength=320, font=(FONT, 9), padx=10).pack(fill="x")
        for ln in info["attrs"][:14]:
            txt = tooltip_line(ln)
            color = "#e06c5a" if txt == "Corrompido" else (
                CREAM if ":" in txt else "#8ab6e8")
            tk.Label(win, text=txt, bg=TIP_BG, fg=color, anchor="w",
                     justify="left", wraplength=320, font=(FONT, 9),
                     padx=10).pack(fill="x")
        tk.Frame(win, bg=TIP_BG, height=6).pack(fill="x")
        win.update_idletasks()
        x = max(0, min(event.x_root - 120, panel.winfo_screenwidth() - win.winfo_reqwidth() - 8))
        y = event.y_root + 22
        if y + win.winfo_reqheight() > panel.winfo_screenheight() - 8:
            y = max(0, event.y_root - win.winfo_reqheight() - 10)
        win.geometry(f"+{x}+{y}")
        tip["win"] = win

    def draw_tablet_rows():
        tablets_head.configure(
            text=T("TÁBUAS — melhores primeiro, com a pedra indicada") + f" · {capture_tablets.count}/{SLOTS}")
        for idx, row in enumerate(tablet_rows):
            ball = row["ball"]
            ball.delete("all")
            if idx < len(state["ranked_tablets"]):
                item = state["ranked_tablets"][idx]
                row["capture_index"] = item["capture_index"]
                info = stone_attributes(item["raw"])
                selected = state["selected_tablet"] == item["capture_index"]
                bg = ROW_SEL if selected else PANEL
                row["frame"].configure(bg=bg, highlightbackground=item["color"],
                                       highlightthickness=2 if selected else 1)
                for wd in (ball, row["pos"], row["name"], row["sub"], row["texts"]):
                    wd.configure(bg=bg)
                tcolor = TABLET_COLORS.get(item.get("tablet_key"), GOLD)
                ball.create_rectangle(3, 2, 21, 22, fill=PANEL,
                                      outline=item["color"], width=2)
                ball.create_polygon(12, 5, 17, 12, 12, 19, 7, 12,
                                    fill=tcolor, outline="")
                ball.create_text(12, 12, text=str(item.get("uses", "")),
                                 fill=SCORE_FG, font=(FONT, 8, "bold"))
                row["pos"].configure(text=f"{item['position']}ª", fg=item["color"])
                row["name"].configure(text=info["name"], fg=CREAM,
                                      font=(FONT, 11, "bold" if idx == 0 else "normal"))
                row["sub"].configure(text=tablet_assignment_text(item), fg=MUTED)
                row["score"].configure(text=f"{item['score']}/100", bg=item["color"],
                                       fg=SCORE_FG)
            else:
                row["capture_index"] = None
                row["frame"].configure(bg=PANEL, highlightbackground=BORDER,
                                       highlightthickness=1)
                for wd in (ball, row["pos"], row["name"], row["sub"], row["texts"],
                           row["score"]):
                    wd.configure(bg=PANEL)
                ball.create_rectangle(4, 3, 20, 21, fill=PANEL, outline=BORDER,
                                      width=1, dash=(3, 3))
                ball.create_text(12, 12, text=str(idx + 1), fill=MUTED,
                                 font=(FONT, 10, "bold"))
                row["pos"].configure(text=f"{idx + 1}ª", fg=MUTED)
                row["name"].configure(text=T("— aguardando Ctrl+C —"), fg=MUTED,
                                      font=(FONT, 10))
                row["sub"].configure(text="", fg=MUTED)
                row["score"].configure(text="", fg=MUTED)

    for row in tablet_rows:
        for wd in (row["frame"], row["ball"], row["pos"], row["name"], row["sub"],
                   row["score"]):
            wd.bind("<Button-1>", lambda e, r=row: r["capture_index"] is not None
                    and (show_tablet_attrs(r["capture_index"]), show_tab("🔍 Detalhe")))
            wd.bind("<Enter>", lambda e, r=row: r["capture_index"] is not None
                    and show_tablet_tip(r["capture_index"], e))
            wd.bind("<Leave>", lambda e: hide_tip())

    def refresh(status_text=None):
        state["ranked"] = rank_stones(capture.raws, state["objective"],
                                      state["profile"], state["archetype"])
        state["ranked_tablets"] = rank_tablets(capture_tablets.raws, state["objective"],
                                               state["profile"], state["ranked"])
        if state["tab"] == "▦ Tablets":
            counter.configure(text=f"{capture_tablets.count}/{SLOTS} tábuas",
                              fg=GREEN if capture_tablets.complete else GOLD)
        else:
            counter.configure(text=f"{capture.count}/{SLOTS} " + T("pedras"),
                              fg=GREEN if capture.complete else GOLD)
        if status_text:
            status.configure(text=T(status_text))
        draw_icon()
        draw_rows()
        draw_tablet_rows()

    def reset_clipboard_gate():
        # Foto atual como referencia: o que ja esta copiado nao entra
        # sozinho, mas recopiar a MESMA pedra/tablet com Ctrl+C muda a
        # sequencia da area de transferencia e registra de novo (v1.12).
        try:
            raw = root.clipboard_get()
        except Exception:
            raw = ""
        clipboard_gate.reset(raw, clipboard_sequence())

    def clear_all():
        if state["tab"] == "💰 Farm":
            # Limpar na aba Farm recomeca a contagem de moedas: zera as
            # quantidades (mantem valores/cotacoes) e libera recopiar as
            # mesmas pilhas, que voltam a somar uma vez.
            save_farm_currency_settings()
            clear_currency_rows()
            currency_capture.clear()
            reset_clipboard_gate()
            refresh("Contagem de moedas limpa. Ctrl+C nas moedas para "
                    "recomeçar a somar.")
            return
        if state["tab"] == "🎯 Uma por uma":
            capture.clear(); capture_tablets.clear()
            state["selected"] = state["selected_tablet"] = None
            state["last_single"] = None
            reset_clipboard_gate()
            draw_single()
            refresh("Limpo. Copie a próxima pedra ou tábua com Ctrl+C.")
            return
        if state["tab"] == "▦ Tablets":
            capture_tablets.clear()
            state["selected_tablet"] = None
            reset_clipboard_gate()
            refresh("Tábuas limpas. Copie a 1ª tábua com Ctrl+C.")
            return
        capture.clear()
        state["selected"] = None
        reset_clipboard_gate()
        attr_text.configure(state="normal")
        attr_text.delete("1.0", "end")
        attr_text.insert("end", "Copie as pedras que você tem na sua bag.\n\n", "head")
        attr_text.insert("end", "Cada Ctrl+C numa pedra-guia entra nas 10 pedras já ordenada "
                                "para o objetivo escolhido: melhor primeiro (verde), "
                                "pior por último (vermelho). Depois copie as tablets na "
                                "aba Tábuas: eu indico quais combinam com cada pedra.",
                         "muted")
        attr_text.configure(state="disabled")
        refresh("Limpo. Copie a 1ª pedra com Ctrl+C.")

    _clear_cb["fn"] = clear_all


    # ---------- aba Opcoes ----------
    def _option_row(label, var, values, key):
        row = tk.Frame(options_frame, bg=BG)
        row.pack(fill="x", pady=4)
        lbl = tk.Label(row, text=label, bg=BG, fg=GOLD, width=22, anchor="w",
                 font=(FONT, 11, "bold"))
        lbl.pack(side="left")
        menu = tk.OptionMenu(row, var, *values)
        menu.configure(bg=BTN, fg=ACCENT_LIGHT, activebackground=BTN_ACTIVE,
                       activeforeground="#ffffff", relief="flat", cursor="hand2",
                       font=(FONT, 11, "bold"), highlightthickness=0, padx=8, pady=4)
        menu["menu"].configure(bg=TAB_BG, fg=CREAM, activebackground=TAB_ACTIVE,
                               activeforeground="#ffffff", font=(FONT, 11))
        menu.pack(side="left", fill="x", expand=True)
        def _changed(*_a, k=key, v=var):
            state[k] = v.get()
            settings[k] = v.get()
            save_settings(settings)
            refresh("Ajuste salvo. Pedras e tábuas reordenadas para o objetivo.")
        var.trace_add("write", _changed)
        menu._label_widget = lbl
        menu._label_text = label
        return menu

    profile_var = tk.StringVar(value=state["profile"])
    profile_menu = _option_row("Perfil de risco:", profile_var, PROFILES, "profile")
    archetype_var = tk.StringVar(value=state["archetype"])
    archetype_menu = _option_row("Tipo de personagem:", archetype_var, ARCHETYPES, "archetype")
    # Idioma PT/EN (salvo entre aberturas).
    lang_row = tk.Frame(options_frame, bg=BG)
    lang_row.pack(fill="x", pady=4)
    lang_head = tk.Label(lang_row, text="Idioma / Language:", bg=BG, fg=GOLD,
                         width=22, anchor="w", font=(FONT, 11, "bold"))
    lang_head.pack(side="left")
    lang_btns = {}
    for _lang, _label in (("pt", "Português"), ("en", "English")):
        _b = tk.Button(lang_row, text=_label, relief="flat", cursor="hand2",
                       activebackground=BTN_ACTIVE, activeforeground="#ffffff",
                       font=(FONT, 11, "bold"), padx=10, pady=4,
                       command=lambda l=_lang: set_language(l))
        _b.pack(side="left", expand=True, fill="x", padx=3)
        lang_btns[_lang] = _b
    pause_var = tk.BooleanVar(value=False)
    def _toggle_pause():
        capture.paused = capture_tablets.paused = bool(pause_var.get())
        refresh("Captura automática pausada. Ctrl+C não registra nada."
                if pause_var.get() else
                "Captura automática ligada: Ctrl+C registra pedra/tábua.")
    pause_check = tk.Checkbutton(options_frame, text="Pausar captura automática (Ctrl+C)",
                   variable=pause_var, command=_toggle_pause, bg=BG, fg=CREAM,
                   selectcolor=PANEL, activebackground=BG,
                   activeforeground=ACCENT_LIGHT, font=(FONT, 11),
                   anchor="w")
    pause_check.pack(fill="x", pady=6)
    options_desc = tk.Label(options_frame, bg=BG, fg=MUTED, anchor="w", justify="left",
             wraplength=430, font=(FONT, 10),
             text="Layout C verde: 10 pedras (melhor primeiro), "
                  "tábuas embaixo com a pedra indicada. Passe o mouse para "
                  "ver os parâmetros; clique para motivos e cuidados. "
                  "Trocar o objetivo reordena tudo na hora, sem recopiar. "
                  "Para fechar o aplicativo: botão ✕ no canto da telinha "
                  "ou clique direito no ícone → Sair.")
    options_desc.pack(fill="x", pady=4)
    options_version = tk.Label(options_frame, bg=BG, fg=MUTED, anchor="w", justify="left",
             wraplength=430, font=(FONT, 10),
             text=f"Versão atual: v{APP_VERSION} · Atualizações: "
                  f"github.com/{GITHUB_REPO} (botão ↻/⬆ no canto da telinha; "
                  "quando sair versão nova, ele avisa e um clique baixa e aplica).")
    options_version.pack(fill="x", pady=(8, 2))
    check_updates_btn = tk.Button(options_frame, text="↻  Verificar atualizações", command=lambda: check_updates(manual=True),
              bg=BTN, fg=GOLD, relief="flat", cursor="hand2",
              activebackground=BTN_ACTIVE, activeforeground="#ffffff",
              font=(FONT, 11, "bold"), padx=12, pady=6)
    check_updates_btn.pack(fill="x", pady=(2, 4))
    exit_btn = tk.Button(options_frame, text="✕  Sair do aplicativo", command=quit_app,
              bg="#8c2f26", fg="#ffffff", relief="flat", cursor="hand2",
              activebackground="#b03a2e", activeforeground="#ffffff",
              font=(FONT, 12, "bold"), padx=12, pady=7)
    exit_btn.pack(fill="x", pady=(8, 4))


    # ---------- atualizações (GitHub Releases) ----------
    loading = {"win": None, "label": None, "sub": None, "bar": None,
               "step": 0, "after": None}

    def _loading_tick():
        if loading["win"] is None:
            return
        loading["step"] = (loading["step"] + 1) % 20
        bar = loading["bar"]
        bar.delete("all")
        bar.create_rectangle(0, 0, 300, 10, fill=BTN, outline=BORDER)
        x = loading["step"] * 15
        bar.create_rectangle(x, 0, min(300, x + 70), 10, fill=GOLD, outline="")
        loading["after"] = root.after(120, _loading_tick)

    def show_loading(text, sub=""):
        """Telinha de carregamento ao verificar/baixar atualização."""
        if loading["win"] is None:
            win = tk.Toplevel(panel)
            win.overrideredirect(True)
            win.attributes("-topmost", True)
            win.configure(bg=PANEL, highlightbackground=GOLD, highlightthickness=2)
            tk.Label(win, text="⬆ MESTRE FARM", bg=PANEL, fg=GOLD,
                     font=(FONT, 12, "bold"), padx=18, pady=10).pack(fill="x")
            loading["label"] = tk.Label(win, text=text, bg=PANEL, fg=CREAM,
                                        wraplength=320, justify="center",
                                        font=(FONT, 12, "bold"), padx=18)
            loading["label"].pack(fill="x")
            loading["sub"] = tk.Label(win, text=sub, bg=PANEL, fg=MUTED,
                                      wraplength=320, justify="center",
                                      font=(FONT, 10), padx=18, pady=6)
            loading["sub"].pack(fill="x")
            loading["bar"] = tk.Canvas(win, width=300, height=10, bg=PANEL,
                                       highlightthickness=0)
            loading["bar"].pack(padx=18, pady=(2, 16))
            loading["win"] = win
        else:
            loading["label"].configure(text=text)
            loading["sub"].configure(text=sub)
        win = loading["win"]
        win.update_idletasks()
        x = panel.winfo_x() + max(0, (panel.winfo_width() - win.winfo_reqwidth()) // 2)
        y = panel.winfo_y() + 180
        win.geometry(f"+{x}+{y}")
        win.deiconify(); win.lift()
        if loading["after"] is None:
            _loading_tick()

    def hide_loading():
        if loading["after"] is not None:
            try:
                root.after_cancel(loading["after"])
            except Exception:
                pass
            loading["after"] = None
        if loading["win"] is not None:
            loading["win"].destroy()
            loading["win"] = None

    def _draw_update_btn():
        # Botao Atualizar so aparece se tiver atualizacao (pedido Rafael).
        # Sem versao nova fica escondido; verificar manualmente continua
        # em Opcoes > Verificar atualizacoes. Dourado quando aparece.
        info = state.get("update")
        if info:
            update_btn.configure(text=T("⬆ Atualizar"), bg="#b7791f",
                                 fg="#ffffff")
            if not update_btn.winfo_ismapped():
                update_btn.pack(side="right", padx=3, pady=3,
                                before=hide_btn)
        elif update_btn.winfo_ismapped():
            update_btn.pack_forget()
        draw_icon()

    def _update_found(info, manual=False):
        state["update_busy"] = False
        if manual:
            hide_loading()
        state["update"] = info
        _draw_update_btn()
        if info:
            # Atualizacao automatica: achou versao nova, comeca a baixar
            # e aplicar sozinho, sem apertar botao. Se falhar, o botao
            # fica para tentar de novo manualmente (sem loop automatico
            # na mesma versao nesta abertura).
            if state.get("update_failed_version") == info["version"]:
                refresh(f"⬆ Versão nova v{info['version']} disponível! "
                        "Clique em ⬆ Atualizar para tentar de novo.")
                if not state["panel_open"]:
                    toggle_panel(True)
            else:
                refresh(f"⬆ Versão nova v{info['version']} encontrada! "
                        "Atualizando automaticamente…")
                apply_update()
        elif manual:
            show_loading("✔ Verificação terminou",
                         f"Você já está na versão mais nova (v{APP_VERSION}).")
            root.after(1600, hide_loading)
            refresh(f"Você já está na versão mais nova (v{APP_VERSION}).")

    def check_updates(manual=False):
        if state.get("update_busy"):
            return
        state["update_busy"] = True
        _draw_update_btn()
        if manual:
            if not state["panel_open"]:
                toggle_panel(True)
            show_loading("Verificando atualizações…",
                         "Procurando versão nova no GitHub. Aguarde.")
            refresh("Verificando atualizações no GitHub…")
        import threading
        def _work():
            info = check_for_update()
            root.after(0, lambda: _update_found(info, manual))
        threading.Thread(target=_work, daemon=True).start()

    def _restart_app():
        import subprocess
        exe = os.path.join(APP_DIR, "MestreFarm.exe")
        try:
            if os.path.isfile(exe):
                subprocess.Popen([exe], cwd=APP_DIR)
            else:
                subprocess.Popen([sys.executable, os.path.abspath(__file__)],
                                 cwd=APP_DIR)
        except Exception:
            show_loading("✔ Atualização terminou!",
                         "Não consegui reabrir sozinho: feche e abra o "
                         "MestreFarm.exe para usar a versão nova.")
            refresh("Atualizado! Feche e abra o MestreFarm.exe para usar a versão nova.")
            return
        root.destroy()

    def apply_update():
        info = state.get("update")
        if not info or state.get("update_busy"):
            check_updates(manual=True)
            return
        state["update_busy"] = True
        _draw_update_btn()
        if not state["panel_open"]:
            toggle_panel(True)
        show_loading(f"Baixando a atualização v{info['version']}…",
                     "Não feche o programa. Quando terminar, ele fecha "
                     "e reabre sozinho na versão nova.")
        refresh(f"Baixando a v{info['version']}…")
        import threading, tempfile
        def _work():
            try:
                dest = os.path.join(tempfile.gettempdir(), info["asset_name"])
                download_file(info["download_url"], dest)
                apply_update_zip(dest)
            except Exception as exc:
                root.after(0, lambda e=exc: _update_failed(e))
                return
            root.after(0, _update_applied)
        threading.Thread(target=_work, daemon=True).start()

    def _update_failed(exc):
        state["update_busy"] = False
        if state.get("update"):
            state["update_failed_version"] = state["update"]["version"]
        show_loading("Não consegui atualizar",
                     f"{exc}. Tente de novo em Opções > Verificar atualizações.")
        root.after(2600, hide_loading)
        _draw_update_btn()
        refresh(f"Não consegui atualizar ({exc}). Tente de novo no botão ⬆.")

    def _update_applied():
        state["update_busy"] = False
        state["update"] = None
        _draw_update_btn()
        show_loading("✔ Atualização terminou!",
                     "Fechando e reabrindo o Mestre Farm automaticamente…")
        refresh("✔ Atualização terminou! Fechando e reabrindo…")
        root.after(1600, _restart_app)

    update_btn.configure(command=lambda: apply_update() if state.get('update') else check_updates(manual=True))

    def generate_combination():
        refresh()
        desired = None
        last = state.get("last_single") or {}
        if last.get("kind") == "waystone":
            idx = capture.index_of(last.get("raw", ""))
            if idx >= 0:
                desired = ranked_item(idx)
        if desired is None and state["selected"] is not None \
                and state["selected"] < capture.count:
            desired = ranked_item(state["selected"])
        stones = [desired] if desired else state["ranked"]
        combo = best_combination(stones, state["ranked_tablets"],
                                 state["objective"])
        if not combo:
            combo_result.configure(
                text="Adicione a pedra desejada: copie ela com Ctrl+C, "
                     "escolha o objetivo nos chips acima e copie as "
                     "tablets. Aí eu mostro as melhores tablets para "
                     "essa pedra.", fg=MUTED)
            combo_frame.configure(highlightbackground=BORDER)
            return None
        stone = combo["stone"]
        lines = combination_lines(combo, state["objective"],
                                  state["language"])
        combo_result.configure(text="\n".join(lines), fg=CREAM)
        combo_frame.configure(
            highlightbackground=RED if stone.get("score", 0) < 50
            else combo["color"], highlightthickness=2)
        return combo

    combo_btn.configure(command=generate_combination)

    def draw_single():
        last = state.get("last_single")
        if not last:
            single_score.configure(text="—", bg=PANEL, fg=MUTED)
            single_name.configure(text="Copie uma pedra ou tábua com Ctrl+C")
            single_headline.configure(text="", fg=MUTED)
            single_direction.configure(text="", fg=MUTED)
            single_legend.configure(
                text=f"Para {state['objective']}: acima de 50, as "
                     "taxas/chances são melhores; abaixo de 50, são piores.")
            single_gauge.delete("all")
            return
        item = analyze_item(last["raw"], state["objective"], state["profile"],
                            state["archetype"])
        v = single_verdict(item, state["objective"], state["language"])
        color = score_color(v["score"], item.get("verdict", ""))[1]
        single_score.configure(text=f"{v['score']}", bg=color, fg=SCORE_FG)
        single_name.configure(text=item["title"])
        single_headline.configure(
            text=f"{v['headline']} · {v['quality']} " + T("para o objetivo"), fg=color)
        single_direction.configure(text=v["direction"], fg=color)
        single_legend.configure(text=v["legend"])
        # Barra 0-100 com a marca dos 50 bem visivel.
        g = single_gauge
        g.delete("all")
        x0, x1, y = 6, 404, 14
        g.create_rectangle(x0, y, x1, y + 10, fill=BTN, outline=BORDER)
        fill_x = x0 + (x1 - x0) * v["score"] / 100.0
        g.create_rectangle(x0, y, fill_x, y + 10, fill=color, outline="")
        mid = x0 + (x1 - x0) * 0.5
        g.create_line(mid, y - 6, mid, y + 16, fill="#ffffff", width=2)
        g.create_text(mid, y + 26, text="50", fill=CREAM, font=(FONT, 9, "bold"))
        g.create_text(x0 + 4, y + 26, text="0 ruim", fill=RED, anchor="w",
                      font=(FONT, 9, "bold"))
        g.create_text(x1 - 4, y + 26, text="100 boa", fill=GREEN, anchor="e",
                      font=(FONT, 9, "bold"))
        single_frame.configure(highlightbackground=color, highlightthickness=2)

    def show_single(raw, kind):
        state["last_single"] = {"raw": raw, "kind": kind}
        draw_single()
        if state["panel_open"]:
            if state["tab"] != "🎯 Uma por uma":
                show_tab("🎯 Uma por uma")
            panel.lift()

    def set_mode(mode):
        state["mode"] = mode
        settings["view_mode"] = mode
        save_settings(settings)
        draw_mode_btns()
        if mode == "uma":
            show_tab("🎯 Uma por uma")
            refresh("Modo uma por uma: cada Ctrl+C mostra a nota; acima de "
                    "50, as taxas/chances são melhores.")
        else:
            show_tab("◆ Pedras")
            refresh("Modo 10 pedras: ordenadas, melhor primeiro.")

    def _panel_resized(event):
        """Janela maior: textos e areas crescem junto, organizado."""
        if event.widget is not panel or event.width < 300:
            return
        wrap = max(410, event.width - 50)
        for widget in (msg, status, single_legend, single_next,
                       combo_intro, combo_result, total_lbl, rates_status):
            try:
                widget.configure(wraplength=wrap)
            except Exception:
                pass
        side_wrap = max(270, event.width - 190)
        for widget in (single_name, single_headline, single_direction):
            widget.configure(wraplength=side_wrap)
        single_gauge.configure(width=max(410, event.width - 70))
        draw_single()
    panel.bind("<Configure>", _panel_resized)

    def show_tab(name):
        state["tab"] = name
        for n, b in tab_btns.items():
            b.configure(bg=TAB_ACTIVE if n == name else TAB_BG,
                        fg="#14100a" if n == name else CREAM)
        for frame in (stones_frame, tablets_frame, options_frame, attr_box, single_frame, combo_frame, best_frame, farm_frame):
            frame.pack_forget()
        stones_head.pack_forget()
        tablets_head.pack_forget()
        # Na aba moedas/farm, sem titulos de cima (farm/objetivos/modo):
        # a calculadora ganha a tela inteira. Nas outras abas, volta.
        top_frame.pack_forget()
        if name not in ("💰 Farm", "⚙ Opções"):
            top_frame.pack(fill="x", before=clear_row)
        if name == "🎯 Uma por uma":
            single_frame.pack(fill="x", pady=(6, 0), before=clear_row)
            draw_single()
            msg.configure(text=T("Uma por uma: copie e veja a nota"))
            refresh("Acima de 50: taxas/chances melhores. Abaixo de 50: "
                    "taxas/chances piores.")
        elif name == "▦ Tablets":
            # todas as 10 tablets, ordenadas, com a pedra indicada
            tablets_head.pack(fill="x", pady=(6, 2), before=clear_row)
            tablets_frame.pack(fill="x", before=clear_row)
            for row in tablet_rows:
                row["frame"].pack(fill="x", pady=1)
            msg.configure(text=T("Copie as tábuas que você tem na sua bag"))
            refresh("Cada Ctrl+C numa tablet entra ordenada e eu indico "
                    "em qual pedra ela combina melhor.")
        elif name == "🧩 Combinação":
            combo_frame.pack(fill="x", pady=(6, 0), before=clear_row)
            generate_combination()
            msg.configure(text=T("Melhores tábuas para a pedra desejada"))
            refresh("Copie a pedra desejada, escolha o objetivo e eu "
                    "mostro as melhores tablets para ela.")
        elif name == "🏆 Melhores":
            best_frame.pack(fill="both", expand=True, pady=(6, 0), before=clear_row)
            draw_best_combos()
            msg.configure(text=T("Melhores combinações de farm"))
            refresh("Combinacao meta de cada objetivo: pedra ideal + 3 tablets. O objetivo dos chips vem primeiro.")
        elif name == "💰 Farm":
            farm_frame.pack(fill="both", expand=True, pady=(6, 0), before=clear_row)
            show_farm_view(state["farm_view"])
            draw_timer()
            msg.configure(text=T("Calculadora de farm no mapa"))
            refresh("Moedas lucro: Ctrl+C numa moeda soma automático; confira a quantidade farmada e registre o mapa.")
        elif name == "⚙ Opções":
            options_frame.pack(fill="x", before=clear_row)
            msg.configure(text=T("Opções do Mestre Farm"))
            refresh("Perfil e tipo de personagem ajustam o peso do perigo "
                    "no ranking.")
        elif name == "🔍 Detalhe":
            attr_box.pack(fill="both", expand=True, pady=(4, 0), before=clear_row)
            msg.configure(text=T("Detalhe da pedra/tábua selecionada"))
            refresh("Clique numa pedra ou tablet para ver nota, motivos, "
                    "cuidados e atributos aqui, sem apertar.")
        else:
            # Layout C: pedras + top 5 tablets embaixo
            stones_head.pack(fill="x", pady=(5, 2), before=clear_row)
            stones_frame.pack(fill="x", before=clear_row)
            tablets_head.pack(fill="x", pady=(6, 2), before=clear_row)
            tablets_frame.pack(fill="x", before=clear_row)
            for idx, row in enumerate(tablet_rows):
                if idx < 5:
                    row["frame"].pack(fill="x", pady=1)
                else:
                    row["frame"].pack_forget()
            msg.configure(text=T("Copie as pedras que você tem na sua bag"))
            refresh("Ctrl+C numa pedra: entra ordenada, melhor primeiro.")

    for name, b in tab_btns.items():
        b.configure(command=lambda n=name: show_tab(n))
    draw_mode_btns()
    show_tab("🎯 Uma por uma" if state["mode"] == "uma" else "◆ Pedras")

    def on_objective_change(*_args):
        state["objective"] = objective_var.get()
        draw_chips()
        settings["objective"] = state["objective"]
        save_settings(settings)
        hide_tip()
        draw_single()
        if state["tab"] == "🏆 Melhores":
            draw_best_combos()
        refresh(f"Farm: {farm_label(state['mechanic'], state['goal'])}. Pedras e tábuas reordenadas — melhor em cima.")
        if state["tab"] == "▦ Tablets" and state["selected_tablet"] is not None \
                and state["selected_tablet"] < capture_tablets.count:
            show_tablet_attrs(state["selected_tablet"])
        elif state["selected"] is not None and state["selected"] < capture.count:
            show_attrs(state["selected"])

    objective_var.trace_add("write", on_objective_change)

    def toggle_panel(open_it=None):
        state["panel_open"] = (not state["panel_open"]) if open_it is None else open_it
        if state["panel_open"]:
            panel.geometry("+12+12" if panel_max["on"] else f"+{root.winfo_x() + 72}+{root.winfo_y()}")
            panel.deiconify()
            panel.lift()
            panel.attributes("-topmost", True)
        else:
            hide_tip()
            panel.withdraw()

    # arrastar icone (clique sem arrastar abre/fecha) e arrastar painel pela barra
    def icon_press(e):
        drag["x"], drag["y"], drag["moved"] = e.x_root, e.y_root, False

    def icon_motion(e):
        if abs(e.x_root - drag["x"]) + abs(e.y_root - drag["y"]) > 5:
            drag["moved"] = True
        if drag["moved"]:
            root.geometry(f"+{root.winfo_x() + e.x_root - drag['x']}"
                          f"+{root.winfo_y() + e.y_root - drag['y']}")
            drag["x"], drag["y"] = e.x_root, e.y_root
            if state["panel_open"]:
                panel.geometry("+12+12" if panel_max["on"] else f"+{root.winfo_x() + 72}+{root.winfo_y()}")

    def icon_release(e):
        if not drag["moved"]:
            toggle_panel()

    icon.bind("<ButtonPress-1>", icon_press)
    icon.bind("<B1-Motion>", icon_motion)
    icon.bind("<ButtonRelease-1>", icon_release)

    # Clique direito no ícone: menu com Sair (fecha o app inteiro).
    icon_menu = tk.Menu(root, tearoff=0, bg=TAB_BG, fg=CREAM,
                        activebackground=TAB_ACTIVE, activeforeground="#ffffff",
                        font=(FONT, 11, "bold"))
    icon_menu.add_command(label="Abrir / fechar telinha", command=toggle_panel)
    icon_menu.add_separator()
    icon_menu.add_command(label="✕ Sair", command=quit_app)

    def icon_right_click(e):
        try:
            icon_menu.tk_popup(e.x_root, e.y_root)
        finally:
            icon_menu.grab_release()

    icon.bind("<Button-3>", icon_right_click)

    pdrag = {"x": 0, "y": 0}
    def panel_press(e):
        pdrag["x"], pdrag["y"] = e.x, e.y
    def panel_motion(e):
        panel.geometry(f"+{panel.winfo_x() + e.x - pdrag['x']}"
                       f"+{panel.winfo_y() + e.y - pdrag['y']}")
    for wd in (bar, title):
        wd.bind("<ButtonPress-1>", panel_press)
        wd.bind("<B1-Motion>", panel_motion)

    # ---------- registro automatico por Ctrl+C (sem F9) ----------
    def register(raw):
        if capture.paused:
            return
        show_popup(raw, "waystone")
        if state["mode"] == "uma":
            show_single(raw, "waystone")
        result = capture.add(raw)
        if result == "ignored":
            return
        if result == "duplicate":
            idx = capture.index_of(raw)
            refresh()
            show_attrs(idx)
            item = ranked_item(idx)
            refresh(f"⚠ Pedra duplicada ignorada: já está na lista como "
                    f"{item['position']}ª, nota {item['score']}/100 "
                    f"({capture.count}/{SLOTS}). Copie outra.")
            return
        if result == "full":
            refresh(f"As {SLOTS} pedras já foram registradas. Limpe para recomeçar.")
            return
        idx = capture.count - 1
        refresh()
        show_attrs(idx)
        item = ranked_item(idx)
        if result == "complete":
            refresh(f"✅ {SLOTS}/{SLOTS} pedras. Melhor: a 1ª pedra "
                    f"(nota {state['ranked'][0]['score']}/100) para {state['objective']}.")
            low = low_score_capture_indexes(state["ranked"], 50)
            if low and state["mode"] != "uma":
                panel.lift()
                if messagebox.askyesno(
                        "Remover pedras fracas?",
                        f"Você completou {SLOTS} pedras e {len(low)} está(ão) "
                        f"com nota abaixo de 50 para {state['objective']}.\n\n"
                        "Quer remover só essas e liberar os espaços para "
                        "inserir pedras novas?",
                        parent=panel):
                    removed = capture.remove_indexes(low)
                    refresh()
                    refresh(f"Removi {removed} pedra(s) abaixo de 50. "
                            f"Faltam {SLOTS - capture.count} espaço(s): copie "
                            "as pedras novas com Ctrl+C.")
        else:
            refresh(f"✔ Pedra registrada: {item['position']}ª de {capture.count}, "
                    f"nota {item['score']}/100 para {state['objective']}. "
                    "Copie a próxima com Ctrl+C.")

    def register_tablet(raw):
        if capture_tablets.paused:
            return
        show_popup(raw, "tablet")
        if state["mode"] == "uma":
            show_single(raw, "tablet")
        result = capture_tablets.add(raw)
        if result == "ignored":
            return
        if result == "duplicate":
            idx = capture_tablets.index_of(raw)
            refresh(); show_tablet_attrs(idx)
            item = ranked_tablet(idx)
            refresh(f"⚠ Tablet duplicada ignorada: já está na lista como "
                    f"{item['position']}ª, nota {item['score']}/100 "
                    f"({capture_tablets.count}/{SLOTS}). Copie outra.")
            return
        if result == "full":
            refresh(f"As {SLOTS} tablets já estão cheias. Limpe para recomeçar.")
            return
        idx = capture_tablets.count - 1
        refresh(); show_tablet_attrs(idx)
        item = ranked_tablet(idx)
        refresh(f"✔ Tablet registrada: {item['position']}ª de {capture_tablets.count}, "
                f"nota {item['score']}/100 — {tablet_assignment_text(item)}. "
                "Copie a próxima com Ctrl+C.")


    def show_currency_popup(parsed, total, duplicate=False):
        """Pop-up da moeda somada: +pilha e total na calculadora."""
        popup_state["kind"] = "currency"
        popup.configure(highlightbackground=GOLD)
        if duplicate:
            popup_score.configure(text="=", bg=GOLD, fg=SCORE_FG)
            popup_headline.configure(text="⚠ MOEDA JÁ SOMADA", fg=GOLD)
            popup_direction.configure(
                text="Essa pilha já entrou uma vez e não somou de novo. "
                     f"Total na calculadora: {total:g}.")
        else:
            popup_score.configure(text=f"+{parsed['quantity']}", bg=GOLD,
                                  fg=SCORE_FG)
            popup_headline.configure(text="💰 MOEDA SOMADA", fg=GOLD)
            popup_direction.configure(
                text=f"Total na calculadora: {total:g} · clique para abrir "
                     "a aba Farm e registrar o mapa.")
        popup_name.configure(text=parsed["label"])
        popup.update_idletasks()
        width = max(300, popup.winfo_reqwidth())
        height = popup.winfo_reqheight()
        screen_w = root.winfo_screenwidth()
        screen_h = root.winfo_screenheight()
        x = root.winfo_x() + 72
        if x + width > screen_w - 8:
            x = root.winfo_x() - width - 8
        x = max(8, min(x, screen_w - width - 8))
        y = max(8, min(root.winfo_y(), screen_h - height - 8))
        popup.geometry(f"{width}x{height}+{x}+{y}")
        popup.deiconify(); popup.lift()
        popup.attributes("-topmost", True)
        if popup_state["after"] is not None:
            try:
                root.after_cancel(popup_state["after"])
            except Exception:
                pass
        duration = 60000 if os.environ.get("MESTRE_DEMO_POPUP") else POPUP_MS
        popup_state["after"] = root.after(duration, hide_popup)

    def register_currency(raw):
        """Ctrl+C em moeda: soma a pilha na calculadora de farm."""
        if capture.paused:
            return None
        status, parsed = currency_capture.add(raw)
        if not parsed:
            return None
        key, label = parsed["key"], parsed["label"]
        qty_var, _value_var = add_currency_row(key, label)
        if status == "duplicate":
            total = parse_farm_number(qty_var.get())
            show_currency_popup(parsed, total, duplicate=True)
            refresh(f"⚠ {label}: essa pilha já foi somada uma vez, "
                    f"Ctrl+C repetido não soma de novo (total {total:g}).")
            return parsed
        total = parse_farm_number(qty_var.get()) + parsed["quantity"]
        qty_var.set(f"{total:g}")
        save_farm_currency_settings()
        filter_currency_rows()
        show_currency_popup(parsed, total)
        refresh(f"💰 +{parsed['quantity']} {label} somado(s) na calculadora "
                f"(total {total:g}). Registre o mapa na aba Farm.")
        return parsed

    def poll_clipboard():
        try:
            raw = root.clipboard_get()
        except Exception:
            raw = ""
        # Sequencia do Windows detecta Ctrl+C novo mesmo com o mesmo texto
        # (recopiar a mesma pedra apos Limpar); sem ela, compara o texto.
        if clipboard_gate.is_new_copy(raw, clipboard_sequence()):
            if raw and is_waystone_text(raw):
                register(raw)
            elif raw and is_tablet_text(raw):
                if state["mode"] != "uma" and state["tab"] != "▦ Tablets":
                    show_tab("▦ Tablets")
                register_tablet(raw)
            elif raw and is_currency_text(raw):
                register_currency(raw)
        root.after(300, poll_clipboard)

    def apply_language():
        lang = state["language"]
        for name, b in tab_btns.items():
            label = {"🎯 Uma por uma": "🎯 Uma por uma", "▦ Tablets": "▦ Tábuas", "🧩 Combinação": "🧩 Combo", "⚙ Opções": "⚙", "💰 Farm": "💰 Farm", "🏆 Melhores": "🏆 Top", "🔍 Detalhe": "🔍 Det."}.get(name, name)
            b.configure(text=T(label))
        objective_head.configure(text=T("1) MECÂNICA"))
        goal_head.configure(text=T("2) O QUE FARMAR"))
        map_head.configure(text=T("3) TIPO DE MAPA"))
        combo_head.configure(text=T("4) COMBINAÇÃO MAIS COMUM"))
        draw_chips()
        mode_head.configure(text=T("MODO"))
        mode_btns["uma"].configure(text=T("🎯 Uma por uma"))
        mode_btns["dez"].configure(text=T("● 10 pedras"))
        update_btn.configure(text=T("⬆ Atualizar"))
        combo_intro.configure(text=(
            "1) Copy the desired waystone with Ctrl+C.\n"
            "2) Choose mechanic and goal in the chips above.\n"
            "3) Copy the tablets and generate the best ones for it."
            if lang == "en" else
            "1) Copie a pedra desejada com Ctrl+C.\n"
            "2) Escolha a mecânica e o objetivo nos chips acima.\n"
            "3) Copie as tábuas e gere as melhores para essa pedra."))
        combo_btn.configure(text=T("🧩 Gerar melhor combinação"))
        single_name.configure(text=T("Copie uma pedra ou tábua com Ctrl+C"))
        single_next.configure(text=T("Copie a próxima pedra ou tábua com Ctrl+C."))
        for menu in (profile_menu, archetype_menu):
            menu._label_widget.configure(text=T(menu._label_text))
        pause_check.configure(text=T("Pausar captura automática (Ctrl+C)"))
        options_desc.configure(text=(
            "10 waystones (best first), tablets below with the suggested "
            "waystone. Hover to see attributes; click for reasons and "
            "warnings. Changing the objective reorders everything at "
            "once. To exit: ✕ button or right-click the icon → Exit."
            if lang == "en" else
            "Layout C verde: 10 pedras (melhor primeiro), tablets embaixo "
            "com a pedra indicada. Passe o mouse para ver os parâmetros; "
            "clique para motivos e cuidados. Trocar o objetivo reordena "
            "tudo na hora, sem recopiar. Para fechar o aplicativo: botão "
            "✕ no canto da telinha ou clique direito no ícone → Sair."))
        options_version.configure(text=(
            f"Current version: v{APP_VERSION} · Updates: "
            f"github.com/{GITHUB_REPO} (update button appears when a new "
            "version is available; one click downloads and applies it)."
            if lang == "en" else
            f"Versão atual: v{APP_VERSION} · Atualizações: "
            f"github.com/{GITHUB_REPO} (botão ↻/⬆ no canto da telinha; "
            "quando sair versão nova, ele avisa e um clique baixa e aplica)."))
        check_updates_btn.configure(text=T("↻  Verificar atualizações"))
        exit_btn.configure(text=T("✕  Sair do aplicativo"))
        for code, b in lang_btns.items():
            active = code == lang
            b.configure(bg=GOLD if active else BTN,
                        fg="#14100a" if active else GOLD)
        _draw_clear()
        draw_single()
        refresh()
        show_tab(state["tab"])

    def set_language(language):
        if language not in LANGUAGES:
            return
        state["language"] = language
        settings["language"] = language
        save_settings(settings)
        apply_language()
        refresh("Language: English." if language == "en"
                else "Idioma: Português.")

    clear_all()
    apply_language()

    if os.environ.get("MESTRE_DEMO"):
        demo_specs = [
            ("Rota Dourada", 15, 0, 45, 20, 50, 35, 110,
             ["Monsters have more Life", "Monsters are Armoured",
              "Monsters have more Accuracy", "Monsters resist Stun",
              "Players have less Cooldown Recovery",
              "Monsters have increased Stun Buildup"]),
            ("Rota do Ritual", 15, 1, 18, 22, 30, 20, 70,
             ["Monsters have more Life"]),
            ("Rota Fraca", 14, 3, 8, 4, 6, 5, 30,
             ["Monsters have more Life"]),
            ("Rota Perigosa", 15, 0, 20, 6, 10, 30, 90,
             ["-10% to all maximum Resistances",
              "Monsters Penetrate 12% Elemental Resistances",
              "Players are Cursed with Elemental Weakness",
              "Monsters have 400% increased Critical Hit Chance"]),
            ("Rota de Pedras", 15, 1, 10, 8, 12, 18, 140,
             ["Monsters have more Life", "Monsters are Armoured"]),
        ]
        demo_raws = []
        for name, tier, revives, rarity, pack, mrarity, eff, drop, mods in demo_specs:
            raw = ("Item Class: Waystones\nRarity: Rare\n"
                   f"{name}\nWaystone (Tier {tier})\n--------\n"
                   f"Revives Available: {revives}\nItem Rarity: +{rarity}%\n"
                   f"Pack Size: +{pack}%\nMonster Rarity: +{mrarity}%\n"
                   f"Monster Effectiveness: +{eff}%\nWaystone Drop Chance: +{drop}%\n"
                   "--------\nItem Level: 80\n--------\n" + "\n".join(mods) + "\n")
            demo_raws.append(raw)
            register(raw)
        demo_tablets = [
            ("Irradiated Tablet", ["Monsters have 14% increased Effectiveness",
                                   "Map has 32% increased number of Rare Monsters",
                                   "18% increased Monster Rarity",
                                   "Map has 1 additional Random Modifier"]),
            ("Ritual Tablet", ["18% increased Tribute from Monsters Sacrificed at Ritual Altars",
                               "35% increased chance for Omens",
                               "Map has 30% increased number of Rare Monsters"]),
            ("Breach Tablet", ["Map has 25% increased number of Rare Monsters",
                               "12% increased Monster Rarity"]),
            ("Delirium Tablet", ["8% increased Monster Effectiveness"]),
            ("Abyss Tablet", ["Map has 20% increased number of Rare Monsters",
                              "15% increased Rarity of Items found in this Area"]),
        ]
        for name, mods in demo_tablets:
            raw = ("Item Class: Tablets\nRarity: Rare\n"
                   f"{name}\n--------\n10 uses remaining\n--------\n"
                   "Item Level: 79\n--------\n" + "\n".join(mods) + "\n")
            register_tablet(raw)
        if os.environ.get("MESTRE_DEMO_SINGLE"):
            state["mode"] = "uma"
            draw_mode_btns()
            show_single(demo_raws[0], "waystone")
        if os.environ.get("MESTRE_DEMO_UPDATE"):
            state["update"] = {"version": "9.9.9", "url": "", "asset": None}
            _draw_update_btn()
        show_tab(os.environ.get("MESTRE_DEMO_TAB", "◆ Pedras"))
        if state["tab"] == "◆ Pedras" and state["ranked"]:
            show_attrs(state["ranked"][0]["capture_index"])
        root.geometry("+40+40")
        if os.environ.get("MESTRE_DEMO_COMBO"):
            show_tab("🧩 Combinação")
        if os.environ.get("MESTRE_DEMO_BEST"):
            show_tab("🏆 Melhores")
        if os.environ.get("MESTRE_DEMO_FARM"):
            state["farm_entries"] = [
                make_farm_entry(OBJECTIVES[0], minutes=18,
                                currencies={"divine": 2, "exalted": 24, "chaos": 80, "vaal": 3},
                                loot_divine=0.5, cost_divine=0.2),
                make_farm_entry(OBJECTIVES[0], minutes=22,
                                currencies={"divine": 1, "exalted": 36, "chaos": 110, "regal": 8},
                                loot_divine=0.8, cost_divine=0.2),
            ]
            for _name, _qty in (
                    ("Divine Orb", 1), ("Exalted Orb", 10),
                    ("Greater Orb of Augmentation", 3), ("Chaos Orb", 3),
                    ("Regal Orb", 6), ("Perfect Orb of Transmutation", 1),
                    ("Orb of Annulment", 1), ("Orb of Transmutation", 1),
                    ("Greater Orb of Transmutation", 2),
                    ("Orb of Alchemy", 2)):
                register_currency(
                    "Item Class: Stackable Currency\nRarity: Currency\n"
                    f"{_name}\n--------\nStack Size: {_qty}/20\n")
            if os.environ.get("MESTRE_DEMO_FARM_SEARCH"):
                currency_search_var.set(os.environ["MESTRE_DEMO_FARM_SEARCH"])
            farm_loot_var.set("0.6"); farm_cost_var.set("0.2")
            state["timer_elapsed"] = 16 * 60 + 42
            draw_timer()
            show_tab("💰 Farm")
            if os.environ.get("MESTRE_DEMO_FARM_MEDIAS"):
                show_farm_view("medias")
        if os.environ.get("MESTRE_DEMO_MAXIMIZE"):
            toggle_maximize()
        if os.environ.get("MESTRE_DEMO_POPUP"):
            toggle_panel(False)
            root.update_idletasks()
            if os.environ.get("MESTRE_DEMO_POPUP_TABLET"):
                show_popup(
                    "Classe do Item: Tabuas\nRaridade: Raro\n"
                    "Legendary Summons\nRitual Tablet\n--------\nTABUA\n"
                    "Adiciona Altares Ritualisticos a um Mapa\n"
                    "Restam 10 utilizacoes\n--------\n"
                    "18% de aumento de experiencia\n"
                    "13% de aumento de efetividade dos monstros\n"
                    "25% de aumento de favores adiados\n"
                    "25% de reducao do custo de tributo\n", "tablet")
            else:
                show_popup(demo_raws[0], "waystone")
        else:
            toggle_panel(True)
            panel.geometry("+12+12" if panel_max["on"] else "+112+40")

    poll_clipboard()
    root.after(1200, refresh_currency_rates)
    if not os.environ.get("MESTRE_DEMO"):
        root.after(2500, check_updates)
        def _periodic_update_check():
            check_updates()
            root.after(6 * 60 * 60 * 1000, _periodic_update_check)
        root.after(6 * 60 * 60 * 1000, _periodic_update_check)
    root.mainloop()


if __name__ == "__main__":
    main()
