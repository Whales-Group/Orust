#!/usr/bin/env bash
set -euo pipefail

# Install a published ORust release without requiring Git or a local Rust build.
ORUST_REPOSITORY="${ORUST_REPOSITORY:-Whales-Group/Orust}"
ORUST_VERSION="${ORUST_VERSION:-latest}"
ORUST_HOME="${ORUST_HOME:-${HOME}/.orust}"
ORUST_BIN="${ORUST_HOME}/bin"
RUST_PATH_DIR=""

fail() { printf '[orust] error: %s\n' "$*" >&2; exit 1; }
say() { printf '[orust] %s\n' "$*"; }

# Check outside the caller's project so a rust-toolchain override does not
# trigger an unexpected download while we inspect the installed toolchain.
rust_available() {
    command -v rustc >/dev/null 2>&1 && command -v cargo >/dev/null 2>&1 &&
        (cd "${TEMP_DIR}" && RUSTUP_AUTO_INSTALL=0 rustc --version >/dev/null 2>&1 &&
            RUSTUP_AUTO_INSTALL=0 cargo --version >/dev/null 2>&1)
}

ensure_rust() {
    if rust_available; then return; fi

    # Rust may already be installed but absent from the current shell's PATH.
    local cargo_bin="${CARGO_HOME:-${HOME}/.cargo}/bin" original_path="${PATH}"
    if [[ -d "${cargo_bin}" ]]; then
        export PATH="${PATH}:${cargo_bin}"
        if rust_available; then RUST_PATH_DIR="${cargo_bin}"; return; fi
        export PATH="${cargo_bin}:${original_path}"
        if rust_available; then RUST_PATH_DIR="${cargo_bin}"; return; fi
        if [[ -x "${cargo_bin}/rustup" ]]; then
            export PATH="${cargo_bin}:${original_path}"
        else
            export PATH="${original_path}"
        fi
    fi

    if [[ "${ORUST_INSTALL_RUST:-1}" == 0 ]]; then
        say "Skipping Rust setup. Install Rust and Cargo before building: https://rustup.rs/"
        return
    fi

    if command -v rustup >/dev/null 2>&1; then
        say "No working Rust toolchain found. Installing stable with the minimal profile."
        rustup toolchain install stable --profile minimal || fail "could not install the Rust toolchain"
        rustup default stable || fail "could not set the default Rust toolchain"
    else
        say "Installing Rust and Cargo through rustup (stable, minimal profile)"
        curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs -o "${TEMP_DIR}/rustup-init.sh" || fail "could not download rustup"
        sh "${TEMP_DIR}/rustup-init.sh" -y --profile minimal --default-toolchain stable || fail "rustup installation failed"
    fi
    if [[ -d "${cargo_bin}" ]]; then
        export PATH="${cargo_bin}:${PATH}"
        RUST_PATH_DIR="${cargo_bin}"
    fi
    rust_available || fail "Rust setup did not provide working rustc and cargo; check your rustup configuration"
}

command -v curl >/dev/null 2>&1 || fail "curl is required (macOS: it is preinstalled; Linux: install the curl package)"
command -v tar >/dev/null 2>&1 || fail "tar is required (install the tar package)"
if command -v sha256sum >/dev/null 2>&1; then
    SHA256="sha256sum"
elif command -v shasum >/dev/null 2>&1; then
    SHA256="shasum -a 256"
else
    fail "sha256sum or shasum is required to verify the download"
fi

case "$(uname -s)" in
    Darwin)
        case "$(uname -m)" in
            arm64|aarch64) ASSET="macos-aarch64"; ARCHIVE_SUFFIX="tar.gz" ;;
            x86_64) ASSET="macos-x86_64"; ARCHIVE_SUFFIX="tar.gz" ;;
            *) fail "unsupported macOS architecture: $(uname -m)" ;;
        esac
        ;;
    Linux)
        case "$(uname -m)" in
            x86_64) ASSET="linux-x86_64" ;;
            arm64|aarch64) ASSET="linux-aarch64" ;;
            *) fail "unsupported Linux architecture: $(uname -m)" ;;
        esac
        ARCHIVE_SUFFIX="tar.gz"
        ;;
    *) fail "unsupported operating system; use install.ps1 on Windows" ;;
esac

if [[ "${ORUST_VERSION}" == latest ]]; then
    ORUST_VERSION="$(curl -fsSL "https://api.github.com/repos/${ORUST_REPOSITORY}/releases/latest" \
        | sed -nE 's/.*"tag_name"[[:space:]]*:[[:space:]]*"([^"]+)".*/\1/p' \
        | head -n 1)"
    [[ -n "${ORUST_VERSION}" ]] || fail "could not determine the latest release"
fi
ORUST_VERSION="${ORUST_VERSION#v}"
[[ "${ORUST_VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][a-zA-Z0-9.-]+)?$ ]] || fail "invalid release version"
TAG="v${ORUST_VERSION}"
ARCHIVE="orust-${ORUST_VERSION}-${ASSET}.${ARCHIVE_SUFFIX}"
BASE_URL="https://github.com/${ORUST_REPOSITORY}/releases/download/${TAG}"

TEMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/orust-install.XXXXXX")"
trap 'rm -rf "${TEMP_DIR}"' EXIT
say "Downloading ORust ${ORUST_VERSION} for ${ASSET}"
curl -fsSL "${BASE_URL}/${ARCHIVE}" -o "${TEMP_DIR}/${ARCHIVE}"
curl -fsSL "${BASE_URL}/SHA256SUMS" -o "${TEMP_DIR}/SHA256SUMS"

EXPECTED="$(awk -v name="${ARCHIVE}" '$NF == name { print $1; exit }' "${TEMP_DIR}/SHA256SUMS")"
[[ -n "${EXPECTED}" ]] || fail "SHA256SUMS does not contain ${ARCHIVE}"
ACTUAL="$(${SHA256} "${TEMP_DIR}/${ARCHIVE}" | awk '{print $1}')"
[[ "${ACTUAL}" == "${EXPECTED}" ]] || fail "checksum verification failed for ${ARCHIVE}"

ensure_rust

VERSION_DIR="${ORUST_HOME}/versions/${ORUST_VERSION}"
rm -rf "${VERSION_DIR}"
mkdir -p "${VERSION_DIR}" "${ORUST_BIN}"
tar -xzf "${TEMP_DIR}/${ARCHIVE}" -C "${VERSION_DIR}"
[[ -x "${VERSION_DIR}/orust" ]] || fail "release archive does not contain an executable orust"
[[ -x "${VERSION_DIR}/orust-lsp" ]] || fail "release archive does not contain an executable orust-lsp"
[[ -f "${VERSION_DIR}/runtime/Cargo.toml" ]] || fail "release archive does not contain the runtime"
for tool in orust orust-lsp rustplain cargo-plain; do
    [[ -x "${VERSION_DIR}/${tool}" ]] || fail "release archive does not contain ${tool}"
done
for tool in orust orust-lsp rustplain cargo-plain; do
    ln -sfn "${VERSION_DIR}/${tool}" "${ORUST_BIN}/${tool}"
done

PROFILE=""
case "${SHELL:-}" in
    */zsh) PROFILE="${ZDOTDIR:-${HOME}}/.zshrc" ;;
    */bash) PROFILE="${HOME}/.bashrc" ;;
    *) PROFILE="${HOME}/.profile" ;;
esac
if [[ -n "${PROFILE}" ]]; then
    touch "${PROFILE}"
    if ! grep -qF '# >>> orust >>>' "${PROFILE}"; then
        {
            printf '\n# >>> orust >>>\n'
            printf 'export PATH=%q:"$PATH"\n' "${ORUST_BIN}"
            printf '# <<< orust <<<\n'
        } >> "${PROFILE}"
    fi
    if [[ -n "${RUST_PATH_DIR}" ]] && ! grep -qF '# >>> orust rust >>>' "${PROFILE}"; then
        {
            printf '\n# >>> orust rust >>>\n'
            printf 'export PATH=%q:"$PATH"\n' "${RUST_PATH_DIR}"
            printf '# <<< orust rust <<<\n'
        } >> "${PROFILE}"
    fi
fi

say "Installed orust, orust-lsp, rustplain and cargo-plain to ${ORUST_BIN}"
say "Restart your shell or run this in your current shell"
printf '  export PATH=%q:"$PATH"\n' "${ORUST_BIN}"
if [[ -n "${RUST_PATH_DIR}" ]]; then
    printf '  export PATH=%q:"$PATH"\n' "${RUST_PATH_DIR}"
fi
say "Run: orust --version"
