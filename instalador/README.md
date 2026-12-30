# Instalador Windows

`MestreFarm-Instalador.exe` (gerado, não vai para o git): instala em
`%LOCALAPPDATA%\MestreFarm`, cria atalhos **Mestre Farm** na Área de
Trabalho e no Menu Iniciar e abre o programa. Sem Python, sem admin.

## Gerar de novo

1. Monte `payload.zip` com o conteúdo da pasta do pacote completo
   (`MestreFarm.exe`, `app/`, `runtime/`, `LEIA-ME.txt`) nesta pasta.
2. Compile com Zig:
   `zig build-exe instalador.zig -target x86_64-windows-gnu -O ReleaseSmall --subsystem windows -femit-bin=MestreFarm-Instalador.exe`
3. Anexe o instalador na Release do GitHub junto do ZIP de atualização.
