#!/bin/sh
set -eu

if [ -z "${VOIDAI_BACKEND_TOKEN:-}" ]; then
    token_file="${VOIDAI_BACKEND_HOME:-/data}/token"
    if [ ! -s "$token_file" ]; then
        umask 077
        python -c 'import secrets; print(secrets.token_urlsafe(32))' > "$token_file"
    fi
    VOIDAI_BACKEND_TOKEN="$(cat "$token_file")"
    export VOIDAI_BACKEND_TOKEN
fi

exec python voidai-backend/server.py
