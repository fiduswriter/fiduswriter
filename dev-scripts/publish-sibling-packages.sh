#!/usr/bin/env bash
#
# Publish the @fiduswriter sibling npm packages from their local checkouts.
#
# Usage:
#   ./dev-scripts/publish-sibling-packages.sh
#   ./dev-scripts/publish-sibling-packages.sh --dry-run
#
# The script looks for sibling repositories in the parent directory of the
# Fidus Writer repository. Override with FIDUSWRITER_SIBLINGS_DIR.
#
# 2FA handling: a fresh TOTP code is generated per package via `otp npm`
# (~/.local/bin/otp + ~/.otpkeys) and passed to npm publish. If a code
# expires between generation and publish, the upload is retried once with a
# new code. If the stored npm token has expired, npm-relogin refreshes it
# automatically first.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && git rev-parse --show-toplevel)"

SIBLINGS_DIR="${FIDUSWRITER_SIBLINGS_DIR:-$REPO_ROOT/..}"

DRY_RUN="${1:-}"
NPM_ARGS=()
if [[ "$DRY_RUN" == "--dry-run" ]]; then
    NPM_ARGS+=("--dry-run")
    echo "Dry-run mode: no packages will actually be published."
fi

PACKAGES=(
    fiduswriter-editor-ts
    fiduswriter-frontend-ts
    fiduswriter-document-template-editor-ts
    fiduswriter-bibliography-manager-ts
    fiduswriter-image-manager-ts
    fiduswriter-books-ts
)

# OTP support is optional: without the otp command/oathtool we publish
# without --otp and let npm prompt (or the token bypass 2FA entirely).
HAVE_OTP=0
if command -v otp >/dev/null 2>&1 && command -v oathtool >/dev/null 2>&1; then
    HAVE_OTP=1
fi

fresh_otp() {
    local code
    code="$(otp npm)" || return 1
    [[ "$code" =~ ^[0-9]{6,8}$ ]] || return 1
    printf '%s' "$code"
}

# Publish a single package, retrying once with a fresh code if the registry
# rejected the OTP (codes are only valid for 30 seconds).
publish_pkg() {
    local pkg_dir="$1"
    local out status

    if (( HAVE_OTP )); then
        out="$(cd "$pkg_dir" && npm publish --otp "$(fresh_otp)" "${NPM_ARGS[@]}" 2>&1)" && {
            printf '%s\n' "$out"
            return 0
        } || status=$?
    else
        out="$(cd "$pkg_dir" && npm publish "${NPM_ARGS[@]}" 2>&1)" && {
            printf '%s\n' "$out"
            return 0
        } || status=$?
    fi

    if (( status )) && (( HAVE_OTP )) && grep -qiE "EOTP|one-time password|one time password|\botp\b" <<< "$out"; then
        echo "OTP rejected for $pkg_dir — retrying with a fresh code..." >&2
        out="$(cd "$pkg_dir" && npm publish --otp "$(fresh_otp)" "${NPM_ARGS[@]}" 2>&1)" && {
            printf '%s\n' "$out"
            return 0
        } || status=$?
    fi

    printf '%s\n' "$out" >&2
    return "$status"
}

# Make sure we have a working token before starting: expired tokens are the
# most common reason for a multi-package publish to die halfway through.
# (--dry-run never touches the registry, so it works without a token.)
if [[ "$DRY_RUN" != "--dry-run" ]]; then
    if ! command npm whoami >/dev/null 2>&1; then
        if command -v npm-relogin >/dev/null 2>&1; then
            echo "npm token expired — refreshing it via npm-relogin..."
            npm-relogin
        else
            echo "Not logged in to npm and npm-relogin is not available." >&2
            exit 1
        fi
    fi
fi

FAILED=()
for pkg in "${PACKAGES[@]}"; do
    pkg_dir="$SIBLINGS_DIR/$pkg"
    if [[ ! -d "$pkg_dir" ]]; then
        echo "Warning: $pkg_dir not found, skipping $pkg" >&2
        continue
    fi
    echo "Publishing $pkg..."
    if ! publish_pkg "$pkg_dir"; then
        echo "ERROR: publishing $pkg failed." >&2
        FAILED+=("$pkg")
    fi
done

if (( ${#FAILED[@]} )); then
    echo "The following packages failed to publish: ${FAILED[*]}" >&2
    exit 1
fi

echo "Done."
