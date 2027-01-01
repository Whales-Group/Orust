#!/usr/bin/env bash
set -euo pipefail

# Source installation for contributors and users who need a Git revision.
repository="${ORUST_REPOSITORY:-https://github.com/Whales-Group/Orust.git}"
ref="${ORUST_REF:-main}"
cargo_command="${CARGO_COMMAND:-cargo}"
rustup_command="${RUSTUP_COMMAND:-rustup}"
bin_dir="${CARGO_HOME:-${HOME}/.cargo}/bin"
install_cli=1
install_lsp=1
install_runtime=1
install_analyzer=0
uninstall=0
interactive=1
selected=0
project=""
workspace=""
start_dir="$PWD"

say() { printf '[orust] %s\n' "$*"; }
fail() { printf '[orust] error: %s\n' "$*" >&2; exit 1; }
usage() {
    cat <<'USAGE'
Usage: scripts/install.sh [options]

Build ORust from a Git revision and install tools in CARGO_HOME/bin.

  --all             Install CLI, LSP, runtime dependencies and Rust Analyzer
  --cli             Install the CLI and its diagnostic tools
  --lsp             Install the language server
  --runtime         Fetch runtime dependencies
  --rust-analyzer   Install the rustup component if missing
  --update          Rebuild selected tools from ORUST_REF
  --uninstall       Remove selected tools from CARGO_HOME/bin
  --project NAME    Create a project after installation
  --non-interactive Skip component prompts
  --help            Show this help

Environment: ORUST_REPOSITORY, ORUST_REF, CARGO_HOME, CARGO_COMMAND,
RUSTUP_COMMAND, ORUST_RETRIES, ORUST_RETRY_DELAY.
Git is required. If Cargo is missing, the installer can install Rust with rustup.
USAGE
}
select_components() {
    install_cli="$1"
    install_lsp="$2"
    install_runtime="$3"
    selected=1
}
while (($#)); do
    case "$1" in
        --all) select_components 1 1 1; install_analyzer=1 ;;
        --cli) select_components 1 0 1 ;;
        --lsp) select_components 0 1 1 ;;
        --runtime) select_components 0 0 1 ;;
        --rust-analyzer) install_analyzer=1 ;;
        --update) ;; # Installation always builds the selected revision.
        --uninstall) uninstall=1 ;;
        --non-interactive) interactive=0 ;;
        --project)
            (($# >= 2)) || fail "--project requires a directory"
            project="$2"
            shift
            ;;
        --help|-h) usage; exit 0 ;;
        *) fail "unknown option: $1" ;;
    esac
    shift
done

ask() {
    local answer
    read -r -p "[orust] $1 [Y/n] " answer </dev/tty || true
    [[ "${answer:-y}" == y || "${answer:-y}" == Y || "${answer:-y}" == yes ]]
}
# Explicit component flags take precedence over prompts.
if [[ "${interactive}" == 1 && "${selected}" == 0 && -r /dev/tty ]]; then
    ask "Install CLI?" || install_cli=0
    ask "Install language server?" || install_lsp=0
    ask "Fetch runtime dependencies?" || install_runtime=0
    if [[ -z "${project}" && "${uninstall}" == 0 ]]; then
        read -r -p "[orust] Create a starter project? [y/N] " answer </dev/tty || true
        if [[ "${answer:-n}" == y || "${answer:-n}" == Y || "${answer:-n}" == yes ]]; then
            read -r -p "[orust] Project directory [hello-orust] " project </dev/tty || true
            project="${project:-hello-orust}"
        fi
    fi
fi

remove_tool() {
    local name="$1"
    if [[ -f "${bin_dir}/${name}" || -L "${bin_dir}/${name}" ]]; then
        rm -f "${bin_dir}/${name}"
        say "Removed ${name}"
    elif [[ -f "${bin_dir}/${name}.exe" ]]; then
        rm -f "${bin_dir}/${name}.exe"
        say "Removed ${name}.exe"
    fi
}
if [[ "${uninstall}" == 1 ]]; then
    if [[ "${install_cli}" == 1 ]]; then
        for tool in orust rustplain cargo-plain; do remove_tool "${tool}"; done
    fi
    if [[ "${install_lsp}" == 1 ]]; then remove_tool orust-lsp; fi
    say "Uninstall complete. Cargo's shared dependency cache was left intact."
    exit 0
fi

command -v git >/dev/null || fail "Git is required"
if ! command -v "${cargo_command}" >/dev/null; then
    if [[ "${interactive}" == 1 && -r /dev/tty ]]; then
        ask "Install Rust and Cargo using rustup?" || fail "Cargo is required"
    fi
    command -v curl >/dev/null || fail "curl is required to install Rust: https://rustup.rs"
    say "Installing Rust and Cargo with rustup"
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
    export PATH="${bin_dir}:${PATH}"
    command -v "${cargo_command}" >/dev/null || fail "Cargo is still unavailable"
fi
workspace="$(mktemp -d "${TMPDIR:-/tmp}/orust-source.XXXXXX")"
trap 'rm -rf "${workspace}"' EXIT
say "Cloning ${ref} from ${repository}"
git clone --quiet --depth 1 --branch "${ref}" "${repository}" "${workspace}/source"
export CARGO_TARGET_DIR="${workspace}/target"
cd "${workspace}/source"

packages=()
if [[ "${install_cli}" == 1 ]]; then packages+=(-p orust-cli -p rustplain-cli); fi
if [[ "${install_lsp}" == 1 ]]; then packages+=(-p orust-lsp); fi
if [[ "${install_cli}" == 1 || "${install_lsp}" == 1 ]]; then
    attempts="${ORUST_RETRIES:-3}"
    delay="${ORUST_RETRY_DELAY:-2}"
    [[ "${attempts}" =~ ^[1-9][0-9]*$ && "${delay}" =~ ^[0-9]+$ ]] || fail "invalid retry settings"
    attempt=1
    until "${cargo_command}" build --release --locked "${packages[@]}"; do
        ((attempt < attempts)) || fail "build failed after ${attempts} attempts"
        sleep "$((delay * attempt))"
        attempt=$((attempt + 1))
    done
    mkdir -p "${bin_dir}"
    install_tool() {
        local name="$1" suffix=""
        if [[ ! -f "${CARGO_TARGET_DIR}/release/${name}" ]]; then suffix=".exe"; fi
        cp "${CARGO_TARGET_DIR}/release/${name}${suffix}" "${bin_dir}/${name}${suffix}"
        say "Installed ${name} to ${bin_dir}"
    }
    if [[ "${install_cli}" == 1 ]]; then
        for tool in orust rustplain cargo-plain; do install_tool "${tool}"; done
    fi
    if [[ "${install_lsp}" == 1 ]]; then install_tool orust-lsp; fi
fi
if [[ "${install_runtime}" == 1 && "${install_cli}" == 0 ]]; then
    "${cargo_command}" check --locked -p orust-runtime
    say "Runtime dependencies are available in Cargo's cache"
fi
if [[ "${install_analyzer}" == 1 ]] && ! command -v rust-analyzer >/dev/null; then
    "${rustup_command}" component add rust-analyzer || say "Rust Analyzer could not be installed"
fi
if [[ -n "${project}" ]]; then
    cli_path="${bin_dir}/orust"
    if [[ ! -x "${cli_path}" ]]; then cli_path="${cli_path}.exe"; fi
    [[ -x "${cli_path}" ]] || fail "the CLI is required to create a project"
    cd "${start_dir}"
    "${cli_path}" new "${project}"
fi
say "Add ${bin_dir} to PATH if it is not already present."
