# Apotheon no R36S (dArkOS)

Port manual de **Apotheon** (Alientrap, XNA/FNA) para o R36S rodando dArkOS, feito com o Muse.

> **O repositório não contém arquivos do jogo.** Você precisa da sua própria cópia legal do Apotheon no Steam (depot Linux 208752). Nada aqui baixa, distribui ou substitui os arquivos do jogo.

## Status (10 de dezembro de 2026, noite)

- ✅ Jogo abre no menu (Campaign, Online, Local, Options, Credits, Quit)
- ✅ **Campaign entra e carrega village-act1** — jogável
- ✅ **Texhalf aplicado no jogo inteiro**: 2.476 texturas cortadas pela metade mantendo ASTC 4x4 — o jogo foi de 1,9 GB para **1,19 GB**, abre rápido e renderiza nas cores originais
- ✅ O jogo agora **cabe na tela 640x480**: a roda do zodíaco do loading aparece inteira (antes era cortada na borda) e a arte do menu aparece completa
- ✅ Som confirmado de ouvido pelo Gabriel (música de lira no menu/abertura); o som do EmulationStation às vezes some ao sair do jogo — reiniciar o EmulationStation restaura
- ⚠️ **Personagem invisível**: ele anda, mas não aparece na tela — o atlas dos personagens (`packed_human_dict_texture`) será restaurado para o tamanho cheio
- ⚠️ Travadas ao se mover: o frame skip mudou de caráter — antes o jogo corria rápido demais; agora dá umas engasgadas quando o personagem se move

## Como funciona

- `Apotheon.exe` (IL .NET, neutro) roda no Mono 6.12 do PortMaster, com as libs ARM64 do Fez (`libSDL2`, `libFNA3D`, `libFAudio`, `libtheorafile`, `libsteam_api`).
- Um stub `libSteamworksNative.so` compilado no próprio R36S devolve 0/1 nas chamadas do Steam — sem ele o jogo nem abre. Achievements, nuvem e leaderboards não funcionam; o modo single-player não depende deles.
- Texturas DXT foram repassadas para ASTC 4x4 (2.477 arquivos, 0 erros): o Mali-G31 não tem DXT, e sem isso cada textura virava RGBA na RAM e o jogo morria de OOM ao entrar na fase.
- **Texhalf**: depois do repack 4x4, as texturas foram cortadas pela metade (largura e altura) mantendo o formato ASTC 4x4 — 2.476 texturas, 0 erros, 26 arquivos de fonte excluídos para o texto não borrar. É a técnica do kit do Bruno/doster00 (usada no Hades, Blade Chimera, Crypt Custodian e Skul).
- O launcher para o EmulationStation ao abrir o jogo, aplica uma sessão de memória (estilo NextOS), limpa cache, protege o processo do OOM killer e trava os gráficos no mínimo (640x480, sem sombras, sem blur).
- Áudio via PulseAudio, com autocura: o launcher mata o Pulse travado, cria a pasta de runtime com sudo e espera o ALSA liberar. O launcher usa só o serviço Pulse do sistema — nunca um daemon direto — para não roubar o áudio do EmulationStation.

## O que tentamos e o que funcionou

- **ASTC 8x8/6x6/5x5 quebrou a renderização**: o menu ficou com uma mancha preta no centro e o village-act1 ficou preto/verde (só a borda da UI aparecia). O formato 8x8 é estranho ao motor FNA/XNA, que espera DXT — no Hades o 8x8 funcionava porque o motor já usava 8x8.
- **Diagnóstico preciso** (ver `docs/apotheon-diagnosis-2026-12-10.md`): cruzando o log do jogo com a lista exata de texturas do nível (`Levels/village-act1.xml`), os culpados foram `Brushes/surface02.xnb` (o chão do nível inteiro), `Lights/light.xnb` (o falloff das luzes) e `UI/Menu/ui-loading-wheel.xnb` (a roda do zodíaco do loading). A bissecção por pasta falhou antes porque as texturas do nível carregam durante o loading, antes da linha que separava menu de nível no log.
- **Texhalf funcionou**: mantendo o formato 4x4 que renderiza certo e cortando só a dimensão, o mundo voltou a renderizar e o jogo ainda encolheu mais que com o 8x8 (1,19 GB contra 1,2 GB do 8x8). Texturas que o jogo posiciona por pixel (atlas do personagem, arte do menu) são sensíveis ao corte — por isso o personagem sumiu e será restaurado em tamanho cheio.

## Instalação

1. No Steam (PC), baixe o depot Linux: `download_depot 208750 208752` no console do Steam.
2. Compacte o conteúdo do depot e suba para o Google Drive (ou transfira direto).
3. No R36S, extraia em `/roms/ports/apotheon/gamedata/` (sem a pasta `lib64/` x86-64 e sem o binário `Apotheon` x86-64).
4. Copie `Apotheon.sh` para `/roms/ports/Apotheon.sh` e as libs ARM64 para `/roms/ports/apotheon/libs/`.
5. Rode o repack ASTC 4x4 das texturas e depois o texhalf (ver `docs/`) antes de jogar, ou o jogo morre de OOM na primeira fase.

Detalhes de cada etapa estão em `docs/`.

## Arquivos

- `Apotheon.sh` — launcher do port
- `docs/` — relatórios de cada avanço (inventário, performance, repack ASTC, lote do Bruno, som, reaplicação seletiva, diagnóstico preciso e texhalf)

## Créditos

- Bruno Alves — kit de ports e base de conhecimento ([ports-skill-kit](https://github.com/doster00/ports-skill-kit), [ports](https://github.com/doster00/ports))
- PortMaster — runtime Mono 6.12 e o padrão de launcher FNA
- Alientrap — Apotheon
