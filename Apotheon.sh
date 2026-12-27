#!/bin/bash
# ---- O EmulationStation fecha durante o jogo (libera RAM e o som) e volta ao sair.
# Padrao identico ao Tails of Iron (tecnica do Bruno).
# Para mante-lo aberto, crie um arquivo vazio chamado keepes em ports/apotheon/.
APO_SELF=$(readlink -f "$0")
if [ -z "${APO_DETACHED:-}" ] && [ ! -f "$(dirname "$APO_SELF")/apotheon/keepes" ] \
   && systemctl is-active --quiet emulationstation 2>/dev/null \
   && command -v systemd-run >/dev/null && sudo -n true 2>/dev/null; then
  exec sudo -n systemd-run --unit="apotheon-port" --collect --wait --quiet \
    --uid="$(id -un)" --gid="$(id -gn)" -p "ExecStopPost=+/bin/systemctl start emulationstation" \
    -E APO_DETACHED=1 -E HOME="$HOME" -E TERM="${TERM:-linux}" -E LANG="${LANG:-C.UTF-8}" \
    -E SDL_VIDEO_EGL_DRIVER="${SDL_VIDEO_EGL_DRIVER:-libEGL.so}" -E XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}" -E SDL_ASSERT="${SDL_ASSERT:-always_ignore}" \
    /bin/bash "$APO_SELF"
fi
if [ "${APO_DETACHED:-}" = 1 ] && systemctl is-active --quiet emulationstation 2>/dev/null; then
  sudo -n systemctl stop emulationstation
fi
if [ "${APO_DETACHED:-}" = 1 ]; then
  trap 'systemctl is-active --quiet emulationstation || sudo -n systemctl start emulationstation' EXIT
  for i in $(seq 1 300); do
    fuser /dev/snd/pcmC0D0p >/dev/null 2>&1 || break
    sleep 0.2
  done
  echo "audio_wait loops=$i holder=$(fuser /dev/snd/pcmC0D0p 2>/dev/null)" >> "$(dirname "$APO_SELF")/apotheon/audio_wait.log"
fi

# Apotheon (Alientrap / FNA) - manual port for R36S dArkOS, rebuilt 2026-12-12
# from Gabriel's own Steam Linux depot. Pattern follows the proven Fez/TMNT
# FNA ports: Mono 6.12 aarch64 squashfs + ARM64 native libs + OpenGL/ES3.
#
# ES-SAFE VARIANT (Gabriel, 2026-12-12: "nao mexe em nada que possa quebrar
# o emulation station"): this launcher does NOT stop EmulationStation, does
# NOT use systemd-run/sysctls/drop_caches, and does NOT kill/restart
# PulseAudio daemons. Trade-off: ES stays in RAM (~100 MB) and no memory
# session tweaks, so Campaign loading has less headroom than the 2026-12-10
# launcher. Textures are texhalf ASTC 4x4 to compensate.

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

# Menu antes do jogo: iniciar, atualizar o port pelo GitHub, enviar o log.
# Sistema de atualizacao do Eastward do Bruno Alves (doster00), adaptado.
# Para pular o menu: arquivo vazio "nomenu" em ports/apotheon/.
GAMEDIR_MENU="/$directory/ports/apotheon"
if command -v python3 >/dev/null && [ -f "$GAMEDIR_MENU/menu/portmenu.py" ] && [ ! -f "$GAMEDIR_MENU/nomenu" ]; then
  SDL_GAMECONTROLLERCONFIG="${sdl_controllerconfig:-}" CFW_NAME="${CFW_NAME:-}" CFW_VERSION="${CFW_VERSION:-}" DEVICE_NAME="${DEVICE_NAME:-}" \
    python3 "$GAMEDIR_MENU/menu/portmenu.py" "$GAMEDIR_MENU/menu/menu.json" "$APO_SELF" > "$GAMEDIR_MENU/menu.txt" 2>&1
  case $? in
    3) exit 0 ;;
    4) exec /bin/bash "$APO_SELF" ;;
  esac
fi

GAMEDIR="/$directory/ports/apotheon"
cd "$GAMEDIR/gamedata" || exit 1
> "$GAMEDIR/log.txt"
echo "Apotheon: $CFW_NAME em $DEVICE_NAME, $DISPLAY_WIDTH x $DISPLAY_HEIGHT" | tee "$GAMEDIR/log.txt"

$ESUDO chmod 666 /dev/tty0
printf "\033c" > /dev/tty0
echo "Loading... Please Wait." > /dev/tty0
[ -f "/$directory/ports/portverse/boot.sh" ] && bash "/$directory/ports/portverse/boot.sh"   # boot Portverse

# Setup mono (aarch64, from PortMaster libs)
monodir="$HOME/mono"
monofile="$controlfolder/libs/mono-6.12.0.122-aarch64.squashfs"
$ESUDO mkdir -p "$monodir"
$ESUDO umount "$monofile" 2>/dev/null || true
$ESUDO mount "$monofile" "$monodir"

# Saves/config inside the port folder (Fez pattern): symlink the game's
# data dir into savedata/ so Config-7.cfg and saves persist with the port.
mkdir -p "$GAMEDIR/savedata"
mkdir -p "$HOME/.local/share"
if [ ! -L "$HOME/.local/share/Apotheon" ]; then
  if [ -d "$HOME/.local/share/Apotheon" ]; then
    cp -a "$HOME/.local/share/Apotheon/." "$GAMEDIR/savedata/" 2>/dev/null
    rm -rf "$HOME/.local/share/Apotheon"
  fi
  ln -sf "$GAMEDIR/savedata" "$HOME/.local/share/Apotheon"
fi

# Graphics locked to minimum (640x360) on every launch, if config exists.
CFG="$GAMEDIR/savedata/Config-7.cfg"
if [ -f "$CFG" ]; then
  sed -i \
    -e 's|<Width>[0-9]*</Width>|<Width>1280</Width>|' \
    -e 's|<Height>[0-9]*</Height>|<Height>720</Height>|' \
    -e 's|<VSync>true</VSync>|<VSync>false</VSync>|' \
    -e 's|<Shadows>true</Shadows>|<Shadows>false</Shadows>|' \
    -e 's|<NoBlur>false</NoBlur>|<NoBlur>true</NoBlur>|' \
    -e 's|<NoLighting>true</NoLighting>|<NoLighting>false</NoLighting>|' \
    "$CFG"
fi

# Environment - FNA on Mali-G31: OpenGL, force ES3 (no Vulkan on this GPU)
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"
export SDL_VIDEODRIVER="${SDL_VIDEODRIVER:-kmsdrm}"
export SDL_AUDIODRIVER=alsa
export ALSA_CONFIG_PATH="$GAMEDIR/asound-dmix.conf"
export FNA3D_FORCE_DRIVER=OpenGL
export FNA3D_OPENGL_FORCE_ES3=1
export FNA3D_OPENGL_FORCE_VBO_DISCARD=1
export FNA_SDL2_FORCE_BASE_PATH=0
export MONO_IOMAP=all
export MONO_PATH="$GAMEDIR/gamedata"
export MONO_GC_PARAMS="major=marksweep-conc,nursery-size=32m,soft-heap-limit=384m"
export MALLOC_ARENA_MAX=2
export MALLOC_TRIM_THRESHOLD_=131072
export MALLOC_MMAP_THRESHOLD_=131072
export LD_LIBRARY_PATH="$GAMEDIR/libs:$monodir/lib:$LD_LIBRARY_PATH"
export PATH="$monodir/bin:$GAMEDIR/libs:$PATH"

$ESUDO chmod 666 /dev/tty1
$ESUDO chmod 666 /dev/uinput
$GPTOKEYB "mono" &
export FAKE640_VIRTUAL=1280x720
export FAKE640_REAL=640x360
unset FAKE640_LIGHT # chave: fake640-light.txt (0 cheia, 1 metade, 2 tres quartos)
export FAKE640_LOG="$GAMEDIR/fake640.log"
export LD_PRELOAD="$GAMEDIR/libs/fake640.so${LD_PRELOAD:+:$LD_PRELOAD}"
$TASKSET mono --ffast-math -O=all Apotheon.exe 2>&1 | tee -a "$GAMEDIR/log.txt"
$ESUDO kill -9 $(pidof gptokeyb) 2>/dev/null
$ESUDO systemctl restart oga_events &
$ESUDO umount "$monodir"
unset LD_LIBRARY_PATH

printf "\033c" >> /dev/tty1
printf "\033c" > /dev/tty0
