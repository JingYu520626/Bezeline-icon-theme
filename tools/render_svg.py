import sys, gi, cairo
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
src,dst,size=sys.argv[1],sys.argv[2],int(sys.argv[3])
h=Rsvg.Handle.new_from_file(src)
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,size)
cr=cairo.Context(surf)
vp=Rsvg.Rectangle(); vp.x=0; vp.y=0; vp.width=size; vp.height=size
h.render_document(cr, vp)
surf.write_to_png(dst)
