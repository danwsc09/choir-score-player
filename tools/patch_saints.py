"""Fill in the staves homr missed in Swingin' With the Saints (read by hand from the PDF).
XML measure numbers are PDF measure + 1 (m28-41 = PDF 27-40) and PDF + 11 (m132-143 = PDF 121-132).
usage: patch_saints.py in.musicxml out.musicxml"""
import sys, copy
import xml.etree.ElementTree as ET

STEPS = 'CDEFGAB'
TYPES = {192: ('whole', 0), 144: ('half', 1), 96: ('half', 0), 72: ('quarter', 1), 48: ('quarter', 0),
         36: ('eighth', 1), 24: ('eighth', 0), 64: ('half', 0)}

def parse(path):
    tb = ET.TreeBuilder(insert_comments=True)
    p = ET.XMLParser(target=tb)
    p.feed(open(path, encoding='utf-8').read())
    return p.close()

def pitch_of(s, key_alts):
    # 'Eb3', 'D#3', 'Cn4' (n = natural), 'G2' -> key default
    step = s[0]; rest = s[1:]
    if rest[0] in 'b#n':
        acc = rest[0]; octv = int(rest[1:])
        alter = {'b': -1, '#': 1, 'n': 0}[acc]
    else:
        octv = int(rest); alter = key_alts.get(step, 0)
    return step, alter, octv

KEY_E = {'F': 1, 'C': 1, 'G': 1, 'D': 1}
KEY_F = {'B': -1}
KEY_AB = {'B': -1, 'E': -1, 'A': -1, 'D': -1}

def note_el(p, dur, staff, voice, key, chord=False, tie=None, tuplet=None, typ=None):
    n = ET.Element('note')
    if chord: ET.SubElement(n, 'chord')
    if p is None:
        ET.SubElement(n, 'rest')
    else:
        step, alter, octv = pitch_of(p, key)
        pe = ET.SubElement(n, 'pitch')
        ET.SubElement(pe, 'step').text = step
        if alter: ET.SubElement(pe, 'alter').text = str(alter)
        ET.SubElement(pe, 'octave').text = str(octv)
    ET.SubElement(n, 'duration').text = str(dur)
    if tie:
        for t in tie.split(','): ET.SubElement(n, 'tie').set('type', t)
    ET.SubElement(n, 'voice').text = str(voice)
    t, dots = typ if typ else TYPES[dur]
    ET.SubElement(n, 'type').text = t
    for _ in range(dots): ET.SubElement(n, 'dot')
    if tuplet:
        tm = ET.SubElement(n, 'time-modification')
        ET.SubElement(tm, 'actual-notes').text = '3'; ET.SubElement(tm, 'normal-notes').text = '2'
    ET.SubElement(n, 'staff').text = str(staff)
    nots = None
    if tie:
        nots = ET.SubElement(n, 'notations')
        for t2 in tie.split(','): ET.SubElement(nots, 'tied').set('type', t2)
    if tuplet in ('start', 'stop'):
        if nots is None: nots = ET.SubElement(n, 'notations')
        ET.SubElement(nots, 'tuplet').set('type', tuplet)
    return n

def events(spec, key, staff, voice):
    """spec: list of (pitches|None, dur[, opts]) -> note elements"""
    out = []
    for ev in spec:
        ps, dur = ev[0], ev[1]
        opt = ev[2] if len(ev) > 2 else {}
        if ps is None:
            out.append(note_el(None, dur, staff, voice, key, typ=opt.get('typ'))); continue
        if isinstance(ps, str): ps = [ps]
        for i, p in enumerate(ps):
            out.append(note_el(p, dur, staff, voice, key, chord=i > 0, tie=opt.get('tie'),
                               tuplet=opt.get('tuplet'), typ=opt.get('typ')))
    return out

def q(*ps): return [(p, 48) for p in ps]
TRIP = ('half', 0)

LH = {  # piano left hand, P2 staff 2
    28: (KEY_E, q('E3', 'D#3', 'C#3', 'B2')),
    29: (KEY_E, q('A2', 'G#2', 'F#2', 'E2')),
    30: (KEY_E, q('Cn2', 'Dn2', 'E2', 'Fn2')),
    31: (KEY_E, q('Gn2', 'A2', 'Bb2', 'Cn3')),
    32: (KEY_F, q('F3', 'E3', 'D3', 'C3')),
    33: (KEY_F, q('Bb2', 'A2', 'G2', 'F2')),
    34: (KEY_F, [('Bb2', 192)]),
    35: (KEY_F, [('C3', 192)]),
    36: (KEY_F, [(['F2', 'C3'], 96), (['G2', 'F3'], 96)]),
    37: (KEY_F, [(['A2', 'G3'], 96), (['Ab2', 'Gb3'], 96)]),
    38: (KEY_F, [('G2', 192)]),  # + upper voice below
    39: (KEY_F, [(['C3', 'F3', 'Bb3'], 96), (['C3', 'En3', 'Bb3'], 96)]),
    40: (KEY_F, q('F2', 'G2', 'A2', 'Bb2')),
    41: (KEY_F, q('C3', 'D3', 'Eb3', 'F3')),
    132: (KEY_AB, [(None, 96), (['Eb2', 'Eb3'], 48), (None, 48)]),
    133: (KEY_AB, [(None, 96), (['Dn2', 'Dn3'], 48), (None, 48)]),
    134: (KEY_AB, [(None, 96), (['Bb1', 'Bb2'], 48), (None, 48)]),
    135: (KEY_AB, [(None, 96), (['Eb2', 'Eb3'], 48), (None, 48)]),
    136: (KEY_AB, q('Ab2', 'Gb3', 'Ab2', 'Gb3')),
    137: (KEY_AB, q('Ab2', 'Gb3', 'Ab2', 'Gb3')),
    138: (KEY_AB, q('Db2', 'Db3', 'Eb2', 'Db3')),
    139: (KEY_AB, q('F2', 'Db3', 'Db2', 'Db3')),
    140: (KEY_AB, q('C2', 'C3', 'Bn1', 'Bn2')),
    141: (KEY_AB, q('Bb1', 'Bb2', 'Eb2', 'Eb3')),
    142: (KEY_AB, [(['Ab2', 'Ab3'], 24), (None, 24), (None, 48), (None, 96)]),
    143: (KEY_AB, [(None, 96), (['C2', 'C3'], 24), (None, 24), (None, 48)]),
}
LH38_UPPER = [(None, 48), (['F3', 'Bb3'], 48, {'tie': 'start'}), (['F3', 'Bb3'], 24, {'tie': 'stop'}),
              (['F3', 'Bb3'], 72)]

TIE4 = lambda i: {'tie': ['start', 'stop,start', 'stop,start', 'stop'][i]}
TB = {  # choir tenor/bass, P1 staff 2
    32: (KEY_F, [('F3', 48), (None, 48), (None, 96)]),
    33: (KEY_F, [(None, 96), ('A3', 96)]),
    34: (KEY_F, [('F3', 96), ('F3', 96)]),
    35: (KEY_F, [('D3', 48), ('C3', 48), (None, 96)]),
    36: (KEY_F, [(None, 48), ('C3', 24), ('D3', 24), ('F3', 48), ('G3', 48)]),
    37: (KEY_F, [('A3', 64, {'tuplet': 'start', 'typ': TRIP}), ('C4', 64, {'tuplet': 'mid', 'typ': TRIP}),
                 ('D4', 64, {'tuplet': 'stop', 'typ': TRIP})]),
    38: (KEY_F, [(None, 48), ('D4', 96), ('D4', 48)]),
    39: (KEY_F, [('D4', 48), ('C4', 48), (['C4', 'Db4', 'En4'], 96)]),
    40: (KEY_F, [(['C4', 'E4'], 192)]),
    41: (KEY_F, [(None, 96), ('A3', 96)]),
    132: (KEY_AB, [(['Eb3', 'C4'], 192)]),
    133: (KEY_AB, [(['Dn3', 'Cb4'], 192)]),
    134: (KEY_AB, [(['Bb2', 'Db4'], 192)]),
    135: (KEY_AB, [(['Eb3', 'Db4'], 192)]),
}
for i, mn in enumerate(range(136, 140)):
    TB[mn] = (KEY_AB, [(['Ab3', 'Eb4', 'Ab4'], 192, TIE4(i))])

def position(m):
    pos = 0
    for e in m:
        if e.tag == 'note':
            if e.find('chord') is None and e.find('grace') is None:
                pos += int(e.findtext('duration'))
        elif e.tag == 'backup': pos -= int(e.findtext('duration'))
        elif e.tag == 'forward': pos += int(e.findtext('duration'))
    return pos

def has_staff2(m):
    return any(n.findtext('staff') == '2' for n in m.findall('note'))

def add_staff2(m, els, extra=None):
    assert not has_staff2(m), m.get('number')
    pos = position(m)
    if pos:
        b = ET.SubElement(m, 'backup'); ET.SubElement(b, 'duration').text = str(pos)
    for e in els: m.append(e)
    if extra:
        b = ET.SubElement(m, 'backup'); ET.SubElement(b, 'duration').text = '192'
        for e in extra: m.append(e)

def main(src, dst):
    root = parse(src)
    parts = {p.get('id'): {m.get('number'): m for m in p.findall('measure')} for p in root.findall('part')}
    P1, P2 = parts['P1'], parts['P2']
    for mn, (key, spec) in LH.items():
        extra = events(LH38_UPPER, key, 2, 6) if mn == 38 else None
        add_staff2(P2[str(mn)], events(spec, key, 2, 5), extra)
    for mn, (key, spec) in TB.items():
        add_staff2(P1[str(mn)], events(spec, key, 2, 5))
    # soprano/alto fixes on the same page: m37 triplet start, m41 missing "마" (A4 half)
    m37 = P1['37']
    first = [n for n in m37.findall('note') if n.findtext('staff') == '1'][0]
    first.find('duration').text = '64'
    if first.find('time-modification') is None:
        tm = ET.Element('time-modification')
        ET.SubElement(tm, 'actual-notes').text = '3'; ET.SubElement(tm, 'normal-notes').text = '2'
        kids = list(first); idx = kids.index(first.find('type')) + 1
        first.insert(idx, tm)
    nots = first.find('notations')
    if nots is None: nots = ET.SubElement(first, 'notations')
    if nots.find('tuplet') is None: ET.SubElement(nots, 'tuplet').set('type', 'start')
    m41 = P1['41']
    rests = [n for n in m41.findall('note') if n.findtext('staff') == '1']
    if len(rests) == 2 and all(n.find('rest') is not None for n in rests):
        r2 = rests[1]; r2.remove(r2.find('rest'))
        pe = ET.Element('pitch'); ET.SubElement(pe, 'step').text = 'A'; ET.SubElement(pe, 'octave').text = '4'
        r2.insert(0, pe)
    ET.indent(root)
    open(dst, 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode'))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
