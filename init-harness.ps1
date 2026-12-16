<#
.SYNOPSIS
    Scaffolds a .harness/ cartridge and .agents/ marker into a target repository.
.DESCRIPTION
    Copies templates/harness-cartridge and templates/workspace-agents to the target
    repository with placeholder substitution ({{PROJECT_NAME}}, {{PRIMARY_REPO}},
    {{BASE_BRANCH}}, {{VERIFY_CMD}}, {{TOPOLOGY}}, {{PROJECT_SLUG}}, {{TODAY_DATE}}).

    By default, uses Junction-Isolated topology (cartridge stored in a sibling
    <PrimaryRepo>-harness directory and linked via directory junction at .harness/,
    with .harness/ and .agents/ added to .gitignore). Pass -InRepo to store
    .harness/ directly inside the repository.
.EXAMPLE
    .\init-harness.ps1 -TargetRepo "D:\Documents\my-app" -ProjectName "MyApp"
.EXAMPLE
    .\init-harness.ps1 -TargetRepo "D:\Documents\my-app" -ProjectName "MyApp" -VerifyCmd "pnpm test" -InRepo
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetRepo,

    [string]$ProjectName,

    [string]$PrimaryRepo,

    [string]$BaseBranch = 'main',

    [string]$VerifyCmd = '',

    [string]$HarnessDir,

    [switch]$InRepo,

    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$cartridgeTemplate = Join-Path $PSScriptRoot 'templates\harness-cartridge'
$agentsTemplate = Join-Path $PSScriptRoot 'templates\workspace-agents'

foreach ($dir in @($cartridgeTemplate, $agentsTemplate)) {
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) {
        throw "Required template directory not found: $dir"
    }
}

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Resolve-NormalizedPath {
    param([Parameter(Mandatory = $true)][string]$Path)
    return ([System.IO.Path]::GetFullPath($Path)).TrimEnd('\', '/')
}

function ConvertTo-JsonFragment {
    param([Parameter(Mandatory = $true)][string]$Value)
    $serialized = ConvertTo-Json -InputObject $Value -Compress
    return $serialized.Substring(1, $serialized.Length - 2)
}

function ConvertTo-ProjectSlug {
    param([Parameter(Mandatory = $true)][string]$Name)
    $slug = ($Name.ToUpperInvariant() -replace '[^A-Z0-9]+', '-').Trim('-')
    if ([string]::IsNullOrWhiteSpace($slug)) {
        return 'APP'
    }
    return $slug
}

function Get-DetectedStack {
    param([Parameter(Mandatory = $true)][string]$RepoRoot)

    $hasArtisan = Test-Path -LiteralPath (Join-Path $RepoRoot 'artisan') -PathType Leaf
    $hasComposer = Test-Path -LiteralPath (Join-Path $RepoRoot 'composer.json') -PathType Leaf
    if ($hasArtisan -and $hasComposer) {
        return @{ Name = 'Laravel'; VerifyCmd = 'php artisan test' }
    }
    if ($hasComposer) {
        return @{ Name = 'PHP'; VerifyCmd = 'vendor\bin\phpunit' }
    }
    if ((Test-Path -LiteralPath (Join-Path $RepoRoot 'pyproject.toml') -PathType Leaf) -or
        (Test-Path -LiteralPath (Join-Path $RepoRoot 'pytest.ini') -PathType Leaf) -or
        (Test-Path -LiteralPath (Join-Path $RepoRoot 'requirements.txt') -PathType Leaf)) {
        return @{ Name = 'Python'; VerifyCmd = 'pytest' }
    }
    if (Test-Path -LiteralPath (Join-Path $RepoRoot 'go.mod') -PathType Leaf) {
        return @{ Name = 'Go'; VerifyCmd = 'go test ./...' }
    }
    if (Test-Path -LiteralPath (Join-Path $RepoRoot 'pubspec.yaml') -PathType Leaf) {
        return @{ Name = 'Flutter/Dart'; VerifyCmd = 'flutter test' }
    }
    if (Test-Path -LiteralPath (Join-Path $RepoRoot 'pnpm-lock.yaml') -PathType Leaf) {
        return @{ Name = 'Node (pnpm)'; VerifyCmd = 'pnpm test' }
    }
    if (Test-Path -LiteralPath (Join-Path $RepoRoot 'package.json') -PathType Leaf) {
        return @{ Name = 'Node (npm)'; VerifyCmd = 'npm test' }
    }
    return @{ Name = 'Generic'; VerifyCmd = 'npm test' }
}

function Test-GitTracksPath {
    param(
        [Parameter(Mandatory = $true)][string]$RepoRoot,
        [Parameter(Mandatory = $true)][string]$RelativePath
    )
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        return $false
    }
    try {
        $tracked = & git -C $RepoRoot ls-files -- $RelativePath 2>$null
        return ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace(($tracked -join '')))
    } catch {
        return $false
    }
}

function Test-ValidJson {
    param([Parameter(Mandatory = $true)][string]$JsonText)
    # PowerShell 5.1 ConvertFrom-Json rejects case-distinct JSON keys (e.g. reviewer vs REVIEWER).
    if ($PSVersionTable.PSVersion.Major -ge 7) {
        $doc = [System.Text.Json.JsonDocument]::Parse($JsonText)
        $doc.Dispose()
    } else {
        Add-Type -AssemblyName System.Web.Extensions
        $serializer = New-Object System.Web.Script.Serialization.JavaScriptSerializer
        $null = $serializer.DeserializeObject($JsonText)
    }
}

function Remove-ExistingPathSafely {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }
    $item = Get-Item -LiteralPath $Path -Force
    $isReparse = [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    if ($isReparse) {
        [System.IO.Directory]::Delete($Path)
    } else {
        Remove-Item -LiteralPath $Path -Recurse -Force
    }
}

function Copy-TemplateTree {
    param(
        [Parameter(Mandatory = $true)][string]$SourceDir,
        [Parameter(Mandatory = $true)][string]$DestinationDir,
        [Parameter(Mandatory = $true)][hashtable]$PlainTokens,
        [Parameter(Mandatory = $true)][hashtable]$JsonTokens,
        [switch]$AllowExisting
    )

    if (-not (Test-Path -LiteralPath $DestinationDir -PathType Container)) {
        New-Item -ItemType Directory -Path $DestinationDir -Force | Out-Null
    }

    $sourceNormalized = Resolve-NormalizedPath -Path $SourceDir

    Get-ChildItem -LiteralPath $sourceNormalized -Directory -Recurse -Force | ForEach-Object {
        $rel = $_.FullName.Substring($sourceNormalized.Length).TrimStart('\', '/')
        $targetSubdir = Join-Path $DestinationDir $rel
        if (-not (Test-Path -LiteralPath $targetSubdir -PathType Container)) {
            New-Item -ItemType Directory -Path $targetSubdir -Force | Out-Null
        }
    }

    Get-ChildItem -LiteralPath $sourceNormalized -File -Recurse -Force | ForEach-Object {
        $rel = $_.FullName.Substring($sourceNormalized.Length).TrimStart('\', '/')
        $destFile = Join-Path $DestinationDir $rel
        $destParent = Split-Path -Parent $destFile
        if (-not (Test-Path -LiteralPath $destParent -PathType Container)) {
            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
        }

        if ($AllowExisting -and (Test-Path -LiteralPath $destFile -PathType Leaf)) {
            return
        }

        $content = [System.IO.File]::ReadAllText($_.FullName, $utf8NoBom)
        $tokens = if ($_.Extension -ieq '.json') { $JsonTokens } else { $PlainTokens }
        foreach ($key in $tokens.Keys) {
            $content = $content.Replace($key, $tokens[$key])
        }
        [System.IO.File]::WriteAllText($destFile, $content, $utf8NoBom)
    }
}

function Update-GitIgnoreEntries {
    param(
        [Parameter(Mandatory = $true)][string]$RepoRoot,
        [Parameter(Mandatory = $true)][string[]]$Entries
    )

    $gitIgnorePath = Join-Path $RepoRoot '.gitignore'
    $existingLines = @()
    if (Test-Path -LiteralPath $gitIgnorePath -PathType Leaf) {
        $rawLines = Get-Content -LiteralPath $gitIgnorePath
        if ($null -ne $rawLines) {
            $existingLines = @($rawLines)
        }
    }

    $missing = @()
    foreach ($entry in $Entries) {
        $trimmed = $entry.TrimEnd('/')
        $alreadyPresent = $false
        foreach ($line in $existingLines) {
            $clean = $line.Trim()
            if ($clean -eq $entry -or $clean -eq $trimmed -or $clean -eq "/$entry" -or $clean -eq "/$trimmed") {
                $alreadyPresent = $true
                break
            }
        }
        if (-not $alreadyPresent) {
            $missing += $entry
        }
    }

    if ($missing.Count -eq 0) {
        return $false
    }

    $block = @()
    if ($existingLines.Count -gt 0 -and -not [string]::IsNullOrWhiteSpace($existingLines[-1])) {
        $block += ''
    }
    $block += '# Local Antigravity harness & workspace agent config (junction-isolated)'
    $block += $missing

    $allLines = @($existingLines) + $block
    $output = ($allLines -join "`n") + "`n"
    [System.IO.File]::WriteAllText($gitIgnorePath, $output, $utf8NoBom)
    return $true
}

$repoCreated = $false
if (-not (Test-Path -LiteralPath $TargetRepo -PathType Container)) {
    New-Item -ItemType Directory -Path $TargetRepo -Force | Out-Null
    $repoCreated = $true
}

$resolvedRepo = Resolve-NormalizedPath -Path $TargetRepo
$repoLeaf = Split-Path -Leaf $resolvedRepo

if ([string]::IsNullOrWhiteSpace($PrimaryRepo)) {
    $PrimaryRepo = $repoLeaf
}
if ([string]::IsNullOrWhiteSpace($ProjectName)) {
    $ProjectName = $PrimaryRepo
}

$topology = if ($InRepo) { 'in-repo' } else { 'junction-isolated' }
$projectSlug = ConvertTo-ProjectSlug -Name $ProjectName
$todayDate = (Get-Date).ToString('yyyy-MM-dd')
$isGitRepo = Test-Path -LiteralPath (Join-Path $resolvedRepo '.git')
$detectedStack = Get-DetectedStack -RepoRoot $resolvedRepo

if ([string]::IsNullOrWhiteSpace($VerifyCmd)) {
    $VerifyCmd = $detectedStack.VerifyCmd
}
if (-not $isGitRepo -and -not $PSBoundParameters.ContainsKey('BaseBranch')) {
    $BaseBranch = 'local (non-Git)'
}

$plainTokens = @{
    '{{PROJECT_NAME}}' = $ProjectName
    '{{PRIMARY_REPO}}' = $PrimaryRepo
    '{{BASE_BRANCH}}'  = $BaseBranch
    '{{VERIFY_CMD}}'   = $VerifyCmd
    '{{TOPOLOGY}}'     = $topology
    '{{PROJECT_SLUG}}' = $projectSlug
    '{{TODAY_DATE}}'   = $todayDate
}

$jsonTokens = @{}
foreach ($key in $plainTokens.Keys) {
    $jsonTokens[$key] = ConvertTo-JsonFragment -Value $plainTokens[$key]
}

$repoHarnessPath = Join-Path $resolvedRepo '.harness'
$repoAgentsPath = Join-Path $resolvedRepo '.agents'

if ($InRepo) {
    $physicalHarnessDir = $repoHarnessPath
} else {
    if ([string]::IsNullOrWhiteSpace($HarnessDir)) {
        $parentDir = Split-Path -Parent $resolvedRepo
        $physicalHarnessDir = Join-Path $parentDir "$PrimaryRepo-harness"
    } else {
        $physicalHarnessDir = Resolve-NormalizedPath -Path $HarnessDir
    }
}

if (Test-Path -LiteralPath $repoHarnessPath) {
    if (-not $Force) {
        throw "Target already has .harness at '$repoHarnessPath'. Re-run with -Force to replace it."
    }
    Remove-ExistingPathSafely -Path $repoHarnessPath
}

if (-not $InRepo -and (Test-Path -LiteralPath $physicalHarnessDir)) {
    if (-not $Force) {
        throw "Sibling harness directory already exists at '$physicalHarnessDir'. Re-run with -Force to replace it, or pass -HarnessDir."
    }
    Remove-ExistingPathSafely -Path $physicalHarnessDir
}

Copy-TemplateTree -SourceDir $cartridgeTemplate -DestinationDir $physicalHarnessDir -PlainTokens $plainTokens -JsonTokens $jsonTokens

# Ensure standard empty cartridge directories exist even after fresh git clones.
foreach ($relDir in @('docs\adr', 'evidence', 'reports', 'tickets', '_archive')) {
    $fullSubdir = Join-Path $physicalHarnessDir $relDir
    if (-not (Test-Path -LiteralPath $fullSubdir -PathType Container)) {
        New-Item -ItemType Directory -Path $fullSubdir -Force | Out-Null
    }
}

if (-not $InRepo) {
    New-Item -ItemType Junction -Path $repoHarnessPath -Target $physicalHarnessDir | Out-Null
}

Copy-TemplateTree -SourceDir $agentsTemplate -DestinationDir $repoAgentsPath -PlainTokens $plainTokens -JsonTokens $jsonTokens -AllowExisting:(-not $Force)

$gitIgnoreUpdated = $false
$agentsTrackedByGit = $false
if (-not $InRepo) {
    $hasExistingGitIgnore = Test-Path -LiteralPath (Join-Path $resolvedRepo '.gitignore') -PathType Leaf
    if ($isGitRepo) {
        $agentsTrackedByGit = Test-GitTracksPath -RepoRoot $resolvedRepo -RelativePath '.agents'
    }
    if ($isGitRepo -or $hasExistingGitIgnore) {
        $entriesToIgnore = if ($agentsTrackedByGit) { @('.harness/') } else { @('.harness/', '.agents/') }
        $gitIgnoreUpdated = Update-GitIgnoreEntries -RepoRoot $resolvedRepo -Entries $entriesToIgnore
    }
}

# Self-validate generated JSON and STATUS.md budget.
$configPath = Join-Path $repoHarnessPath 'configs\workspace-config.json'
$statusPath = Join-Path $repoHarnessPath 'STATUS.md'
Test-ValidJson -JsonText ([System.IO.File]::ReadAllText($configPath, $utf8NoBom))
$statusInfo = Get-Item -LiteralPath $statusPath
$statusLines = @(Get-Content -LiteralPath $statusPath).Count
if ($statusLines -gt 110 -or $statusInfo.Length -gt 14336) {
    throw "Generated STATUS.md exceeded guard.mjs budget ($statusLines lines, $($statusInfo.Length) bytes)."
}

Write-Host ""
Write-Host "Harness cartridge initialized successfully." -ForegroundColor Green
if ($repoCreated) {
    Write-Host "Created target repo : $resolvedRepo"
} else {
    Write-Host "Target repository   : $resolvedRepo"
}
Write-Host "Project / Slug      : $ProjectName ($projectSlug)"
Write-Host "Detected Stack      : $($detectedStack.Name)"
Write-Host "Primary Repo / Base : $PrimaryRepo ($BaseBranch)"
Write-Host "Git Repository      : $isGitRepo"
Write-Host "Verify Command      : $VerifyCmd"
Write-Host "Topology            : $topology"
if ($InRepo) {
    Write-Host "Cartridge Location  : $repoHarnessPath (in-repo)"
} else {
    Write-Host "Cartridge Location  : $physicalHarnessDir"
    Write-Host "Repository Junction : $repoHarnessPath -> $physicalHarnessDir"
    Write-Host ".gitignore Updated  : $gitIgnoreUpdated"
    if ($agentsTrackedByGit) {
        Write-Host ".agents/ Preserved  : Tracked by Git; only .harness/ was added to .gitignore" -ForegroundColor Yellow
    }
}
Write-Host "Workspace Agents    : $repoAgentsPath"
Write-Host "Self-Check          : workspace-config.json valid JSON | STATUS.md $statusLines lines, $($statusInfo.Length) bytes"
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Tailor .harness/PROJECT_CONTEXT.md and .harness/configs/workspace-config.json for your stack."
Write-Host "  2. Rename .agents/skills/project-guardrails/SKILL.example.md to your project's guardrail skill."
Write-Host "  3. Open $resolvedRepo in Antigravity and start a new chat; persona-sync will activate automatically."
