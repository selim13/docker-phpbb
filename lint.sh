#!/bin/sh
# Lint the repo's Dockerfiles and shell scripts from any working directory.
set -eu

usage() {
    printf '%s\n' \
        "Usage: $0 [--build-check]" \
        'Lint tracked and unignored new Dockerfiles and .sh files.' \
        'Requires Git, Hadolint, and ShellCheck.' \
        '  --build-check  Also run Docker build checks without building images.'
}

lint_files() {
    build_check=$1
    shift
    failed=0
    for path in "$@"; do
        file=./$path
        # A file deleted from the working tree may still be in Git's index.
        [ -f "$file" ] || continue
        context=${file%/*}
        case "$path" in
            *.sh)
                printf '==> ShellCheck (%s)\n' "$path"
                # Image entrypoints run under Alpine's BusyBox sh.
                if [ "${path##*/}" = start.sh ] && [ -f "$context/Dockerfile" ]; then
                    shellcheck --shell=busybox "$file" || failed=1
                else
                    shellcheck "$file" || failed=1
                fi
                ;;
            *)
                printf '==> Hadolint (%s)\n' "$path"
                hadolint "$file" || failed=1
                if [ "$build_check" = true ]; then
                    printf '==> Docker build checks (%s)\n' "$path"
                    docker build --check --file "$file" "$context" || failed=1
                fi
                ;;
        esac
    done
    return "$failed"
}

# xargs invokes this worker with batches of NUL-delimited paths.
if [ "${1:-}" = --lint-files ]; then
    shift
    lint_files "$@" || exit 1
    exit 0
fi

build_check=false
for arg in "$@"; do
    case "$arg" in
        -h|--help) usage; exit 0 ;;
        --build-check) build_check=true ;;
        *) printf 'Unknown argument: %s\n' "$arg" >&2; usage >&2; exit 2 ;;
    esac
done

set -- git hadolint shellcheck
if [ "$build_check" = true ]; then
    set -- "$@" docker
fi
for tool in "$@"; do
    if ! command -v "$tool" >/dev/null; then
        printf '%s is required\n' "$tool" >&2
        exit 1
    fi
done

repo_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
script="$repo_dir/${0##*/}"
cd -- "$repo_dir"

paths=$(mktemp "${TMPDIR:-/tmp}/phpbb-lint.XXXXXXXX")
trap 'rm -f -- "$paths"' 0
trap 'exit 130' INT
trap 'exit 143' TERM

# Save the list first so a failed Git command can't pass as an empty lint run.
git ls-files --cached --others --exclude-standard --deduplicate -z -- \
    ':(icase,glob)**/Dockerfile' ':(icase,glob)**/Dockerfile.*' \
    ':(icase,glob)**/*.Dockerfile' ':(glob)**/*.sh' > "$paths"

if ! xargs -0 sh "$script" --lint-files "$build_check" < "$paths"; then
    exit 1
fi
