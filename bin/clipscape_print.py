"""Optional Qt printing support, run outside the Omarchy shell."""
from PySide6.QtCore import QLocale, QMarginsF, QRectF, QSignalBlocker, Qt
from PySide6.QtGui import QFont, QImageReader, QPageLayout, QPainter, QTextDocument, QTextOption
from PySide6.QtPrintSupport import QPageSetupDialog, QPrintDialog, QPrintPreviewWidget, QPrinter
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
)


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


class PrintPreview(QDialog):
    def __init__(self, printer, paint):
        super().__init__()
        self.printer = printer
        self.setWindowTitle("Clipscape+ — Print Preview")
        self.resize(900, 800)

        self.pages = QPrintPreviewWidget(printer)
        self.pages.paintRequested.connect(paint)
        self.pages.fitInView()

        self.orientation = QComboBox()
        self.orientation.addItem("Portrait", QPageLayout.Portrait)
        self.orientation.addItem("Landscape", QPageLayout.Landscape)
        self.sync_orientation()
        self.orientation.currentIndexChanged.connect(
            lambda: self.pages.setOrientation(self.orientation.currentData()))

        previous = QPushButton("Previous page")
        page_number = QLabel()
        following = QPushButton("Next page")
        previous.clicked.connect(lambda: self.pages.setCurrentPage(self.pages.currentPage() - 1))
        following.clicked.connect(lambda: self.pages.setCurrentPage(self.pages.currentPage() + 1))

        def update_navigation():
            current = self.pages.currentPage()
            count = self.pages.pageCount()
            page_number.setText(f"{current} / {count}")
            previous.setEnabled(current > 1)
            following.setEnabled(current < count)

        self.pages.previewChanged.connect(update_navigation)
        update_navigation()

        zoom_out = QPushButton("−")
        zoom_out.setAccessibleName("Zoom out")
        zoom_out.clicked.connect(lambda: self.pages.zoomOut())
        zoom_in = QPushButton("+")
        zoom_in.setAccessibleName("Zoom in")
        zoom_in.clicked.connect(lambda: self.pages.zoomIn())
        fit = QPushButton("Fit page")
        fit.clicked.connect(self.fit_page)

        page_setup = QPushButton("Page Setup…")
        page_setup.clicked.connect(self.page_setup)

        toolbar = QHBoxLayout()
        toolbar.addWidget(page_setup)
        toolbar.addWidget(self.orientation)
        toolbar.addWidget(zoom_out)
        toolbar.addWidget(zoom_in)
        toolbar.addWidget(fit)
        toolbar.addStretch()
        toolbar.addWidget(previous)
        toolbar.addWidget(page_number)
        toolbar.addWidget(following)

        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        print_button = buttons.addButton("Print…", QDialogButtonBox.ActionRole)
        print_button.clicked.connect(self.choose_printer)
        buttons.rejected.connect(self.reject)

        self.paper_info = QLabel()
        self.paper_info.setTextFormat(Qt.PlainText)
        self.pages.previewChanged.connect(self.update_paper_info)
        self.update_paper_info()
        footer = QHBoxLayout()
        footer.addWidget(self.paper_info)
        footer.addStretch()
        footer.addWidget(buttons)

        layout = QVBoxLayout(self)
        layout.addLayout(toolbar)
        layout.addWidget(self.pages, 1)
        layout.addLayout(footer)

    def update_paper_info(self):
        layout = self.printer.pageLayout()
        locale = QLocale()
        inches = locale.measurementSystem() == QLocale.ImperialUSSystem
        paper = layout.fullRect(QPageLayout.Inch if inches else QPageLayout.Millimeter)
        width = locale.toString(paper.width(), "g", 4)
        height = locale.toString(paper.height(), "g", 4)
        unit = "in" if inches else "mm"
        self.paper_info.setText(f"{layout.pageSize().name()} · {width} × {height} {unit}")

    def fit_page(self):
        current = self.pages.currentPage()
        # Qt skips fitting when the whole page is already visible, even at a
        # reduced zoom. Fit to width first so Fit page can also enlarge it.
        self.pages.fitToWidth()
        self.pages.fitInView()
        if self.pages.currentPage() != current:
            self.pages.setCurrentPage(current)

    def sync_orientation(self):
        with QSignalBlocker(self.orientation):
            self.orientation.setCurrentIndex(
                self.orientation.findData(self.printer.pageLayout().orientation()))

    def page_setup(self):
        dialog = QPageSetupDialog(self.printer, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.sync_orientation()
            self.pages.updatePreview()
        dialog.deleteLater()

    def choose_printer(self):
        print_dialog = QPrintDialog(self.printer, self)
        print_dialog.setWindowTitle("Print — Choose Printer")
        if print_dialog.exec() == QDialog.DialogCode.Accepted:
            self.pages.print_()
            self.accept()
        print_dialog.deleteLater()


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

    PrintPreview(printer, paint).exec()
    return 1 if failed else 0
