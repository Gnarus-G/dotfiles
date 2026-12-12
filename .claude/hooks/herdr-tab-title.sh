#!/bin/sh
# Label the herdr tab with the Claude session title (the pane's terminal title).
# A tab someone renamed by hand keeps its name: only a numeric label, or the
# label this hook wrote last, is replaced.
cat >/dev/null
PATH="$PATH:$HOME/.local/bin"
[ "${HERDR_ENV:-}" = "1" ] && [ -n "${HERDR_PANE_ID:-}" ] || exit 0
command -v herdr >/dev/null 2>&1 && command -v jq >/dev/null 2>&1 || exit 0

pane=$(herdr pane get "$HERDR_PANE_ID" 2>/dev/null) || exit 0
tab_id=$(printf '%s' "$pane" | jq -r '.result.pane.tab_id // empty')
title=$(printf '%s' "$pane" | jq -r '.result.pane.terminal_title_stripped // empty')
[ -n "$tab_id" ] && [ -n "$title" ] || exit 0

label=$(herdr tab get "$tab_id" 2>/dev/null | jq -r '.result.tab.label // empty')
state="${XDG_RUNTIME_DIR:-/tmp}/herdr-tab-titles/$(printf '%s' "${HERDR_SOCKET_PATH:-}$tab_id" | cksum | cut -d' ' -f1)"
last=$(cat "$state" 2>/dev/null)
[ "$label" = "$title" ] && exit 0
case "$label" in
  '' | *[!0-9]*) [ -n "$last" ] && [ "$label" = "$last" ] || exit 0 ;;
esac

herdr tab rename "$tab_id" "$title" >/dev/null 2>&1 || exit 0
mkdir -p "${state%/*}" && printf '%s' "$title" >"$state"
