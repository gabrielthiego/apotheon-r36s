#!/bin/bash
# Apotheon (Alientrap / FNA) - manual port for R36S dArkOS, built from Gabriel's own Steam Linux depot.
# Pattern follows the proven Fez/TMNT FNA ports on this device: Mono 6.12 aarch64
# squashfs + ARM64 native libs (SDL2/FNA3D/FAudio/Theora) + OpenGL/ES3 on Mali-G31.
# The x86-64 launcher binary and lib64/ from the Steam depot are NOT used.

# B: fechar o EmulationStation durante o jogo (padrao do kit, Olija/Berserk Boy).
# O .sh lancado pelo ES esta no cgroup do ES; parar o ES dentro dele mataria o
# proprio launcher. Relancamento desacoplado via systemd-run; o ExecStopPost=+
# religa o ES mesmo se o jogo cair por OOM. Toque em apotheon/keepes p/ manter o ES.
SELF=$(readlink -f "$0")
if [ -z "${PORT_DETACHED:-}" ] && [ ! -f "$(dirname "$SELF")/apotheon/keepes" ]    && systemctl is-active --quiet emulationstation 2>/dev/null    && command -v systemd-run >/dev/null && sudo -n true 2>/dev/null; then
  exec sudo -n systemd-run --unit="apotheon-port" --collect --wait --quiet     --uid="$(id -un)" --gid="$(id -gn)" -p "ExecStopPost=+/bin/systemctl start emulationstation"     -E PORT_DETACHED=1 -E HOME="$HOME" -E TERM="${TERM:-linux}" -E LANG="${LANG:-C.UTF-8}" /bin/bash "$SELF"
fi
if [ "${PORT_DETACHED:-}" = 1 ] && systemctl is-active --quiet emulationstation 2>/dev/null; then
  sudo -n systemctl stop emulationstation
fi

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "/roms/ports/PortMaster" ]; then
  controlfolder="/roms/ports/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

source $controlfolder/control.txt
source $controlfolder/device_info.txt
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
source $controlfolder/tasksetter
get_controls

GAMEDIR="/$directory/ports/apotheon"
cd "$GAMEDIR/gamedata" || exit 1
> "$GAMEDIR/log.txt"
echo "Apotheon: $CFW_NAME em $DEVICE_NAME, $DISPLAY_WIDTH x $DISPLAY_HEIGHT" | tee "$GAMEDIR/log.txt"

$ESUDO chmod 666 /dev/tty0
printf "\033c" > /dev/tty0
echo "Loading... Please Wait." > /dev/tty0

# Setup mono (aarch64, from PortMaster libs)
monodir="$HOME/mono"
monofile="$controlfolder/libs/mono-6.12.0.122-aarch64.squashfs"
$ESUDO mkdir -p "$monodir"
$ESUDO umount "$monofile" 2>/dev/null || true
$ESUDO mount "$monofile" "$monodir"

mkdir -p "$GAMEDIR/savedata"
# C: sessao de memoria estilo NextOS (sem tocar em zram/swap). Valores
# originais salvos e restaurados no EXIT (e em TERM/HUP/INT).
SYSCTL_SAVED=""
save_sysctls() {
  SYSCTL_SAVED="page-cluster=$(cat /proc/sys/vm/page-cluster 2>/dev/null) swappiness=$(cat /proc/sys/vm/swappiness 2>/dev/null) min_free_kbytes=$(cat /proc/sys/vm/min_free_kbytes 2>/dev/null) vfs_cache_pressure=$(cat /proc/sys/vm/vfs_cache_pressure 2>/dev/null)"
}
restore_sysctls() {
  [ -n "$SYSCTL_SAVED" ] || return 0
  for kv in $SYSCTL_SAVED; do
    k="${kv%%=*}"; v="${kv#*=}"
    echo "$v" | $ESUDO tee "/proc/sys/vm/$k" >/dev/null 2>&1 || true
  done
  SYSCTL_SAVED=""
}
trap 'restore_sysctls' EXIT
trap 'restore_sysctls; exit 143' TERM HUP INT

# Environment - FNA on Mali-G31: OpenGL, force ES3 (no Vulkan on this GPU)
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"
export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-kmsdrm}"
export SDL_AUDIODRIVER="pulse"
export XDG_RUNTIME_DIR="/run/user/1000"
export PULSE_SERVER="unix:/run/user/1000/pulse/native"
export DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus"
# Pulse: no lancamento pelo menu o Pulse nem sempre esta rodando (socket some).
# Sem ele o SDL nao conecta e o jogo fecha. Garante o Pulse antes do jogo.
# Pulse: subida robusta com retries. Causa da falha no menu (10:30): o
# `systemctl --user stop` retorna na hora, mas a parada e assincrona; o daemon
# antigo (e um segundo daemon orfao) ainda segura socket/ALSA quando o
# `pulseaudio --daemonize` tenta subir, e ele falha com rc=1. Por isso: esperar
# ate NENHUM processo pulse restar, e so entao subir um novo.
pulse_up() { pactl info >/dev/null 2>&1; }
# So vale o daemon direto com --exit-idle-time=-1: o do systemd sai sozinho
# apos 20 s sem cliente, e o jogo so conecta o audio depois de carregar as
# texturas. Verifica o dono do socket pelo pidfile.
pulse_good() {
  pulse_up || return 1
  local sp; sp=$(cat /run/user/1000/pulse/pid 2>/dev/null) || return 1
  [ -n "$sp" ] && tr '\0' ' ' < "/proc/$sp/cmdline" 2>/dev/null | grep -q -- '--exit-idle-time=-1'
}
start_pulse() {
  local i j
  for i in 1 2 3; do
    pulse_good && return 0
    echo "pulse-start attempt $i: $(date)" >> "$GAMEDIR/log.txt"
    systemctl --user stop pulseaudio.socket pulseaudio.service 2>>"$GAMEDIR/log.txt"; echo "  stop rc=$?" >> "$GAMEDIR/log.txt"
    pkill -9 pulseaudio 2>/dev/null
    for j in 1 2 3 4 5 6 7 8 9 10; do pgrep -x pulseaudio >/dev/null 2>&1 || break; sleep 1; done
    pkill -9 pulseaudio 2>/dev/null
    rm -f /run/user/1000/pulse/native /run/user/1000/pulse/pid
    sudo -n mkdir -p /run/user/1000/pulse 2>/dev/null || mkdir -p /run/user/1000/pulse; sudo -n chown -R ark:ark /run/user/1000 2>/dev/null; chmod 700 /run/user/1000/pulse 2>/dev/null
    pulseaudio --daemonize --exit-idle-time=-1 --log-target=file:"$GAMEDIR/pulse.log" --log-level=info 2>>"$GAMEDIR/log.txt"; echo "  daemonize rc=$?" >> "$GAMEDIR/log.txt"
    for j in 1 2 3 4 5 6 7 8; do pulse_good && return 0; sleep 1; done
  done
  echo "pulse-start fallback: systemd service" >> "$GAMEDIR/log.txt"
  systemctl --user start pulseaudio.socket pulseaudio.service 2>>"$GAMEDIR/log.txt"
  for j in 1 2 3 4 5 6 7 8 9 10; do pulse_up && return 0; sleep 1; done
  return 1
}
# ES segura o ALSA; espera ele soltar antes de subir o Pulse
for _w in 1 2 3 4 5 6 7 8 9 10; do fuser /dev/snd/pcmC0D0p >/dev/null 2>&1 || break; sleep 1; done
if ! pulse_good; then start_pulse || echo "WARNING: pulse did not come up" >> "$GAMEDIR/log.txt"; fi
# se o Pulse so tem saida nula, carrega o ALSA de verdade
if [ "$(pactl list sinks short 2>/dev/null | grep -vc auto_null)" = "0" ]; then pactl load-module module-alsa-sink device=hw:0 >> "$GAMEDIR/log.txt" 2>&1; sleep 1; fi
{ env | sort; echo ---; ls -l /run/user/1000/pulse/native; pactl info 2>&1 | head -5; } >> "$GAMEDIR/log.txt" 2>&1
export FNA3D_FORCE_DRIVER=OpenGL
export FNA3D_OPENGL_FORCE_ES3=1
export FNA3D_OPENGL_FORCE_VBO_DISCARD=1
export MALLOC_ARENA_MAX=2
export MALLOC_TRIM_THRESHOLD_=131072
export MALLOC_MMAP_THRESHOLD_=131072
export MONO_GC_PARAMS="major=marksweep-conc,nursery-size=32m,soft-heap-limit=512m"
export MONO_IOMAP=all
export MONO_PATH="$GAMEDIR/gamedata"
export LD_LIBRARY_PATH="$GAMEDIR/libs:$monodir/lib:$LD_LIBRARY_PATH"
export PATH="$monodir/bin:$GAMEDIR/libs:$PATH"

$ESUDO chmod 666 /dev/tty1
$ESUDO chmod 666 /dev/uinput
$GPTOKEYB "mono" &
CFG="$HOME/.local/share/Apotheon/Config-7.cfg"
[ -f "$CFG" ] && sed -i 's|<Width>[0-9]*</Width>|<Width>640</Width>|; s|<Height>[0-9]*</Height>|<Height>480</Height>|; s|<VSync>true</VSync>|<VSync>false</VSync>|; s|<Shadows>true</Shadows>|<Shadows>false</Shadows>|; s|<NoBlur>false</NoBlur>|<NoBlur>true</NoBlur>|; s|<NoLighting>false</NoLighting>|<NoLighting>true</NoLighting>|' "$CFG"
# C+D: sessao de memoria + drop_caches antes da carga do nivel.
save_sysctls
echo 0 | $ESUDO tee /proc/sys/vm/page-cluster >/dev/null 2>&1 || true
echo 100 | $ESUDO tee /proc/sys/vm/swappiness >/dev/null 2>&1 || true
echo 16384 | $ESUDO tee /proc/sys/vm/min_free_kbytes >/dev/null 2>&1 || true
echo 50 | $ESUDO tee /proc/sys/vm/vfs_cache_pressure >/dev/null 2>&1 || true
sync; echo 3 | $ESUDO tee /proc/sys/vm/drop_caches >/dev/null 2>&1 || true
# E: oom_score_adj — proteger o mono (-500), sacrificar o audio (800).
# Mono em background para ter o PID (o tee vai por process substitution).
$TASKSET mono --ffast-math -O=all Apotheon.exe > >(tee -a "$GAMEDIR/log.txt") 2>&1 &
MONO_PID=$!
echo -500 | $ESUDO tee "/proc/$MONO_PID/oom_score_adj" >/dev/null 2>&1 || true
for victim in $(pgrep -x pulseaudio 2>/dev/null) $(pgrep -x bluealsa 2>/dev/null); do
  echo 800 | $ESUDO tee "/proc/$victim/oom_score_adj" >/dev/null 2>&1 || true
done
wait "$MONO_PID"
restore_sysctls
$ESUDO kill -9 $(pidof gptokeyb) 2>/dev/null
$ESUDO systemctl restart oga_events &
$ESUDO umount "$monodir"
unset LD_LIBRARY_PATH

printf "\033c" >> /dev/tty1
printf "\033c" > /dev/tty0
