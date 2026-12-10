# Apotheon no R36S (dArkOS)

Port manual de **Apotheon** (Alientrap, XNA/FNA) para o R36S rodando dArkOS, feito com o Muse.

> **O repositório não contém arquivos do jogo.** Você precisa da sua própria cópia legal do Apotheon no Steam (depot Linux 208752). Nada aqui baixa, distribui ou substitui os arquivos do jogo.

## Status (10 de dezembro de 2026)

- ✅ Jogo abre no menu (Campaign, Online, Local, Options, Credits, Quit)
- ✅ **Campaign entra e carrega village-act1** — jogável
- ⚠️ Som dentro do jogo ainda instável (investigação em andamento)
- ⚠️ Frame skip / engasgo em cenas pesadas (segunda passada de textura em andamento)

## Como funciona

- `Apotheon.exe` (IL .NET, neutro) roda no Mono 6.12 do PortMaster, com as libs ARM64 do Fez (`libSDL2`, `libFNA3D`, `libFAudio`, `libtheorafile`, `libsteam_api`).
- Um stub `libSteamworksNative.so` compilado no próprio R36S devolve 0/1 nas chamadas do Steam — sem ele o jogo nem abre. Achievements, nuvem e leaderboards não funcionam; o modo single-player não depende deles.
- Texturas DXT foram repassadas para ASTC 4x4 (2.477 arquivos, 0 erros): o Mali-G31 não tem DXT, e sem isso cada textura virava RGBA na RAM e o jogo morria de OOM ao entrar na fase.
- O launcher para o EmulationStation ao abrir o jogo, aplica uma sessão de memória (estilo NextOS), limpa cache, protege o processo do OOM killer e trava os gráficos no mínimo (640x480, sem sombras, sem blur, sem iluminação).
- Áudio via PulseAudio, com autocura: o launcher mata o Pulse travado, cria a pasta de runtime com sudo e espera o ALSA liberar.

## Instalação

1. No Steam (PC), baixe o depot Linux: `download_depot 208750 208752` no console do Steam.
2. Compacte o conteúdo do depot e suba para o Google Drive (ou transfira direto).
3. No R36S, extraia em `/roms/ports/apotheon/gamedata/` (sem a pasta `lib64/` x86-64 e sem o binário `Apotheon` x86-64).
4. Copie `Apotheon.sh` para `/roms/ports/Apotheon.sh` e as libs ARM64 para `/roms/ports/apotheon/libs/`.
5. Rode o repack ASTC das texturas (ver `docs/`) antes de jogar, ou o jogo morre de OOM na primeira fase.

Detalhes de cada etapa estão em `docs/`.

## Arquivos

- `Apotheon.sh` — launcher do port
- `docs/` — relatórios de cada avanço (inventário, performance, repack ASTC, lote do Bruno, som)

## Créditos

- Bruno Alves — kit de ports e base de conhecimento ([ports-skill-kit](https://github.com/doster00/ports-skill-kit), [ports](https://github.com/doster00/ports))
- PortMaster — runtime Mono 6.12 e o padrão de launcher FNA
- Alientrap — Apotheon
