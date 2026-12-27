import gi, json, subprocess, pathlib, os
gi.require_version('Gio','2.0'); gi.require_version('Gtk','4.0')
from gi.repository import Gio,Gtk
import os
REPO_ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=pathlib.Path(os.environ.get('BEZELINE_WORK', REPO_ROOT.parent / 'Bezeline-work')); (OUT/'source_png').mkdir(exist_ok=True)
t=Gtk.IconTheme.new(); t.set_theme_name('Adwaita')
apps=Gio.AppInfo.get_all(); seen=set(); rows={}
for a in apps:
    if not a.should_show(): continue
    iid=a.get_id(); name=a.get_icon().to_string() if a.get_icon() else ''
    if not name or name in rows: continue
    path=None
    for sz in (256,128,64,512):
        try: info=t.lookup_icon(name,None,sz,1,Gtk.TextDirection.LTR,Gtk.IconLookupFlags(0))
        except Exception: info=None
        if info and info.get_file(): path=info.get_file().get_path(); break
    if not path: print('MISSING',name); continue
    png=OUT/'source_png'/f'{name}.png'
    if path.endswith('.svg'):
        subprocess.run(['python3',str(REPO_ROOT/'tools'/'render_svg.py'),path,str(png),'256'],check=True)
    elif path.endswith('.png'):
        from shutil import copyfile
        # normalize to 256 later with venv; raw copy now w/ different suffix
        raw=OUT/'source_png'/f'{name}.raw'
        copyfile(path,raw); png=raw
    else:
        subprocess.run(['magick',path,'-resize','256x256',str(png)],check=True)
    rows[name]={'apps':[a.get_display_name()],'id':iid,'src':path,'raw':str(png)}
(OUT/'sources.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
print('unique icons',len(rows))
