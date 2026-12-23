#!/bin/bash
# Start from the logged-in physical console, not an SSH session.
set -e
cd -- "$(dirname -- "$(realpath -- "$0")")"
exec startx /usr/bin/env SDL_VIDEODRIVER=x11 /usr/bin/python3 "$PWD/dashboard.py" "$@" -- :0 -nolisten tcp
