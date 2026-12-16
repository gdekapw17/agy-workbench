<#
.SYNOPSIS
    Installs agy-workbench plugins into Antigravity's local plugins directory.
.DESCRIPTION
    Links (default: Junction) or copies plugins from .\plugins\ into
    %USERPROFILE%\.gemini\config\plugins\ with automatic backup of any existing
    non-matching plugin folder before replacement.
.EXAMPLE
    .\install.ps1
.EXAMPLE
    .\install.ps1 -Mode Copy
.EXAMPLE
    .\install.ps1 -Plugins harness-engine,dev-engineering-kit
#>
[CmdletBinding()]
param(
    [ValidateSet('Junction', 'Copy')]
    [string]$Mode = 'Junction',

    [string]$TargetDir = (Join-Path $env:USERPROFILE '.gemini\config\plugins'),

    [string[]]$Plugins = @(),

    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$sourceRoot = Join-Path $PSScriptRoot 'plugins'
if (-not (Test-Path -LiteralPath $sourceRoot -PathType Container)) {
    throw "Plugins source directory not found: $sourceRoot"
}

function Resolve-NormalizedPath {
    param([Parameter(Mandatory = $true)][string]$Path)
    return ([System.IO.Path]::GetFullPath($Path)).TrimEnd('\', '/')
}

function Get-ReparseTarget {
    param([Parameter(Mandatory = $true)][System.IO.FileSystemInfo]$Item)
    $raw = @($Item.Target) | Select-Object -First 1
    if ([string]::IsNullOrWhiteSpace($raw)) {
        return $null
    }
    # Windows junction targets may carry the \??\ NT path prefix in PowerShell 5.1.
    $clean = $raw -replace '^\\\?\?\\', ''
    try {
        return Resolve-NormalizedPath -Path $clean
    } catch {
        return $clean.TrimEnd('\', '/')
    }
}

$availablePlugins = @(Get-ChildItem -LiteralPath $sourceRoot -Directory | Where-Object {
    Test-Path -LiteralPath (Join-Path $_.FullName 'plugin.json') -PathType Leaf
})

if ($availablePlugins.Count -eq 0) {
    throw "No valid plugins (with plugin.json) found under: $sourceRoot"
}

if ($Plugins.Count -gt 0) {
    $selectedPlugins = @()
    foreach ($name in $Plugins) {
        $match = $availablePlugins | Where-Object { $_.Name -eq $name } | Select-Object -First 1
        if (-not $match) {
            $known = ($availablePlugins | ForEach-Object { $_.Name }) -join ', '
            throw "Unknown plugin '$name'. Available plugins: $known"
        }
        $selectedPlugins += $match
    }
} else {
    $selectedPlugins = $availablePlugins
}

if (-not (Test-Path -LiteralPath $TargetDir -PathType Container)) {
    New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
}

$resolvedTargetDir = Resolve-NormalizedPath -Path $TargetDir
# Keep backups outside plugins/ so Antigravity never discovers backed-up copies as active plugins.
$backupSessionDir = Join-Path (Split-Path -Parent $resolvedTargetDir) ("plugins-backup\" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$backupUsed = $false
$results = @()

foreach ($plugin in $selectedPlugins) {
    $pluginName = $plugin.Name
    $sourcePath = Resolve-NormalizedPath -Path $plugin.FullName
    $destPath = Join-Path $resolvedTargetDir $pluginName
    $status = ''
    $backupNote = '-'

    if (Test-Path -LiteralPath $destPath) {
        $existing = Get-Item -LiteralPath $destPath -Force
        $isReparse = [bool]($existing.Attributes -band [System.IO.FileAttributes]::ReparsePoint)

        if ($Mode -eq 'Junction' -and $isReparse -and -not $Force) {
            $existingTarget = Get-ReparseTarget -Item $existing
            if ($existingTarget -and ($existingTarget -ieq $sourcePath)) {
                $results += [pscustomobject]@{
                    Plugin = $pluginName
                    Mode   = $Mode
                    Status = 'Already linked'
                    Backup = '-'
                }
                continue
            }
        }

        if ($isReparse) {
            $oldTarget = Get-ReparseTarget -Item $existing
            if (-not $backupUsed) {
                New-Item -ItemType Directory -Path $backupSessionDir -Force | Out-Null
                $backupUsed = $true
            }
            $logPath = Join-Path $backupSessionDir 'replaced-links.txt'
            $logLine = "{0}`t{1} -> {2}" -f $pluginName, $destPath, $(if ($oldTarget) { $oldTarget } else { '(unknown target)' })
            Add-Content -LiteralPath $logPath -Value $logLine -Encoding UTF8
            $backupNote = 'replaced-links.txt'

            # Directory::Delete removes only the junction reparse point without touching target files.
            [System.IO.Directory]::Delete($destPath)
        } else {
            if (-not $backupUsed) {
                New-Item -ItemType Directory -Path $backupSessionDir -Force | Out-Null
                $backupUsed = $true
            }
            $backupDest = Join-Path $backupSessionDir $pluginName
            Move-Item -LiteralPath $destPath -Destination $backupDest
            $backupNote = $backupDest
        }
    }

    if ($Mode -eq 'Junction') {
        New-Item -ItemType Junction -Path $destPath -Target $sourcePath | Out-Null
        $status = 'Linked (Junction)'
    } else {
        Copy-Item -LiteralPath $sourcePath -Destination $destPath -Recurse -Force
        $status = 'Copied'
    }

    $results += [pscustomobject]@{
        Plugin = $pluginName
        Mode   = $Mode
        Status = $status
        Backup = $backupNote
    }
}

Write-Host ""
Write-Host "agy-workbench plugin installation complete." -ForegroundColor Green
Write-Host "Target directory: $resolvedTargetDir"
if ($backupUsed) {
    Write-Host "Backup directory: $backupSessionDir" -ForegroundColor Yellow
}
Write-Host ""
$results | Format-Table -AutoSize

Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Restart or reload Antigravity so newly added local plugin directories are discovered."
Write-Host "  2. Open Customizations -> Plugins in Antigravity and enable: $($selectedPlugins.Name -join ', ')."
Write-Host "  3. Do not hand-edit ~/.gemini/config/config.json; always toggle plugins from the UI."
