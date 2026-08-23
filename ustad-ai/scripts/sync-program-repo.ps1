[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ProgramRepoPath,

    [string]$ProjectFolder = "ustad-ai",

    [switch]$Push,

    [string]$CommitMessage = "feat: sync latest Ustad AI application"
)

$ErrorActionPreference = "Stop"
$ExpectedRemote = "https://github.com/comebck-pakistan/cohort-1-squad-astore"

function Invoke-Git {
    param(
        [Parameter(Mandatory = $true)][string]$Repository,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    $previousErrorAction = $ErrorActionPreference
    try {
        # Windows PowerShell can promote harmless native stderr warnings (for
        # example Git's CRLF notice) when the script otherwise uses Stop.
        $ErrorActionPreference = "Continue"
        $output = & git -C $Repository @Arguments 2>&1
        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousErrorAction
    }
    if ($exitCode -ne 0) {
        throw "Git command failed in '$Repository': git $($Arguments -join ' ')`n$($output -join "`n")"
    }
    return @($output)
}

function Normalize-GitHubRemote([string]$Remote) {
    $normalized = $Remote.Trim().ToLowerInvariant()
    if ($normalized.StartsWith("git@github.com:")) {
        $normalized = "https://github.com/" + $normalized.Substring("git@github.com:".Length)
    }
    $normalized = $normalized.TrimEnd("/")
    if ($normalized.EndsWith(".git")) {
        $normalized = $normalized.Substring(0, $normalized.Length - 4)
    }
    return $normalized
}

function Test-BlockedRelativePath([string]$RelativePath) {
    $normalized = $RelativePath.Replace("\", "/")
    $lower = $normalized.ToLowerInvariant()
    $segments = $lower.Split("/", [System.StringSplitOptions]::RemoveEmptyEntries)
    $blockedDirectories = @(
        ".git", "node_modules", ".venv", "venv", "env", "__pycache__",
        ".pytest_cache", "dist", "build", ".output", ".vinxi", ".tanstack",
        ".nitro", ".wrangler", "coverage", "logs"
    )

    if ($segments | Where-Object { $blockedDirectories -contains $_ }) {
        return $true
    }
    if ($segments | Where-Object { $_ -eq ".env" -or $_.StartsWith(".env.") }) {
        return $true
    }
    if ($lower.StartsWith("question_ingestion/archive/") -or
        $lower.StartsWith("question_ingestion/review/")) {
        return $true
    }
    if ($lower -eq "question_ingestion/import_questions.py") {
        return $true
    }

    $leaf = [System.IO.Path]::GetFileName($lower)
    $extension = [System.IO.Path]::GetExtension($leaf)
    if (@(".db", ".sqlite", ".sqlite3", ".pdf", ".log", ".npy", ".npz") -contains $extension) {
        return $true
    }
    if ($leaf.EndsWith("~") -or $leaf.EndsWith(".tmp") -or $leaf.EndsWith(".temp")) {
        return $true
    }
    if ($leaf -match "(embedding|vector).*(dump|export)") {
        return $true
    }
    return $false
}

function Test-SafeTextFiles {
    param(
        [Parameter(Mandatory = $true)][string]$Root,
        [Parameter(Mandatory = $true)][string[]]$RelativePaths
    )

    $textExtensions = @(
        ".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".toml", ".md",
        ".txt", ".csv", ".sql", ".ps1", ".yaml", ".yml", ".lock", ".gitignore"
    )
    $patterns = [ordered]@{
        private_key = "-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"
        github_token = "gh[pousr]_[A-Za-z0-9_]{20,}"
        database_password_uri = "postgres(?:ql)?://[^\s:/]+:[^\s@/]+@"
        jwt_token = "eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
        google_api_key = "AIza[0-9A-Za-z_-]{30,}"
        configured_secret = ('(?i)(GEMINI_' + 'API_KEY|SUPABASE_' + 'SERVICE_ROLE_KEY|' +
            'GITHUB_' + 'TOKEN|OAUTH_' + 'CLIENT_SECRET)\s*[:=]\s*[''"][^''"]{10,}')
        personal_absolute_path = '(?i)[A-Z]:\\Users\\[^\\\s]+\\'
    }

    $findings = New-Object System.Collections.Generic.List[string]
    foreach ($relativePath in $RelativePaths) {
        $fullPath = Join-Path $Root $relativePath
        if (-not (Test-Path -LiteralPath $fullPath -PathType Leaf)) {
            continue
        }
        $extension = [System.IO.Path]::GetExtension($fullPath).ToLowerInvariant()
        $leaf = [System.IO.Path]::GetFileName($fullPath).ToLowerInvariant()
        if (($textExtensions -notcontains $extension) -and $leaf -notin @(".gitignore", ".prettierignore", ".prettierrc")) {
            continue
        }
        $content = Get-Content -LiteralPath $fullPath -Raw -ErrorAction Stop
        foreach ($category in $patterns.Keys) {
            if ($relativePath -eq "scripts/sync-program-repo.ps1" -and $category -eq "configured_secret") {
                continue
            }
            if ($content -match $patterns[$category]) {
                $findings.Add("$category`t$relativePath")
            }
        }
    }

    if ($findings.Count -gt 0) {
        Write-Error "Safety scan failed. Only categories and paths are shown:`n$($findings -join "`n")"
    }
}

$scriptPath = $MyInvocation.MyCommand.Path
$sourceCandidate = Split-Path -Parent (Split-Path -Parent $scriptPath)
$sourceRootOutput = @(Invoke-Git -Repository $sourceCandidate -Arguments @("rev-parse", "--show-toplevel"))
$sourceRoot = $sourceRootOutput[0]
$sourceRoot = [System.IO.Path]::GetFullPath($sourceRoot)

$programCandidate = [System.IO.Path]::GetFullPath($ProgramRepoPath)
if (-not (Test-Path -LiteralPath $programCandidate -PathType Container)) {
    throw "Program repository does not exist: $programCandidate"
}
$programRootOutput = @(Invoke-Git -Repository $programCandidate -Arguments @("rev-parse", "--show-toplevel"))
$programRoot = $programRootOutput[0]
$programRoot = [System.IO.Path]::GetFullPath($programRoot)
if ($programRoot.TrimEnd("\") -ne $programCandidate.TrimEnd("\")) {
    throw "ProgramRepoPath must be the official repository root, not a parent or nested directory."
}

$originOutput = @(Invoke-Git -Repository $programRoot -Arguments @("remote", "get-url", "origin"))
$origin = $originOutput[0]
if ((Normalize-GitHubRemote $origin) -ne $ExpectedRemote) {
    throw "Destination origin is not the expected Comebck Pakistan repository."
}

if ([System.IO.Path]::IsPathRooted($ProjectFolder) -or $ProjectFolder.Contains("..")) {
    throw "ProjectFolder must be a safe relative directory name."
}
$destination = [System.IO.Path]::GetFullPath((Join-Path $programRoot $ProjectFolder))
$programPrefix = $programRoot.TrimEnd("\") + [System.IO.Path]::DirectorySeparatorChar
if (-not $destination.StartsWith($programPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Destination escapes the official repository."
}
if (-not (Test-Path -LiteralPath $destination -PathType Container)) {
    throw "The intended destination project folder does not exist: $destination"
}

$initialStatus = Invoke-Git -Repository $programRoot -Arguments @("status", "--porcelain")
if ($initialStatus.Count -gt 0) {
    throw "The official repository must be clean before synchronization. Commit, stash, or discard its existing changes first."
}

$sourceFiles = Invoke-Git -Repository $sourceRoot -Arguments @(
    "ls-files", "--cached", "--others", "--exclude-standard"
)
$allowedFiles = @(
    $sourceFiles |
        ForEach-Object { $_.Replace("\", "/") } |
        Where-Object { $_ -and -not (Test-BlockedRelativePath $_) } |
        Sort-Object -Unique
)
if ($allowedFiles.Count -eq 0) {
    throw "No application source files were selected for synchronization."
}

Test-SafeTextFiles -Root $sourceRoot -RelativePaths $allowedFiles

$stagingRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("ustad-program-sync-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $stagingRoot | Out-Null
try {
    foreach ($relativePath in $allowedFiles) {
        $sourceFile = Join-Path $sourceRoot $relativePath
        $stagedFile = Join-Path $stagingRoot $relativePath
        $stagedParent = Split-Path -Parent $stagedFile
        if (-not (Test-Path -LiteralPath $stagedParent)) {
            New-Item -ItemType Directory -Path $stagedParent -Force | Out-Null
        }
        Copy-Item -LiteralPath $sourceFile -Destination $stagedFile -Force
    }

    & robocopy $stagingRoot $destination /MIR /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -gt 7) {
        throw "Robocopy synchronization failed with exit code $LASTEXITCODE."
    }
}
finally {
    if (Test-Path -LiteralPath $stagingRoot) {
        Remove-Item -LiteralPath $stagingRoot -Recurse -Force
    }
}

$destinationFiles = Get-ChildItem -LiteralPath $destination -Recurse -File | ForEach-Object {
    $_.FullName.Substring($destination.TrimEnd("\").Length).TrimStart("\").Replace("\", "/")
}
Test-SafeTextFiles -Root $destination -RelativePaths @($destinationFiles)

Write-Host "Synchronization complete: $destination"
Write-Host "Official repository status:"
& git -C $programRoot status --short
Write-Host "Official repository diff summary:"
& git -C $programRoot diff --stat

if (-not $Push) {
    Write-Host "Stopped before commit/push. Re-run with -Push from a clean official repository to publish."
    exit 0
}

$branchOutput = @(Invoke-Git -Repository $programRoot -Arguments @("branch", "--show-current"))
$branch = $branchOutput[0]
if (-not $branch -or $branch -eq "main") {
    throw "Push mode requires a non-main feature branch, per the official repository contribution rules."
}

$status = Invoke-Git -Repository $programRoot -Arguments @("status", "--porcelain")
$outsideChanges = @($status | Where-Object {
    $path = if ($_.Length -gt 3) { $_.Substring(3).Replace("\", "/") } else { "" }
    -not ($path -eq $ProjectFolder -or $path.StartsWith("$ProjectFolder/"))
})
if ($outsideChanges.Count -gt 0) {
    throw "Refusing to commit because changes exist outside '$ProjectFolder'."
}

Test-SafeTextFiles -Root $destination -RelativePaths @($destinationFiles)
Invoke-Git -Repository $programRoot -Arguments @("diff", "--check") | Out-Null
Invoke-Git -Repository $programRoot -Arguments @("add", "--", $ProjectFolder) | Out-Null
& git -C $programRoot diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "No application changes to commit or push."
    exit 0
}
if ($LASTEXITCODE -ne 1) {
    throw "Unable to inspect staged changes."
}

Invoke-Git -Repository $programRoot -Arguments @("diff", "--cached", "--check") | Out-Null
Invoke-Git -Repository $programRoot -Arguments @("commit", "-m", $CommitMessage) | ForEach-Object { Write-Host $_ }
Invoke-Git -Repository $programRoot -Arguments @("push", "-u", "origin", $branch) | ForEach-Object { Write-Host $_ }
