# Apotheon — "faz tudo pro jogo rodar": status (retomada 2026-12-10 ~12:00–12:20)

Data: 2026-12-10. Tarefa aprovada pelo Gabriel ("Faz tudo pro jogo rodar").
Retomada após o acesso voltar (Filebrowser 200). Relato anterior (bloqueio
11:42–12:05) mantido abaixo no final.

## 1. SOM — CAUSA RAIZ ENCONTRADA E CORREÇÃO APLICADA (verificação pendente)

### Causa raiz (medida no teste 12:03, com watchdog)
- O jogo conecta os 2 sink-inputs (mono-sgen: 48 kHz + 16,384 kHz = os 2
  AudioEngines, trilha + SFX) no sink **auto_null** (module-null-sink).
  Sem erro no log do jogo, volume 100%, sem mute — o áudio é produzido
  e jogado no vazio. É por isso que o Gabriel não ouve nada.
- Sequência medida pelo watchdog (`/tmp/sound_watch.log`, a cada 2 s):
  t=2–6 s sink `internal_speaker` SUSPENDED (Pulse antigo, do systemd);
  t=8–10 s **nenhum sink** (pactl vazio/falha); t=12 s em diante só
  `auto_null` RUNNING; sink-inputs do jogo aparecem em t=22 s, no auto_null.
- Mecanismo: o `start_pulse` antigo fazia `systemctl --user stop` e
  IMEDIATAMENTE `pkill -9 pulseaudio`. O pkill mata o daemon do serviço
  systemd, e o `Restart=on-failure` do serviço ressuscita um segundo
  daemon que briga com o direto pelo socket `/run/user/1000/pulse/native`
  e pelo ALSA. Medido depois: 2 daemons vivos ao mesmo tempo
  (ex.: 192395 direto `--exit-idle-time=-1` + 203530/213674 do systemd
  `--log-target=journal`), pidfile sobrescrito ("PID file not mine!" no
  pulse.log), MainPID do serviço trocando a cada minuto (211361 →
  213674 → 217860 → 220083). O daemon direto chegou a criar o
  internal_speaker ("Daemon startup successful", sink criado), mas
  perdeu o socket/placa para o segundo daemon e terminou; o jogo ficou
  com o auto_null. O load único de `module-alsa-sink` (linha 115)
  corria antes do Pulse terminar de subir e não era repetido.
- Detalhe: o sink do Pulse pode sumir porque, com o sink suspenso por
  idle, o ALSA é liberado e outro daemon abre a placa (log: card
  `platform-rk817-sound` com `active_profile: off`, unload de
  module-alsa-card). O ES também segura `/dev/snd/pcmC0D0p` enquanto
  está no menu — por isso o sink real só existe com o ES parado.

### Correção aplicada (2026-12-10 ~12:14)
- Launcher `/roms/ports/Apotheon.sh`, backup
  `/roms/ports/Apotheon.sh.bak-pulse-race`; `bash -n` OK.
  Script do patch: `hidden_files/patch_pulse_race.py`.
- `start_pulse` reordenado: stop LIMPO de socket+serviço PRIMEIRO (stop
  limpo não dispara Restart=on-failure), espera o serviço ficar inativo,
  SÓ DEPOIS pkill nos órfãos e espera sumir tudo; se o serviço voltar
  sozinho, para de novo; só então sobe o daemon direto.
- Bloco do sink virou loop de até 10x: carrega `module-alsa-sink
  device=hw:0` (sem duplicar o módulo) até existir um sink real;
  registra `sinks at game start` + nº de daemons Pulse no log.
- **Verificação (teste 12:15) NÃO CONCLUÍDA**: jogo lançado 12:15:03
  com watchdog (mata o mono em ~80 s), mas o aparelho NÃO voltou após
  o teste (SSH "Connection closed", Filebrowser 000; 2 tentativas de
  reconexão, conforme a regra). O `/tmp/sound_watch.log` e o
  `log.txt` dessa rodada ainda estão no aparelho, sem leitura.
  Hipóteses: o watchdog pode não ter matado o jogo (tela parada no
  menu, ES fora, Tailscale fora) ou o Tailscale está lento para voltar.
  **Próximo passo: Gabriel olhar a tela (se o jogo estiver aberto, sair
  dele) + reabrir Tools → Tailscale; então ler os logs.**

## 2. ASTC 8x8 — FORMATO 28 CONFIRMADO, lote NÃO aplicado ainda

- Conversor `--test` validado no aparelho: pipeline decode 4x4 →
  encode 8x8 funciona (Zeus-hub0.xnb → `('ok', '8x8')`).
- **Teste de UMA textura AO VIVO (12:03): `packed_UI_dict_texture.xnb`
  (1618x892, único com essas dimensões, carregado no menu) convertido
  para formato 28 e o jogo carregou:
  `Uploading texture 37815, 1618x892 with 363776 bytes`** (era
  1.445.040 bytes em 4x4). **Formato 28 (Astc8x8EXT) FUNCIONA no
  FNA/libFNA3D do port.** (O `strings` por "astc" no FNA.dll e no
  libFNA3D não acha nada porque o mapeamento formato→GL é numérico,
  não por string — o teste empírico é a prova.)
- Backup da textura 4x4 original: `/tmp/packed_UI_dict_texture.4x4.xnb`.
  A textura 8x8 ficou NO Content (é uma conversão válida; o lote vai
  refazê-la do mesmo jeito).
- **Pendente**: backup `Content` → `Content.4x4` (1,9 GB; /roms com
  6,1 GB livres) + lote por área (≥1024 → 8x8; ≥512 → 6x6; ≥256 → 5x5;
  <256 mantém 4x4) + marcador `.astc8_done`. NÃO apagar Content.orig.
  Ferramentas no aparelho: `astc8_convert.py`, `match_menu_tex.py`
  (acha texturas carregadas no menu pelo log).

## 3. port_clocks.py — VERIFICADO, NÃO aplicado ainda

- Arquivo lido por completo no aparelho: é o script universal documentado
  (pvzfusion): RK3326 DDR 666 MHz → GPU 520 MHz (GB_GPU_MHZ, default
  520) → CPU com teto; guardas térmicas (82 °C GPU, 84 °C DDR, resume
  abaixo de 78 °C após 45 s); salva estado em
  `/tmp/pvzfusion-clocks-state.json`; `start`/`guard <pid>`/`restore`.
  Padrão de uso no UnMetal.sh (linhas 49–61): `GB_CLOCKS=1`,
  `port_clocks.py start` antes do jogo, `guard $PID` em background,
  `restore` na saída.
- **Pendente**: copiar para `/roms/ports/apotheon/port_clocks.py` e
  aplicar o mesmo padrão no `Apotheon.sh` (start/guard/restore com
  trap EXIT). Reversível (restore no trap). Não aplicado ainda porque
  a prioridade era o som + ASTC e o acesso caiu.

## 4. malloc_trim / memory guard e áudio como filemap — NÃO aplicados

- Sem evidência de ganho medida (o pico de RAM no village-act1 nunca
  foi medido com o jogo rodando). RSS do menu ~565 MB sugere streaming
  dos .xwb, não carga total — filemap provavelmente não ajuda.
  Guard/malloc_trim exige helper novo; fica para depois do ASTC 8x8.

## Não foi mexido (conforme a tarefa)

zram, swapfile, Content.orig, GC_FORCE_UNMAP, variáveis CC_*/T2_*/UA_*,
SDL_AUDIODRIVER=dummy, ALSA direto. O jogo NÃO foi aberto pelo menu
pelo Gabriel nesta retomada (só testes via SSH com watchdog + kill
em ~80 s).

## Estado do aparelho (último contato 12:15, antes do teste 2)

- ES ativo, RAM 214/895 MB, /roms 6,1 GB livres, Pulse com sink
  internal_speaker (antes do teste). Após o teste 12:15, aparelho
  inacessível (SSH fechado, Filebrowser 000) — aguardando retorno.

## Próximos passos (quando o acesso voltar)

1. Gabriel sai do jogo (se estiver aberto) + reabre Tools → Tailscale.
2. Ler `/tmp/sound_watch.log` + `log.txt` do teste 12:15: sink-inputs
   foram para internal_speaker? Se sim, som CORRIGIDO.
3. Backup Content.4x4 + lote ASTC 8x8 + `.astc8_done`.
4. Aplicar port_clocks.py no launcher (padrão UnMetal).
5. Teste SSH ~90 s com watchdog: jogo abre, ES volta, RAM/swap, sink.
6. Só então avisar o Gabriel para testar pelo menu.

---

## Relatório anterior (11:42–12:05, BLOQUEADO por acesso)

- Teste de som lançou o Apotheon via SSH com `nohup` (sem `timeout`).
  O jogo abriu no aparelho e ficou parado no menu (sem input por SSH).
- R36S inacessível por ~15 min (SSH fechado, Filebrowser 000).
- Causa provável: o launcher para o EmulationStation e o Tailscale
  morre junto com o ES — o tailscaled foi aberto pelo menu Tools,
  dentro da sessão do ES.
- Verificado antes de perder o acesso: jogo parado, ES ativo, RAM
  212/895 MB, /roms 6,1 GB livres; log confirma Campaign ENTROU
  (World Trigger, MapTutorial, FIGHT_TIME, sem crash novo; mais recente
  Crash_306 das 11:21); Pulse sink internal_speaker IDLE sem
  sink-inputs (jogo parado); astcenc.aarch64 v5.3.0 presente;
  `/roms/ports/unmetal/port_clocks.py` existe; Content 1,9 GB (ASTC 4x4)
  + Content.orig 1,1 GB (DXT); 3.125 .xnb no total.
- Som não diagnosticado então; ASTC 8x8 com conversor pronto mas lote
  não aplicado (faltava verificar formato 28 — verificado agora, item 2);
  port_clocks.py não verificado então (verificado agora, item 3).

---

## Atualização final — 2026-12-10 12:47–13:20 (lote 8x8 + clocks + teste + tela preta + ES)

### 1. ASTC 8x8 — LOTE APLICADO (12:47–13:01)

- Backup `Content` → `Content.4x4` (1,9 GB, rc=0 às 12:52:49). `Content.orig` (DXT, 1,1 GB) NÃO apagado.
- Lote com o conversor no aparelho (`/roms/ports/apotheon/astc8_convert.py`).
  Final (3.125 arquivos): keep-4x4 1.781 (<256, intencional); ok 5x5: 369;
  ok 6x6: 152; ok 8x8: 174; skip-nao-4x4 (fmt 28): 1 (packed_UI_dict_texture,
  já convertida às 12:03); "erro": 648 — todos .xnb LZ4 (flags 0x81),
  deixados intactos (1,1 MB comprimido / 5,7 MB descomprimido, maioria
  SpriteFonts — impacto de RAM desprezível).
- Content 1,9 GB → 1,2 GB; `.astc8_done` criado 13:01:36; /roms 4,9 GB livres.
- 0 erros de conversão.

### 2. port_clocks.py — APLICADO (~12:53)

- Copiado `/roms/ports/unmetal/port_clocks.py` → `/roms/ports/apotheon/port_clocks.py`.
- Launcher patchado (backup `.bak-clocks`, `bash -n` OK): `GB_CLOCKS` default 1,
  `GB_GPU_MHZ=520`, `GB_CPU_MAX_MHZ=0`, start antes do mono, `guard $MONO_PID`
  em background, `restore` após `wait` e no trap EXIT, log `$GAMEDIR/clocks.log`.
- Verificado standalone: DDR 666 MHz, GPU 520 MHz, governor performance, restore rc=0.

### 3. Teste final SSH ~13:02 (timeout 110 + watchdog mata mono ~80 s)

- Mono apareceu tarde (~t=85 s, 617.756 KB RSS), morto às t=90 s.
- clocks.log: DDR 666/GPU 520 aplicados e restaurados; ES voltou (pid 284256, 13:04);
  RAM de volta a 207/895 MB; sysctls restaurados (swappiness 100, DDR 528, GPU 400).
- Log do jogo: 218 uploads de textura, 0 erros/exceções, sem crash novo
  (mais recente segue Crash_306). Tamanhos conferem com os blocos ASTC
  (ex.: 1820x1024 → 466.944 = 8x8; 1618x892 → 363.776 = 8x8).

### 4. SOM — CONFIRMADO DE OUVIDO PELO GABRIEL (13:07–13:16)

- Gabriel: som funcionando "com som e tudo mais"; a musiquinha da abertura
  do menu (lirinha) tocou. A correção do Pulse/auto_null (~12:14) está
  confirmada na prática, não só no log (12:15 já mostrava sink-inputs
  do mono no internal_speaker RUNNING, um só daemon, zero erros de áudio).

### 5. TELA PRETA NO CENTRO — REGRESSÃO VISUAL, CAUSA NÃO É O FORMATO ASTC

Descrição corrigida do Gabriel (13:16): ele só via as BORDAS da tela; o
CENTRO ficou uma MANCHA PRETA, não um quadrado — como tela quebrada
soltando líquido, uma mancha espalhada. Não conseguiu ver nada do jogo.
(O relato anterior dizia "tela verde"; a descrição detalhada dele é
mancha preta no centro + bordas visíveis.) O jogo abriu rápido e saiu
sozinho (temporizador do teste).

Investigação do enum (PROVA por desmontagem, sem custo de bateria):
- `monodis` no FNA.dll do port: NENHUM identificador "Astc" — o enum
  C# não tem os nomes, mas isso não importa: o XNB guarda só o inteiro.
- `libFNA3D.so.0` (não-stripped) contém a tabela de formatos internos
  em .rodata (offset de arquivo 0x76968): 32 entradas; idx 28 = 0x93B0
  (ASTC 4x4), 29 = 0x93B2 (5x5), 30 = 0x93B4 (6x6), 31 = 0x93B7 (8x8)
  — SOMENTE os 4 tamanhos quadrados, sem 5x4/6x5/8x5/8x6. O alinhamento
  com o enum FNA3D (Depth16/24/24Stencil8 + XNA + DxtSRgb + Bc7 + ASTC)
  confere entrada por entrada (Color→0x8058, Dxt1→0x83F1, etc.).
  Os códigos do XNB (25/26/27/28) são o enum C# = FNA3D − 3 (offset
  dos 3 formatos de profundidade). Ou seja: **25=4x4, 26=5x5, 27=6x6,
  28=8x8 está CORRETO. NÃO re-rodar o lote com outros códigos.**
- Decode round-trip (astcenc -dl) dos 3 suspeitos principais, todos
  válidos: `UI/neardeath.xnb` (fmt 28, 1820x1024, 466.944 bytes = 8x8,
  rc=0), `UI/Menu/main-menu.xnb` (fmt 28, 1920x1080, 518.400, rc=0),
  `UI/Menu/ui-main-background01.xnb` (fmt 28, 2880x1080, 777.600, rc=0).
- Conclusão: o conversor e os arquivos estão certos; a falha é em tempo
  de renderização no aparelho, não nos dados.

Suspeito principal agora: **port_clocks (GPU 520 MHz / DDR 666)**.
É a primeira vez que o jogo roda com overclock — e a primeira vez que
a tela sai assim. Artefato de GPU instável (mancha escura espalhada)
combina com overclock num aparelho de 2023 com bateria fraca. Alternativa:
um driver quirk do Mali com alguma textura 8x8 específica (ex.: 1820x1024
não é múltiplo de 8), mas o 4x4 já tinha não-múltiplos (1625x1625) e
renderizava bem.

Próximo passo proposto (NÃO executado ainda — precisa avisar o Gabriel
antes, ele quer fotografar): UM teste curto com `GB_CLOCKS=0` (clocks
desligados, texturas 8x8 mantidas), timeout 90 s, Gabriel olhando a tela.
- Se a tela voltar ao normal → culpa dos clocks: desligar clocks
  (ou baixar GPU para ~480 MHz) e manter o 8x8.
- Se a mancha persistir → restaurar só as texturas de menu/fundo de
  `Content.4x4` (main-menu, ui-main-background01/02, menu-surface,
  neardeath, packed_UI_dict_texture) e retestar.

### 6. EmulationStation — comportamento verificado + endurecido (recado do Bruno)

O pedido do Bruno: ES fecha SÓ ao entrar no jogo e volta sozinho ao sair,
inclusive em crash. Verificação do launcher atual:
- Fecha: só quando o jogo entra — o .sh lançado pelo ES se relança via
  `systemd-run --unit="apotheon-port"` (linha 15) e SÓ a unidade
  desacoplada para o ES (linha 16); `keepes` mantém o ES aberto.
  O ES precisa estar parado antes do mono abrir o display (KMSDRM:
  só um mestre de DRM; ES segurando a tela/ALSA impede o jogo).
- Volta: `ExecStopPost=+/bin/systemctl start emulationstation` na
  unidade (mecanismo principal; roda quando a unidade para por qualquer
  motivo, inclusive OOM kill do mono). Confirmado nos testes 12:15 e
  13:02 (ES ativo minutos depois).
- GAP ENCONTRADO: o trap EXIT do launcher só restaurava sysctls/clocks
  — se o ExecStopPost falhasse, nada mais religava o ES.
- CORREÇÃO APLICADA (13:19): backup `.bak-es-trap`; trap EXIT agora
  religa o ES como segunda camada (só se `PORT_DETACHED=1` e o ES não
  estiver ativo; loga "trap: restarting ES" em log.txt); `bash -n` OK.
  O trap TERM/HUP/INT chama `exit 143` → dispara o EXIT → cobre
  kill/TERM; SIGKILL não pode ser capturado, mas aí o ExecStopPost
  cobre (a unidade para quando o processo principal morre).
- Guarda testada: com ES ativo, a condição avalia SKIP (não reinicia
  à toa). ES ativo, RAM 225/895 MB, /roms 4,9 GB livres no último contato.

### Não mexido

zram, swapfile, Content.orig, GC_FORCE_UNMAP, CC_*/T2_*/UA_*, dummy/ALSA.
Bateria: R36S de 2023, bateria fraca, drena rápido com SSH/Tailscale;
Gabriel deixou na tomada carregando — testes devem ser curtos e diretos,
sem deixar o jogo aberto à toa.

---

## Correção do fundo preto do menu — 2026-12-10 13:32–13:34

### Fato novo: o teste GB_CLOCKS=0 também mostrou a mancha

- Gabriel aprovou o teste curto com clocks desligados e fotografou a tela
  (2 fotos, 13:28): o menu aparece com a moldura verde do vaso nas
  bordas e o CENTRO PRETO, sem o fundo. O teste rodava ainda quando ele
  fotografou; depois o acesso caiu (Tailscale) e voltou às 13:32.
- Conclusão: **NÃO é o overclock** — a mancha persiste com clocks
  desligados. Suspeita agora: as texturas de fundo/menu convertidas
  no lote ASTC 8x8 (o fundo grande do menu não renderiza em 8x8 no Mali).

### Texturas do menu/fundo restauradas para ASTC 4x4 (13:32–13:33)

Verificação antes: no Content todas estavam em formato 28 (8x8);
no Content.4x4, formato 25 (4x4) — exceto `packed_UI_dict_texture`,
que já era 8x8 no Content.4x4 (convertida às 12:03, antes do backup);
o 4x4 original dela sobreviveu em `/tmp/packed_UI_dict_texture.4x4.xnb`
(1.445.125 bytes, 12:03).

Restauradas (7 arquivos, todos conferidos formato 25 = Astc4x4EXT,
byte-idênticos aos originais via `cmp`):

| Arquivo | Dimensões | Tamanho 4x4 restaurado |
| --- | --- | --- |
| packed_UI_dict_texture.xnb | 1618x892 | 1.445.125 bytes (do /tmp) |
| UI/Menu/main-menu.xnb | 1920x1080 | 2.073.685 bytes |
| UI/Menu/menu-surface.xnb | 2248x1452 | 3.264.181 bytes |
| UI/Menu/menu-surface-old.xnb | 3000x2122 | 6.372.085 bytes |
| UI/Menu/ui-main-background01.xnb | 2880x1080 | 3.110.485 bytes |
| UI/Menu/ui-main-background02.xnb | 2520x1080 | 2.721.685 bytes |
| UI/neardeath.xnb | 1820x1024 | 1.863.765 bytes |

- As versões 8x8 desses 7 arquivos foram guardadas em
  `gamedata/Content.8x8-menu/` (5,1 MB) — nada foi perdido.
- Cópia durável do 4x4 de packed_UI salva em
  `/roms/ports/apotheon/packed_UI_dict_texture.4x4.xnb` (o /tmp pode
  ser limpo).
- Content agora: 1,3 GB (era 1,2 GB só-8x8). Content.4x4 (1,9 GB) e
  Content.orig (1,1 GB) intactos; /roms com 4,9 GB livres.
- `.astc8_done` continua presente, mas o estado agora é MISTO:
  resto do jogo em 8x8/6x6/5x5, só essas 7 texturas de menu em 4x4.

### Overclock DESLIGADO por padrão (13:33)

- Launcher `/roms/ports/Apotheon.sh`, backup
  `.bak-clocks-off`: linha 169 mudou de `${GB_CLOCKS:-1}` para
  `${GB_CLOCKS:-0}` — os clocks só ligam se `GB_CLOCKS=1` for
  passado explicitamente. `bash -n` OK; diff confirma só essa linha.
  O trap de restore continua (só age se CLK=1).

### Estado final do aparelho (13:33)

- Jogo NÃO rodando; ES ativo desde 13:30; som NÃO mexido (confirmado
  funcionando pelo Gabriel — música do menu tocou).
- **NÃO foi feito teste via SSH desta vez, conforme a tarefa.**
  Pendente: Gabriel abrir o Apotheon pelo menu e ver se o fundo do
  menu voltou; fotografar se a mancha persistir. Se o fundo voltar,
  o culpado estava entre essas 7 texturas (provável: background01/02
  ou main-menu). Se persistir, próximo passo: restaurar o restante
  das texturas de UI de Content.4x4 ou investigar o framebuffer.

---

## Mancha verde/preta no menu — investigação decisiva 2026-12-10 13:36–13:39

### Evidência nova do Gabriel (abertura pelo menu ~13:34)

- O jogo entrou MUITO RÁPIDO: menos de 5 s do clique até entrar —
  o carregamento melhorou muito com as texturas leves (8x8).
- A mancha verde com borda verde e mancha no meio estava lá DE NOVO,
  igual — DEPOIS da restauração das 7 texturas de menu para 4x4.
- O jogo estava SE MOVIMENTANDO: a área verde é onde ele consegue ver
  o jogo — a mancha não é uma tela parada; o fundo do menu não aparece,
  mas o jogo atrás se move.
- Desta vez estava SEM SOM de novo — o som some e volta entre
  aberturas (instabilidade do Pulse persiste).

### PROVA de que as 7 texturas restauradas NÃO são a causa

Log da abertura do Gabriel (13:34:32, `log.txt` reescrito a cada
lançamento, 1.145 linhas): as 6 texturas grandes de fundo foram
carregadas NESTA abertura, TODAS como ASTC 4x4 (tamanho = 1 byte/px):

| Textura | Dimensões | Bytes no log | Formato |
| --- | --- | --- | --- |
| packed_UI_dict_texture | 1618x892 | 1.445.040 | 4x4 ✓ |
| main-menu | 1920x1080 | 2.073.600 | 4x4 ✓ |
| menu-surface | 2248x1452 | 3.264.096 | 4x4 ✓ |
| ui-main-background01 | 2880x1080 | 3.110.400 | 4x4 ✓ |
| ui-main-background02 | 2520x1080 | 2.721.600 | 4x4 ✓ |
| neardeath | 1820x1024 | 1.863.680 | 4x4 ✓ |

Os arquivos 4x4 são byte-idênticos aos que renderizavam o menu
perfeito às 08:59 — e o fundo CONTINUA preto/verde. **O dado da
textura está exonerado; a causa é um ESTADO DE RENDERIZAÇÃO, não
o arquivo.**

### Causa mais provável: NoLighting=true (launcher, lote do Bruno 10:42)

Evidência no próprio `Apotheon.exe` (strings):

- O fundo do menu NÃO é uma imagem plana: é uma superfície com
  **bump-mapping** — `PrepareScreenEffect_MainMenuBumpmapping`,
  `PrepareScreenEffect_MainMenuSurfaces`, `MenuBumpMap`,
  `BumpmappingEffect`, `LightPosition` / `LightPositionNew`,
  `NoBumpmappingLightPositionChange`, `get_ScreenLayerLighting`.
- O launcher trava `NoLighting=true` no Config-7.cfg (linha 159 do
  `Apotheon.sh`; config atual confirma `<NoLighting>true</NoLighting>`).
  Sem luz, a superfície com bump-mapping renderiza PRETA (termo
  difuso zero) — enquanto sprites planos (logo da Alientrap, moldura
  do vaso, título, opções) não usam luz e renderizam normais.
  **Isso explica exatamente o sintoma: logo OK, moldura verde OK,
  centro preto.**
- Linha do tempo: menu perfeito na foto das 08:59 (ANTES do
  NoLighting, aplicado às 10:42 no lote do Bruno); mancha vista
  pela primeira vez no teste das 13:02.
- Por que o jogo "se move" mesmo com a luz desligada: a posição da
  luz continua animando (`LightPosition`/`LightPositionNew`), o
  fundo tem pan lento, e a UI plana anima (roda de loading, seleção).
  A área verde em movimento é o brilho especular/varredura da luz
  nas bordas + o pan do fundo — só a superfície difusa iluminada
  está preta. O centro é a mancha preta; as bordas verdes são o
  resto do efeito + a moldura.

### Suspeito secundário (se NoLighting=false não resolver)

- `UI/Menu/bumpmap.xnb` (o mapa de normais do efeito do menu)
  continua em ASTC 8x8 (665.941 bytes, convertido 12:59) — NÃO estava
  entre as 7 restauradas. Também seguem convertidos: `ui-main-title`
  (23.605), `vignette` (251.253), `ingame-menu` (518.485). Se o fundo
  não voltar com a luz ligada, o próximo passo é restaurar o
  `bumpmap.xnb` (e esses 3) de `Content.4x4` (lá ele tem 2.650.469
  bytes) e retestar. NÃO restaurar tudo de uma vez — um passo por vez.

### Tentativa de correção: NoLighting=false — ESTADO DESCONHECIDO

- Às ~13:39 tentei aplicar (backup
  `/roms/ports/Apotheon.sh.bak-nolighting-off` + trocar o sed da linha
  159 de `false→true` para `true→false` + pôr
  `<NoLighting>false</NoLighting>` no Config-7.cfg). A conexão SSH
  caiu NO MEIO do comando e 3 tentativas de reconexão falharam
  (Filebrowser 000). **NÃO SE SABE se o backup foi criado nem se o
  sed foi aplicado. NÃO afirmar ao Gabriel que a correção está
  aplicada.** Quando o acesso voltar: verificar o conteúdo da linha
  159 e a existência do backup; se não estiver aplicado, aplicar e
  conferir com `bash -n` + `grep`.

### Som oscilando entre aberturas (achado secundário, áudio NÃO mexido)

- Na abertura das 13:34 o log registra `sinks at game start:
  0 internal_speaker` + **1 daemon** (335011) — e mesmo assim o
  Gabriel ficou SEM SOM. O `pulse.log` mostra
  `E: [pulseaudio] pid.c: PID file '/run/user/1000/pulse/pid' not mine!`
  — a corrida de 2 daemons (que a correção de ~12:14 deveria ter
  eliminado) PERSISTE: algum segundo daemon sobrescreve o pidfile.
  O som funciona em algumas aberturas e some em outras. Isso precisa
  de uma investigação própria do Pulse (não feita aqui; áudio não
  mexido nesta tarefa).

### Próximo teste exato (Gabriel, pelo menu)

1. Gabriel reabre Tools → Tailscale (acesso caiu às ~13:39).
2. Eu verifico/aplico o NoLighting=false no launcher (com backup) e
   confirmo com `grep`.
3. Gabriel abre o Apotheon pelo menu e fotografa: se o fundo do menu
   voltar (vaso laranja, sem mancha) → causa era o NoLighting;
   manter `NoLighting=false` no launcher. Se a mancha persistir →
   restaurar `bumpmap.xnb` (+ `ui-main-title`, `vignette`,
   `ingame-menu`) de `Content.4x4` e retestar.
4. Não mexido nesta tarefa: zram/swapfile, Content.orig,
   Content.4x4, áudio/Pulse, clocks (seguem desligados por padrão).

---

## Rodada 2026-12-10 13:57–14:05 — bumpmap restaurado + som investigado no log 13:54

### 0. NoLighting=false CONFIRMADO aplicado (hipótese NoLighting MORTA)

- Config-7.cfg: `<NoLighting>false</NoLighting>` (conferido 13:57).
- Launcher: sed agora é `s|<NoLighting>true</NoLighting>|<NoLighting>false</NoLighting>|`;
  backup `.bak-nolighting-off` existe (13:45, 10.959 bytes).
- O jogo rodou 13:54–13:55:34 com a luz ligada e a foto do Gabriel
  às 13:55 mostra a mancha verde/preta IGUAL. **NoLighting não era
  a causa (ou não era a única).**

### 1. Texturas do efeito do menu restauradas para ASTC 4x4 (14:03)

Restauradas de `Content.4x4` → `Content` (backup das versões 8x8 em
`gamedata/Content.8x8-menu/UI/Menu/`, ao lado das 7 anteriores):

| Arquivo | Tamanho 4x4 restaurado | Era (8x8) |
| --- | --- | --- |
| UI/Menu/bumpmap.xnb | 2.650.469 bytes | 665.941 |
| UI/Menu/ui-main-title.xnb | 51.829 bytes | 23.605 |
| UI/Menu/vignette.xnb | 564.085 bytes | 251.253 |
| UI/Menu/ingame-menu.xnb | 2.073.685 bytes | 518.485 |

- Verificação: `cmp` byte-idêntico ao `Content.4x4` nos 4 arquivos
  (CMP_OK); byte de formato no offset 65 do XNB: **25 (Astc4x4EXT)**
  no restaurado vs 28 no backup 8x8.
- Prova de que o jogo carrega o bumpmap no menu: no log da abertura
  13:54 há **1 upload de 665.856 bytes** (= dado ASTC 8x8 do bumpmap).
  Na próxima abertura deve aparecer o upload de ~2.650.384 bytes (4x4).
- Content agora: 11 texturas de menu/fundo em 4x4 (as 7 anteriores +
  essas 4); resto do jogo segue 8x8/6x6/5x5. Content.4x4 e
  Content.orig intactos; /roms com 4,9 GB livres (antes da restauração;
  acréscimo líquido ~3,9 MB).
- Uma chamada SSH de restauração caiu no meio (serviço reiniciado);
  verificado depois que NADA tinha sido aplicado e refeita do zero.

### 2. SOM do jogo na abertura 13:54 — log completo lido, SEM erro de áudio

Log do jogo (`log.txt`, 515 linhas, reescrito 13:54, jogo saiu
13:55:34 via trap "restarting ES"):

- **Zero erros de áudio no log do jogo**: nenhum `SDL/OpenAL/FAudio/
  AudioEngine/SoundEffect/Failed to open audio`. O jogo não registra
  nenhuma falha de áudio.
- Setup no início do jogo, todo correto: `sinks at game start:
  0 internal_speaker IDLE`, **1 daemon** (PID 5344), `PULSE_SERVER=
  unix:/run/user/1000/pulse/native`, `SDL_AUDIODRIVER=pulse`, socket
  presente (`/run/user/1000/pulse/native`, 13:54).
- `pulse.log` (365 linhas, 1 startup só): os únicos clientes
  registrados são os 10 `pactl` do loop de verificação do launcher
  (Created 0–9, todos liberados). **Nenhum cliente mono, nenhum
  sink-input.** MAS é **inconclusivo**: o `restore_pulse` mata o
  daemon com `pkill -9` e o log em arquivo usa buffer stdio — até
  ~4 KB do fim do log podem se perder no SIGKILL. Não dá para
  afirmar que o jogo nunca conectou.
- Volume/mute OK: ALSA Master 65% [on], sink Pulse 65%, Mute: no.
- Fato novo: o aparelho **reiniciou às 13:52** (`system boot
  2026-12-10 13:52`; `uptime` 7 min às 14:00). O jogo rodou 2 min
  depois do boot — a primeira abertura após o reboot ficou sem som,
  enquanto as aberturas da manhã (13:07–13:16, mesmo aparelho ligado
  há horas) tinham som. Correlação, não prova.
- A corrida de 2 daemons PERSISTE agora: 6757 (direto,
  `--exit-idle-time=-1`, iniciado 13:55:35, 1 s depois do ES voltar)
  + 13873 (systemd, `--log-target=journal`, iniciado 14:00:01 —
  disparado pelo meu próprio `pactl` via ativação por socket).
  Origem do 6757 NÃO explicada: não é o wrapper do ES (não há
  `pulse` em `/usr/bin/emulationstation/emulationstation.sh`) nem
  o `restore_pulse` (seu `systemctl --user start` falhou 2x, linhas
  513/515 do log: "Failed to connect to user scope bus"). Fica como
  pergunta aberta.
- ES tem som de novo (Gabriel), mas agora não há sink-inputs no
  Pulse — o ES provavelmente toca via ALSA direto, ou a música não
  está tocando neste instante. Áudio do sistema NÃO mexido nesta
  tarefa.

### 3. Observador de áudio no launcher (diagnóstico, 14:04)

- Launcher backup `.bak-sndwatch`; patch com `bash -n` OK.
- Após o `MONO_PID=$!` (linha 183), o launcher agora grava
  `sound_watch.log`: a cada 5 s, enquanto o mono viver,
  `pactl list sink-inputs short` com carimbo de hora. Termina
  sozinho quando o mono morre; só LÊ, não mexe no áudio.
- Motivo: o Tailscale cai com o jogo, então não dá para ver os
  sink-inputs ao vivo por SSH; na próxima abertura do Gabriel o
  arquivo dirá, com certeza, se o jogo abriu stream de áudio.
- `restore_pulse()` intacto (linhas 60/76/192, conferido).

### Não mexido nesta rodada

zram, swapfile, Content.orig, Content.4x4, clocks (desligados por
padrão), áudio do sistema (nenhum daemon morto/criado à mão fora do
que o launcher já faz; o daemon systemd 13873 surgiu pela minha
própria chamada `pactl`, via socket activation).

### Próximo teste exato (Gabriel, pelo menu)

1. Gabriel reabre Tools → Tailscale (acesso caiu de novo ~14:05).
2. Gabriel abre o Apotheon pelo menu e fotografa o menu: se o fundo
   voltar (vaso laranja, sem mancha) → o culpado era o bumpmap 8x8
   (ou uma das 4 restauradas); manter as 11 texturas em 4x4. Se a
   mancha persistir → o problema não é textura de menu: próximos
   passos seriam restaurar o restante das texturas de UI de
   `Content.4x4` OU investigar o framebuffer/efeito de tela
   (`PrepareScreenEffect_MainMenu*`) no Mali.
3. Som: ouvir se a música do menu toca. Depois que ele sair do jogo,
   eu leio o `sound_watch.log`: se houver sink-inputs do mono →
   o jogo abriu áudio e o problema é outro (ex.: sink trocado no
   meio do jogo); se estiver vazio → o jogo nunca abriu stream
   (FAudio não conectou) e a investigação foca nisso.

---

## Reversão TOTAL para ASTC 4x4 — 2026-12-10 14:20–14:32 (a pedido do Gabriel)

### Pedido do Gabriel (14:16)

"No menu tava bom, no jogo já tá ruim, de novo, tá a mesma coisa.
Faz o que você fez no menu no jogo inteiro." Ou seja: as 11 texturas
de menu em 4x4 corrigiram o menu, mas dentro do jogo (Campaign /
village-act1) o defeito voltou igual — as texturas em 8x8/6x6/5x5
também falham dentro do jogo. Ele pediu para aplicar no jogo inteiro
o que foi feito no menu.

### Interrupção: reboot do aparelho no meio da 1ª tentativa

- 1ª tentativa lançada ~14:21 (cp -a para o backup): o aparelho
  **reiniciou** (~14:22–14:23; `uptime` 1 min às 14:24:28, ES
  recomeçou às 14:22). O `cp` morreu no meio (backup parcial de
  647M) e o script em /tmp sumiu com o reboot (tmpfs).
- Parcial removido (`rm -rf`, 4,9 GB livres de volta) e refeito do
  zero com script em local persistente
  (`/roms/ports/apotheon/restore4x4.sh`, log
  `/roms/ports/apotheon/restore4x4.log`), backup via rsync
  (resumível), lançado com `setsid nohup`. Sem novo reboot
  (uptime 10 min ao fim).

### Resultado (log completo em `restore4x4.log`, fim 14:31:45)

| Item | Antes | Depois |
| --- | --- | --- |
| Content | 1,3 GB (misto 8x8/6x6/5x5 + 11 menu 4x4), 4.773 arquivos | **1,9 GB, 4.773 arquivos** |
| Content.4x4 | 1,9 GB, 4.773 arquivos | intacto, 1,9 GB |
| Content.8x8-full (NOVO backup do estado misto) | não existia | **1,3 GB, 4.773 arquivos** |
| Content.orig (DXT) | 1,1 GB | intacto, 1,1 GB |
| /roms livre | 4,9 GB | **3,0 GB** |
| Marcador `.astc8_done` | presente (obsoleto) | renomeado para `.astc8_done.reverted-2026-12-10` |

### Verificações

- `rsync -a` do backup rc=0; `rsync -a --delete` da restauração rc=0.
- **`diff -rq Content.4x4 Content`: rc=0, 0 diferenças — o Content
  está byte-idêntico ao Content.4x4.**
- Contagem de arquivos: Content = Content.4x4 = Content.8x8-full
  = 4.773.
- Varredura do byte de formato (offset 65) de todos os .xnb:
  Content e Content.4x4 com distribuição idêntica — **2.476
  texturas em formato 25 (Astc4x4EXT)** e só 1 em 28 (o
  `packed_UI_dict_texture`, que já era 8x8 no próprio backup 4x4
  desde o teste das 12:03); zero arquivos em 26/27. No backup
  Content.8x8-full, o estado misto está preservado (25: 1.792,
  26: 369, 27: 152, 28: 166). (Os demais valores de byte 65 são
  de .xnb não-textura/LZ4, onde o offset não é o campo de formato.)
- `Content.8x8-menu/` (6,5 MB, backups das 11 texturas de menu)
  mantido — redundante com o Content.8x8-full, mas inofensivo.
- **Não mexido**: zram/swapfile, Content.orig, Content.4x4,
  clocks (desligados por padrão), áudio, launcher. Jogo NÃO rodando
  durante a cópia; ES ativo.

### Custo conhecido (avisado na tarefa)

O jogo volta de ~1,2 GB para 1,9 GB e a RAM em jogo sobe — mas esse
estado 4x4 já foi provado jogável em village-act1 às 11:31, com o
lote do Bruno ativo (parar ES, sessão de memória, drop_caches,
oom_score_adj, NoLighting — NoLighting hoje é `false` no launcher,
o que não afeta RAM).

### Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon pelo menu, entrar na Campaign (Continue) e ver
   se o mundo de village-act1 renderiza (sem mancha preta).
2. Se renderizar certo → o culpado eram as texturas 8x8/6x6/5x5
   dentro do jogo; manter tudo em 4x4. Se a mancha persistir
   dentro do jogo mesmo com TUDO em 4x4 → o problema não é textura:
   investigar framebuffer/efeito de tela no Mali (ou o bumpmap do
   mundo, se houver).
3. Se precisar voltar ao estado leve por RAM: o backup
   `Content.8x8-full` restaura o estado misto com
   `rsync -a --delete Content.8x8-full/ Content/`.

---

## Reaplicação SELETIVA de texturas leves — 2026-12-10 15:11–15:15

### Pedido do Gabriel (15:02–15:11)

O jogo rodou com tudo em 4x4 e village-act1 renderizou certo, mas o
frameskip voltou (RAM pesada). Ele pediu "aquele esquema da textura,
colocar as texturas que não vão quebrar o jogo" — deixar leve só as
que não quebram. Vídeo do frameskip a caminho (não recebido até o fim
desta tarefa).

### O que foi feito

Reaplicadas as versões leves (de `Content.8x8-full`) de **685
texturas**, mantendo em 4x4 as **11 de menu/fundo**. Lista exata em
`/roms/ports/apotheon/selective_light_candidates.txt` (regenerável
com `selective_scan.py` apontando CUR para `Content.4x4`).

| Item | Antes | Depois |
| --- | --- | --- |
| Content | 1.941.649.139 bytes (1,9 GB) | **1.236.610.195 bytes (1,2 GB)** |
| Economia | — | **~705 MB** |
| /roms livre | 3,0 GB | **3,7 GB** |
| Leves reaplicadas | 0 | **685** (5x5: 369, 6x6: 150, 8x8: 166) |
| Em 4x4 restantes | 2.476 | **1.791** (+ packed_UI_dict_texture, 8x8 nos dois) |

Por diretório: Brushes 300, Levels 113, UI 80, GameObjects 71,
Animation 27, SeaMaps 27, Worldmap 26, Particles 23, Lights 6,
raiz do Content 12 (packed_*_dict, water_noise, _blurgradient,
dizziness_noise, alientrap_black).

### O que o village-act1 carrega (log 14:44, 533 uploads)

Split na linha 523 ("Loading village-act1"): 223 uploads de menu,
310 de nível. Cruzamento por tamanho de dados (arquivo − 85 bytes
de cabeçalho XNB): **189 candidatos** batem com uploads da fase do
nível (Brushes 137, Levels 42, GameObjects 3, Lights 4, UI 2,
dizziness_noise 1) — lista em `selective_level_candidates.txt`.
Ressalva: o cruzamento é por tamanho, e arquivos diferentes
compartilham o mesmo tamanho — os 189 são um superconjunto dos que
o nível realmente carregou. 62 candidatos só no menu; **434 não
foram carregados nesta abertura** (risco zero para village-act1).

### Verificações

- rsync seletivo `--files-from` rc=0 (30 s).
- Re-varredura do byte de formato: Content 25: 1.791 / 26: 369 /
  27: 152 / 28: 167 — exatamente o esperado (a diferença de 1 em
  25/28 vs. o lite é o packed_UI_dict_texture, 8x8 nos dois; os 2
  em 27 a mais são .xnb LZ4 cujo byte 65 não é formato).
- 11 de menu conferidas em 4x4 (check vazio); `cmp` 3/3 OK contra
  o lite (Animation/giant/bicep, Brushes/tutorial-nectar,
  water_noise).
- Marcador `.astc8_selective-2026-12-10` criado em gamedata.
- Jogo NÃO rodando durante a cópia; ES ativo.
- Não mexido: zram, swapfile, clocks (desligados), áudio, launcher,
  Content.orig, Content.4x4, Content.8x8-full.

### Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon, entrar na Campaign (Continue).
2. Ver se village-act1 renderiza sem a mancha preta E se o
   frameskip melhorou vs. o tudo-4x4.
   - Renderizar certo + frameskip melhor → equilíbrio achado:
     685 leves + 11 de menu em 4x4. Manter.
   - Mancha voltar no jogo → o conjunto que quebra está entre as
     189 do nível: bissectar por pasta (primeiro Brushes 137,
     depois Levels 42), restaurando a pasta para 4x4 de
     `Content.4x4` e retestando.
3. Voltar ao tudo-4x4: `rsync -a --delete Content.4x4/ Content/`.
   Voltar ao misto anterior: `rsync -a --delete
   Content.8x8-full/ Content/`.
4. Relatório completo em
   `hidden_files/selective-light-report-2026-12-10.md`.

---

## Bissecção passo 1: Brushes restaurados para 4x4 — 2026-12-10 15:28–15:30

### Fato novo (foto do Gabriel, 15:28)

Com o esquema seletivo (685 leves + 11 de menu em 4x4), o menu estava
perfeito MAS o village-act1 voltou preto — só a borda verde da UI
aparece. Ou seja, entre as 685 reaplicadas há texturas do nível que
quebram em formato leve. O Gabriel pediu para testar por partes
("não pode aplicar todas as texturas, alguma faz isso... tem que
testar uma por uma").

### O que foi feito (primeiro passo da bissecção)

Restaurados SOMENTE os 137 arquivos **Brushes** da lista de
candidatos do nível (`selective_level_candidates.txt`) para ASTC 4x4,
a partir de `Content.4x4` (rsync `--files-from`, rc=0). Todo o resto
continua como estava (leve, exceto as 11 de menu em 4x4).

| Item | Antes | Depois |
| --- | --- | --- |
| Content | 1.236.610.195 bytes (1,2 GB) | **1.270.742.147 bytes (1,2 GB)** |
| Acréscimo | — | **+34.131.952 bytes (~34 MB)** |
| /roms livre | 3,7 GB | **3,6 GB** |
| Brushes candidatos restaurados | 0 (todos leves) | **137** |

### Verificações

- Lista: `grep '^Brushes/' selective_level_candidates.txt` →
  `/roms/ports/apotheon/bisect_brushes.txt` (137 linhas).
- Antes: Brushes no Content = 26 (5x5): 86, 27 (6x6): 33, 28 (8x8):
  18 — todos os 137 leves. Depois: **137 em 25 (4x4)**.
- Content TOTAL: 25: 1.791 → **1.928** (+137); 26: 369 → 283 (−86);
  27: 152 → 119 (−33); 28: 167 → 149 (−18). Deltas batem
  exatamente com os 137 Brushes; **nada mais mudou** (todos os
  outros valores de byte 65 idênticos).
- Spot `cmp` 3/3 OK contra `Content.4x4`
  (`Brushes/_bumpmap6_NRM.xnb`, `_bumpmap6_base.xnb`,
  `arch-large01-pillar.xnb`).
- 11 de menu conferidas intactas: 10 em fmt 25 (4x4) e
  `packed_UI_dict_texture` em 28 (8x8, como desde o início).
- Marcador `.astc8_bisect-brushes-2026-12-10` criado em gamedata.
- Jogo NÃO rodando durante a cópia; ES ativo.
- Não mexido: zram/swapfile, clocks (desligados), áudio, launcher,
  Content.orig, Content.4x4, Content.8x8-full.
- Arquivos no aparelho: `bisect_brushes.txt` (lista dos 137),
  `bisect_brushes.py` (varredura de formato), `bisect_brushes.log`
  (rsync, vazio = sem erros).

### Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon, entrar na Campaign (Continue).
2. Ver se village-act1 renderiza sem a mancha preta.
   - **Renderizar certo → o culpado era Brushes** (alguma das 137
     texturas de pincel do nível). Manter Brushes em 4x4 e o resto
     leve; se quiser, afinar depois dentro de Brushes.
   - **Continuar preto → não é Brushes.** Próximo passo: restaurar
     os 42 de **Levels** para 4x4 de `Content.4x4` e retestar
     (depois, se preciso: GameObjects 3, Lights 4, UI 2,
     dizziness_noise 1).
3. Reversões: voltar ao seletivo (Brushes leves) via rsync das 137
   de `Content.8x8-full/`; voltar ao tudo-4x4 via
   `rsync -a --delete Content.4x4/ Content/`.

---

## Bissecção passo 2: Levels restaurados para 4x4 — 2026-12-10 15:47–15:52

### Fato novo (teste do passo 1, 15:31)

Com os 137 Brushes em 4x4, o village-act1 CONTINUA quebrado — tudo
verde/preto ainda (o Gabriel não soube dizer se está menos verde).
**Brushes não era o culpado** (ou não era o único).

### Tentativa que falhou antes de executar (15:32)

A primeira tentativa do passo 2 falhou sem alterar nada: SSH
"Connection closed" + Filebrowser 000 — o Gabriel ainda estava
saindo do jogo e o Tailscale tinha caído junto. Ele pediu calma
("você tá muito apressada") e confirmou às 15:47 que ligou o
Tailscale de novo.

### O que foi feito (passo 2)

Restaurados SOMENTE os 42 arquivos **Levels** da lista de
candidatos do nível (`selective_level_candidates.txt`) para ASTC 4x4,
a partir de `Content.4x4` (rsync `--files-from`, lista
`/roms/ports/apotheon/bisect_levels.txt`). Os 137 Brushes ficam em
4x4 (passo 1), as 11 de menu em 4x4, todo o resto continua leve.

| Item | Antes | Depois |
| --- | --- | --- |
| Content | 1.270.742.147 bytes (1,2 GB) | **1.472.356.355 bytes (1,4 GB)** |
| Acréscimo | — | **+201.614.208 bytes (~202 MB)** |
| /roms livre | 3,6 GB | **3,4 GB** |
| Levels candidatos restaurados | 0 (40 em 8x8, 2 em 6x6) | **42 em 4x4** |

### Verificações

- Antes: os 42 Levels no Content = 28 (8x8): 40, 27 (6x6): 2 —
  todos leves. Depois: **42 em 25 (Astc4x4EXT)**.
- Content TOTAL: 25: 1.928 → **1.970** (+42); 26: 283 → 283 (0);
  27: 119 → **117** (−2); 28: 149 → **109** (−40). Deltas batem
  exatamente com os 42 Levels; **nada mais mudou** (todos os outros
  valores de byte 65 idênticos).
- Spot `cmp` 3/3 OK contra `Content.4x4`
  (`Levels/Minimap/Acropolis-House70.xnb`, `Acropolis-Lemnos0.xnb`,
  `Acropolis0.xnb` — os 3 primeiros da lista são minimaps).
- 11 de menu conferidas intactas: 10 em fmt 25 (4x4) e
  `packed_UI_dict_texture` em 28 (8x8, como desde o início).
- Marcador `.astc8_bisect-levels-2026-12-10` criado em gamedata
  (ao lado do `.astc8_bisect-brushes-2026-12-10`).
- Jogo NÃO rodando durante a cópia; ES ativo.
- Não mexido: zram/swapfile, clocks (desligados), áudio, launcher,
  Content.orig, Content.4x4, Content.8x8-full.
- Arquivos no aparelho: `bisect_levels.txt` (lista dos 42),
  `bisect_levels.py` (varredura de formato), `bisect_levels.log`
  (rsync; vazio = sem erros).
- Detalhe técnico: o SSH via expect quebrou no início ("command-line
  line 0: invalid quotes") porque aspas duplas no Tcl quebram o
  argumento do ProxyCommand em palavras — resolvido usando chaves
  `{ProxyCommand=...}` + sessão SSH interativa (senha digitada no
  prompt). Script em `/tmp/r36s_ssh2.sh` (efêmero; recriar se
  precisar).

### Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon, entrar na Campaign (Continue).
2. Ver se village-act1 renderiza sem a mancha preta.
   - **Renderizar certo → o culpado era Levels** (alguma das 42).
     Manter Brushes + Levels em 4x4 e o resto leve.
   - **Continuar preto → não é Levels.** Próximo passo: os 10
     restantes dos 189 candidatos — GameObjects 3 + Lights 4 +
     UI 2 + `dizziness_noise` 1 — restaurar para 4x4 e retestar.
     Se nem isso resolver, os candidatos por tamanho são um
     superconjunto impreciso e o próximo passo é bissectar as
     548 texturas leves restantes por pasta (UI 80, GameObjects 71,
     Animation 27, SeaMaps 27, Worldmap 26, Particles 23, Lights 6,
     raiz 12) ou voltar ao tudo-4x4 (que renderiza certo, com
     frameskip).
3. Reversões: voltar Levels ao leve via rsync das 42 de
   `Content.8x8-full/`; voltar ao tudo-4x4 via
   `rsync -a --delete Content.4x4/ Content/`.

## Bissecção passo 3: 10 restantes dos candidatos restaurados para 4x4 — 2026-12-10 15:56–15:58

### Feito
Restaurados **somente os 10 arquivos restantes dos 189 candidatos do
nível** para ASTC 4x4, a partir de `Content.4x4` (rsync
`--files-from`, lista `/roms/ports/apotheon/bisect_step3.txt`, rc=0).
Os 137 Brushes (passo 1) e os 42 Levels (passo 2) continuam em 4x4,
as 11 de menu em 4x4, todo o resto continua leve. O jogo não estava
rodando durante a cópia; ES ativo. Gabriel confirmou às 15:56 que
tinha saído do jogo e ligado o Tailscale (a primeira tentativa do
passo 2, às 15:32, tinha falhado porque ele ainda estava saindo do
jogo e o Tailscale tinha caído).

### Os 10 arquivos restaurados
- `GameObjects/Furniture/handcart01.xnb`
- `GameObjects/Shields/giant-shield-nikandreos-b.xnb`
- `GameObjects/TriggerPress/moon-shrine.xnb`
- `Lights/light01.xnb`, `Lights/light02.xnb`, `Lights/light03.xnb`,
  `Lights/light_soft.xnb`
- `UI/Menu/ui-main-selectionbox-short-white.xnb`
- `UI/distortion.xnb`
- `dizziness_noise.xnb`

### Números

| Item | Antes | Depois |
|---|---|---|
| Content | 1.472.356.355 bytes (1,4 GB) | **1.473.355.267 bytes (1,4 GB)** |
| Acréscimo | — | **+998.912 bytes (~1,0 MB)** |
| /roms livre | 3,4 GB | **3,4 GB** |
| Arquivos restaurados | 0 (5 em 5x5, 5 em 6x6) | **10 em 4x4** |

### Verificações
- Antes: os 10 estavam todos leves (26: 5, 27: 5). Depois: **10 em
  formato 25 (Astc4x4EXT)**.
- Content TOTAL: 25: 1.970 → **1.980** (+10); 26: 283 → 278 (−5);
  27: 117 → 112 (−5); 28: 109 (inalterado). Todos os outros valores
  de byte 65 idênticos. Os deltas batem exatamente com os 10
  arquivos — **nada mais mudou**.
- Spot `cmp` 3/3 OK contra `Content.4x4` (`Lights/light01.xnb`,
  `UI/distortion.xnb`, `dizziness_noise.xnb`).
- 11 de menu conferidas intactas em 4x4 (spot: `UI/Menu/bumpmap.xnb`,
  `ui-main-title.xnb`, `vignette.xnb`, `ingame-menu.xnb` = 25).
- Marcador `.astc8_bisect-step3-2026-12-10` criado em gamedata (ao
  lado dos marcadores dos passos 1 e 2 e do `.astc8_selective`).
- Não mexido: zram/swapfile, clocks (desligados), áudio, launcher,
  Content.orig, Content.4x4, Content.8x8-full.
- Arquivos no aparelho: `bisect_step3.txt` (lista dos 10),
  `bisect_step3.py` (varredura de formato), `bisect_step3.log`
  (rsync; vazio = sem erros).
- Detalhe: a lista `selective_level_candidates.txt` está em
  `/roms/ports/apotheon/` (não em `gamedata/`); `log.txt` do jogo
  (15:55, 29.412 bytes) é da rodada de teste do passo 2.

### Resultado do teste do passo 2 (foto do Gabriel, 15:54)
Village-act1 CONTINUA quebrado (mundo azul vazio, só a borda verde
da UI) — nem Brushes nem Levels eram o culpado. Pista nova: no
loading apareceu um semicírculo verde que não era pra estar ali —
alguma coisa mudou com o Levels, mas o mundo continua sem renderizar.

### Próximo teste exato (Gabriel, pelo menu)
1. Abrir o Apotheon, entrar na Campaign (Continue).
2. Ver se village-act1 renderiza sem a mancha preta.
   - **Renderizar certo → o culpado estava entre os 10** (provável:
     `UI/distortion.xnb`, as `Lights/*` ou `dizziness_noise.xnb`).
     Manter Brushes + Levels + os 10 em 4x4 e o resto leve.
   - **Continuar preto → os 189 candidatos por tamanho estão
     esgotados.** Os candidatos são um superconjunto impreciso
     (cruzamento por tamanho de arquivo). Próximo passo: bissectar
     as ~548 texturas leves restantes por pasta — UI 80,
     GameObjects 71, Animation 27, SeaMaps 27, Worldmap 26,
     Particles 23, Lights 6, raiz 12 — começando por UI e
     GameObjects (as pastas com mais chance de afetar o mundo), ou
     voltar ao tudo-4x4 (que renderiza certo, com frameskip).
3. Reversões: voltar os 10 ao leve via rsync de
   `Content.8x8-full/`; voltar ao tudo-4x4 via
   `rsync -a --delete Content.4x4/ Content/`.

## Texhalf (downscale) — PILOTO aplicado — 2026-12-10 16:13–16:24

### Por que mudar de caminho (decisão do Gabriel, 16:08)

- A bissecção por pasta falhou 3 vezes: com os 189 candidatos do
  nível em 4x4 e o resto leve, o village-act1 CONTINUA preto/verde
  (teste do passo 3, ~16:02). A lista por tamanho de arquivo está
  errada/incompleta e o método não acha o culpado.
- Revisão do material do Bruno (kit doster00, atualizado para o
  commit 21886b7): no Hades o 8x8 funcionava porque o motor JÁ
  usava 8x8; no Apotheon (FNA/XNA, espera DXT) o 8x8 é um formato
  estranho ao motor — por isso quebra. O caminho do kit nesses
  casos é **texhalf**: manter o formato que renderiza (ASTC 4x4,
  formato 25) e cortar a dimensão pela metade (Hades `--metade`,
  Blade Chimera/Crypt Custodian `CC_TEX_HALF=1`, Skul 0,5×).
- Gabriel autorizou: "Sim. Vamos tentar" (16:08).

### Base restaurada para tudo-4x4 (16:10–16:12)

- `rsync -a --delete Content.4x4/ Content/` (rc=0): Content voltou
  a 1.941.649.139 bytes. **`diff -rq Content.4x4 Content`: rc=0,
  0 diferenças — base byte-idêntica, estado que renderiza certo.**
- Varredura do byte de formato: 25: 2.476, 28: 1
  (packed_UI_dict_texture, 8x8 desde 12:03). Jogo NÃO rodando; ES
  ativo. Não mexido: zram/swapfile, clocks (desligados), áudio,
  launcher, Content.orig, Content.4x4, Content.8x8-full.

### Conversor texhalf (novo, validado antes do lote)

- Script: `/roms/ports/apotheon/texhalf_convert.py` (cópia local
  em `hidden_files/texhalf_convert.py`). Mesmo modelo do
  `astc8_convert.py` (parse do XNB, astcenc): decodifica ASTC 4x4
  com `astcenc -dl` → PNG RGBA8 → `ffmpeg scale 50% flags=area`
  (média 2x2, o filtro certo para downscale) → recodifica
  `astcenc -cl ... 4x4 -fast` → remonta o .xnb com largura/altura
  novas, **formato 25 mantido**, novo dataSize e file size.
- Teste de UMA textura antes do lote (cópia em /tmp, sem gravar
  no Content): `Brushes/_bumpmap6_base.xnb` 2048x2048 (4.194.389
  bytes) → 1024x1024, fmt 25, dataSize 1.048.576 (exatos 1/4),
  round-trip decode OK (PNG 1024x1024 RGBA). Tempo: 12,2 s (a
  maior textura do piloto).
- Guarda contra dupla aplicação: `texhalf_done.txt` (persistente,
  em `/roms/ports/apotheon/`) registra cada arquivo convertido; o
  lote pula os já feitos — re-rodar NÃO corta a textura 2x.
  Manifesto "antes" em `texhalf_pilot_before.txt` (179 linhas:
  relpath, fmt, w, h, bytes).

### Piloto aplicado: Brushes 137 + Levels 42 (16:13–16:21)

- Lote com `setsid nohup` (log `texhalf_pilot.log`): **FINAL
  179/179 ok, 0 erros**. UI e fontes ficaram FORA do piloto
  (risco de borrar texto); mipmaps: todas as texturas têm 1 mip,
  nada a preservar; dimensões ímpares tratadas com `//2`
  (ex.: 310x50 → 155x25).

| Item | Antes | Depois |
|---|---|---|
| Content | 1.941.649.139 bytes (1,9 GB) | **1.700.918.963 bytes (1,6 GB)** |
| Economia do piloto | — | **~241 MB** (piloto: 321 MB → ~80 MB, exatos 1/4) |
| /roms livre | 3,4 GB | **3,1 GB** |
| Texturas no piloto | 0 | **179** (Brushes 137 + Levels 42) |

- Projeção do lote inteiro (2.477 texturas): Content 1,9 GB →
  ~0,5 GB, economia maior que a do 8x8 (1,2 GB), sem mudar de
  formato.

### Verificações (16:22–16:24)

- Piloto conferido contra o manifesto: **179/179 com fmt 25,
  dimensões exatamente a metade, dataSize consistente, 0
  divergências.**
- Formato global inalterado: 25: 2.476, 28: 1 (o packed_UI).
- `diff -rq Content.4x4 Content`: **só os 179 arquivos do piloto
  diferem — nada mais mudou** (UI intacta).
- Marcador `.texhalf_pilot-2026-12-10` criado em gamedata.
- Arquivos no aparelho: `texhalf_convert.py`, `texhalf_pilot.log`,
  `texhalf_pilot_before.txt`, `texhalf_done.txt` (179 linhas).
- Não mexido: zram/swapfile, clocks (desligados), áudio, launcher,
  Content.orig, Content.4x4, Content.8x8-full. Jogo NÃO rodando
  durante a cópia; ES ativo.

### Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon, entrar na Campaign (Continue).
2. Ver se village-act1 renderiza sem a mancha preta E se o
   frameskip melhorou vs. o tudo-4x4.
   - **Renderizar certo → o texhalf funciona.** Passo seguinte:
     aplicar o lote inteiro nas 2.477 texturas (menos UI/fontes
     num primeiro momento, ou com elas se o teste mostrar que
     não borra), Content ~0,5 GB.
   - **Continuar preto → o problema não é o formato leve.** Nesse
     caso o piloto já prova que nem a dimensão é o fator: voltar
     ao tudo-4x4 (`rsync -a --delete Content.4x4/ Content/`) e
     investigar outra causa (framebuffer/efeito de tela no Mali).
3. Reversão do piloto: `rsync -a --delete Content.4x4/ Content/`
   (o tudo-4x4 é a base que renderiza certo).


---

## Diagnóstico preciso — 2026-12-10 16:05–16:15 (só leitura, NADA alterado)

Relatório completo em `hidden_files/apotheon-diagnosis-2026-12-10.md`.

### Por que a bissecção falhou (erro de método encontrado)

O split "menu vs. nível" na linha `Loading village-act1` (linha 524 do
log) está ERRADO: texturas do nível são carregadas ANTES dessa linha,
durante a tela de loading. A lista de 189 candidatos (feita com esse
split) deixou de fora os verdadeiros culpados — `surface02` (linha
454), `Lights/light.xnb` (494), `packed_human_dict_texture` (492) e
`ui-loading-wheel` (438) foram classificados como "só do menu". Além
disso, o match por tamanho sozinho produz falsos positivos (ex.:
`pipe-small01` "bateu" 4 uploads com dimensões diferentes — nenhum era
ele). O diagnóstico usou match TRIPLO (largura × altura × tamanho dos
dados) + a lista EXATA de texturas do nível extraída do XML.

### Lista exata do nível

`Levels/village-act1.xml` (XML, 3,3 MB): 1.610 entradas
`<TextureName>`, **238 únicas, todas em Brushes/**. Sub-níveis +
Characters/village-act1 + todos os GameObjects/*.xml: **324 únicas**
(321 Brushes + 3 Lights). Das 238, **só 1 ficou leve: `Brushes/surface02.xnb`**.

### Culprit #1 — Brushes/surface02.xnb (8x8, 2250x1453, 821.269 bytes)

Triple-match único no log (linha 454). É a superfície do nível (está em
todos os sub-níveis do ato). Se renderiza preta/verde em 8x8, o mundo
inteiro fica preto — exatamente o sintoma. Não estava nos 189.

### Culprit #2 — Lights/light.xnb (5x5, 500x500, 160.085 bytes)

Triple-match único (linha 494). Textura de falloff do sistema de luz
(Krypton). Sem ela, o mundo fica sem luz = preto.

### Textura do loading — UI/Menu/ui-loading-wheel.xnb (5x5, 265x265)

Triple-match único (linha 438). É o emblema circular do zodíaco da tela
LOADING — explica o semicírculo verde da foto das 15:54.

### Texturas leves PROVADAS como carregadas no teste quebrado (17)

surface02, light.xnb, packed_human_dict_texture (954x963, 6x6 — atlas de
skins humanas), ui-loading-wheel, crack01/02/03, circle03, cloud01,
chain-ring, dust2, blur-stripround (partículas), pike, ui-main-selectionbox-white,
ui-seperationbar-white, alientrap_black, packed_UI_dict_texture (provado OK
em 8x8 às 12:03 — NÃO é suspeito). Ambíguos relevantes ao mundo:
`_blurgradient`/`_blurgradient_drunk` (full-screen), `UI/hud-overlay`
(overlay full-screen; divide o upload 1024x1024 da linha 508 com 4
minimaps), burst02/03, boltbig01–04, Beam/BeamBlurred. Worldmap `tag-*`
só aparece na tela do mapa-múndi (menu funcionou com eles leves) —
prioridade baixa. Normal maps leves: **zero** (hipótese esgotada).

### Estado do aparelho — MUDOU durante o diagnóstico

**Content foi restaurado para tudo-4x4 por outra ação em paralelo (não
fui eu)**: 1.941.649.139 bytes (igual à reversão das 14:32); varredura:
2.476 em fmt 25, só `packed_UI_dict_texture` em 28 + 2 LZ4 não-textura.
Nenhum log/marcador novo. O jogo está no estado provado (renderiza
certo). O diagnóstico vale para o teste das 15:59 e orienta a próxima
aplicação seletiva.

### Achado lateral — som

`sound_watch.log` (16:00): sink-inputs do jogo (48 kHz + 16 kHz)
presentes 15:59:57–16:00:38 — o jogo ABRIU stream de áudio na rodada
do passo 3.

### Próximo passo concreto (a partir do tudo-4x4)

Reaplicar o seletivo (685 leves) EXCETO 42 arquivos "manter-pesado":
11 de menu + 17 confirmadas (menos `packed_UI_dict_texture`) + 15
ambíguas relevantes (`_blurgradient` x2, burst02/03, boltbig01–04,
Beam/BeamBlurred, hud-overlay, 4 minimaps 1024x1024). Resultado: **653
leves, 42 pesadas, ~670 MB economizados**. Se o mundo renderizar certo
+ frameskip melhorar → equilíbrio achado. Se continuar preto → culprit
está nos 15 ambíguos (começar por hud-overlay + `_blurgradient` x2) ou
numa textura gerada em tempo de execução.

---

## Texhalf (downscale) — LOTE COMPLETO aplicado — 2026-12-10 16:32–17:21

### Contexto

- Piloto (16:13–16:24) validado pelo Gabriel às 16:31: "o jogo abriu
  normal, na cor original, o zodíaco normal, abre rápido". Ele notou
  só que o jogo pareceu diferente ao se mover — umas travadas, onde
  antes o frame skip alto fazia o jogo correr rápido demais.
- Gabriel autorizou o lote inteiro: "Sim, aplica no jogo inteiro"
  (16:31).

### Lote aplicado

- Lista construída por `texhalf_build_full_list.py`: todos os .xnb do
  Content com byte de formato (offset 65) = 25 (Astc4x4EXT) — **2.476
  arquivos** — EXCETO fontes (ver abaixo). O conversor pula
  automaticamente as 179 do piloto via `texhalf_done.txt`.
- Lote com `setsid nohup` (log `texhalf_full.log`): **FINAL 2.297 ok
  neste lote + 179 skip-ja-feita = 2.476; 0 erros** (~49 min).
- Mesmo pipeline do piloto: astcenc -dl → PNG RGBA8 → ffmpeg scale
  50% flags=area → astcenc -cl 4x4 -fast → remonta o .xnb, formato
  25 mantido, mips preservados (todas têm 1 mip).

| Item | Antes (pós-piloto) | Depois (lote completo) |
|---|---|---|
| Content | 1.700.918.963 bytes (1,6 GB) | **1.188.483.075 bytes (1,19 GB)** |
| Economia do lote | — | **~512 MB** |
| Economia total vs. tudo-4x4 (1.941.649.139) | — | **~753 MB (~39%)** |
| /roms livre | 3,1 GB | **3,7 GB** |
| Texturas texhalf (total) | 179 | **2.476** |

- Correção da projeção do piloto: o Content NÃO foi para ~0,5 GB
  porque ~0,94 GB do Content não são texturas (áudio, vídeos, níveis,
  shaders) e não encolhem. As texturas caíram para 1/4, como previsto.

### Fontes excluídas (26, intactas)

- `Fonts/` (23 arquivos: Arial_10, CapitalisTypOasis 16/18/22Bold/
  24/24Bold/32, JSLAncient 12/14/16/18/19/22/28, TimesNewRoman
  7/10/12/16/18/19/22/22Bold/28), `font.xnb`, `dialogueFont.xnb`,
  `Particles/Textures/menufont.xnb` — lista em
  `texhalf_full_excluded_fonts.txt`. Verificação: **0 alteradas**
  (byte-idênticas à base). Nenhuma delas era fmt 25, ou seja, o
  conversor nem as tocaria — a exclusão foi por segurança, para o
  texto não borrar em 640x480.

### Verificações (17:22)

- Verificador `texhalf_verify_full.py` (log
  `texhalf_full_verify.log`): **2.476/2.476 convertidos com 0
  divergências** — fmt 25, dimensões exatamente a metade da base
  `Content.4x4`, dataSize consistente.
- Formato global: 25: 2.476, 28: 1 (`packed_UI_dict_texture`, 8x8
  desde 12:03, como sempre). O resto dos bytes 65 é dado arbitrário
  de .xnb não-textura (áudio, shaders, níveis).
- `diff -rq Content.4x4 Content`: **2.476 arquivos diferem — exatamente
  os 2.476 convertidos**. (O verificador primeiro reportou 2
  "faltando" por causa de espaços no nome de
  `Worldmap/tag-olympus gates*.xnb` no parse da saída do diff;
  conferido direto com `diff -q`: os dois diferem da base, como
  esperado.)
- Marcador `.texhalf_full-2026-12-10` criado em gamedata. Arquivos no
  aparelho: `texhalf_full_list.txt`, `texhalf_full.log`,
  `texhalf_full_verify.log`, `texhalf_build_full_list.py`,
  `texhalf_verify_full.py`, `texhalf_done.txt` (2.476 linhas).
- Não mexido: zram/swapfile, clocks (desligados), áudio, launcher,
  Content.orig, Content.4x4, Content.8x8-full. Jogo NÃO rodando
  durante o lote; ES ativo.

### Próximo teste exato (Gabriel, pelo menu)

1. Abrir o Apotheon, entrar na Campaign (Continue).
2. Ver se village-act1 renderiza sem a mancha preta E se as travadas
   ao se mover melhoraram vs. o piloto (só 179 texturas estavam
   leves; agora são 2.476).
   - **Renderizar certo + travadas melhores → texhalf completo
     funciona.** Estado final do jogo: Content 1,19 GB, formato 25
     em tudo.
   - **Continuar com travadas → o gargalo pode não ser RAM/textura.**
     Lembrar a lição do Dredge (entrada nova do kit do Bruno): medir
     se o muro é CPU por draw call no driver Mali antes de mexer
     em mais ajuste.
3. Reversão: `rsync -a --delete Content.4x4/ Content/` (a base
   tudo-4x4 é o estado que renderiza certo).
