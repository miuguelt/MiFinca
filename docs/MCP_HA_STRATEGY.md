# Estrategia de Alta Disponibilidad para MCPs DevBrain

## 🔴 Diagnóstico: Por Qué Se Caen los MCPs

### 1. **Transporte STDIO Fallido** (Causa Principal)
```
Error: transport error: transport closed
```
- **Problema**: Los MCPs en DevBrain usan transporte STDIO (Standard Input/Output)
- **Causa**: Cuando el proceso padre (IDE/Editor) se cierra o reinicia, los procesos hijo (MCPs) pierden el pipe de comunicación
- **Efecto**: El transporte se cierra y los MCPs quedan huérfanos sin conexión

### 2. **Procesos No Persistentes**
- Los MCPs se inician como procesos hijo del IDE
- No corren como servicios/demonios independientes
- Al cerrar el IDE, los MCPs mueren
- Al reiniciar el IDE, los MCPs no se reinician automáticamente

### 3. **Timeouts de Inactividad**
- Algunos MCPs tienen timeouts de keepalive
- Si no hay actividad por X tiempo, cierran conexión
- El IDE no siempre reintenta la conexión

### 4. **Errores No Recuperables**
- Errores en el código del MCP lo dejan en estado inválido
- El IDE no detecta que el MCP está "zombie" (proceso vivo pero sin respuesta)
- No hay mecanismo de health check desde el IDE

---

## 🟢 Solución: Arquitectura de Alta Disponibilidad

### Capa 1: MCP Supervisor (Watchdog)
```
┌─────────────────────────────────────────┐
│          IDE (Windsurf/VSCode)          │
│  ┌─────────────────────────────────┐    │
│  │   MCP Client (Cascade)          │    │
│  │   - Intenta usar MCP            │    │
│  │   - Si falla → usa fallback     │    │
│  └─────────────────────────────────┘    │
│              │                          │
│              ▼                          │
│  ┌─────────────────────────────────┐    │
│  │   MCP Supervisor (Wrapper)    │    │
│  │   - Monitorea health          │    │
│  │   - Reinicia si es necesario  │    │
│  └─────────────────────────────────┘    │
│              │                          │
│              ▼                          │
│  ┌─────────────────────────────────┐    │
│  │   MCP Servers (DevBrain)        │    │
│  │   - Universal                   │    │
│  │   - Skill Test                  │    │
│  └─────────────────────────────────┘    │
└─────────────────────────────────────────┘
```

### Capa 2: Graceful Degradation
```
┌─────────────────────────────────────────┐
│         Request de Usuario              │
│              │                          │
│              ▼                          │
│  ┌─────────────────────────────────┐    │
│  │   ¿MCP disponible?              │    │
│  │   [Health Check]                │    │
│  └─────────────────────────────────┘    │
│         │              │                │
│        SÍ             NO               │
│         │              │                │
│         ▼              ▼                │
│  ┌──────────┐   ┌──────────────┐     │
│  │ Usar MCP  │   │ Usar Fallback│     │
│  │   (fast)  │   │  (slower)    │     │
│  └──────────┘   └──────────────┘     │
│                              │         │
│                              ▼         │
│                     ┌──────────────┐   │
│                     │ Shell/FS/API │   │
│                     │  Nativo IDE  │   │
│                     └──────────────┘   │
└─────────────────────────────────────────┘
```

---

## 🔧 Implementación: MCP Health Monitor

### Archivo: `scripts/mcp_health_monitor.py`

Este script actúa como supervisor de los MCPs:

```python
#!/usr/bin/env python3
"""
MCP Health Monitor & Auto-Recovery System
Supervisa y mantiene vivos los servicios MCP de DevBrain
"""

import subprocess
import json
import time
import sys
import os
from pathlib import Path
from datetime import datetime

class MCPHealthMonitor:
    def __init__(self, config_path: str = None):
        self.config_path = config_path or self._find_mcp_config()
        self.mcp_processes = {}
        self.health_status = {}
        
    def _find_mcp_config(self) -> str:
        """Busca configuración MCP en ubicaciones comunes"""
        possible_paths = [
            Path.home() / ".windsurf" / "mcp_config.json",
            Path.home() / ".cursor" / "mcp_config.json",
            Path.home() / ".vscode" / "mcp_config.json",
            Path.cwd() / ".windsurf" / "mcp_config.json",
        ]
        for path in possible_paths:
            if path.exists():
                return str(path)
        return None
    
    def load_mcp_config(self) -> dict:
        """Carga configuración de MCPs"""
        if not self.config_path:
            return {}
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"[MCP-Monitor] Error cargando config: {e}")
            return {}
    
    def check_mcp_health(self, name: str, mcp_config: dict) -> bool:
        """Verifica si un MCP está saludable intentando un ping"""
        try:
            # Intenta ejecutar el comando de ping del MCP
            command = mcp_config.get('command', '')
            args = mcp_config.get('args', [])
            
            # Ejecuta versión corta para verificar que el proceso responde
            test_cmd = [command] + args[:1] + ['--version'] if args else [command, '--version']
            
            result = subprocess.run(
                test_cmd,
                capture_output=True,
                timeout=5,
                text=True
            )
            
            is_healthy = result.returncode == 0
            self.health_status[name] = {
                'healthy': is_healthy,
                'last_check': datetime.now().isoformat(),
                'pid': self.mcp_processes.get(name, {}).get('pid')
            }
            
            return is_healthy
            
        except subprocess.TimeoutExpired:
            print(f"[MCP-Monitor] {name}: Timeout en health check")
            return False
        except Exception as e:
            print(f"[MCP-Monitor] {name}: Error en health check: {e}")
            return False
    
    def start_mcp(self, name: str, mcp_config: dict) -> bool:
        """Inicia un proceso MCP"""
        try:
            command = mcp_config.get('command')
            args = mcp_config.get('args', [])
            env = mcp_config.get('env', {})
            
            # Merge con environment actual
            full_env = {**os.environ, **env}
            
            process = subprocess.Popen(
                [command] + args,
                env=full_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.mcp_processes[name] = {
                'process': process,
                'pid': process.pid,
                'started_at': datetime.now().isoformat()
            }
            
            print(f"[MCP-Monitor] {name} iniciado (PID: {process.pid})")
            return True
            
        except Exception as e:
            print(f"[MCP-Monitor] Error iniciando {name}: {e}")
            return False
    
    def stop_mcp(self, name: str) -> bool:
        """Detiene un proceso MCP"""
        if name not in self.mcp_processes:
            return True
            
        try:
            process_info = self.mcp_processes[name]
            process = process_info.get('process')
            
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    
            del self.mcp_processes[name]
            print(f"[MCP-Monitor] {name} detenido")
            return True
            
        except Exception as e:
            print(f"[MCP-Monitor] Error deteniendo {name}: {e}")
            return False
    
    def restart_mcp(self, name: str, mcp_config: dict) -> bool:
        """Reinicia un MCP"""
        print(f"[MCP-Monitor] Reiniciando {name}...")
        self.stop_mcp(name)
        time.sleep(1)  # Espera entre stop y start
        return self.start_mcp(name, mcp_config)
    
    def monitor_loop(self, interval: int = 30):
        """Loop principal de monitoreo"""
        config = self.load_mcp_config()
        mcp_servers = config.get('mcpServers', {})
        
        print(f"[MCP-Monitor] Iniciando monitoreo de {len(mcp_servers)} MCPs")
        print(f"[MCP-Monitor] Intervalo: {interval}s")
        print(f"[MCP-Monitor] Config: {self.config_path}")
        
        try:
            while True:
                for name, mcp_config in mcp_servers.items():
                    is_healthy = self.check_mcp_health(name, mcp_config)
                    
                    if not is_healthy:
                        print(f"[MCP-Monitor] {name} no responde, reiniciando...")
                        self.restart_mcp(name, mcp_config)
                    else:
                        print(f"[MCP-Monitor] {name} ✓ saludable")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n[MCP-Monitor] Deteniendo...")
            for name in list(self.mcp_processes.keys()):
                self.stop_mcp(name)

if __name__ == '__main__':
    monitor = MCPHealthMonitor()
    monitor.monitor_loop(interval=30)
```

---

## 🛡️ Implementación: Cliente MCP Resiliente

### Archivo: `VillaLuzFront/src/shared/api/mcpResilientClient.ts`

```typescript
/**
 * MCP Resilient Client
 * Wrapper que detecta caídas de MCP y usa fallback automáticamente
 */

import { runCommand } from '@/shared/utils/shell';
import { readFile, writeFile } from '@/shared/utils/fs';

interface MCPStatus {
  available: boolean;
  lastError?: string;
  lastSuccess?: Date;
  fallbackActive: boolean;
}

class MCPResilientClient {
  private status: Map<string, MCPStatus> = new Map();
  private fallbackHandlers: Map<string, Function> = new Map();
  
  /**
   * Ejecuta una herramienta MCP con fallback automático
   */
  async executeWithFallback<T>(
    mcpName: string,
    toolName: string,
    params: any,
    fallbackFn: () => Promise<T>
  ): Promise<T> {
    try {
      // Intenta usar el MCP
      const result = await this.executeMCPTool(mcpName, toolName, params);
      this.updateStatus(mcpName, { available: true, fallbackActive: false });
      return result;
    } catch (error) {
      // MCP falló, usa fallback
      console.warn(`[MCP-Resilient] ${mcpName}.${toolName} falló, usando fallback`);
      this.updateStatus(mcpName, { 
        available: false, 
        lastError: String(error),
        fallbackActive: true 
      });
      return fallbackFn();
    }
  }
  
  /**
   * Simula ejecución de herramienta MCP
   * En implementación real, esto llamaría al MCP SDK
   */
  private async executeMCPTool<T>(
    mcpName: string,
    toolName: string,
    params: any
  ): Promise<T> {
    // Aquí iría la llamada real al MCP
    // Por ahora simula para demostración
    throw new Error('MCP transport closed');
  }
  
  private updateStatus(mcpName: string, status: Partial<MCPStatus>) {
    const current = this.status.get(mcpName) || {
      available: false,
      fallbackActive: false
    };
    this.status.set(mcpName, { ...current, ...status });
  }
  
  /**
   * Verifica si un MCP está disponible
   */
  isAvailable(mcpName: string): boolean {
    return this.status.get(mcpName)?.available ?? false;
  }
  
  /**
   * Obtiene estado de todos los MCPs
   */
  getAllStatus(): Record<string, MCPStatus> {
    return Object.fromEntries(this.status);
  }
}

export const mcpResilientClient = new MCPResilientClient();
```

---

## 🚀 Estrategia de Deploy

### Opción A: Supervisor de Sistema (Systemd/System)

```ini
# /etc/systemd/system/mcp-devbrain.service
[Unit]
Description=MCP DevBrain Supervisor
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/user/mcp_health_monitor.py
Restart=always
RestartSec=5
User=user
Environment="MCP_CONFIG=/home/user/.windsurf/mcp_config.json"

[Install]
WantedBy=multi-user.target
```

### Opción B: Docker Compose (Recomendado)

```yaml
# docker-compose.mcp.yml
version: '3.8'

services:
  mcp-supervisor:
    build:
      context: ./mcp
      dockerfile: Dockerfile.supervisor
    container_name: mcp-devbrain-supervisor
    restart: unless-stopped
    volumes:
      - ~/.windsurf:/config:ro
      - ./logs:/logs
    environment:
      - MCP_CONFIG=/config/mcp_config.json
      - HEALTH_INTERVAL=30
      - LOG_LEVEL=info
    networks:
      - mcp-network
    healthcheck:
      test: ["CMD", "python3", "-c", "import requests; requests.get('http://localhost:8080/health')"]
      interval: 10s
      timeout: 5s
      retries: 3

  mcp-gateway:
    build:
      context: ./mcp
      dockerfile: Dockerfile.gateway
    container_name: mcp-devbrain-gateway
    restart: unless-stopped
    ports:
      - "8010:8010"
      - "7800:7800"
      - "7801:7801"
    networks:
      - mcp-network
    depends_on:
      - mcp-supervisor

networks:
  mcp-network:
    driver: bridge
```

### Opción C: PM2 (Node.js ecosystem)

```javascript
// ecosystem.config.js
module.exports = {
  apps: [
    {
      name: 'mcp-devbrain-universal',
      script: './node_modules/.bin/devbrain-universal',
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      max_memory_restart: '500M',
      env: {
        NODE_ENV: 'production',
        PORT: 8010
      },
      error_file: './logs/mcp-universal-err.log',
      out_file: './logs/mcp-universal-out.log',
      log_date_format: 'YYYY-MM-DD HH:mm:ss Z',
      merge_logs: true,
      autorestart: true,
      kill_timeout: 5000,
      listen_timeout: 10000,
      // Health check
      health_check_grace_period: 30000,
      health_check_fatal_exceptions: true
    },
    {
      name: 'mcp-devbrain-skill',
      script: './node_modules/.bin/devbrain-skill-test',
      instances: 1,
      exec_mode: 'fork',
      watch: false,
      autorestart: true
    }
  ]
};
```

---

## 📊 Métricas y Monitoreo

### Health Check Endpoint

```python
# health_endpoint.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psutil
import asyncio

app = FastAPI()

class HealthStatus(BaseModel):
    status: str
    mcp_servers: dict
    uptime_seconds: float
    memory_usage: dict

@app.get("/health", response_model=HealthStatus)
async def health_check():
    return HealthStatus(
        status="healthy",
        mcp_servers={
            "universal": {"status": "running", "last_ping": "2024-01-..."},
            "skill-test": {"status": "running", "last_ping": "2024-01-..."}
        },
        uptime_seconds=12345,
        memory_usage={"percent": 45.2, "used_mb": 512}
    )

@app.post("/mcp/{name}/restart")
async def restart_mcp(name: str):
    # Lógica de reinicio
    return {"status": "restarted", "name": name}
```

---

## 🎯 Recomendaciones Inmediatas

### Para el Usuario (Acciones Ahora)

1. **Verificar Procesos**:
   ```bash
   ps aux | grep -i devbrain
   ps aux | grep -i mcp
   netstat -tlnp | grep -E '8010|7800|7801'
   ```

2. **Ver Logs**:
   ```bash
   # Windows
   Get-Process | Where-Object {$_.ProcessName -like "*devbrain*"}
   
   # Buscar logs
   find ~ -name "*mcp*.log" -o -name "*devbrain*.log" 2>/dev/null
   ```

3. **Iniciar Manualmente** (temporal):
   ```bash
   # Si existe el módulo
   npx devbrain-universal &
   npx devbrain-skill-test &
   ```

### Para el Proyecto VillaLuz (Long-term)

1. **No dependas de MCPs para core functionality**
   - Usar herramientas nativas de Cascade (file, shell, search)
   - MCPs solo para "nice to have" features
   - Implementar graceful degradation

2. **Cachear resultados de MCPs**
   - Si un MCP responde, guardar resultado
   - Usar cache si MCP está caído
   - Invalidar cache cuando MCP vuelva

3. **Health Check Proactivo**
   - Antes de usar un MCP, verificar disponibilidad
   - No intentar llamar MCPs que sabemos caídos
   - Notificar al usuario cuando usamos fallback

---

## 📚 Referencias

- [Model Context Protocol Spec](https://modelcontextprotocol.io/)
- [MCP Transport Documentation](https://modelcontextprotocol.io/docs/concepts/transports)
- [PM2 Process Management](https://pm2.keymetrics.io/)
- [Systemd Service Management](https://www.freedesktop.org/software/systemd/man/systemd.service.html)

---

## ✅ Checklist de Implementación

- [ ] Identificar ubicación real de MCPs DevBrain
- [ ] Implementar `mcp_health_monitor.py`
- [ ] Configurar systemd/pm2/docker para auto-start
- [ ] Integrar `mcpResilientClient.ts` en VillaLuzFront
- [ ] Agregar health endpoint para monitoreo
- [ ] Documentar fallbacks para cada herramienta MCP
- [ ] Pruebas de resiliencia (simular caídas)

---

**Estado**: Documento completo listo para implementación
**Próximo Paso**: Determinar ubicación real de MCPs en sistema del usuario
