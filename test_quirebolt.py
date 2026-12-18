import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pymupdf as pdf
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QNativeGestureEvent, QPointingDevice, QWheelEvent
from PySide6.QtWidgets import QPinchGesture, QGestureEvent
from PySide6.QtTest import QTest
import quirebolt as f
import engine as eng


class TestApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = f.application()

    def setUp(self):
        self.w = f.Window()
        self.w.show()
        self.w.guide()
        self.app.processEvents()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.w.dirty = False
        self.w.close()
        self.w.deleteLater()
        self.app.processEvents()
        self.tmp.cleanup()

    def test_trackpad_zoom(self):
        w = self.w
        vp = w.scroll.viewport()
        center = QPointF(vp.rect().center())
        start = w.scale
        for target, delta in [(w.canvas, 0.25), (vp, -0.2)]:
            gesture = QNativeGestureEvent(
                Qt.ZoomNativeGesture,
                QPointingDevice.primaryPointingDevice(),
                2,
                center,
                center,
                vp.mapToGlobal(center),
                delta,
                QPointF(),
            )
            before = w.scale
            self.app.sendEvent(target, gesture)
            self.assertAlmostEqual(w.scale, before * (1 + delta))
        self.assertAlmostEqual(start, w.scale)
        pinch = QPinchGesture()
        pinch.setCenterPoint(vp.mapToGlobal(center))
        pinch.setScaleFactor(1.5)
        self.app.sendEvent(vp, QGestureEvent([pinch]))
        self.assertAlmostEqual(w.scale, start * 1.5)
        self.assertEqual(w.index, 0)
        self.assertFalse(w.dirty)
        self.assertIsNone(w.fit)

    def test_zoom_anchor_and_wheel(self):
        w = self.w
        vp = w.scroll.viewport()
        pos = QPointF(630, 320)
        w.zoom_at(3.5, pos)
        self.app.processEvents()

        def page_pos():
            return (pos - QPointF(w.canvas.pos())) / w.scale

        start = page_pos()
        for pixels, angle in [(0, 12), (15, 0), (0, -120)]:
            event = QWheelEvent(
                pos,
                vp.mapToGlobal(pos),
                QPoint(0, pixels),
                QPoint(0, angle),
                Qt.NoButton,
                Qt.ControlModifier,
                Qt.ScrollUpdate,
                False,
            )
            prev = w.scale
            self.app.sendEvent(vp, event)
            self.assertAlmostEqual(w.scale, prev * 1.2 ** ((angle or pixels) / 120))
        self.assertLess((page_pos() - start).manhattanLength(), 1.6)
        QTest.qWait(180)
        self.assertFalse(w.fit_timer.isActive())
        self.assertLess((page_pos() - start).manhattanLength(), 1.6)
        self.assertEqual(w.index, 0)
        w.fit_page()
        self.assertEqual(w.fit, "page")

    @unittest.skipUnless(os.name == "nt", "Windows precision driver")
    def test_win32_pinch_without_physical_ctrl(self):
        import ctypes
        from ctypes import wintypes

        w = self.w
        vp = w.scroll.viewport()
        event = wintypes.MSG()
        event.message = 0x020A
        event.wParam = (((-60) & 0xFFFF) << 16) | 8
        start = w.scale
        with patch.object(
            f.QCursor, "pos", return_value=vp.mapToGlobal(vp.rect().center())
        ):
            result = w.nativeEvent(b"windows_generic_MSG", ctypes.addressof(event))
        self.assertTrue(result[0])
        self.assertAlmostEqual(w.scale, start * 1.2**-0.5)
        self.assertEqual(w.index, 0)

    def test_normal_wheel_keeps_page_navigation(self):
        w = self.w
        vp = w.scroll.viewport()
        pos = QPointF(420, 300)
        event = QWheelEvent(
            pos,
            vp.mapToGlobal(pos),
            QPoint(),
            QPoint(0, -120),
            Qt.NoButton,
            Qt.NoModifier,
            Qt.NoScrollPhase,
            False,
        )
        self.app.sendEvent(vp, event)
        self.assertEqual(w.index, 1)
        self.assertEqual(w.fit, "page")

    def test_history_and_pages(self):
        w = self.w
        w.rotate()
        self.assertEqual(w.doc[0].rotation, 90)
        w.undo()
        self.assertEqual(w.doc[0].rotation, 0)
        w.redo()
        w.insert_blank()
        w.duplicate()
        self.assertEqual(len(w.doc), 4)
        with patch.object(f.QInputDialog, "getInt", return_value=(1, True)):
            w.move()
        self.assertFalse(w.doc[0].get_text().strip())
        w.ranges = lambda *a: [0, 1]
        w.ask = lambda *a: True
        w.delete()
        self.assertEqual(len(w.doc), 2)

    def test_text(self):
        p = self.w.doc[0]
        s = eng.span_at(p, pdf.Point(100, 100))
        eng.replace_span(p, s, "Hello world")
        eng.new_text(p, pdf.Rect(40, 160, 400, 180), "Another line", 12, (0, 0, 0))
        with pdf.open("pdf", eng.serialize(self.w.doc)) as d:
            text = d[0].get_text()
            self.assertIn("Hello world", text)
            self.assertIn("Another line", text)
            self.assertNotIn("Make a mark", text)

    def test_redaction(self):
        p = self.w.doc[0]
        eng.apply_area(p, pdf.Rect(40, 77, 390, 126))
        with pdf.open("pdf", eng.serialize(self.w.doc)) as d:
            self.assertNotIn("Make a mark", d[0].get_text())
            self.assertIn("practice PDF", d[0].get_text())

    def test_real_mouse(self):
        w = self.w
        w.fit_page()
        w.choices["highlight"].click()
        c = w.canvas
        r = c.visual(w.doc[0].search_for("Make a mark")[0])
        QTest.mousePress(c, Qt.LeftButton, pos=r.topLeft().toPoint())
        QTest.mouseRelease(c, Qt.LeftButton, pos=r.bottomRight().toPoint())
        self.assertTrue(w.dirty)
        self.assertEqual(len(list(w.doc[0].annots())), 1)
        w.mode.setCurrentIndex(2)
        self.assertIn("Highlight", w.items.item(0).text())
        w.undo()
        self.assertFalse(w.dirty)
        for k in ["underline", "strike", "box", "ink"]:
            w.tool(k)
            w.gesture([pdf.Point(50, 92), pdf.Point(70, 106), pdf.Point(100, 111)])
        self.assertEqual(len(list(w.doc[0].annots())), 4)

    def test_search(self):
        w = self.w
        w.search.setText("Organize")
        w.find_next()
        self.assertEqual(w.index, 1)
        self.assertEqual(w.mode.currentIndex(), 3)
        w.search.clear()
        self.assertEqual(w.mode.currentIndex(), 0)

    def test_form(self):
        w = self.w
        w.tool("form")
        with patch.object(
            f.QInputDialog, "getMultiLineText", return_value=("Updated", True)
        ):
            w.gesture([pdf.Point(120, 611)] * 2)
        data = eng.serialize(w.doc)
        with pdf.open("pdf", data) as d:
            page = d[0]
            widget = next(page.widgets())
            self.assertEqual(widget.field_value, "Updated")
            self.assertIn("Updated", page.get_text())
        try:
            from pypdf import PdfReader
        except ImportError:
            return
        reader = PdfReader(io.BytesIO(data))
        self.assertEqual(reader.get_fields()["Practice"]["/V"], "Updated")
        self.assertIn("/N", reader.pages[0]["/Annots"][0].get_object()["/AP"])

    def test_copy_and_encryption(self):
        w = self.w
        src = self.root / "source.pdf"
        src.write_bytes(eng.serialize(w.doc))
        w.open_file(str(src))
        w.rotate()
        w.dest = lambda *a: self.root / "out.pdf"
        self.assertTrue(w.save())
        self.assertEqual(pdf.open(src)[0].rotation, 0)
        self.assertEqual(pdf.open(self.root / "out.pdf")[0].rotation, 90)
        data = eng.serialize(w.doc, "test-only-passphrase")
        with pdf.open("pdf", data) as d:
            self.assertTrue(d.needs_pass)
            self.assertFalse(d.authenticate("wrong"))
            self.assertTrue(d.authenticate("test-only-passphrase"))

    def test_split(self):
        doc = pdf.open()
        for i in range(7):
            doc.new_page().insert_text((20, 80), "Page " + str(i + 1))
        modes = [
            (eng.split_groups(7), [1] * 7),
            (eng.split_groups(7, 3), [3, 3, 1]),
            (eng.split_groups(7, custom="1-2,4,5-7"), [2, 1, 3]),
        ]
        for i, (groups, lens) in enumerate(modes):
            out = self.root / str(i)
            eng.split_files(doc, groups, out)
            paths = sorted(out.glob("*.pdf"))
            self.assertEqual([len(pdf.open(path)) for path in paths], lens)
            for path, group in zip(paths, groups):
                with pdf.open(path) as d:
                    self.assertEqual(
                        [p.get_text().strip() for p in d],
                        ["Page " + str(i + 1) for i in group],
                    )
        with self.assertRaises(ValueError):
            eng.split_groups(7, custom="5-3")
        with self.assertRaises(ValueError):
            eng.pages("1,9", 7)

    def test_compress(self):
        doc = pdf.open()
        p = doc.new_page(width=260, height=310)
        pix = self.w.doc[0].get_pixmap(dpi=220)
        p.insert_image((0, 0, 240, 270), pixmap=pix)
        p.insert_text((30, 294), "Searchable text")
        before = len(doc.tobytes())
        sizes = []
        for level in range(4):
            data = eng.compress(doc, level)
            sizes.append(len(data))
            with pdf.open("pdf", data) as d:
                self.assertIn("Searchable text", d[0].get_text())
                self.assertTrue(d[0].get_images())
                d[0].get_pixmap()
        print("Compression bytes", before, sizes)
        self.assertLess(min(sizes), before)

    def test_ocr(self):
        d = eng.ocr_document(
            self.w.doc, [0], eng.ROOT / "tessdata", lambda i, total: True
        )
        self.assertIn("mark", d[0].get_text().lower())
        self.assertIn("Work with pages", d[1].get_text())

    def test_image_and_merge(self):
        file = self.root / "sample.png"
        self.w.doc[0].get_pixmap().save(file)
        other = self.root / "sample.pdf"
        other.write_bytes(eng.serialize(self.w.doc))
        doc = self.w.combined([str(other), str(file)])
        self.assertEqual(len(doc), 3)
        eng.picture(doc[0], pdf.Rect(15, 15, 55, 55), file.read_bytes())
        self.assertTrue(doc[0].get_images())


if __name__ == "__main__":
    unittest.main()
