import re,sys,glob,os
import xml.etree.ElementTree as ET
def parse(path):
    tb=ET.TreeBuilder(insert_comments=True)
    p=ET.XMLParser(target=tb)
    p.feed(open(path,encoding='utf-8').read()); root=p.close()
    return root
def groups_of(base):
    root=parse(base+'.musicxml')
    part=root.find('part')
    groups=[[]]
    for m in part.findall('measure'):
        if m.find('print') is not None and m.find('print').get('new-system')=='yes' and groups[-1]:
            groups.append([])
        groups[-1].append(m)
    boxes=[list(map(float,l.split())) for l in open(base+'.txt') if l.strip()]
    if len(boxes)!=len(groups):
        from PIL import Image
        H=Image.open(base+'.png').size[1]
        out=[]
        for g in groups:
            ys=sorted(y for y in ys_of(g))
            if not ys: out.append(None);continue
            my=ys[len(ys)//2]/H
            out.append(min(boxes,key=lambda b:abs(b[2]-my)))
        boxes=out
    return root,groups,boxes
def ys_of(meas):
    out=[]
    for m in meas:
        for n in m.iter('note'):
            for c in n:
                if c.tag is ET.Comment and 'imgpos' in c.text:
                    out.append(int(re.findall(r'\d+',c.text)[1]))
    return out
def xs(meas):
    out=[]
    for m in meas:
        for n in m.iter('note'):
            for c in n:
                if c.tag is ET.Comment and 'imgpos' in c.text:
                    x,y=map(int,re.findall(r'\d+',c.text)[:2]); out.append(x)
    return out
if __name__=='__main__':
    for base in sys.argv[1:]:
        root,g,b=groups_of(base)
        print(base,'groups',len(g),'boxes',len(b))
        for i,(gg) in enumerate(g):
            x=sorted(set(xs(gg)))
            print(' ',i,'meas',len(gg),'box',b[i] if i<len(b) else None,'nx',len(x),x[:12])
