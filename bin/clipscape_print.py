"""Optional Qt printing support, run outside the Omarchy shell."""
from PySide6.QtCore import QLocale, QMarginsF, QRectF, QSettings, QSignalBlocker, QSizeF, Qt
from PySide6.QtGui import QFont, QImageReader, QPageLayout, QPageSize, QPainter, QTextDocument, QTextOption
from PySide6.QtPrintSupport import QPageSetupDialog, QPrintDialog, QPrintPreviewWidget, QPrinter, QPrinterInfo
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


def page_units():
    return (QPageLayout.Inch if QLocale().measurementSystem() == QLocale.ImperialUSSystem
            else QPageLayout.Millimeter)


def restore_saved_layout(printer, settings):
    saved = settings.value("pageLayout")
    if not isinstance(saved, dict):
        return
    try:
        size = QSizeF(*saved["sizePoints"])
        page_size = next(
            (page for page in QPrinterInfo(printer).supportedPageSizes()
             if page.key() == saved["key"] and page.size(QPageSize.Point) == size),
            QPageSize(size, QPageSize.Point, saved["name"], QPageSize.ExactMatch),
        )
        orientation = QPageLayout.Orientation(saved["orientation"])
        layout = printer.pageLayout()
        layout.setUnits(QPageLayout.Point)
        layout.setPageSize(page_size)
        layout.setOrientation(orientation)
        if page_size.isValid() and layout.setMargins(QMarginsF(*saved["marginsPoints"])):
            layout.setUnits(page_units())
            printer.setPageLayout(layout)
    except (KeyError, TypeError, ValueError, OverflowError):
        pass


class PrintPreview(QDialog):
    def __init__(self, printer, paint, settings=None):
        super().__init__()
        self.printer = printer
        self.settings = settings
        self.default_layout = printer.pageLayout()
        if settings is not None:
            restore_saved_layout(printer, settings)
        self.setWindowTitle("Clipscape+ — Print Preview")
        self.resize(900, 800)

        self.pages = QPrintPreviewWidget(printer)
        self.pages.paintRequested.connect(paint)
        self.pages.fitInView()

        self.orientation = QComboBox()
        self.orientation.addItem("Portrait", QPageLayout.Portrait)
        self.orientation.addItem("Landscape", QPageLayout.Landscape)
        self.sync_orientation()
        self.orientation.currentIndexChanged.connect(self.change_orientation)

        previous = QPushButton("Previous page")
        page_number = QLabel()
        following = QPushButton("Next page")
        def update_navigation():
            current = self.pages.currentPage()
            count = self.pages.pageCount()
            page_number.setText(f"{current} / {count}")
            previous.setEnabled(current > 1)
            following.setEnabled(current < count)

        def step_page(offset):
            self.pages.setCurrentPage(self.pages.currentPage() + offset)
            # Qt does not always emit previewChanged for a programmatic page jump.
            update_navigation()

        previous.clicked.connect(lambda: step_page(-1))
        following.clicked.connect(lambda: step_page(1))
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
        restore = QPushButton("Restore defaults")
        restore.clicked.connect(self.restore_defaults)
        footer.addWidget(restore)
        footer.addStretch()
        footer.addWidget(buttons)

        layout = QVBoxLayout(self)
        layout.addLayout(toolbar)
        layout.addWidget(self.pages, 1)
        layout.addLayout(footer)

    def update_paper_info(self):
        layout = self.printer.pageLayout()
        locale = QLocale()
        units = page_units()
        paper = layout.fullRect(units)
        width = locale.toString(paper.width(), "g", 4)
        height = locale.toString(paper.height(), "g", 4)
        unit = "in" if units == QPageLayout.Inch else "mm"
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

    def save_layout(self):
        if self.settings is None:
            return
        layout = self.printer.pageLayout()
        page_size = layout.pageSize()
        size = page_size.size(QPageSize.Point)
        margins = layout.margins(QPageLayout.Point)
        self.settings.setValue("pageLayout", {
            "key": page_size.key(),
            "name": page_size.name(),
            "sizePoints": [size.width(), size.height()],
            "orientation": layout.orientation().value,
            "marginsPoints": [margins.left(), margins.top(), margins.right(), margins.bottom()],
        })
        self.settings.sync()

    def change_orientation(self):
        self.pages.setOrientation(self.orientation.currentData())
        self.save_layout()

    def restore_defaults(self):
        self.printer.setPageLayout(self.default_layout)
        if self.settings is not None:
            self.settings.remove("pageLayout")
            self.settings.sync()
        self.sync_orientation()
        self.pages.updatePreview()

    def page_setup(self):
        dialog = QPageSetupDialog(self.printer, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.save_layout()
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


def preview(text, image_path, settings_path=None):
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Clipscape+")
    printer = QPrinter(QPrinter.HighResolution)
    printer.setPageMargins(QMarginsF(12, 12, 12, 12))
    layout = printer.pageLayout()
    layout.setUnits(page_units())
    printer.setPageLayout(layout)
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

    settings = QSettings(settings_path, QSettings.IniFormat) if settings_path else None
    PrintPreview(printer, paint, settings).exec()
    return 1 if failed else 0
