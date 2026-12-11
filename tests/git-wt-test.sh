#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(git rev-parse --show-toplevel)
SCRIPT="$ROOT_DIR/.local/bin/git-wt"

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  exit 1
}

assert_eq() {
  local actual="$1"
  local expected="$2"
  local message="$3"
  if [[ "$actual" != "$expected" ]]; then
    fail "$message (expected '$expected', got '$actual')"
  fi
}

assert_file_exists() {
  local path="$1"
  local message="$2"
  [[ -e "$path" ]] || fail "$message ($path)"
}

assert_dir_missing() {
  local path="$1"
  local message="$2"
  [[ ! -d "$path" ]] || fail "$message ($path)"
}

make_fake_fzf() {
  local bin_dir="$1"
  mkdir -p "$bin_dir"
  cat >"$bin_dir/fzf" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
if [[ " ${*:-} " == *" --multi "* && -n "${FZF_CHOICES:-}" ]]; then
  while IFS= read -r line; do
    while IFS= read -r choice; do
      if [[ "$line" == "$choice" || "$line" == "$choice"$'\t'* ]]; then
        printf '%s\n' "$line"
      fi
    done <<<"$FZF_CHOICES"
  done
  exit 0
fi
if [[ -n "${FZF_CHOICE:-}" ]]; then
  while IFS= read -r line; do
    if [[ "$line" == "$FZF_CHOICE" || "$line" == "$FZF_CHOICE"$'\t'* ]]; then
      printf '%s\n' "$line"
      exit 0
    fi
  done
  printf '%s\n' "$FZF_CHOICE"
  exit 0
fi
IFS= read -r first_line || exit 1
printf '%s\n' "$first_line"
EOF
  chmod +x "$bin_dir/fzf"
}

setup_repo() {
  local base_dir="$1"
  local repo_dir="$base_dir/sample"

  mkdir -p "$repo_dir"
  git init -b main "$repo_dir" >/dev/null
  git -C "$repo_dir" config user.name test
  git -C "$repo_dir" config user.email test@example.com

  printf 'root\n' >"$repo_dir/file.txt"
  git -C "$repo_dir" add file.txt
  git -C "$repo_dir" commit -m 'initial' >/dev/null
  git -C "$repo_dir" branch feature/base

  printf '%s\n' "$repo_dir"
}

test_create_detached_worktree() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")

  local output
  output=$(cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" FZF_CHOICE="main" "$SCRIPT" 2>&1)

  local created_path
  created_path=$(printf '%s\n' "$output" | grep '^Created worktree:' | sed 's/^Created worktree: //')

  assert_file_exists "$created_path/.git" 'detached worktree should be created'
  [[ "$created_path" == "$tmpdir/home/d/agentic/main_sample_"* ]] || fail 'worktree path should prefix the sanitized branch name'

  local head_ref
  head_ref=$(git -C "$created_path" symbolic-ref -q --short HEAD || true)
  assert_eq "$head_ref" "" 'worktree should be detached when -b is omitted'

  local head_commit
  head_commit=$(git -C "$created_path" rev-parse --short HEAD)
  local base_commit
  base_commit=$(git -C "$repo_dir" rev-parse --short main)
  assert_eq "$head_commit" "$base_commit" 'detached worktree should point at selected base branch'
}

test_create_attached_worktree_for_other_branch() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")

  local output
  output=$(cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" FZF_CHOICE="feature/base" "$SCRIPT" 2>&1)

  local created_path
  created_path=$(printf '%s\n' "$output" | grep '^Created worktree:' | sed 's/^Created worktree: //')

  local branch
  branch=$(git -C "$created_path" branch --show-current)
  assert_eq "$branch" "feature/base" 'non-current selected branch should be attached in the new worktree'
  [[ "$created_path" == "$tmpdir/home/d/agentic/feature-base_sample_"* ]] || fail 'attached worktree path should include the selected branch name'
}

test_create_named_branch() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")

  local output
  output=$(cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" FZF_CHOICE="feature/base" "$SCRIPT" -b topic/demo 2>&1)

  local created_path
  created_path=$(printf '%s\n' "$output" | grep '^Created worktree:' | sed 's/^Created worktree: //')

  local branch
  branch=$(git -C "$created_path" branch --show-current)
  assert_eq "$branch" "topic/demo" 'worktree should check out the requested branch'
  [[ "$created_path" == "$tmpdir/home/d/agentic/feature-base_sample_"* ]] || fail 'named branch worktree should prefix the sanitized base branch name'

  git -C "$repo_dir" show-ref --verify --quiet refs/heads/topic/demo || fail 'new branch should exist in source repo'
}

test_create_with_explicit_base_without_fzf() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  mkdir -p "$fake_bin"
  printf '#!/usr/bin/env bash\nexit 2\n' >"$fake_bin/fzf"
  chmod +x "$fake_bin/fzf"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")

  local output created_path branch head_ref
  output=$(cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" "$SCRIPT" -b topic/non-interactive main </dev/null 2>&1) ||
    fail 'git wt -b <branch> <base> should succeed without fzf'
  created_path=$(printf '%s\n' "$output" | grep '^Created worktree:' | sed 's/^Created worktree: //')
  branch=$(git -C "$created_path" branch --show-current)
  assert_eq "$branch" "topic/non-interactive" 'explicit base with -b should check out new branch'
  [[ "$created_path" == "$tmpdir/home/d/agentic/main_sample_"* ]] || fail 'explicit base path should prefix base branch name'

  output=$(cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" "$SCRIPT" feature/base </dev/null 2>&1) ||
    fail 'git wt <base> should attach non-current local branch without fzf'
  created_path=$(printf '%s\n' "$output" | grep '^Created worktree:' | sed 's/^Created worktree: //')
  branch=$(git -C "$created_path" branch --show-current)
  assert_eq "$branch" "feature/base" 'git wt <other-branch> should attach that branch'

  output=$(cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" "$SCRIPT" main </dev/null 2>&1) ||
    fail 'git wt <current-branch> should detach without fzf'
  created_path=$(printf '%s\n' "$output" | grep '^Created worktree:' | sed 's/^Created worktree: //')
  head_ref=$(git -C "$created_path" symbolic-ref -q --short HEAD || true)
  assert_eq "$head_ref" "" 'git wt <current-branch> should create a detached worktree'

  if (cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" "$SCRIPT" -b topic/bad does-not-exist </dev/null >/dev/null 2>&1); then
    fail 'unknown base ref should fail'
  fi
}

test_remove_selected_worktree() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")
  git -C "$repo_dir" worktree add "$tmpdir/removable" feature/base >/dev/null

  (cd "$repo_dir" && HOME="$tmpdir/home" PATH="$fake_bin:$PATH" FZF_CHOICE="$tmpdir/removable" "$SCRIPT" rm >/dev/null 2>&1)

  assert_dir_missing "$tmpdir/removable" 'selected worktree should be removed'
  git -C "$repo_dir" show-ref --verify --quiet refs/heads/feature/base || fail 'removing a worktree should keep its branch'
}

test_remove_multiple_worktrees() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")
  git -C "$repo_dir" worktree add "$tmpdir/removable-one" feature/base >/dev/null
  git -C "$repo_dir" worktree add --detach "$tmpdir/removable-two" main >/dev/null

  local choices
  choices=$(printf '%s\n%s\n' "$tmpdir/removable-one" "$tmpdir/removable-two")

  (
    cd "$repo_dir" &&
      HOME="$tmpdir/home" PATH="$fake_bin:$PATH" \
      FZF_CHOICES="$choices" "$SCRIPT" rm >/dev/null 2>&1
  )

  assert_dir_missing "$tmpdir/removable-one" 'first selected worktree should be removed'
  assert_dir_missing "$tmpdir/removable-two" 'second selected worktree should be removed'
}

test_force_remove_dirty_worktree() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")
  git -C "$repo_dir" worktree add "$tmpdir/dirty-tree" feature/base >/dev/null
  printf 'dirty\n' >>"$tmpdir/dirty-tree/file.txt"

  (
    cd "$repo_dir" &&
      HOME="$tmpdir/home" PATH="$fake_bin:$PATH" \
      FZF_CHOICE="$tmpdir/dirty-tree" "$SCRIPT" rm -f >/dev/null 2>&1
  )

  assert_dir_missing "$tmpdir/dirty-tree" 'force remove should delete dirty worktree'
}

test_force_remove_dirty_worktree_long_flag() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  make_fake_fzf "$fake_bin"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")
  git -C "$repo_dir" worktree add "$tmpdir/dirty-tree" feature/base >/dev/null
  printf 'dirty\n' >>"$tmpdir/dirty-tree/file.txt"

  (
    cd "$repo_dir" &&
      HOME="$tmpdir/home" PATH="$fake_bin:$PATH" \
      FZF_CHOICE="$tmpdir/dirty-tree" "$SCRIPT" rm --force >/dev/null 2>&1
  )

  assert_dir_missing "$tmpdir/dirty-tree" 'force remove with --force should delete dirty worktree'
}

test_remove_named_worktrees_without_fzf() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  local fake_bin="$tmpdir/bin"
  mkdir -p "$fake_bin"
  printf '#!/usr/bin/env bash\nexit 2\n' >"$fake_bin/fzf"
  chmod +x "$fake_bin/fzf"

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")
  git -C "$repo_dir" worktree add "$tmpdir/named-one" feature/base >/dev/null
  git -C "$repo_dir" worktree add --detach "$tmpdir/named-two" main >/dev/null
  git -C "$repo_dir" worktree add --detach "$tmpdir/dirty-tree" main >/dev/null
  printf 'dirty\n' >>"$tmpdir/dirty-tree/file.txt"

  (cd "$repo_dir" && PATH="$fake_bin:$PATH" "$SCRIPT" rm "$tmpdir/named-one" "$tmpdir/named-two" </dev/null >/dev/null 2>&1) ||
    fail 'rm with paths should succeed without fzf'
  assert_dir_missing "$tmpdir/named-one" 'first named worktree should be removed'
  assert_dir_missing "$tmpdir/named-two" 'second named worktree should be removed'

  if (cd "$repo_dir" && PATH="$fake_bin:$PATH" "$SCRIPT" rm "$tmpdir/dirty-tree" </dev/null >/dev/null 2>&1); then
    fail 'rm with a dirty path should fail without -f'
  fi
  (cd "$repo_dir" && PATH="$fake_bin:$PATH" "$SCRIPT" rm -f "$tmpdir/dirty-tree" </dev/null >/dev/null 2>&1) ||
    fail 'rm -f with a dirty path should succeed'
  assert_dir_missing "$tmpdir/dirty-tree" 'rm -f should remove the dirty named worktree'
}

test_force_remove_cleans_leftover_read_only_files() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'chmod -R u+w "$tmpdir"; rm -rf "$tmpdir"' RETURN

  local repo_dir
  repo_dir=$(setup_repo "$tmpdir")
  git -C "$repo_dir" worktree add --detach "$tmpdir/read-only" main >/dev/null
  mkdir -p "$tmpdir/read-only/cache/sub"
  touch "$tmpdir/read-only/cache/sub/file"
  chmod -w "$tmpdir/read-only/cache/sub"

  (cd "$repo_dir" && "$SCRIPT" rm -f "$tmpdir/read-only" </dev/null >/dev/null 2>&1) ||
    fail 'rm -f should succeed when git leaves read-only files behind'
  assert_dir_missing "$tmpdir/read-only" 'rm -f should delete files git could not delete'

  mkdir -p "$tmpdir/not-a-worktree"
  if (cd "$repo_dir" && "$SCRIPT" rm -f "$tmpdir/not-a-worktree" </dev/null >/dev/null 2>&1); then
    fail 'rm -f should fail for a path that is not a worktree'
  fi
  assert_file_exists "$tmpdir/not-a-worktree" 'rm -f should not delete a directory that was never a worktree'
}

test_zsh_wrapper_auto_cd() {
  local tmpdir
  tmpdir=$(mktemp -d)
  trap 'rm -rf "$tmpdir"' RETURN

  mkdir -p "$tmpdir/bin" "$tmpdir/target"

  ROOT_DIR="$ROOT_DIR" python3 - <<'PY' >"$tmpdir/git-wrapper.zsh"
from pathlib import Path
import os
import re

text = (Path(os.environ['ROOT_DIR']) / '.zshrc').read_text()
match = re.search(r'^git\(\) \{.*?^\}', text, re.MULTILINE | re.DOTALL)
if not match:
    raise SystemExit('git wrapper not found in .zshrc')
print(match.group(0))
PY

  cat >"$tmpdir/bin/git" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
if [[ "$#" -ge 1 && "$1" == wt ]]; then
  printf 'Created worktree: %s\n' "$FAKE_GIT_WT_TARGET"
  printf 'Base branch: main\n'
  exit 0
fi
exec /usr/bin/git "$@"
EOF
  chmod +x "$tmpdir/bin/git"

  local output
  output=$(FAKE_GIT_WT_TARGET="$tmpdir/target" HOME="$HOME" PATH="$tmpdir/bin:$PATH" zsh -fc 'source "$1"; git wt >/dev/null 2>&1; pwd' zsh "$tmpdir/git-wrapper.zsh")
  assert_eq "$output" "$tmpdir/target" 'zsh git wrapper should cd into the created worktree'
}

test_create_detached_worktree
test_create_attached_worktree_for_other_branch
test_create_named_branch
test_create_with_explicit_base_without_fzf
test_remove_selected_worktree
test_remove_multiple_worktrees
test_force_remove_dirty_worktree
test_force_remove_dirty_worktree_long_flag
test_remove_named_worktrees_without_fzf
test_force_remove_cleans_leftover_read_only_files
test_zsh_wrapper_auto_cd

printf 'ok\n'
