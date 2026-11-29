# PurBoot

The PurOS boot menu. On UEFI PCs it is PurBoot itself (`/usr/lib/purboot/purboot.efi`). On PCs without UEFI
(BIOS) it is Limine in PurOS colours, with the same entries.

## What is in the menu

The menu is written by `purboot-update` from what is installed:

- **PurOS**: the main kernel (`linux-puros` if installed);
- **Safe graphics**: the same kernel with `nomodeset`;
- **Other kernel**: every other kernel in `/boot`;
- **System snapshots**: the 12 newest snapper snapshots that carry their own kernel. They boot read-only, and
  changes are gone after a reboot;
- **Windows** and **UEFI settings**: found by PurBoot itself.

The pacman hook (`95-purboot.hook`) and the snapper plugin rerun it after kernel updates and snapshots.

## Commands

| Command | What it does |
|---|---|
| `sudo purboot-update` | rewrite the menu (after changing `/etc/kernel/cmdline`, for example) |
| `sudo purboot-install` | put PurBoot on the EFI partition again and make it the first boot entry |
| `sudo purboot-install --bios /dev/sdX --esp /boot/efi` | BIOS: install Limine with the PurOS menu |
| `purboot-theme`, `sudo purboot-theme neon` | show or change the menu's colour theme (in the menu: T) |

## Files

| Path | What it holds |
|---|---|
| `/etc/kernel/cmdline` | kernel parameters; the root subvolume is added from fstab |
| `/etc/kernel/tries` | boot tries for a new kernel (default 3). After that many failed starts PurBoot boots the spare kernel; `systemd-bless-boot` confirms a good boot |
| `<ESP>/loader/purboot.conf` | `timeout`, `default`, `theme`, `resolution` and `season` are yours; `lang` and `tz-offset` follow the system. `season auto` (the default) shows snow, a garland and a New Year greeting from 15 December to 15 January; `season off` turns it off, `season on` keeps it all year |
| `<ESP>/loader/entries/*.conf` | Boot Loader Specification entries, with extra `purboot-*` keys for names and pictures |
| `<boot>/limine/limine.conf` | BIOS only: the Limine menu, rewritten by `purboot-update` |

Kernels on Btrfs are read straight from the PurOS partition through the efifs Btrfs driver
(`EFI/PurOS/drivers/btrfs_x64.efi`, GPL-3.0, https://github.com/pbatard/efifs). Otherwise they are copied to the
FAT partition.

## If PurBoot doesn't start

GRUB stays installed as the way back on UEFI PCs. Pick «PurOS» in the board's boot menu (F11, F12 or F8), boot,
then run `sudo purboot-install`.

PurBoot speaks the systemd Boot Loader Interface, so `bootctl status` and
`systemctl reboot --boot-loader-entry=` work.
