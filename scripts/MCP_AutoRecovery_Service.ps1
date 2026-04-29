#Requires -Version 5.1
<#
.SYNOPSIS
    Servicio de Recuperación Automática MCP DevBrain (Versión Hardened v4.5)
    
.DESCRIPTION
    - Inicia automáticamente al reiniciar Windows (via Scheduled Task)
    - Mantiene MCPs vivos independientemente del IDE
    - Health checks cada 10 segundos con timeouts estrictos
    - Auto-reinicio en caso de fallos o cuelgues
    - Prevención de múltiples instancias (Mutex)
    - Inicio no-bloqueante para bridges de hardware (NPU/GPU)
#>

[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$Uninstall,
    [switch]$Start,
    [switch]$Stop,
    [switch]$Status,
    [switch]$Run,           # Modo servicio (loop infinito)
    [int]$HealthInterval = 10
)

$ErrorActionPreference = "Stop"

# Configuración
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir = Split-Path -Parent $ScriptDir
$LogDir = Join-Path $RootDir "logs"
$LogFile = Join-Path $LogDir "mcp_autorecovery.log"
$MCPBasePath = "C:\Users\Miguel\Documents\Aplicaciones\2Sistema hibrido con WSL\mcp"

# Servicios MCP (SSoT - Single Source of Truth)
$MCP_SERVICES = @(
    @{
        Name = "mcp-lightning-proxy-v3"
        DisplayName = "DevBrain Gateway"
        Executable = "go\mcp-lightning-proxy-v3.exe"
        Port = 8010
        Args = @("stdio", "--port", "8010")
        Critical = $true
        StartupDelay = 0
    },
    @{
        Name = "mcp-gpu-bridge"
        DisplayName = "GPU Bridge"
        Executable = "go\mcp-gpu-bridge.exe"
        Port = 7800
        Args = @("--port", "7800")
        Critical = $false
        StartupDelay = 2
    },
    @{
        Name = "mcp-npu-bridge"
        DisplayName = "NPU Bridge"
        Executable = "go\mcp-npu-bridge.exe"
        Port = 7801
        Args = @("--port", "7801")
        Critical = $false
        StartupDelay = 5 # Más tiempo para el NPU
    },
    @{
        Name = "dashboard-server-v2"
        DisplayName = "DevBrain Dashboard"
        Executable = "go\dashboard-server\dashboard-server-v2.exe"
        Port = 8091
        Args = @()
        Critical = $true
        StartupDelay = 0
    }
)

# Colores para logs
$Colors = @{ Info = "Cyan"; Success = "Green"; Warning = "Yellow"; Error = "Red"; Critical = "Magenta" }

function Write-Log {
    param([string]$Message, [string]$Level = "Info")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logEntry = "[$timestamp] [$Level] $Message"
    if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Path $LogDir -Force | Out-Null }
    Add-Content -Path $LogFile -Value $logEntry -ErrorAction SilentlyContinue
    if (-not $Run) { Write-Host $logEntry -ForegroundColor $Colors[$Level] }
}

function Test-Port {
    param([int]$Port)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $ar = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        if ($ar.AsyncWaitHandle.WaitOne(500)) {
            $client.EndConnect($ar)
            return $true
        }
        return $false
    } catch { return $false }
    finally { $client.Close() }
}

function Test-Health {
    param([int]$Port)
    try {
        $response = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3 -ErrorAction Stop
        return @{ Success = $true; Response = $response }
    } catch { return @{ Success = $false; Error = $_.Exception.Message } }
}

function Get-ServiceProcess {
    param([string]$ServiceName)
    return Get-Process | Where-Object { $_.ProcessName -like "*$ServiceName*" } | Select-Object -First 1
}

function Start-MCPService {
    param([hashtable]$Service)
    
    $exePath = Join-Path $MCPBasePath $Service.Executable
    if (-not (Test-Path $exePath)) {
        Write-Log "ERROR: No encontrado $exePath" "Error"
        return $false
    }
    
    try {
        $existing = Get-ServiceProcess -ServiceName $Service.Name
        if ($existing) {
            $health = Test-Health -Port $Service.Port
            if ($health.Success) {
                return $true # Ya está saludable
            }
            Write-Log "$($Service.DisplayName) está colgado (PID: $($existing.Id)), reiniciando..." "Warning"
            Stop-MCPService -Service $Service | Out-Null
        }
        
        Write-Log "Iniciando $($Service.DisplayName)..." "Info"
        $startArgs = @{
            FilePath = $exePath
            WindowStyle = "Hidden"
            PassThru = $true
            WorkingDirectory = (Split-Path $exePath)
        }
        if ($Service.Args -and $Service.Args.Count -gt 0) {
            $startArgs["ArgumentList"] = $Service.Args
        }
        
        $proc = Start-Process @startArgs
        
        # Espera asíncrona limitada
        $maxWait = 15 # Reducido para no bloquear el loop
        for ($i = 0; $i -lt $maxWait; $i++) {
            Start-Sleep -Seconds 1
            if ($proc.HasExited) { return $false }
            if (Test-Port -Port $Service.Port) {
                Write-Log "✓ $($Service.DisplayName) iniciado (PID: $($proc.Id))" "Success"
                return $true
            }
        }
        Write-Log "⌛ $($Service.DisplayName) iniciando en segundo plano..." "Info"
        return $true # Dejamos que siga iniciando
    } catch {
        Write-Log "Fallo al iniciar $($Service.DisplayName): $($_.Exception.Message)" "Error"
        return $false
    }
}

function Stop-MCPService {
    param([hashtable]$Service)
    $procName = [System.IO.Path]::GetFileNameWithoutExtension($Service.Executable)
    Write-Log "Deteniendo $procName..." "Warning"
    try {
        taskkill.exe /F /IM "$procName*" /T 2>$null
        Start-Sleep -Seconds 1
    } catch {}
}

function Show-Status {
    Write-Log "=== ESTADO MCP ===" "Info"
    $healthy = 0
    foreach ($svc in $MCP_SERVICES) {
        $portOk = Test-Port -Port $svc.Port
        $health = if ($portOk) { Test-Health -Port $svc.Port } else { @{ Success = $false } }
        $status = if ($health.Success) { "HEALTHY"; $healthy++ } elseif ($portOk) { "UNRESPONSIVE" } else { "DOWN" }
        Write-Log "• $($svc.DisplayName.PadRight(15)) [$status] Puerto: $($svc.Port)" $(if ($health.Success) { "Success" } else { "Error" })
    }
    Write-Log "Resumen: $healthy/$($MCP_SERVICES.Count) operativos" $(if ($healthy -eq $MCP_SERVICES.Count) { "Success" } else { "Warning" })
}

function Run-MonitorLoop {
    # Check Mutex para evitar instancias duplicadas
    $mutex = New-Object System.Threading.Mutex($false, "DevBrainMCPRecoveryMutex")
    if (-not $mutex.WaitOne(0)) {
        Write-Log "Ya hay una instancia del monitor ejecutándose. Saliendo." "Warning"
        return
    }

    Write-Log "=== SERVICIO DE RECUPERACIÓN INICIADO (Modo Hardened) ===" "Success"
    
    try {
        while ($true) {
            foreach ($service in $MCP_SERVICES) {
                $portOk = Test-Port -Port $service.Port
                $health = if ($portOk) { Test-Health -Port $service.Port } else { @{ Success = $false } }
                
                if (-not $health.Success) {
                    Write-Log "Recuperando $($service.DisplayName)..." "Warning"
                    Start-MCPService -Service $service | Out-Null
                }
            }
            Start-Sleep -Seconds $HealthInterval
        }
    } catch {
        Write-Log "ERROR CRITICO EN LOOP: $($_.Exception.Message)" "Critical"
    } finally {
        $mutex.ReleaseMutex()
        $mutex.Dispose()
    }
}

# MAIN
if ($Install) {
    $taskName = "DevBrain-MCP-AutoRecovery"
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Run"
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description "Resiliencia MCP DevBrain" | Out-Null
    Write-Log "✓ Servicio instalado." "Success"
} elseif ($Start) {
    foreach ($s in $MCP_SERVICES) { Start-MCPService -Service $s | Out-Null }
    Show-Status
} elseif ($Stop) {
    foreach ($s in $MCP_SERVICES) { Stop-MCPService -Service $s | Out-Null }
} elseif ($Status) {
    Show-Status
} elseif ($Run) {
    Run-MonitorLoop
} else {
    Write-Host "Uso: -Start | -Stop | -Status | -Install | -Uninstall" -ForegroundColor Cyan
}

