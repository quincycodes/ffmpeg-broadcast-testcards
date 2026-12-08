#!/bin/zsh
exec python3 "${0:A:h}/testcard.py" uhd-hlg "$@"
