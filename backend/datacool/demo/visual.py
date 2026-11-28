"""PDF and image demo files: native PDFs, an org chart and a degraded scan."""

import random
import unicodedata
from pathlib import Path

from datacool.demo.data import CONTRACT_REF, ORGS, PEOPLE, PROJECT

_FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


def _font(size: int):
    """Returns (font, fold): fold strips accents when only Pillow's built-in
    font is available, which has no accented glyphs."""
    from PIL import ImageFont

    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size), lambda s: s
    fold = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()  # noqa: E731
    return ImageFont.load_default(size=size), fold


def _pdf(path: Path, title: str, paragraphs: list[str], author: str | None = None) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(path), pagesize=A4, title=title, author=author or "")
    story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    for p in paragraphs:
        story += [Paragraph(p, styles["BodyText"]), Spacer(1, 8)]
    doc.build(story)


def contract_pdf(path: Path) -> None:
    a, g, jd = ORGS["aquitaine"], ORGS["garonne"], PEOPLE["jean_dupont"]
    _pdf(path, "Contrat de fourniture", [
        f"Entre {a['variants'][0]}, SIREN {a['siren']}, représentée par {jd['name']}, {jd['role']}, "
        f"et {g['name']}, SIREN {g['siren']}.",
        f"Objet : fourniture de pièces pour le {PROJECT['name']}, référence {CONTRACT_REF}.",
        f"Paiement à 45 jours sur le compte {g['iban']}. Montant maximal : 2 400 000 € HT.",
        f"Contact : {jd['email']}, {jd['tel']}.",
    ], author=jd["name"])  # trap: author metadata


def financial_report_pdf(path: Path) -> None:
    a = ORGS["aquitaine"]
    _pdf(path, "Rapport financier 2025", [
        f"{a['variants'][1]} : chiffre d'affaires 48,6 M€, EBITDA 3,1 M€.",
        f"Le {PROJECT['variants'][0]} représente 4,2 M€ d'engagements (quatre millions deux cent mille euros).",
        "Seul site en France à produire ce composant, effectif de 214 salariés à Bègles.",  # indirect identification
        f"Préparé par {PEOPLE['claire_moreau']['name']}.",
    ])


def org_chart_png(path: Path) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (1200, 700), "white")
    d = ImageDraw.Draw(img)
    font, fold = _font(22)
    boxes = [((450, 40), "jean_dupont"), ((120, 300), "claire_moreau"), ((450, 300), "marc_dupont"),
             ((780, 300), "ines_rousseau")]
    for (x, y), key in boxes:
        d.rectangle([x, y, x + 300, y + 110], outline="black", width=3)
        d.text((x + 16, y + 20), fold(PEOPLE[key]["name"]), fill="black", font=font)
        d.text((x + 16, y + 60), fold(PEOPLE[key]["role"]), fill="black", font=font)
    for x in (270, 600, 930):
        d.line([(600, 150), (x, 300)], fill="black", width=2)
    img.save(path)


def scanned_lease_pdf(path: Path) -> None:
    """A degraded scan: rotation, noise, a handwritten-like signature, an
    unreadable zone. Saved as an image-only PDF (no text layer)."""
    from PIL import Image, ImageDraw, ImageFilter

    rnd = random.Random(7)
    pages = []
    font, fold = _font(26)
    for page in (1, 2):
        img = Image.new("L", (1240, 1754), 245)
        d = ImageDraw.Draw(img)
        lines = [
            "BAIL COMMERCIAL", "",
            f"Bailleur : {ORGS['aquitaine']['variants'][0]}",
            "Preneur : Transports Lestrac",
            "Locaux : 14 rue des Forges, 33130 Bègles",
            "Loyer annuel : 86 400 EUR HT",
            # Trap: OCR-like variant of a known name.
            "Copie à C. Moreau, direction financière" if page == 1 else "Visa : C. Moreau",
        ]
        for i, line in enumerate(lines):
            d.text((120, 140 + i * 52), fold(line), fill=20, font=font)
        if page == 2:
            pts = [(700 + i * 12, 1300 + rnd.randint(-30, 30)) for i in range(30)]
            d.line(pts, fill=30, width=4)  # signature scribble, must be flagged
            d.rectangle([120, 1100, 640, 1220], fill=120)  # unreadable zone
        for _ in range(4000):
            d.point((rnd.randrange(1240), rnd.randrange(1754)), fill=rnd.randint(60, 200))
        img = img.rotate(1.3, fillcolor=245).filter(ImageFilter.GaussianBlur(0.7))
        pages.append(img.convert("RGB"))
    pages[0].save(path, save_all=True, append_images=pages[1:], resolution=150)
