# -*- coding: utf-8 -*-
"""Génère le logo Clipia Clean et ses déclinaisons.

Design 2026-12-20 : sphère dégradée violet → cyan, anneau orbital orange,
grand « C » blanc ouvert, étincelles de propreté. Le script ne sert qu'à la
fabrication des visuels ; l'application livrée reste en bibliothèque
standard Python et n'a pas besoin de Pillow.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ICI = os.path.dirname(os.path.abspath(__file__))
VIOLET = (124, 58, 237)
CYAN = (34, 211, 238)
ORANGE = (251, 146, 60)
ROSE = (217, 70, 239)
NOIR = (7, 7, 18)
BLANC = (255, 255, 255)


def degrade_sphere(taille):
    """Sphère avec dégradé vertical violet/rose/cyan + lumière haut-gauche."""
    img = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    pix = img.load()
    stops = [(0.0, (109, 40, 217)), (0.42, (168, 85, 247)),
             (0.68, (217, 70, 239)), (1.0, (34, 211, 238))]
    for y in range(taille):
        t = y / max(1, taille - 1)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                a, ca = stops[i]
                b, cb = stops[i + 1]
                u = 0 if b == a else (t - a) / (b - a)
                col = tuple(int(ca[j] + (cb[j] - ca[j]) * u) for j in range(3))
                break
        for x in range(taille):
            # Léger éclaircissement radial vers le haut à gauche.
            dx = (x / taille - 0.34)
            dy = (y / taille - 0.25)
            lum = max(0.0, 1.0 - math.sqrt(dx * dx + dy * dy) * 1.45)
            pix[x, y] = tuple(min(255, int(c + 58 * lum)) for c in col) + (255,)
    masque = Image.new("L", (taille, taille), 0)
    d = ImageDraw.Draw(masque)
    marge = int(taille * 0.035)
    d.ellipse([marge, marge, taille - marge, taille - marge], fill=255)
    sortie = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    sortie.paste(img, (0, 0), masque)
    return sortie


def etincelle(draw, cx, cy, r, couleur=BLANC, alpha=255):
    pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
           (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
           (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
           (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)]
    draw.polygon(pts, fill=couleur + (alpha,))


def creer_logo(taille=1024):
    s = taille
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # Halo doux derrière la sphère (reste discret, fond transparent).
    halo = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([s * .08, s * .08, s * .92, s * .92], fill=(124, 58, 237, 72))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(s * .035)))

    # Anneau orbital orange, légèrement incliné, derrière la sphère en haut.
    anneau = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ad = ImageDraw.Draw(anneau)
    ad.ellipse([s * .035, s * .335, s * .965, s * .665],
               outline=ORANGE + (255,), width=max(8, int(s * .026)))
    anneau = anneau.rotate(16, resample=Image.Resampling.BICUBIC, center=(s / 2, s / 2))
    img.alpha_composite(anneau)

    sphere = degrade_sphere(int(s * .76))
    img.alpha_composite(sphere, (int(s * .12), int(s * .12)))

    d = ImageDraw.Draw(img, "RGBA")
    # Grand C blanc : arc épais, ouvert à droite.
    boite = [s * .285, s * .275, s * .715, s * .705]
    d.arc(boite, start=38, end=322, fill=BLANC + (255,), width=max(16, int(s * .072)))
    # Point d'ouverture orange : signature et repère visuel.
    cx, cy = s * .705, s * .355
    r = s * .052
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ORANGE + (255,))
    d.ellipse([cx - r * .45, cy - r * .45, cx + r * .45, cy + r * .45],
              fill=(255, 255, 255, 235))
    # Étincelles de propreté.
    etincelle(d, s * .735, s * .665, s * .045)
    etincelle(d, s * .665, s * .755, s * .028, couleur=(190, 242, 255))
    etincelle(d, s * .275, s * .705, s * .024, couleur=(255, 220, 180))
    # Reprise de l'anneau devant, seulement sur le bas : effet orbital net.
    bas = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bas)
    bd.arc([s * .045, s * .345, s * .955, s * .655], start=18, end=162,
           fill=ORANGE + (255,), width=max(8, int(s * .026)))
    bas = bas.rotate(16, resample=Image.Resampling.BICUBIC, center=(s / 2, s / 2))
    img.alpha_composite(bas)
    return img


def police(taille, gras=True):
    candidats = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if gras else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if gras else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for ch in candidats:
        if os.path.exists(ch):
            return ImageFont.truetype(ch, taille)
    return ImageFont.load_default()


def creer_bitmaps_installateur(logo):
    # Page d'accueil NSIS : 164 x 314, fond Clipia sombre.
    accueil = Image.new("RGB", (164, 314), (9, 7, 24))
    d = ImageDraw.Draw(accueil)
    for y in range(314):
        u = y / 313
        d.line([(0, y), (164, y)], fill=(9 + int(22 * u), 7 + int(5 * u), 24 + int(28 * u)))
    mini = logo.resize((132, 132), Image.Resampling.LANCZOS)
    accueil.paste(mini, (16, 28), mini)
    d.text((82, 190), "CLIPIA", font=police(22), fill=(167, 139, 250), anchor="mm")
    d.text((82, 216), "CLEAN", font=police(22), fill=(34, 211, 238), anchor="mm")
    d.text((82, 260), "Clipia Studio", font=police(12, False), fill=(210, 210, 225), anchor="mm")
    accueil.save(os.path.join(ICI, "installateur-bienvenue.bmp"))

    # Bandeau supérieur NSIS : 150 x 57.
    bandeau = Image.new("RGB", (150, 57), (9, 7, 24))
    bd = ImageDraw.Draw(bandeau)
    mini = logo.resize((48, 48), Image.Resampling.LANCZOS)
    bandeau.paste(mini, (5, 4), mini)
    bd.text((59, 16), "CLIPIA", font=police(13), fill=(167, 139, 250))
    bd.text((59, 34), "CLEAN", font=police(13), fill=(34, 211, 238))
    bandeau.save(os.path.join(ICI, "installateur-bandeau.bmp"))


def main():
    logo = creer_logo(1024)
    logo.save(os.path.join(ICI, "logo-clipia-clean.png"))
    logo.resize((512, 512), Image.Resampling.LANCZOS).save(
        os.path.join(ICI, "logo-clipia-clean-512.png"))
    # Version interface : recadrage léger pour que la sphère remplisse
    # mieux son emplacement central, sans halo inutile.
    cote = int(logo.width * 0.90)
    gauche = (logo.width - cote) // 2
    logo.crop((gauche, gauche, gauche + cote, gauche + cote)).resize(
        (190, 190), Image.Resampling.LANCZOS).save(
        os.path.join(ICI, "logo-clipia-clean-ui.png"))
    logo.save(os.path.join(ICI, "clipiaclean.ico"),
              sizes=[(16, 16), (20, 20), (24, 24), (32, 32),
                     (48, 48), (64, 64), (128, 128), (256, 256)])
    creer_bitmaps_installateur(logo)
    print("Logo Clipia Clean généré : PNG 1024/512, ICO multi-tailles, BMP installateur.")


if __name__ == "__main__":
    main()
