# Como publicar uma versão nova

1. Atualize `APP_VERSION` em `mestre_farm_overlay.py` (ex.: `"1.14.0"`).
2. Rode os testes: `python3 test_mestre_farm_overlay.py`
3. Gere o ZIP de atualização com esta estrutura:

   ```
   COMO-ATUALIZAR.txt
   MestreFarm/LEIA-ME.txt
   MestreFarm/app/mestre_farm_overlay.py
   ```

   Nome do arquivo: `mestre-farm-overlay-v1-14-atualizacao.zip`
   (o botão de atualização do programa procura um `.zip` com
   "atualizacao" no nome nos anexos da Release).
4. Commit + push do código.
5. No GitHub, crie uma **Release** com a tag `v1.14.0`, título
   `Mestre Farm v1.14.0`, notas do que mudou e anexe o ZIP de atualização
   (e o pacote completo, quando o runtime mudar).

Quem já tem o programa recebe a notificação no ícone/telinha e atualiza
com um clique no botão **⬆**.
