"""Only for the test: a second plugin that opens a picture in the real Krita, uses Bleed Check, and takes pictures."""
import os
import traceback

from krita import Extension, InfoObject, Krita
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication, QDialog, QPushButton

OUT = os.environ.get("BLEEDCHECK_OUT", "/tmp")


def say(text):
    with open(os.path.join(OUT, "found.txt"), "a") as f:
        f.write(text + "\n")


def shot(name):
    QApplication.processEvents()
    QApplication.primaryScreen().grabWindow(0).save(os.path.join(OUT, name))


class Autoplay(Extension):
    def setup(self):
        pass

    def createActions(self, window):
        QTimer.singleShot(8000, self.safely(self.open))

    def safely(self, step):
        def run():
            try:
                step()
            except Exception:
                say(traceback.format_exc())
                os._exit(1)
        return run

    def open(self):
        for w in QApplication.topLevelWidgets():
            if isinstance(w, QDialog):
                w.close()
        app = Krita.instance()
        doc = app.openDocument(os.path.join(OUT, "example.png"))
        app.activeWindow().addView(doc)
        self.doc = doc
        QTimer.singleShot(4000, self.safely(self.check))

    def check(self):
        app = Krita.instance()
        say(f"picture {self.doc.width()} x {self.doc.height()} at {self.doc.xRes():.0f}, {self.doc.colorModel()} {self.doc.colorDepth()}")
        app.action("bleedcheck").trigger()
        self.window = next(w for w in QApplication.topLevelWidgets() if w.windowTitle() == "Bleed Check")
        self.window.move(860, 120)
        self.window.size.setCurrentIndex(next(i for i in range(self.window.size.count()) if self.window.size.itemText(i).startswith("A6")))
        self.window.bleed.setCurrentIndex(2)
        QTimer.singleShot(1500, self.safely(self.report))

    def report(self):
        from bleedcheck import checks, plugin
        for f in checks.check(plugin.picture_of(self.doc), self.window.page(), 3):
            say(f"{'repair' if f.serious else 'look'} | {f.title}")
        next(b for b in self.window.findChildren(QPushButton) if b.text().startswith("Show")).click()
        say(f"cut at {self.doc.verticalGuides()} {self.doc.horizontalGuides()}")
        QTimer.singleShot(1500, self.safely(self.better))

    def better(self):
        shot("window.png")
        # Now with paint up to the edge and a filled layer under it
        layer = self.doc.createNode("under", "paintlayer")
        w, h = self.doc.width(), self.doc.height()
        layer.setPixelData(bytes((150, 120, 60, 255)) * (w * h), 0, 0, w, h)
        self.doc.rootNode().addChildNode(layer, self.doc.topLevelNodes()[0])
        self.doc.refreshProjection()
        QTimer.singleShot(3000, self.safely(self.end))

    def end(self):
        self.window.look()
        say("then: " + self.window.head.text())
        shot("ready.png")
        # CMYK as well
        self.doc.setColorSpace("CMYKA", "U8", Krita.instance().profiles("CMYKA", "U8")[0])
        self.doc.refreshProjection()
        self.doc.waitForDone()
        self.window.look()
        say(f"{self.doc.colorModel()}: " + self.window.head.text())
        os._exit(0)


Krita.instance().addExtension(Autoplay(Krita.instance()))
