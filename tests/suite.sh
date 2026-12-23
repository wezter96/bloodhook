#!/bin/sh
# Runs lefthook's own end-to-end tests (v2.3.3) against another binary.
# Usage: tests/suite.sh path/to/bloodhook     Needs git and Go.
set -eu
bin=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q --depth 1 --branch v2.3.3 https://github.com/evilmartians/lefthook "$work/src"
mkdir "$work/bin"
cp "$bin" "$work/bin/lefthook"
cd "$work/src"
go test -tags integration -c -o "$work/it.test" .
PATH="$work/bin:$PATH" GIT_CONFIG_GLOBAL=/dev/null "$work/it.test" -test.run TestLefthook -test.parallel 4 -test.v >"$work/log" 2>&1 || true
grep -- '^    --- FAIL' "$work/log" || true
echo "$(grep -c -- '^    --- PASS' "$work/log") passed, $(grep -c -- '^    --- FAIL' "$work/log") failed"
! grep -q -- '^--- FAIL' "$work/log" && grep -q -- '^--- PASS' "$work/log"
