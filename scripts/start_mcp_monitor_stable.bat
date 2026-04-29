@echo off
chcp 65001 >nul
REM ============================================
REM MCP Health Monitor - Inicio Estable
REM Inicia el monitor sin bloquear la consola
REM y garantiza estabilidad en ejecución prolongada
REM ============================================

title MCP Monitor - Modo Estable

echo.
echo ============================================
echo   MCP Health Monitor - Modo Estable
echo ============================================
echo.

REM Verificar que existe el script Python
if not exist "mcp_health_monitor_v2.py" (
    echo [ERROR] No se encontró mcp_health_monitor_v2.py
    echo Asegúrate de ejecutar este script desde la carpeta scripts\
    pause
    exit /b 1
)

REM Crear directorio de logs si no existe
if not exist "..\logs" mkdir "..\logs"

REM ============================================
REM OPCION 1: Iniciar en consola (para debug)
REM ============================================
echo [OPCION 1] Iniciar en modo consola (visible)
echo     - Verás todos los logs en tiempo real
echo     - Presiona Ctrl+C para detener
echo.
echo [OPCION 2] Iniciar en modo background (recomendado)
echo     - Corre sin bloquear esta ventana
echo     - Usa: taskkill /F /IM python.exe para detener
echo.

choice /C 12 /N /M "Selecciona opcion (1 o 2): "

if %errorlevel% equ 1 goto :CONSOLA
goto :BACKGROUND

:CONSOLA
echo.
echo Iniciando en modo consola...
echo Presiona Ctrl+C para detener el monitor
echo.
python mcp_health_monitor_v2.py --config "C:\Users\Miguel\Documents\Aplicaciones\2Sistema hibrido con WSL\mcp\mcp_config_optimized.json" --interval 30
goto :END

:BACKGROUND
echo.
echo Iniciando en modo background...
echo.
echo El monitor está corriendo sin ventana.
echo Para detenerlo ejecuta: taskkill /F /IM python.exe
echo O usa el Administrador de Tareas
echo.
echo Ver logs en: ..\logs\mcp_monitor_v2.log
echo.

REM Iniciar con pythonw (sin ventana de consola)
start "MCP Monitor" /MIN pythonw mcp_health_monitor_v2.py --config "C:\Users\Miguel\Documents\Aplicaciones\2Sistema hibrido con WSL\mcp\mcp_config_optimized.json" --interval 30

echo [OK] Monitor iniciado en segundo plano
echo.
timeout /t 3 >nul

:END
exit
