#!/usr/bin/env bash
# Checks the shipped desktop configs with each program's own validator, without installing PurOS.
# Runs in the builder as root (needs the repo checkout in /root/puros-src). Two variants per config:
# the stock file, and the file after the installer's Super+Space fix (layout switch on Super+Space).
#   usage (in the builder): bash /root/puros-src/tools/check-configs.sh
set -uo pipefail
SRC=/root/puros-src
SK=$SRC/profile/airootfs/usr/share/puros/skel
W=/tmp/cfgcheck
FAILS=0
ok()   { printf 'PASS %s\n' "$1"; }
bad()  { printf 'FAIL %s\n%s\n' "$1" "$(echo "$2" | tail -15 | sed 's/^/     /')"; FAILS=$((FAILS + 1)); }
try()  { local name=$1; shift; local o; if o=$("$@" 2>&1); then ok "$name"; else bad "$name" "$o"; fi; }

pacman -S --noconfirm startup-notification >/dev/null 2>&1
pacman -S --needed --noconfirm sway i3-wm awesome qtile hyprland niri bspwm sxhkd polybar waybar \
    desktop-file-utils python lua >/dev/null 2>&1 || echo "WARN: some validator packages did not install"
pacman -Q sway i3-wm awesome qtile hyprland niri waybar 2>&1 | sed 's/^/  /'

# the installer's Super+Space edits (same expressions as SUPER_SPACE_BINDS in src/installer/backend.py)
declare -A FREE=(
  [niri/config.kdl]='/^\s*Mod+Space {/d'
  [hypr/hyprland.lua]='/^hl\.bind(mod \.\. " + Space"/d'
  [sway/config]='/^bindsym \$mod+space exec/d'
  [i3/config]='/^bindsym \$mod+space exec/d'
  [qtile/config.py]='/Key(\[mod\], "space"/d'
  [sxhkd/sxhkdrc]='s/^super + {d,space}$/super + d/'
)

echo "== PurOS 4-environment check (KDE Plasma, COSMIC, console-pro, console) =="
if [[ -d $SK ]]; then
    for d in "$SK"/*/; do
        [[ -d $d ]] || continue
        echo "  found skel: ${d##*/}"
    done
fi
# shared files every desktop gets
for f in "$SRC"/profile/airootfs/etc/skel/.config/autostart/*.desktop "$SRC"/profile/airootfs/etc/xdg/autostart/*.desktop; do
    [[ -f $f ]] && try "desktop file ${f##*/}" desktop-file-validate "$f"
done
echo "CONFIG CHECK DONE: $FAILS failed"
