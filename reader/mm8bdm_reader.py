"""NVDA reader for the MM8BDM Access mod.

Watches the Zandronum log file that the mod writes to, takes the lines that
contain "MMACC " and speaks the rest through NVDA.

Run:   pythonw mm8bdm_reader.py
       python  mm8bdm_reader.py --dir "C:\\path\\to\\Mega Man 8-Bit Deathmatch"
       python  mm8bdm_reader.py --file "C:\\path\\to\\access_log__....log"
Options:
       --print      also print the spoken lines in this window
       --no-speak   do not talk (use with --print to test)

It can be started before or after the game. Lines already in the log when the
reader starts are skipped; new lines are spoken as they appear.
"""
import argparse
import ctypes
import glob
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
TAG = 'MMACC '
STAMP = re.compile(r'^\[\d{2}:\d{2}:\d{2}\]\s*')


class Speech:
    def __init__(self, enabled=True):
        self.dll = None
        self.enabled = enabled
        self.warned = False
        if not enabled:
            return
        for name in ('nvdaControllerClient64.dll', 'nvdaControllerClient.dll'):
            p = os.path.join(BASE, name)
            if os.path.isfile(p):
                try:
                    self.dll = ctypes.WinDLL(p)
                    self.dll.nvdaController_testIfRunning.restype = ctypes.c_long
                    self.dll.nvdaController_speakText.argtypes = [ctypes.c_wchar_p]
                    self.dll.nvdaController_speakText.restype = ctypes.c_long
                    self.dll.nvdaController_cancelSpeech.restype = ctypes.c_long
                except Exception as e:
                    sys.stderr.write('NVDA client load failed: %r\n' % (e,))
                    self.dll = None
                break

    def running(self):
        if not self.dll:
            return False
        try:
            return self.dll.nvdaController_testIfRunning() == 0
        except Exception:
            return False

    def say(self, text):
        if not text or not self.enabled:
            return
        if not self.running():
            if not self.warned:
                self.warned = True
                sys.stderr.write('NVDA is not running. Start NVDA. The reader keeps trying.\n')
            return
        self.warned = False
        try:
            self.dll.nvdaController_cancelSpeech()
            self.dll.nvdaController_speakText(text)
        except Exception as e:
            sys.stderr.write('speak failed: %r\n' % (e,))


def default_game_dir():
    for cand in (os.environ.get('MM8BDM_DIR'), os.path.dirname(BASE),
                 os.path.dirname(os.path.dirname(BASE))):
        if cand and os.path.isfile(os.path.join(cand, 'zandronum.exe')):
            return cand
    return os.path.dirname(BASE)


def newest_log(game_dir):
    files = glob.glob(os.path.join(game_dir, 'access_log*.log'))
    if not files:
        return None
    return max(files, key=os.path.getmtime)


def spoken_text(line):
    line = STAMP.sub('', line.strip('\r\n'))
    i = line.find(TAG)
    if i < 0:
        return None
    text = line[i + len(TAG):].strip()
    return text or None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default=None, help='MM8BDM game folder (with zandronum.exe)')
    ap.add_argument('--file', default=None, help='read this log file instead of searching')
    ap.add_argument('--print', action='store_true', help='print spoken lines')
    ap.add_argument('--no-speak', action='store_true', help='do not use NVDA')
    ap.add_argument('--no-menu', action='store_true', help='do not read menus')
    args = ap.parse_args()

    game_dir = args.dir or default_game_dir()
    speech = Speech(enabled=not args.no_speak)
    if not args.no_speak and not speech.running():
        sys.stderr.write('NVDA is not running yet. Start NVDA. The reader keeps trying.\n')

    menu = None
    if not args.no_menu:
        try:
            import menu_reader
        except Exception as e:
            sys.stderr.write('Menu reader not available: %r\n' % (e,))
        else:
            menu = menu_reader.MenuWatcher(
                speech.say,
                printer=(lambda m: print(m, flush=True)) if args.print else None)
            menu.start()

    path = args.file
    if path and not os.path.isfile(path):
        sys.exit('log file not found: ' + path)

    pos = 0
    partial = ''
    attached = None  # the log file we are following (None = waiting for one)
    if path:
        attached = path
        sys.stdout.write('Reading %s\n' % path)
        sys.stdout.flush()
    else:
        sys.stdout.write('Waiting for access_log*.log in %s\n' % game_dir)
        sys.stdout.flush()

    while True:
        if not args.file:
            cur = newest_log(game_dir)
            if cur and cur != attached:
                # First attach: skip what is already in the log.
                # A later switch to a new log (new game run) reads it from the start.
                first = attached is None
                attached = cur
                partial = ''
                try:
                    pos = os.path.getsize(cur) if first else 0
                except OSError:
                    pos = 0
                if menu is not None:
                    # tell the menu reader which screen the game is on now
                    try:
                        with open(attached, 'rb') as f:
                            old = f.read(pos).decode('cp1252', errors='replace')
                        last = None
                        for ln in old.splitlines():
                            if re.search(r'\]\s+[A-Za-z0-9_]+\s+-\s+', ln):
                                last = ln
                        if last:
                            menu.log_line(last)
                    except OSError:
                        pass
                sys.stdout.write('Reading %s\n' % attached)
                sys.stdout.flush()
        if attached:
            try:
                size = os.path.getsize(attached)
            except OSError:
                time.sleep(0.2)
                continue
            if size < pos:  # file was replaced or cut
                pos = 0
                partial = ''
            if size > pos:
                try:
                    with open(attached, 'rb') as f:
                        f.seek(pos)
                        data = f.read(size - pos)
                    pos = size
                except OSError:
                    time.sleep(0.2)
                    continue
                partial += data.decode('cp1252', errors='replace')
                while '\n' in partial:
                    line, partial = partial.split('\n', 1)
                    if menu is not None and ' - ' in line and ']' in line:
                        menu.log_line(line)
                    text = spoken_text(line)
                    if text:
                        if args.print:
                            print(text, flush=True)
                        speech.say(text)
        time.sleep(0.08)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
