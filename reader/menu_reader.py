"""Menu reader for the MM8BDM Access NVDA bridge.

Zandronum menus cannot be read from a mod, so the bridge looks at the game
window: it takes a picture of the game window, reads the text with the OCR
that is built into Windows, finds the selected item (the Mega Man head for
list menus, the pink label for option menus) and speaks it through NVDA.

The reader only looks when a menu can be open: on the title screen and after
Escape is pressed. Game play is never OCR'd.
"""
import ctypes
import ctypes.wintypes as wt
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

try:
    from PIL import Image
    import numpy as np
except Exception as e:  # PIL/numpy missing: menu reading is turned off
    Image = None
    np = None
    _IMPORT_ERROR = e
else:
    _IMPORT_ERROR = None

BASE = os.path.dirname(os.path.abspath(__file__))
PS1 = os.path.join(BASE, 'menu_ocr.ps1')

u = ctypes.windll.user32
g = ctypes.windll.gdi32
k32 = ctypes.windll.kernel32

VK_ESCAPE = 0x1B
VK_RETURN = 0x0D
VK_UP = 0x26
VK_DOWN = 0x28
VK_LEFT = 0x25
VK_RIGHT = 0x27
VK_BACK = 0x08
KEY_LIST = (VK_ESCAPE, VK_RETURN, VK_UP, VK_DOWN, VK_LEFT, VK_RIGHT, VK_BACK)

TIMESTAMP = re.compile(r'^\[\d\d:\d\d:\d\d\]\s*')
MAPLINE = re.compile(r'\]\s+([A-Za-z0-9_]+)\s+-\s+')
COMPASS = {'N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW', 'NNE', 'ENE', 'ESE',
           'SSE', 'SSW', 'WSW', 'WNW', 'NNW'}


def find_game_hwnd():
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(h, l):
        name = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(h, name, 256)
        if name.value == 'Zandronum MainWindow' and u.IsWindowVisible(h):
            cls = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(h, cls, 256)
            found.append(h)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else None


def capture(hwnd):
    """Return a PIL RGB image of the game window's client area."""
    rc = wt.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rc))
    ww, wh = rc.right - rc.left, rc.bottom - rc.top
    crect = wt.RECT()
    if not u.GetClientRect(hwnd, ctypes.byref(crect)):
        return None
    pt = wt.POINT(0, 0)
    u.ClientToScreen(hwnd, ctypes.byref(pt))
    ox, oy = pt.x - rc.left, pt.y - rc.top
    cw, ch = crect.right - crect.left, crect.bottom - crect.top
    if ww < 50 or wh < 50 or cw < 50 or ch < 50:
        return None
    sdc = u.GetDC(0)
    mdc = g.CreateCompatibleDC(sdc)
    bmp = g.CreateCompatibleBitmap(sdc, ww, wh)
    g.SelectObject(mdc, bmp)
    ok = u.PrintWindow(hwnd, mdc, 2)  # PW_RENDERFULLCONTENT: works for the GL window
    class BIH(ctypes.Structure):
        _fields_ = [('biSize', wt.DWORD), ('biWidth', wt.LONG), ('biHeight', wt.LONG),
                    ('biPlanes', wt.WORD), ('biBitCount', wt.WORD), ('biCompression', wt.DWORD),
                    ('biSizeImage', wt.DWORD), ('biXPelsPerMeter', wt.LONG),
                    ('biYPelsPerMeter', wt.LONG), ('biClrUsed', wt.DWORD), ('biClrImportant', wt.DWORD)]
    bi = BIH()
    bi.biSize = ctypes.sizeof(bi)
    bi.biWidth = ww
    bi.biHeight = -wh
    bi.biPlanes = 1
    bi.biBitCount = 32
    buf = ctypes.create_string_buffer(ww * wh * 4)
    g.GetDIBits(mdc, bmp, 0, wh, buf, ctypes.byref(bi), 0)
    g.DeleteObject(bmp)
    g.DeleteDC(mdc)
    u.ReleaseDC(0, sdc)
    if not ok:
        return None
    img = Image.frombuffer('RGBA', (ww, wh), buf.raw, 'raw', 'BGRA', 0, 1).convert('RGB')
    return img.crop((ox, oy, ox + cw, oy + ch))


class OcrServer:
    """Runs menu_ocr.ps1 once and asks it to read pictures."""

    def __init__(self):
        self.proc = None
        self.n = 0
        self.tmpdir = tempfile.gettempdir()

    def start(self):
        if self.proc and self.proc.poll() is None:
            return True
        if not os.path.isfile(PS1):
            return False
        try:
            self.proc = subprocess.Popen(
                ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', PS1],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding='utf-8', errors='replace', bufsize=1,
                creationflags=0x08000000)  # CREATE_NO_WINDOW
        except Exception:
            self.proc = None
            return False
        return True

    def read(self, img, scale=2):
        """Return [(text, x, y, w, h)] in original image coordinates."""
        if not self.start():
            return None
        arr0 = np.asarray(img, dtype=np.uint8)
        if arr0.ndim == 3:
            strong = arr0.max(axis=2)  # use the strongest channel: pixel text can be any color
        else:
            strong = arr0
        # smooth-upscale: OCR reads the pixel fonts best this way (dark green labels too)
        gray = Image.fromarray(strong, 'L')
        big = gray.resize((gray.width * scale, gray.height * scale), Image.LANCZOS)
        self.n += 1
        path = os.path.join(self.tmpdir, 'mmacc_ocr_%d_%d.png' % (os.getpid(), self.n % 4))
        try:
            big.save(path)
        except Exception:
            self.n += 1
            path = os.path.join(self.tmpdir, 'mmacc_ocr_%d_%d.png' % (os.getpid(), self.n))
            try:
                big.save(path)
            except Exception:
                return None
        try:
            self.proc.stdin.write(path + '\n')
            self.proc.stdin.flush()
        except Exception:
            self.proc = None
            return None
        out = []
        deadline = time.time() + 6.0
        while time.time() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                self.proc = None
                return None
            line = line.rstrip('\r\n')
            if line == 'END':
                break
            parts = line.split('\t')
            if len(parts) == 6 and parts[0] == 'T':
                try:
                    x, y, w, h = (int(v) / scale for v in parts[1:5])
                except ValueError:
                    continue
                text = parts[5].strip()
                if text:
                    out.append((text, x, y, w, h))
            elif parts[0] == 'E':
                if len(parts) > 1 and 'engine' not in parts[1].lower():
                    pass
        else:
            self.proc = None
            return None
        return out


def _color_mask(img):
    a = np.asarray(img, dtype=np.int16)
    return a


def _band_color(a, x0, y0, x1, y1):
    """Most common strong text color in a box (quantized)."""
    h, w = a.shape[:2]
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(w, int(x1)), min(h, int(y1))
    if x1 <= x0 or y1 <= y0:
        return None
    box = a[y0:y1, x0:x1].reshape(-1, 3)
    r, gg, b = box[:, 0], box[:, 1], box[:, 2]
    bright = (r + gg + b) > 300
    box = box[bright]
    if len(box) == 0:
        return None
    q = (box // 32) * 32
    vals, counts = np.unique(q, axis=0, return_counts=True)
    return vals[counts.argmax()], int(counts.max())


def _find_cursor(a, w, h):
    """Find the Mega Man head cursor of list menus (orange helmet).
    Returns (x, y) center or None."""
    r = a[:, :, 0]
    gg = a[:, :, 1]
    b = a[:, :, 2]
    mask = (r > 170) & (gg > 60) & (gg < 200) & (b < 90) & (r - gg > 50) & (gg - b > 40)
    ys, xs = np.nonzero(mask)
    if len(xs) < 25:
        return None
    # greedy clustering on the sparse pixel set
    pts = list(zip(xs.tolist(), ys.tolist()))
    pts.sort()
    clusters = []
    for x, y in pts:
        for c in clusters:
            if c[0] <= x <= c[1] + 6 and c[2] <= y <= c[3] + 6:
                c[0] = min(c[0], x); c[1] = max(c[1], x)
                c[2] = min(c[2], y); c[3] = max(c[3], y)
                c[4] += 1
                break
        else:
            clusters.append([x, x, y, y, 1])
    best = None
    for c in clusters:
        cw, ch = c[1] - c[0], c[3] - c[2]
        if c[4] >= 25 and 6 <= cw <= 70 and 6 <= ch <= 60:
            area = c[4]
            if best is None or area > best[4]:
                best = c
    if best is None:
        return None
    return ((best[0] + best[1]) / 2.0, (best[2] + best[3]) / 2.0)


def _is_noise(text, x, y):
    t = text.strip()
    if not t:
        return True
    if TIMESTAMP.match(t):
        return True
    if 'MMACC' in t or '[Access]' in t:
        return True
    if re.match(r'(?i)^(rank|spread)\b', t):
        return True
    if not re.search(r'[A-Za-z]', t):
        return True  # only numbers/symbols (HUD health, ammo, timers)
    words = [w.strip('.,:;!?') for w in t.split()]
    if words and all(wd.upper() in COMPASS for wd in words):
        return True
    letters = [c for c in t.upper() if c.isalpha()]
    if letters:
        top = max(set(letters), key=letters.count)
        if letters.count(top) * 10 > len(letters) * 6:
            return True  # junk like rrrrrrr
    return False


def find_pink_rows(img):
    """Rows drawn in the option-menu selection color (pink label)."""
    a = np.asarray(img, dtype=np.int16)
    r, gg, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    mask = (r >= 190) & (gg >= 115) & (gg <= 200) & (b >= 115) & (b <= 200) & \
           (r - gg >= 35) & (r - b >= 35) & (abs(gg - b) <= 30)
    counts = mask.sum(axis=1)
    bands = []
    s = None
    for y, c in enumerate(counts.tolist()):
        if c >= 12 and s is None:
            s = y
        elif c < 12 and s is not None:
            if 8 <= y - s <= 50 and int(counts[s:y].sum()) >= 60:
                bands.append((s, y))
            s = None
    if s is not None and 8 <= len(counts) - s <= 50:
        bands.append((s, len(counts)))
    return bands


def analyze(img, raw_lines):
    """Turn OCR lines into menu rows + selected row index.

    Returns (rows, selected_index, kind) where rows = [text, ...].
    """
    if not raw_lines:
        return [], None, None, []
    a = _color_mask(img)
    h, w = a.shape[:2]
    items = []
    for text, x, y, ww, hh in raw_lines:
        if _is_noise(text, x, y):
            continue
        items.append({'text': text, 'x': x, 'y': y, 'x1': x + ww, 'y1': y + hh,
                      'cy': (y + y + hh) / 2.0})
    if not items:
        return [], None, None, []
    # Merge boxes that sit on the same text row (label ... value)
    items.sort(key=lambda d: (d['cy'], d['x']))
    rows = []
    for it in items:
        if rows and abs(it['cy'] - rows[-1]['cy']) < 12:
            r0 = rows[-1]
            r0['parts'].append(it)
            r0['x'] = min(r0['x'], it['x'])
            r0['y'] = min(r0['y'], it['y'])
            r0['x1'] = max(r0['x1'], it['x1'])
            r0['y1'] = max(r0['y1'], it['y1'])
            r0['cy'] = (r0['y'] + r0['y1']) / 2.0
        else:
            rows.append({'parts': [it], 'x': it['x'], 'y': it['y'], 'x1': it['x1'],
                         'y1': it['y1'], 'cy': it['cy'], 'cx': it['cx'] if 'cx' in it else it['cy']})
    out = []
    for r0 in rows:
        parts = sorted(r0['parts'], key=lambda d: d['x'])
        texts = []
        for p in parts:
            t = p['text'].strip()
            if t:
                texts.append(t)
        if not texts:
            continue
        if len(texts) == 1:
            text = texts[0]
        else:
            text = texts[0] + ': ' + ' '.join(texts[1:])
        out.append({'text': _fix(text), 'x': r0['x'], 'y': r0['y'], 'x1': r0['x1'], 'y1': r0['y1'],
                    'cy': (r0['y'] + r0['y1']) / 2.0, 'parts': parts})
    if len(out) < 1:
        return [], None, None, []

    selected = None
    kind = None
    # 1) option menus: the selected label is drawn in pink (selected color)
    for i, r0 in enumerate(out):
        p0 = r0['parts'][0]
        col = _band_color(a, p0['x'], p0['y'], min(p0['x1'], p0['x'] + 420), p0['y1'] + 1)
        if col is None:
            continue
        (cr, cg, cb), cnt = col
        if cr >= 160 and 96 <= cg <= 200 and 96 <= cb <= 200 and cnt >= 25:
            # pink label: selected option
            selected = i
            kind = 'option'
            break
    # 2) list menus: Mega Man head cursor left of the selected line
    if selected is None:
        cur = _find_cursor(a, w, h)
        if cur is not None:
            cx, cy = cur
            best = None
            for i, r0 in enumerate(out):
                if r0['x'] >= cx - 4 and abs(cy - r0['cy']) <= max(18, (r0['y1'] - r0['y']) / 2 + 8):
                    dist = abs(cy - r0['cy'])
                    if best is None or dist < best[1]:
                        best = (i, dist)
            if best is not None:
                selected = best[0]
                kind = 'list'
    if selected is not None and kind == 'list':
        # keep only the menu block around the selected row (drop story text,
        # HUD and other things that are visible behind the menu)
        # rows of the same menu have the same text height and even spacing
        sel_h = out[selected]['y1'] - out[selected]['y']
        lo = hi = selected
        while lo > 0 and abs((out[lo - 1]['y1'] - out[lo - 1]['y']) - sel_h) <= 8 and \
                out[lo]['y'] - out[lo - 1]['y1'] <= 70:
            lo -= 1
        while hi < len(out) - 1 and abs((out[hi + 1]['y1'] - out[hi + 1]['y']) - sel_h) <= 8 and \
                out[hi + 1]['y'] - out[hi]['y1'] <= 70:
            hi += 1
        out = out[lo:hi + 1]
        selected = selected - lo
    # reject non-menu screens: no selection and no left-aligned list
    if selected is None:
        if len(out) < 2:
            out = []
        else:
            xs = [r0['x'] for r0 in out]
            cluster = max(sum(1 for xv in xs if abs(xv - c) <= 8) for c in xs)
            if cluster < 2:
                out = []
    return [r0['text'] for r0 in out], selected, kind, [(r0['y'], r0['y1']) for r0 in out]


FIXUPS = [(re.compile(r'SINCLE', re.I), 'SINGLE'), (re.compile(r'QUIT CAME', re.I), 'QUIT GAME')]


def _fix(text):
    """Fix common OCR misreads of the MM8BDM menu font."""
    for pat, rep in FIXUPS:
        text = pat.sub(rep, text)
    return text


def _norm(text):
    return re.sub(r'[^A-Z0-9 ]+', '', text.upper()).strip()


def _same_sig(a, b):
    """True when two spoken menu results are the same (OCR jitter tolerant)."""
    if a is None or b is None:
        return False
    na, nb = _norm(a), _norm(b)
    if na == nb:
        return True
    import difflib
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.82


class MenuWatcher(threading.Thread):
    def __init__(self, say, printer=None, enabled=True):
        super().__init__(daemon=True)
        self.say = say
        self.printer = printer
        self.enabled = enabled and Image is not None and np is not None
        self.ocr = OcrServer()
        self.lock = threading.Lock()
        self.title_mode = False   # title screen: the menu can appear at any time
        self.esc_menu = False     # Escape was pressed in game: a menu can be open
        self.was_open = False
        self.last_sig = None
        self.empty = 0
        self.next_ocr = 0.0
        self.hwnd = None
        self.hwnd_time = 0.0
        self.last_key = {}
        if not self.enabled and _IMPORT_ERROR is not None:
            sys.stderr.write('Menu reader off: %r\n' % (_IMPORT_ERROR,))

    def _ctx(self):
        return self.title_mode or self.esc_menu

    # -- called from the log thread -------------------------------------
    def log_line(self, raw):
        if not self.enabled:
            return
        m = MAPLINE.search(raw)
        if not m:
            return
        name = m.group(1).upper()
        with self.lock:
            self.was_open = False
            self.last_sig = None
            self.empty = 0
            if name == 'TITLEMAP':
                self.title_mode = True
                self.esc_menu = False
                self.next_ocr = time.time() + 0.8
            else:
                self.title_mode = False
                self.esc_menu = False

    def _key_down(self, vk):
        return bool(u.GetAsyncKeyState(vk) & 0x8000)

    def run(self):
        if not self.enabled:
            return
        while True:
            time.sleep(0.04)
            now = time.time()
            pressed = []
            for vk in KEY_LIST:
                down = self._key_down(vk)
                if down and not self.last_key.get(vk):
                    pressed.append(vk)
                self.last_key[vk] = down
            if self.hwnd is None and now - self.hwnd_time > 0.5:
                self.hwnd_time = now
                self.hwnd = find_game_hwnd()
                if self.hwnd is None and not pressed:
                    continue
            if self.hwnd is None:
                continue
            if pressed and u.GetForegroundWindow() == self.hwnd:
                with self.lock:
                    if VK_ESCAPE in pressed and not self.title_mode:
                        self.esc_menu = True
                    if self._ctx():
                        self.next_ocr = min(self.next_ocr, now + 0.32)
            with self.lock:
                ctx = self._ctx()
            if not ctx or now < self.next_ocr:
                continue
            self.next_ocr = now + 1.6   # slow periodic look; key presses speed it up
            if not u.IsWindow(self.hwnd):
                self.hwnd = None
                continue
            try:
                img = capture(self.hwnd)
            except Exception:
                img = None
            if img is None:
                continue
            lines = self.ocr.read(img)
            if lines is None:
                continue
            msg = None
            sig = None
            # option menus: the selected label is pink; OCR that row on its own
            # (the full screen OCR often misses the bold pink row)
            pink = find_pink_rows(img)
            if pink:
                text = self._ocr_band(img, pink[0])
                if text:
                    msg = text
                    sig = msg
            if msg is None:
                rows, sel, kind, boxes = analyze(img, lines)
                if rows and sel is not None:
                    sel_text = rows[sel]
                    count_text = ''
                    if kind == 'list':
                        band_text = self._ocr_band(img, boxes[sel])
                        if band_text:
                            sel_text = band_text
                        if len(rows) > 1:
                            count_text = '. %d of %d.' % (sel + 1, len(rows))
                    msg = sel_text + count_text
                    sig = msg
                elif rows:
                    msg = '; '.join(rows[:16])
                    sig = msg
            if msg is None:
                self.empty += 1
                if self.empty >= 2 and not self.title_mode:
                    with self.lock:
                        self.esc_menu = False
                    self.was_open = False
                    self.last_sig = None
                continue
            self.empty = 0
            if not _same_sig(sig, self.last_sig):
                self.last_sig = sig
                self.was_open = True
                if self.printer:
                    self.printer(msg)
                self.say(msg)

    def _ocr_band(self, img, band):
        """OCR one row band (also used when the full screen OCR missed it)."""
        y0 = max(0, band[0] - 8)
        y1 = min(img.height, band[1] + 8)
        crop = img.crop((0, y0, img.width, y1))
        lines = self.ocr.read(crop, scale=3)
        if not lines:
            return None
        parts = []
        for text, x, y, w, h in sorted(lines, key=lambda t: t[1]):
            if _is_noise(text, x, y):
                continue
            parts.append(_fix(text.strip()))
        if not parts:
            return None
        if len(parts) == 1:
            return parts[0]
        return parts[0] + ': ' + ' '.join(parts[1:])

    def _describe(self, rows, sel, kind=None):
        if sel is not None:
            msg = rows[sel]
            if len(rows) > 1 and kind == 'list':
                msg += '. %d of %d.' % (sel + 1, len(rows))
            return msg
        return '; '.join(rows[:16])


def _selftest(path):
    watcher = MenuWatcher(lambda s: None, printer=lambda s: print(s, flush=True))
    img = Image.open(path).convert('RGB')
    if img.width == 1296 and img.height == 759:
        img = img.crop((8, 31, 1288, 751))  # drop window frame (test screenshots only)
    for n in range(3):
        t0 = time.time()
        lines = watcher.ocr.read(img)
        t1 = time.time()
        print('ocr %.2fs' % (t1 - t0))
    for ln in lines or []:
        print('  raw', ln)
    rows, sel, kind, boxes = analyze(img, lines or [])
    print('rows=', rows)
    print('selected=', sel, kind)
    if rows and sel is not None:
        print('say:', watcher._describe(rows, sel, kind))
        if kind == 'list':
            print('band:', watcher._ocr_band(img, boxes[sel]))
    else:
        pink = find_pink_rows(img)
        print('pink=', pink, 'band=', watcher._ocr_band(img, pink[0]) if pink else None)
        if rows:
            print('say all:', watcher._describe(rows, None))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--test-img':
        _selftest(sys.argv[2])
    else:
        print('usage: python menu_reader.py --test-img screenshot.png')
