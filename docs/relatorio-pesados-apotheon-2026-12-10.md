# Relatório — Jogos pesados do R36S: o que copiar para o Apotheon

Data: 2026-12-10. Investigação via SSH no aparelho + leitura dos repositórios do Bruno Alves
(`ports-skill-kit/` e `doster-ports/`). **Nada foi aplicado** — só leitura.
Regra do Gabriel: NÃO aumentar zram e NÃO criar swapfile.

## 0. Estado atual do Apotheon (medido agora)

- Repack ASTC aplicado (2.477 `.xnb`, qualidade 10.0, `.astc_done` em 10:09). Content 1,1 GB → 1,9 GB
  em disco; `Content.orig` (backup, 1,1 GB) ainda presente — `/roms/ports/apotheon` total 3,7 GB.
- `/roms` está com **95% cheio** (6,1 GB livres) e é **exFAT** (`/dev/mmcblk0p3`).
- Log atual (`log.txt`, 10:11:17): só o teste SSH pós-repack (menu parado). **Não há linha
  "Loading village-act1" no log atual e o Crash mais novo continua o Crash_777 (pré-ASTC).**
  Ou seja: o teste decisivo — Gabriel abrir pelo menu e entrar na Campaign depois do ASTC —
  **ainda não aconteceu**. Tudo abaixo é preparação para esse teste.
- Prova de que o repack atual é ASTC 4x4 (8 bits/px): log mostra
  `Uploading texture 37808, 1820x1024 with 1863680 bytes` (1820×1024×1 byte/px).
- `Config-7.cfg`: Width 640, Height 480, VSync false, Shadows false, NoBlur true,
  **NoLighting false** (não aplicado), Zoom 1. Não há ajuste de distância de visão.
- zram agora: `mm_stat` = orig 63.942.656, compr 17.341.758, mem_used 18.452.480 (~18 MB físicos),
  max_used 29.995.008 — ou seja, a zram hoje segura ~64 MB lógicos em ~18 MB físicos (3,7:1).
- `/sys/kernel/debug/mali0/gpu_memory` **não existe** neste kernel — não dá para medir RAM da GPU por ali.

## 1. Os jogos mais pesados do aparelho (por tamanho em disco)

Top por `du` (40 maiores, `/roms/ports`):

| Jogo | Tamanho | Motor/rota |
|---|---|---|
| Oddmar | 4,1 GB | Android .so |
| **Apotheon** | 3,7 GB | FNA/Mono (1,9 GB Content ASTC + 1,1 GB Content.orig) |
| N.O.V.A. 3 | 3,3 GB | Android 32-bit (família EapRules) |
| Modern Combat 3 | 3,0 GB | Android 32-bit |
| NFSU2 | 2,7 GB | PC x86 (Box86?) + swapfile |
| Dust: An Elysian Tail | 2,7 GB | **FNA/Mono** |
| Haiku, the Robot | 2,6 GB | Unity Android (pmunity ua_host) |
| Modern Combat 4 | 2,2 GB | Android 32-bit |
| Gangstar Rio | 2,1 GB | NextOS (Switch) |
| Terminator 2D NO FATE | 2,0 GB | NextOS (Switch) |
| DarkKnight | 1,9 GB | ? |
| Skul | 1,9 GB | Unity Android (pmunity) |
| Stranger Things 3 | 1,8 GB | ? |
| Asphalt 8 | 1,8 GB | Android 32-bit |
| Asphalt Xtreme | 1,7 GB | Android 32-bit |
| Assassin's Creed Pirates | 1,7 GB | Android 32-bit |
| Implosion | 1,7 GB | Android .so |
| TMNT Shredder's Revenge | 1,5 GB | **FNA/Mono + ASTC** |
| Grimvalor | 1,5 GB | ? |
| Katana ZERO | 1,5 GB | GameMaker |
| NFSU1 | 1,5 GB | PC + swapfile |
| Teslagrad | 1,4 GB | Unity |
| Bastion | 1,4 GB | **FNA/Mono + ASTC** |
| Berserk Boy | 1,4 GB | Switch GameMaker YYC (T2) |
| 9 Years of Shadows | 1,2 GB | Unity APK |
| Scott Pilgrim EX | 1,2 GB | **FNA/Mono + ASTC** |
| Oddworld Stranger's Wrath | 1,2 GB | Android 32-bit |
| Mass Effect Infiltrator | 1,2 GB | Android 32-bit |
| Charlie Murder | 1,1 GB | **FNA/Mono + ASTC** |
| Mina the Hollower | 1,1 GB | Motor próprio (GOTHIC) |
| Huntdown | 1,1 GB | ? |
| Horizon Chase | 1,0 GB | ? |
| Elderand | 1,0 GB | Unity APK |

Peso em disco ≠ peso em RAM. Os que mais importam para o Apotheon são os que **cabem em 895 MB
rodando**: Rush Rally Origins (450–590 MB em corrida, 600–750 MB na abertura), Well Dweller
(363–587 MB RSS medido), Crypt Custodian (~29,5 fps no R36S), Olija (roda sem OOM no R36S),
Haiku ("ficou perfeito" no R36S), Monster Sanctuary (40–58 fps no R36S).

## 2. Well Dweller — atenção especial (e uma correção importante)

**Correção:** existem DUAS linhagens de port do Well Dweller, e não se pode confundir:
- A do repositório `doster-ports/ports/well-dweller/` (PORT.md: estado **parcial**, RG52 Mini):
  APK Android + `wdloader` sobre gmloader-next, GameMaker YYC de Switch dentro do APK,
  ~930 MB de RAM, imagem **não confirmada** na tela. **Não é a que está no R36S do Gabriel.**
- A instalada no R36S (`/roms/ports/welldweller/`, 770 MB, `Well Dweller.sh`): jogo de **Switch
  rodando sobre o runtime T2/NextOS** (`bin/welldweller-nx`, `data/main.text.seg`,
  `data/romfs.section`), derivado do runtime do Crypt Custodian, com tuning iterativo documentado
  nos arquivos `.before-*` (texture-half, drawskip, npad-sequence, guest-resolution).

Como o Well Dweller roda leve com gráfico bonito no R36S (`/roms/ports/Well Dweller.sh`):
```bash
export AGG_DISPLAY_W=1280 AGG_DISPLAY_H=720 XX_ASPECT=preserve
export T2_DISPLAY_BACKEND=sdl MEGAMAN_PROBE_SECONDS=0 T2_IMAGE_FILE_MAP=1 SDL_NO_SIGNAL_HANDLERS=1
export T2_SAVE_DIR="$gamedir/saves" T2_MEMORY_FLOOR_MIB=48 AW_RELEASE=1
export CC_DRAWSKIP=1
# só no R36S (detectado por /proc/device-tree/model):
export CC_TEX_HALF=1
unset LD_PRELOAD
ulimit -c 0
```
- `CC_TEX_HALF=1`: texturas grandes pela metade — o truque central de RAM da família T2.
  No `switch-opengl-runtime-nextos.md` do kit: "não custa nitidez visível e liberou ~380 MB".
- `CC_DRAWSKIP=1`: desenha 1 de 2 quadros (o jogo fica ~0,78x em vez de ~0,55x, segundo o
  Crypt Custodian).
- `T2_IMAGE_FILE_MAP=1`: mapeia a imagem do jogo por mmap em vez de carregar na RAM.
- `T2_MEMORY_FLOOR_MIB=48`: piso de memória (na entrada `t2-nvn-texturas-bc-e-sincronizacao.md`:
  com zram ativo, 48 e 24 pararam na carga; 12 passou — o piso olha só `MemAvailable`).
- Resolução do convidado forçada para 640x480 no R36S (arquivo
  `reports/Well-Dweller.sh.before-guest-resolution` mostra a evolução).
- Medido em `reports/memory.log`: VmHWM 363.496 KB e 587.828 KB em execuções (pico ~574 MB).
- O que dá para copiar para o Apotheon: **só o conceito** (textura pela metade + piso de memória +
  mmap + resolução 640x480), porque `CC_TEX_HALF`/`CC_DRAWSKIP` são variáveis do runtime T2 e
  **não existem no FNA**. O equivalente no FNA é re-encodar as `.xnb` menores (ver proposta A).

A mesma família T2 no aparelho (todos com o mesmo padrão):
- **Crypt Custodian** (`Crypt Custodian.sh`): `CC_TEX_HALF=1 CC_DRAWSKIP=1` quando MemTotal
  < 1,5 GB; `XX_RENDER_SCALE=0.85` (0,5–1,0) troca nitidez por fps.
- **UnMetal** (`UnMetal.sh`): `CC_TEX_HALF=1 GB_BLOOM_Q=8 GB_FOG_LITE=1` (shaders mais leves),
  `GB_CLOCKS=1` com `port_clocks.py` (DDR 666, GPU 520, guarda térmica), `port.env` para ajustes.
- **Aggelos** (`Aggelos.sh`): `AGG_FLUSH_EVERY=16`, `XX_RENDER_W/H`, `AGG_DISPLAY` 1280x720.

## 3. Todos os jogos estudados — o que cada launcher faz de diferente

### FNA/Mono (a família do Apotheon)
- **Dust: An Elysian Tail** (2,7 GB, FNA): `FNA3D_FORCE_DRIVER=OpenGL`,
  `FNA3D_OPENGL_FORCE_ES3=1`, `FNA3D_OPENGL_FORCE_VBO_DISCARD=1`,
  `FNA_SDL2_FORCE_BASE_PATH=0`, `MONOMOD_MODS` (patches), `HACKSDL` com `hacksdl.conf`,
  repack ASTC **só em `Content/gfx`** com `ASTC_QUALITY=30.0` (patchscript, 15–25 min).
  É o FNA mais pesado que roda — e ele repacka só a pasta de gráficos, não o Content inteiro.
- **TMNT Shredder's Revenge** (1,5 GB): FNA + repack ASTC `ASTC_QUALITY=60.0` no Content
  inteiro, `.astc_done`, `FNA3D_OPENGL_FORCE_VBO_DISCARD=1`, `mono --ffast-math -O=all`
  com MMLoader. `.astc_done` presente.
- **Charlie Murder**: repack ASTC 10.0 por padrão (60.0 só com HQ_COMPRESSION=1).
- **Scott Pilgrim EX**: repack ASTC 30.0.
- **Bastion**: FNA, repack ASTC (20–40 min, segundo o patchscript).
- **Marvel Cosmic Invasion** (FNA mais novo): `SDL_AUDIODRIVER="dummy"` (!), `MONO_LOG_LEVEL=warning`,
  patcher com `.intro_done`. Roda FNA **sem áudio Pulse** — prova que `dummy` é viável num FNA
  novo (o Apotheon já provou que `dummy` NÃO serve para ele: o 2º AudioEngine falha com
  "Audio device already open"; ver relatório anterior).
- **Fez / Axiom Verge / Chasm / Owlboy / Rogue Legacy / Timespinner / Mercenary Kings**: mesmo
  padrão base FNA (Mono 6.12, OpenGL/ES3, libs ARM64). Rogue Legacy tem
  `MONO_GC_PARAMS="major=marksweep,nursery-size=32m"` (precedente do GC do Apotheon).

### Unity Android (pmunity / ua_host) — os mais instrumentados para RAM
- **Hollow Knight** (Unity Android via `unityloader`): MALLOC trim (já copiado),
  `GC_FORCE_UNMAP_ON_GCOLLECT=1`, `GC_UNMAP_THRESHOLD=1` (Boehm GC — **não copiar para o
  Mono SGen do Apotheon**), resolução forçada em `hk.toml` a partir de `$DISPLAY_WIDTH/HEIGHT`,
  e o truque único do aparelho: **`oom_score_adj` — jogo -500, pulseaudio/bluealsa 800**,
  para o OOM killer matar o áudio antes do jogo ("prefiro perder o som que o jogo").
  Também captura `dmesg` na saída (prova de OOM/segfault).
- **Skul** e **Haiku, the Robot** (pmunity): `UA_FPS=10`, `UA_JIT_WARM=1`, `UA_GL_ARENA=1`,
  `UA_GLES_POOL=1`, `UA_PRESENT_SYNC=end`. Skul: **2.745 texturas em 0,5×** na instalação,
  perfil ASTC por RAM, render 640×360 em até 1 GiB. Haiku: "ficou perfeito" no R36S.
- **Stardew Valley Mobile** (NextOS Unity): MALLOC_ARENA_MAX=2, TRIM 131072, MMAP **65536**
  (o Apotheon usa 131072 — o valor menor do Stardew devolve páginas mais cedo).
- **Olija** (pmunity, **roda sem OOM no R36S**): patches de heap + patch Cecil
  RenderTexture→Texture2D, launcher que **fecha e religa o ES**, padrão 30 fps,
  `port_clocks.py`. Lição do kit: o grosso da RAM dele era heap do Mono (finalizadores vazios,
  pools pré-alocados) e malloc do driver por RenderTexture (~173 KB por RT), **não pixels**.
- **Monster Sanctuary**: R36S 40–58 fps (pmunity Linux Mono). **Tails of Iron**: R36S ~19 fps,
  `UA_FRAME_RATE=15` dá ritmo constante. **Graveyard Keeper**: ~1,4 GB RSS — **não cabe**
  (o jogo que mantém o mundo carregado não entra em 1 GB). **Infinitevania**: RG43H sim,
  R36S inviável por RAM.

### Switch / NextOS (T2) — ver seção 2 (Well Dweller, Crypt Custodian, UnMetal, Aggelos)
### Android 32-bit (família EapRules: Dead Space, N.O.V.A. 3)
- **Dead Space**: preflight de GL em tiers (blob Mali → wrapper → Mesa), `DEADSPACE_SCALE=fit`,
  detecção de servidor de áudio (PipeWire/Pulse → ALSA dmix), `SDL_AUDIO_ALSA_SET_BUFFER_SIZE=1`,
  `LIBGL_ES=1` no tier wrapper.
- **N.O.V.A. 3**: mesmo padrão; `NOVA3_SCALE=fit`, `NOVA3_GL_SINGLE_DISPATCH=1`.
- **Oddworld Stranger's Wrath**: ALSOFT (`ALSOFT_DRIVERS=opensl`, `alsoft.conf`), `ulimit -c 0`.
- **Shadowgun**: `PC_FORCE_EN=1 BC_PAUSE_NATIVE=1 BC_OPAQUE_BACKBUFFER=1` (truques de backbuffer).
- **Asphalt 8 / Modern Combat 4**: `LD_PRELOAD` com shim de D-pad (`liba8_dpad_v57.so`).
- **Max Payne**: nada de especial (só troca A/B no Knulli).

### Outros motores
- **Rush Rally Origins** (loader próprio, .so Android arm64, 394 MB de assets): RSS 600–750 MB
  na abertura, 450–590 MB na corrida; cache de shaders do driver (`egl_register_gles_blob_cache_callbacks`),
  áudio ALSA forçado com thread própria. É a prova de que um jogo nativo de ~600 MB cabe no R36S.
- **Hades** (hdloader, iOS): R36S ~23,5 fps com `wsi=fake + texhalf + filemap`. `hades-texreduce/`:
  `pkgreduce.c` decodifica ASTC 5x5/6x6 e recodifica em **8x8** com `astcenc`, mantendo largura e
  altura; `--metade` reduz cada lado pela metade (1/4 da memória) mantendo o cabeçalho original.
  Áudio grande como `MAP_SHARED` de arquivo (`filemap`): sai do RSS.
- **Mina the Hollower** (motor próprio GOTHIC): `MALLOC_ARENA_MAX=2`, `GOTHIC_BACKEND=gles`,
  `SDL_NO_SIGNAL_HANDLERS=1`, patcher.
- **Shovel Knight**: Box86 + gl4es (`BOX86_DYNAREC=1`, `SDL_VIDEO_EGL_DRIVER`/`GL_DRIVER` para
  gl4es). **Terraria**: NextOS NXExtract (Unity Android). **Terminator 2D / Gangstar Rio**:
  NextOS NXCOMPAT. **Metroid Prime Origins**: gmloader. **Perfect Dark**: launcher mínimo.
- **Arco**: **reseta a zram0 para 200 MB** (`zramctl --reset`, `swapon`) — o único port que mexe
  na zram do firmware, e para BAIXO. Não copiar sem entender o motivo.
- **NFSU1/NFSU2**: `sync; echo 3 | sudo tee /proc/sys/vm/drop_caches` antes do jogo (libera
  cache de página para memória contígua) + `.swapfile` de 512 MB na SD se swap < 256 MB.

### Quem para o EmulationStation
- Só 4 launchers têm `systemctl stop emulationstation`: **9 Years of Shadows, Apple Knight,
  Elderand, Sword of Xolan** — e só no modo teste via SSH (`SSH_CONNECTION` setado).
- **Berserk Boy**: padrão `systemd-run` transient unit (`PORTLANDIA_SYSTEMD_UNIT=1`,
  `PORTLANDIA_STOP_ES=1`, `trap` restaura o ES).
- O kit (`entries/launcher-fecha-es.md`, testado no Olija 06/12) ensina o padrão melhor:
  relançar com `systemd-run --unit="<nome>-port" --collect --wait` +
  `-p "ExecStopPost=+/bin/systemctl start emulationstation"` — religa o ES **mesmo se o jogo
  cair por OOM** (o `+` roda como root). Arquivo `keepes` na pasta mantém o ES aberto.
  Armadilha: o `.sh` lançado pelo ES está no cgroup do ES; parar o ES dentro dele mata o
  próprio launcher — por isso o relançamento desacoplado.

## 4. O que o kit do Bruno ensina que ainda NÃO aplicamos no Apotheon

Da skill (`skills/ports/SKILL.md`), `references/performance.md` e `port-knowledge/`:

1. **Medir antes de concluir (lição nº 1 do kit).** "Teste por SSH ≠ jogo aberto pelo menu.
   O ES ocupa 100–230 MB; no limite de 1 GB o jogo só cabe se o launcher fechar o ES."
   E: "Memória da GPU não aparece como anon. No Mali ela vem como file-rss; cada RenderTexture
   custa ~173 KB de malloc do driver." O teste decisivo pós-ASTC ainda não aconteceu — nada
   abaixo deve ser aplicado às cegas sem medir o pico de RSS+swap na carga do village-act1.
2. **ASTC em bloco maior (8x8) ou metade do lado.** `memoria-1gb.md`: Hades 5x5/6x6 → 8x8:
   986 → 502 MB; ou `texhalf` (metade do lado, cabeçalho original). O FNARepacker do TMNT só
   conhece o bloco que o `libastcUtil` usa (4x4, provado pelo log: 1 byte/px) — o kit mostra
   o caminho com o `astcenc` standalone (`/opt/system/Tools/PortMaster/astcenc.aarch64`
   existe no aparelho) decodificando e recodificando em 8x8, como o `pkgreduce` do Hades.
3. **Áudio fora do RSS (`filemap` / MAP_SHARED).** `memoria-1gb.md`: áudio grande e
   incompressível como `MAP_SHARED` de arquivo sai do RSS. Apotheon tem `Music.xwb` (366 MB)
   + `Ambient.xwb` (201 MB) — medir se o FAudio carrega os bancos ou faz streaming.
4. **zram real ≠ zram lógica.** Medir `/sys/block/zram0/mm_stat` (orig, compr, mem_used, limit,
   **max_used**) junto com o RSS; RAM física ≈ RSS + mem_used. E preferir **zram extra por
   sessão** (`hot_add`) a resetar a zram0 (ver `adaptadores-nextos-licoes.md`).
5. **Sessão de memória do NextOS** (`memory-session.sh`): `page-cluster=0`, `swappiness=100`,
   `min_free_kbytes>=16384`, `vfs_cache_pressure=50`, tudo restaurado no `trap EXIT`;
   `memory_guard.c` vigia MemAvailable (< 28 MB por 2 s → SIGUSR1 → `malloc_trim` +
   `UnloadUnusedAssets`); `page_warm.h` pré-lê ~32 MB de libs no título.
6. **Relógios (`port_clocks.py`, Infernax):** DDR 666 primeiro, depois GPU 520, CPU até
   1512 MHz, guarda térmica em estágios (82 °C → CPU 1104 MHz; 85 °C → GPU 300; 88 °C →
   DDR 528). Verificado no R36S dArkOS (Olija 07/12): quadros >50 ms 130 → 79 em 170 s.
   Atenção: o R36S chega a ~80 °C em 30 s de carga e a guarda recua a GPU para 400 MHz
   sem voltar.
7. **Mundo em 480x360, UI em 640x480** (Unity APK no Mali-G31): escala 0,75 no mundo,
   FBO único com "zero-blit", `glInvalidateFramebuffer`. No FNA não há variável de
   render-scale — o equivalente já aplicado é o backbuffer 640x480.
8. **Mipmaps importam mais que resolução** (`mali-tiler-alvos-copias.md`): Rayman Origins
   11–12 → 20 fps só com mipmap em textura estática (banda saturada). Verificar se as
   `.xnb` do Apotheon têm mips.
9. **Descobrir o teto antes de otimizar** (`achar-o-teto-e-medir.md`): chave de 1 pixel por
   draw (ou textura 1x1) separa limite de GPU; ~16 mil buffers GL vivos dão erro 1285 num
   aparelho de 850 MB; resolução interna nunca abaixo de 640 de largura.
10. **Não inventar sucesso** (AGENTS.md do kit): separar validação local / rodou no aparelho /
    imagem confirmada / som / controle. Processo vivo ou contador de quadros não prova imagem.

## 5. Propostas para o Apotheon — em ordem de impacto (nada aplicado)

### A. Segunda passada de textura: ASTC 8x8 (ou texhalf) — MAIOR IMPACTO ★★★★★
O repack atual é ASTC **4x4 = 8 bits/px**. ASTC **8x8 = 2 bits/px = 4× menor**.
Precedente: Hades 5x5/6x6 → 8x8: 986 → 502 MB (`memoria-1gb.md`, `hades-texreduce/pkgreduce.c`).
Como o FNARepacker não expõe tamanho de bloco (só `ASTC_QUALITY`, e `libastcUtil.so`
só tem `encodeAstcXNB`), o caminho é o do Hades: decodificar cada `.xnb` ASTC 4x4 com o
`astcenc` standalone e recodificar em 8x8, mantendo largura/altura (o motor calcula as
coordenadas dos atlas a partir delas). Ferramenta no aparelho:
`/opt/system/Tools/PortMaster/astcenc.aarch64` (725.240 B).
```bash
# ideia (a ferramenta custom ainda precisa ser escrita, no modelo do pkgreduce.c do Hades):
# para cada .xnb ASTC 4x4 em Content/: astcenc -dl in.astc tex.ktx && astcenc -cl tex.ktx out.astc 8x8 -fast
# depois remontar o .xnb com o payload 8x8. Backup: Content.orig já existe (1,1 GB).
```
Estimativa: Content 1,9 GB (4x4) → ~475 MB (8x8); RAM de textura na carga do nível cai ~4×.
Risco: perda de qualidade visível (arte flat tolera, como o Gabriel já aprovou); precisa de
ferramenta nova — o FNARepacker não faz isso sozinho. Alternativa mais simples e com o mesmo
efeito de RAM: **texhalf** (metade de cada lado = 1/4 da memória), mas no FNA não há loader
com `texhalf=1` como no T2 — teria que reescrever o `.xnb` com w/h pela metade.
**Antes de fazer: medir se o pico é mesmo textura** (ver proposta H).

### B. Parar o EmulationStation no launcher (padrão do kit) ★★★★
+85–124 MB (medido: ES 85.172 KB no boot, 124.132 KB após navegar). Padrão testado no Olija:
```bash
SELF=$(readlink -f "$0")
if [ -z "${PORT_DETACHED:-}" ] && [ ! -f "$(dirname "$SELF")/apotheon/keepes" ] \
   && systemctl is-active --quiet emulationstation 2>/dev/null \
   && command -v systemd-run >/dev/null && sudo -n true 2>/dev/null; then
  exec sudo -n systemd-run --unit="apotheon-port" --collect --wait --quiet \
    --uid="$(id -un)" --gid="$(id -gn)" -p "ExecStopPost=+/bin/systemctl start emulationstation" \
    -E PORT_DETACHED=1 -E HOME="$HOME" -E TERM="${TERM:-linux}" -E LANG="${LANG:-C.UTF-8}" /bin/bash "$SELF"
fi
if [ "${PORT_DETACHED:-}" = 1 ] && systemctl is-active --quiet emulationstation 2>/dev/null; then
  sudo -n systemctl stop emulationstation
fi
```
(De `entries/launcher-fecha-es.md`; o `ExecStopPost=+` religa o ES mesmo com OOM kill.)
Aviso do kit: avisar o usuário antes de parar o ES; `keepes` mantém o ES aberto.

### C. Sessão de memória do NextOS (sem tocar na zram) ★★★
Do `adaptadores-nextos-licoes.md` (`compat/memory-session.sh`), no launcher antes do `mono`,
com restauração no `trap EXIT`:
```bash
echo 0 > /proc/sys/vm/page-cluster 2>/dev/null
echo 100 > /proc/sys/vm/swappiness 2>/dev/null
echo 16384 > /proc/sys/vm/min_free_kbytes 2>/dev/null
echo 50 > /proc/sys/vm/vfs_cache_pressure 2>/dev/null
# restaurar os valores antigos no trap EXIT do launcher
```
Não muda zram nem swap — só o comportamento do kernel durante o jogo.

### D. `drop_caches` antes de carregar (NFSU2) ★★★
```bash
sync
echo 3 | sudo tee /proc/sys/vm/drop_caches > /dev/null 2>&1 || true
```
Libera cache de página para memória contígua antes da carga do nível. Barato e reversível.

### E. `oom_score_adj`: proteger o mono, sacrificar o áudio (Hollow Knight) ★★★
```bash
"$TASKSET" mono --ffast-math -O=all Apotheon.exe &
mono_pid=$!
echo -500 > "/proc/$mono_pid/oom_score_adj" 2>/dev/null
for victim in $(pgrep -f 'pulseaudio|bluealsa' 2>/dev/null); do
    echo 800 > "/proc/$victim/oom_score_adj" 2>/dev/null
done
wait "$mono_pid"
```
(De `HollowKnight.sh`.) Ressalva: no Apotheon, a falha do 1º AudioEngine no **início** crasha o
jogo — mas durante a carga do nível, perder o Pulse provavelmente só silencia. Testar com o
Pulse já no ar (o launcher já garante isso).

### F. `NoLighting=true` (já identificado, não aplicado) ★★
```bash
sed -i 's|<NoLighting>false</NoLighting>|<NoLighting>true</NoLighting>|' "$CFG"
```
Muda o visual (sem iluminação) — agressivo, mas o Gabriel já aprovou gráficos no mínimo.
Somar ao `sed` que já trava Width/Height/VSync/Shadows/NoBlur.

### G. `port_clocks.py` do Infernax (DDR 666 / GPU 520) ★★
Copiar o uso do UnMetal (`$GAMEDIR/port_clocks.py start`, `guard $PID`, `restore` no `trap EXIT`).
Verificar primeiro se o arquivo existe em `/roms/ports/unmetal/port_clocks.py` no aparelho.
Ganho medido no Olija junto com 30 fps (não separado); risco de calor (~80 °C em 30 s de carga).

### H. Medir o pico de verdade antes da próxima rodada ★★★ (fazer primeiro)
```bash
# durante a carga do village-act1, a cada 5 s:
# RSS do mono + /sys/block/zram0/mm_stat (orig/compr/mem_used/max_used) + swap usado
# e verificar se as .xnb têm mips (censo por dono, no modelo do Olija)
```
Se o pico for heap do Mono (e não textura), a proposta A não resolve — e o caminho seria GC
(`MONO_GC_PARAMS` já está no máximo razoável) ou `malloc_trim` periódico (ver I).
Também: conferir se o FNA3D cria muitas RenderTextures (o Apotheon usa blur/lighting em RTs;
o kit mede ~173 KB de malloc do driver por RT — no Olija, 3.929 RTs = 709 MB).

### I. `malloc_trim` periódico / memory guard (Elderand) ★★
Um vigia em segundo plano no launcher: se `MemAvailable < 28 MB` por 2 s, manda `SIGUSR1`
para o mono (o Mono SGen responde com coleta) — ou simplesmente roda `malloc_trim(0)` via
um processo auxiliar. Modelo: `memory_guard.c` do Elderand (citado em
`adaptadores-nextos-licoes.md`). Exige um binário/helper novo; deixar depois de A–E.

### J. Áudio como filemap (medir primeiro) ★★
Se o FAudio carregar `Music.xwb` (366 MB) + `Ambient.xwb` (201 MB) inteiros na RAM, mapear
os bancos com `MAP_SHARED` (modelo `filemap` do hdloader/Hades) tira isso do RSS.
**Medir antes**: o RSS do menu (~565–698 MB) sugere streaming, não carga total.

### K. Opções que precisam de aprovação do Gabriel (não aplicar sem ele pedir)
- **zram extra por sessão (hot_add, 512 MB)** — o kit prefere a `zram-control/hot_add` a
  resetar a zram0 (não perde o que o sistema já tinha, some no fim da sessão). Mas continua
  sendo aumento de swap — o Gabriel recusou zram maior.
- **Swapfile de 512 MB (NFSU1/NFSU2)** — recusado; e o kit avisa que **swap em arquivo de
  loop no exFAT travou o R36S** (só desligando no botão). `/roms` é exFAT — risco real,
  apesar de o NFSU2 usar o mesmo mecanismo neste aparelho.
- **Reduzir `MALLOC_MMAP_THRESHOLD_` de 131072 para 65536** (valor do Stardew Valley Mobile):
  devolve páginas ao SO mais cedo; barato, mas medir o efeito.

### L. Limpeza de disco (não é RAM, mas o cartão está com 95%)
Apagar `Content.orig` (1,1 GB) **depois** que a Campaign entrar e ficar estável — o backup
só é necessário até o repack 8x8 (proposta A) ser validado. Não apagar antes.

## 6. O que NÃO copiar (verificado que não serve ou é perigoso)
- `GC_FORCE_UNMAP_ON_GCOLLECT=1` / `GC_UNMAP_THRESHOLD=1` (Hollow Knight): é do GC Boehm
  (IL2CPP/Unity), não do SGen do Mono 6.12 — sem efeito no Apotheon.
- `SDL_AUDIODRIVER=dummy` (Marvel Cosmic Invasion): o Apotheon crasha sem o 1º AudioEngine.
- `CC_TEX_HALF` / `CC_DRAWSKIP` / `T2_MEMORY_FLOOR_MIB` / `T2_IMAGE_FILE_MAP`: variáveis do
  runtime T2 (Switch) — não existem no FNA. Só o conceito se aplica (proposta A).
- `FNA3D_OPENGL_WINDOW_DEPTHSTENCILFORMAT`: economiza < 1 MB no depth buffer 640x480.
- `XX_RENDER_SCALE` / mundo em 480x360: não há variável de render-scale no FNA.
- Resetar a zram0 para 200 MB (Arco): vai na direção oposta do que o Apotheon precisa.
- `BOX86_DYNAREC` / gl4es (Shovel Knight): só para binário x86 — o Apotheon já é ARM64 nativo.
- `UA_JIT_WARM` / `UA_GL_ARENA` / `UA_GLES_POOL` (Skul/Haiku): variáveis do `ua_host` Unity.
- Reescrever shaders / trocar `mediump` por `highp`: o kit diz que o custo de GPU fica em
  poucos draws e que opções globais costumam não mudar nada — medir por draw primeiro.

## 7. Ordem sugerida de aplicação
1. **H (medir o pico na carga do village-act1)** — 1 teste do Gabriel pelo menu, com coleta
   de RSS/swap/mm_stat a cada 5 s. Sem isso, A pode ser tiro no escuro.
2. **B (parar o ES) + C (sessão de memória) + D (drop_caches) + E (oom_score_adj)** — todos
   baratos, reversíveis, sem tocar em zram/swap; juntos liberam ~85–124 MB + margem de OOM.
3. Testar a Campaign.
4. Se ainda morrer: **A (ASTC 8x8)** — o maior ganho, mas exige ferramenta nova (decodificar
   ASTC 4x4 → recodificar 8x8 com `astcenc`, no modelo do `pkgreduce.c` do Hades).
5. Depois: **F (NoLighting)** e **G (port_clocks.py)**.
6. Só com aprovação do Gabriel: **K (zram por sessão via hot_add)**.

## Arquivos consultados
- No aparelho (só leitura): `/roms/ports/*.sh` (todos os 149 launchers, via `grep` de
  `MALLOC|GC_|MONO_GC|FNA3D|ASTC|repack|swapfile|swapon|systemctl stop|emulationstation|taskset|ulimit|TEX_HALF|DRAWSKIP|MEMORY_FLOOR|640|480|QUALITY|HEAP|nursery|zram|LD_PRELOAD|SDL_VIDEODRIVER|SDL_AUDIODRIVER` — 587 linhas),
  `/roms/ports/Apotheon.sh`, `/roms/ports/Well Dweller.sh`, `/roms/ports/welldweller/` (launcher
  `.before-*`, `reports/memory.log`, `reports/r36s-guest-640x480.log`),
  `/roms/ports/HollowKnight.sh`, `/roms/ports/Dead Space.sh`, `/roms/ports/Terraria.sh`,
  `/roms/ports/NFSU2.sh`, `/roms/ports/Max Payne.sh`, `/roms/ports/N.O.V.A. 3.sh`,
  `/roms/ports/Marvel Cosmic Invasion.sh`, `/roms/ports/Stardew Valley Mobile.sh`,
  `/roms/ports/Mina the Hollower.sh`, `/roms/ports/Terminator 2D NO FATE.sh`,
  `/roms/ports/Oddworld Strangers Wrath.sh`, `/roms/ports/Perfect Dark.sh`,
  `/roms/ports/Metroid Prime Origins.sh`, `/roms/ports/Asphalt 8 - Airborne.sh`,
  `/roms/ports/Modern Combat 4.sh`, `/roms/ports/Shadowgun.sh`, `/roms/ports/Gangstar Rio.sh`,
  `/roms/ports/Shovel Knight.sh`, `/roms/ports/Skul.sh`, `/roms/ports/Haiku, the Robot.sh`,
  `/roms/ports/Dust - an Elysian Tail.sh`, `/roms/ports/UnMetal.sh`,
  `/roms/ports/Crypt Custodian.sh`, `/roms/ports/Aggelos.sh`, `/roms/ports/Berserk Boy.sh`,
  `/roms/ports/9 Years of Shadows.sh`, `/roms/ports/apotheon/log.txt`,
  `/home/ark/.local/share/Apotheon/Config-7.cfg` (inteiro), `/sys/block/zram0/mm_stat`,
  `du -sb /roms/ports/*` (top 40).
- Repositórios do Bruno (só leitura de texto): `ports-skill-kit/skills/ports/SKILL.md`,
  `ports-skill-kit/skills/ports/references/performance.md`,
  `ports-skill-kit/port-knowledge/{ROUTES,PORTS,DEVICES}.md`,
  `port-knowledge/entries/{memoria-1gb,launcher-fecha-es,t2-nvn-texturas-bc-e-sincronizacao,mali-rendertexture-malloc,mali-tiler-alvos-copias,achar-o-teto-e-medir,adaptadores-nextos-licoes,jitwarm-probe-cctor-mono6}.md`,
  `doster-ports/ports/{well-dweller/{PORT,README}.md,hades/{README.md,hades-texreduce/pkgreduce.c},rush-rally-origins/{STATUS,AGENTS}.md}`,
  `doster-ports/ports/hades/hades-texreduce/mod/convert.sh`.
