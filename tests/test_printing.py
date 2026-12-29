"""Exercise Qt printing offscreen without using a physical printer."""
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bin"))
try:
    import clipscape_print
    from PySide6.QtCore import QRectF, QTimer
    from PySide6.QtGui import QImage
    from PySide6.QtPrintSupport import QPrintDialog
    from PySide6.QtWidgets import QToolBar
except ImportError:
    clipscape_print = None


@unittest.skipIf(clipscape_print is None, "optional PySide6 printing support unavailable")
class Printing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = clipscape_print.QApplication([])

    def pdf(self, render):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "clip.pdf")
            printer = clipscape_print.QPrinter()
            printer.setOutputFormat(clipscape_print.QPrinter.PdfFormat)
            printer.setOutputFileName(str(output))
            render(printer)
            return output.read_bytes()

    def test_image_stays_centered_and_proportional(self):
        image = QImage(600, 300, QImage.Format_RGB32)
        image.fill(0xff224466)
        self.assertEqual(clipscape_print.image_rect(image, QRectF(0, 0, 400, 600)),
                         QRectF(0, 200, 400, 200))
        pdf = self.pdf(lambda printer: self.assertTrue(clipscape_print.print_image(image, printer)))
        self.assertIn(b"/Subtype /Image", pdf)
        self.assertEqual(len(re.findall(rb"/Type /Page\b", pdf)), 1)

    def test_long_text_wraps_and_paginates_as_literal_text(self):
        text = ("<b>Literal markup</b> and café\n" + "x" * 240 + "\n") * 150
        document = clipscape_print.text_document(text)
        self.assertEqual(document.toPlainText(), text)
        pdf = self.pdf(document.print_)
        self.assertGreater(len(re.findall(rb"/Type /Page\b", pdf)), 1)

    def test_print_opens_standard_dialog_and_cancel_does_not_repaint(self):
        preview_dialog = clipscape_print.QPrintPreviewDialog
        events = []

        class CancelPreview(preview_dialog):
            def exec(self):
                self.paintRequested.connect(lambda printer: events.append("paint"))

                def try_print():
                    def reject_print():
                        modal = self.findChild(QPrintDialog)
                        if modal and modal.isVisible():
                            events.append("print dialog")
                            modal.reject()
                        else:
                            self.reject()

                    action = next(action for toolbar in self.findChildren(QToolBar)
                                  for action in toolbar.actions() if action.text() == "Print")
                    QTimer.singleShot(0, reject_print)
                    action.trigger()
                    self.reject()

                QTimer.singleShot(0, try_print)
                return super().exec()

        with patch.object(clipscape_print, "QPrintPreviewDialog", CancelPreview):
            self.assertEqual(clipscape_print.preview("A preview to cancel", None), 0)
        self.assertEqual(events, ["paint", "print dialog"])


if __name__ == "__main__":
    unittest.main()
