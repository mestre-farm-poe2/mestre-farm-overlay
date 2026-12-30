# Mestre Farm Overlay — Path of Exile 2

Overlay compacto para Windows que analisa suas **pedras-guia (Waystones)** e
**tablets** de farming no Path of Exile 2 e diz, em português, quais rodar
primeiro conforme o seu objetivo de farm.

> **Segurança da conta:** o programa **não lê a memória do jogo, não modifica
> o cliente e não automatiza o personagem**. Ele só lê a área de
> transferência quando você copia um item com **Ctrl+C** no jogo (captura
> pausável nas Opções) e consulta o GitHub para verificar atualizações e o poe.ninja para as taxas das moedas.

## Como usar

1. Baixe o pacote completo na aba **Releases** e extraia a pasta inteira.
2. Abra o **`MestreFarm.exe`** (não precisa instalar Python).
   - Se o Windows mostrar o aviso do SmartScreen, clique em
     **Mais informações → Executar mesmo assim** (o programa não é assinado).
3. Clique no **ícone pequeno** sobre o jogo para abrir a telinha
   (arraste para mover; clique direito → **Sair** para fechar).
4. Escolha o **tipo de farm** nos chips (todos visíveis) e o **modo**:
   **🎯 Uma por uma** ou **● 10 pedras**.
5. Cada **Ctrl+C** numa pedra/tablet mostra um **pop-up de notificação** ao
   lado do ícone — mesmo com a telinha fechada — com a **nota**, a **cor da
   faixa** e se ela é **BOA** ou **RUIM** para o objetivo; o pop-up some
   sozinho em poucos segundos (clicar nele abre a telinha). Para tablet,
   o pop-up e o Detalhe trazem **sugestões de uso** pelos mods dela
   (ex.: favores adiados, custo de tributo, XP, efetividade).
   No modo **uma por uma**, cada **Ctrl+C** numa pedra/tablet mostra a nota
   em tamanho normal e, ao lado, nome, veredito **BOA** ou **RUIM**, com
   legenda indicando que **acima de 50 as taxas/chances são melhores** e
   explicando por que e quão boa ela é para
   o objetivo escolhido. No modo **10 pedras**, cada pedra entra já
   ordenada da melhor para a pior.
   Cores da nota: **vermelho** abaixo de 50, **amarelo** de 50 a 59,
   **intermediária** de 60 a 69 e **verde** de 70 para cima.
6. Na aba **💰 Farm** fica a **calculadora de farm no mapa**: a primeira
   tela é **Moedas lucro**, sem lista fixa: só aparecem as moedas copiadas,
   com nome e quantidade. **Ctrl+C
   numa moeda soma a pilha** na calculadora — todo item-moeda conta
   (essência, omen, runa, osso do Abismo...); a mesma pilha soma uma
   única vez por mapa — Ctrl+C repetido nela não soma de novo. Use o campo **🔎 pesquisar moeda** para achar uma específica,
   sem caixinha para marcar: ele identifica a moeda e vai somando;
   confira a quantidade,
   use o **cronômetro do mapa** (ou minutos manuais), informe loot vendido
   e custo em Divine e clique **Registrar mapa**. Em **📊 Médias** ela
   mostra lucro por hora/mapa, médias por período (tudo, última hora, hoje,
   últimos 10 mapas) e a **conversão automática das moedas**: ele soma
   quantos Divine, Chaos e Exalted você copiou e converte tudo pelas
   **taxas atuais do poe.ninja** (busca ao abrir e de hora em hora, com
   cache e taxas de reserva offline), mostrando o total embaixo nas três
   unidades — sem precisar digitar cotação. Na aba Farm os títulos de
   cima (objetivos/modo) somem para a calculadora ganhar a tela, e o
   botão **Registrar mapa** é maior, com respiro.
7. As abas de baixo são só **🎯 Uma por uma, ◆ Pedras, ▦ Tablets,
   🧩 Combo e 💰 Farm**. Na aba **🧩 Combo**, o botão **🏆 Melhores
   combinações** abre a telinha com as combinações meta por objetivo
   (pedra ideal + 3 tablets: Moedas, Ritual/únicos, Fenda, Abismo,
   Delírio, XP etc.), com o objetivo dos chips primeiro, e o botão
   **Gerar melhor
   combinação** monta a melhor pedra + tablets entre as copiadas para o
   objetivo escolhido, com as **tablets meta mais usadas pela
   comunidade** para esse objetivo. Se a pedra estiver abaixo de
   50, ele avisa **pedra fraca**, mostra o que falta e manda trocar/
   rerrolar antes de gastar tablet boa. No botão **⚙** do topo
   (Opções) dá para trocar
   o **idioma Português/English (PT/EN)**, salvo entre aberturas.
8. Depois copie até **10 tablets** do mesmo jeito: o programa ordena as
   melhores e indica **em qual pedra cada tablet combina**.
9. Passe o mouse numa pedra para ver os parâmetros; clique para motivos
   e cuidados. **Limpar / recomeçar** zera para a próxima leva.
10. O botão **⛶** no topo **maximiza a janela** (clica de novo para
    restaurar); o conteúdo cresce e se adapta organizado à tela maior.

## Atualizações

O programa verifica sozinho, ao abrir e a cada 6 horas, se saiu uma versão
nova nas **Releases** deste repositório:

- Botão **↻** no canto da telinha: verificar agora.
- Ao verificar/baixar aparece uma **telinha de carregamento**; quando a
  atualização termina, ele avisa e **fecha e reabre o aplicativo
  automaticamente** na versão nova.
- Quando houver versão nova, aparece um **selo ⬆ no ícone**, a telinha avisa
  e o botão vira **⬆ vX.Y.Z** — um clique baixa o ZIP de atualização,
  aplica (com backup da versão anterior) e reinicia o programa.

Você também pode atualizar manualmente baixando o
`mestre-farm-overlay-vX-Y-atualizacao.zip` da Release e copiando a pasta
`app` por cima da pasta existente.

## Objetivos de farm

Moedas (Divine/Chaos/Exalted) · Tablets para vender · XP / subir nível ·
Sustentar pedras-guia · Itens raros para vender · Únicos raros
(Headhunter/Mageblood) · Altares do Ritual · Fenda (Breach) · Abismo ·
Delírio. Trocar o objetivo reordena pedras e tablets na hora, sem recopiar.

## Desenvolvimento

- Código principal: `mestre_farm_overlay.py` (Python 3.12, só biblioteca
  padrão, interface Tkinter).
- Testes: `python3 test_mestre_farm_overlay.py`
- O pacote Windows embute o runtime Python oficial + Tcl/Tk ao lado do
  `MestreFarm.exe`; a pasta `build/` (runtime e instaladores) não vai para
  o repositório.
- Publicar uma versão: criar uma Release com a tag `vX.Y.Z` e anexar o
  `mestre-farm-overlay-vX-Y-atualizacao.zip` (o botão de atualização procura
  esse arquivo). Detalhes em `docs/PUBLICAR-VERSAO.md`.

## Aviso

Projeto de fã, sem afiliação com a Grinding Gear Games. Path of Exile é
marca da Grinding Gear Games. Use por sua conta e risco; as notas são
sugestões de farm, não garantia de lucro.
