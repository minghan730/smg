[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
# PowerShell script: Auto-detect and start Docker Desktop and Milvus

# Locate a docker-compose file to use for Milvus. Try several common names in order.
$candidates = @(
    "milvus-docker-compose.yml",
    "milvus-docker-compose-china.yml",
    "docker-compose.yml",
    "milvus-docker-compose.yaml",
    "milvus-docker-compose-china.yaml",
    "docker-compose.yaml"
)
$composeFile = $null
foreach ($name in $candidates) {
    $path = Join-Path $PSScriptROOT $name
    if (Test-Path $path) {
        $composeFile = $path
        Write-Host "[INFO] Using compose file: $name"
        break
    }
}
if (-not $composeFile) {
    Write-Host "[ERROR] No compose file found. Please add one of: $($candidates -join ', ') to the script directory."
    exit 1
}

# Check if Docker Desktop is running
$dockerProcess = Get-Process -Name "Docker Desktop" -ErrorAction SilentlyContinue
if (-not $dockerProcess) {
    Write-Host "[INFO] Docker Desktop not detected, trying to start..."
    Start-Process -FilePath "C:\Program Files\Docker\Docker\Docker Desktop.exe"
    Start-Sleep -Seconds 10
} else {
    Write-Host "[INFO] Docker Desktop is running."
}

# Check if Docker service is available
$maxTries = 12
$try = 0
while ($try -lt $maxTries) {
    $dockerInfo = docker info 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[INFO] Docker service is ready."
        break
    }
    Start-Sleep -Seconds 5
    $try++
}
if ($try -eq $maxTries) {
    Write-Host "[ERROR] Docker service startup timeout. Please check Docker Desktop status."
    exit 1
}

# Check docker compose command
# Check docker compose command
# We'll detect whether the Docker Compose plugin ("docker compose") or the
# standalone "docker-compose" is available. When invoking later, call the
# executable appropriately (call 'docker' with 'compose' subcommand, or
# call 'docker-compose' directly). This avoids trying to execute the string
# "docker compose" as a single command name which PowerShell can't find.
$composeType = $null
try {
    # Try Docker CLI plugin: `docker compose version`
    & docker compose version 2>$null
    if ($LASTEXITCODE -eq 0) {
        $composeType = 'plugin'
    }
} catch {
    # ignore
}
if (-not $composeType) {
    try {
        & docker-compose version 2>$null
        if ($LASTEXITCODE -eq 0) {
            $composeType = 'standalone'
        }
    } catch {
        # ignore
    }
}
if (-not $composeType) {
    Write-Host "[ERROR] docker compose or docker-compose not found. Please check Docker installation."
    exit 1
}

# Start Milvus if not running
$milvusStatus = docker ps --filter "name=milvus-standalone" --format "{{.Names}}"
if (-not $milvusStatus) {
    Write-Host "[INFO] Milvus not running, starting..."
    # Invoke compose safely depending on how compose is available
    if ($composeType -eq 'plugin') {
        # Call "docker" executable with "compose" subcommand
        & docker compose -f $composeFile up -d
    } else {
        # Call the standalone docker-compose binary
        & docker-compose -f $composeFile up -d
    }
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[INFO] Milvus start command executed."
    } else {
        Write-Host "[ERROR] Milvus failed to start. Please check compose output."
        exit 1
    }
} else {
    Write-Host "[INFO] Milvus is running."
}
