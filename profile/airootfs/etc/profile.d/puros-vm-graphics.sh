# shellcheck shell=sh
# PurOS: software rendering in VMs without usable 3D, for Wayland tilers (see
# /usr/lib/systemd/user-environment-generators/60-puros-vm-graphics, which decides)
if [ -e /etc/puros/vm-software-gl ]; then
    for kv in $(/usr/lib/systemd/user-environment-generators/60-puros-vm-graphics); do
        # shellcheck disable=SC2163  # kv is KEY=VALUE, exported as is
        export "$kv"
    done
    unset kv
fi
