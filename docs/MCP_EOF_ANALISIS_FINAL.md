# Análisis Final: Errores EOF en MCPs DevBrain

**Fecha:** 2026-04-28  
**Auditor:** Sistema de Recuperación MCP DevBrain  

---

## 🔴 MCPs con Error EOF Identificados

### 1. `mcp-lightning-proxy-v3.exe`
- **Transporte:** STDIO (Standard Input/Output)
- **Riesgo EOF:** 🔴 **ALTO**
- **Causa:** Depende del pipe de comunicación con el IDE padre (Windsurf/Cursor/Trae/Antigravity)
- **Síntoma:** `transport error: transport closed`, `EOF`, `broken pipe`
- **Ocurrencia:** Cuando el IDE se cierra o reinicia, el pipe STDIO se rompe
- **Impacto:** Todos los IDEs que usan este MCP pierden funcionalidad

### 2. `mcp-core-v2.exe`
- **Transporte:** STDIO
- **Riesgo EOF:** 🔴 **ALTO**
- **Causa:** Mismo patrón - transporte STDIO vulnerable al cierre del proceso padre
- **Síntoma:** `connection reset by peer`, `transport closed`
- **Impacto:** Funciones core de DevBrain no disponibles

### 3. `mcp-ai.exe`
- **Transporte:** STDIO
- **Riesgo EOF:** 🔴 **ALTO**
- **Causa:** Timeout de keepalive + dependencia de pipe STDIO
- **Síntoma:** Se cierra después de período de inactividad, no responde a pings
- **Impacto:** Funciones de IA local no disponibles

---

## 🟢 MCPs Estables (HTTP)

| Servicio | Puerto | Transporte | Estado |
|----------|--------|------------|--------|
| dashboard-server-v2 | 8091 | HTTP | ✅ Saludable |
| mcp-gateway | 7800 | HTTP | ✅ Saludable |
| mcp-gpu-bridge | 7801 | HTTP | ✅ Saludable |
| mcp-npu-bridge | 7802 | HTTP | ✅ Saludable |

**Ventaja de HTTP:** No dependen del ciclo de vida del IDE. Sobreviven a reinicios y caídas.

---

## ⚠️ Causas Raíz del Error EOF

```
┌─────────────────────────────────────────────────────────────┐
│                    IDE (Windsurf/etc)                       │
│                         │                                   │
│                         │ Inicia MCP como proceso hijo     │
│                         ▼                                   │
│              ┌──────────────────────┐                       │
│              │   Pipe STDIO         │ ← Se rompe al cerrar  │
│              │   (stdin/stdout)     │    IDE                │
│              └──────────────────────┘                       │
│                         │                                   │
│                         ▼                                   │
│              ┌──────────────────────┐                       │
│              │   MCP Server         │ ← Se queda huérfano   │
│              │   (mcp-lightning)    │    sin comunicación   │
│              └──────────────────────┘                       │
└─────────────────────────────────────────────────────────────┘
```

### Factores que causan EOF:

1. **Cierre del IDE:** Al cerrar Windsurf/Cursor, el pipe STDIO se rompe
2. **Reinicio del IDE:** Los procesos hijo no se reconectan automáticamente
3. **Timeout de inactividad:** Algunos MCPs tienen keepalive que expira
4. **Procesos huérfanos:** El MCP sigue corriendo pero sin conexión válida
5. **Zombies:** El proceso existe pero no responde a health checks

---

## ✅ Soluciones Implementadas

### 1. Servicio de Recuperación Automática
**Archivo:** `scripts/MCP_AutoRecovery_Service.ps1`

- Inicia automáticamente al iniciar sesión en Windows
- Monitorea health de servicios HTTP cada 10 segundos
- Reinicia servicios caídos automáticamente
- **Limitación:** Solo funciona con MCPs HTTP, no con STDIO

### 2. Script de Corrección Total
**Archivo:** `scripts/MCP_Correccion_Total.ps1`

- Crea respaldos de configuración
- Limpia procesos huérfanos
- Corrige configuración de Trae (--port 7777)
- Verifica integridad de ejecutables
- Instala servicio de auto-recuperación

### 3. Configuración Corregida
- Eliminado `--port 7777` de config de Trae (el dashboard usa 8091 hardcoded)
- Unificado puerto 8091 para todos los IDEs
- Agregado `_comment` documentando comportamiento

---

## 🔄 Estado Post-Corrección

```
┌────────────────────────────────────────────────────────────┐
│  ESTADO MCP DEVBRAIN - 2026-04-28                          │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  🟢 dashboard-server-v2 (PID: 99640) - Puerto 8091        │
│     └─ Health: OK, Responding: True, Memoria: ~59 MB      │
│                                                            │
│  🟢 mcp-gateway (PID: 98160) - Puerto 7800                │
│     └─ Health: ok, Responding: True, Memoria: ~53 MB      │
│                                                            │
│  🟢 mcp-gpu-bridge (PID: 64304) - Puerto 7801             │
│     └─ Health: OK, Responding: True, Memoria: ~47 MB      │
│                                                            │
│  🟢 mcp-npu-bridge (PID: 78516) - Puerto 7802             │
│     └─ Health: OK, Responding: True, Memoria: ~48 MB      │
│                                                            │
│  🔴 mcp-lightning-proxy-v3 - STDIO (No iniciado)           │
│     └─ Riesgo EOF alto - Se inicia con el IDE            │
│                                                            │
│  🔴 mcp-core-v2 - STDIO (No iniciado)                      │
│     └─ Riesgo EOF alto - Se inicia con el IDE            │
│                                                            │
│  🔴 mcp-ai - STDIO (No iniciado)                           │
│     └─ Riesgo EOF alto - Se inicia con el IDE            │
│                                                            │
├────────────────────────────────────────────────────────────┤
│  Servicio Auto-Recovery: INSTALADO                         │
│  Task: DevBrain-MCP-AutoRecovery (inicio automático)      │
│  Logs: logs/mcp_autorecovery.log                           │
└────────────────────────────────────────────────────────────┘
```

---

## 📋 Checklist para Próximo Reinicio

- [x] Respaldo de configuración creado
- [x] Procesos huérfanos limpiados
- [x] Configuración de Trae corregida
- [x] Servicio auto-recuperación instalado
- [x] Health checks verificados
- [ ] **PENDIENTE:** Reiniciar Windows para verificar inicio automático

---

## 🎯 Recomendaciones Finales

### Para Usuario:

1. **Después de reiniciar Windows:**
   ```powershell
   # Verificar estado
   .\scripts\MCP_AutoRecovery_Service.ps1 -Status
   
   # Ver logs
   Get-Content logs\mcp_autorecovery.log -Tail 20
   ```

2. **Si los MCPs STDIO fallan (mcp-lightning, mcp-core, mcp-ai):**
   - Son iniciados automáticamente por el IDE
   - Si el IDE no los inicia, reiniciar el IDE
   - Considerar migrar a HTTP en futuras versiones

3. **Monitoreo continuo:**
   - Revisar logs periódicamente: `logs/mcp_autorecovery.log`
   - Health dashboard: http://localhost:8091 (cuando esté disponible)

### Para Desarrollo Futuro:

1. **Migrar MCPs STDIO a HTTP** donde sea técnicamente posible
2. **Implementar health check proactivo** en clientes MCP
3. **Agregar retry logic** con exponential backoff en conexiones
4. **Considerar WebSocket** como transporte alternativo a STDIO

---

## 📁 Archivos Generados

| Archivo | Propósito |
|---------|-----------|
| `scripts/MCP_AutoRecovery_Service.ps1` | Servicio de recuperación automática |
| `scripts/MCP_EOF_Diagnostico.ps1` | Diagnóstico de errores EOF |
| `scripts/MCP_Correccion_Total.ps1` | Script de corrección completa |
| `logs/mcp_correccion_total_*.json` | Reporte de correcciones aplicadas |
| `backups/mcp_config_*.json` | Respaldo de configuración original |
| `docs/MCP_EOF_ANALISIS_FINAL.md` | Este documento |

---

**Estado Final:** Sistema preparado para reinicio. Servicios HTTP estables. MCPs STDIO requieren atención manual.

---

*Documento generado automáticamente por el sistema de recuperación MCP DevBrain*
