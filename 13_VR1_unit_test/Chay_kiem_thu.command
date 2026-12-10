#!/bin/zsh
cd -- "$(dirname -- "$0")" || exit 1
python3 run_tests.py
result=$?
read -r "?Nhấn Enter để đóng cửa sổ..."
exit "$result"
