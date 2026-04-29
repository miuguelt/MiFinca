#!/usr/bin/env python3
"""
MCP Health Monitor v2 - Anti-Zombie Edition
Monitor robusto con manejo seguro de procesos sin generar zombies

Características anti-zombie:
- Usa psutil para manejo robusto de procesos
- Limpia procesos huérfanos al inicio
- Manejo correcto de señales SIGTERM/SIGINT
- Espera a que los procesos hijo terminen (wait())
- Timeout estrictos para evitar procesos colgados

Uso:
    python mcp_health_monitor_v2.py [--config PATH] [--interval SECONDS] [--daemon]
"""

import subprocess
import json
import time
import sys
import os
import argparse
import signal
import shutil
import atexit
import psutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional, Any, List, Set


class ZombieProcessCleaner:
    """Limpia procesos MCP zombies/huérfanos del sistema"""
    
    # SOLO procesos MCP específicos - NO procesos del sistema
    MCP_PROCESS_NAMES = [
        'mcp-lightning-proxy',
        'mcp-lightning-proxy-v3',
        'devbrain-universal',
        'devbrain-skill'
    ]
    
    # Procesos del sistema que NUNCA deben tocarse
    PROTECTED_PROCESSES = [
        'windsurf', 'code', 'cursor', 'vscode',
        'antigravity', 'explorer', 'system',
        'csrss', 'services', 'lsass', 'winlogon'
    ]
    
    def __init__(self, logger_func):
        self.log = logger_func
        
    def find_orphaned_processes(self) -> List[psutil.Process]:
        """Encuentra procesos MCP que no tienen padre IDE"""
        orphans = []
        
        for proc in psutil.process_iter(['pid', 'name', 'ppid', 'cmdline']):
            try:
                name = proc.info['name'] or ''
                name_lower = name.lower()
                cmdline = ' '.join(proc.info['cmdline'] or [])
                
                # IGNORAR procesos protegidos del sistema
                if any(protected in name_lower for protected in self.PROTECTED_PROCESSES):
                    continue
                
                # Verificar si es un proceso MCP específico
                is_mcp = any(mcp_name in name_lower or mcp_name in cmdline.lower() 
                           for mcp_name in self.MCP_PROCESS_NAMES)
                
                if is_mcp:
                    ppid = proc.info['ppid']
                    
                    # En Windows, considerar huérfano si:
                    # - PPID es 1 (init) - raro en Windows
                    # - PPID es 0 (kernel)
                    # - El proceso lleva más de 5 minutos sin padre válido
                    if ppid == 0 or ppid == 1:
                        orphans.append(proc)
                        
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
        return orphans
    
    def kill_process_tree(self, pid: int, timeout: int = 5) -> bool:
        """Mata un proceso y todos sus hijos de forma segura en Windows"""
        try:
            # Primero intentar con taskkill de Windows (más efectivo)
            import subprocess
            result = subprocess.run(
                ['taskkill', '/F', '/T', '/PID', str(pid)],
                capture_output=True,
                timeout=10
            )
            if result.returncode == 0:
                return True
        except Exception:
            pass  # Fallback a psutil
        
        try:
            parent = psutil.Process(pid)
            
            # Verificar que no sea un proceso protegido
            name = parent.name().lower()
            if any(protected in name for protected in self.PROTECTED_PROCESSES):
                self.log(f"Ignorando proceso protegido: {name} (PID: {pid})", level="WARN")
                return False
            
            children = parent.children(recursive=True)
            
            # Primero intentar terminación graceful de los hijos
            for child in children:
                try:
                    child.terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # Luego el padre
            try:
                parent.terminate()
            except psutil.AccessDenied:
                # Permiso denegado - el proceso es del sistema
                return False
            
            # Esperar con timeout
            gone, alive = psutil.wait_procs(children + [parent], timeout=timeout)
            
            # Forzar kill si quedaron vivos
            for p in alive:
                try:
                    p.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                    
            return len(alive) == 0
            
        except psutil.NoSuchProcess:
            return True
        except psutil.AccessDenied:
            # Permiso denegado - proceso del sistema
            return False
        except Exception as e:
            self.log(f"Error matando árbol de procesos {pid}: {e}", level="ERROR")
            return False
    
    def clean_orphans(self) -> Dict[str, Any]:
        """Limpia todos los procesos MCP huérfanos"""
        orphans = self.find_orphaned_processes()
        results = {'found': len(orphans), 'killed': 0, 'failed': 0, 'details': []}
        
        for proc in orphans:
            try:
                pid = proc.pid
                name = proc.name()
                
                self.log(f"Limpiando huérfano: {name} (PID: {pid})", level="WARN")
                
                if self.kill_process_tree(pid):
                    results['killed'] += 1
                    results['details'].append({'pid': pid, 'name': name, 'status': 'killed'})
                else:
                    results['failed'] += 1
                    results['details'].append({'pid': pid, 'name': name, 'status': 'failed'})
                    
            except Exception as e:
                results['failed'] += 1
                results['details'].append({'pid': proc.pid, 'name': '?', 'status': f'error: {e}'})
                
        return results


class MCPHealthMonitorV2:
    """
    Monitor de salud MCP v2 - Sin generar zombies
    
    Mejoras anti-zombie:
    1. Usa psutil para tracking de procesos
    2. Espera explícita con wait()
    3. Manejo de señales con cleanup completo
    4. Registro de procesos para limpieza
    5. Timeout estrictos en todas las operaciones
    """
    
    def __init__(self, config_path: Optional[str] = None, interval: int = 30, 
                 clean_orphans: bool = True, max_failures: int = 3):
        self.config_path = config_path or self._find_mcp_config()
        self.interval = interval
        self.max_failures = max_failures
        self.mcp_processes: Dict[str, Dict[str, Any]] = {}
        self.health_status: Dict[str, Dict[str, Any]] = {}
        self.running = False
        self.zombie_cleaner = ZombieProcessCleaner(self.log)
        
        # Crear directorio de logs
        self.log_dir = Path(__file__).parent.parent / "logs"
        self.log_dir.mkdir(exist_ok=True)
        
        # Configurar signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Registrar cleanup al salir
        atexit.register(self._emergency_cleanup)
        
        # Limpiar zombies al inicio si se solicita
        if clean_orphans:
            self._initial_cleanup()
        
    def _initial_cleanup(self):
        """Limpieza inicial de procesos huérfanos"""
        self.log("=== Limpieza inicial de procesos huérfanos ===")
        results = self.zombie_cleaner.clean_orphans()
        self.log(f"Encontrados: {results['found']}, Eliminados: {results['killed']}, Fallidos: {results['failed']}")
        if results['details']:
            for detail in results['details']:
                self.log(f"  - PID {detail['pid']} ({detail['name']}): {detail['status']}")
    
    def _signal_handler(self, signum, frame):
        """Maneja señales de terminación gracefulmente"""
        signal_name = signal.Signals(signum).name
        self.log(f"\nSeñal {signal_name} recibida, iniciando shutdown graceful...")
        self.running = False
        
    def _emergency_cleanup(self):
        """Limpieza de emergencia al salir"""
        if self.mcp_processes:
            self.log("[EMERGENCY] Limpiando procesos restantes...")
            for name in list(self.mcp_processes.keys()):
                self.stop_mcp(name, force=True)
    
    def _find_mcp_config(self) -> Optional[str]:
        """Busca configuración MCP en ubicaciones comunes"""
        possible_paths = [
            Path.home() / ".windsurf" / "mcp_config.json",
            Path.home() / ".cursor" / "mcp_config.json",
            Path.home() / ".vscode" / "mcp_config.json",
            Path("C:/Users/Miguel/Documents/Aplicaciones/2Sistema hibrido con WSL/mcp/mcp_config_optimized.json"),
            Path.cwd() / ".windsurf" / "mcp_config.json",
        ]
        
        for path in possible_paths:
            if path.exists():
                self.log(f"Configuración MCP encontrada: {path}")
                return str(path)
                
        return None
    
    def log(self, message: str, level: str = "INFO", mcp_name: str = None):
        """Escribe log a consola y archivo"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        prefix = f"[{timestamp}] [{level}]"
        if mcp_name:
            prefix += f" [{mcp_name}]"
            
        full_message = f"{prefix} {message}"
        print(full_message)
        
        # Escribir a archivo
        log_file = self.log_dir / "mcp_monitor_v2.log"
        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(full_message + "\n")
        except Exception:
            pass  # No bloquear por error de log
    
    def load_mcp_config(self) -> dict:
        """Carga configuración de MCPs desde archivo JSON"""
        if not self.config_path:
            return {}
            
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            # Soporte para configuración IDE-specific
            if 'ide_specific' in config:
                # Detectar IDE actual (simplificado)
                ide_key = self._detect_ide()
                if ide_key and ide_key in config['ide_specific']:
                    self.log(f"Usando configuración para IDE: {ide_key}")
                    return config['ide_specific'][ide_key]
                else:
                    # Usar primera configuración disponible
                    first_ide = list(config['ide_specific'].keys())[0]
                    self.log(f"Usando configuración genérica de: {first_ide}")
                    return config['ide_specific'][first_ide]
                    
            return config
            
        except Exception as e:
            self.log(f"Error cargando config: {e}", level="ERROR")
            return {}
    
    def _detect_ide(self) -> Optional[str]:
        """Detecta qué IDE está ejecutando este script"""
        # Detectar por variables de entorno o proceso padre
        parent_pid = os.getppid()
        try:
            parent = psutil.Process(parent_pid)
            parent_name = parent.name().lower()
            
            if 'windsurf' in parent_name:
                return 'windsurf'
            elif 'cursor' in parent_name:
                return 'cursor'
            elif 'code' in parent_name:
                return 'vscode'
        except:
            pass
            
        return None
    
    def check_mcp_health_stdio(self, name: str, mcp_config: dict) -> bool:
        """Verifica salud de MCP usando transporte STDIO via psutil"""
        try:
            # Primero verificar si tenemos el proceso registrado
            if name in self.mcp_processes:
                proc_info = self.mcp_processes[name]
                pid = proc_info.get('pid')
                
                try:
                    process = psutil.Process(pid)
                    if process.is_running() and process.status() != psutil.STATUS_ZOMBIE:
                        # Verificar que no esté congelado (zombie en psutil)
                        return True
                    else:
                        self.log(f"Proceso {pid} no está corriendo o es zombie", level="WARN", mcp_name=name)
                        return False
                except psutil.NoSuchProcess:
                    self.log(f"Proceso {pid} no existe", level="WARN", mcp_name=name)
                    return False
            
            # Si no está registrado, verificar por comando
            command = mcp_config.get('command', '')
            args = mcp_config.get('args', [])
            
            # Buscar procesos que coincidan
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if command in cmdline and all(arg in cmdline for arg in args[:2]):
                        # Proceso encontrado y corriendo
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
            return False
            
        except Exception as e:
            self.log(f"Error en health check: {e}", level="ERROR", mcp_name=name)
            return False
    
    def check_dashboard_health_http(self, name: str = "devbrain-dashboard", port: int = 8091) -> bool:
        """Verifica salud del dashboard DevBrain via HTTP en puerto 8091"""
        try:
            import urllib.request
            import urllib.error
            
            url = f"http://127.0.0.1:{port}/health"
            req = urllib.request.Request(url, method='GET')
            
            with urllib.request.urlopen(req, timeout=3) as response:
                if response.status == 200:
                    return True
                return False
                
        except urllib.error.URLError:
            # No se pudo conectar - dashboard no responde
            return False
        except Exception as e:
            self.log(f"Error verificando dashboard HTTP: {e}", level="DEBUG", mcp_name=name)
            return False
    
    def start_mcp_stdio(self, name: str, mcp_config: dict) -> bool:
        """Inicia un proceso MCP con manejo anti-zombie"""
        try:
            command = mcp_config.get('command')
            args = mcp_config.get('args', [])
            env_vars = mcp_config.get('env', {})
            
            if not command:
                self.log("No hay comando definido", level="ERROR", mcp_name=name)
                return False
            
            # Verificar que el ejecutable existe
            if not os.path.exists(command) and not shutil.which(command):
                self.log(f"Ejecutable no encontrado: {command}", level="ERROR", mcp_name=name)
                return False
            
            # Preparar environment
            full_env = {**os.environ, **env_vars}
            
            # Verificar si ya hay un proceso corriendo
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if command in cmdline:
                        self.log(f"Proceso ya existe (PID: {proc.pid}), reutilizando", mcp_name=name)
                        self.mcp_processes[name] = {
                            'process': None,  # Usaremos psutil directamente
                            'pid': proc.pid,
                            'started_at': datetime.fromtimestamp(proc.create_time()).isoformat(),
                            'config': mcp_config,
                            'transport': 'stdio',
                            'external': True  # Marcamos como proceso externo
                        }
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Iniciar nuevo proceso
            self.log(f"Iniciando: {command} {' '.join(args[:2])}...", mcp_name=name)
            
            process = subprocess.Popen(
                [command] + args,
                env=full_env,
                stdout=subprocess.DEVNULL,  # Redirigir a null para evitar bloqueos
                stderr=subprocess.DEVNULL,
                # No usar start_new_session para que podamos trackearlo mejor
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
            )
            
            # Esperar verificación inicial
            time.sleep(2)
            
            try:
                psutil_proc = psutil.Process(process.pid)
                if not psutil_proc.is_running():
                    self.log("Proceso terminó inmediatamente", level="ERROR", mcp_name=name)
                    return False
                    
                if psutil_proc.status() == psutil.STATUS_ZOMBIE:
                    self.log("Proceso es zombie desde el inicio", level="ERROR", mcp_name=name)
                    self.zombie_cleaner.kill_process_tree(process.pid)
                    return False
                    
            except psutil.NoSuchProcess:
                self.log("Proceso no existe después de iniciar", level="ERROR", mcp_name=name)
                return False
            
            # Registro exitoso
            self.mcp_processes[name] = {
                'process': process,
                'pid': process.pid,
                'started_at': datetime.now().isoformat(),
                'config': mcp_config,
                'transport': 'stdio',
                'external': False
            }
            
            self.log(f"Iniciado correctamente (PID: {process.pid})", mcp_name=name)
            return True
            
        except Exception as e:
            self.log(f"Error iniciando: {e}", level="ERROR", mcp_name=name)
            return False
    
    def stop_mcp(self, name: str, force: bool = False) -> bool:
        """Detiene un proceso MCP de forma segura sin dejar zombies"""
        if name not in self.mcp_processes:
            return True
            
        try:
            process_info = self.mcp_processes[name]
            pid = process_info.get('pid')
            is_external = process_info.get('external', False)
            
            if not pid:
                del self.mcp_processes[name]
                return True
            
            self.log(f"Deteniendo (PID: {pid})...", mcp_name=name)
            
            # Usar psutil para manejo robusto
            try:
                proc = psutil.Process(pid)
                
                if proc.is_running():
                    if force:
                        self.zombie_cleaner.kill_process_tree(pid, timeout=3)
                    else:
                        # Terminación graceful
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                            self.log("Detenido gracefulmente", mcp_name=name)
                        except psutil.TimeoutExpired:
                            self.log("Timeout, forzando kill...", level="WARN", mcp_name=name)
                            self.zombie_cleaner.kill_process_tree(pid, timeout=3)
                else:
                    self.log("Proceso ya no estaba corriendo", mcp_name=name)
                    
            except psutil.NoSuchProcess:
                self.log("Proceso ya no existe", mcp_name=name)
            
            # Limpiar el objeto subprocess si existe
            process = process_info.get('process')
            if process and not is_external:
                try:
                    # Asegurar que se llamó a wait() para evitar zombies
                    if process.poll() is None:
                        process.wait(timeout=1)
                except:
                    pass
            
            # Limpiar registro
            del self.mcp_processes[name]
            
            if name in self.health_status:
                self.health_status[name]['running'] = False
                
            return True
            
        except Exception as e:
            self.log(f"Error deteniendo: {e}", level="ERROR", mcp_name=name)
            return False
    
    def restart_mcp(self, name: str, mcp_config: dict) -> bool:
        """Reinicia un MCP de forma segura"""
        self.log("Reiniciando...", mcp_name=name)
        self.stop_mcp(name, force=True)
        time.sleep(3)  # Espera mayor entre stop y start
        return self.start_mcp_stdio(name, mcp_config)
    
    def monitor_loop(self):
        """Loop principal de monitoreo con manejo anti-zombie"""
        config = self.load_mcp_config()
        mcp_servers = config.get('mcpServers', {})
        
        if not mcp_servers:
            self.log("No hay MCPs configurados para monitorear", level="ERROR")
            return
        
        self.log("=" * 60)
        self.log("MCP Health Monitor v2 - Anti-Zombie Edition")
        self.log(f"MCPs a monitorear: {list(mcp_servers.keys())}")
        self.log(f"Intervalo: {self.interval}s")
        self.log(f"Max fallos antes de cooldown: {self.max_failures}")
        self.log(f"Logs en: {self.log_dir}")
        self.log("Presiona Ctrl+C para detener")
        self.log("=" * 60)
        
        self.running = True
        
        try:
            while self.running:
                for name, mcp_config in list(mcp_servers.items()):
                    if not self.running:
                        break
                    
                    # Usar verificación HTTP para dashboard, STDIO para otros
                    if name == "devbrain-dashboard":
                        is_healthy = self.check_dashboard_health_http(name)
                    else:
                        is_healthy = self.check_mcp_health_stdio(name, mcp_config)
                    
                    # Actualizar estado
                    current_status = self.health_status.get(name, {
                        'healthy': False,
                        'consecutive_failures': 0,
                        'in_cooldown': False,
                        'cooldown_until': None
                    })
                    
                    if is_healthy:
                        current_status.update({
                            'healthy': True,
                            'last_check': datetime.now().isoformat(),
                            'consecutive_failures': 0,
                            'in_cooldown': False,
                            'cooldown_until': None
                        })
                        self.log("✓ Saludable", mcp_name=name)
                    else:
                        failures = current_status.get('consecutive_failures', 0) + 1
                        current_status.update({
                            'healthy': False,
                            'last_check': datetime.now().isoformat(),
                            'consecutive_failures': failures
                        })
                        
                        # Verificar si está en cooldown
                        if current_status.get('in_cooldown'):
                            if datetime.now().timestamp() < current_status.get('cooldown_until', 0):
                                self.log(f"✗ En cooldown, saltando...", mcp_name=name)
                                continue
                            else:
                                current_status['in_cooldown'] = False
                                self.log(f"✓ Cooldown terminado", mcp_name=name)
                        
                        self.log(f"✗ No saludable (fallo {failures}/{self.max_failures})", 
                                level="WARN", mcp_name=name)
                        
                        # Intentar reiniciar si no superamos el máximo
                        if failures < self.max_failures:
                            success = self.restart_mcp(name, mcp_config)
                            if success:
                                current_status['consecutive_failures'] = 0
                                self.log("✓ Reinicio exitoso", mcp_name=name)
                            else:
                                self.log("✗ Reinicio fallido", level="ERROR", mcp_name=name)
                        else:
                            # Activar cooldown
                            cooldown_until = datetime.now().timestamp() + 300  # 5 minutos
                            current_status.update({
                                'in_cooldown': True,
                                'cooldown_until': cooldown_until
                            })
                            self.log(f"✗ Max fallos alcanzado, cooldown 5min", 
                                    level="ERROR", mcp_name=name)
                    
                    self.health_status[name] = current_status
                
                # Guardar reporte
                self.save_status_report()
                
                # Esperar siguiente ciclo
                if self.running:
                    time.sleep(self.interval)
                    
        except KeyboardInterrupt:
            self.log("\nDetención manual solicitada...")
        finally:
            self.shutdown()
    
    def save_status_report(self):
        """Guarda reporte de estado a archivo JSON"""
        try:
            report = {
                'timestamp': datetime.now().isoformat(),
                'config_path': self.config_path,
                'interval': self.interval,
                'running': self.running,
                'mcps': {}
            }
            
            for name, status in self.health_status.items():
                process_info = self.mcp_processes.get(name, {})
                report['mcps'][name] = {
                    'healthy': status.get('healthy', False),
                    'running': name in self.mcp_processes,
                    'pid': process_info.get('pid'),
                    'consecutive_failures': status.get('consecutive_failures', 0),
                    'in_cooldown': status.get('in_cooldown', False),
                    'last_check': status.get('last_check')
                }
            
            report_file = self.log_dir / "mcp_status_v2.json"
            with open(report_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2)
                
        except Exception as e:
            self.log(f"Error guardando reporte: {e}", level="ERROR")
    
    def shutdown(self):
        """Shutdown graceful con limpieza completa"""
        self.log("=" * 60)
        self.log("Iniciando shutdown graceful...")
        
        # Detener todos los MCPs
        for name in list(self.mcp_processes.keys()):
            self.stop_mcp(name)
        
        # Limpieza final de zombies
        self.log("Limpiando procesos residuales...")
        results = self.zombie_cleaner.clean_orphans()
        if results['found'] > 0:
            self.log(f"Limpieza final: {results['killed']} procesos eliminados")
        
        self.log("Monitor detenido")
        self.log("=" * 60)
        self.save_status_report()


def check_psutil():
    """Verifica que psutil esté instalado"""
    try:
        import psutil
        return True
    except ImportError:
        print("[ERROR] psutil no está instalado")
        print("Instalar con: pip install psutil")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='MCP Health Monitor v2 - Anti-Zombie Edition'
    )
    parser.add_argument(
        '--config', '-c',
        help='Ruta al archivo de configuración MCP',
        default=None
    )
    parser.add_argument(
        '--interval', '-i',
        type=int,
        help='Intervalo de monitoreo en segundos (default: 30)',
        default=30
    )
    parser.add_argument(
        '--no-clean',
        action='store_true',
        help='No limpiar procesos huérfanos al inicio'
    )
    parser.add_argument(
        '--max-failures',
        type=int,
        help='Max fallos antes de cooldown (default: 3)',
        default=3
    )
    parser.add_argument(
        '--daemon', '-d',
        action='store_true',
        help='Ejecutar en modo daemon (background)'
    )
    
    args = parser.parse_args()
    
    # Verificar dependencias
    if not check_psutil():
        sys.exit(1)
    
    if args.interval < 5:
        print("[ERROR] El intervalo mínimo es 5 segundos")
        sys.exit(1)
    
    # Crear e iniciar monitor
    monitor = MCPHealthMonitorV2(
        config_path=args.config,
        interval=args.interval,
        clean_orphans=not args.no_clean,
        max_failures=args.max_failures
    )
    
    if args.daemon and sys.platform == 'win32':
        import ctypes
        ctypes.windll.user32.ShowWindow(
            ctypes.windll.kernel32.GetConsoleWindow(), 0
        )
    
    monitor.monitor_loop()


if __name__ == '__main__':
    main()
