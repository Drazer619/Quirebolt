"""Page coordinates are unrotated PDF points, view coordinates are Qt pixels."""

import math
from PySide6.QtCore import Qt, QRectF, Signal, QEvent, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QImage, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QWidget,
    QScrollArea,
    QDialog,
    QDialogButtonBox,
    QPushButton,
    QVBoxLayout,
    QLabel,
)
import pymupdf as pdf


def raster(page, scale, night=False):
    area = page.rect
    if area.is_empty or area.is_infinite:
        raise ValueError("Invalid page dimensions.")
    ratio = min(
        scale,
        math.sqrt(18000000 / (area.width * area.height)),
        12000 / max(area.width, area.height),
    )
    pix = page.get_pixmap(
        matrix=pdf.Matrix(ratio, ratio), alpha=False, colorspace=pdf.csRGB
    )
    image = QImage(
        pix.samples_mv, pix.width, pix.height, pix.stride, QImage.Format_RGB888
    ).copy()
    if night:
        image.invertPixels()
    return QPixmap.fromImage(image)


class Scroll(QScrollArea):
    scaleAt = Signal(float, QPointF)
    turn = Signal(int)

    def __init__(self):
        super().__init__()
        self.viewport().grabGesture(Qt.PinchGesture)

    def zoom_wheel(self, delta, position):
        # Keep high-resolution trackpad increments smaller than a mouse notch.
        steps = min(8.0, max(-8.0, delta / 120.0))
        self.scaleAt.emit(1.2**steps, QPointF(position))

    def native_zoom(self, event):
        if event.gestureType() == Qt.ZoomNativeGesture:
            center = self.viewport().mapFromGlobal(event.globalPosition())
            self.scaleAt.emit(1.0 + event.value(), center)
            event.accept()
            return True
        return False

    def viewportEvent(self, event):
        if event.type() == QEvent.NativeGesture and self.native_zoom(event):
            return True
        if event.type() == QEvent.Gesture:
            pinch = event.gesture(Qt.PinchGesture)
            if pinch is not None:
                if pinch.state() not in (Qt.GestureCanceled, Qt.GestureFinished):
                    center = self.viewport().mapFromGlobal(pinch.centerPoint())
                    self.scaleAt.emit(pinch.scaleFactor(), center)
                event.accept(pinch)
                return True
        return super().viewportEvent(event)

    def wheelEvent(self, event):
        dy = event.angleDelta().y()
        if event.modifiers() & Qt.ControlModifier:
            delta = dy or event.pixelDelta().y()
            if delta:
                self.zoom_wheel(delta, event.position())
            event.accept()
        elif dy and not self.verticalScrollBar().maximum():
            self.turn.emit(-1 if dy > 0 else 1)
            event.accept()
        else:
            super().wheelEvent(event)


class Canvas(QWidget):
    gesture = Signal(object)

    def __init__(self, scroll):
        super().__init__()
        self.scroll = scroll
        self.tool = "select"
        self.points = []
        self.hits = []
        self.fields = []
        self.scale = 1
        self.color = QColor("#127962")
        self.weight = 2
        self.px = None
        self.setMouseTracking(True)

    def event(self, event):
        if event.type() == QEvent.NativeGesture and self.scroll.native_zoom(event):
            return True
        return super().event(event)

    def display(self, page, scale, night):
        self.points = []
        self.scale = scale
        self.rotation = page.rotation_matrix
        self.unrotate = page.derotation_matrix
        self.px = raster(page, scale * max(self.devicePixelRatioF(), 1.35), night)
        self.fields = [w.rect for w in page.widgets()]
        self.resize_page(page.rect, scale)

    def resize_page(self, area, scale):
        self.scale = scale
        self.setFixedSize(
            max(1, round(area.width * scale)),
            max(1, round(area.height * scale)),
        )
        self.update()

    def visual(self, r):
        a = r * self.rotation
        return QRectF(
            a.x0 * self.scale,
            a.y0 * self.scale,
            a.width * self.scale,
            a.height * self.scale,
        )

    def point(self, p):
        return (
            pdf.Point(
                min(max(0, p.x()), self.width()) / self.scale,
                min(max(0, p.y()), self.height()) / self.scale,
            )
            * self.unrotate
        )

    def paintEvent(self, event):
        p = QPainter(self)
        if self.px:
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawPixmap(self.rect(), self.px)
        p.setRenderHint(QPainter.Antialiasing)
        for hit in self.hits:
            p.fillRect(self.visual(hit), QColor(255, 178, 0, 99))
        if self.tool == "form":
            for r in self.fields:
                p.fillRect(self.visual(r), QColor(70, 160, 250, 55))
        if self.points:
            c = QColor(self.color)
            p.setPen(
                QPen(
                    c, self.weight * self.scale, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin
                )
            )
            if self.tool == "ink":
                p.drawPolyline(QPolygonF(self.points))
            else:
                area = QRectF(self.points[0], self.points[-1]).normalized()
                if self.tool == "redact":
                    p.fillRect(area, QColor(0, 0, 0, 180))
                elif self.tool == "box":
                    p.drawRect(area)
                else:
                    p.setPen(QPen(QColor("#08785f"), 1, Qt.DashLine))
                    p.fillRect(area, QColor(20, 175, 135, 50))
                    p.drawRect(area)
        p.end()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.origin = e.globalPosition()
        if self.tool == "pan":
            self.setCursor(Qt.ClosedHandCursor)
            self.pan = (
                self.scroll.horizontalScrollBar().value(),
                self.scroll.verticalScrollBar().value(),
            )
        else:
            self.points = [e.position()]

    def mouseMoveEvent(self, e):
        if not e.buttons() & Qt.LeftButton:
            return
        if self.tool == "pan" and hasattr(self, "pan"):
            v = e.globalPosition() - self.origin
            self.scroll.horizontalScrollBar().setValue(round(self.pan[0] - v.x()))
            self.scroll.verticalScrollBar().setValue(round(self.pan[1] - v.y()))
        elif self.points:
            if self.tool == "ink":
                self.points.append(e.position())
            else:
                self.points = [self.points[0], e.position()]
            self.update()

    def mouseReleaseEvent(self, e):
        if self.tool == "pan":
            self.setCursor(Qt.OpenHandCursor)
        if not self.points or e.button() != Qt.LeftButton:
            return
        pts = [self.point(x) for x in self.points + [e.position()]]
        self.points = []
        self.update()
        self.gesture.emit(pts)


class Pad(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(530, 190)
        self.lines = []
        self.setCursor(Qt.CrossCursor)

    def mousePressEvent(self, e):
        self.lines.append([e.position()])

    def mouseMoveEvent(self, e):
        if self.lines:
            self.lines[-1].append(e.position())
            self.update()

    def draw(self, p):
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#173654"), 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for line in self.lines:
            p.drawPolyline(QPolygonF(line))

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), Qt.white)
        self.draw(p)
        p.end()

    def png(self):
        from PySide6.QtCore import QBuffer, QIODevice

        pm = QPixmap(self.size() * 3)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.scale(3, 3)
        self.draw(p)
        p.end()
        b = QBuffer()
        b.open(QIODevice.WriteOnly)
        pm.save(b, "PNG")
        return bytes(b.data())


def signature(parent):
    dialog = QDialog(parent)
    dialog.setWindowTitle("Draw signature")
    layout = QVBoxLayout(dialog)
    layout.addWidget(
        QLabel(
            "Draw here, then drag a box on the page. This creates a visual signature."
        )
    )
    pad = Pad()
    layout.addWidget(pad)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    clear = QPushButton("Clear")
    buttons.addButton(clear, QDialogButtonBox.ResetRole)
    clear.clicked.connect(lambda: (pad.lines.clear(), pad.update()))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    if dialog.exec() and any(len(line) > 1 for line in pad.lines):
        return pad.png()
