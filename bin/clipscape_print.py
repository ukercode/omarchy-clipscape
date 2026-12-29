"""Optional Qt printing support, run outside the Omarchy shell."""
from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import QFont, QImageReader, QPainter, QTextDocument, QTextOption
from PySide6.QtPrintSupport import QPrintPreviewDialog, QPrinter
from PySide6.QtWidgets import QApplication


def text_document(text):
    document = QTextDocument()
    document.setDefaultFont(QFont("sans-serif", 11))
    options = document.defaultTextOption()
    options.setWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
    document.setDefaultTextOption(options)
    document.setPlainText(text)
    return document


def image_rect(image, page):
    size = image.size().scaled(page.size().toSize(), Qt.KeepAspectRatio)
    return QRectF((page.width() - size.width()) / 2, (page.height() - size.height()) / 2,
                  size.width(), size.height())


def print_image(image, printer):
    painter = QPainter()
    if not painter.begin(printer):
        return False
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    page = printer.pageRect(QPrinter.DevicePixel)
    painter.drawImage(image_rect(image, page), image)
    return painter.end()


def preview(text, image_path):
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Clipscape+")
    printer = QPrinter(QPrinter.HighResolution)
    printer.setPageMargins(QMarginsF(12, 12, 12, 12))
    printer.setDocName("Clipboard image" if image_path else "Clipboard text")

    if image_path:
        reader = QImageReader(image_path)
        reader.setAutoTransform(True)
        image = reader.read()
        if image.isNull():
            return 1
    else:
        if not text:
            return 1
        document = text_document(text)

    failed = False

    def paint(target):
        nonlocal failed
        if image_path:
            failed = not print_image(image, target)
        else:
            document.print_(target)
            failed = target.printerState() == QPrinter.Error

    dialog = QPrintPreviewDialog(printer)
    dialog.setWindowTitle("Clipscape+ — Print Preview")
    dialog.paintRequested.connect(paint)
    # Qt's Print button opens the printer dialog. Closing the preview prints nothing.
    dialog.exec()
    return 1 if failed else 0
