"""Run with glyphs run and pass the Pull Handles bundle via --plugins."""

import sys

import objc
from Foundation import NSPoint
from GlyphsApp import CURVE, LINE, OFFCURVE, GSFont, GSFontMaster, GSGlyph, GSNode, GSPath


def check_cancel():
    tool = objc.lookUpClass("VTFPullHandlesTool")
    handle_drag = sys.modules[tool.__module__].HandleDrag
    font = GSFont()
    master = GSFontMaster()
    font.masters.append(master)
    glyph = GSGlyph("a")
    font.glyphs.append(glyph)
    layer = glyph.layers[master.id]
    path = GSPath()
    path.closed = False
    for x, y, kind in [(0, 0, LINE), (80, 120, LINE), (110, 150, OFFCURVE),
                       (140, 180, OFFCURVE), (160, 160, CURVE)]:
        path.nodes.append(GSNode(NSPoint(x, y), type=kind))
    layer.shapes.append(path)
    knot, handle = path.nodes[1], path.nodes[2]
    glyph3 = not hasattr(layer, "temporarilyDisableRounding")
    if glyph3:
        # Keep distinct displayed and unrounded values, even on a whole-unit grid.
        handle._setPosition_precise_(NSPoint(110.5, 150.25), NSPoint(110.4, 150.2))
    precise = tuple(handle.pyobjc_instanceMethods.positionPrecise())

    def outline():
        return [(n.type, tuple(n.position), n.smooth) for n in path.nodes]

    original = outline()
    for single in (True, False):
        drag = handle_drag.at(layer, knot, single=single)
        drag.update(42, 40)
        assert outline() != original
        drag.finish(cancel=True)
        assert outline() == original
        if glyph3:
            assert tuple(handle.pyobjc_instanceMethods.positionPrecise()) == precise
    print("PASS: canceled pulls restore existing handles and adjacent lines")


if __name__ == "__main__":
    check_cancel()
