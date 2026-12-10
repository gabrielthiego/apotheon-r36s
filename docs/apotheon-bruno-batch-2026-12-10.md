# Apotheon — lote do Bruno (skill kit) aplicado no R36S

Data: 2026-12-10. Aprovado pelo Gabriel ("Já aplica o material do Bruno").
Base: `relatorio-pesados-apotheon-2026-12-10.md` (propostas B, C, D, E, F) +
`ports-skill-kit/` (SKILL.md, references/performance.md,
port-knowledge/entries/launcher-fecha-es.md — padrão Olija).
Launcher: `/roms/ports/Apotheon.sh` — backups:
`/roms/ports/Apotheon.sh.bak-bruno-batch` (antes do lote) e
`/roms/ports/Apotheon.sh.bak-pulse-good` (antes da correção pulse_good).
`bash -n` OK após cada patch.

## O que foi aplicado

- **B — Parar o EmulationStation no launcher** (padrão do kit): bloco no topo
  do launcher; relança via `systemd-run --unit="apotheon-port" --collect --wait`
  com `ExecStopPost=+/bin/systemctl start emulationstation` (religa o ES mesmo
  com OOM kill). Toque em `/roms/ports/apotheon/keepes` mantém o ES aberto.
- **C — Sessão de memória estilo NextOS**: antes do mono, salva os valores e
  aplica `page-cluster=0`, `swappiness=100` (já era 100),
  `min_free_kbytes=16384` (era 3805), `vfs_cache_pressure=50` (era 150);
  restaura via `trap EXIT` + `trap TERM/HUP/INT` + restauração explícita
  após o `wait`. Não toca em zram/swap.
- **D — drop_caches antes do jogo**: `sync; echo 3 | sudo tee
  /proc/sys/vm/drop_caches` (padrão NFSU2).
- **E — oom_score_adj** (Hollow Knight): mono roda em background (tee por
  process substitution, PID capturado em MONO_PID); `echo -500` no mono via
  sudo, `echo 800` no pulseaudio/bluealsa. `wait $MONO_PID` no lugar do pipe.
- **F — NoLighting=true**: somado ao `sed` que já trava Width 640, Height 480,
  VSync false, Shadows false, NoBlur true.

## Pulse — causa raiz encontrada e correção aplicada

Sintoma (10:30, Gabriel): `pulse-start: 10:30:40, Daemon startup failed, rc=1`
→ crash SDL_INIT_AUDIO / Engine initialization failed (Crash_575.log).

Investigação:
- Em ambiente limpo via SSH, o Pulse em primeiro plano abre o ALSA sem erro
  e o `systemctl --user stop` funciona — o problema não é ALSA nem systemd.
- No aparelho há **dois daemons Pulse competindo**: um órfão (PPID 1,
  `--daemonize=no --exit-idle-time=-1 --no-cpu-limit --disable-shm=false`) e
  o serviço systemd (`ExecStart=/usr/bin/pulseaudio --daemonize=no
  --log-target=journal`, `Restart=on-failure` — Main PID mudou 85801 → 87313
  em ~2 min). O `systemctl --user stop` retorna na hora, mas a parada é
  assíncrona; o launcher não esperava o processo sumir antes de subir um novo.
- **Causa decisiva (teste 10:36–10:38)**: o launcher antigo só chamava
  `start_pulse` se o `pactl info` falhasse — e o `pactl` passou no início
  (nenhuma linha `pulse-start` no log). Mas o daemon que respondeu era o do
  **systemd, sem `--exit-idle-time`**, que sai sozinho após **20 s sem
  cliente**. O jogo só conecta o áudio depois de carregar as texturas;
  quando criou o AudioEngine, o Pulse já tinha morrido → Crash_157.log.

Correção no launcher (função `pulse_good` + `start_pulse` reescrito):
- `start_pulse` agora: para socket+serviço, mata todos os pulse e **espera
  até 10 s até NENHUM processo pulse restar** (`pgrep -x`), limpa socket/pid,
  sobe `pulseaudio --daemonize --exit-idle-time=-1` com log em
  `$GAMEDIR/pulse.log`, verifica com `pulse_good` em loop; 3 tentativas e
  fallback para `systemctl --user start pulseaudio.service`.
- `pulse_good()`: `pactl info` OK **e** o dono do socket (pidfile
  `/run/user/1000/pulse/pid`) tem `--exit-idle-time=-1` no cmdline. Só esse
  daemon vale; o do systemd é reiniciado.
- O bloco do Pulse agora roda `start_pulse` quando `pulse_good` é falso
  (antes: só quando o `pactl` falhava).

## Teste SSH do lote (simulação de menu, cgroup do ES, padrão do kit)

- Lançador retornou rc=143 (SIGTERM) — esperado: ao parar o ES, o cgroup
  mata o processo externo; a unidade transitória continua.
- **ES voltou sozinho** (ExecStopPost funcionou) e os **sysctls foram
  restaurados** (3/100/3805/150). Unidade `apotheon-port` coletada.
- O jogo **chegou a carregar texturas** (`Uploading texture...` no log) e
  caiu no AudioEngine (Crash_157.log) — foi o que motivou a correção
  `pulse_good` acima. Sem OOM no dmesg.
- **Atenção**: durante esse teste o aparelho ficou inacessível via Tailscale
  por ~2 min (SSH fechado, HTTP 000) e voltou sozinho às 10:39:54, com ES
  ativo e RAM 185/895 MB. Causa não determinada (sem OOM no dmesg).

## NÃO aplicado (conforme a tarefa)

ASTC 8x8 (segunda passada), port_clocks.py, zram por sessão, swapfile,
apagar `Content.orig`.

## Pendente

- **Reteste do launcher com a correção `pulse_good`** (o reteste foi
  interrompido e não deve ser repetido por este agente) e, depois, o teste
  decisivo do Gabriel pelo menu: entrar na Campaign (village-act1).
- Se ainda morrer na carga: próxima etapa é a segunda passada ASTC 8x8.
