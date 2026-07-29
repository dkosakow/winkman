[CmdletBinding()]
param(
    [string]$Remote = "wink@10.42.0.2",
    [string]$RemotePath = "/home/wink/player",
    [switch]$Bootstrap,
    [switch]$CompileOnly
)

$ErrorActionPreference = "Stop"

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found in PATH."
    }
}

Require-Command git
Require-Command ssh
Require-Command scp

$RepoRoot = (git rev-parse --show-toplevel).Trim()
if (-not $RepoRoot) {
    throw "Run this script from inside the WinkMan Git repository."
}

$Dirty = git -C $RepoRoot status --porcelain
if ($Dirty) {
    Write-Warning "The working tree has uncommitted changes. Deployment uses committed HEAD only."
    $answer = Read-Host "Continue with the last commit? [y/N]"
    if ($answer -notmatch '^(y|yes)$') {
        exit 1
    }
}

$Commit = (git -C $RepoRoot rev-parse --short HEAD).Trim()
$TempTar = Join-Path ([System.IO.Path]::GetTempPath()) "winkman-$Commit.tar"
$RemoteTar = "/tmp/winkman-$Commit.tar"

try {
    Write-Host "Packaging commit $Commit..."
    git -C $RepoRoot archive --format=tar --output=$TempTar HEAD

    Write-Host "Uploading to $Remote..."
    scp $TempTar "${Remote}:${RemoteTar}"

    $remoteScript = @"
set -eu
mkdir -p '$RemotePath'
tar -xf '$RemoteTar' -C '$RemotePath'
rm -f '$RemoteTar'
printf '%s\n' '$Commit' > '$RemotePath/.deployed-commit'
find '$RemotePath' -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
"@

    if ($Bootstrap) {
        $remoteScript += @"
python3 -m venv '$RemotePath/.venv'
'$RemotePath/.venv/bin/python' -m pip install --upgrade pip
'$RemotePath/.venv/bin/python' -m pip install -r '$RemotePath/requirements.txt'
"@
    }

    $remoteScript += @"
'$RemotePath/.venv/bin/python' -m py_compile '$RemotePath'/*.py
"@

    ssh $Remote $remoteScript

    if ($CompileOnly) {
        Write-Host "Deployment and compile check complete."
    } else {
        Write-Host "Deployed commit $Commit to ${Remote}:${RemotePath}."
        Write-Host "SSH in, attach tmux, stop the old process with q, and run:"
        Write-Host "  cd $RemotePath && source .venv/bin/activate && python main.py"
    }
}
finally {
    Remove-Item $TempTar -ErrorAction SilentlyContinue
}
