$ErrorActionPreference = 'Stop'

# Install a published ORust release without Git or a local Rust build.
$Repository = if ($env:ORUST_REPOSITORY) { $env:ORUST_REPOSITORY } else { 'Whales-Group/Orust' }
$Version = if ($env:ORUST_VERSION) { $env:ORUST_VERSION } else { 'latest' }
$OrustHome = if ($env:ORUST_HOME) { $env:ORUST_HOME } else { Join-Path $env:USERPROFILE '.orust' }

function Fail($Message) {
    throw "[orust] error: $Message"
}

function Test-RustToolchain {
    if (-not (Get-Command rustc -ErrorAction SilentlyContinue) -or
        -not (Get-Command cargo -ErrorAction SilentlyContinue)) { return $false }
    $previousAutoInstall = $env:RUSTUP_AUTO_INSTALL
    Push-Location $Temp
    try {
        # Avoid downloading a project-specific override while checking Rust.
        $env:RUSTUP_AUTO_INSTALL = '0'
        & rustc --version 2>$null | Out-Null
        $rustcOk = $LASTEXITCODE -eq 0
        & cargo --version 2>$null | Out-Null
        return ($rustcOk -and $LASTEXITCODE -eq 0)
    }
    catch { return $false }
    finally {
        $env:RUSTUP_AUTO_INSTALL = $previousAutoInstall
        Pop-Location
    }
}

function Initialize-RustToolchain {
    if (Test-RustToolchain) { return }
    $cargoHome = if ($env:CARGO_HOME) { $env:CARGO_HOME } else { Join-Path $env:USERPROFILE '.cargo' }
    $cargoBin = Join-Path $cargoHome 'bin'
    $originalPath = $env:Path
    if (Test-Path $cargoBin) {
        $env:Path = "$originalPath;$cargoBin"
        if (Test-RustToolchain) { $script:RustPathDir = $cargoBin; return }
        $env:Path = "$cargoBin;$originalPath"
        if (Test-RustToolchain) { $script:RustPathDir = $cargoBin; return }
        if (Test-Path (Join-Path $cargoBin 'rustup.exe')) { $env:Path = "$cargoBin;$originalPath" }
        else { $env:Path = $originalPath }
    }
    if ($env:ORUST_INSTALL_RUST -eq '0') {
        Write-Host '[orust] Skipping Rust setup. Install Rust and Cargo before building: https://rustup.rs/'
        return
    }
    if (Get-Command rustup -ErrorAction SilentlyContinue) {
        Write-Host '[orust] No working Rust toolchain found. Installing stable with the minimal profile.'
        & rustup toolchain install stable --profile minimal
        if ($LASTEXITCODE -ne 0) { Fail 'could not install the Rust toolchain' }
        & rustup default stable
        if ($LASTEXITCODE -ne 0) { Fail 'could not set the default Rust toolchain' }
    }
    else {
        Write-Host '[orust] Installing Rust and Cargo through rustup (stable, minimal profile)'
        $target = if ($Architecture -eq 'Arm64') { 'aarch64-pc-windows-msvc' } else { 'x86_64-pc-windows-msvc' }
        $url = "https://static.rust-lang.org/rustup/dist/$target/rustup-init.exe"
        $installer = Join-Path $Temp 'rustup-init.exe'
        $checksum = Join-Path $Temp 'rustup-init.sha256'
        Invoke-WebRequest $url -UseBasicParsing -OutFile $installer
        Invoke-WebRequest "$url.sha256" -UseBasicParsing -OutFile $checksum
        $expectedHash = ((Get-Content $checksum -Raw).Trim() -split '\s+')[0]
        $actualHash = (Get-FileHash $installer -Algorithm SHA256).Hash
        if ($actualHash -ne $expectedHash) { Fail 'rustup installer checksum verification failed' }
        & $installer -y --profile minimal --default-toolchain stable
        if ($LASTEXITCODE -ne 0) { Fail 'rustup installation failed' }
    }
    if (Test-Path $cargoBin) {
        $env:Path = "$cargoBin;$env:Path"
        $script:RustPathDir = $cargoBin
    }
    if (-not (Test-RustToolchain)) { Fail 'Rust setup did not provide working rustc and cargo; check your rustup configuration' }
}

$script:RustPathDir = $null

if ($Version -eq 'latest') {
    $release = Invoke-RestMethod "https://api.github.com/repos/$Repository/releases/latest"
    $Version = $release.tag_name
}
$Version = $Version.TrimStart('v')
if ($Version -notmatch '^\d+\.\d+\.\d+([.-][a-zA-Z0-9.-]+)?$') { Fail 'invalid release version' }
$Tag = "v$Version"
$Architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
$Asset = switch ($Architecture) {
    'X64' { 'windows-x86_64' }
    'Arm64' { 'windows-aarch64' }
    default { Fail "unsupported Windows architecture: $Architecture" }
}
$Archive = "orust-$Version-$Asset.zip"
$BaseUrl = "https://github.com/$Repository/releases/download/$Tag"
$Temp = Join-Path ([System.IO.Path]::GetTempPath()) ("orust-install-" + [Guid]::NewGuid())
$VersionDir = Join-Path $OrustHome "versions\$Version"
$BinDir = Join-Path $OrustHome 'bin'

try {
    New-Item -ItemType Directory -Force -Path $Temp | Out-Null
    Write-Host "[orust] Downloading ORust $Version for $Asset"
    Invoke-WebRequest "$BaseUrl/$Archive" -UseBasicParsing -OutFile (Join-Path $Temp $Archive)
    Invoke-WebRequest "$BaseUrl/SHA256SUMS" -UseBasicParsing -OutFile (Join-Path $Temp 'SHA256SUMS')

    $expected = ((Get-Content (Join-Path $Temp 'SHA256SUMS') | Where-Object { $_ -match [regex]::Escape($Archive) } | Select-Object -First 1) -split '\s+')[0]
    if (-not $expected) { Fail "SHA256SUMS does not contain $Archive" }
    $actual = (Get-FileHash (Join-Path $Temp $Archive) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected.ToLowerInvariant()) { Fail "checksum verification failed for $Archive" }

    Initialize-RustToolchain

    if (Test-Path $VersionDir) { Remove-Item $VersionDir -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $VersionDir, $BinDir | Out-Null
    Expand-Archive (Join-Path $Temp $Archive) -DestinationPath $VersionDir -Force
    $Tools = @('orust.exe', 'orust-lsp.exe', 'rustplain.exe', 'cargo-plain.exe')
    foreach ($Tool in $Tools) {
        if (-not (Test-Path (Join-Path $VersionDir $Tool))) { Fail "release archive does not contain $Tool" }
    }
    if (-not (Test-Path (Join-Path $VersionDir 'runtime/Cargo.toml'))) { Fail 'release archive does not contain the runtime' }
    # Keep the versioned runtime next to the executables on PATH.
    $RuntimeDir = Join-Path $BinDir 'runtime'
    if (Test-Path $RuntimeDir) { Remove-Item $RuntimeDir -Recurse -Force }
    Copy-Item (Join-Path $VersionDir 'runtime') $RuntimeDir -Recurse
    foreach ($Tool in $Tools) {
        Copy-Item (Join-Path $VersionDir $Tool) (Join-Path $BinDir $Tool) -Force
    }

    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $newPaths = @($BinDir)
    if ($script:RustPathDir) { $newPaths += $script:RustPathDir }
    $entries = @($userPath -split ';' | Where-Object { $_ -and $_ -notin $newPaths })
    [Environment]::SetEnvironmentVariable('Path', (($entries + $newPaths) -join ';'), 'User')
    Write-Host "[orust] Installed ORust tools and runtime to $BinDir"
    Write-Host '[orust] Open a new PowerShell window, then run: orust --version'
    Write-Host "[orust] For this session: `$env:Path = '$BinDir;' + `$env:Path"
}
finally {
    if (Test-Path $Temp) { Remove-Item $Temp -Recurse -Force }
}
