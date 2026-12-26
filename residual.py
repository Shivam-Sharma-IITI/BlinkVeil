"""Look OUTSIDE the requested masks, using only the decoded export.

Schedule OCR on independent visual changes including the first and last
screens. A fixed work budget limits OCR on busy recordings. Neither lab
coordinates nor results from the first scan are inputs to this module.
"""
from collections import defaultdict
from dataclasses import dataclass
import cv2
import numpy as np
import engine

FULL = (0, 0, engine.W, engine.H)
MAX_READS = 48
MAX_FINDINGS = 100


@dataclass(frozen=True)
class Candidate:
    at: int
    box: tuple
    reason: str
    priority: int


def _faint_changes(prev, small, gray):
    """Seek faint glyphs on newly changed, nearly flat surfaces.

    Work at full resolution only in changed tiles. A local stroke must
    stand out from its background but remain below ordinary OCR contrast.
    Nearby high-contrast lettering is handled by the regular candidates.
    """
    delta = cv2.absdiff(prev,small)
    faint = ((delta>5)&(delta<22)).astype('uint8')
    if cv2.countNonZero(faint)<14:
        return
    m = cv2.dilate(faint,np.ones((3,5),'uint8'))
    _,_,stats,_ = cv2.connectedComponentsWithStats(m)
    for x,y,w,h,area in sorted(stats[1:].tolist(),key=lambda row:-row[4])[:3]:
        if not (14<=w<=200 and 5<=h<=60 and area>=55):
            continue
        x,y=x*4,y*4
        patch = gray[y:y+4*h,x:x+4*w]
        kernel = np.ones((5,7),'uint8')
        stroke = cv2.max(cv2.morphologyEx(patch,cv2.MORPH_BLACKHAT,kernel),
                         cv2.morphologyEx(patch,cv2.MORPH_TOPHAT,kernel))
        subtle = ((stroke>=7)&(stroke<=45)).astype('uint8')
        binary = cv2.dilate(subtle,np.ones((3,13),'uint8'))
        _,_,regions,_ = cv2.connectedComponentsWithStats(binary)
        for a,b,u,v,n in sorted(regions[1:].tolist(),key=lambda row:-row[4])[:2]:
            if not (26<=u<=520 and 6<=v<=38 and u>=2*v and n>=135):
                continue
            cut = patch[b:b+v,a:a+u]
            lo,hi=np.percentile(cut,[2,98])
            if not 10<=hi-lo<=68:
                continue
            yield (max(0,x+a-12),max(0,y+b-11),min(engine.W,x+a+u+12),min(engine.H,y+b+v+11))


def _read_faint(crop,terms,groups):
    low,high=np.percentile(crop,[.5,99.5])
    if high-low<6:
        return []
    contrast=np.clip((crop.astype(np.float32)-low)*255/(high-low),0,255).astype('uint8')
    boosted=cv2.resize(contrast,None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC)
    results=[]
    for group,kind,score,(x,y,u,v) in engine._read(boosted,terms,groups):
        results.append((group,kind,score,(max(0,x//3-4),max(0,y//3-3),
                                        min(crop.shape[1],(u+2)//3+4),min(crop.shape[0],(v+2)//3+3))))
    return results


def _regions(prev, current):
    delta = cv2.absdiff(prev, current)
    # Ignore pixels turning solid black, but keep text on dark backgrounds.
    changed = ((delta > 20) & (current > 10)).astype(np.uint8)
    if cv2.countNonZero(changed) < 9:
        return
    joined = cv2.dilate(changed, np.ones((15, 11), 'uint8'))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(joined)
    for label in range(1, n):
        x, y, w, h, size = map(int, stats[label])
        if w < 15 or h < 15:
            continue
        rows, cols = np.where((labels[y:y+h, x:x+w] == label) & (changed[y:y+h, x:x+w] > 0))
        if len(rows) < 9:
            continue
        rows += y
        cols += x
        # A solid rectangle that moves through a flat background has no
        # lettering inside. Keep the check conservative near thin glyphs.
        patch = current[rows.min():rows.max()+1, cols.min():cols.max()+1]
        if int(patch.max()) - int(patch.min()) < 16:
            continue
        box = max(0, x*4-28), max(0, y*4-24), min(1280, (x+w)*4+28), min(720, (y+h)*4+24)
        yield box, rows, cols


def _translation(previous, current, box):
    """Discard a repeated patch only if sliding it back explains the change.

    Fit at half size, then test the residual on the full resolution pixels.
    New letters next to a scrolling region should spoil this test.
    """
    x,y,u,v = box
    if (u-x)*(v-y) > 380000:
        return False
    x,y,u,v = x+16,y+16,u-16,v-16
    a,b = max(x-32,0),max(y-48,0)
    patch = current[y:v,x:u]
    field = previous[b:v+48,a:u+32]
    match = cv2.matchTemplate(field[::2,::2],patch[::2,::2],cv2.TM_CCOEFF_NORMED)
    _,score,_,(dx,dy) = cv2.minMaxLoc(match)
    if score < .87:
        return False
    for ix,iy in ((0,0),(0,1),(0,-1),(1,0),(-1,0)):
        px,py = a+dx*2+ix,b+dy*2+iy
        if px < 0 or py < 0:
            continue
        old = previous[py:py+v-y,px:px+u-x]
        if old.shape == patch.shape and np.count_nonzero(cv2.absdiff(old,patch)>27)<10:
            return True
    return False


def _candidates(path, progress):
    events, prev, older = [], None, None
    previous, repeats = None, 0
    with engine._video(path) as cap:
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for i in range(count):
            ok, frame = cap.read()
            if not ok:
                raise ValueError("Could not decode every frame for the second pass.")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            small = cv2.resize(gray, (320,180),interpolation=cv2.INTER_AREA)
            if i % 24 == 0:
                progress(int(i*25/count), "Looking for changes outside the masks")
            if i == 0 or i == count-1:
                events.append(Candidate(i, FULL, "opening" if i == 0 else "ending", 0))
            elif (parts := list(_regions(prev, small))):
                if len(parts) > 5:
                    events.append(Candidate(i, FULL, "scene", 2))
                else:
                    for box, ys, xs in parts:
                        if _translation(previous,gray,box):
                            repeats += 1
                            continue
                        localized = (box[2]-box[0])*(box[3]-box[1]) < 380000
                        busy = older is not None and np.count_nonzero(
                            cv2.absdiff(older, prev)[ys, xs] > 16) > .15 * len(ys)
                        events.append(Candidate(i, box, "change" if localized else "scene",
                                                1 + int(not localized) + 2 * int(busy)))
            else:
                for box in _faint_changes(prev,small,gray):
                    events.append(Candidate(i,box,"faint",2))
            older, prev = prev, small
            previous = gray
    return count, events, repeats


def _pick(events, budget):
    """Prefer isolated changes to repeated motion. Spread ties over time."""
    picked = []
    for rank in range(5):
        same = [e for e in events if e.priority == rank]
        left = budget - len(picked)
        if len(same) > left:
            same = [same[i] for i in np.linspace(0, len(same)-1, left, dtype=int)]
        picked.extend(same)
        if len(picked) >= budget:
            break
    return sorted(picked, key=lambda e: e.at)


def _bounds(frame, rect):
    """Compare the text core rather than background motion around a hit."""
    x, y, u, v = rect
    dx, dy = min(8, (u-x)//5), min(5, (v-y)//5)
    return frame[y+dy:v-dy, x+dx:u-dx]


def _matches(cut, reference):
    diff = cv2.absdiff(cut,reference)
    return cv2.mean(diff)[0]<8 and np.count_nonzero(diff>28)<.08*diff.size


def _follow(gray, previous, core):
    """Only move a proposed repair if the original lettering still matches."""
    x,y,u,v = previous
    if _matches(_bounds(gray,previous),core):
        return previous
    if core.size>300000 or core.std()<8 or min(core.shape)<5:
        return None
    left,top = max(0,x-50),max(0,y-78)
    field = gray[top:v+78,left:u+50]
    _,score,_,(dx,dy)=cv2.minMaxLoc(cv2.matchTemplate(field,core,cv2.TM_CCOEFF_NORMED))
    if score<.93:
        return None
    w,h=u-x,v-y
    a=max(0,min(engine.W-w,left+dx-min(8,w//5)))
    b=max(0,min(engine.H-h,top+dy-min(5,h//5)))
    rect=a,b,a+w,b+h
    return rect if _matches(_bounds(gray,rect),core) else None


def _extend(path, count, hits, progress):
    # Backfill a stationary prefix, then follow the original patch forward.
    # This pass streams the decoded export without retaining a frame stack.
    for h in hits:
        h['run'] = 0
        h['last'] = h['box']
    with engine._video(path) as cap:
        for i in range(count):
            ok, frame = cap.read()
            if not ok:
                raise ValueError("Incomplete export while tracing a finding.")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if i % 24 == 0:
                progress(83 + int(i*16/count), "Tracing each readable interval")
            for h in hits:
                if i > h['end']:
                    continue
                if i < h['at']:
                    if not _matches(_bounds(gray,h['box']),h['core']):
                        h['run'] = i + 1
                elif i == h['at']:
                    h['start'] = h['run']
                else:
                    rect=_follow(gray,h['last'],h['core'])
                    if rect:
                        if rect!=h['last']:
                            h.setdefault('motion',[]).append([i,rect[0]-h['box'][0],rect[1]-h['box'][1]])
                            h['last']=rect
                        h['end'] = i + 1


def _merge(hits):
    from tracking import positions
    masks = []
    for h in hits:
        x, y, u, v = h['box']
        if any(m['group']==h['group'] and m.get('motion') and m['start']<=h['start']
               and m['end']>=h['end'] and any(i==h['at'] and abs(r[0]-x)<12 and abs(r[1]-y)<9
               for i,r in positions(m,engine.W,engine.H)) for m in masks):
            continue
        prev = next((m for m in masks if not m.get('motion') and not h.get('motion')
                     and m['group'] == h['group'] and m['end'] >= h['start']
                     and m['start'] <= h['end'] and abs(m['x']-x) < 15 and abs(m['y']-y) < 12), None)
        if prev:
            right, bottom = max(u, prev['x']+prev['w']), max(v, prev['y']+prev['h'])
            prev['x'], prev['y'] = min(x, prev['x']), min(y, prev['y'])
            prev.update(w=right-prev['x'], h=bottom-prev['y'],
                        start=min(h['start'], prev['start']), end=max(h['end'], prev['end']))
        else:
            masks.append(dict(id=f"r{len(masks)+1}", group=h['group'], kind=h['kind'],
                              at=h['at'], x=x, y=y, w=u-x, h=v-y, start=h['start'],
                              end=h['end'], confidence=h['score'], reason=h['reason']))
            if h.get('motion'):
                masks[-1]['motion']=h['motion']
    for m in masks:
        m.update(first=m['start'], until=m['end'])
    return masks


def inspect(path, phrases=(), progress=lambda *args: None, budget=MAX_READS):
    terms = [engine._compact(s).casefold() for s in phrases if s.strip()]
    count, events, repeats = _candidates(path, progress)
    chosen = _pick(events, max(1, budget))
    by_frame = defaultdict(list)
    for e in chosen:
        by_frame[e.at].append(e)
    cache, groups, hits = [], {}, []
    reads = reused = 0
    clipped = False
    with engine._video(path) as cap:
        for i in range(count):
            if not cap.grab():
                raise ValueError("Unreadable export while checking visual changes.")
            if i not in by_frame:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError("Unreadable frame during the second pass.")
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            for e in by_frame[i]:
                x,y,u,v = e.box
                thumb = cv2.resize(gray[y:v, x:u], ((u-x)//2, (v-y)//2), interpolation=cv2.INTER_AREA)
                matches = next((m for rect, small, m in cache if e.box == rect and
                                cv2.norm(small, thumb, cv2.NORM_INF) < 16), None)
                if matches is None:
                    progress(25+int(56*(reads+reused)/len(chosen)),
                             f"Reading exported pixels at {i / engine.FPS:.2f}s")
                    matches = (_read_faint(gray[y:v,x:u],terms,groups) if e.reason=='faint'
                               else engine._read(frame[y:v, x:u], terms, groups))
                    cache.insert(0, (e.box, thumb, matches))
                    del cache[8:]
                    reads += 1
                else:
                    reused += 1
                for group, kind, score, (a, b, c, d) in matches:
                    if len(hits) >= MAX_FINDINGS:
                        clipped = True
                        break
                    # Extend the initial OCR margin a few px against codec edges.
                    rect = max(0,x+a-4), max(0,y+b-4), min(1280,x+c+4), min(720,y+d+4)
                    hits.append(dict(group="res"+group, kind=kind, box=rect, score=score,
                                     core=_bounds(gray, rect).copy(), at=i, start=i,
                                     end=i+1, reason=e.reason))
    if hits:
        _extend(path, count, hits, progress)
    progress(100, "Second pass complete")
    return dict(frames=count, candidates=len(events), reads=reads, reused=reused, translated=repeats,
                skipped=len(events)-len(chosen), truncated=clipped, findings=_merge(hits))

