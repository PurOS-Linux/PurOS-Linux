# shellcheck shell=sh
# PurOS: $TERMINAL = the terminal of the running desktop. App launchers open console programs (htop, nano, …,
# Terminal=true in their .desktop file) through it: fuzzel runs "$TERMINAL -e" by default and fails when it is
# unset (htop didn't open on Niri), rofi-sensible-terminal tries it first. Login shells and SDDM sessions read this.
if [ -z "${TERMINAL:-}" ]; then
    case "$(printf '%s' "${XDG_CURRENT_DESKTOP:-}${XDG_SESSION_DESKTOP:-}" | tr '[:upper:]' '[:lower:]')" in
        *kde*|*plasma*) _puros_terms="konsole" ;;
        *gnome*)        _puros_terms="kgx gnome-terminal" ;;
        *hyprland*)     _puros_terms="kitty" ;;
        *sway*)         _puros_terms="foot" ;;
        *xfce*)         _puros_terms="xfce4-terminal" ;;
        *mate*)         _puros_terms="mate-terminal" ;;
        *lxqt*)         _puros_terms="qterminal" ;;
        *cosmic*)       _puros_terms="cosmic-term" ;;
        *deepin*)       _puros_terms="deepin-terminal" ;;
        *)              _puros_terms="" ;;
    esac
    for _t in $_puros_terms alacritty kitty foot konsole kgx gnome-terminal xfce4-terminal qterminal xterm; do
        if command -v "$_t" >/dev/null 2>&1; then
            export TERMINAL="$_t"
            break
        fi
    done
    unset _t _puros_terms
fi
