#!/bin/bash
# Пересборка шести PDF билетов: apply → render → bookmarks → final/ и send/
set -e
cd /home/claude/bil3
mkdir -p out final send
for k in civ crim konst civ_s crim_s konst_s; do python3 apply.py $k >/dev/null; done
for k in civ crim konst; do python3 expand_s.py $k; done
declare -A NAME=( [civ]="Гражданское право" [crim]="Уголовное право" [konst]="Конституционное право" )
for k in civ crim konst; do
  python3 render.py $k $k.md out/$k.full.raw.pdf
  python3 bookmarks.py $k $k.md out/$k.full.raw.pdf final/$k.full.pdf
  python3 render.py $k ${k}_s2.md out/$k.short.raw.pdf short
  python3 bookmarks.py $k ${k}_s2.md out/$k.short.raw.pdf final/$k.short.pdf
  cp final/$k.full.pdf "send/Билеты - ${NAME[$k]}.pdf"
  cp final/$k.short.pdf "send/Билеты - ${NAME[$k]} кратко.pdf"
done
python3 - <<'P'
import fitz,glob
for f in sorted(glob.glob('/home/claude/bil3/final/*.pdf')):
    d=fitz.open(f); print(f.split('/')[-1], 'стр.', len(d), 'закладок', len(d.get_toc()))
P
