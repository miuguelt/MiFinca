#Requires -Version 5.1
<#
.SYNOPSIS
    Sistema de Persistencia Definitiva MCP DevBrain
    
.DESCRIPTION
    Instala un sistema robusto que garantiza que los MCPs sobrevivan
    a reinicios de Windows y funcionen automáticamente.
    
    Componentes:
    1. Servicio Windows (simulado via Task Scheduler)
    2. Watchdog de procesos
    3. Health checks periódicos
    4. Auto-reinicio en fallos
    5. Logs de auditoría

.EXAMPLE
    .\MCP_Persistencia_Definitiva.ps1 -Install
    Instala el sistema de persistencia

.EXAMPLE
    .\MCP_Persistencia_Definitiva.ps1 -Test
    Prueba la recuperación simulando fallos
#>

[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$Uninstall,
    [switch]$Start,
    [switch]$Stop,
    [switch]$Status,
    [switch]$Test,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootDir = Split-Path -Parent $ScriptDir
$LogDir = Join-Path $RootDir "logs"
$ServiceName = "DevBrain-MCP-Persistencia"
$TaskName = "DevBrain-MCP-AutoStart"
$MCPBasePath = "C:\Users\Miguel\Documents\Aplicaciones\2Sistema hibrido con WSL\mcp"

# Configuración de servicios
$Services = @(
    @{ Name = "dashboard-server"; Exe = "go\dashboard-server\dashboard-server-v2.exe"; Port = 8091; Delay = 0; Critical = $true },
    @{ Name = "mcp-gateway"; Exe = "go\mcp-gateway.exe"; Port = 7800; Delay = 3; Critical = $true },
    @{ Name = "mcp-gpu-bridge"; Exe = "bin\mcp-gpu-bridge.exe"; Port = 7801; Delay = 6; Critical = $false },
    @{ Name = "mcp-npu-bridge"; Exe = "bin\mcp-npu-bridge.exe"; Port = 7802; Delay = 9; Critical = $false }
)

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $logEntry = "[$timestamp] [$Level] $Message"
    $logFile = Join-Path $LogDir "mcp_persistencia.log"
    
    Add-Content -Path $logFile -Value $logEntry -ErrorAction SilentlyContinue
    
    $color = switch ($Level) {
        "ERROR" { "Red" }
        "WARN" { "Yellow" }
        "SUCCESS" { "Green" }
        default { "Cyan" }
    }
    Write-Host $logEntry -ForegroundColor $color
}

function Test-ServiceHealth {
    param([int]$Port)
    try {
        $response = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3 -ErrorAction Stop
        return @{ Healthy = $true; Response = $response }
    } catch {
        return @{ Healthy = $false; Error = $_.Exception.Message }
    }
}

function Get-ServiceProcess {
    param([string]$ServiceName)
    return Get-Process | Where-Object { $_.ProcessName -like "*$ServiceName*" } | Select-Object -First 1
}

function Start-MCPService {
    param([hashtable]$Service)
    
    $exePath = Join-Path $MCPBasePath $Service.Exe
    
    if (-not (Test-Path $exePath)) {
        Write-Log "No encontrado: $exePath" "ERROR"
        return $false
    }
    
    # Verificar si ya está corriendo y saludable
    $existing = Get-ServiceProcess -ServiceName $Service.Name
    if ($existing) {
        $health = Test-ServiceHealth -Port $Service.Port
        if ($health.Healthy) {
            Write-Log "$($Service.Name) ya está saludable (PID: $($existing.Id))" "SUCCESS"
            return $true
        } else {
            Write-Log "$($Service.Name) existe pero no responde, reiniciando..." "WARN"
            Stop-Process -Id $existing.Id -Force -ErrorAction SilentlyContinue
            Start-Sleep -Seconds 2
        }
    }
    
    # Delay escalonado
    if ($Service.Delay -gt 0) {
        Start-Sleep -Seconds $Service.Delay
    }
    
    try {
        $svcArgs = if ($Service.Port) { @("--port", $Service.Port) } else { @() }
        $proc = Start-Process -FilePath $exePath -ArgumentList $svcArgs -WindowStyle Hidden -PassThru
        
        # Esperar health check (hasta 45 segundos)
        for ($i = 0; $i -lt 45; $i++) {
            Start-Sleep -Seconds 1
            
            $proc.Refresh()
            if ($proc.HasExited) {
                Write-Log "$($Service.Name) terminó inesperadamente" "ERROR"
                return $false
            }
            
            $health = Test-ServiceHealth -Port $Service.Port
            if ($health.Healthy) {
                Write-Log "$($Service.Name) iniciado correctamente (PID: $($proc.Id))" "SUCCESS"
                return $true
            }
        }
        
        Write-Log "$($Service.Name) timeout en health check" "WARN"
        return $false
        
    } catch {
        Write-Log "Error iniciando $($Service.Name): $($_.Exception.Message)" "ERROR"
        return $false
    }
}

function Stop-AllServices {
    Write-Log "Deteniendo todos los servicios MCP..." "WARN"
    foreach ($svc in $Services) {
        $proc = Get-ServiceProcess -ServiceName $svc.Name
        if ($proc) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
            Write-Log "Detenido $($svc.Name) (PID: $($proc.Id))" "INFO"
        }
    }
}

function Install-Persistence {
    Write-Log "=== INSTALANDO SISTEMA DE PERSISTENCIA ===" "INFO"
    
    # 1. Crear directorio de logs
    if (-not (Test-Path $LogDir)) {
        New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
        Write-Log "Creado directorio de logs: $LogDir" "SUCCESS"
    }
    
    # 2. Eliminar tarea existente si hay
    $existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($existingTask) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Log "Tarea anterior eliminada" "INFO"
    }
    
    # 3. Crear script de inicio
    $startupScript = @"
# MCP DevBrain - Inicio automático post-reinicio
`$ErrorActionPreference = "Stop"
`$LogDir = "$LogDir"
`$Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

Add-Content -Path (Join-Path `$LogDir "mcp_startup.log") -Value "[`$Timestamp] Iniciando servicios MCP despues de reinicio..."

# Iniciar cada servicio
& "$PSCommandPath" -Start

Add-Content -Path (Join-Path `$LogDir "mcp_startup.log") -Value "[`$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] Servicios iniciados"
"@
    
    $startupPath = Join-Path $ScriptDir "MCP_Startup_Auto.ps1"
    $startupScript | Out-File $startupPath -Encoding UTF8
    Write-Log "Script de inicio creado: $startupPath" "SUCCESS"
    
    # 4. Crear tarea programada (inicio automático)
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startupPath`""
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
    
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Description "Inicia automaticamente los servicios MCP DevBrain al iniciar sesion" | Out-Null
    Write-Log "Tarea programada creada: $TaskName" "SUCCESS"
    
    # 5. Crear watchdog script
    $watchdogScript = @"
# MCP Watchdog - Monitoreo continuo
while (`$true) {
    & "$PSCommandPath" -Start
    Start-Sleep -Seconds 60
}
"@
    $watchdogPath = Join-Path $ScriptDir "MCP_Watchdog.ps1"
    $watchdogScript | Out-File $watchdogPath -Encoding UTF8
    Write-Log "Watchdog creado: $watchdogPath" "SUCCESS"
    
    # 6. Crear acceso directo en Startup (fallback)
    $startupFolder = [Environment]::GetFolderPath("Startup")
    $shortcutPath = Join-Path $startupFolder "MCP_DevBrain.lnk"
    
    $WshShell = New-Object -ComObject WScript.Shell
    $shortcut = $WshShell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = "powershell.exe"
    $shortcut.Arguments = "-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startupPath`""
    $shortcut.WorkingDirectory = $ScriptDir
    $shortcut.Save()
    Write-Log "Acceso directo en Startup creado: $shortcutPath" "SUCCESS"
    
    Write-Log "=== INSTALACIÓN COMPLETADA ===" "SUCCESS"
    Write-Log "Los servicios se iniciarán automáticamente al reiniciar" "INFO"
}

function Uninstall-Persistence {
    Write-Log "=== DESINSTALANDO SISTEMA ===" "WARN"
    
    # Detener servicios
    Stop-AllServices
    
    # Eliminar tarea programada
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Log "Tarea programada eliminada" "SUCCESS"
    }
    
    # Eliminar acceso directo
    $startupFolder = [Environment]::GetFolderPath("Startup")
    $shortcutPath = Join-Path $startupFolder "MCP_DevBrain.lnk"
    if (Test-Path $shortcutPath) {
        Remove-Item $shortcutPath -Force
        Write-Log "Acceso directo eliminado" "SUCCESS"
    }
    
    Write-Log "=== DESINSTALACIÓN COMPLETADA ===" "SUCCESS"
}

function Start-AllServices {
    Write-Log "=== INICIANDO SERVICIOS MCP ===" "INFO"
    $results = @()
    
    foreach ($svc in $Services) {
        $result = Start-MCPService -Service $svc
        $results += [PSCustomObject]@{
            Service = $svc.Name
            Success = $result
            Port = $svc.Port
        }
    }
    
    $successCount = ($results | Where-Object { $_.Success }).Count
    Write-Log "Servicios iniciados: $successCount/$($Services.Count)" $(if ($successCount -eq $Services.Count) { "SUCCESS" } else { "WARN" })
    
    return $results
}

function Show-Status {
    Write-Log "=== ESTADO DE SERVICIOS ===" "INFO"
    
    $allHealthy = $true
    foreach ($svc in $Services) {
        $proc = Get-ServiceProcess -ServiceName $svc.Name
        $health = Test-ServiceHealth -Port $svc.Port
        
        $status = if ($proc -and $health.Healthy) {
            "✅ SALUDABLE"
        } elseif ($proc) {
            $allHealthy = $false
            "⚠️ CORRIENDO (sin health)"
        } else {
            $allHealthy = $false
            "❌ DETENIDO"
        }
        
        Write-Log "$($svc.Name) [$($svc.Port)] - $status" $(if ($health.Healthy) { "SUCCESS" } else { "WARN" })
    }
    
    # Verificar persistencia
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
        Write-Log "Persistencia: ✅ Instalada ($TaskName)" "SUCCESS"
    } else {
        Write-Log "Persistencia: ❌ No instalada" "WARN"
    }
    
    return $allHealthy
}

function Test-Recovery {
    Write-Log "=== PRUEBA DE RECUPERACIÓN ===" "INFO"
    Write-Log "Simulando fallo de servicios..." "WARN"
    
    # Detener un servicio no crítico
    $testService = $Services | Where-Object { -not $_.Critical } | Select-Object -First 1
    if ($testService) {
        $proc = Get-ServiceProcess -ServiceName $testService.Name
        if ($proc) {
            Stop-Process -Id $proc.Id -Force
            Write-Log "Servicio $($testService.Name) detenido para prueba" "WARN"
            
            Start-Sleep -Seconds 3
            
            # Intentar recuperación
            $result = Start-MCPService -Service $testService
            if ($result) {
                Write-Log "✅ RECUPERACIÓN EXITOSA" "SUCCESS"
            } else {
                Write-Log "❌ Fallo en recuperación" "ERROR"
            }
        }
    }
}

# ============================================
# MAIN
# ============================================

if ($Install) {
    Install-Persistence
    Start-AllServices | Out-Null
    Show-Status | Out-Null
} elseif ($Uninstall) {
    Uninstall-Persistence
} elseif ($Start) {
    Start-AllServices | Out-Null
} elseif ($Stop) {
    Stop-AllServices
} elseif ($Status) {
    Show-Status | Out-Null
} elseif ($Test) {
    Test-Recovery
} else {
    Write-Host @"
Sistema de Persistencia Definitiva MCP DevBrain

USO:
  -Install     Instala persistencia + inicia servicios
  -Uninstall   Elimina persistencia + detiene servicios  
  -Start       Inicia servicios ahora
  -Stop        Detiene servicios
  -Status      Muestra estado actual
  -Test        Prueba recuperación de fallos

Ejemplo:
  .\MCP_Persistencia_Definitiva.ps1 -Install
"@ -ForegroundColor Cyan
}
