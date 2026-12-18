"""Original Quirebolt vector artwork and interface symbols."""

from PySide6.QtCore import Qt, QRectF, QByteArray
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer

MARK = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="16" fill="#0b5348"/>
<path fill="#a8f5c7" d="M12 11h28l10 10v10H40v-6h-7L20 44h10l-3 9H12z"/>
<path fill="#fff" d="M39 16L23 41h12l-4 16 22-26H39z"/></svg>"""
PATHS = {
    "open": "M2 18V5h8l2 3h9v3M2 19l4-8h17l-4 8Z",
    "new": "M5 2h9l5 5v15H5zM14 2v6h5M9 14h6m-3-3v6",
    "save": "M4 3h13l4 4v14H3V3h1M8 3v6h8V3M7 21v-8h10v8",
    "export": "M4 14v6h16v-6M12 16V3m-5 5 5-5 5 5",
    "undo": "M9 4 3 10l6 6M3 10h11a7 7 0 0 1 7 7v2",
    "redo": "M15 4l6 6-6 6m6-6H10a7 7 0 0 0-7 7v2",
    "left": "M15 5l-7 7 7 7",
    "right": "M9 5l7 7-7 7",
    "minus": "M5 12h14",
    "plus": "M5 12h14M12 5v14",
    "fit": "M3 8V3h5M16 3h5v5M3 16v5h5m8 0h5v-5M8 7h8v10H8z",
    "width": "M2 5v14M22 5v14M5 12h14M9 8l-4 4 4 4m6-8 4 4-4 4",
    "search": "M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",
    "pan": "M7 13V5a1.5 1.5 0 0 1 3 0v6-8a1.5 1.5 0 0 1 3 0v8-6a1.5 1.5 0 0 1 3 0v7-4a1.5 1.5 0 0 1 3 0v8q0 6-6 6t-10-9q0-3 4 0",
    "select": "M5 3l15 10-8 1-4 7Z",
    "text": "M4 8V4h16v4M12 4v16m-5 0h10",
    "edit": "M4 15 16 3l5 5L9 20l-6 1zM13 6l5 5",
    "highlight": "M3 21h17M5 16l4-4 4 4-3 3H5zM9 12l8-9 5 5-9 8",
    "underline": "M6 3v8a6 6 0 1 0 12 0V3M4 21h16",
    "strike": "M18 6c-2-5-13-4-11 2l2 2M4 12h16m-5 2c7 6-6 10-9 4",
    "ink": "M2 18Q12 -6 12 6T9 19q8-11 7-4t6-2",
    "box": "M3 5h18v14H3z",
    "note": "M3 3h18v13h-9l-6 5v-5H3zM8 8h8m-8 4h5",
    "image": "M3 4h18v16H3zM3 17l6-6 5 5 3-3 4 4M17 8a1 1 0 1 1-2 0 1 1 0 1 1 2 0",
    "crop": "M6 2v16h16M2 6h16v16",
    "redact": "M3 5h14M3 10h18v5H3zM3 19h12M4 12.5h16",
    "rotate": "M20 10A8 8 0 1 0 20 16M20 4v6h-6",
    "delete": "M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
    "duplicate": "M8 8h12v13H8zM4 16V3h12",
    "merge": "M4 3h11v4M4 3v13h4M9 8h11v13H9zM12 14h5m-2.5-2.5v5",
    "ocr": "M3 8V3h5m8 0h5v5M3 16v5h5m8 0h5v-5M9 16l3-9 3 9m-5-3h4",
    "form": "M4 3h16v18H4zM8 8h8M8 14l3 3 5-5",
    "lock": "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3",
    "moon": "M21 14A9 9 0 1 1 10 3a9 9 0 0 0 11 11Z",
    "panel": "M2 4h20v16H2zM9 4v16",
    "print": "M6 8V3h12v5M6 17H2V8h20v9h-4M6 14h12v7H6z",
    "more": "M5 12h.5m6 0h.5m6 0h.5",
    "down": "M5 9l7 7 7-7",
    "up": "M5 15l7-7 7 7",
    "home": "M3 11l9-8 9 8v10h-6v-7H9v7H3z",
    "list": "M3 5h1m4 0h13M3 12h1m4 0h13M3 19h1m4 0h13",
}


def render(svg, size):
    px = QPixmap(size, size)
    px.fill(Qt.transparent)
    painter = QPainter(px)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return px


def icon(name, color="#25453e"):
    if name == "mark":
        return QIcon(render(MARK, 128))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return QIcon(render(svg, 48))


HERO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 300">
<circle cx="150" cy="150" r="127" fill="#d9ede4"/>
<g transform="rotate(13 158 142)"><rect x="98" y="49" width="149" height="207" rx="9" fill="#87c2a9"/><rect x="94" y="44" width="149" height="207" rx="9" fill="#165c50"/></g>
<g transform="rotate(-9 138 155)">
<rect x="60" y="57" width="158" height="209" rx="9" fill="#40886e" opacity=".15"/>
<rect x="56" y="50" width="158" height="209" rx="9" fill="white"/>
<path d="M76 75h62v9H76zM76 91h37v6H76z" fill="#123c37"/>
<rect x="76" y="113" width="118" height="70" rx="3" fill="#b6e5d5"/>
<circle cx="162" cy="135" r="13" fill="#ffd673"/>
<path d="M76 166l38-33 64 50H76Z" fill="#398d77"/><path d="M112 183l51-34 31 19v15Z" fill="#164e47"/>
<path fill="#ffe296" d="M73 196h107v11H73z"/>
<path stroke="#476c64" stroke-width="4" d="M76 202h99m-99 12h117m-117 12h72"/>
</g>
<g transform="rotate(37 214 181)"><path fill="#efa642" d="M204 118h20v112h-20z"/>
<path fill="#ffdb83" d="M204 118h8v112h-8zM204 230h20l-10 22z"/>
<path fill="#153e3b" d="M210 244h8l-4 10zM204 117q0-8 8-8h4q8 0 8 8v9h-20z"/></g></svg>"""
