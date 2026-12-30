# Pontuação — fórmula congelada v1.0

A mesma pedra/tablet, no mesmo objetivo e mesmo perfil de risco, tem
sempre a mesma nota. A nota só muda se mudar o objetivo, o perfil de
risco ou o tipo de personagem — ou se sair uma nova versão da fórmula
(SCORING_VERSION), avisada na atualização.

## Por que notas mudaram entre atualizações antigas
- v1.15: leitura em português corrigida (ex.: "Tamanho de Grupos de
  Monstros", "Chance de obtenção de Pedra-Guia", "Restam 10
  utilizações") — antes esses valores não eram lidos e a nota vinha menor.
- v1.20: mods de tablet que faltavam entraram na conta (favores
  adiados, custo de tributo reduzido, altar adicional em PT).

## Regra daqui pra frente
Qualquer mudança de peso/parser que altere nota exige subir
SCORING_VERSION e atualizar os testes dourados em
test_mestre_farm_overlay.py (pedra e tablet de exemplo, 10 objetivos).

## Cores (faixas congeladas)
- Vermelho: abaixo de 50 (ou muito perigosa)
- Amarelo: 50-59
- Intermediária: 60-69
- Verde: 70+
