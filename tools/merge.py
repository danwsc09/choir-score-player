import sys,re,copy,json
import xml.etree.ElementTree as ET
sys.path.insert(0,'/tmp/scripts')
from groups import groups_of, xs
D=48
def sim(a,b,tol=7):
    if not a or not b: return 0
    sb=sorted(b)
    import bisect
    def frac(p,q):
        hit=0
        for x in p:
            i=bisect.bisect_left(q,x)
            if any(0<=j<len(q) and abs(q[j]-x)<=tol for j in (i-1,i)): hit+=1
        return hit/len(p)
    return min(frac(a,sb),frac(b,sorted(a)))
import numpy as np
from PIL import Image
def connected(img,a,b):
    if a is None or b is None: return False
    H,W=img.shape
    la=(a[1]-a[3]/2)*W; lb=(b[1]-b[3]/2)*W
    y0=(a[2]+a[4]/2)*H; y1=(b[2]-b[4]/2)*H
    if y1-y0<4: return True
    m=(y1-y0)*0.15
    x0=int(max(0,lb-0.025*W)); x1=int(lb+0.025*W)
    rows=img[int(y0+m):int(y1-m)+1, x0:x1]
    if rows.shape[0]<3: return True
    r5=rows[:, :-4]|rows[:, 1:-3]|rows[:, 2:-2]|rows[:, 3:-1]|rows[:, 4:]
    return r5.mean(axis=0).max()>0.4
def div_of(root):
    d=root.find('.//divisions'); return int(d.text) if d is not None else 1
def systems_for_page(base,log):
    root,groups,boxes=groups_of(base)
    div=div_of(root)
    img=np.asarray(Image.open(base+'.png').convert('L'))<170
    gs=[]
    for i,g in enumerate(groups):
        nst=2 if (i<len(boxes) and boxes[i][0]==1) else 1
        # determine staves actually used
        used={int(s.text) for m in g for s in m.iter('staff')}
        if used and max(used)==2: nst=2
        gs.append({'box':boxes[i] if i<len(boxes) else None,'meas':g,'xs':sorted(set(xs(g))),'nst':nst,'div':div,'page':base})
    systems=[]
    for g in gs:
        if systems:
            prev=systems[-1][-1]
            s=connected(img,prev['box'],g['box'])
            nst=sum(x['nst'] for x in systems[-1])
            if s and nst+g['nst']<=4:
                systems[-1].append(g); log.append(f"{base}: join (sim {s:.2f})"); continue
            log.append(f"{base}: split (sim {s:.2f}, n {len(prev['meas'])}/{len(g['meas'])})")
        systems.append([g])
    return systems
def mlen(meas,div):
    pos=mx=0
    for e in meas:
        if e.tag=='note':
            if e.find('chord') is None and e.find('grace') is None:
                d=e.find('duration'); pos+=int(d.text) if d is not None else 0
        elif e.tag=='backup': pos-=int(e.find('duration').text)
        elif e.tag=='forward': pos+=int(e.find('duration').text)
        mx=max(mx,pos)
    return mx*D/div
def body(meas,div,staffmap):
    """copy notes/backup/forward/direction with scaled durations and remapped staff"""
    out=[]
    for e in meas:
        if e.tag not in('note','backup','forward','direction'):continue
        e=copy.deepcopy(e)
        for d in e.iter('duration'): d.text=str(max(1,round(int(d.text)*D/div)))
        for s in e.iter('staff'): s.text=str(staffmap.get(int(s.text),1))
        if e.tag=='note' and e.find('staff') is None:
            st=ET.SubElement(e,'staff');st.text=str(staffmap.get(1,1))
        stn=e.find('staff')
        ts=int(stn.text) if stn is not None else 1
        for v in e.iter('voice'):
            v.text=str((ts-1)*4+((int(v.text)-1)%4)+1)
        out.append(e)
    return out
def rest(dur,staff,voice):
    n=ET.Element('note');r=ET.SubElement(n,'rest');r.set('measure','yes')
    ET.SubElement(n,'duration').text=str(int(dur));ET.SubElement(n,'voice').text=str(voice);ET.SubElement(n,'staff').text=str(staff)
    return n
def attr_of(meas,tag):
    for a in meas.iter('attributes'):
        for x in a.findall(tag): return x
    return None
def build(pages,title,out,logp):
    log=[];systems=[]
    for p in pages: systems+=systems_for_page(p,log)
    score=ET.Element('score-partwise',version='4.0')
    w=ET.SubElement(score,'work');ET.SubElement(w,'work-title').text=title
    pl=ET.SubElement(score,'part-list')
    names=[('P1','합창 (Choir)'),('P2','피아노 (Piano)')]
    for pid,nm in names:
        sp=ET.SubElement(pl,'score-part',id=pid);ET.SubElement(sp,'part-name').text=nm
    parts={pid:ET.SubElement(score,'part',id=pid) for pid,_ in names}
    state={'P1':{'key':None,'time':None,'clef':{}}, 'P2':{'key':None,'time':None,'clef':{}}}
    mno=0;first=True;warn=0
    G={'key':None,'time':None}
    for si,sysg in enumerate(systems):
        # assign staves: last 2 staves piano, the rest choir
        slots=[]
        for g in sysg:
            for k in range(g['nst']): slots.append((g,k+1))
        tot=len(slots)
        if tot>=4: roles=[('P1',1),('P1',2),('P2',1),('P2',2)]+[None]*(tot-4)
        elif tot==3: roles=[('P1',1),('P2',1),('P2',2)]
        elif tot==2: roles=[('P2',1),('P2',2)]
        else: roles=[('P2',1)]
        assign={}  # group id -> {part: staffmap}
        for (g,k),r in zip(slots,roles):
            if r is None: continue
            assign.setdefault(id(g),{}).setdefault(r[0],{})[k]=r[1]
        nmeas=max(len(g['meas']) for g in sysg)
        if len({len(g['meas']) for g in sysg})>1:
            warn+=1;log.append(f"system {si} measure count mismatch {[len(g['meas']) for g in sysg]}")
        if sysg[0]['page']!=getattr(build,'lastpage',None): log.append(f"PAGE {sysg[0]['page']} starts at measure {mno+1}");build.lastpage=sysg[0]['page']
        for j in range(nmeas):
            mno+=1
            # measure length = max over groups
            L=0
            for g in sysg:
                if j<len(g['meas']): L=max(L,mlen(g['meas'][j],g['div']))
            if L<=0: L=4*D
            for pid in ('P1','P2'):
                m=ET.SubElement(parts[pid],'measure',number=str(mno))
                if j==0 and si>0 and pid=='P1': ET.SubElement(m,'print').set('new-system','yes')
                srcs=[(g,assign[id(g)][pid]) for g in sysg if id(g) in assign and pid in assign[id(g)] and j<len(g['meas'])]
                # attributes
                a=ET.Element('attributes');need=False
                if first: ET.SubElement(a,'divisions').text=str(D);need=True
                key=None;time=None
                for g in sysg:
                    if j<len(g['meas']):
                        key=key if key is not None else attr_of(g['meas'][j],'key')
                        time=time if time is not None else attr_of(g['meas'][j],'time')
                if key is not None: G['key']=key
                if time is not None: G['time']=time
                st=state[pid]
                if G['key'] is not None and ET.tostring(G['key'])!=st['key']: a.append(copy.deepcopy(G['key']));st['key']=ET.tostring(G['key']);need=True
                if G['time'] is not None and ET.tostring(G['time'])!=st['time']: a.append(copy.deepcopy(G['time']));st['time']=ET.tostring(G['time']);need=True
                if first: ET.SubElement(a,'staves').text='2'
                for g,smap in srcs:
                    for at in g['meas'][j].iter('attributes'):
                        for c in at.findall('clef'):
                            n=int(c.get('number','1'))
                            if n in smap:
                                c2=copy.deepcopy(c);c2.set('number',str(smap[n]))
                                sig=ET.tostring(c2)
                                if st['clef'].get(smap[n])!=sig: a.append(c2);st['clef'][smap[n]]=sig;need=True
                for sn in (1,2):
                    if sn not in st['clef']:
                        c=ET.SubElement(a,'clef',number=str(sn));ET.SubElement(c,'sign').text='G' if sn==1 else 'F';ET.SubElement(c,'line').text='2' if sn==1 else '4'
                        st['clef'][sn]=ET.tostring(c);need=True
                if need:
                    # order: divisions,key,time,staves,clef
                    order={'divisions':0,'key':1,'time':2,'staves':3,'clef':4}
                    kids=sorted(list(a),key=lambda e:order.get(e.tag,9))
                    for k in list(a):a.remove(k)
                    for k in kids:a.append(k)
                    m.append(a)
                covered=set()
                pos=0
                for g,smap in srcs:
                    meas=g['meas'][j]
                    els=body(meas,g['div'],smap)
                    # keep only elements for staves mapped
                    if not els: continue
                    if pos>0:
                        b=ET.SubElement(m,'backup');ET.SubElement(b,'duration').text=str(int(pos))
                    for e in els:m.append(e)
                    pos=mlen(els,D)
                    covered|=set(smap.values())
                for sn in (1,2):
                    if sn not in covered:
                        if pos>0:
                            b=ET.SubElement(m,'backup');ET.SubElement(b,'duration').text=str(int(pos))
                        m.append(rest(L,sn,1 if sn==1 else 5));pos=L
            first=False
    ET.indent(score)
    open(out,'w',encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(score,encoding='unicode'))
    open(logp,'w').write('\n'.join(log))
    print(out,'measures',mno,'systems',len(systems),'warn',warn)
if __name__=='__main__':
    a=sys.argv
    build(a[4:],a[1],a[2],a[3])
