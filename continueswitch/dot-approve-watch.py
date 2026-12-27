#!/usr/bin/env python3
"""Watch the ChatGPT desktop window for Dot permission requests and click "Allow once".

Modes:
  --loop        keep watching (used by /root/dot-approve.sh on)
  --once        scan one frame and click if a pending permission card is detected
  --dry-run     detect and log only, do not click
  --image PATH  scan a saved screenshot (always dry-run)
  --debug       print OCR lines / button candidates for troubleshooting
"""
import argparse
import os
import re
import signal
import subprocess
import sys
import time

DISPLAY = ':99'
ENV = dict(os.environ)
ENV.update({
    'DISPLAY': DISPLAY,
    'LANG': 'C.utf8',
    'LC_ALL': 'C.utf8',
    'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin',
})
SHOT = '/tmp/dot-approve-shot.png'
CROP = '/tmp/dot-approve-crop.png'
BTN = '/tmp/dot-approve-btn.png'
PIDFILE = '/run/dot-approve.pid'
CROP_BOX = (820, 150, 2460, 1085)


def log(*args):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *args, flush=True)


def run(cmd, timeout=20):
    return subprocess.run(cmd, env=ENV, capture_output=True, text=True, timeout=timeout)


def window_exists():
    try:
        r = run(['xdotool', 'search', '--onlyvisible', '--name', '^ChatGPT$'], 5)
        return bool(r.stdout.strip())
    except Exception:
        return False


def normalize(text):
    return re.sub(r'[^a-z0-9]', '', text.lower())


_prev_thumb = None


def visual_changed(path):
    """Cheap check whether the chat area has changed enough to warrant OCR."""
    global _prev_thumb
    try:
        from PIL import Image, ImageChops, ImageDraw, ImageStat
        im = Image.open(path).convert('L')
        if im.size == (2640, 1216):
            im = im.crop(CROP_BOX)
        thumb = im.resize((160, 90))
        # Mask the animated Dot mascot/header area so it does not trigger OCR constantly.
        draw = ImageDraw.Draw(thumb)
        draw.rectangle([60, 0, 90, 25], fill=0)
        if _prev_thumb is None:
            _prev_thumb = thumb
            return True
        diff = ImageChops.difference(_prev_thumb, thumb)
        stat = ImageStat.Stat(diff)
        mean = sum(stat.mean) / len(stat.mean)
        _prev_thumb = thumb
        return mean > 1.2
    except Exception:
        return True


def load_and_ocr(path):
    """Return (cropped_image, lines, ox, oy) where line/word coords are absolute screen coords."""
    from PIL import Image
    im = Image.open(path).convert('RGB')
    ox = oy = 0
    if im.size == (2640, 1216):
        ox, oy = CROP_BOX[0], CROP_BOX[1]
        im = im.crop(CROP_BOX)
    im.save(CROP)
    r = run(['tesseract', CROP, 'stdout', '--psm', '6', 'tsv'], 30)
    if r.returncode != 0:
        raise RuntimeError('tesseract failed: ' + (r.stderr or '').strip()[:200])
    groups = {}
    for row in r.stdout.splitlines()[1:]:
        cols = row.split('\t')
        if len(cols) < 12:
            continue
        try:
            conf = float(cols[10])
            left, top, width, height = (int(cols[6]), int(cols[7]), int(cols[8]), int(cols[9]))
        except Exception:
            continue
        text = cols[11].strip()
        if conf < 0 or not text:
            continue
        w = {
            'text': text,
            'conf': conf,
            'left': left + ox,
            'top': top + oy,
            'right': left + width + ox,
            'bottom': top + height + oy,
            'cx': left + width // 2 + ox,
            'cy': top + height // 2 + oy,
        }
        key = (cols[2], cols[3], cols[4])
        groups.setdefault(key, []).append(w)
    lines = []
    for ws in groups.values():
        ws.sort(key=lambda w: w['left'])
        lines.append({
            'words': ws,
            'text': ' '.join(w['text'] for w in ws),
            'left': min(w['left'] for w in ws),
            'right': max(w['right'] for w in ws),
            'top': min(w['top'] for w in ws),
            'bottom': max(w['bottom'] for w in ws),
        })
    lines.sort(key=lambda l: (l['top'], l['left']))
    return im, lines, ox, oy


def _components(mask_img, min_area):
    """4-connected components of non-zero pixels in an L mask. Returns (x0,y0,x1,y1,count)."""
    w, h = mask_img.size
    data = list(mask_img.getdata())
    seen = bytearray(w * h)
    comps = []
    for idx, val in enumerate(data):
        if not val or seen[idx]:
            continue
        stack = [idx]
        seen[idx] = 1
        minx = maxx = idx % w
        miny = maxy = idx // w
        count = 0
        while stack:
            p = stack.pop()
            y, x = divmod(p, w)
            count += 1
            if x < minx:
                minx = x
            if x > maxx:
                maxx = x
            if y < miny:
                miny = y
            if y > maxy:
                maxy = y
            if x > 0 and data[p - 1] and not seen[p - 1]:
                seen[p - 1] = 1
                stack.append(p - 1)
            if x < w - 1 and data[p + 1] and not seen[p + 1]:
                seen[p + 1] = 1
                stack.append(p + 1)
            if y > 0 and data[p - w] and not seen[p - w]:
                seen[p - w] = 1
                stack.append(p - w)
            if y < h - 1 and data[p + w] and not seen[p + w]:
                seen[p + w] = 1
                stack.append(p + w)
        if count >= min_area:
            comps.append((minx, miny, maxx + 1, maxy + 1, count))
    return comps


def _ocr_button(img):
    """OCR a tight button crop in grayscale (and inverted fallback). Returns (text, mode)."""
    from PIL import Image, ImageOps
    w, h = img.size
    scale = 2.0 if h < 90 else 1.5
    g = ImageOps.grayscale(img)
    g = g.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    g.save(BTN)
    r = run(['tesseract', BTN, 'stdout', '--psm', '7'], 15)
    text = ' '.join((r.stdout or '').split())
    nt = normalize(text)
    if 'allow' not in nt and 'approve' not in nt and 'deny' not in nt and 'denv' not in nt:
        ImageOps.invert(g).save(BTN)
        r = run(['tesseract', BTN, 'stdout', '--psm', '7'], 15)
        text2 = ' '.join((r.stdout or '').split())
        if text2:
            text = (text + ' ' + text2).strip()
            mode = 'inverted'
            return text, mode
        return text, 'gray'
    return text, 'gray'


def _find_button_components(im, q, ox, oy, debug=False):
    """Find filled button-like components below the question and OCR them."""
    from PIL import Image, ImageChops, ImageOps
    ax0 = max(0, q['left'] - ox - 80)
    ax1 = min(im.width, q['left'] - ox + 1200)
    ay0 = max(0, q['top'] - oy - 10)
    ay1 = min(im.height, q['top'] - oy + 680)
    if ax1 - ax0 < 80 or ay1 - ay0 < 60:
        return []
    region = im.crop((ax0, ay0, ax1, ay1))
    r, g, b = region.split()
    mx = ImageChops.lighter(ImageChops.lighter(r, g), b)
    mn = ImageChops.darker(ImageChops.darker(r, g), b)
    sat = ImageChops.subtract(mx, mn).point(lambda v: 255 if v > 60 else 0)
    bright = mx.point(lambda v: 255 if v > 105 else 0)
    colored = ImageChops.multiply(sat, bright)
    gray = ImageOps.grayscale(region)
    dark = gray.point(lambda v: 255 if v < 90 else 0)
    mask = ImageChops.lighter(colored, dark)
    small = mask.resize((max(1, mask.width // 4), max(1, mask.height // 4)), Image.NEAREST)
    comps = _components(small, 12)
    out = []
    for x0, y0, x1, y1, count in comps:
        w = (x1 - x0) * 4
        h = (y1 - y0) * 4
        if w < 36 or h < 22 or w > 900 or h > 160:
            continue
        fill = count / max(1.0, (x1 - x0) * (y1 - y0))
        if fill < 0.42:
            continue
        bx0 = max(0, x0 * 4 - 6)
        by0 = max(0, y0 * 4 - 6)
        bx1 = min(region.width, x1 * 4 + 6)
        by1 = min(region.height, y1 * 4 + 6)
        crop = region.crop((bx0, by0, bx1, by1))
        try:
            text, mode = _ocr_button(crop)
        except Exception as e:
            if debug:
                log('BTN OCR error:', repr(e)[:120])
            continue
        nt = normalize(text)
        if debug:
            log('BTN candidate box=(%d,%d,%d,%d) fill=%.2f ocr=%r mode=%s' % (
                ox + ax0 + bx0, oy + ay0 + by0, ox + ax0 + bx1, oy + ay0 + by1, fill, text, mode))
        cx = ox + ax0 + (bx0 + bx1) // 2
        cy = oy + ay0 + (by0 + by1) // 2
        if 'allow' in nt or 'approve' in nt:
            if 'always' in nt:
                label = 'always allow'
                out.append({'kind': 'always', 'label': label, 'cx': cx, 'cy': cy, 'text': text,
                            'top': oy + ay0 + by0, 'left': ox + ax0 + bx0, 'conf': 90.0})
            else:
                label = 'allow once' if 'once' in nt else ('allow' if 'allow' in nt else 'approve')
                out.append({'kind': 'allow', 'label': label, 'cx': cx, 'cy': cy, 'text': text,
                            'top': oy + ay0 + by0, 'left': ox + ax0 + bx0, 'conf': 90.0})
        elif 'deny' in nt or 'denv' in nt:
            out.append({'kind': 'deny', 'label': 'deny', 'cx': cx, 'cy': cy, 'text': text,
                        'top': oy + ay0 + by0, 'left': ox + ax0 + bx0, 'conf': 90.0})
    return out


def _find_button_from_text(im, q, ox, oy):
    """Fallback: OCR the strip below the question to find allow/approve button labels."""
    from PIL import Image, ImageOps
    ax0 = max(0, q['left'] - ox - 40)
    ax1 = min(im.width, q['left'] - ox + 1100)
    ay0 = max(0, q['top'] - oy + 35)
    ay1 = min(im.height, q['top'] - oy + 580)
    if ax1 - ax0 < 80 or ay1 - ay0 < 40:
        return []
    region = im.crop((ax0, ay0, ax1, ay1))
    gray = ImageOps.grayscale(region)
    out = []
    for mode, img in (('gray', gray), ('inverted', ImageOps.invert(gray))):
        scale = 1.6
        img2 = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
        path = BTN + '.png'
        img2.save(path)
        try:
            r = run(['tesseract', path, 'stdout', '--psm', '11', 'tsv'], 20)
        except Exception:
            continue
        groups = {}
        for row in r.stdout.splitlines()[1:]:
            cols = row.split('\t')
            if len(cols) < 12:
                continue
            try:
                conf = float(cols[10])
                left, top, width, height = (int(cols[6]), int(cols[7]), int(cols[8]), int(cols[9]))
            except Exception:
                continue
            text = cols[11].strip()
            if conf < 30 or not text:
                continue
            w = {
                'text': text, 'conf': conf,
                'left': ox + ax0 + left / scale,
                'top': oy + ay0 + top / scale,
                'right': ox + ax0 + (left + width) / scale,
                'bottom': oy + ay0 + (top + height) / scale,
                'cy': oy + ay0 + (top + height / 2) / scale,
            }
            key = (cols[2], cols[3], cols[4])
            groups.setdefault(key, []).append(w)
        for ws in groups.values():
            ws.sort(key=lambda w: w['left'])
            for i, w in enumerate(ws):
                n = normalize(w['text'])
                nxt = normalize(ws[i + 1]['text']) if i + 1 < len(ws) else ''
                if n in ('allow', 'approve') and nxt not in ('your', 'dot', 'the', 'always'):
                    phrase = [w]
                    label = n
                    if nxt == 'once' and i + 1 < len(ws):
                        phrase.append(ws[i + 1])
                        label = n + ' once'
                    left = min(p['left'] for p in phrase)
                    right = max(p['right'] for p in phrase)
                    top = min(p['top'] for p in phrase)
                    bottom = max(p['bottom'] for p in phrase)
                    out.append({'kind': 'allow', 'label': label,
                                'cx': int((left + right) / 2), 'cy': int((top + bottom) / 2),
                                'top': int(top), 'left': int(left), 'conf': w['conf'], 'text': w['text']})
                elif n.startswith('deny') or n.startswith('denv'):
                    out.append({'kind': 'deny', 'label': 'deny', 'cx': int((w['left'] + w['right']) / 2),
                                'cy': int(w['cy']), 'top': int(w['top']), 'left': int(w['left']),
                                'conf': w['conf'], 'text': w['text']})
    uniq = []
    for c in out:
        if all(abs(c['cx'] - u['cx']) > 30 or abs(c['cy'] - u['cy']) > 18 for u in uniq):
            uniq.append(c)
    return uniq


def _is_granted(lines, q, limit):
    for l in lines:
        if l['top'] <= q['top'] or l['top'] >= limit:
            continue
        if 'permissiongranted' in normalize(l['text']) and l['left'] < q['left'] + 900:
            return True
    return False


def has_unresolved_prompt(lines):
    qlines = [l for l in lines if 'allowyourdot' in normalize(l['text'])]
    qlines.sort(key=lambda l: l['top'])
    for idx, q in enumerate(qlines):
        next_top = qlines[idx + 1]['top'] if idx + 1 < len(qlines) else q['top'] + 900
        limit = min(next_top, q['top'] + 700)
        if not _is_granted(lines, q, limit):
            return True
    return False


def find_prompt(im, lines, ox, oy, debug=False):
    """Return best {'question','qtop','cand','score'} or None."""
    qlines = [l for l in lines if 'allowyourdot' in normalize(l['text'])]
    if not qlines:
        return None
    qlines.sort(key=lambda l: l['top'])
    found = []
    for idx, q in enumerate(qlines):
        next_top = qlines[idx + 1]['top'] if idx + 1 < len(qlines) else q['top'] + 900
        limit = min(next_top, q['top'] + 700)
        # A resolved card has a "Permission granted" line inside the same card.
        if _is_granted(lines, q, limit):
            continue
        cands = _find_button_components(im, q, ox, oy, debug)
        if not cands:
            cands = _find_button_from_text(im, q, ox, oy)
            if debug and cands:
                for c in cands:
                    log('TEXT-BTN', c['kind'], c['label'], c['cx'], c['cy'], 'conf=%.0f' % c['conf'])
        allow = [c for c in cands if c['kind'] == 'allow']
        deny = [c for c in cands if c['kind'] == 'deny']
        for c in allow:
            near_deny = any(abs(d['cy'] - c['cy']) < 220 for d in deny)
            score = 10.0 + (20.0 if near_deny else 0.0) - max(0.0, (c['top'] - q['top']) / 250.0)
            found.append({'question': q['text'], 'qtop': q['top'], 'cand': c,
                          'score': score, 'deny': near_deny})
    if not found:
        return None
    return sorted(found, key=lambda c: (c['score'], c['qtop']), reverse=True)[0]


def scan_file(path, dry, debug=False):
    im, lines, ox, oy = load_and_ocr(path)
    if debug:
        for l in lines:
            log('OCR', l['top'], repr(l['text'][:110]))
    unresolved = has_unresolved_prompt(lines)
    best = find_prompt(im, lines, ox, oy, debug=debug)
    if best is None:
        return None, unresolved
    c = best['cand']
    log('DETECT button=%r at (%d,%d) deny_near=%s qtop=%d' % (
        c['label'], c['cx'], c['cy'], best['deny'], best['qtop']))
    if dry:
        log('DRY-RUN no click')
        return best, unresolved
    if not window_exists():
        log('SKIP ChatGPT window not visible')
        return None, unresolved
    r = run(['xdotool', 'mousemove', str(c['cx']), str(c['cy']), 'click', '1'], 8)
    if r.returncode != 0:
        log('CLICK FAILED rc=%s %s' % (r.returncode, (r.stderr or '').strip()[:120]))
        return None, unresolved
    log('CLICKED %r at (%d,%d)' % (c['label'], c['cx'], c['cy']))
    time.sleep(2.0)
    return best, unresolved


def scroll_down():
    """Scroll the conversation down to reveal action buttons hidden below the composer."""
    try:
        run(['xdotool', 'mousemove', '1300', '700',
             'click', '--repeat', '5', '--delay', '60', '5'], 8)
        log('SCROLL down to reveal permission buttons')
        time.sleep(0.8)
    except Exception as e:
        log('scroll error:', repr(e)[:160])


def take_shot():
    r = run(['scrot', '-o', SHOT], 10)
    if r.returncode != 0:
        raise RuntimeError('scrot failed: ' + (r.stderr or '').strip()[:160])


def loop(interval, dry, debug=False):
    with open(PIDFILE, 'w') as f:
        f.write(str(os.getpid()) + '\n')
    log('watcher started pid=%d interval=%.1fs dry=%s' % (os.getpid(), interval, dry))
    running = True

    def stop(signum, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    last_click = 0.0
    last_ocr = 0.0
    last_scroll = 0.0
    try:
        while running:
            try:
                if not window_exists():
                    time.sleep(interval)
                    continue
                take_shot()
                now = time.time()
                changed = visual_changed(SHOT)
                if (changed or now - last_ocr > 30) and now - last_click >= 6:
                    last_ocr = now
                    best, unresolved = scan_file(SHOT, dry, debug)
                    if best is not None:
                        last_click = time.time()
                    elif unresolved and now - last_scroll >= 2.0:
                        scroll_down()
                        last_scroll = time.time()
            except Exception as e:
                log('watcher error:', repr(e)[:300])
            time.sleep(interval)
    finally:
        try:
            os.unlink(PIDFILE)
        except OSError:
            pass
        log('watcher stopped pid=%d' % os.getpid())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--once', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--image')
    ap.add_argument('--interval', type=float, default=2.0)
    ap.add_argument('--debug', action='store_true')
    args = ap.parse_args()

    if args.image:
        best, _ = scan_file(args.image, dry=True, debug=args.debug)
        sys.exit(0 if best else 2)
    if args.loop:
        loop(max(0.5, args.interval), args.dry_run, args.debug)
        return
    take_shot()
    best, _ = scan_file(SHOT, args.dry_run, args.debug)
    sys.exit(0 if best else 2)


if __name__ == '__main__':
    main()
