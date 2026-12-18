"""Document operations used by Quirebolt. All work stays local."""

import os, tempfile, secrets, math
from pathlib import Path
import pymupdf as pdf

ROOT = Path(__file__).resolve().parent
pdf.TOOLS.set_small_glyph_heights(True)


def pages(spec, count):
    out = []
    for token in spec.split(","):
        parts = token.strip().split("-")
        if not all(p.strip().isdecimal() for p in parts) or len(parts) > 2:
            raise ValueError("Enter numbers or ranges, for example 1-3, 7, 9.")
        a, b = int(parts[0]), int(parts[-1])
        if not 1 <= a <= b <= count:
            raise ValueError(f"Choose pages between 1 and {count} in ascending ranges.")
        out.extend(range(a - 1, b))
    return list(dict.fromkeys(out))


def write_atomic(path, data):
    path = Path(path)
    handle, stage = tempfile.mkstemp(
        dir=path.parent, prefix=".quirebolt-", suffix=".tmp"
    )
    try:
        with os.fdopen(handle, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(stage, path)
    finally:
        Path(stage).unlink(missing_ok=True)


def serialize(doc, password=""):
    opts = dict(
        garbage=4, deflate=True, deflate_images=True, deflate_fonts=True, use_objstms=1
    )
    if password:
        opts.update(
            encryption=pdf.PDF_ENCRYPT_AES_256,
            owner_pw=secrets.token_hex(20),
            user_pw=password,
            permissions=-4,
        )
    return doc.tobytes(**opts)


def split_groups(count, chunk=1, custom=""):
    if custom:
        return [pages(token, count) for token in custom.split(",")]
    if chunk < 1:
        raise ValueError("Pages per file must be at least one.")
    return [
        list(range(start, min(start + chunk, count)))
        for start in range(0, count, chunk)
    ]


def split_files(doc, groups, folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=False)
    for number, group in enumerate(groups, 1):
        with pdf.open() as part:
            part.insert_pdf(doc, from_page=group[0], to_page=group[-1])
            data = serialize(part)
            with pdf.open("pdf", data) as check:
                if len(check) != len(group):
                    raise ValueError("Unexpected page count during split.")
            write_atomic(
                folder / f"{number:03d} - pages {group[0] + 1}-{group[-1] + 1}.pdf",
                data,
            )


def compress(doc, level):
    options = [None, (180, 84), (110, 65), (85, 52)]
    original = serialize(doc)
    if not level:
        return original
    target, quality = options[level]
    with pdf.open("pdf", original) as copy:
        copy.rewrite_images(
            dpi_threshold=target + 10, dpi_target=target, quality=quality, bitonal=False
        )
        result = serialize(copy)
    return min((original, result), key=len)


def image_pdf(names):
    doc = pdf.open()
    for name in names:
        with pdf.open(name) as pic:
            with pdf.open("pdf", pic.convert_to_pdf()) as converted:
                doc.insert_pdf(converted)
    return doc


def picture(page, rect, data):
    page.insert_image(
        rect, stream=data, rotate=(360 - page.rotation) % 360, keep_proportion=True
    )


def apply_area(page, rect):
    if any(a.type[0] == pdf.PDF_ANNOT_REDACT for a in page.annots()):
        raise ValueError(
            "This page already contains pending redactions. Resolve them before editing."
        )
    page.add_redact_annot(rect, fill=(0, 0, 0))
    page.apply_redactions(images=2, graphics=2, text=0)


def span_at(page, point):
    blocks = page.get_text(
        "dict", flags=pdf.TEXTFLAGS_DICT & ~pdf.TEXT_PRESERVE_IMAGES
    )["blocks"]
    for block in blocks:
        for line in block.get("lines", []):
            for span in line["spans"]:
                if point in pdf.Rect(span["bbox"]) and span["text"].strip():
                    if tuple(line["dir"]) != (1.0, 0.0):
                        raise ValueError("Only horizontal text runs can be edited.")
                    return span
    raise ValueError(
        "Choose a line of actual text. For a scan, try OCR from the Tools menu."
    )


def new_text(page, rect, text, size, color):
    if not text.strip():
        return
    if any(ord(ch) > 255 for ch in text):
        import html

        safe = html.escape(text).replace("\n", "<br>")
        rgb = "#%02x%02x%02x" % tuple(round(v * 255) for v in color)
        spare, _ = page.insert_htmlbox(
            rect,
            safe,
            css=f"* {{margin:0;font: {size}pt sans-serif;color:{rgb};}}",
            scale_low=1,
            rotate=page.rotation,
        )
    elif (
        page.rotation == 0
        and "\n" not in text
        and rect.height >= size * 1.38
        and pdf.get_text_length(text, fontsize=size) <= rect.width
    ):
        page.insert_text(
            (rect.x0, rect.y0 + size * 1.075), text, fontsize=size, color=color
        )
        return
    else:
        spare = page.insert_textbox(
            rect,
            text,
            fontname="helv",
            fontsize=size,
            color=color,
            rotate=page.rotation,
        )
    if spare < 0:
        raise ValueError(
            "Text does not fit. Draw a larger area or choose a smaller size."
        )


def replace_span(page, span, value):
    rect = pdf.Rect(span["bbox"])
    if any(a.type[0] == pdf.PDF_ANNOT_REDACT for a in page.annots()):
        raise ValueError("Resolve the pending redactions first.")
    font = {0: "helv", 2: "heit", 16: "hebo", 18: "hebi"}[span["flags"] & 18]
    orig = span["size"]
    color = pdf.sRGB_to_pdf(span["color"])
    if value and any(ord(c) > 255 for c in value):
        raise ValueError("For non-Latin characters use Add text instead.")
    size = min(
        orig,
        rect.width / max(0.001, pdf.get_text_length(value, fontname=font, fontsize=1)),
    )
    if value and size < min(5, orig):
        raise ValueError("Use a shorter replacement to keep the line readable.")
    # An inset strip intersects the original letters but avoids neighboring lines.
    inset = pdf.Rect(
        rect.x0 + 0.05,
        rect.y0 + rect.height * 0.27,
        rect.x1 - 0.05,
        rect.y1 - rect.height * 0.27,
    )
    page.add_redact_annot(inset, fill=False, cross_out=False)
    page.apply_redactions(images=0, graphics=0, text=0)
    if value:
        page.insert_text(
            span["origin"], value, fontname=font, fontsize=size, color=color
        )


def ocr_document(doc, indexes, tessdir, progress):
    out = pdf.open()
    selection = set(indexes)
    for idx, page in enumerate(doc):
        if not progress(idx, len(doc)):
            raise InterruptedError()
        if idx in selection:
            pix = page.get_pixmap(dpi=bounded_dpi(page, 220), alpha=False)
            data = pix.pdfocr_tobytes(language="eng", tessdata=str(tessdir))
            with pdf.open("pdf", data) as scan:
                out.insert_pdf(scan)
        else:
            out.insert_pdf(doc, from_page=idx, to_page=idx)
    out.set_metadata(doc.metadata)
    if doc.get_toc():
        out.set_toc(doc.get_toc())
    return out


def bounded_dpi(page, wanted):
    size = page.rect
    return max(
        1, min(wanted, int(72 * math.sqrt(24000000 / max(1, size.width * size.height))))
    )


def guide():
    d = pdf.open()
    green = (0.055, 0.32, 0.27)
    ink = (0.075, 0.19, 0.18)
    pale = (0.89, 0.96, 0.92)
    for i in range(2):
        p = d.new_page(width=560, height=716)

        def text(x, y, label, sz=12, b=False, c=ink):
            p.insert_text(
                (x, y), label, fontsize=sz, fontname="hebo" if b else "helv", color=c
            )

        p.draw_rect((0, 0, 560, 9), fill=green, color=None)
        text(42, 52, "QUIREBOLT    /    FIELD GUIDE", 10, True, green)
        text(470, 52, "0%d   /   02" % (i + 1), 10, True, green)
        text(42, 118, "Make a mark." if not i else "Work with pages.", 40, True)
        text(
            43,
            148,
            "This is a practice PDF. Try editing anything on it."
            if not i
            else "Organize, search and export without leaving your desktop.",
            14,
        )
        p.draw_rect((42, 184, 518, 340), color=None, fill=pale)
        p.draw_circle((408, 234), 29, color=None, fill=(1, 0.78, 0.37))
        for k, color in enumerate([(0.36, 0.7, 0.59), green, ink]):
            p.draw_polyline(
                [
                    (42, 340),
                    (42, 313 - k * 5),
                    (160 + k * 125, 207 + k * 27),
                    (518, 320 - k * 19),
                    (518, 340),
                ],
                fill=color,
                color=None,
            )
        entries = (
            [
                (
                    "01    Edit the title",
                    "Select Edit text, then click the title above and type a replacement.",
                ),
                (
                    "02    Highlight this sentence",
                    "Choose Highlight and drag over a phrase. Undo with Ctrl+Z.",
                ),
                ("03    Try a form field", "Choose Fill form and click the box below."),
            ]
            if not i
            else [
                (
                    "04    Navigate",
                    "Use the thumbnails at left or Ctrl+F to find text across all pages.",
                ),
                (
                    "05    Combine documents",
                    "Use Pages to append PDFs, change the order or extract a range.",
                ),
                (
                    "06    Take a copy",
                    "Save a copy with Ctrl+S. Export lets you add an opening password.",
                ),
            ]
        )
        for n, (title, line) in enumerate(entries):
            y = 393 + 78 * n
            text(43, y, title, 16, True, green)
            text(43, y + 24, line, 12)
        if not i:
            w = pdf.Widget()
            w.field_name = "Practice"
            w.field_type = pdf.PDF_WIDGET_TYPE_TEXT
            w.rect = pdf.Rect(43, 590, 370, 622)
            w.fill_color = pale
            w.text_fontsize = 13
            w.field_value = "Write something here"
            p.add_widget(w)
        text(43, 677, "LOCAL BY DESIGN     /     QUIREBOLT PDF", 9, True, green)
    d.set_toc([[1, "Make a mark", 1], [1, "Work with pages", 2]])
    return d
