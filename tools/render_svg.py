import sys, gi, cairo
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
src,dst,size=sys.argv[1],sys.argv[2],int(sys.argv[3])
height=int(sys.argv[4]) if len(sys.argv)>4 else size
h=Rsvg.Handle.new_from_file(src)
surf=cairo.ImageSurface(cairo.FORMAT_ARGB32,size,height)
cr=cairo.Context(surf)
vp=Rsvg.Rectangle(); vp.x=0; vp.y=0; vp.width=size; vp.height=height
h.render_document(cr, vp)
surf.write_to_png(dst)
