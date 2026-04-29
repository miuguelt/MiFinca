# Infraestructura de Alta Concurrencia y Telemetría (Hito F8)

Esta guía documenta la arquitectura enterprise implementada para soportar alta concurrencia y monitoreo proactivo en el ecosistema 4VillaLuz.

## 🏗️ Arquitectura de Mensajería y Streaming (SSE)

Para evitar la sobrecarga de la base de datos durante el streaming de KPIs, se ha implementado un patrón **Pub/Sub** utilizando **Redis**.

1.  **Ingesta de Eventos:** Los servicios que generan cambios (AlertEngine, Workers) publican mensajes en canales específicos de Redis.
2.  **Transmisión SSE:** El endpoint `/api/v1/live/stream` no consulta la DB en cada iteración. En su lugar, se suscribe a los canales de Redis y retransmite los mensajes a los clientes conectados.
3.  **Beneficio:** Escabilidad lineal. Cientos de usuarios pueden ver KPIs en tiempo real sin impactar el rendimiento de la base de datos relacional.

## ⚙️ Procesamiento Asíncrono (Celery)

Se ha migrado toda la lógica pesada a una red de workers distribuidos.

*   **Broker/Backend:** Redis (redis:6379/0).
*   **Servicios Críticos:**
    *   `AlertEngine`: Procesamiento predictivo de alertas.
    *   `MaintenanceTasks`: Limpieza de logs y rotación.
*   **Monitoreo:** Los workers reportan su estado de "salud" (ping) que es capturado por el sistema de telemetría.

## 📊 Telemetría y Salud del Sistema

Se ha implementado un pipeline de observabilidad de extremo a extremo.

1.  **Backend HealthChecker:** Un módulo centralizado (`app/utils/health_check.py`) que valida:
    *   Conectividad de Base de Datos.
    *   Latencia de Redis.
    *   Estado de los Celery Workers.
    *   Uptime del proceso (desde `app.config['START_TIME']`).
2.  **Frontend Telemetry Widget:** Un componente modular cargado vía lazy loading que visualiza estos KPIs técnicos en el dashboard administrativo.

## ⚡ Optimización de Frontend (Code Splitting)

Para mejorar el rendimiento en dispositivos móviles y conexiones lentas:

*   **Lazy Loading:** Las pestañas de "Sistema", "Ajustes", y widgets complejos (IA, Reproducción) se cargan bajo demanda usando `React.lazy()` y `Suspense`.
*   **Caché Agresivo:** Se utiliza `@safe_cached` en el backend (Redis) para los endpoints de estadísticas completas, con un TTL de 2 minutos.

## 📁 Estándares de Operación (DevBrain Protocol)

*   **Logs:** Ubicados en `/maintenance/app.log` con rotación automática (10MB).
*   **Documentación:** Toda la arquitectura técnica reside en `/docs`.
*   **Contenedores:** Despliegue optimizado mediante `docker-compose.yml` con volúmenes persistentes para logs y docs.
