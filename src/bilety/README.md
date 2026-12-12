# Билеты: разметка и сборка PDF (12.12.2026)

- `civ.md`, `crim.md`, `konst.md` — полные билеты (ГП 50, УП 46, КП 124); `*_s.md` — краткие.
- `*.orig.md` — версии 05.12 (полные) и 07.12 (краткие); правки к ним — `adds_*.py`, применяются `python3 apply.py <civ|crim|konst|civ_s|crim_s|konst_s>`.
- PDF: `python3 render.py <civ|crim|konst> <md> <out.pdf> [short]`, затем `python3 bookmarks.py <key> <md> <in.pdf> <out.pdf>` (закладки). Нужны playwright, google-chrome, шрифт Inter, pymupdf.
- На сайт: `python3 to_site.py` пишет `src/tickets.json` и JSON `#tickets` в `src/index.src.html` (пути внутри скрипта — поправить под место запуска).
- Формат разметки: `# NN | вопрос`, `P:` абзац (`[[…]]` — цвет предмета, `**…**` — жирный), `L:` ярлык, `1.` / `- ` / `  - ` списки, `T: a | b` строки таблицы и `T/` конец, `N:` нормы.
- Плашка «зимняя / весенняя сессия»: УП после билета 25, КП после 44 (`SESS` в render.py).
