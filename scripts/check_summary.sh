#!/bin/sh
# Сводка статических проверок сервиса: format -> lint -> test -> basedpyright.
# Использование: scripts/check_summary.sh backend|mcp [шаги через запятую]
# Шаги по умолчанию: format,lint,test,basedpyright. Полный вывод пишется в
# docs/briefs/logs/check-<сервис>.log, на экран идёт короткая сводка.
# Makefile не меняется: скрипт вызывает его цели. Код выхода ненулевой при сбое.

service="$1"
steps="${2:-format,lint,test,basedpyright}"
case "$service" in
  backend) dir="services/backend" ;;
  mcp) dir="services/mcp-service" ;;
  *) echo "Использование: $0 backend|mcp [шаги]" >&2; exit 2 ;;
esac

root="$(cd "$(dirname "$0")/.." && pwd)"
log_dir="$root/docs/briefs/logs"
log="$log_dir/check-$service.log"
mkdir -p "$log_dir"
: > "$log"
failed=0

run_step() {
  name="$1"; shift
  out="$(mktemp)"
  (cd "$root/$dir" && "$@") > "$out" 2>&1
  code=$?
  { echo "=== $name (exit $code) ==="; cat "$out"; } >> "$log"
  if [ "$code" -eq 0 ]; then
    echo "$name -> 0 -> $(tail -n 1 "$out")"
  else
    failed=1
    echo "$name -> $code -> первые ошибки:"
    grep -v '^[[:space:]]*$' "$out" | head -n 10 | sed 's/^/    /'
  fi
  rm -f "$out"
}

for step in $(echo "$steps" | tr ',' ' '); do
  case "$step" in
    format) run_step format make format ;;
    lint) run_step lint make lint ;;
    test) run_step test make test ;;
    basedpyright) run_step basedpyright uv run basedpyright ;;
    *) echo "Неизвестный шаг: $step" >&2; exit 2 ;;
  esac
done

echo "Полный вывод: docs/briefs/logs/check-$service.log"
exit "$failed"
