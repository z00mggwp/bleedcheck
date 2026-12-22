from krita import Krita

from .plugin import BleedCheck

Krita.instance().addExtension(BleedCheck(Krita.instance()))
