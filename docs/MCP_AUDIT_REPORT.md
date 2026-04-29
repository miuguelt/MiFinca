# Auditoría y Evaluación de Estrategia MCP DevBrain

## 1. Resumen Ejecutivo
Tras auditar el ecosistema MCP en el entorno de desarrollo **4VillaLuz**, se ha detectado una degradación crítica de los servicios. Aunque los procesos están activos (PIDs asignados), la comunicación está bloqueada (**Estado Zombie**). Esta situación impacta directamente la capacidad de los IDEs (Windsurf, Cursor, Antigravity) para asistir en el desarrollo.

## 2. Inventario de Servidores MCP (Auditados)

| Servidor | Puerto | Transporte | Estado Real | Impacto |
| :--- | :--- | :--- | :--- | :--- |
| **DevBrain Dashboard** | 8091 | HTTP/SSE | 🔴 Unresponsive | Pérdida de visibilidad del ecosistema |
| **MCP Gateway** | 7800 | HTTP | 🔴 Unresponsive | Falla total de herramientas universales |
| **GPU Bridge** | 7801 | HTTP | 🔴 Unresponsive | Inferencia de IA local deshabilitada |
| **NPU Bridge** | 7802 | HTTP | 🔴 Unresponsive | Aceleración de hardware no disponible |
| **mcp-lightning-proxy** | STDIO | STDIO | ⚪ No iniciado | Riesgo alto de error EOF |

## 3. Diagnóstico Técnico (Root Cause)
1.  **Bloqueo de Pipe/Socket**: Los servidores basados en Go están vinculados a los puertos pero no procesan peticiones. Esto sugiere un *deadlock* o una espera infinita en un recurso subyacente (probablemente I/O hacia WSL2).
2.  **Efecto EOF**: La dependencia de transportes STDIO para herramientas críticas (`lightning`, `core`) hace que el cierre de cualquier IDE rompa la persistencia de las herramientas para los demás.
3.  **Falla del Watchdog**: El servicio `MCP_AutoRecovery_Service.ps1` detecta el fallo pero no logra forzar una recuperación efectiva debido a la persistencia del estado "Zombie" en los sockets de Windows.

## 4. Evaluación de la Estrategia de Uso en IDEs

### Fortalezas
- **Estructura Híbrida**: La intención de separar puentes de hardware (GPU/NPU) es excelente para la escalabilidad.
- **Configuración Centralizada**: El uso de un JSON maestro para múltiples IDEs es el camino correcto.

### Debilidades Críticas
1.  **Acoplamiento de Vida**: Los MCPs STDIO mueren con el IDE.
2.  **Sensibilidad a Latencia**: Si WSL2 tiene picos de carga, los puentes de Windows se bloquean, dejando al desarrollador sin herramientas.
3.  **Falta de Autocuración Agresiva**: El sistema prefiere "mantener el proceso vivo" aunque no responda, en lugar de reiniciarlo de cero.

## 5. Estrategia de Mejora Propuesta (Roadmap)

### Fase 1: Estabilización Inmediata
- **Kill-on-Hanging**: Actualizar el watchdog para ejecutar `taskkill /F /T` sobre cualquier proceso que no responda al `/health` en menos de 500ms tras 3 reintentos.
- **WSL Health Check**: Integrar una verificación de estado de WSL (`wsl.exe --status`) antes de intentar levantar los puentes.

### Fase 2: Rediseño de Transporte
- **Migración Total a SSE**: Eliminar el uso de STDIO en la configuración de los IDEs. Todos los IDEs deben conectarse a un **Lightning Server** persistente vía HTTP/Server-Sent Events.
- **Isolation Layers**: Implementar un proxy ligero en Rust o C++ que sea menos propenso a deadlocks que el runtime de Go bajo alta carga de pipes.

### Fase 3: Integración con IDEs
- **Dynamic Registry**: Que los IDEs no tengan rutas *hardcoded*, sino que consulten al `dashboard-server` (puerto 8091) para descubrir qué herramientas están disponibles dinámicamente.

---
**Estado del Sistema**: `MAINTENANCE_REQUIRED`  
**Acción Recomendada**: Ejecutar limpieza profunda de sockets de red y reiniciar el subsistema de red de Windows si el problema persiste tras el reinicio de servicios.
