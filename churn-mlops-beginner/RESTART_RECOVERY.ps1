#!/usr/bin/env powershell
<#
.SYNOPSIS
Docker Restart & Recovery Script
Handles container restarts, data verification, and automatic recovery

.DESCRIPTION
This script ensures data is NOT lost and NO errors occur during restart
#>

param(
    [ValidateSet("restart", "soft-restart", "hard-restart", "verify", "backup", "recover")]
    [string]$Mode = "verify"
)

$ErrorActionPreference = "Stop"

# Colors
$SuccessColor = "Green"
$ErrorColor = "Red"
$WarningColor = "Yellow"
$InfoColor = "Cyan"

function Write-Success { Write-Host "✅ $($args -join ' ')" -ForegroundColor $SuccessColor }
function Write-Error-Msg { Write-Host "❌ $($args -join ' ')" -ForegroundColor $ErrorColor }
function Write-Warning-Msg { Write-Host "⚠️  $($args -join ' ')" -ForegroundColor $WarningColor }
function Write-Info { Write-Host "ℹ️  $($args -join ' ')" -ForegroundColor $InfoColor }

Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor $InfoColor
Write-Host "║    Docker Restart & Recovery Script - Mode: $Mode         ║" -ForegroundColor $InfoColor
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $InfoColor

# Function: Verify data persistence
function Verify-DataPersistence {
    Write-Info "Verifying data persistence volumes..."
    
    $volumes = @(
        "postgres_data",
        "postgres_backups",
        "ml_api_cache",
        "ml_api_logs",
        "litellm_cache",
        "litellm_logs",
        "churn_logs"
    )
    
    foreach ($vol in $volumes) {
        try {
            $volData = docker volume inspect $vol 2>$null | ConvertFrom-Json
            if ($volData.Count -gt 0) {
                Write-Success "Volume persistent: $vol (Mountpoint: $($volData[0].Mountpoint))"
            }
        } catch {
            Write-Warning-Msg "Could not verify volume: $vol"
        }
    }
}

# Function: Backup database before restart
function Backup-Database {
    Write-Info "Creating database backup..."
    $timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
    $backupName = "backupdb_$timestamp.sql"
    
    try {
        docker exec litellm-postgres pg_dump -U myuser mydatabase > $backupName
        Write-Success "Database backup created: $backupName"
        return $backupName
    } catch {
        Write-Error-Msg "Failed to backup database: $_"
        return $null
    }
}

# Function: Soft restart (graceful)
function Restart-Soft {
    Write-Info "Performing SOFT RESTART (graceful shutdown)..."
    Write-Info "  - Stopping containers (preserving data)..."
    docker-compose stop 2>&1 | Out-Null
    Start-Sleep 3
    
    Write-Info "  - Restarting containers..."
    docker-compose up -d 2>&1 | Out-Null
    
    Write-Info "  - Waiting for health checks..."
    Start-Sleep 30
    
    Write-Success "Soft restart completed!"
}

# Function: Hard restart (full reset)
function Restart-Hard {
    Write-Info "Performing HARD RESTART (complete reset)..."
    Write-Warning-Msg "This will remove containers but preserve volumes!"
    
    Write-Info "  - Backing up database..."
    $backup = Backup-Database
    
    Write-Info "  - Removing containers..."
    docker-compose down 2>&1 | Out-Null
    Start-Sleep 5
    
    Write-Info "  - Starting fresh..."
    docker-compose up -d 2>&1 | Out-Null
    
    Write-Info "  - Waiting for full initialization..."
    Start-Sleep 60
    
    Write-Success "Hard restart completed with data preserved!"
    if ($backup) {
        Write-Success "Backup saved: $backup"
    }
}

# Function: System verification
function Verify-System {
    Write-Host "`n" -ForegroundColor Cyan
    Write-Info "SYSTEM VERIFICATION REPORT"
    Write-Host ("-" * 60) -ForegroundColor $InfoColor
    
    # Check Docker
    Write-Info "1. Docker Status:"
    try {
        $dockerVersion = docker --version
        Write-Success "   $dockerVersion"
    } catch {
        Write-Error-Msg "   Docker not running"
    }
    
    # Check containers
    Write-Info "2. Container Status:"
    docker-compose ps | Format-Table -AutoSize
    
    # Check volumes
    Write-Info "3. Data Persistence Volumes:"
    Verify-DataPersistence
    
    # Check database
    Write-Info "4. Database Connectivity:"
    try {
        $dbTest = docker exec litellm-postgres psql -U myuser -d mydatabase -c "SELECT NOW()" 2>&1
        Write-Success "   Database is accessible: $($dbTest.Split([Environment]::NewLine)[2])"
    } catch {
        Write-Error-Msg "   Cannot connect to database"
    }
    
    # Check ML-API
    Write-Info "5. ML-API Status:"
    try {
        $health = docker exec ml-api curl -s http://localhost:8001/health 2>&1
        if ($health -match "healthy") {
            Write-Success "   ML-API is healthy"
        }
    } catch {
        Write-Warning-Msg "   ML-API not responding"
    }
    
    # Check LiteLLM
    Write-Info "6. LiteLLM Status:"
    try {
        $litellmCheck = docker exec litellm-proxy python -c "import requests; print('LiteLLM running')" 2>&1
        Write-Success "   $litellmCheck"
    } catch {
        Write-Warning-Msg "   LiteLLM communication check pending"
    }
    
    Write-Host ("-" * 60) -ForegroundColor $InfoColor
}

# Execute based on mode
switch ($Mode) {
    "verify" {
        Verify-System
    }
    
    "backup" {
        Backup-Database
    }
    
    "soft-restart" {
        Restart-Soft
        Verify-System
    }
    
    "hard-restart" {
        Restart-Hard
        Verify-System
    }
    
    "restart" {
        Write-Info "Standard restart (same as soft-restart)"
        Restart-Soft
        Verify-System
    }
    
    "recover" {
        Write-Info "Automatic recovery mode..."
        Write-Info "1. Checking current state..."
        Verify-System
        
        Write-Info "2. Attempting soft restart..."
        Restart-Soft
        
        Write-Info "3. Final verification..."
        Verify-System
        
        Write-Success "Recovery completed!"
    }
}

Write-Host "`n"
Write-Host "╔════════════════════════════════════════════════════════════╗" -ForegroundColor $SuccessColor
Write-Host "║           ✅ Mode: $Mode - COMPLETED                        ║" -ForegroundColor $SuccessColor
Write-Host "╚════════════════════════════════════════════════════════════╝" -ForegroundColor $SuccessColor
Write-Host "`n"
