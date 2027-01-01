"""Builds the art of the 155mm sleeping-gas shell out of Combat Extended's own shell.

Not part of the build: the finished PNGs are committed inside the gated feature
folder, so gen_patch.py does not touch them and the game reads them from there.
Run this script by hand (Pillow needed) when the art should be redone:

    ..\\.venv\\Scripts\\python.exe import_sleep_shell_art.py

Combat Extended has no separate look for a gas round, so the olive-green 155mm HE
shell is recoloured: the olive hull turns teal while the yellow markings and the
orange driving band stay untouched, which keeps the round readable as a 155mm shell
and still tells it apart from HE (olive), Smoke (grey) and Incendiary (red-orange).
Ammo stacks get the same three _a/_b/_c frames a Graphic_StackCount expects (that is
how the vanilla stackable resources and every CE ammo folder are laid out), the
projectile gets the single 128x128 picture.
"""
import colorsys
import os

from PIL import Image

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\RimWorld"
CE = GAME + r"\Mods\CombatExtended\Textures\Things"
OUT = (r"C:\Users\twai\.cline\data\workspaces\chat\rimworld-hmc-nobility\twaiks"
       r"\Features\CEKnockoutShell\Textures\Things")
AMMO_IN = CE + r"\Ammo\Cannon\Howitzer\HE"
PROJECTILE_IN = CE + r"\Projectile\Cannon\Howitzer\HE.png"
AMMO_OUT = OUT + r"\Ammo\Cannon\TwaiKs\Sleep155"
PROJECTILE_OUT = OUT + r"\Projectile\Cannon\TwaiKs"

# Olive sits around 80-140 degrees, yellow markings near 50 and the driving band
# near 25; only the hull is moved, and to a teal that is far from every other round.
HUE_FROM, HUE_TO = 70.0, 190.0
TEAL = 0.52            # ~187 degrees
SATURATION_BOOST = 1.3
VALUE_SCALE = 0.95


def recolor(source, target):
    image = Image.open(source).convert("RGBA")
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            red, green, blue, alpha = pixels[x, y]
            if alpha == 0:
                continue
            hue, saturation, value = colorsys.rgb_to_hsv(red / 255.0, green / 255.0,
                                                         blue / 255.0)
            degrees = hue * 360.0
            if saturation < 0.10 or value < 0.08 or not (HUE_FROM <= degrees <= HUE_TO):
                continue
            new_hue = TEAL if degrees >= HUE_FROM else hue
            new_red, new_green, new_blue = colorsys.hsv_to_rgb(
                new_hue, min(1.0, saturation * SATURATION_BOOST + 0.15), value * VALUE_SCALE)
            pixels[x, y] = (int(new_red * 255), int(new_green * 255),
                            int(new_blue * 255), alpha)
    image.save(target)
    return target


def main():
    os.makedirs(AMMO_OUT, exist_ok=True)
    os.makedirs(PROJECTILE_OUT, exist_ok=True)
    for frame in ("a", "b", "c"):
        name = "HE_%s.png" % frame
        target = os.path.join(AMMO_OUT, "Sleep155_%s.png" % frame)
        print("wrote", recolor(os.path.join(AMMO_IN, name), target))
    target = os.path.join(PROJECTILE_OUT, "Sleep155.png")
    print("wrote", recolor(PROJECTILE_IN, target))


if __name__ == "__main__":
    main()
