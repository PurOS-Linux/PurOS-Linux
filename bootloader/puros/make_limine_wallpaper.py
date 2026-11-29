"""Wallpaper for the BIOS boot menu (Limine): PurOS monochrome comic look, 1024x768."""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name("limine-puros.png")
SRC = ROOT / "profile/airootfs/usr/share/grub/themes/puros/background.png"
if SRC.exists():
    Image.open(SRC).resize((1024, 768), Image.LANCZOS).save(OUT)
    print("saved", OUT)
