import os, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
pen = TTGlyphPen(None); pen.moveTo((0, 0)); pen.lineTo((0, 700)); pen.lineTo((500, 700)); pen.lineTo((500, 0)); pen.closePath()
g = pen.glyph(); fb = FontBuilder(1000, isTTF=True); names = [".notdef", "A"]
fb.setupGlyphOrder(names); fb.setupCharacterMap({65: "A"}); fb.setupGlyf({n: g for n in names})
fb.setupHorizontalMetrics({n: (600, 0) for n in names}); fb.setupHorizontalHeader(ascent=800, descent=-200)
fb.setupNameTable({"familyName": "LuShop", "styleName": "Regular"}); fb.setupOS2(); fb.setupPost()
os.makedirs(os.path.dirname(sys.argv[1]), exist_ok=True); fb.save(sys.argv[1])
