"""Quirebolt • native offline PDF workspace."""

import sys, traceback, math

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
from PySide6.QtGui import QCursor
from pathlib import Path
from functools import partial
import pymupdf as pdf
from PySide6.QtCore import Qt, QSize, QTimer, QStandardPaths
from PySide6.QtGui import QColor, QKeySequence, QShortcut, QPainter, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QStackedWidget,
    QLabel,
    QToolButton,
    QMenu,
    QLineEdit,
    QSpinBox,
    QComboBox,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QInputDialog,
    QFileDialog,
    QColorDialog,
    QButtonGroup,
    QProgressDialog,
    QSizePolicy,
    QFrame,
    QAbstractItemView,
    QToolBar,
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
import engine as eng
from art import icon, render, HERO, MARK
from canvas import Scroll, Canvas, raster, signature

NAME = "Quirebolt"
VERSION = "1.0.1"
STYLE = """
QWidget { color:#1c3734; font: 10pt "Segoe UI"; }
QMainWindow, #home, #shell {background:#f2f6f4}
#top {background:#103d38} #brand {font:700 15pt "Segoe UI";color:white}
#file {color:#cfe7de;font: 10pt "Segoe UI";padding:0 10px}
QToolButton, QPushButton {border:none; background:transparent;border-radius:6px; padding:7px 9px;}
QToolButton:hover,QPushButton:hover {background:#e0eeea}
QToolButton:checked {background:#c8eee0;color:#084d40}
QToolButton:disabled,QPushButton:disabled {color:#91a5a0}
QToolButton::menu-indicator {image:none;width:0px}
#top QToolButton {color:#f0fbf7;font-weight:600;padding:9px 12px;}
#top QToolButton:hover {background:#27564e}
#top #save {color:#0c453a;background:#a8f3cf}
#top #save:hover {background:#d3ffe9}
#hero {border-radius:18px;background:white;border:1px solid #d5e3df}
#title {font:700 28pt "Segoe UI";color:#103d38}
#eyebrow {font:700 9pt "Segoe UI";letter-spacing:2px;color:#147462}
#muted {color:#536e66;font-size:11pt}
#primary {background:#0c715f;color:white;font-weight:600;padding:13px 19px;border-radius:8px}
#primary:hover {background:#095244}
#secondary {background:#e9f3ee;color:#134d42;font-weight:600;padding:13px 16px;border-radius:8px}
#secondary:hover {background:#d2eade}
#tile {border:1px solid #d4e3dc;border-radius:12px;background:white;padding:18px;font-weight:600;font-size:11pt}
#tile:hover {background:#e3f7eb;border-color:#7cbea9}
#tools,#bar,#rail,#bottom,QToolBar {background:#fff;border:none;border-bottom:1px solid #d5e2de;}
QToolBar {spacing:2px;padding:4px}
QToolBar QToolButton {padding:7px 5px}
QToolBar::separator {width:1px;background:#d7e3df;margin:6px 6px}
QComboBox,QLineEdit,QSpinBox {background:#f6f9f8;border:1px solid #d1e0db;border-radius:5px;padding:5px 7px;selection-background-color:#13735e}
QComboBox:focus,QLineEdit:focus,QSpinBox:focus {border-color:#369e85}
QListWidget {border:0;outline:0;background:#fff}
QListWidget::item {border-radius:7px;padding:7px;margin:2px 5px}
QListWidget::item:hover {background:#f1f7f4}
QListWidget::item:selected {background:#d6f3e7;color:#10483e;border:1px solid #6eb39c}
QMenu {background:white;padding:5px;border:1px solid #d1dcd7}
QMenu::item {padding:7px 24px 7px 10px;border-radius:4px}
QMenu::item:selected {background:#d9f3e7}
QMenu::separator {height:1px;background:#d4e2dd;margin:4px}
QDialog QPushButton,QMessageBox QPushButton {border:1px solid #bfd5cc;padding:6px 14px;background:white}
QDialog QPushButton:default {background:#126652;color:white}
QToolTip {background:#123e39;color:#fff;border:0;padding:4px}
#hint {color:#44665c;font-size:9pt}
#active {font-weight:600;color:#0d7159}
"""
TOOLS = {
    "select": (
        "Select",
        "Drag over text to copy it. Click an internal link to follow it.",
    ),
    "pan": ("Pan", "Drag to move around the page."),
    "edit": (
        "Edit text",
        "Click a horizontal text run to replace it. The replacement fits the original width.",
    ),
    "text": ("Add text", "Click to type, or drag to define a text box."),
    "highlight": ("Highlight", "Drag over the words you want to highlight."),
    "underline": ("Underline", "Drag across words to underline them."),
    "strike": ("Strike", "Drag across words to strike through them."),
    "ink": ("Draw", "Draw on the page using the current pen color and width."),
    "box": ("Box", "Drag a rectangle around an area."),
    "note": ("Note", "Click to attach a comment. Read comments from the sidebar."),
    "form": ("Fill form", "Click a blue field to change its value."),
    "image": ("Image", "Drag a box for a PNG or JPEG."),
    "redact": (
        "Redact",
        "Drag an area to remove visible content. Verify the saved copy.",
    ),
    "crop": ("Crop", "Drag the area to keep visible. Cropping only hides content."),
    "sign": ("Sign", "Drag a box to place a drawn signature."),
}


def row(parent, space=5, margin=0, vertical=False):
    layout = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    layout.setSpacing(space)
    layout.setContentsMargins(margin, margin, margin, margin)
    return layout


def label(text, key=""):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(key)
    return w


def btn(text, symbol, slot, tip="", key="", color="#25453e"):
    b = QToolButton()
    b.setObjectName(key)
    b.setText(text)
    b.setAccessibleName(text or tip)
    b.setToolTip(tip or text)
    if symbol:
        b.setIcon(icon(symbol, color))
        b.setIconSize(QSize(18, 18))
    b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon if text else Qt.ToolButtonIconOnly)
    if slot:
        b.clicked.connect(lambda checked=False: slot())
    b.setCursor(Qt.PointingHandCursor)
    return b


def menu(button, items):
    pop = QMenu(button)
    for item in items:
        if item is None:
            pop.addSeparator()
            continue
        title, callback = item
        action = pop.addAction(title)
        action.triggered.connect(lambda checked=False, f=callback: f())
    button.setMenu(pop)
    button.setPopupMode(QToolButton.InstantPopup)
    return button


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowIcon(icon("mark"))
        self.setWindowTitle(NAME)
        self.setAcceptDrops(True)
        self.resize(1240, 840)
        self.setMinimumSize(930, 570)
        self.doc = None
        self.path = None
        self.history = []
        self.future = []
        self.dirty = False
        self.protected = False
        self.index = 0
        self.scale = 1
        self.fit = "page"
        self.night = False
        self.hits = []
        self.query = ""
        self.stamp = None
        self.busy = False
        self.fit_timer = QTimer(self)
        self.fit_timer.setSingleShot(True)
        self.fit_timer.timeout.connect(self.paint_page)
        self.thumb_timer = QTimer(self)
        self.thumb_timer.setInterval(24)
        self.thumb_timer.timeout.connect(self.make_thumbnail)
        root = QWidget()
        self.setCentralWidget(root)
        outer = row(root, 0, vertical=True)
        top = QWidget(objectName="top")
        top.setFixedHeight(62)
        outer.addWidget(top)
        layout = row(top, 6)
        layout.setContentsMargins(18, 0, 17, 0)
        mark = label("")
        mark.setPixmap(render(MARK, 38))
        layout.addWidget(mark)
        layout.addWidget(label(NAME, "brand"))
        layout.addSpacing(10)
        self.file = label("", "file")
        self.file.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        layout.addWidget(self.file, 1)
        self.homebutton = btn("", "home", self.home, "Close document", "", "white")
        layout.addWidget(self.homebutton)
        layout.addWidget(
            btn("Open", "open", self.open_dialog, "Open   Ctrl+O", "", "white")
        )
        self.exportbtn = menu(
            btn("Export", "export", None, "", "", "white"),
            [
                ("Compress PDF…", self.compress),
                ("Split PDF…", self.split_pdf),
                ("Password-protected PDF…", partial(self.save, True)),
                ("Extract pages…", self.extract),
                ("Page as PNG…", self.png),
                ("All text as TXT…", self.txt),
                ("Searchable scan  ·  OCR…", self.ocr),
                None,
                ("Print…    Ctrl+P", self.print_pdf),
            ],
        )
        layout.addWidget(self.exportbtn)
        self.savebtn = btn(
            "Save a copy", "save", self.save, "Save a copy   Ctrl+S", "save"
        )
        layout.addWidget(self.savebtn)
        layout.addWidget(
            menu(
                btn("", "more", None, "Application menu", "", "white"),
                [
                    ("New blank PDF", self.blank),
                    ("Create from images…", self.images),
                    ("Open practice guide", self.guide),
                    ("Keyboard shortcuts", self.shortcuts),
                    ("About Quirebolt", self.about),
                ],
            )
        )
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        self.start_page()
        self.workspace()
        self.show_home()
        for key, f in [
            ("Ctrl+O", self.open_dialog),
            ("Ctrl+N", self.blank),
            ("Ctrl+S", self.save),
            ("Ctrl+P", self.print_pdf),
            ("Ctrl+F", self.focus_search),
            ("Ctrl+Z", self.undo),
            ("Ctrl+Y", self.redo),
            ("Ctrl+Shift+Z", self.redo),
            ("Ctrl+W", self.home),
            ("Ctrl+=", partial(self.zoom, 1)),
            ("Ctrl++", partial(self.zoom, 1)),
            ("Ctrl+-", partial(self.zoom, -1)),
            ("Ctrl+0", self.fit_page),
            ("Ctrl+1", self.fit_width),
            ("PgDown", partial(self.turn, 1)),
            ("PgUp", partial(self.turn, -1)),
            ("F3", self.find_next),
            ("F11", self.focus_mode),
            ("Escape", self.escape),
        ]:
            QShortcut(QKeySequence(key), self, activated=f)

    def start_page(self):
        page = QWidget(objectName="home")
        self.stack.addWidget(page)
        center = row(page, 16, 22, True)
        center.addStretch()
        body = QWidget()
        body.setMaximumWidth(930)
        body.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        l = row(body, 15, 0, True)
        hero = QFrame(objectName="hero")
        h = row(hero, 8, 30)
        copy = row(None, 12, 0, True)
        copy.addStretch()
        copy.addWidget(label("PDF WORKSPACE", "eyebrow"))
        copy.addWidget(label("Open a document.", "title"))
        copy.addWidget(
            label("Read, edit and sign PDFs offline. Drop a file anywhere.", "muted")
        )
        copy.addSpacing(9)
        controls = row(None, 9)
        controls.addWidget(
            btn(
                "Open PDF",
                "open",
                self.open_dialog,
                "Open a PDF   Ctrl+O",
                "primary",
                "white",
            )
        )
        controls.addWidget(
            btn(
                "Try the guide",
                "right",
                self.guide,
                "Open an editable sample PDF",
                "secondary",
            )
        )
        controls.addStretch()
        copy.addLayout(controls)
        copy.addStretch()
        h.addLayout(copy, 1)
        art = label("")
        art.setPixmap(render(HERO, 268))
        h.addWidget(art)
        l.addWidget(hero)
        actions = row(None, 12)
        for title, sym, fun in [
            ("New blank PDF", "new", self.blank),
            ("Combine PDFs", "merge", self.combine),
            ("Images to PDF", "image", self.images),
        ]:
            b = btn(title, sym, fun, key="tile", color="#0a765f")
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            b.setIconSize(QSize(24, 24))
            actions.addWidget(b, 1)
        l.addLayout(actions)
        quick = row(None, 12)
        for title, sym, fun in [
            ("Split PDF", "list", self.split_pdf),
            ("Compress PDF", "width", self.compress),
            ("Scan to text", "ocr", self.ocr),
        ]:
            b = btn(
                title, sym, partial(self.quick, fun), key="secondary", color="#0a765f"
            )
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            quick.addWidget(b, 1)
        l.addLayout(quick)
        footer = label(
            "No account required     •     Files stay on this computer     •     Open source",
            "hint",
        )
        footer.setAlignment(Qt.AlignCenter)
        l.addWidget(footer)
        center.addWidget(body, 0, Qt.AlignHCenter)
        center.addStretch()

    def workspace(self):
        self.shell = QWidget(objectName="shell")
        self.stack.addWidget(self.shell)
        main = row(self.shell, 0, 0, True)
        self.bar = QWidget(objectName="bar")
        tools = row(self.bar, 3, 7)
        self.bar.setFixedHeight(53)
        main.addWidget(self.bar)
        tools.addWidget(btn("", "panel", self.panel, "Show or hide sidebar"))
        self.un = btn("", "undo", self.undo, "Undo   Ctrl+Z")
        self.re = btn("", "redo", self.redo, "Redo   Ctrl+Y")
        tools.addWidget(self.un)
        tools.addWidget(self.re)
        tools.addSpacing(9)
        tools.addWidget(btn("", "left", partial(self.turn, -1), "Previous page"))
        self.num = QSpinBox()
        self.num.setButtonSymbols(QSpinBox.NoButtons)
        self.num.setFixedWidth(58)
        self.num.setAlignment(Qt.AlignCenter)
        self.num.setKeyboardTracking(False)
        self.num.valueChanged.connect(lambda v: self.go(v - 1))
        tools.addWidget(self.num)
        self.count = label("")
        tools.addWidget(self.count)
        tools.addWidget(btn("", "right", partial(self.turn, 1), "Next page"))
        tools.addStretch()
        tools.addWidget(btn("", "minus", partial(self.zoom, -1), "Zoom out"))
        self.percent = label("100%")
        self.percent.setAlignment(Qt.AlignCenter)
        self.percent.setFixedWidth(53)
        tools.addWidget(self.percent)
        for key, f, tip in [
            ("plus", partial(self.zoom, 1), "Zoom in"),
            ("fit", self.fit_page, "Fit page   Ctrl+0"),
            ("width", self.fit_width, "Fit width   Ctrl+1"),
            ("moon", self.invert, "Invert page colors"),
        ]:
            tools.addWidget(btn("", key, f, tip))
        tools.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Find in PDF   Ctrl+F")
        self.search.addAction(icon("search"), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(185)
        self.search.returnPressed.connect(self.find_next)
        self.search.textChanged.connect(self.clear_search)
        tools.addWidget(self.search)
        tools.addWidget(btn("", "down", self.find_next, "Next result   F3"))
        tools.addWidget(
            menu(
                btn("Pages", "list", None),
                [
                    ("Append PDFs…", self.append),
                    ("Insert blank page", self.insert_blank),
                    ("Duplicate page", self.duplicate),
                    ("Move page to…", self.move),
                    ("Rotate clockwise", self.rotate),
                    ("Rotate range…", self.rotate_range),
                    ("Delete pages…", self.delete),
                    ("Split PDF…", self.split_pdf),
                    ("Extract pages…", self.extract),
                ],
            )
        )
        tools.addWidget(
            menu(
                btn("Tools", "down", None),
                [
                    ("Compress PDF…", self.compress),
                    ("Split PDF…", self.split_pdf),
                    ("Searchable scan  ·  OCR…", self.ocr),
                    ("Watermark…", self.watermark),
                    ("Number pages…", self.numbers),
                    ("Document details…", self.info),
                    ("Clear metadata…", self.metadata),
                    ("Focus mode    F11", self.focus_mode),
                    ("Keyboard shortcuts", self.shortcuts),
                ],
            )
        )
        self.toolbar = QToolBar()
        self.toolbar.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.toolbar.setIconSize(QSize(17, 17))
        main.addWidget(self.toolbar)
        self.group = QButtonGroup(self)
        self.choices = {}
        self.color = btn("Color", None, self.choose_color, "Pen and text color")
        self.pen_size = QSpinBox()
        self.pen_size.setRange(1, 120)
        self.pen_size.setFixedWidth(73)
        self.pen_size.setSuffix(" pt")
        self.pen_size.valueChanged.connect(self.set_weight)
        self.toolbar.addWidget(self.color)
        self.toolbar.addWidget(self.pen_size)
        self.toolbar.addSeparator()
        for key, (title, hint) in TOOLS.items():
            b = btn(
                "" if key in ["pan", "underline", "strike", "box", "crop"] else title,
                "ink" if key == "sign" else key,
                partial(self.tool, key),
                title + "  ·  " + hint,
            )
            b.setCheckable(True)
            self.group.addButton(b)
            self.choices[key] = b
            self.toolbar.addWidget(b)
        split = row(None, 0)
        main.addLayout(split, 1)
        self.rail = QWidget(objectName="rail")
        self.rail.setFixedWidth(186)
        aside = row(self.rail, 5, 7, True)
        self.mode = QComboBox()
        self.mode.addItems(["Pages", "Outline", "Comments", "Search results"])
        self.mode.currentIndexChanged.connect(self.sidebar)
        aside.addWidget(self.mode)
        self.items = QListWidget()
        self.items.setWordWrap(True)
        self.items.verticalScrollBar().valueChanged.connect(
            lambda: self.thumb_timer.start() if self.mode.currentIndex() == 0 else None
        )
        self.items.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.items.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.items.itemClicked.connect(self.item_click)
        self.items.itemActivated.connect(self.item_click)
        aside.addWidget(self.items)
        self.side_actions = QWidget()
        small = row(self.side_actions, 2)
        for key, fun, tip in [
            ("rotate", self.rotate, "Rotate page"),
            ("duplicate", self.duplicate, "Duplicate page"),
            ("merge", self.append, "Append PDFs"),
            ("delete", self.delete, "Delete pages"),
        ]:
            small.addWidget(btn("", key, fun, tip))
        aside.addWidget(self.side_actions)
        split.addWidget(self.rail)
        self.scroll = Scroll()
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setStyleSheet("QScrollArea{background:#dce4e2}")
        self.scroll.scaleAt.connect(self.zoom_at)
        self.scroll.turn.connect(self.turn)
        self.canvas = Canvas(self.scroll)
        self.canvas.gesture.connect(self.gesture)
        self.scroll.setWidget(self.canvas)
        split.addWidget(self.scroll, 1)
        bottom = QWidget(objectName="bottom")
        foot = row(bottom, 12, 8)
        self.active = label("", "active")
        self.hint = label("", "hint")
        self.hint.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.details = label("", "hint")
        foot.addWidget(self.active)
        foot.addWidget(self.hint, 1)
        foot.addWidget(self.details)
        main.addWidget(bottom)
        self.tool("select")

    def error(self, msg):
        QMessageBox.warning(self, NAME, str(msg))

    def ask(self, text):
        return (
            QMessageBox.question(
                self, NAME, text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            == QMessageBox.Yes
        )

    def discard(self):
        if not self.dirty:
            return True
        result = QMessageBox.question(
            self,
            NAME,
            "Save a copy of your changes before closing?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )
        return result == QMessageBox.Discard or (
            result == QMessageBox.Save and self.save()
        )

    def closeEvent(self, event):
        if self.busy or not self.discard():
            event.ignore()
        else:
            event.accept()

    def show_home(self):
        self.thumb_timer.stop()
        self.stack.setCurrentIndex(0)
        self.file.setText("")
        self.setWindowTitle(NAME)
        for w in (self.homebutton, self.savebtn, self.exportbtn):
            w.hide()

    def home(self):
        if not self.discard():
            return
        if self.isFullScreen():
            self.focus_mode()
        self.doc = None
        self.history.clear()
        self.future.clear()
        self.dirty = False
        self.stamp = None
        self.search.clear()
        self.items.clear()
        self.canvas.px = None
        self.show_home()

    def load(self, doc, path=None, protected=False, created=False):
        if not len(doc):
            raise ValueError("The PDF has no pages.")
        if not self.discard():
            return
        self.doc, self.path, self.protected = (
            doc,
            Path(path) if path else None,
            protected,
        )
        self.dirty = created
        self.index = 0
        self.history.clear()
        self.future.clear()
        self.fit = "page"
        self.stamp = None
        self.search.clear()
        self.mode.setCurrentIndex(0)
        self.stack.setCurrentIndex(1)
        for w in (self.homebutton, self.savebtn, self.exportbtn):
            w.show()
        self.tool("select")
        self.refresh()
        self.fit_timer.start(5)
        if doc.get_sigflags() > 0:
            self.hint.setText(
                "Saving a revised copy may invalidate existing digital signatures."
            )

    def blank(self):
        d = pdf.open()
        d.new_page()
        self.load(d)

    def guide(self):
        self.load(eng.guide())

    def open_dialog(self):
        name = QFileDialog.getOpenFileName(self, "Open PDF", "", "PDF files (*.pdf)")[0]
        if name:
            self.open_file(name)

    def open_file(self, name):
        if Path(name).suffix.lower() != ".pdf":
            self.load(eng.image_pdf([name]), created=True)
            return
        doc = pdf.open(stream=Path(name).read_bytes(), filetype="pdf")
        protected = doc.needs_pass or bool(
            doc.metadata and doc.metadata.get("encryption")
        )
        if doc.needs_pass:
            password, ok = QInputDialog.getText(
                self, "Protected PDF", "Opening password", QLineEdit.Password
            )
            if not ok:
                return
            if not doc.authenticate(password):
                raise ValueError("Incorrect password.")
        self.load(doc, name, protected)

    def dragEnterEvent(self, e):
        if (
            not self.busy
            and e.mimeData().hasUrls()
            and all(
                u.isLocalFile()
                and Path(u.toLocalFile()).suffix.lower()
                in (".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff")
                for u in e.mimeData().urls()
            )
        ):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls()]
        if len(paths) == 1:
            self.open_file(paths[0])
        else:
            self.combine(paths)
        e.acceptProposedAction()

    def images(self):
        names = QFileDialog.getOpenFileNames(
            self, "Images to PDF", "", "Images (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )[0]
        if names:
            self.load(eng.image_pdf(names), created=True)

    def combined(self, names):
        d = pdf.open()
        for path in names:
            src = (
                pdf.open(path)
                if Path(path).suffix.lower() == ".pdf"
                else eng.image_pdf([path])
            )
            if src.needs_pass:
                raise ValueError("Open protected PDFs separately.")
            d.insert_pdf(src)
        return d

    def combine(self, names=None):
        names = (
            names
            or QFileDialog.getOpenFileNames(
                self, "Combine PDFs", "", "PDF files (*.pdf)"
            )[0]
        )
        if names:
            self.load(self.combined(names), created=True)

    def append(self):
        names = QFileDialog.getOpenFileNames(
            self, "Append PDFs", "", "PDF files (*.pdf)"
        )[0]
        if not names:
            return
        other = self.combined(names)
        self.modify(lambda: self.doc.insert_pdf(other), len(self.doc))

    def update_title(self):
        name = self.path.name if self.path else "Untitled.pdf"
        title = ("•  " if self.dirty else "") + name
        self.file.setText(title)
        self.file.setToolTip(name)
        self.setWindowTitle(title + "  —  " + NAME)
        self.un.setEnabled(bool(self.history))
        self.re.setEnabled(bool(self.future))

    def refresh(self):
        self.search.clear()
        self.index = min(max(0, self.index), len(self.doc) - 1)
        self.num.blockSignals(True)
        self.num.setRange(1, len(self.doc))
        self.num.blockSignals(False)
        self.count.setText("/ " + str(len(self.doc)))
        self.update_title()
        self.sidebar()
        self.go(self.index, False)

    def snapshot(self):
        return self.doc.tobytes(deflate=True), self.index, self.dirty

    def modify(self, fn, index=None):
        if not self.doc:
            return
        old = self.snapshot()
        try:
            fn()
            if index is not None:
                self.index = index
            self.dirty = True
        except Exception:
            self.restore(old)
            raise
        self.history.append(old)
        self.future.clear()
        while len(self.history) > 1 and (
            len(self.history) > 25 or sum(len(h[0]) for h in self.history) > 130_000_000
        ):
            self.history.pop(0)
        self.refresh()

    def restore(self, state):
        data, self.index, self.dirty = state
        self.doc = pdf.open("pdf", data)
        self.refresh()

    def undo(self):
        if self.doc and self.history:
            self.future.append(self.snapshot())
            self.restore(self.history.pop())

    def redo(self):
        if self.doc and self.future:
            self.history.append(self.snapshot())
            self.restore(self.future.pop())

    def panel(self):
        self.rail.setVisible(self.rail.isHidden())
        if self.rail.isVisible() and self.mode.currentIndex() == 0:
            self.thumb_timer.start()
        self.fit_timer.start(15)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, "choices"):
            narrow = self.width() < 1150
            for k, b in self.choices.items():
                hide = not b.text() or (
                    narrow and k not in ("edit", "text", "highlight")
                )
                b.setToolButtonStyle(
                    Qt.ToolButtonIconOnly if hide else Qt.ToolButtonTextBesideIcon
                )
            self.search.setFixedWidth(134 if self.width() < 1000 else 185)
        if getattr(self, "doc", None) and self.fit:
            self.fit_timer.start(100)

    def go(self, n, top=True):
        if not self.doc or not 0 <= n < len(self.doc):
            return
        self.index = n
        self.num.blockSignals(True)
        self.num.setValue(n + 1)
        self.num.blockSignals(False)
        if self.mode.currentIndex() == 0:
            self.items.setCurrentRow(n)
            self.items.scrollToItem(self.items.item(n))
        self.paint_page()
        if top:
            self.scroll.verticalScrollBar().setValue(0)

    def turn(self, n):
        self.go(self.index + n)

    def paint_page(self):
        if not self.doc:
            return
        page = self.doc[self.index]
        area = page.rect
        vp = self.scroll.viewport()
        if self.fit:
            self.scale = max(0.01, (vp.width() - 48) / area.width)
            if self.fit == "page":
                self.scale = max(
                    0.01, min(self.scale, (vp.height() - 35) / area.height)
                )
        self.scale = min(self.scale, 24000 / max(area.width, area.height))
        self.canvas.hits = [r for i, r in self.hits if i == self.index]
        self.canvas.display(page, self.scale, self.night)
        self.percent.setText(f"{self.scale * 100:.0f}%")
        self.details.setText(
            f"{area.width:.0f} × {area.height:.0f} pt   ·   {page.rotation}°"
        )

    def zoom(self, direction):
        self.zoom_at(1.2**direction, self.scroll.viewport().rect().center())

    def zoom_at(self, factor, center):
        if not self.doc or not math.isfinite(factor) or factor <= 0 or factor == 1:
            return
        area = self.doc[self.index].rect
        limit = min(6, 24000 / max(area.width, area.height))
        scale = min(limit, max(0.06, self.scale * factor))
        if scale == self.scale:
            return
        offset = self.canvas.pos()
        # Keep the same point of the displayed page under the pointer, including
        # when the centered page starts overflowing the viewport.
        x = max(0, min(area.width, (center.x() - offset.x()) / self.scale))
        y = max(0, min(area.height, (center.y() - offset.y()) / self.scale))
        self.fit = None
        self.scale = scale
        self.canvas.resize_page(area, scale)
        self.scroll.horizontalScrollBar().setValue(round(x * scale - center.x()))
        self.scroll.verticalScrollBar().setValue(round(y * scale - center.y()))
        self.percent.setText(f"{scale * 100:.0f}%")
        # Scale the existing bitmap immediately, then re-render once input settles.
        self.fit_timer.start(105)

    def nativeEvent(self, event_type, message):
        if (
            sys.platform == "win32"
            and event_type == b"windows_generic_MSG"
            and getattr(self, "doc", None)
            and not self.busy
        ):
            msg = wintypes.MSG.from_address(int(message))
            # Precision drivers can mark WM_MOUSEWHEEL with MK_CONTROL while
            # the physical Ctrl key is up, so Qt may omit ControlModifier.
            if msg.message == 0x020A and msg.wParam & 0x0008:
                viewport = self.scroll.viewport()
                pos = viewport.mapFromGlobal(QCursor.pos())
                if viewport.isVisible() and viewport.rect().contains(pos):
                    delta = ctypes.c_short(msg.wParam >> 16).value
                    self.scroll.zoom_wheel(delta, pos)
                    return True, 0
        return super().nativeEvent(event_type, message)

    def fit_page(self):
        self.fit = "page"
        self.paint_page()

    def fit_width(self):
        self.fit = "width"
        self.paint_page()

    def invert(self):
        self.night = not self.night
        self.scroll.setStyleSheet(
            "QScrollArea{background:" + ("#202927" if self.night else "#dce4e2") + "}"
        )
        self.paint_page()

    def focus_mode(self):
        if not self.doc:
            return
        if self.isFullScreen():
            self.showNormal()
            self.toolbar.show()
            self.rail.setVisible(self.was_rail)
        else:
            self.was_rail = self.rail.isVisible()
            self.rail.hide()
            self.toolbar.hide()
            self.showFullScreen()
        self.fit_timer.start(100)

    def escape(self):
        if self.isFullScreen():
            self.focus_mode()
        elif self.doc:
            self.search.clear()
            self.tool("select")

    def sidebar(self, *args):
        self.thumb_timer.stop()
        self.items.clear()
        if not self.doc:
            return
        mode = self.mode.currentIndex()
        self.side_actions.setVisible(mode == 0)
        self.items.setIconSize(QSize(106, 135))

        def item(title, n, extra=None):
            a = QListWidgetItem(title)
            a.setData(Qt.UserRole, (n, extra))
            self.items.addItem(a)
            return a

        if mode == 0:
            for i in range(len(self.doc)):
                a = item(str(i + 1), i)
                a.setSizeHint(QSize(154, 152))
            self.items.setCurrentRow(self.index)
            self.thumb_timer.start()
        elif mode == 1:
            for level, title, num in self.doc.get_toc():
                if num > 0:
                    item("  " * (level - 1) + title, num - 1)
        elif mode == 2:
            for p in self.doc:
                for a in p.annots():
                    comment = a.info.get("content", "")
                    item(
                        f"{p.number + 1}  ·  {a.type[1]}\n{comment[:64]}",
                        p.number,
                        a.xref,
                    )
        else:
            for i, (n, r) in enumerate(self.hits):
                item(f"{i + 1}    Page {n + 1}", n, i)
        if not self.items.count():
            item(["", "No outline", "No comments", "No matches"][mode], -1)

    def make_thumbnail(self):
        if not self.doc or not self.rail.isVisible():
            self.thumb_timer.stop()
            return
        first = max(0, self.items.indexAt(self.items.viewport().rect().topLeft()).row())
        for i in [self.index] + list(range(first, min(first + 10, len(self.doc)))):
            a = self.items.item(i)
            if a is None or a.data(Qt.UserRole + 1):
                continue
            a.setData(Qt.UserRole + 1, True)
            p = self.doc[i]
            a.setIcon(QIcon(raster(p, min(180 / p.rect.width, 225 / p.rect.height))))
            return
        self.thumb_timer.stop()

    def item_click(self, a):
        n, detail = a.data(Qt.UserRole)
        if n < 0:
            return
        self.go(n)
        if self.mode.currentIndex() == 2:
            p = self.doc[n]
            ann = p.load_annot(detail)
            box = QMessageBox(self)
            box.setWindowTitle(ann.type[1])
            box.setTextFormat(Qt.PlainText)
            box.setText(ann.info.get("content") or ann.type[1])
            remove = box.addButton("Remove annotation", QMessageBox.DestructiveRole)
            box.addButton(QMessageBox.Close)
            box.exec()
            if box.clickedButton() == remove:
                self.modify(lambda: p.delete_annot(ann))
        elif self.mode.currentIndex() == 3:
            self.jump_hit(detail)

    def focus_search(self):
        if self.doc:
            self.search.setFocus()
            self.search.selectAll()

    def clear_search(self, *args):
        self.query = ""
        self.hits = []
        self.canvas.hits = []
        self.canvas.update()
        if self.mode.currentIndex() == 3:
            self.mode.setCurrentIndex(0)

    def find_next(self):
        term = self.search.text().strip()
        if not self.doc or not term:
            return
        if self.query != term:
            self.query = term
            self.hits = [(p.number, r) for p in self.doc for r in p.search_for(term)]
            self.hit_index = -1
            self.rail.show()
            self.mode.setCurrentIndex(3)
            self.sidebar()
        if not self.hits:
            self.hint.setText("No matches. For a scanned page, try OCR.")
            return
        self.jump_hit((self.hit_index + 1) % len(self.hits))

    def jump_hit(self, idx):
        self.hit_index = idx
        n, r = self.hits[idx]
        self.go(n)
        self.items.setCurrentRow(idx)
        center = self.canvas.visual(r).center()
        self.scroll.ensureVisible(round(center.x()), round(center.y()), 70, 100)
        self.hint.setText(f"Match {idx + 1} of {len(self.hits)}")

    def set_weight(self, value):
        self.canvas.weight = value

    def tool(self, key):
        if key == "sign":
            data = signature(self)
            if not data:
                self.choices[self.canvas.tool].setChecked(True)
                return
            self.stamp = data
        self.choices[key].setChecked(True)
        self.canvas.tool = key
        self.canvas.setCursor(
            Qt.OpenHandCursor
            if key == "pan"
            else Qt.IBeamCursor
            if key in ("edit", "select", "text")
            else Qt.CrossCursor
        )
        self.active.setText(TOOLS[key][0])
        self.hint.setText(TOOLS[key][1])
        self.pen_size.setValue(14 if key == "text" else 2)
        self.pen_size.setEnabled(key in ("ink", "box", "text"))
        self.color.setEnabled(
            key in ("ink", "box", "text", "highlight", "strike", "underline")
        )
        self.set_color(
            QColor(
                "#ffcf28"
                if key == "highlight"
                else "#d64635"
                if key == "strike"
                else "#0d705d"
            )
        )
        self.canvas.update()

    def set_color(self, c):
        self.canvas.color = c
        self.color.setStyleSheet(f"border-bottom: 4px solid {c.name()};")

    def choose_color(self):
        c = QColorDialog.getColor(self.canvas.color, self)
        if c.isValid():
            self.set_color(c)

    def gesture(self, pts):
        page = self.doc[self.index]
        a, b = pts[0], pts[-1]
        rect = pdf.Rect(a, b).normalize()
        key = self.canvas.tool
        color = self.canvas.color.getRgbF()[:3]
        size = self.pen_size.value()
        if key == "edit":
            span = eng.span_at(page, a)
            val, ok = QInputDialog.getText(
                self,
                "Edit text",
                "Replacement  ·  uses a fitted standard font",
                text=span["text"],
            )
            if ok and val != span["text"]:
                self.modify(lambda: eng.replace_span(page, span, val))
            return
        if key == "note":
            val, ok = QInputDialog.getMultiLineText(self, "Add comment", "Note")
            if ok and val.strip():
                self.modify(lambda: page.add_text_annot(a, val))
            return
        if key == "form":
            for field in page.widgets():
                if a in field.rect:
                    self.field(page, field)
                    return
            self.hint.setText(
                "Click a highlighted PDF form field. Use Add text for a flat form."
            )
            return
        if key == "ink":
            if len(pts) < 3:
                return

            def draw():
                ann = page.add_ink_annot([[tuple(p) for p in pts]])
                ann.set_colors(stroke=color)
                ann.set_border(width=size)
                ann.update()

            self.modify(draw)
            return
        if key == "text":
            if rect.width < 5 or rect.height < 5:
                box = page.rect * page.derotation_matrix
                rect = pdf.Rect(
                    a.x, a.y, min(a.x + 300, box.x1), min(a.y + size * 4, box.y1)
                )
            val, ok = QInputDialog.getMultiLineText(
                self, "Add text", f"Text at {size} pt"
            )
            if ok and val.strip():
                self.modify(lambda: eng.new_text(page, rect, val, size, color))
            return
        if key == "select" and rect.width < 4 and rect.height < 4:
            for link in page.get_links():
                if (
                    a * page.rotation_matrix in link["from"]
                    and link.get("kind") == pdf.LINK_GOTO
                ):
                    self.go(link["page"])
                    return
        if key in ("select", "highlight", "underline", "strike"):
            words = [
                w
                for w in page.get_text("words", sort=True)
                if pdf.Rect(w[:4]).intersects(rect) or a in pdf.Rect(w[:4])
            ]
            if not words:
                self.hint.setText(
                    "No selectable words here. Try OCR on a scanned page."
                )
                return
            if key == "select":
                QApplication.clipboard().setText(" ".join(w[4] for w in words))
                self.hint.setText(f"Copied {len(words)} words to the clipboard.")
                self.canvas.hits = [pdf.Rect(w[:4]) for w in words]
                self.canvas.update()
                return

            def markup():
                q = [pdf.Rect(w[:4]).quad for w in words]
                ann = {
                    "highlight": page.add_highlight_annot,
                    "underline": page.add_underline_annot,
                    "strike": page.add_strikeout_annot,
                }[key](q)
                ann.set_colors(stroke=color)
                ann.update()

            self.modify(markup)
            return
        if rect.width < 3 or rect.height < 3:
            self.hint.setText("Drag a larger rectangle on the page.")
            return
        if key == "box":

            def box():
                ann = page.add_rect_annot(rect)
                ann.set_colors(stroke=color)
                ann.set_border(width=size)
                ann.update()

            self.modify(box)
        elif key == "redact":
            if self.ask(
                "Remove text and intersecting graphics in this area? Review the exported page. This does not sanitize metadata, attachments, form fields or other copies."
            ):
                self.modify(lambda: eng.apply_area(page, rect))
        elif key == "crop":
            delta = page.cropbox_position
            self.modify(
                lambda: page.set_cropbox(rect + (delta.x, delta.y, delta.x, delta.y))
            )
        elif key in ("image", "sign"):
            if key == "image":
                name = QFileDialog.getOpenFileName(
                    self, "Place an image", "", "Images (*.png *.jpg *.jpeg)"
                )[0]
                if not name:
                    return
                data = Path(name).read_bytes()
            else:
                data = self.stamp
            self.modify(lambda: eng.picture(page, rect, data))
            self.stamp = None
            self.tool("select")

    def field(self, page, field):
        if field.field_flags & pdf.PDF_FIELD_IS_READ_ONLY:
            raise ValueError("This field is read-only.")
        kind = field.field_type
        name = field.field_label or field.field_name or "Field"
        if kind == pdf.PDF_WIDGET_TYPE_TEXT:
            value, ok = QInputDialog.getMultiLineText(
                self, "Fill form", name, field.field_value or ""
            )
            if not ok:
                return
            if field.text_maxlen and len(value) > field.text_maxlen:
                raise ValueError("Value exceeds field length.")
        elif kind in (pdf.PDF_WIDGET_TYPE_CHECKBOX, pdf.PDF_WIDGET_TYPE_RADIOBUTTON):
            value = field.on_state() if field.field_value != field.on_state() else "Off"
        elif kind in (pdf.PDF_WIDGET_TYPE_COMBOBOX, pdf.PDF_WIDGET_TYPE_LISTBOX):
            value, ok = QInputDialog.getItem(
                self, "Fill form", name, list(field.choice_values or []), 0, False
            )
            if not ok:
                return
        else:
            raise ValueError("This form control is not supported.")

        def update():
            field.field_value = value
            field.update()

        self.modify(update)

    def insert_blank(self):
        r = self.doc[self.index].rect
        self.modify(
            lambda: self.doc.new_page(self.index + 1, width=r.width, height=r.height),
            self.index + 1,
        )

    def duplicate(self):
        self.modify(
            lambda: self.doc.fullcopy_page(
                self.index, to=self.index + 1 if self.index + 1 < len(self.doc) else -1
            ),
            self.index + 1,
        )

    def move(self):
        n, ok = QInputDialog.getInt(
            self,
            "Move current page",
            "New page position",
            self.index + 1,
            1,
            len(self.doc),
        )
        target = n - 1
        if not ok or target == self.index:
            return
        self.modify(
            lambda: self.doc.move_page(
                self.index,
                -1 if n == len(self.doc) else n if target > self.index else target,
            ),
            target,
        )

    def rotate(self):
        p = self.doc[self.index]
        self.modify(lambda: p.set_rotation((p.rotation + 90) % 360))

    def ranges(self, title, allpages=False):
        default = "1-" + str(len(self.doc)) if allpages else str(self.index + 1)
        text, ok = QInputDialog.getText(
            self, title, "Page numbers or ranges  ·  e.g. 1-3, 5", text=default
        )
        return eng.pages(text, len(self.doc)) if ok else []

    def rotate_range(self):
        indexes = self.ranges("Rotate clockwise")
        if indexes:
            self.modify(
                lambda: [
                    self.doc[i].set_rotation((self.doc[i].rotation + 90) % 360)
                    for i in indexes
                ]
            )

    def delete(self):
        indexes = self.ranges("Delete pages")
        if len(indexes) >= len(self.doc):
            raise ValueError("Keep at least one page.")
        if indexes and self.ask(
            f"Delete {len(indexes)} page(s) from the working copy?"
        ):
            self.modify(lambda: self.doc.delete_pages(indexes))

    def watermark(self):
        value, ok = QInputDialog.getText(
            self, "Watermark", "Text on every page", text="DRAFT"
        )
        if not ok or not value.strip():
            return

        def apply():
            for p in self.doc:
                rect = p.rect * p.derotation_matrix
                size = min(
                    66,
                    rect.width * 0.83 / max(1, pdf.get_text_length(value, fontsize=1)),
                )
                p.insert_textbox(
                    (0, rect.height * 0.45, rect.width, rect.height),
                    value,
                    fontsize=size,
                    color=(0.13, 0.31, 0.27),
                    fill_opacity=0.21,
                    align=1,
                )

        self.modify(apply)

    def numbers(self):
        if not self.ask("Add page numbers at the foot of each page?"):
            return

        def number():
            for i, p in enumerate(self.doc):
                r = p.rect
                where = (
                    pdf.Rect(0, r.height - 26, r.width, r.height) * p.derotation_matrix
                )
                p.insert_textbox(
                    where,
                    f"{i + 1} / {len(self.doc)}",
                    align=1,
                    fontsize=9,
                    rotate=p.rotation,
                )

        self.modify(number)

    def metadata(self):
        if self.ask(
            "Clear standard PDF document information and XML metadata? This does not remove comments, attachments or page contents."
        ):
            self.modify(
                lambda: (self.doc.set_metadata({}), self.doc.del_xml_metadata())
            )

    def info(self):
        m = self.doc.metadata
        self.message(
            "Document details",
            f"{len(self.doc)} pages\n{m.get('format', '')}\n\nTitle     {m.get('title') or '—'}\nAuthor     {m.get('author') or '—'}\nCreator     {m.get('creator') or '—'}\n\nAttachments     {self.doc.embfile_count()}",
        )

    def dest(self, suffix, extension):
        folder = (
            self.path.parent
            if self.path
            else Path(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation))
        )
        stem = self.path.stem if self.path else "Untitled"
        name = QFileDialog.getSaveFileName(
            self,
            "Export a copy",
            str(folder / (stem + suffix + "." + extension)),
            f"{extension.upper()} (*.{extension})",
        )[0]
        if not name:
            return None
        path = Path(name)
        if path.suffix.lower() != "." + extension:
            path = path.with_name(path.name + "." + extension)
            if path.exists() and not self.ask("Replace the existing output?"):
                return None
        if self.path and (
            path.resolve() == self.path.resolve()
            or (path.exists() and self.path.exists() and path.samefile(self.path))
        ):
            raise ValueError("Choose a different name to preserve the original.")
        return path

    def save(self, protect=False):
        if not self.doc:
            return False
        return self.save_doc(
            self.doc, "-protected" if protect else "-edited", protect, True
        )

    def save_doc(self, d, suffix, protect=False, main=False):
        if self.protected and not protect:
            protect = not self.ask(
                "This document was encrypted. Export a copy without a password? Choose No to set a new password."
            )
        password = ""
        if protect:
            password, ok = QInputDialog.getText(
                self,
                "Protect copy",
                "New opening password (8–40 characters)",
                QLineEdit.Password,
            )
            if not ok:
                return False
            if not 8 <= len(password) <= 40:
                raise ValueError("Use 8–40 characters.")
            confirm, ok = QInputDialog.getText(
                self, "Protect copy", "Repeat password", QLineEdit.Password
            )
            if not ok:
                return False
            if confirm != password:
                raise ValueError("Passwords do not match.")
        if self.doc.get_sigflags() > 0 and not self.ask(
            "A revised PDF may invalidate digital signatures. Save a separate copy?"
        ):
            return False
        path = self.dest(suffix, "pdf")
        if not path:
            return False
        data = eng.serialize(d, password)
        with pdf.open("pdf", data) as test:
            if test.needs_pass and not test.authenticate(password):
                raise ValueError("Unable to verify the encrypted copy.")
            if len(test) != len(d):
                raise ValueError("Page count changed during export.")
        eng.write_atomic(path, data)
        if main:
            self.dirty = False
            self.history = [(s, n, True) for s, n, _ in self.history]
            self.future = [(s, n, True) for s, n, _ in self.future]
            self.update_title()
        self.hint.setText(f"Saved {path.name}   ·   {len(data) / 1024:,.0f} KB")
        return True

    def quick(self, fn):
        self.open_dialog()
        if self.doc:
            fn()

    def export_ok(self):
        if self.protected and not self.ask(
            "These exports will have no password. Continue?"
        ):
            return False
        if self.doc.get_sigflags() > 0 and not self.ask(
            "These exports may invalidate digital signatures. Continue?"
        ):
            return False
        return True

    def split_pdf(self):
        choices = ["One PDF per page", "Every N pages", "Custom ranges"]
        mode, ok = QInputDialog.getItem(
            self, "Split PDF", "Create separate PDFs", choices, 0, False
        )
        if not ok:
            return
        step, custom = 1, ""
        if mode == choices[1]:
            step, ok = QInputDialog.getInt(
                self,
                "Split PDF",
                "Pages in each file",
                min(2, len(self.doc)),
                1,
                len(self.doc),
            )
        elif mode == choices[2]:
            custom, ok = QInputDialog.getText(
                self, "Split PDF", "One file per range, for example 1-3, 4-6, 7"
            )
            if not custom.strip():
                return
        if not ok or not self.export_ok():
            return
        groups = eng.split_groups(len(self.doc), step, custom)
        path = QFileDialog.getExistingDirectory(
            self, f"Choose a folder for {len(groups)} PDFs"
        )
        if not path:
            return
        stem = (self.path.stem if self.path else "Untitled") + " - split"
        folder = Path(path) / stem
        number = 2
        while folder.exists():
            folder = Path(path) / (stem + " " + str(number))
            number += 1
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            eng.split_files(self.doc, groups, folder)
        finally:
            QApplication.restoreOverrideCursor()
        self.message("Split complete", f"Created {len(groups)} PDF files in\n{folder}")

    def compress(self):
        levels = [
            "Lossless  ·  optimize PDF structure",
            "High quality  ·  180 dpi",
            "Balanced  ·  110 dpi",
            "Smallest  ·  85 dpi",
        ]
        level, ok = QInputDialog.getItem(
            self,
            "Compress PDF",
            "Higher compression can soften images. Text stays selectable.",
            levels,
            2,
            False,
        )
        if not ok or not self.export_ok():
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            current = self.doc.tobytes()
            before = len(current)
            if not self.dirty and self.path and self.path.is_file():
                before = self.path.stat().st_size
            data = eng.compress(self.doc, levels.index(level))
            with pdf.open("pdf", data) as check:
                if len(check) != len(self.doc):
                    raise ValueError("Compression verification failed.")
        finally:
            QApplication.restoreOverrideCursor()
        saved = (1 - len(data) / before) * 100 if before else 0
        summary = f"Input     {before / 1024:,.1f} KB\nOutput     {len(data) / 1024:,.1f} KB\n\n"
        if saved <= 0:
            self.message(
                "Compress PDF",
                summary + "No size savings with this preset. No file was written.",
            )
            return
        if self.ask(summary + f"{saved:.1f}% smaller. Save this copy?"):
            path = self.dest("-compressed", "pdf")
            if path:
                eng.write_atomic(path, data)
                self.hint.setText("Saved " + path.name)

    def extract(self):
        indexes = self.ranges("Extract pages")
        if not indexes:
            return
        out = pdf.open()
        for i in indexes:
            out.insert_pdf(self.doc, from_page=i, to_page=i)
        self.save_doc(out, "-pages")

    def png(self):
        path = self.dest(f"-page-{self.index + 1}", "png")
        if path:
            p = self.doc[self.index]
            eng.write_atomic(
                path, p.get_pixmap(dpi=eng.bounded_dpi(p, 190)).tobytes("png")
            )
            self.hint.setText("Exported " + path.name)

    def txt(self):
        path = self.dest("-text", "txt")
        if path:
            data = "\n\f\n".join(p.get_text(sort=True) for p in self.doc)
            if not data.strip():
                raise ValueError("The document has no readable text. Try OCR.")
            eng.write_atomic(path, data.encode("utf-8"))
            self.hint.setText("Exported " + path.name)

    def ocr(self):
        indexes = self.ranges("English OCR · rasterize selected pages", True)
        if not indexes:
            return
        if not self.ask(
            "Create a searchable copy? Selected pages become images with an English OCR layer. Forms, links and annotations on these pages become flat. Check recognition before relying on it."
        ):
            return
        dlg = QProgressDialog(
            "Recognizing English text…", "Cancel", 0, len(self.doc), self
        )
        dlg.setWindowModality(Qt.ApplicationModal)
        dlg.setMinimumDuration(0)
        self.busy = True

        def progress(i, total):
            dlg.setValue(i)
            QApplication.processEvents()
            return not dlg.wasCanceled()

        try:
            out = eng.ocr_document(self.doc, indexes, eng.ROOT / "tessdata", progress)
        except InterruptedError:
            return
        finally:
            self.busy = False
            dlg.close()
        self.save_doc(out, "-searchable")

    def print_pdf(self):
        if not self.doc:
            return
        printer = QPrinter(QPrinter.HighResolution)
        dialog = QPrintDialog(printer, self)
        dialog.setMinMax(1, len(self.doc))
        if not dialog.exec():
            return
        first = max(1, printer.fromPage())
        last = printer.toPage() or len(self.doc)
        painter = QPainter()
        if not painter.begin(printer):
            raise ValueError("The printer is unavailable.")
        try:
            for i in range(first - 1, last):
                if i != first - 1:
                    printer.newPage()
                p = self.doc[i]
                pix = raster(p, eng.bounded_dpi(p, 240) / 72)
                r = painter.viewport()
                size = pix.size().scaled(r.size(), Qt.KeepAspectRatio)
                painter.drawPixmap(
                    (r.width() - size.width()) // 2,
                    (r.height() - size.height()) // 2,
                    size.width(),
                    size.height(),
                    pix,
                )
        finally:
            painter.end()

    def message(self, title, text):
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setTextFormat(Qt.PlainText)
        box.setText(text)
        box.exec()

    def shortcuts(self):
        self.message(
            "Keyboard shortcuts",
            "Ctrl+O     Open PDF\nCtrl+N     Blank PDF\nCtrl+S     Save a copy\nCtrl+P     Print\nCtrl+W     Close document\nCtrl+Z / Ctrl+Y     Undo / Redo\nCtrl+F / F3     Find / Next result\nTrackpad pinch / Ctrl+wheel     Zoom\nCtrl+0 / Ctrl+1     Fit page / width\nPgUp / PgDown     Previous / Next page\nF11     Focus mode\nEsc     Exit focus or return to Select",
        )

    def about(self):
        self.message(
            "About Quirebolt",
            f"Quirebolt {VERSION}\nA free, offline PDF workspace.\n\nGNU AGPL version 3 · No warranty\nPowered by PyMuPDF, Qt for Python and Tesseract.\n\nSource and notices\ngithub.com/Drazer619/Quirebolt",
        )


def application():
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName(NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    from PySide6.QtGui import QPalette

    palette = app.palette()
    for role, color in [
        (QPalette.Window, "#f2f6f4"),
        (QPalette.Base, "white"),
        (QPalette.Text, "#173c35"),
        (QPalette.WindowText, "#173c35"),
        (QPalette.Button, "#f4f8f7"),
        (QPalette.ButtonText, "#173c35"),
        (QPalette.Highlight, "#18745e"),
        (QPalette.HighlightedText, "white"),
    ]:
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    return app


if __name__ == "__main__":
    app = application()

    def report(kind, value, tb):
        if sys.stderr:
            traceback.print_exception(kind, value, tb)
        box = QMessageBox()
        box.setWindowTitle(NAME)
        box.setIcon(QMessageBox.Warning)
        box.setTextFormat(Qt.PlainText)
        box.setText(str(value) or kind.__name__)
        box.exec()

    sys.excepthook = report
    window = Window()
    if sys.argv[1:] == ["--check"]:
        try:
            from PySide6.QtCore import QPointF
            from PySide6.QtGui import QNativeGestureEvent, QPointingDevice

            window.guide()
            initial = window.scale
            center = QPointF(window.scroll.viewport().rect().center())
            pinch = QNativeGestureEvent(
                Qt.ZoomNativeGesture,
                QPointingDevice.primaryPointingDevice(),
                2,
                center,
                center,
                window.scroll.viewport().mapToGlobal(center),
                0.15,
                QPointF(),
            )
            app.sendEvent(window.canvas, pinch)
            if (
                not math.isclose(window.scale, min(6, initial * 1.15))
                or window.index != 0
            ):
                sys.exit(5)
            window.fit_page()
            window.rotate()
            window.undo()
            check = eng.ocr_document(
                window.doc, [0], eng.ROOT / "tessdata", lambda i, n: True
            )
            if "mark" not in check[0].get_text().lower():
                sys.exit(2)
            if len(eng.split_groups(len(check))) != 2 or not eng.compress(check, 2):
                sys.exit(3)
            with pdf.open(
                "pdf", eng.serialize(window.doc, "test-only-passphrase")
            ) as secured:
                if not secured.authenticate("test-only-passphrase"):
                    sys.exit(4)
        except Exception:
            sys.exit(1)
        sys.exit(0)
    window.showMaximized()
    if len(sys.argv) > 1:
        path = sys.argv[1]
        QTimer.singleShot(0, lambda: window.open_file(path))
    sys.exit(app.exec())
