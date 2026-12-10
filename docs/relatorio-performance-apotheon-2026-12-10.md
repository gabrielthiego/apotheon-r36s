# Relatório — Performance do Apotheon no R36S (sem aumentar zram)

Data: 2026-12-10. Investigação via SSH no aparelho. **Nada foi aplicado** — só leitura.
Regra do Gabriel: NÃO aumentar zram (recusou 1,5 GB). Arte do jogo é flat estilo vaso grego → texturas podem ser reduzidas agressivamente. Pode matar LOCAL/ONLINE e o que não for usado.

## 1. Diagnóstico — por que morre no `village-act1`

Sintoma medido: jogo entra no menu e no vídeo, mas morre em `Loading village-act1`, RAM 850/895 MB, swap 636/815 MB, sem Crash log novo e sem OOM killer no dmesg.

Causa raiz (a mais importante): **as texturas do Apotheon são DXT dentro de `.xnb`, e o Mali-G31 NÃO tem suporte a DXT/S3TC** (só ASTC/ETC2). O FNA3D, sem suporte de hardware, descomprime cada textura DXT para RGBA8 na RAM — DXT5 (1 byte/px) vira 4 bytes/px (4×), DXT1 (0,5 byte/px) vira 8×. No carregamento do nível, dezenas de texturas grandes são descomprimidas de uma vez e a RAM estoura.

Evidências lidas no aparelho:
- `Content/` tem **3.125 arquivos `.xnb`, 1,1 GB** no disco.
- Maiores texturas: `UI/Menu/bumpmap.xnb` 4.949.442 B, `packed_brushes_dict_texture.xnb` 3.952.000 B, `packed_brushes.xnb` 3.833.188 B, `Brushes/surface03.xnb` 3.731.760 B, `UI/Menu/menu-surface-old.xnb` 2.989.870 B.
- O `FNARepacker.exe` do TMNT contém `DecompressDxt1`, `DecompressDxt3`, `DecompressDxt5`, `encodeAstcXNB`, `GetXNBTexture` — ou seja, o formato é exatamente DXT em `.xnb` e a ferramenta existe para converter.
- `repack.src` do TMNT diz literalmente: `# Re-encode game textures due to RAM constraints.`
- `village-act1.xml` tem **0 referências** a `act2`, `act3` ou `LoadLevel` — o jogo NÃO carrega todos os atos de uma vez; o pico é só o nível atual + sub-mapas por demanda.
- Tentativa de decodificar os `.xnb` localmente (zip `app_208750.zip` + `lz4.block`) falhou no LZ4 — dimensões exatas por textura não foram extraídas. O campo "tamanho descomprimido" do `bumpmap.xnb` é 10.562.677 B, confirmando a ordem de grandeza.

## 2. Achados verificados (com valores exatos)

### Config-7.cfg (`/home/ark/.local/share/Apotheon/Config-7.cfg`, 15.358 B)
Já está: `<Width>640</Width>`, `<Height>480</Height>`, `<VSync>false</VSync>`, `<FullScreen>true</FullScreen>`, `<Shadows>false</Shadows>`, `<Zoom>1</Zoom>`.
Ainda dá para baixar: `<NoBlur>false</NoBlur>` → `true` (tira blur), `<NoLighting>false</NoLighting>` → `true` (tira iluminação — muda o visual, agressivo).
Sem efeito em RAM: `<NoPartUpdate>` / `<NoEntUpdate>` / `<NoAIUpdate>` / `<NoPhysicsUpdate>` etc. (todos `false`) — são chaves de debug; ligar quebra o jogo, NÃO mexer (só `NoPartUpdate` seria cogitável e ainda assim corta partículas do gameplay).
Volumes (`EffectsVolume`/`MusicVolume`/`VoiceVolume` = 100) só abafam, não descarregam bancos de áudio.
**Importante:** o jogo reescreve o `Config-7.cfg` ao sair (mtime 09:14 após a sessão, com o `Width` 1024 que o Gabriel escolheu no Options). Editar o arquivo uma vez NÃO trava nada — o launcher precisa reaplicar a cada abertura (ver proposta C).

### EmulationStation — 85 a 124 MB de RAM parada
- Logo após boot: `emulationstation` PID 696, RSS **85.172 KB**, VSZ 369.024 KB.
- Depois de navegar no menu: RSS **124.132 KB** (cache de capas).
- Nenhum port do aparelho para o ES no lançamento pelo menu: os 4 que têm `systemctl stop emulationstation.service` (`9 Years of Shadows.sh`, `Apple Knight.sh`, `Elderand.sh`, `Sword of Xolan.sh`) só fazem isso quando `SSH_CONNECTION` está setado (modo teste via SSH).
- Mas o padrão para sobreviver ao ES parado EXISTE no aparelho: `Berserk Boy.sh` linhas 88–132 — re-executa o launcher via `systemd-run --quiet --collect --unit="portlandia-berserkboy-$$-..." --uid=... --gid=... --property=KillMode=control-group --setenv=PORTLANDIA_SYSTEMD_UNIT=1 --setenv=PORTLANDIA_STOP_ES=1`, e o `launch.sh` interno para o ES. É o modelo a copiar.

### Serviços em segundo plano (medido com o jogo parado)
| Processo | RSS |
|---|---|
| tailscaled (+ wrapper sudo) | 38.524 KB + 6.768 KB |
| NetworkManager | 17.756 KB |
| wpa_supplicant | 10.460 KB |
| bluetoothd | 5.788 KB |
| scripts bt-sink/bt-volume + mpris-proxy | ~7.500 KB |
| pulseaudio (2 instâncias) | 25.280 KB + 8.732 KB |
| systemd --user | 12.316 KB |
| **Total rede+bluetooth (parável)** | **~79 MB** |
O controle é o gamepad embutido (GO-Super Gamepad), não Bluetooth. O jogo é offline: Wi-Fi/Tailscale só servem para o meu acesso remoto. Parar tudo isso libera ~79 MB, mas mata meu SSH — tem que ser feito pelo launcher DEPOIS que eu sair, e o Gabriel religa pelo menu Tools se precisar.

### Áudio — bancos enormes, mas mexer é arriscado
- `Content/Music/Music.xwb` **366 MB**, `Content/AudioCompiled/Ambient.xwb` **201 MB**, `Wave Bank.xwb` **70 MB**, `Vocals_Action.xwb` **42 MB** — total ~679 MB em disco.
- O log já mostrou `Failed to create mastering voice!` (segundo AudioEngine, o `Soundtrack`) e o jogo CONTINUOU até `Loading village-act1` — a falha do segundo engine é tolerada.
- Mas a falha do PRIMEIRO AudioEngine derruba o jogo (`Crash_56.log`, `Crash_78.log`, `Crash_777.log`: `System.InvalidOperationException: Engine initialization failed!` no `Soundtrack..ctor`).
- Conclusão: **não dá para desativar o áudio** — o jogo crasha se o AudioEngine falhar. `MusicVolume=0` não descarrega banco nenhum. Apagar `Music.xwb`/`Ambient.xwb` provavelmente quebra a inicialização do engine — só testaria com backup e esperando crash. O RSS do menu (~698 MB) sugere que os bancos NÃO estão todos residentes (são streamados pelo FAudio/XACT); não há prova de que estejam.
- `Dialog/VoiceCompiled/` tem 71 MB (vozes); `Dialog/conversations/` só 2,3 MB. Não há pacotes de idioma separados para remover — o jogo parece ser só inglês; nada de locale/lang encontrado em `Content/` ou `gamedata/`.

### Conteúdo não usado (LOCAL/ONLINE)
- `Content/UI/MPLevels/` **8,5 MB**; níveis MP: `dm-arena/dm-ares/dm-caves/dm-dionysus/dm-garden/dm-grove/dm-island/dm-palace/dm-ruins/dm-villa/dm-zeus.xml` (11 arquivos) + `ldm-arena/ldm-fields/ldm-forest/ldm-giants/ldm-ship.xml` (5 arquivos).
- `AllowCoop` já é `false` no config; `MpMode=Deathmatch`, `MPLevel=dm-palace` são só defaults.
- Atenção: `PlayerClass` no config é `MPClasses\Heavy` — o personagem do single-player usa a pasta `MPClasses`; **NÃO apagar `MPClasses/`**.
- `Lidgren.Network.dll` está em `gamedata/` (rede do multiplayer) — é DLL pequena, carregada sob demanda.
- Veredito: apagar os `.xml` dm/ldm + `UI/MPLevels/` é seguro para a Campaign (o `village-act1` não referencia nada disso) e economiza ~9 MB de disco, mas **~0 MB de RAM** na Campaign, porque esse conteúdo só é carregado se o modo for escolhido. Os botões LOCAL/ONLINE no menu são código — removê-los de verdade exigiria patch MonoMod (precedente: TMNT usa `patches/*.dll` + `MONOMOD_MODS` + `MONOMOD_DEPDIRS` e recompila com `mono --ffast-math -O=all --aot`). Possível, mas é trabalho de patch, não de apagar arquivo. Apagar os mapas sem patch deixa os modos quebrados se o Gabriel clicar neles por acidente.

### Vídeos — dá para baixar a resolução, sim
- `Content/Videos/opening_720p.ogv`: **Theora 1280x720, 29,97 fps, 55,51 s, 4054 kb/s, 28 MB** (+ Vorbis 48 kHz estéreo 80 kb/s).
- `Content/Videos/credits_720p.ogv`: **Theora 1280x720, 29,97 fps, 105,09 s, 1802 kb/s, 23,6 MB**.
- Cada um tem um `.xnb` ponteiro minúsculo (266/268 B).
- Ferramenta no aparelho: `/usr/bin/ffmpeg` e `/usr/bin/ffprobe` existem, com encoder `libtheora`. Também existe `/roms/ports/tmntsr/utils/ffmpeg`.
- Receita pronta no aparelho (`TMNT/repack.src`, função `intro()`): `ffmpeg -y -i Content/Videos/TMNT_GameIntro.ogv -vf "scale=iw/2:ih/2" -c:v libtheora -q:v 5 -c:a copy /tmp/PATCH_...ogv` — ou seja, 1280x720 → **640x360**.
- Pular o vídeo também funciona: quando o vídeo falha, aparece o diálogo `Could not play video` + `OKAY` e o jogo continua (observado). Renomear `opening_720p.ogv` faria o mesmo, mas com um diálogo para apertar OK a cada abertura.
- Honestidade: o vídeo engasga por decodificação Theora na CPU fraca, não por RAM — re-encodar melhora o engasgo e o tempo de carga, mas economiza pouca RAM (buffers de decode de alguns MB). Não é o que vai fazer o nível entrar; é complemento.

### GC do Mono — precedente no aparelho
- `Charlie Murder.sh:36`: `export MONO_GC_PARAMS="nursery-size=128m,major=marksweep"`
- `Rogue Legacy.sh:53`: `export MONO_GC_PARAMS="major=marksweep,nursery-size=32m"`
- `HollowKnight.sh`: `GC_FORCE_UNMAP_ON_GCOLLECT=1`, `GC_UNMAP_THRESHOLD=1` (GC Boehm, não SGen — não copiar para Mono).
- Mono do port: `mono-6.12.0.122-aarch64.squashfs` (SGen). `major=marksweep-conc` (concorrente) é suportado no SGen do Mono 6.12.

### Outras variáveis FNA3D/SDL
Lidas em `/roms/ports/apotheon/libs/libFNA3D.so.0` (`strings | grep FNA3D_`): existem `FNA3D_FORCE_DRIVER`, `FNA3D_OPENGL_FORCE_ES3`, `FNA3D_OPENGL_FORCE_VBO_DISCARD` (já aplicados), `FNA3D_OPENGL_FORCE_CORE_PROFILE`, `FNA3D_OPENGL_FORCE_COMPATIBILITY_PROFILE`, `FNA3D_OPENGL_WINDOW_DEPTHSTENCILFORMAT`, `FNA3D_MOJOSHADER_PROFILE`, `FNA3D_BACKBUFFER_SCALE_NEAREST`, `FNA3D_ENABLE_LATESWAPTEAR`.
**Não existe variável FNA3D/SDL de downscale de textura ou de limite de VRAM.** `FNA3D_OPENGL_WINDOW_DEPTHSTENCILFORMAT` (ex.: Depth16) economizaria <1 MB no depth buffer de 640x480 — irrelevante. Redução de textura só via repack ASTC (proposta A) ou ferramenta customizada de downscale (ver nota abaixo).

### Swapfile do NFSU2 — listar, não aplicar
`NFSU2.sh` linhas 91–100: se swap < 256 MB, cria `.swapfile` de **512 MB** na SD (`dd bs=1M count=512`, `mkswap`, `swapon`). É swap em arquivo, não zram — mecanismo diferente, mas o Gabriel recusou aumento de swap virtual; listar como opção separada para ele decidir, NÃO aplicar sem aprovação.

## 3. Propostas em ordem de impacto (nada aplicado)

### A. Repack ASTC de todas as `.xnb` — MAIOR IMPACTO ★★★★★
O que o TMNT/Charlie Murder/Scott Pilgrim/Bastion já fazem neste aparelho, para o mesmo motor (FNA) e o mesmo formato (`.xnb` DXT).
Por que funciona: ASTC é nativo no Mali-G31 — a textura fica comprimida na GPU (ASTC 8x8 ≈ 1 byte/px, igual ao DXT5) em vez de ser descomprimida para RGBA8 (4 bytes/px). É o único item que ataca a causa raiz. Arte flat tolera qualidade baixa.
Como fazer (copiar o pipeline do TMNT, sem inventar):
```bash
# 1. Backup primeiro (fora do aparelho ou em pasta separada — Content tem 1,1 GB)
cp -r /roms/ports/apotheon/gamedata/Content /roms/ports/apotheon/gamedata/Content.orig
# 2. Copiar a ferramenta do TMNT para o port do Apotheon
cp /roms/ports/tmntsr/FNARepacker.exe /roms/ports/apotheon/gamedata/
cp /roms/ports/tmntsr/libs/libastcUtil.so /roms/ports/apotheon/libs/
# 3. Rodar com o Mono do PortMaster (o mesmo do launcher), qualidade baixa p/ arte flat
#    (TMNT usa 60.0; Charlie Murder usa 10.0 por padrão e 60.0 só com HQ_COMPRESSION=1;
#     Scott Pilgrim usa 30.0. Para o vaso grego, 10.0 é o ponto de partida.)
export ASTC_QUALITY=10.0
export LD_LIBRARY_PATH="/roms/ports/apotheon/libs:$LD_LIBRARY_PATH"
mono /roms/ports/apotheon/gamedata/FNARepacker.exe /roms/ports/apotheon/gamedata/Content/
# 4. Marcar como feito, como os outros ports
touch /roms/ports/apotheon/gamedata/.astc_done
```
Tempo esperado: TMNT levou ~15 min na primeira vez; Bastion diz 20–40 min. É one-time.
Risco: conversão in-place — por isso o backup do passo 1 é obrigatório. Se alguma textura corromper, restaura-se a pasta.
Nota sobre downscale: o `FNARepacker.exe` **não tem opção de reduzir resolução** (nenhum `scale`/`resize`/`half` nos strings dele) — ele re-encoda no mesmo tamanho. Downscale de 50% exigiria ferramenta customizada (descompactar `.xnb` → redimensionar → re-encodar ASTC → remontar `.xnb`); há peças no aparelho (`/roms/ports/tmntsr/utils/encoder.py`, `pil_codec.py`, `_encoder_neon.abi3.so`), mas não um pipeline pronto. Com ASTC em qualidade 10, o downscale provavelmente nem será necessário.

### B. Parar o EmulationStation durante o jogo — libera 85–124 MB ★★★★
Copiar o padrão do `Berserk Boy.sh` (linhas 88–132): o launcher se re-executa numa unit transitória do systemd e o `launch.sh` interno para o ES.
```bash
# no início do Apotheon.sh, antes de rodar o jogo (adaptado do Berserk Boy):
unit="portlandia-apotheon-$$-$(date +%s)"
sudo systemd-run --quiet --collect --unit="$unit" --uid="$(id -u)" --gid="$(id -g)" \
  --property=KillMode=control-group \
  --setenv=PORTLANDIA_SYSTEMD_UNIT=1 \
  bash "$0" "$@"
# dentro da segunda execução: parar o ES e restaurar no fim
sudo systemctl stop emulationstation.service
# ... roda o jogo ...
trap 'sudo systemctl start emulationstation.service' EXIT
```
Risco: se o jogo travar feio, o ES pode não voltar sozinho (o `trap EXIT` cobre a saída normal; o padrão do Berserk Boy/9 Years usa `trap pc_frontend_restore EXIT` + `trap 'exit 143' HUP TERM`). Testar com SSH por perto na primeira vez.

### C. Travar os gráficos no mínimo no launcher — impede o jogo de subir ★★★
O jogo reescreve o config ao sair, então o launcher precisa reaplicar antes de cada abertura (colocar no `Apotheon.sh`, antes do `mono`):
```bash
CFG="$HOME/.local/share/Apotheon/Config-7.cfg"
sed -i 's|<Width>[0-9]*</Width>|<Width>640</Width>|; s|<Height>[0-9]*</Height>|<Height>480</Height>|; s|<VSync>true</VSync>|<VSync>false</VSync>|; s|<Shadows>true</Shadows>|<Shadows>false</Shadows>|; s|<NoBlur>false</NoBlur>|<NoBlur>true</NoBlur>|' "$CFG"
# agressivo, opcional (muda o visual — sem iluminação):
sed -i 's|<NoLighting>false</NoLighting>|<NoLighting>true</NoLighting>|' "$CFG"
```
NÃO usar `chattr +i` (config só-leitura): o jogo pode crashar ao tentar salvar — não testado, evitar.
Remover as opções altas do menu Options não é possível por config — os valores são código; o travamento acima é o que dá para fazer sem patch binário.

### D. Ajuste de GC do Mono ★★★
Adicionar no `Apotheon.sh`, junto aos outros `export`:
```bash
export MONO_GC_PARAMS="major=marksweep-conc,nursery-size=32m,soft-heap-limit=512m"
```
Base: `Rogue Legacy.sh` usa `major=marksweep,nursery-size=32m`; `Charlie Murder.sh` usa `nursery-size=128m,major=marksweep`. Nursery pequeno (32m) segura menos RAM; `marksweep-conc` coleta em paralelo (menos pausas); `soft-heap-limit` pede ao SGen para devolver memória ao SO acima do limite. Impacto real incerto (o pico é textura, não heap gerenciado), mas é barato e reversível.

### E. Parar serviços de fundo no launcher — libera ~79 MB ★★★
Depois do jogo iniciado (ou no launcher, antes do `mono`, ciente de que mata o SSH):
```bash
sudo systemctl stop bluetooth.service 2>/dev/null
sudo systemctl stop NetworkManager.service 2>/dev/null
sudo systemctl stop wpa_supplicant.service 2>/dev/null
sudo tailscale down 2>/dev/null  # ou: sudo kill $(pidof tailscaled)
```
Valores medidos: tailscaled 38,5 MB, NetworkManager 17,8 MB, wpa_supplicant 10,5 MB, bluetoothd 5,8 MB, scripts BT ~7,5 MB. **NÃO parar o PulseAudio** (o jogo crasha sem ele) e **não parar o `systemd --user`**. O Gabriel religa Wi-Fi/Tailscale pelo menu Tools depois de jogar. Fazer isso só depois que o resto estiver aplicado, e avisar que o acesso remoto cai.

### F. Vídeos em resolução menor ★★ (conforto, não RAM)
```bash
# no aparelho, com o ffmpeg que já existe (receita do TMNT/repack.src)
/usr/bin/ffmpeg -y -hide_banner -loglevel error \
  -i /roms/ports/apotheon/gamedata/Content/Videos/opening_720p.ogv \
  -vf "scale=640:360" -c:v libtheora -q:v 5 -c:a copy \
  /tmp/opening_640.ogv
# conferir com ffprobe e só então substituir (backup do original)
cp /roms/ports/apotheon/gamedata/Content/Videos/opening_720p.ogv /roms/ports/apotheon/gamedata/Content/Videos/opening_720p.ogv.orig
mv /tmp/opening_640.ogv /roms/ports/apotheon/gamedata/Content/Videos/opening_720p.ogv
# mesmo para credits_720p.ogv (só toca no menu Credits)
```
Alternativa para pular (com diálogo OK a cada abertura):
```bash
mv /roms/ports/apotheon/gamedata/Content/Videos/opening_720p.ogv /roms/ports/apotheon/gamedata/Content/Videos/opening_720p.ogv.off
```

### G. Remover conteúdo LOCAL/ONLINE e dispensável ★ (disco, ~0 RAM)
Seguro para a Campaign (nada disso é referenciado pelo `village-act1`):
```bash
# mover (não apagar) para poder voltar atrás
mkdir -p /roms/ports/apotheon/unused
mv /roms/ports/apotheon/gamedata/Content/Levels/dm-*.xml /roms/ports/apotheon/gamedata/Content/Levels/ldm-*.xml /roms/ports/apotheon/unused/
mv /roms/ports/apotheon/gamedata/Content/UI/MPLevels /roms/ports/apotheon/unused/
mv /roms/ports/apotheon/gamedata/Content/Videos/credits_720p.ogv /roms/ports/apotheon/unused/  # só toca em Credits
```
**NÃO mover:** `MPClasses/` (o single-player usa), `Lidgren.Network.dll`, `Steamworks-CS.dll`, `Dialog/`, `Levels/village-*.xml`, `Levels/Acropolis|Agora|Apollo|...` (campanha).
Economia real: ~9 MB de disco + créditos; RAM na Campaign ≈ 0. Os botões LOCAL/ONLINE continuam no menu (são código); para sumirem de verdade, precisaria de patch MonoMod como o do TMNT — trabalho maior, deixar para depois do repack ASTC.

### H. Áudio — NÃO mexer ✗
- Não desativar o segundo AudioEngine nem o áudio todo: o jogo crasha (`Engine initialization failed!`).
- `MusicVolume=0` no config não economiza RAM.
- Apagar `Music.xwb` (366 MB) ou `Ambient.xwb` (201 MB): alto risco de crash na inicialização — só com backup e teste, e sem expectativa de ganho (bancos parecem streamados).

### I. Carregamento por partes — já é assim ✓
`village-act1.xml` não referencia outros atos; sub-mapas (`village-act1-market`, `-temple`, `-blacksmith` etc.) carregam por demanda. Nada a forçar aqui.

### J. Swapfile de 512 MB (estilo NFSU2) — opção separada, precisa de aprovação
```bash
# de /roms/ports/NFSU2.sh:91-100 — só se o Gabriel aprovar explicitamente
dd if=/dev/zero of="$GAMEDIR/.swapfile" bs=1M count=512 status=none
mkswap "$GAMEDIR/.swapfile"; sudo swapon "$GAMEDIR/.swapfile"
```
É swap em arquivo na SD (lento), não zram — mas o Gabriel recusou aumento de swap virtual, então NÃO aplicar sem ele pedir.

## 4. Ordem sugerida de aplicação
1. **A (ASTC)** — ataca a causa raiz; sozinho pode resolver.
2. **C (travar gráficos)** + **D (GC)** — 5 minutos, reversível, junto com A.
3. Testar entrar na Campaign.
4. Se ainda morrer: **B (parar ES)** — +85–124 MB.
5. Se ainda morrer: **E (parar serviços)** — +79 MB, com o aviso do SSH.
6. **F (vídeos)** e **G (limpeza)** quando der — conforto e disco, não decisivos.
7. Só se tudo falhar e o Gabriel mudar de ideia: **J (swapfile)** ou zram.

## 5. Tabela por ideia do Gabriel
| Ideia | Viável? | Efeito |
|---|---|---|
| Pular vídeos de abertura | Sim | Renomear `.ogv` (com diálogo OK) ou re-encodar 640x360; melhora engasgo, pouca RAM |
| Vídeo em resolução menor | Sim | ffmpeg+libtheora no aparelho; receita do TMNT pronta |
| GC do Mono | Sim | `MONO_GC_PARAMS="major=marksweep-conc,nursery-size=32m,soft-heap-limit=512m"` |
| Parar bluetooth/wifi/tailscale | Sim, com ressalva | ~79 MB; mata SSH; religar pelo Tools |
| Remover mapas MP, idiomas, créditos | Parcial | Disco ~9 MB; RAM ≈ 0 na Campaign; sem pacotes de idioma no aparelho; botões do menu continuam (só patch MonoMod os tira) |
| Desativar 2º AudioEngine / baixar áudio | Não | Crash garantido no 1º engine; volume 0 não descarrega banco |
| Carregar atos por partes | Já é assim | `village-act1` não carrega outros atos |
| Variável FNA3D/SDL p/ textura | Não existe | Só repack ASTC resolve textura |
| Repack ASTC / downscale | Sim (ASTC); downscale exige ferramenta custom | ASTC = maior impacto; downscale 50% não tem ferramenta pronta |
| Travar gráficos no mínimo | Sim, via launcher | Reaplicar config com `sed` a cada abertura; `NoBlur=true`, `NoLighting=true` (agressivo) |
| Parar EmulationStation | Sim, com padrão do Berserk Boy | +85–124 MB |

## Arquivos consultados (todos lidos no aparelho)
- `/home/ark/.local/share/Apotheon/Config-7.cfg` (inteiro)
- `/roms/ports/Apotheon.sh` (inteiro)
- `/roms/ports/Fez.sh`, `TMNTShreddersRevenge.sh`, `Bastion.sh`, `HollowKnight.sh`, `Celeste64.sh`, `Charlie Murder.sh`, `Rogue Legacy.sh`, `NFSU2.sh`, `9 Years of Shadows.sh`, `Berserk Boy.sh`, `Apple Knight.sh`, `Elderand.sh`, `Sword of Xolan.sh`, `scottpilgrimex/repack.src`, `charliemurder/repack.src`, `tmntsr/repack.src`, `tmntsr/repack.log`, `tmntsr/tmntsr.md`
- `/roms/ports/tmntsr/FNARepacker.exe` (strings), `/roms/ports/tmntsr/libs/`, `/roms/ports/tmntsr/utils/`
- `/roms/ports/apotheon/libs/libFNA3D.so.0` (strings), `/roms/ports/apotheon/gamedata/Apotheon.exe` (strings)
- `/opt/system/Tools/PortMaster/astcenc.aarch64`, `/roms/tools/PortMaster/astcenc.aarch64`
- `Content/` (tamanhos por pasta e maiores `.xnb`), `Content/Levels/` (lista + `village-act1.xml`), `Content/Videos/` (ffprobe dos 2 `.ogv`), `Content/AudioCompiled/` e `Content/Music/` (tamanhos dos `.xwb`), `Dialog/` (73 MB: `VoiceCompiled/` 71 MB, `conversations/` 2,3 MB)
