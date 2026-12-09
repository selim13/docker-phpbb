#!/bin/bash

set -euo pipefail

SERIES="${1:-}"

if [[ ! "$SERIES" =~ ^[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: $0 phpbb_minor_version (e.g. 3.3)" >&2
    exit 1
fi

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DOCKERFILE="$ROOT_DIR/$SERIES/Dockerfile"
if [[ ! -f "$DOCKERFILE" ]]; then
    echo "No Dockerfile for phpBB $SERIES" >&2
    exit 1
fi

VERSIONS_URL="https://version.phpbb.com/phpbb/versions.json"
if ! LATEST_VERSION=$(curl -fsSL "$VERSIONS_URL" | jq -er --arg series "$SERIES" '.stable[$series].current | strings'); then
    echo "Could not find phpBB $SERIES in the upstream stable version feed" >&2
    exit 1
fi
if [[ ! "$LATEST_VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ || "$LATEST_VERSION" != "$SERIES".* ]]; then
    echo "Unexpected phpBB version for $SERIES: $LATEST_VERSION" >&2
    exit 1
fi

SHA_URL="https://download.phpbb.com/pub/release/$SERIES/$LATEST_VERSION/phpBB-$LATEST_VERSION.tar.bz2.sha256"
if ! SHA=$(curl -fsSL "$SHA_URL" | awk 'NR == 1 { print $1 }') || [[ ! "$SHA" =~ ^[0-9a-fA-F]{64}$ ]]; then
    echo "Failed to fetch a valid SHA256 for phpBB $LATEST_VERSION" >&2
    exit 1
fi

# Preserve the existing separator: 3.1 and 3.2 still use the legacy ENV format.
sed -Ei \
    -e "s/^(ENV[[:blank:]]+PHPBB_VERSION(=|[[:blank:]]+)).*$/\1${LATEST_VERSION}/" \
    -e "s/^(ENV[[:blank:]]+PHPBB_SHA256(=|[[:blank:]]+)).*$/\1${SHA}/" \
    "$DOCKERFILE"

echo "Updated $SERIES/Dockerfile to phpBB $LATEST_VERSION"