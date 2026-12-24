"""Follow OCR regions between scans without retaining strings or whole videos."""
import cv2


def _locate(gray, crop, rect):
    """Search locally against the original patch to prevent cumulative drift."""
    x, y, r, b = rect
    # Ignore some of the padding around the text, especially in list views.
    w, h = r-x, b-y
    if min(w, h) < 14:
        return None
    same = gray[y:b, x:r]
    if cv2.mean(cv2.absdiff(crop, same))[0] < 3:
        return rect
    template = crop[4:-4, 5:-5]
    if cv2.meanStdDev(template)[1][0, 0] < 8:
        return None
    left, top = max(0, x-65), max(0, y-124)
    search = gray[top:b+124, left:r+65]
    _, score, _, (a, c) = cv2.minMaxLoc(
        cv2.matchTemplate(search, template, cv2.TM_CCOEFF_NORMED))
    if score < .81:
        return None
    xx = max(0, min(gray.shape[1]-w, left+a-5))
    yy = max(0, min(gray.shape[0]-h, top+c-4))
    return xx, yy, xx+w, yy+h


def _overlap(a, b):
    x, y, r, t = a
    X, Y, R, T = b
    intersection = max(0, min(r, R)-max(x, X))*max(0, min(t, T)-max(y, Y))
    return intersection > .72 * max((r-x)*(t-y), (R-X)*(T-Y))


class Follower:
    def __init__(self):
        self.active = []

    def step(self, gray):
        """Advance on a changed screen. Return whether OCR can wait one beat."""
        moved, lost = False, False
        live = []
        for hit, crop in self.active:
            rect = _locate(gray, crop, hit[3])
            if rect is None:
                lost = True
                continue
            moved |= rect != hit[3]
            live.append(((*hit[:3], rect, hit[3]), crop))
        self.active = live
        return moved and not lost, lost

    def observe(self, gray, hits):
        # A fifth field points back to the previous box of a tracked hit.
        # OCR can change one character during motion, so keep the original
        # group while its pixels still match. A lost patch gets a fresh read.
        for hit in hits:
            if any(hit[1] == past[1] and _overlap(hit[3], past[3])
                   for past, _ in self.active):
                continue
            x, y, r, b = hit[3]
            self.active.append((hit, gray[y:b, x:r].copy()))

    def hits(self):
        return [hit for hit, _ in self.active]


def positions(mask, width, height):
    """Apply absolute offsets even when an edit trims the start of a track."""
    points = mask.get("motion") or []
    x, y, w, h = (mask[k] for k in ("x", "y", "w", "h"))
    step = dx = dy = 0
    for index in range(mask["start"], mask["end"]):
        while step < len(points) and points[step][0] <= index:
            _, dx, dy = points[step]
            step += 1
        a = min(width-w, max(0, x+dx))
        b = min(height-h, max(0, y+dy))
        yield index, (a, b, a+w, b+h)
