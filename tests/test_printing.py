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
    from PySide6.QtCore import QLocale, QMarginsF, QRectF, QSettings, QTimer
    from PySide6.QtGui import QImage, QPageLayout, QPageSize
    from PySide6.QtPrintSupport import QPageSetupDialog, QPrintDialog
    from PySide6.QtWidgets import QComboBox, QDialog, QPushButton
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
        preview_dialog = clipscape_print.PrintPreview
        events = []

        class CancelPreview(preview_dialog):
            def exec(self):
                def try_print():
                    def reject_print():
                        modal = self.findChild(QPrintDialog)
                        if modal and modal.isVisible():
                            events.append("print dialog")
                            modal.reject()

                    buttons = {button.text().replace("&", ""): button
                               for button in self.findChildren(QPushButton)}
                    print_button = buttons.get("Print…")
                    cancel_button = buttons.get("Cancel")
                    if not (print_button and print_button.isVisible()
                            and cancel_button and cancel_button.isVisible()):
                        self.reject()
                        return
                    events.append("visible buttons")
                    QTimer.singleShot(0, reject_print)
                    print_button.click()
                    if self.isVisible():
                        events.append("back to preview")
                        cancel_button.click()

                self.pages.paintRequested.connect(lambda printer: events.append("paint"))
                QTimer.singleShot(0, try_print)
                return super().exec()

        with patch.object(clipscape_print, "PrintPreview", CancelPreview):
            self.assertEqual(clipscape_print.preview("A preview to cancel", None), 0)
        self.assertEqual(events, ["paint", "visible buttons", "print dialog", "back to preview"])

    def test_accepted_print_dialog_writes_pdf(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "printed.pdf")
            printer = clipscape_print.QPrinter()
            document = clipscape_print.text_document("Print this clip")
            preview = clipscape_print.PrintPreview(printer, document.print_)

            class ChoosePdf(QPrintDialog):
                def exec(self):
                    printer.setOutputFormat(clipscape_print.QPrinter.PdfFormat)
                    printer.setOutputFileName(str(output))
                    return QDialog.DialogCode.Accepted

            with patch.object(clipscape_print, "QPrintDialog", ChoosePdf):
                preview.choose_printer()
            self.assertEqual(preview.result(), QDialog.DialogCode.Accepted)
            self.assertTrue(output.read_bytes().startswith(b"%PDF"))

    def test_fit_page_resets_zoom_in_both_directions(self):
        printer = clipscape_print.QPrinter()
        document = clipscape_print.text_document("Fit this page")
        preview = clipscape_print.PrintPreview(printer, document.print_)
        self.addCleanup(preview.close)
        preview.show()
        self.app.processEvents()
        fit = next(button for button in preview.findChildren(QPushButton) if button.text() == "Fit page")
        for orientation in (QPageLayout.Portrait, QPageLayout.Landscape):
            preview.orientation.setCurrentIndex(preview.orientation.findData(orientation))
            self.app.processEvents()
            fit.click()
            fitted = preview.pages.zoomFactor()
            for multiplier in (0.5, 2):
                with self.subTest(orientation=orientation, multiplier=multiplier):
                    preview.pages.setZoomFactor(fitted * multiplier)
                    self.app.processEvents()
                    fit.click()
                    self.app.processEvents()
                    self.assertAlmostEqual(preview.pages.zoomFactor(), fitted, delta=fitted * 0.02)

    def test_page_setup_updates_preview_only_when_accepted(self):
        printer = clipscape_print.QPrinter()
        printer.setOutputFormat(clipscape_print.QPrinter.PdfFormat)
        printer.setPageSize(QPageSize(QPageSize.A4))
        printer.setPageOrientation(QPageLayout.Portrait)
        document = clipscape_print.text_document("Update this page")
        preview = clipscape_print.PrintPreview(printer, document.print_)
        self.addCleanup(preview.close)
        layouts = []
        preview.pages.paintRequested.connect(lambda target: layouts.append(target.pageLayout()))
        preview.show()
        self.assertEqual(len(layouts), 1)

        class ChoosePage(QPageSetupDialog):
            def exec(self):
                printer.setPageSize(QPageSize(QPageSize.A5))
                printer.setPageOrientation(QPageLayout.Landscape)
                return QDialog.DialogCode.Accepted

        with patch.object(clipscape_print, "QPageSetupDialog", ChoosePage):
            preview.page_setup()
        self.assertEqual(len(layouts), 2)
        self.assertEqual(layouts[-1].pageSize().id(), QPageSize.A5)
        self.assertEqual(layouts[-1].orientation(), QPageLayout.Landscape)
        self.assertEqual(preview.orientation.currentData(), QPageLayout.Landscape)

        def cancel_setup():
            dialog = self.app.activeModalWidget()
            if isinstance(dialog, QPageSetupDialog):
                dialog.reject()

        QTimer.singleShot(0, cancel_setup)
        preview.page_setup()
        self.assertEqual(len(layouts), 2)
        self.assertEqual(printer.pageLayout(), layouts[-1])

    def test_paper_size_selected_in_qt_dialog_is_shown_in_preview(self):
        printer = clipscape_print.QPrinter()
        printer.setOutputFormat(clipscape_print.QPrinter.PdfFormat)
        printer.setPageSize(QPageSize(QPageSize.Letter))
        document = clipscape_print.text_document("Change the paper size")
        preview = clipscape_print.PrintPreview(printer, document.print_)
        self.addCleanup(preview.close)
        preview.show()
        self.assertIn("Letter", preview.paper_info.text())

        def select_a5():
            dialog = self.app.activeModalWidget()
            combo = dialog.findChild(QComboBox, "pageSizeCombo")
            index = combo.findText("A5") if combo is not None else -1
            if index < 0:
                dialog.reject()
                return
            combo.setCurrentIndex(index)
            dialog.accept()

        QTimer.singleShot(0, select_a5)
        preview.page_setup()
        self.assertEqual(printer.pageLayout().pageSize().id(), QPageSize.A5)
        self.assertIn("A5", preview.paper_info.text())

    def test_navigation_updates_both_buttons_after_page_jump(self):
        printer = clipscape_print.QPrinter()
        printer.setOutputFormat(clipscape_print.QPrinter.PdfFormat)
        printer.setPageSize(QPageSize(QPageSize.Letter))
        document = clipscape_print.text_document("\n".join(f"Line {n}" for n in range(1, 65)))
        preview = clipscape_print.PrintPreview(printer, document.print_)
        self.addCleanup(preview.close)
        preview.show()
        self.app.processEvents()
        buttons = {button.text(): button for button in preview.findChildren(QPushButton)}
        previous, following = buttons["Previous page"], buttons["Next page"]
        self.assertEqual(preview.pages.pageCount(), 2)
        self.assertFalse(previous.isEnabled())
        self.assertTrue(following.isEnabled())
        following.click()
        self.assertEqual(preview.pages.currentPage(), 2)
        self.assertTrue(previous.isEnabled())
        self.assertFalse(following.isEnabled())
        previous.click()
        self.assertEqual(preview.pages.currentPage(), 1)
        self.assertFalse(previous.isEnabled())
        self.assertTrue(following.isEnabled())

    def test_layout_is_saved_across_previews_and_restore_clears_it(self):
        locale = QLocale()
        QLocale.setDefault(QLocale("en_US"))
        self.addCleanup(QLocale.setDefault, locale)
        document = clipscape_print.text_document("Remember my page settings")

        def make_printer():
            printer = clipscape_print.QPrinter()
            printer.setOutputFormat(clipscape_print.QPrinter.PdfFormat)
            printer.setPageSize(QPageSize(QPageSize.Letter))
            printer.setPageOrientation(QPageLayout.Portrait)
            printer.setPageMargins(QMarginsF(12, 12, 12, 12), QPageLayout.Millimeter)
            return printer

        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory, "print-layout.ini"))
            printer = make_printer()
            preview = clipscape_print.PrintPreview(printer, document.print_, QSettings(path, QSettings.IniFormat))

            class ChoosePage(QPageSetupDialog):
                def exec(self):
                    printer.setPageSize(QPageSize(QPageSize.Legal))
                    printer.setPageOrientation(QPageLayout.Landscape)
                    printer.setPageMargins(QMarginsF(0.5, 0.75, 1, 1.25), QPageLayout.Inch)
                    return QDialog.DialogCode.Accepted

            with patch.object(clipscape_print, "QPageSetupDialog", ChoosePage):
                preview.page_setup()
            expected = printer.pageLayout()
            second_printer = make_printer()
            second = clipscape_print.PrintPreview(second_printer, document.print_, QSettings(path, QSettings.IniFormat))
            self.assertTrue(second_printer.pageLayout().isEquivalentTo(expected))
            self.assertEqual(second_printer.pageLayout().units(), QPageLayout.Inch)
            self.assertIn("14 × 8.5 in", second.paper_info.text())
            restore = next(button for button in second.findChildren(QPushButton)
                           if button.text() == "Restore defaults")
            restore.click()
            self.assertTrue(second_printer.pageLayout().isEquivalentTo(make_printer().pageLayout()))
            self.assertFalse(QSettings(path, QSettings.IniFormat).contains("pageLayout"))


if __name__ == "__main__":
    unittest.main()
