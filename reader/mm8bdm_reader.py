"""NVDA reader for the MM8BDM Access mod.

Tails the Zandronum log file that the mod writes to, takes the lines that
start with "MMACC " and speaks the rest through NVDA.

Run:   python mm8bdm_reader.py
       python mm8bdm_reader.py --dir "C:\\path\\to\\Mega Man 8-Bit Deathmatch"
       python mm8bdm_reader.py --file "C:\\path\\to\\access_log__....log"
Options:
       --print      also print the spoken lines in this window
       --no-speak   do not talk (use with --print to test)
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
        if not text or not self.dll or not self.running():
            return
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
    args = ap.parse_args()

    game_dir = args.dir or default_game_dir()
    speech = Speech(enabled=not args.no_speak)

    if not speech.running() and not args.no_speak:
        sys.stderr.write('NVDA was not found. Start NVDA, or use --no-speak --print.\n')

    if args.file:
        path = args.file
        if not os.path.isfile(path):
            sys.exit('log file not found: ' + path)
    else:
        path = newest_log(game_dir)
        if not path:
            sys.exit('No access_log*.log in "%s".\nStart the game once with the access mod installed '
                     '(autoexec.cfg sets the log file), or pass --file.' % game_dir)

    sys.stdout.write('Reading %s\n' % path)
    sys.stdout.flush()

    pos = 0
    partial = ''
    while True:
        if not args.file:
            cur = newest_log(game_dir)
            if cur and cur != path and os.path.getmtime(cur) >= os.path.getmtime(path):
                path = cur
                pos = 0
                partial = ''
        try:
            size = os.path.getsize(path)
        except OSError:
            time.sleep(0.2)
            continue
        if size < pos:  # file was replaced
            pos = 0
            partial = ''
        if size > pos:
            try:
                with open(path, 'rb') as f:
                    f.seek(pos)
                    data = f.read(size - pos)
                pos = size
            except OSError:
                time.sleep(0.2)
                continue
            partial += data.decode('cp1252', errors='replace')
            while '\n' in partial:
                line, partial = partial.split('\n', 1)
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
