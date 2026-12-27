"""Build the MM8BDM Access PK3.

Usage:  python build.py [path-to-acc.exe]
Needs the Zandronum ACC compiler (acc.exe with Zandronum zdefs.acs and
zspecial.acs, e.g. from https://foss.heptapod.net/zandronum/acc).
If no path is given, ACC is taken from the ACC environment variable, then
tools/acc/acc.exe.
Output: dist/mm8bdm_access.pk3
"""
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'accessibility')
BUILD = os.path.join(ROOT, 'build')
DIST = os.path.join(ROOT, 'dist')
LIB = 'mmacc'  # object/lump name; keep <= 8 characters
SRC_NAME = 'mm8bdm_access'


def find_acc():
    for cand in (sys.argv[1] if len(sys.argv) > 1 else None,
                 os.environ.get('ACC'),
                 os.path.join(ROOT, 'tools', 'acc', 'acc.exe')):
        if cand and os.path.isfile(cand):
            return cand
    sys.exit('ACC compiler not found. Pass acc.exe as argument or set the ACC variable.')


def main():
    acc = find_acc()
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(os.path.join(BUILD, 'acs'))
    src = os.path.join(SRC, SRC_NAME + '.acs')
    obj = os.path.join(BUILD, 'acs', LIB + '.o')
    r = subprocess.run([acc, src, obj], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(obj):
        print(r.stdout)
        print(r.stderr)
        sys.exit('ACC failed')
    for line in r.stdout.splitlines():
        if 'rror' in line or 'scripts' in line:
            print(line)

    # static files copied into the PK3
    for name, dest in (('LOADACS', 'LOADACS'), ('KEYCONF.txt', 'KEYCONF.txt'),
                       ('SNDINFO.txt', 'SNDINFO.txt')):
        shutil.copyfile(os.path.join(SRC, name), os.path.join(BUILD, dest))
    shutil.copytree(os.path.join(SRC, 'sounds'), os.path.join(BUILD, 'sounds'))

    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, 'mm8bdm_access.pk3')
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(BUILD):
            for f in sorted(files):
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, BUILD).replace('\\', '/'))
    print('built', out)
    with zipfile.ZipFile(out) as z:
        print('contents:', ', '.join(z.namelist()))


if __name__ == '__main__':
    main()
