[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('x86_64-pc-windows-msvc','aarch64-pc-windows-msvc')]
    [string]$Target,
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string]$Wix,
    [Parameter(Mandatory)][string]$Inno
)
$ErrorActionPreference = 'Stop'
if ($Version -notmatch '^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$') { throw 'Expected an MSI-compatible three-part version.' }
$parts = @($Version.Split('.') | ForEach-Object { [uint64]$_ })
if ($parts[0] -gt 255 -or $parts[1] -gt 255 -or $parts[2] -gt 65535) { throw 'Version exceeds MSI limits.' }

$root = Split-Path $PSScriptRoot -Parent
$arch = if ($Target.StartsWith('aarch64-')) { 'arm64' } else { 'x64' }
$innoArch = if ($arch -eq 'arm64') { 'arm64' } else { 'x64os' }
# WiX requires an explicit stable GUID for a per-user component with a registry key path and files.
$cliComponentGuid = if ($arch -eq 'arm64') { 'CAC47962-F658-4D05-BEA2-C8E13F225950' } else { '2856F9FB-E5C2-481C-B2C4-A35C2D508610' }
$expected = if ($arch -eq 'arm64') { 0xAA64 } else { 0x8664 }
$dist = [IO.Directory]::CreateDirectory((Join-Path $root release-dist)).FullName
$stage = Join-Path ([IO.Path]::GetTempPath()) ('pst-windows-' + [guid]::NewGuid().ToString('N'))
$stem = "pst-pst-pst-v$Version-$Target"
$msi = Join-Path $dist "$stem.msi"
$setup = Join-Path $dist "$stem-setup.exe"
$fixture = Join-Path $root 'crates/cli/tests/fixtures/empty.pst'

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with $LASTEXITCODE" }
}
function Invoke-Installer([string]$Program, [string]$Arguments, [string]$Log = '') {
    $proc = Start-Process -FilePath $Program -ArgumentList $Arguments -PassThru -Wait
    if ($proc.ExitCode -ne 0) {
        if ($Log -and (Test-Path -LiteralPath $Log)) { Get-Content -LiteralPath $Log -Tail 50 | Out-Host }
        throw "$Program exited with $($proc.ExitCode)"
    }
}

function Assert-Installed([string]$Dir) {
    $exe = Join-Path $Dir 'pst-pst-pst.exe'
    if ((Get-FileHash -LiteralPath $exe).Hash -ne $payloadHash) { throw 'Installed binary differs from the native release binary.' }
    $reported = & $exe --version
    if ($LASTEXITCODE -ne 0 -or $reported -ne "pst-pst-pst $Version") { throw "Unexpected installed version: $reported" }
    $info = & $exe info $fixture
    if ($LASTEXITCODE -ne 0 -or ($info | ConvertFrom-Json).format -ne 'unicode-pst') { throw 'Installed CLI could not read the PST fixture.' }
    $folders = & $exe folders $fixture
    if ($LASTEXITCODE -ne 0 -or (@($folders | ForEach-Object { ($_ | ConvertFrom-Json).path }) -notcontains '/Deleted Items')) {
        throw 'Installed CLI did not find the fixture folder.'
    }
    if ((Get-FileHash -LiteralPath $fixture).Hash -ne $fixtureHash) { throw 'PST fixture was altered.' }
}

[IO.Directory]::CreateDirectory($stage) | Out-Null
try {
    $native = Join-Path $root 'target/release/pst-pst-pst.exe'
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($native))
    try {
        if ($reader.ReadUInt16() -ne 0x5A4D) { throw 'Input binary is not a PE image.' }
        $reader.BaseStream.Position = 0x3c
        $reader.BaseStream.Position = $reader.ReadUInt32()
        if ($reader.ReadUInt32() -ne 0x4550 -or $reader.ReadUInt16() -ne $expected) {
            throw "Input binary does not match $Target."
        }
    } finally { $reader.Dispose() }
    Copy-Item -LiteralPath $native -Destination $stage
    $payloadHash = (Get-FileHash -LiteralPath $native).Hash
    $fixtureHash = (Get-FileHash -LiteralPath $fixture).Hash
    $license = Get-Content -Raw -LiteralPath (Join-Path $root 'license')
    $notice = Get-Content -Raw -LiteralPath (Join-Path $root 'crates/cli/license-outlook-pst.txt')
    Set-Content -Encoding utf8 -LiteralPath (Join-Path $stage 'LICENSE.txt') -Value "$license`n`nMicrosoft outlook-pst license`n`n$notice"

    Invoke-Checked $Wix @('build','-arch',$arch,'-d',"Version=$Version",'-d',"Payload=$stage",'-d',"CliComponentGuid=$cliComponentGuid",'-o',$msi,
        (Join-Path $root 'packaging/windows/pst-pst-pst.wxs'))
    Invoke-Checked $Inno @("/DPstVersion=$Version","/DPstArchitecture=$innoArch","/DPstPayload=$stage",
        "/DPstOutput=$dist","/DPstBasename=$stem-setup",(Join-Path $root 'packaging/windows/pst-pst-pst.iss'))

    # Fail before touching any existing installation. This script runs on clean CI runners.
    $msiDir = Join-Path $env:LOCALAPPDATA 'pst-pst-pst-msi'
    $setupDir = Join-Path $env:LOCALAPPDATA 'pst-pst-pst-setup'
    if ((Test-Path -LiteralPath $msiDir) -or (Test-Path -LiteralPath $setupDir)) { throw 'Expected a clean runner.' }
    $msiLog = Join-Path $stage 'msi.log'
    Invoke-Installer 'msiexec.exe' "/i `"$msi`" /qn /norestart /l*v `"$msiLog`"" $msiLog
    try { Assert-Installed $msiDir }
    finally {
        $uninstallLog = Join-Path $stage 'uninstall.log'
        Invoke-Installer 'msiexec.exe' "/x `"$msi`" /qn /norestart /l*v `"$uninstallLog`"" $uninstallLog
    }
    if (Test-Path -LiteralPath (Join-Path $msiDir 'pst-pst-pst.exe')) { throw 'MSI uninstall left the CLI installed.' }

    $setupLog = Join-Path $stage 'setup.log'
    Invoke-Installer $setup "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG=`"$setupLog`"" $setupLog
    try { Assert-Installed $setupDir }
    finally {
        $uninstaller = Join-Path $setupDir 'unins000.exe'
        Invoke-Installer $uninstaller '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
    }
    if (Test-Path -LiteralPath (Join-Path $setupDir 'pst-pst-pst.exe')) { throw 'Setup uninstall left the CLI installed.' }
    Remove-Item -LiteralPath (Join-Path $dist "$stem.wixpdb") -Force -ErrorAction SilentlyContinue
} finally {
    Remove-Item -LiteralPath $stage -Recurse -Force
}
