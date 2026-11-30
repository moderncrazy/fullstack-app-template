#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
for directory in . backend frontend; do
    if [ ! -e "$directory/.env" ] && [ ! -L "$directory/.env" ]; then
        (umask 077; set -C; cat "$directory/.env.example" > "$directory/.env")
    fi
done
