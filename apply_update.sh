#!/usr/bin/env bash
# Применяет обновление к репозиторию DZ_Config:
# заменяет src/, tests/, README.md, ставит зависимости, запускает тесты,
# показывает пример вывода и делает коммит. Push - только с вашего согласия.
#
# Использование (из корня репозитория):
#   bash apply_update.sh
# Нужен файл DZ_Config_updated.zip рядом со скриптом.

set -euo pipefail

ZIP_NAME="DZ_Config_updated.zip"
BRANCH="feature/readable-output"
COMMIT_MSG="feat(cli): add readable step-by-step report, -v/-q flags and clearer errors"
LEXER_MSG="refactor(lexer): use snake_case rule names, register PLY names via RULES"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ZIP_PATH="$SCRIPT_DIR/$ZIP_NAME"

say() { printf '\n\033[1;34m==> %s\033[0m\n' "$1"; }
die() { printf '\033[1;31mОШИБКА: %s\033[0m\n' "$1" >&2; exit 1; }

# --- 0. Проверки --------------------------------------------------------
PY="$(command -v python3 || command -v python || true)"
[ -n "$PY" ] || die "Не найден python3. Установите Python 3.10+."
command -v git >/dev/null || die "Не найден git."
[ -f "$ZIP_PATH" ] || die "Не найден $ZIP_NAME рядом со скриптом ($SCRIPT_DIR)."

git rev-parse --is-inside-work-tree >/dev/null 2>&1 \
  || die "Запускайте скрипт внутри папки репозитория DZ_Config."
cd "$(git rev-parse --show-toplevel)"
[ -d src ] && [ -d tests ] \
  || die "В корне репозитория нет src/ и tests/ - это точно DZ_Config?"

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  die "Есть незакоммиченные изменения. Сделайте commit или stash и повторите."
fi

# --- 1. Ветка -----------------------------------------------------------
say "1/5 Создаю ветку $BRANCH"
if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
  git checkout "$BRANCH"
else
  git checkout -b "$BRANCH"
fi

# --- 2. Замена файлов ---------------------------------------------------
say "2/5 Заменяю src/, tests/, README.md из $ZIP_NAME"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
"$PY" - "$ZIP_PATH" "$TMP" <<'PYEOF'
import sys, zipfile
zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])
PYEOF
SRC="$TMP/DZ_Config"
[ -d "$SRC/src" ] || die "В архиве нет DZ_Config/src - архив повреждён?"

# Если отчёт уже был применён раньше - это повторное обновление лексера.
if [ -f src/report.py ]; then COMMIT_MSG="$LEXER_MSG"; fi

rm -rf src tests
cp -r "$SRC/src" src
cp -r "$SRC/tests" tests
cp "$SRC/README.md" README.md
find src tests -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true

# --- 3. Зависимости и тесты --------------------------------------------
say "3/5 Устанавливаю зависимости и запускаю тесты"
"$PY" -m pip install -q -r requirements.txt \
  || "$PY" -m pip install -q --break-system-packages -r requirements.txt
"$PY" -m unittest discover -s tests

# --- 4. Демонстрация ----------------------------------------------------
say "4/5 Пример работы (examples/web_server.conf)"
"$PY" -m src.cli -i examples/web_server.conf -o /tmp/dz_demo.json

# --- 5. Коммит ----------------------------------------------------------
say "5/5 Коммит"
git add src tests README.md
if git diff --cached --quiet; then
  echo "Изменений нет - возможно, обновление уже применено."
else
  git commit -q -m "$COMMIT_MSG"
  git log --oneline -1
fi

echo
read -r -p "Влить в main и сделать git push? [y/N] " ANSWER || ANSWER=""
if [[ "$ANSWER" =~ ^[YyДд]$ ]]; then
  git checkout main
  git merge --no-ff "$BRANCH" -m "chore(merge): merge $BRANCH into main"
  git push origin main
  git push origin "$BRANCH"
  say "Готово: изменения отправлены на GitHub."
else
  say "Готово. Ветка $BRANCH создана локально. Отправить позже:"
  echo "    git push origin $BRANCH"
fi
