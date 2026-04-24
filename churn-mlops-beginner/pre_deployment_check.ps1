#!/usr/bin/env powershell
<#
.SYNOPSIS
Pre-Deployment Verification Script
Runs all checks before deploying Docker containers to catch issues early

.DESCRIPTION
This script validates configuration, Docker setup, and network connectivity
before starting the deployment. Prevents common issues from occurring.

.EXAMPLE
.\pre_deployment_check.ps1
#>

param(
    [switch]$Force,
    [switch]$Verbose
)

$ErrorActionPreference = "Continue"
$issues = @()
$warnings = @()
$success = @()

function Test-DockerInstalled {
    try {
        $result = docker --version 2>$null
        if ($LASTEXITCODE -eq 0) {
            $success += "✅ Docker is installed: $result"
            return $true
        }
    }
    catch {}
    $issues += "❌ Docker is not installed or not in PATH"
    return $false
}

function Test-DockerDaemonRunning {
    try {
        docker ps -q > $null 2>&1
        if ($LASTEXITCODE -eq 0) {
            $success += "✅ Docker daemon is running"
            return $true
        }
    }
    catch {}
    $issues += "❌ Docker daemon is not responding"
    return $false
}

function Test-ConfigurationFile {
    if (-not (Test-Path "litellm_config.yaml")) {
        $issues += "❌ Missing: litellm_config.yaml"
        return $false
    }
    
    $config = Get-Content "litellm_config.yaml" -Raw
    
    # Check for common mistakes
    if ($config -match 'host\.docker\.internal.*:8001') {
        $issues += "❌ FOUND ERROR: host.docker.internal used for ml-api"
        $issues += "          Use 'http://ml-api:8001/v1' instead"
        return $false
    }
    
    if ($config -match 'localhost:8001|127\.0\.0\.1:8001') {
        $issues += "❌ FOUND ERROR: localhost/127.0.0.1 used for ml-api"
        $issues += "          Use 'http://ml-api:8001/v1' instead"
        return $false
    }
    
    if ($config -match 'http://ml-api:8001') {
        $success += "✅ litellm_config.yaml: Correct ml-api endpoint detected"
        return $true
    }
    
    $warnings += "⚠️  litellm_config.yaml: Could not verify ml-api endpoint"
    return $true
}

function Test-DockerComposeFile {
    if (-not (Test-Path "docker-compose.yml")) {
        $issues += "❌ Missing: docker-compose.yml"
        return $false
    }
    
    $compose = Get-Content "docker-compose.yml" -Raw
    
    # Check for required services
    foreach ($service in @("ml-api", "litellm-proxy", "postgres")) {
        if ($compose -match "container_name:\s*$service") {
            $success += "✅ Service found in docker-compose.yml: $service"
        }
        else {
            $warnings += "⚠️  Service not found in docker-compose.yml: $service"
        }
    }
    
    # Check network configuration
    if ($compose -match 'networks:') {
        $success += "✅ Docker network configured"
        return $true
    }
    else {
        $issues += "❌ Docker network not configured in docker-compose.yml"
        return $false
    }
}

function Test-RequiredFiles {
    $required = @(
        "Dockerfile.ml-api-full",
        "Dockerfile.proxy",
        "ml_api_wrapper.py",
        "requirements.txt"
    )
    
    $allFound = $true
    foreach ($file in $required) {
        if (Test-Path $file) {
            $success += "✅ Found: $file"
        }
        else {
            $issues += "❌ Missing: $file"
            $allFound = $false
        }
    }
    
    return $allFound
}

function Test-PortsAvailable {
    $ports = @(4000, 8000, 8001, 5435)
    
    foreach ($port in $ports) {
        $connection = Test-NetConnection -ComputerName localhost -Port $port -ErrorAction SilentlyContinue
        if ($connection.TcpTestSucceeded) {
            $warnings += "⚠️  Port $port is already in use"
        }
        else {
            $success += "✅ Port $port is available"
        }
    }
}

function Test-ValidationScripts {
    $scripts = @(
        "validate_docker_config.py",
        "startup_verification.py"
    )
    
    foreach ($script in $scripts) {
        if (Test-Path $script) {
            $success += "✅ Found validation script: $script"
        }
        else {
            $warnings += "⚠️  Validation script missing: $script"
        }
    }
}

# Run all tests
Write-Host "`n" + ("="*80)
Write-Host "🔍 PRE-DEPLOYMENT VERIFICATION"
Write-Host ("="*80)

Write-Host "`n📋 Checking Docker Setup..."
$dockerOk = Test-DockerInstalled
if ($dockerOk) {
    Test-DockerDaemonRunning > $null
}

Write-Host "`n⚙️  Checking Configuration Files..."
Test-ConfigurationFile > $null
Test-DockerComposeFile > $null
Test-RequiredFiles > $null

Write-Host "`n🔌 Checking Ports..."
Test-PortsAvailable > $null

Write-Host "`n📝 Checking Validation Scripts..."
Test-ValidationScripts > $null

# Print report
Write-Host "`n" + ("="*80)
Write-Host "📊 PRE-DEPLOYMENT REPORT"
Write-Host ("="*80)

if ($success.Count -gt 0) {
    Write-Host "`n✅ SUCCESS ($($success.Count)):"
    foreach ($msg in $success) {
        Write-Host "   $msg"
    }
}

if ($warnings.Count -gt 0) {
    Write-Host "`n⚠️  WARNINGS ($($warnings.Count)):"
    foreach ($msg in $warnings) {
        Write-Host "   $msg"
    }
}

if ($issues.Count -gt 0) {
    Write-Host "`n❌ ERRORS ($($issues.Count)):"
    foreach ($msg in $issues) {
        Write-Host "   $msg"
    }
}

Write-Host "`n" + ("="*80)

if ($issues.Count -gt 0) {
    Write-Host "❌ PRE-DEPLOYMENT CHECKS FAILED"
    Write-Host "`nPlease fix the errors above before deploying"
    if (-not $Force) {
        Write-Host "`nTo force deployment anyway, run: .\pre_deployment_check.ps1 -Force"
        exit 1
    }
}
else {
    Write-Host "✅ PRE-DEPLOYMENT CHECKS PASSED - Safe to Deploy!"
    Write-Host "`nNext steps:"
    Write-Host "  1. docker-compose build"
    Write-Host "  2. docker-compose up -d"
    Write-Host "  3. python startup_verification.py"
}

Write-Host ("="*80 + "`n")
exit 0
