#!/usr/bin/env bash
# Standalone ISO builder: works on any Arch Linux machine or WSL2 Arch container without private /root files.
#   usage: build.sh [/path/to/PurOS-clean]
set -euo pipefail
trap 'printf "\e[38;2;255;100;100m❌ ERROR in %s at line %d: %s\e[0m\n" "${BASH_SOURCE[0]}" "$LINENO" "$BASH_COMMAND" >&2' ERR
SRC=${1:-/var/tmp/puros-src}
WORK=${WORK:-/var/tmp/puros}
OUT_DIR=${OUT_DIR:-$WORK/out}
ISO_NAME=${CUSTOM_ISO_NAME:-puros}
BUILD_PURBOOT=${BUILD_PURBOOT:-1}
BUILD_AUR_WALLS=${BUILD_AUR_WALLS:-1}
CUSTOM_VIDEOS_DIR=${CUSTOM_VIDEOS_DIR:-$SRC/custom_wallpapers}
export GNUPGHOME=${GNUPGHOME:-/var/tmp/puros-gpg}
PROFILE=$WORK/profile
AIR=$PROFILE/airootfs

log() { printf '\e[38;2;127;240;240m🐾 %s\e[0m\n' "$*"; }

log "Checking builder dependencies (archiso, squashfs-tools, mtools, xorriso, base-devel)..."
pacman-key --init >/dev/null 2>&1 || true
pacman-key --populate archlinux >/dev/null 2>&1 || true
pacman -Sy --needed --noconfirm archlinux-keyring >/dev/null 2>&1 || true
pacman -S --needed --noconfirm archiso grub squashfs-tools dosfstools mtools libisoburn git base-devel python gnupg curl sudo gawk sed grep

id -u builder >/dev/null 2>&1 || useradd -m -s /bin/bash builder
printf 'builder ALL=(ALL) NOPASSWD: /usr/bin/pacman\n' > /etc/sudoers.d/99-puros-builder
chmod 440 /etc/sudoers.d/99-puros-builder

# a mirror that stopped syncing quietly bakes weeks-old packages (and missing security fixes) into the ISO:
# drop every mirror more than 3 days behind before building (backup in mirrorlist.puros-bak)
log "Mirror freshness"
now=$(date +%s)
cp /etc/pacman.d/mirrorlist /etc/pacman.d/mirrorlist.puros-bak
while read -r url; do
    base=${url%%\$repo*}
    # an unreachable mirror must not kill the build (set -e + pipefail): it just counts as stale;
    # an HTML error page full of digits is not a timestamp either
    stamp=$(curl -sf -m 15 "${base}lastupdate" | tr -dc 0-9) || stamp=
    [[ ${#stamp} -le 12 ]] || stamp=
    if [[ -z $stamp ]] || (( now - stamp > 3 * 86400 )); then
        log "  dropping stale mirror ${base} (lastupdate ${stamp:-?})"
        grep -vF "Server = $url" /etc/pacman.d/mirrorlist > /tmp/mirrorlist.new || true
        cat /tmp/mirrorlist.new > /etc/pacman.d/mirrorlist
    fi
done < <(sed -n 's/^Server = //p' /etc/pacman.d/mirrorlist)
grep -q '^Server' /etc/pacman.d/mirrorlist || { log "keeping default mirrorlist"; cp /etc/pacman.d/mirrorlist.puros-bak /etc/pacman.d/mirrorlist; }
pacman -Syy --noconfirm >/dev/null

log "Fresh releng profile"
rm -rf "$PROFILE" "$WORK/work"
mkdir -p "$WORK/out"
cp -r /usr/share/archiso/configs/releng "$PROFILE"
# slow links: never give up on a download, fewer parallel streams
sed -i 's/^#\?ParallelDownloads.*/ParallelDownloads = 4/; /^\[options\]/a DisableDownloadTimeout' "$PROFILE/pacman.conf"

log "Overlay PurOS files"
cp -rT "$SRC/profile/airootfs" "$AIR"
mkdir -p "$AIR/usr/lib/puros"
cp -r "$SRC/src/installer" "$AIR/usr/lib/puros/installer"
cp -r "$SRC/src/academy" "$AIR/usr/lib/puros/academy"
cp -r "$SRC/src/drivers" "$AIR/usr/lib/puros/drivers"
cp -r "$SRC/src/wallpapers" "$AIR/usr/lib/puros/wallpapers"
find "$AIR/usr/lib/puros" -name __pycache__ -prune -exec rm -rf {} +
# Windows checkouts may carry CRLF: normalize every text file (don't fail under pipefail when 0 files have \r)
(grep -rIl $'\r' "$AIR" "$PROFILE/packages.x86_64" 2>/dev/null || true) | xargs -r sed -i 's/\r$//'
cp "$SRC/profile/packages.extra" /tmp/puros-packages.extra
sed -i 's/\r$//' /tmp/puros-packages.extra

log "Animated wallpapers and prebuilt packages"
mkdir -p "$AIR/usr/share/backgrounds/puros/animated" "$AIR/usr/share/puros/pkgs"
# Copy existing preview frames so every animated wallpaper card has a valid still frame even without external MP4s
shopt -s nullglob
for th in "$AIR"/usr/share/puros/thumbs/anim-*.png; do
    cp -f "$th" "$AIR/usr/share/backgrounds/puros/animated/$(basename "$th")"
done
for vdir in "$CUSTOM_VIDEOS_DIR" /root/videos/out; do
    if [[ -d $vdir ]]; then
        for vf in "$vdir"/*.mp4 "$vdir"/*.png; do
            cp -f "$vf" "$AIR/usr/share/backgrounds/puros/animated/"
        done
    fi
done

AUR_CACHE=/var/cache/puros-aur-pkgs
mkdir -p "$AUR_CACHE"
if [[ $BUILD_AUR_WALLS == 1 ]]; then
    pacman -S --needed --noconfirm cmake extra-cmake-modules ninja meson wayland-protocols mpv libx11 libxext libxrender qt6-base qt6-declarative qt6-multimedia >/dev/null 2>&1 || true
    for aur_pkg in mpvpaper xwinwrap-git plasma6-wallpapers-smart-video-wallpaper-reborn; do
        if ! compgen -G "$AUR_CACHE/${aur_pkg}-[0-9]*.pkg.tar.zst" >/dev/null; then
            log "  building $aur_pkg from AUR (cached for next runs)..."
            BDIR=/var/tmp/puros-aur-$aur_pkg
            rm -rf "$BDIR"
            if sudo -H -u builder git clone --depth 1 "https://aur.archlinux.org/${aur_pkg}.git" "$BDIR"; then
                (cd "$BDIR" && sudo -H -u builder makepkg -s --noconfirm) && { rm -f "$BDIR"/*-debug-*.pkg.tar.zst; cp -f "$BDIR"/*.pkg.tar.zst "$AUR_CACHE/"; } || log "  WARN: $aur_pkg build skipped"
            fi
            rm -rf "$BDIR"
        fi
    done
fi
if [[ ${BUILD_AUR_ANTIGRAVITY:-1} == 1 ]] && ! compgen -G "$AUR_CACHE/antigravity-[0-9]*.pkg.tar.zst" >/dev/null; then
    log "  building Google Antigravity from AUR (cached for next runs)..."
    BDIR=/var/tmp/puros-aur-antigravity
    rm -rf "$BDIR"
    if sudo -H -u builder git clone --depth 1 "https://aur.archlinux.org/antigravity.git" "$BDIR"; then
        (cd "$BDIR" && sudo -H -u builder makepkg -s --noconfirm) && { rm -f "$BDIR"/*-debug-*.pkg.tar.zst; cp -f "$BDIR"/*.pkg.tar.zst "$AUR_CACHE/"; } || log "  WARN: antigravity pre-cache skipped"
    fi
    rm -rf "$BDIR"
fi
for pf in "$AUR_CACHE"/*.pkg.tar.zst /root/pkgs/*.pkg.tar.zst; do
    if [[ -f $pf ]]; then cp -f "$pf" "$AIR/usr/share/puros/pkgs/"; fi
done
# Pre-bundle Happ VPN Arch package if reachable at ISO build time
if ! compgen -G "$AIR/usr/share/puros/pkgs/Happ*.pkg.tar.zst" >/dev/null; then
    curl -fsSL --max-time 20 -o "$AIR/usr/share/puros/pkgs/Happ.linux.x64.pkg.tar.zst" \
        "https://github.com/Happ-proxy/happ-desktop/releases/latest/download/Happ.linux.x64.pkg.tar.zst" || \
        rm -f "$AIR/usr/share/puros/pkgs/Happ.linux.x64.pkg.tar.zst"
fi
shopt -u nullglob

log "Cursor theme"
mkdir -p "$AIR/usr/share/icons"
rm -rf "$AIR/usr/share/icons/PurOS"
if [[ -f $SRC/tools/make_cursor.py ]]; then
    if [[ ! -f /var/tmp/cursor-out/white/PurOS/index.theme ]]; then
        rm -rf /var/tmp/cursor-out/white
        mkdir -p /var/tmp/cursor-out/white
        python3 "$SRC/tools/make_cursor.py" --build white /var/tmp/cursor-out/white
    fi
    cp -a /var/tmp/cursor-out/white/PurOS "$AIR/usr/share/icons/PurOS"
else
    mkdir -p "$AIR/usr/share/icons/PurOS"
    printf '[Icon Theme]\nName=PurOS\nComment=PurOS Cursor Theme\nInherits=breeze_cursors\n' > "$AIR/usr/share/icons/PurOS/index.theme"
fi

log "Wallpaper link, services"
ln -sf puros-default.png "$AIR/usr/share/backgrounds/puros/current.png"
SD=$AIR/etc/systemd/system
mkdir -p "$SD/multi-user.target.wants"
ln -sf /usr/lib/systemd/system/sddm.service "$SD/display-manager.service"
ln -sf /usr/lib/systemd/system/NetworkManager.service "$SD/multi-user.target.wants/NetworkManager.service"
ln -sf /etc/systemd/system/puros-liveuser.service "$SD/multi-user.target.wants/puros-liveuser.service"
ln -sf /usr/lib/systemd/system/vboxservice.service "$SD/multi-user.target.wants/vboxservice.service"
# Deepin (DDE) does not pull xdg-desktop-autostart.target: start firstrun with its own session target
mkdir -p "$AIR/etc/systemd/user/dde-session-core.target.wants"
ln -sf ../puros-firstrun-dde.service "$AIR/etc/systemd/user/dde-session-core.target.wants/puros-firstrun-dde.service"
# Deepin without a window manager (kwin_x11 crashing) gets a dialog instead of silently broken windows
ln -sf ../puros-dde-wm-guard.service "$AIR/etc/systemd/user/dde-session-core.target.wants/puros-dde-wm-guard.service"
# NetworkManager replaces releng's networkd + iwd
rm -f "$SD/multi-user.target.wants/systemd-networkd.service" "$SD/multi-user.target.wants/iwd.service" \
      "$SD/sockets.target.wants/systemd-networkd.socket" \
      "$SD/network-online.target.wants/systemd-networkd-wait-online.service" \
      "$SD/systemd-networkd-wait-online.service.d" -r 2>/dev/null || true
rm -f "$SD/multi-user.target.wants/systemd-networkd.service"
# security: releng starts sshd for remote installs, but the live user furry/furry has passwordless sudo,
# so anyone on the same network could log in as root. PurOS installs locally: no SSH server in the live system,
# and no LLMNR (name spoofing on public Wi-Fi)
rm -f "$SD/multi-user.target.wants/sshd.service"
rm -f "$AIR/etc/ssh/sshd_config.d/10-archiso.conf"
mkdir -p "$AIR/etc/systemd/resolved.conf.d"
printf '[Resolve]\nLLMNR=no\nMulticastDNS=no\n' > "$AIR/etc/systemd/resolved.conf.d/80-puros-privacy.conf"

log "Identity"
echo puros > "$AIR/etc/hostname"
ln -sf puros-update "$AIR/usr/local/bin/puros-update"
ln -sf puros-drivers "$AIR/usr/local/bin/puros-drivers"
ln -sf puros-installer "$AIR/usr/local/bin/puros-installer"
printf 'LANG=ru_RU.UTF-8\n' > "$AIR/etc/locale.conf"
printf 'KEYMAP=us\nFONT=cyr-sun16\n' > "$AIR/etc/vconsole.conf"
cat > "$AIR/etc/pacman.d/hooks/40-locale-gen.hook" <<'EOF'
[Trigger]
Operation = Install
Type = Package
Target = glibc

[Action]
Description = Generating PurOS locales (en, ru, pl, es)...
When = PostTransaction
Depends = glibc
Depends = sh
Exec = /bin/sh -c "printf 'en_US.UTF-8 UTF-8\nru_RU.UTF-8 UTF-8\npl_PL.UTF-8 UTF-8\nes_ES.UTF-8 UTF-8\n' >> /etc/locale.gen && locale-gen"
EOF
sed -i 's/^HOOKS=(base udev /HOOKS=(base udev plymouth /' "$AIR/etc/mkinitcpio.conf.d/archiso.conf"
grep -q plymouth "$AIR/etc/mkinitcpio.conf.d/archiso.conf" || { echo "plymouth hook not added"; exit 1; }

log "Packages"
sed -i '/^virtualbox-guest-utils-nox$/d' "$PROFILE/packages.x86_64"
grep -v '^#' /tmp/puros-packages.extra | sed '/^$/d' >> "$PROFILE/packages.x86_64"
sort -u -o "$PROFILE/packages.x86_64" "$PROFILE/packages.x86_64"

log "profiledef"
P=$PROFILE/profiledef.sh
sed -i "s/^iso_name=.*/iso_name=\"${ISO_NAME}\"/; s/^iso_publisher=.*/iso_publisher=\"Custom Furry OS\"/;
        s/^iso_application=.*/iso_application=\"PurOS Live\"/; s/^iso_version=.*/iso_version=\"1.0\"/;
        s/^iso_label=.*/iso_label=\"PUROS_10\"/" "$P"
echo 'file_permissions+=(' >> "$P"
for fp in \
  /usr/local/bin/puros-brand \
  /usr/local/bin/puros-firstrun \
  /usr/local/bin/puros-wallpaper \
  /usr/local/bin/puros-dde-wm-guard \
  /usr/local/bin/puros-set-wallpaper \
  /usr/local/bin/puros-wallpapers-app \
  /usr/local/bin/puros-pacman-hint \
  /usr/local/bin/puros-hypr-lua \
  /usr/lib/puros/wallpapers/puros_wallpapers.py \
  /usr/local/bin/puros-liveuser \
  /usr/local/bin/puros-installer \
  /usr/local/bin/puros-labwc-fix \
  /usr/local/bin/puros-academy \
  /usr/local/bin/puros-welcome \
  /usr/local/bin/puros-about \
  /usr/local/bin/puros-tray \
  /usr/lib/puros/academy/puros_about.py \
  /usr/lib/puros/academy/puros_tray.py \
  /usr/lib/puros/academy/puros_pet.py \
  /etc/grub.d/11_puros_safe_graphics \
  /etc/grub.d/45_puros_power \
  /usr/lib/puros/academy/puros_welcome.py \
  /usr/local/bin/puros-drivers \
  /usr/local/bin/happ-vpn \
  /usr/local/bin/agy \
  /usr/local/bin/puros-pet \
  /usr/local/bin/puros-update \
  /usr/local/bin/puros-gpu-soft \
  /usr/local/bin/puros-desktop \
  /usr/local/bin/puros-picom \
  /usr/lib/systemd/user-environment-generators/60-puros-vm-graphics \
  /usr/lib/puros/drivers/puros_hw.py \
  /usr/lib/puros/installer/backend.py \
  /usr/lib/puros/installer/puros_installer.py \
  /usr/lib/puros/academy/puros_academy.py \
  /usr/share/puros/skel/bspwm/.config/bspwm/bspwmrc; do
  if [[ -e "$AIR$fp" ]]; then
    chmod 755 "$AIR$fp" 2>/dev/null || true
    printf '  ["%s"]="0:0:755"\n' "$fp" >> "$P"
  fi
done
echo ')' >> "$P"

log "Boot menus"
for f in $(grep -rl "Arch Linux" "$PROFILE"/efiboot "$PROFILE"/grub "$PROFILE"/syslinux 2>/dev/null || true); do
    sed -i 's/Arch Linux/PurOS/g' "$f"
done
for f in $(grep -rl "archisobasedir=" "$PROFILE"/efiboot "$PROFILE"/grub "$PROFILE"/syslinux 2>/dev/null || true); do
    sed -i '/archisobasedir=/ { /quiet splash/! s/$/ quiet splash/ }' "$f"
done
cp "$SRC/profile/airootfs/usr/share/puros/splash.png" "$PROFILE/syslinux/splash.png" 2>/dev/null || true
python3 "$SRC/tools/live_safe_entries.py" "$PROFILE" || log "WARN: live safe-graphics entries skipped"

# PurBoot instead of systemd-boot for UEFI (bootloader/puros/purboot.efi, or PURBOOT_EFI=/path). It reads the
# same Boot Loader Specification entries; the extra purboot-* keys only give them names and pictures.
# BIOS (syslinux) and Ventoy (grub/loopback.cfg) stay as they are. PURBOOT_TEST=1: the ISO gets its own name.
# PURBOOT_EFI=none: systemd-boot as before.
if [[ $BUILD_PURBOOT == 1 && ! -f $SRC/bootloader/puros/purboot.efi && -f $SRC/bootloader/purboot/Cargo.toml ]]; then
    log "Compiling PurBoot UEFI bootloader (Rust)..."
    pacman -S --needed --noconfirm rustup >/dev/null 2>&1 || true
    sudo -H -u builder rustup default stable >/dev/null 2>&1 || true
    sudo -H -u builder rustup target add x86_64-unknown-uefi >/dev/null 2>&1 || true
    CARGO_TGT=/var/tmp/puros-cargo-target
    mkdir -p "$CARGO_TGT" && chown -R builder: "$CARGO_TGT" "$SRC/bootloader/purboot"
    if (cd "$SRC/bootloader/purboot" && sudo -H -u builder env CARGO_TARGET_DIR="$CARGO_TGT" cargo build --release --target x86_64-unknown-uefi); then
        cp -f "$CARGO_TGT/x86_64-unknown-uefi/release/purboot.efi" "$SRC/bootloader/puros/purboot.efi"
    else
        log "WARN: PurBoot build failed, falling back to systemd-boot / GRUB"
    fi
fi
if [[ $BUILD_PURBOOT == 0 ]]; then PURBOOT_EFI=none; fi
if [[ -z ${PURBOOT_EFI:-} && -f $SRC/bootloader/puros/purboot.efi ]]; then PURBOOT_EFI=$SRC/bootloader/puros/purboot.efi; fi
if [[ ${PURBOOT_EFI:-} == none ]]; then PURBOOT_EFI=""; fi
if [[ -n ${PURBOOT_EFI:-} ]]; then
    log "PurBoot: UEFI menu of the live ISO = $PURBOOT_EFI"
    E=$PROFILE/efiboot/loader/entries
    if [[ -f $E/01-archiso-linux.conf ]]; then
        sed -i -E 's/^title .*/title    PurOS Live/' "$E/01-archiso-linux.conf"
        printf '%s\n' "purboot-kind main" "purboot-subtitle попробовать и установить" \
            "purboot-when обычный запуск" >> "$E/01-archiso-linux.conf"
    fi
    if [[ -f $E/03-archiso-linux-safe.conf ]]; then
        sed -i -E 's/^title .*/title    PurOS Live — безопасная графика/' "$E/03-archiso-linux-safe.conf"
        printf '%s\n' "purboot-kind safe" "purboot-when чёрный экран? запуск без драйвера видеокарты (nomodeset)" \
            >> "$E/03-archiso-linux-safe.conf"
    fi
    if [[ -f $E/02-archiso-speech-linux.conf ]]; then
        sed -i -E 's/^title .*/title    PurOS Live с озвучкой/' "$E/02-archiso-speech-linux.conf"
        printf '%s\n' "purboot-kind kernel" "purboot-when озвучка экрана для незрячих" >> "$E/02-archiso-speech-linux.conf"
    fi
    if [[ -d $PROFILE/efiboot/loader ]]; then
        printf '%s\n' "# PurBoot on the live medium" "timeout 10" "default 01-archiso-linux" "lang ru" "theme comic" \
            "tz-offset 0" > "$PROFILE/efiboot/loader/purboot.conf"
    fi
    if [[ ${PURBOOT_TEST:-} == 1 ]]; then sed -i 's/^iso_version=.*/iso_version="1.0-purboot-test"/' "$PROFILE/profiledef.sh"; fi
    MKARCHISO=$WORK/mkarchiso-purboot
    sed -e '/"${isofs_dir}\/EFI\/BOOT\/BOOT${target_arch}.EFI"$/a\    if [[ "${target_arch,,}" == x64 ]]; then install -m 0644 -- "'"$PURBOOT_EFI"'" "${isofs_dir}/EFI/BOOT/BOOT${target_arch}.EFI"; fi' \
        -e '/install -m 0644 -- "${profile}\/efiboot\/loader\/loader.conf" "${work_dir}\/loader"$/a\    if [[ -e "${profile}/efiboot/loader/purboot.conf" ]]; then install -m 0644 -- "${profile}/efiboot/loader/purboot.conf" "${work_dir}/loader"; fi' \
        /usr/bin/mkarchiso > "$MKARCHISO"
    if [[ $(grep -c 'purboot' "$MKARCHISO" || true) -eq 2 ]]; then
        chmod +x "$MKARCHISO"
    else
        log "WARN: upstream mkarchiso differs, falling back to stock mkarchiso for live UEFI menu"
        MKARCHISO=mkarchiso
    fi
else
    MKARCHISO=mkarchiso
fi

log "List of PurOS files the installer copies to the new system"
(
  cd "$AIR"
  for p in usr/lib/puros/academy usr/lib/puros/drivers usr/local/bin/puros-drivers usr/local/bin/happ-vpn usr/local/bin/agy usr/local/bin/puros-pet usr/local/bin/puros-update usr/local/bin/puros-brand usr/local/bin/puros-firstrun usr/local/bin/puros-wallpaper usr/local/bin/puros-set-wallpaper usr/local/bin/puros-wallpapers-app usr/local/bin/puros-pacman-hint usr/lib/puros/wallpapers usr/local/bin/puros-academy usr/local/bin/puros-welcome usr/local/bin/puros-labwc-fix \
           usr/local/bin/puros-about usr/local/bin/puros-tray usr/share/applications/puros-about.desktop usr/share/applications/puros-pet.desktop usr/share/applications/puros-antigravity.desktop etc/xdg/autostart/puros-tray.desktop etc/xdg/autostart/puros-pet.desktop \
           usr/share/puros usr/share/backgrounds/puros usr/share/plymouth/themes/puros usr/share/grub/themes/puros \
           usr/share/sddm/themes/puros usr/share/color-schemes/PurOS.colors usr/share/konsole/PurOS.profile \
           usr/share/konsole/PurOS.colorscheme usr/share/fonts/puros usr/share/pixmaps/puros.png \
           usr/share/applications/puros-academy.desktop usr/share/applications/puros-welcome.desktop usr/share/applications/puros-wallpapers.desktop \
           usr/share/plasma/shells/org.kde.plasma.desktop/contents/updates/puros-defaults.js \
           etc/xdg/autostart/puros-firstrun.desktop etc/xdg/autostart/puros-polkit-agent.desktop etc/grub.d/11_puros_safe_graphics etc/grub.d/45_puros_power etc/xdg/fastfetch etc/xdg/konsolerc etc/xdg/ksplashrc etc/xdg/kcminputrc \
           usr/share/icons/PurOS usr/share/sounds/puros etc/profile.d/puros-cursor.sh etc/profile.d/puros-terminal.sh etc/profile.d/puros-vm-graphics.sh etc/profile.d/puros-desktop.sh usr/local/bin/puros-desktop usr/lib/systemd/user-environment-generators/60-puros-vm-graphics usr/local/bin/puros-gpu-soft usr/local/bin/puros-picom etc/skel/.icons usr/share/plasma/look-and-feel/org.puros.desktop etc/puros/bashrc \
           etc/pacman.d/hooks/60-puros-branding.hook etc/pacman.d/hooks/61-puros-hyprland-lua.hook usr/local/bin/puros-hypr-lua etc/librewolf/librewolf.overrides.cfg etc/skel/.librewolf etc/skel/.config usr/share/wallpapers/PurOS* usr/share/plasma/avatars/puros-* usr/share/pixmaps/faces/puros-* \
           etc/dconf/db/gdm.d/01-puros etc/dconf/profile/gdm \
           etc/systemd/user/puros-firstrun-dde.service etc/systemd/user/dde-session-core.target.wants \
           etc/systemd/user/puros-dde-wm-guard.service etc/systemd/user/dde-session@x11.service.d usr/local/bin/puros-dde-wm-guard; do
      if [[ -e $p ]]; then echo "/$p"; fi
  done
  for i in usr/share/icons/hicolor/*/apps/puros*; do echo "/$i"; done
) > "$AIR/usr/share/puros/files.list"
wc -l "$AIR/usr/share/puros/files.list"

log "Building local package repository"
REPO_TMP=$WORK/puros-repo-out
bash "$SRC/tools/build_repo.sh" "$AIR" "$REPO_TMP"
if [[ ${REPO_ONLY:-} == 1 ]]; then log "REPO_ONLY: repository built, no ISO"; exit 0; fi
mkdir -p "$AIR/usr/share/puros/repo"
for f in "$REPO_TMP"/*; do
    n=$(basename "$f"); n=${n%.sig}
    if [[ ! -e /root/repo-extra/$n ]]; then cp "$f" "$AIR/usr/share/puros/repo/"; fi
done
# the videos now ship in puros-wallpapers: the live session itself only needs their still frames
rm -f "$AIR"/usr/share/backgrounds/puros/animated/*.mp4

log "mkarchiso (building bootable ISO, this takes 10-25 minutes)"
mkdir -p "$OUT_DIR"
rm -f "$WORK"/out/*.iso "$WORK"/out/*.iso.sig "$WORK"/out/*.iso.sha256
"$MKARCHISO" -v -r -w "$WORK/work" -o "$WORK/out" "$PROFILE"

log "Checksum and local signature"
KEY=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="fpr"{print $10; exit}')
cd "$WORK/out"
for iso in *.iso; do
    sha256sum "$iso" > "$iso.sha256"
    if [[ -n $KEY ]]; then
        gpg --batch --yes --detach-sign -u "$KEY" "$iso"
        gpg --verify "$iso.sig" "$iso"
    fi
    if [[ "$OUT_DIR" != "$WORK/out" ]]; then
        cp -f "$iso" "$iso.sha256" "$OUT_DIR/"
        if [[ -f "$iso.sig" ]]; then cp -f "$iso.sig" "$OUT_DIR/"; fi
    fi
done
rm -f /etc/sudoers.d/99-puros-builder
ls -lh "$OUT_DIR"
log "Done! ISO saved to: $OUT_DIR"
