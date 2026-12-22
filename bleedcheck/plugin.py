from krita import Extension, Krita
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QComboBox, QDialog, QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import checks


def nodes(parents):
    for node in parents:
        if node.visible():
            yield node
            yield from nodes(node.childNodes())


def picture_of(doc):
    ppi = doc.xRes() or doc.resolution() or 72
    texts = []
    for node in nodes(doc.topLevelNodes()):
        if node.type() != "vectorlayer":
            continue
        for shape in node.shapes():
            if "text" in shape.type().lower():
                box = shape.boundingBox()  # in points
                k = ppi / 72
                words = shape.name() if not shape.name().startswith("shape") else ""
                texts.append((box.left() * k, box.top() * k, box.right() * k, box.bottom() * k, words))
    return checks.Picture(doc.width(), doc.height(), ppi, doc.colorModel(), doc.colorDepth(), doc.colorProfile(),
                          lambda x, y, w, h: doc.pixelData(x, y, w, h), texts)


class Window(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bleed Check")
        self.resize(520, 600)
        store = Krita.instance()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(12)

        form = QGridLayout()
        form.setHorizontalSpacing(12)
        self.size = QComboBox()
        for name, w, h in checks.SIZES:
            self.size.addItem(f"{name}  ({checks.number(w)} x {checks.number(h)} mm)", (w, h))
        self.size.addItem("Another size", None)
        self.wide, self.high = QDoubleSpinBox(), QDoubleSpinBox()
        for box, value in ((self.wide, 210), (self.high, 297)):
            box.setRange(5, 5000)
            box.setSuffix(" mm")
            box.setValue(value)
        self.bleed = QComboBox()
        for mm in (0, 2, 3, 5):
            self.bleed.addItem("no bleed" if mm == 0 else f"{mm} mm on each side", mm)
        self.size.setCurrentIndex(min(int(store.readSetting("bleedcheck", "size", "1") or 1), self.size.count() - 1))
        self.bleed.setCurrentIndex(min(int(store.readSetting("bleedcheck", "bleed", "2") or 2), 3))
        own = QHBoxLayout()
        own.addWidget(self.wide)
        own.addWidget(self.high)
        self.own = QWidget()
        self.own.setLayout(own)
        own.setContentsMargins(0, 0, 0, 0)
        form.addWidget(QLabel("Finished print"), 0, 0)
        form.addWidget(self.size, 0, 1)
        form.addWidget(self.own, 1, 1)
        form.addWidget(QLabel("Bleed"), 2, 0)
        form.addWidget(self.bleed, 2, 1)
        form.setColumnStretch(1, 1)
        outer.addLayout(form)

        self.head = QLabel()
        self.head.setWordWrap(True)
        font = self.head.font()
        font.setPointSizeF(font.pointSizeF() * 1.6)
        font.setBold(True)
        self.head.setFont(font)
        outer.addSpacing(6)
        outer.addWidget(self.head)

        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(self.area, 1)

        row = QHBoxLayout()
        self.lines = QPushButton("Show where it is cut")
        self.lines.clicked.connect(self.show_lines)
        again = QPushButton("Check again")
        again.clicked.connect(self.look)
        row.addWidget(self.lines)
        row.addStretch(1)
        row.addWidget(again)
        outer.addLayout(row)

        for signal in (self.size.currentIndexChanged, self.bleed.currentIndexChanged, self.wide.valueChanged, self.high.valueChanged):
            signal.connect(self.look)
        self.look()

    def page(self):
        return self.size.currentData() or (self.wide.value(), self.high.value())

    def look(self, *_):
        self.own.setVisible(self.size.currentData() is None)
        store = Krita.instance()
        store.writeSetting("bleedcheck", "size", str(self.size.currentIndex()))
        store.writeSetting("bleedcheck", "bleed", str(self.bleed.currentIndex()))
        doc = store.activeDocument()
        self.lines.setEnabled(False)
        if doc is None:
            self.head.setText("Open a picture first")
            self.area.setWidget(QWidget())
            return
        picture = picture_of(doc)
        found = checks.check(picture, self.page(), self.bleed.currentData())
        serious = sum(f.serious for f in found)
        self.head.setText("Ready to print" if not found else "Good enough to print, but look at this" if not serious
                          else f"{serious} thing{'s' if serious > 1 else ''} to repair before you print")
        self.lines.setEnabled(bool(self.bleed.currentData()) and not any(f.title == "There is no bleed" or f.kind == "size" for f in found))
        self.fill(found, picture)

    def fill(self, found, picture):
        inside = QWidget()
        rows = QVBoxLayout(inside)
        rows.setContentsMargins(0, 0, 8, 0)
        rows.setSpacing(0)
        if not found:
            text = QLabel(f"{picture.width} x {picture.height} pixels are enough, the size is right, and nothing is left bare at the edge.")
            text.setWordWrap(True)
            rows.addWidget(text)
        for f in found:
            line = QFrame()
            line.setFrameShape(QFrame.HLine)
            line.setFrameShadow(QFrame.Sunken)
            rows.addWidget(line)
            box = QGridLayout()
            box.setContentsMargins(0, 10, 0, 12)
            box.setHorizontalSpacing(12)
            sign = QLabel("Repair" if f.serious else "Look")
            sign.setFixedWidth(58)
            sign.setAlignment(Qt.AlignCenter)
            sign.setStyleSheet("QLabel { background: %s; color: %s; padding: 2px 0; font-weight: bold; }" % (("#b3261e", "#ffffff") if f.serious else ("#e8c15a", "#241c06")))
            title = QLabel(f.title)
            title.setStyleSheet("font-weight: bold;")
            title.setWordWrap(True)
            advice = QLabel(f.advice)
            advice.setWordWrap(True)
            box.addWidget(sign, 0, 0, Qt.AlignTop)
            box.addWidget(title, 0, 1)
            box.addWidget(advice, 1, 1)
            box.setColumnStretch(1, 1)
            rows.addLayout(box)
        rows.addStretch(1)
        self.area.setWidget(inside)

    def show_lines(self):
        doc = Krita.instance().activeDocument()
        if doc is None:
            return
        across, down = checks.cut_lines(picture_of(doc), self.page(), self.bleed.currentData())
        doc.setVerticalGuides([float(x) for x in across])
        doc.setHorizontalGuides([float(y) for y in down])
        doc.setGuidesVisible(True)


class BleedCheck(Extension):
    window = None

    def setup(self):
        pass

    def createActions(self, window):
        window.createAction("bleedcheck", "Bleed Check", "tools/scripts").triggered.connect(self.open)

    def open(self):
        parent = Krita.instance().activeWindow()
        self.window = Window(parent.qwindow() if parent else None)
        self.window.show()
