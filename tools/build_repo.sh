#!/usr/bin/env bash
# Builds the signed [puros] pacman repository from the staged airootfs (called by build.sh).
#   usage: build_repo.sh <airootfs> <out-dir>
# Packages: puros-keyring, puros-mirrorlist, puros-branding, puros-wallpapers, puros-academy,
# puros-drivers, plus the prebuilt AUR packages PurOS ships (usr/share/puros/pkgs) and the online-only
# extras in /root/repo-extra.
# The repository is put on the ISO (usr/share/puros/repo, the installer installs from it) and into
# <out-dir> for the GitHub release (tools/publish_repo.sh).
set -euo pipefail
trap 'printf "\e[38;2;255;100;100m❌ ERROR in %s at line %d: %s\e[0m\n" "${BASH_SOURCE[0]}" "$LINENO" "$BASH_COMMAND" >&2' ERR
AIR=$1
OUT=$2
export GNUPGHOME=${GNUPGHOME:-/var/tmp/puros-gpg}
mkdir -p -m 700 "$GNUPGHOME"
if ! gpg --list-secret-keys --with-colons 2>/dev/null | grep -q '^sec:'; then
    gpg --batch --passphrase '' --quick-generate-key "Local OS Builder <builder@localhost>" ed25519 cert,sign never
fi
KEY=$(gpg --list-secret-keys --with-colons | awk -F: '$1=="fpr"{print $10; exit}')
VER=1.0.r$(date -u +%Y%m%d%H%M)
B=/var/tmp/puros/pkgbuild
# Disconnected from Vitlikxbox's personal repository; replace with your community org mirror if needed:
REPO_URL=''
id -u builder >/dev/null 2>&1 || useradd -m -s /bin/bash builder
rm -rf "$B" "$OUT"
mkdir -p "$B" "$OUT"

# ---------------------------------------------------------------- what goes where
# every path the installer used to copy (build.sh writes usr/share/puros/files.list)
mapfile -t ALL < <(sed 's|^/||' "$AIR/usr/share/puros/files.list")
DRIVERS=(usr/lib/puros/drivers usr/local/bin/puros-drivers)
# names of the Pack (Boosty supporters) for «About PurOS»: tiny, so it can be rebuilt on its own
STAYA=(usr/share/puros-staya)
ACADEMY=(usr/lib/puros/academy
         usr/local/bin/puros-welcome usr/share/applications/puros-welcome.desktop
         usr/local/bin/puros-about usr/local/bin/puros-tray usr/local/bin/puros-pet
         usr/share/applications/puros-about.desktop usr/share/applications/puros-pet.desktop
         etc/xdg/autostart/puros-tray.desktop etc/xdg/autostart/puros-pet.desktop)
# the «PurOS Wallpapers» picker ships with the wallpapers it shows
WALLS=(usr/share/backgrounds/puros usr/lib/puros/wallpapers usr/local/bin/puros-set-wallpaper usr/local/bin/puros-wallpapers-app
       usr/share/applications/puros-wallpapers.desktop)
BRANDING=()
for p in "${ALL[@]}"; do
    case "$p" in
        usr/lib/puros/drivers*|usr/local/bin/puros-drivers|usr/lib/puros/academy*|\
        usr/local/bin/puros-welcome|usr/share/applications/puros-welcome.desktop|usr/share/backgrounds/puros*|\
        usr/local/bin/puros-about|usr/local/bin/puros-tray|usr/local/bin/puros-pet|usr/share/applications/puros-about.desktop|usr/share/applications/puros-pet.desktop|etc/xdg/autostart/puros-tray.desktop|etc/xdg/autostart/puros-pet.desktop|usr/share/puros-staya*|\
        usr/lib/puros/wallpapers*|usr/local/bin/puros-set-wallpaper|usr/local/bin/puros-wallpapers-app|usr/share/applications/puros-wallpapers.desktop) ;;
        usr/share/wallpapers/PurOS*) WALLS+=("$p") ;;
        *) BRANDING+=("$p") ;;
    esac
done

# ---------------------------------------------------------------- keyring + mirrorlist files
KR=$B/keyring-files
mkdir -p "$KR"
gpg --export "$KEY" > "$KR/puros.gpg"
echo "$KEY:4:" > "$KR/puros-trusted"
: > "$KR/puros-revoked"
echo "Server = $REPO_URL" > "$B/mirrorlist.txt"

# ---------------------------------------------------------------- PKGBUILDs
# copy <paths...> from the airootfs into $pkgdir, keeping directories, links and modes
mkpkg() {  # name desc depends... -- paths...
    local name=$1 desc=$2; shift 2
    local deps=() paths=()
    while [[ $# -gt 0 && $1 != -- ]]; do deps+=("'$1'"); shift; done
    if [[ ${1:-} == -- ]]; then shift; fi
    paths=("$@")
    local d=$B/$name
    mkdir -p "$d"
    printf '%s\n' "${paths[@]}" > "$d/paths"
    cat > "$d/PKGBUILD" <<EOF
pkgname=$name
pkgver=$VER
pkgrel=1
pkgdesc="$desc"
arch=(any)
url="https://archlinux.org"
license=(GPL-3.0-or-later)
depends=(${deps[*]})
options=(!strip !debug)
package() {
    while read -r p; do
        [[ -z \$p || ! -e "$AIR/\$p" ]] && continue
        mkdir -p "\$pkgdir/\$(dirname "\$p")"
        cp -a "$AIR/\$p" "\$pkgdir/\$p"
    done < "$d/paths"
    # executables (Windows checkouts lose the x bit)
    find "\$pkgdir" -path '*/usr/local/bin/*' -type f -exec chmod 755 {} +
    find "\$pkgdir" -name '*.py' -type f -exec sh -c 'head -c2 "\$1" | grep -q "#!" && chmod 755 "\$1"' _ {} \;
    find "\$pkgdir" -name __pycache__ -prune -exec rm -rf {} +
    rm -f "\$pkgdir/usr/share/backgrounds/puros/current.png"   # the installer points it at the chosen wallpaper
    rm -rf "\$pkgdir/usr/share/puros/pkgs" "\$pkgdir/usr/share/puros/repo" "\$pkgdir/usr/share/puros/files.list"
}
EOF
}

# keyring (its own PKGBUILD: files come from $KR, populated after install)
mkdir -p "$B/puros-keyring"
cat > "$B/puros-keyring/puros-keyring.install" <<'EOF'
post_install() {
    if usr/bin/pacman-key -l >/dev/null 2>&1; then
        usr/bin/pacman-key --populate puros
    fi
}
post_upgrade() { post_install; }
EOF
cat > "$B/puros-keyring/PKGBUILD" <<EOF
pkgname=puros-keyring
pkgver=$VER
pkgrel=1
pkgdesc="PurOS package signing key"
arch=(any)
url="https://archlinux.org"
license=(GPL-3.0-or-later)
install=puros-keyring.install
package() {
    install -Dm644 "$KR/puros.gpg" "\$pkgdir/usr/share/pacman/keyrings/puros.gpg"
    install -Dm644 "$KR/puros-trusted" "\$pkgdir/usr/share/pacman/keyrings/puros-trusted"
    install -Dm644 "$KR/puros-revoked" "\$pkgdir/usr/share/pacman/keyrings/puros-revoked"
}
EOF
mkdir -p "$B/puros-mirrorlist"
cat > "$B/puros-mirrorlist/PKGBUILD" <<EOF
pkgname=puros-mirrorlist
pkgver=$VER
pkgrel=1
pkgdesc="Where pacman downloads PurOS packages from"
arch=(any)
url="https://archlinux.org"
license=(GPL-3.0-or-later)
backup=(etc/pacman.d/puros-mirrorlist)
package() {
    install -Dm644 "$B/mirrorlist.txt" "\$pkgdir/etc/pacman.d/puros-mirrorlist"
}
EOF
mkpkg puros-drivers "PurOS: detect and install graphics drivers (puros-drivers)" python pciutils -- "${DRIVERS[@]}"
mkpkg puros-academy "PurOS desktop suite: welcome tour, about window, tray & achievements" python pyside6 -- "${ACADEMY[@]}"
mkpkg puros-wallpapers "PurOS wallpapers, static and animated, and the PurOS Wallpapers picker" python pyside6 polkit -- "${WALLS[@]}"
# noto-fonts-cjk: existing installs get Japanese/Chinese/Korean fonts with the next update (tester report 22.11)
mkpkg puros-branding "PurOS look: themes, boot splash, login screen, fonts, settings" bash noto-fonts-cjk -- "${BRANDING[@]}"

# ---------------------------------------------------------------- build, sign, index
chown -R builder: "$B"
for d in "$B"/puros-*/; do
    [[ -f $d/PKGBUILD ]] || continue
    (cd "$d" && sudo -H -u builder makepkg -f --nodeps --noconfirm >/dev/null)
    cp "$d"/*.pkg.tar.zst "$OUT/"
done
# PurBoot (bootloader/puros: PKGBUILD + the prebuilt purboot.efi, Rust's UEFI target isn't in Arch)
FB_SRC=$(dirname "$0")/../bootloader/puros
if [[ -f $FB_SRC/PKGBUILD && -f $FB_SRC/purboot.efi ]]; then
    rm -rf "$B/purboot" && cp -r "$FB_SRC" "$B/purboot" && sed -i 's/\r$//' "$B/purboot"/purboot-* "$B/purboot"/*.hook "$B/purboot"/PKGBUILD
    chown -R builder: "$B/purboot"
    (cd "$B/purboot" && sudo -H -u builder makepkg -f --nodeps --noconfirm >/dev/null)
    cp "$B"/purboot/purboot-*.pkg.tar.zst "$OUT/"
else
    echo "build_repo: no bootloader/puros (PurBoot): the ISO installs GRUB only" >&2
fi
cp "$AIR"/usr/share/puros/pkgs/*.pkg.tar.zst "$OUT/" 2>/dev/null || true
# big prebuilt extras (legacy NVIDIA driver): online repository only, build.sh keeps them off the ISO
cp /root/repo-extra/*.pkg.tar.zst "$OUT/" 2>/dev/null || true
cd "$OUT"
for f in *.pkg.tar.zst; do
    gpg --batch --yes --detach-sign --no-armor -u "$KEY" "$f"
done
repo-add -q --sign --key "$KEY" puros.db.tar.zst *.pkg.tar.zst
# GitHub release assets can't be symlinks: real copies under the names pacman asks for
for n in puros.db puros.files; do
    for ext in "" .sig; do
        if [[ -L $n$ext ]]; then cp --remove-destination "$(readlink -f "$n$ext")" "$n$ext"; fi
    done
done
ls -la "$OUT"
