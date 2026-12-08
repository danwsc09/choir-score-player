"""Clean an Audiveris MusicXML export for the choir player.
usage: sanitize.py in.mxl out.musicxml "Title" "name1,name2,..." """
import sys,zipfile,re,copy
import xml.etree.ElementTree as ET
src,out,title=sys.argv[1:4]
names=sys.argv[4].split(',') if len(sys.argv)>4 and sys.argv[4] else []
if src.endswith('.mxl'):
    z=zipfile.ZipFile(src)
    n=[f for f in z.namelist() if f.endswith(('.xml','.musicxml')) and not f.startswith('META')][0]
    data=z.read(n)
else: data=open(src,'rb').read()
root=ET.fromstring(data)
# title
w=root.find('work')
if w is None: w=ET.Element('work');root.insert(0,w)
wt=w.find('work-title')
if wt is None: wt=ET.SubElement(w,'work-title')
wt.text=title
for mt in root.findall('movement-title'): root.remove(mt)
cr=root.find('credit')
for c in root.findall('credit'): root.remove(c)
idn=root.find('identification')
if idn is not None:
    for c in idn.findall('creator'): idn.remove(c)
# part names
for i,sp in enumerate(root.find('part-list').findall('score-part')):
    if i<len(names):
        pn=sp.find('part-name'); pn.text=names[i]
        ab=sp.find('part-abbreviation')
        if ab is not None: sp.remove(ab)
removed={'ending':0,'key':0,'words':0}
keep_lyrics = '--no-lyrics' not in sys.argv
for part in root.findall('part'):
    measures=part.findall('measure')
    # drop OCR'd text directions and metronome marks (mostly misread); playback tempo comes from the player
    for m in measures:
        for d in m.findall('direction'):
            dts=d.findall('direction-type')
            if any(dt.find('words') is not None or dt.find('metronome') is not None for dt in dts):
                m.remove(d);removed['words']+=1
        for n in m.findall('note'):
            for ly in n.findall('lyric'):
                t=ly.find('text')
                if not keep_lyrics or t is None: n.remove(ly);continue
                t.text=(t.text or '').replace('*','').strip()
                if not t.text: n.remove(ly)
    # drop endings (Audiveris often mistakes brackets/tuplets for volta endings)
    for m in measures:
        for bl in m.findall('barline'):
            for e in bl.findall('ending'): bl.remove(e);removed['ending']+=1
            if len(bl)==0 and bl.get('location')!='right': m.remove(bl)
    # drop key changes that revert within 2 measures (courtesy accidentals misread as keys)
    keys=[]
    for i,m in enumerate(measures):
        for a in m.findall('attributes'):
            for k in a.findall('key'): keys.append((i,a,k,ET.tostring(k.find('fifths'))))
    prev=None
    for j,(i,a,k,sig) in enumerate(keys):
        nxt=keys[j+1] if j+1<len(keys) else None
        if prev is not None and nxt is not None and nxt[3]==prev and nxt[0]-i<=2 and sig!=prev:
            a.remove(k);removed['key']+=1;continue
        prev=sig
ET.indent(root)
open(out,'w',encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(root,encoding='unicode'))
print(out,removed)
