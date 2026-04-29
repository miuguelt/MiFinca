# 4VillaLuz — Finca Villa Luz

Sistema de gestión ganadera full-stack. Dos repositorios separados: `BackFinca/` (API Flask) y `VillaLuzFront/` (React + Vite).

## Arranque rápido

```bash
# Backend
cd BackFinca
./venv_win/Scripts/python.exe wsgi.py
# → http://localhost:8081

# Frontend
cd VillaLuzFront
npm run dev -- --host
# → https://localhost:5180
```

## Stack

| Capa | Tecnología |
|---|---|
| Backend | Flask 3.1.3 + Flask-RESTX + SQLAlchemy |
| Frontend | React 18 + Vite + TypeScript + Tailwind |
| Auth | JWT en cookies + Bearer headers |
| BD dev | SQLite → BackFinca/instance/finca.db |
| BD prod | MySQL/MariaDB |
| Cache | Redis (WSL: 172.19.44.126:6379) |

## Credenciales de desarrollo

| Rol | Identificación | Contraseña |
|---|---|---|
| Administrador | `1098` | `Admin1234!` |
| Instructor | `11111111` | `Instructor1234!` |
| Aprendiz | `22222222` | `Aprendiz1234!` |

## URLs API importantes

- Base: `http://localhost:8081/api/v1/`
- Swagger: `http://localhost:8081/api/v1/docs/`
- Health: `http://localhost:8081/api/v1/health`
- **Dashboard correcto**: `/analytics/dashboard/complete` (no `/analytics/dashboard`)
- food_types usa **underscore**: `/api/v1/food_types` (hay alias `/food-types` → redirect 308)
- route-administrations usa **guion**: `/api/v1/route-administrations`

## Roles y RBAC

```
Administrador → acceso total (GET/POST/PUT/PATCH/DELETE todo)
Instructor    → acceso GET a animales, vacunas, enfermedades, potreros, etc.
               NADA de PUT/PATCH/DELETE
               NO puede ver /users ni /security
Aprendiz      → igual que Instructor
```

El RBAC se aplica en `BackFinca/app/utils/security_middleware.py`:
- Cualquier método en `/api/v1/users` y `/api/v1/security` → requiere Administrador
- PUT/PATCH/DELETE en cualquier ruta → requiere Administrador

## Modelos y campos requeridos (no obvios)

```python
Animals:    record, sex (Sex enum: Hembra/Macho), birth_date,
            weight (int, no float), breeds_id
Fields:     name, ubication, capacity, handlings, gauges, area, food_type_id
FoodTypes:  food_type (no "name"), sowing_date, area (int), handlings, gauges
Vaccines:   name, dosis, route_administration_id, vaccination_interval,
            type (VaccineType enum), national_plan, target_disease_id
Diseases:   name, symptoms, details  (no "description")
AnimalFields: animal_id, field_id, assignment_date  ← campo obligatorio
AnimalDiseases: animal_id, disease_id, instructor_id, diagnosis_date, status
```

## Enums importantes

```python
# animals.py
Sex:          Hembra / Macho
AnimalStatus: Vivo / Vendido / Muerto  (no "Activo")

# user.py
Role:         Aprendiz / Instructor / Administrador

# vaccines.py
VaccineType:  Atenuada / Inactivada / Toxoide / Subunidad / Conjugada / Recombinante / Adn / Arn

# fields.py
LandStatus:   Disponible / Ocupado / Mantenimiento / Restringido / Dañado / Activo
```

## Poblar la BD (dev)

```bash
cd BackFinca
./venv_win/Scripts/python.exe seed_data.py
```

Crea: 7 usuarios, 15 animales, 5 potreros, 7 enfermedades, 3 vacunas, 5 medicamentos, 5 rutas admin, 6 tipos alimento, 8 vacunaciones, 34 tratamientos, 13 controles veterinarios, 8 eventos reproductivos, 6 lotes de inventario, 2 diagnósticos, 13 asignaciones animal-potrero. Genera ~111 alertas reales por animal.

### Alerta engine — reglas activas (26 reglas)

**Sanidad ICA:** aftosa/brucelosis, IBR/DVB, carbón bacteriano, rabia, clostridial, desparasitación, vitaminas/minerales
**Controles:** frecuencia veterinaria (30/60/90 días), peso sin actualizar, sin historia clínica
**Reproducción:** gestación (9 hitos del día 30 al 283), período abierto, nulíparas, celo, intervalo partos, semental
**Post-parto:** retención de placenta (días 1-3), hipocalcemia (días 1-5), metritis (días 3-14), CMT mastitis (días 7-14)
**Crecimiento:** pérdida de peso, ternero primer año, destete, castración
**Manejo:** rotación de potreros (día 15/25), sobre-capacidad, sin potrero
**Otros:** consanguinidad, vejez/geriátrico, vacunas desde tabla Vaccinations, inventario vencido/stock bajo

### Filtro de alertas (frontend → backend)

`priority=Crítica|Alta|Media|Baja|urgente` (urgente = Alta+Crítica combinadas)
El backend usa `AlertPriority` enum con valor en español. Filtrar SIEMPRE por objeto enum, no por string.

## Estructura frontend (Feature-Sliced Design)

```
src/
├── app/          # providers, routes, estilos globales
├── pages/        # componentes de página (lazy-loaded)
├── widgets/      # composiciones reutilizables (layout, dashboard, analytics)
├── features/     # casos de uso (auth, dashboard, reporting)
├── entities/     # modelos de dominio con su API (animal, user, breed…)
└── shared/       # ui, hooks, utils, tipos compartidos
```

Rutas protegidas en `src/app/routes/AppRoutes.tsx` via `ProtectedRoute` con `allowedRoles`.

## Servicios API frontend importantes

- `analyticsService.getCompleteDashboardStats()` → `/analytics/dashboard/complete`
- `foodTypesService` → base path `food_types` (underscore)
- Proxy Vite: `/api/v1/*` → `http://localhost:8081`

## Notas de infraestructura

- Redis en WSL: `redis://172.19.44.126:6379/0` (ya configurado en .env)
- PostgreSQL en WSL: `172.19.44.126:5432` (DevBrain GlobalMind)
- DevBrain MCP proxy: activo solo cuando se ejecuta `ag start` (escritorio)
- Sin DevBrain activo: Claude Code arranca sin memoria persistente entre sesiones

---

## Evolución Multi-tenant (en desarrollo)

El sistema está siendo transformado de single-tenant a multi-finca.
**Leer `MULTI_TENANT_SPEC.md` antes de cualquier trabajo relacionado.**

### Decisiones de arquitectura ya tomadas

- **Estrategia:** Row-level tenancy con `finca_id` en 16 tablas
- **Catálogos globales** (sin `finca_id`): breeds, species, diseases, vaccines, medications, route_administrations
- **Punto de filtro central:** `BaseModel.get_namespace_query()` en `base_model.py:289`
- **JWT deseado:** incluye `finca_id` y `finca_type` además de los campos actuales
- **7 roles:** Administrador, Instructor, Aprendiz (Educativa) + Propietario, Capataz, Operario, Veterinario (Tradicional)

### Orden de fases obligatorio
```
F1 (Modelo Finca + migración) → F2 (JWT + Tenant) → F3 (Unicidad) →
F5 (RBAC 7 roles) → F4 (Registro público) → F6 (Mobile/PWA) → F7 (SSE real-time)
```

### Nuevo enum Role (post-F5)
```python
Aprendiz / Instructor / Administrador / Propietario / Capataz / Operario / Veterinario
```

### Nuevas rutas públicas (post-F4)
- `POST /api/v1/public/register` → crear finca + propietario/admin en un paso
- `GET  /api/v1/public/fincas/check-name` → verificar disponibilidad de nombre

### Archivos ya creados (multi-tenant F1–F5 completado)
```
BackFinca/app/models/finca.py                    ✓ EXISTE
BackFinca/app/models/user_finca.py               ✓ EXISTE
BackFinca/app/namespaces/public_namespace.py     ✓ EXISTE
BackFinca/app/utils/tenant_context.py            ✓ EXISTE
VillaLuzFront/src/entities/finca/               ✓ EXISTE
VillaLuzFront/src/shared/api/offline/offlineQueue.ts  ✓ MIGRADO a IndexedDB
```

### Pendientes (post-F6)
```
VillaLuzFront/src/pages/auth/register/index.tsx  (StepFarmType, StepFarmData, StepOwnerData)
VillaLuzFront/src/shared/hooks/useOfflineSync.ts
VillaLuzFront/src/pages/dashboard/operario/OperarioDashboard.tsx
VillaLuzFront/src/widgets/dashboard/LiveStats.tsx
```

---

## PROTECCIÓN DEL SISTEMA — Invariantes que NUNCA deben romperse

> Esta sección existe para que cualquier agente IA sepa qué NO tocar sin autorización explícita del usuario.

### Invariantes del Backend

1. **Multi-tenant filter** — `BaseModel.get_namespace_query()` en `base_model.py:289` aplica `finca_id` a TODOS los queries. Si se elimina o se salta, datos de una finca pueden filtrarse a otra. **No modificar sin test de aislamiento completo.**

2. **RBAC en security_middleware.py** — El middleware evalúa 7 roles en orden estricto. Si se agrega un rol nuevo en `user.py` debe agregarse también aquí, con su bloque `elif`. No reordenar los bloques.

3. **JWT en cookies HttpOnly** — `JWT_TOKEN_LOCATION = ['cookies', 'headers']`. El frontend usa `withCredentials: true`. Cambiar a solo `headers` rompe la seguridad CSRF.

4. **Namespaces de analytics** — El endpoint correcto es `/analytics/dashboard/complete` (no `/analytics/dashboard`). Hay un alias mantenido por compatibilidad, no eliminar.

5. **Alias de rutas** — `food-types` → `food_types` (308 redirect en security_middleware.py). No eliminar.

6. **`datetime.now(timezone.utc)`** — Todos los archivos usan esto ahora (corregido 2026-04-26). NO revertir a `datetime.utcnow()` que está deprecado en Python 3.12+.

### Invariantes del Frontend

1. **offlineQueue usa IndexedDB** (base: `VillaLuzQueue`). No revertir a localStorage (límite 5-10 MB).

2. **Service Worker (sw.ts)** — Tiene BackgroundSync para escrituras offline. La estrategia es `NetworkFirst` para datos de campo y `StaleWhileRevalidate` para catálogos. No simplificar a `CacheFirst` global.

3. **API client (client.ts)** — Tiene gate de autenticación (`ensureAuthReady`), refresh automático de token, y CSRF desde cookies. No reemplazar por fetch simple.

4. **IndexedDB cache en client.ts** — La caché HTTP está en `VillaLuzCache` (DB v1, store `apiCache`). La cola offline está en `VillaLuzQueue` (DB v1, store `offlineQueue`). Son bases separadas para evitar conflictos de versión.

5. **`conditions: ['module']` en vite.config.ts resolve** — Fuerza ESM. Paquetes CJS puros (como react-window) no son compatibles con esta configuración.

6. **`esbuild.drop: ['console', 'debugger']` en producción** — Activado via `isProd`. No eliminar.

7. **Source maps desactivados en producción** (`sourcemap: false` cuando `isProd`). No habilitar en prod.

### Puerto del backend
- **Dev**: 8181 (`.env PORT=8181`)
- **Referenciado en**: `VillaLuzFront/.env VITE_PROXY_TARGET=http://127.0.0.1:8181`
- Si se cambia el puerto, actualizar ambos archivos.

---

## PROTOCOLO DE MANTENIMIENTO DE CONTEXTO

> Ejecutar al inicio de cada sesión significativa o al completar una fase.

### Árbol de estado de fases (actualizar aquí al completar)

```
F1 Modelo Finca + migración BD          ✓ DONE
F2 JWT + Tenant Context                 ✓ DONE
F3 Unicidad por finca                   ✓ DONE
F5 RBAC 7 roles                         ✓ DONE
F4 Registro público finca+propietario   ✓ DONE
F6 Mobile/PWA offline-first             ▶ IN PROGRESS
   ✓ useOfflineSync hook + badge header
   ✓ OperarioDashboard
   ✓ Docker Compose (BackFinca + VillaLuzFront)
   ✓ LiveStats SSE widget
   ✓ QR scanner de animales (BarcodeDetector nativo + fallback manual, /instructor/scanner)
   ✓ Offline fallback page (sw.ts setCatchHandler → offline.html con IndexedDB pending count)
   ✓ Error Boundaries React (ErrorBoundary.tsx envuelve toda la app en main.tsx)
   ✓ Seed data enriquecido (34 tratamientos, 13 controles, 8 eventos reproductivos, 6 lotes)
   ✓ AlertEngine 26 reglas + APScheduler cada 6h + reglas post-parto
   ✓ Filtros de alertas corregidos (enum-aware: Crítica/Alta/Media/Baja/urgente)
   ✓ DailyFarmGuide widget (guía del día basada en alertas reales)
   ✓ UpcomingEventsPanel widget (partos, post-partos, vacunas ICA, controles en próximos N días)
   ✓ MedicalAnalyticsService ampliado (GeneticImprovements + AnimalDiseases + Alerts + ICA compliance)
   ✓ ICAComplianceBadge (verde/amarillo/rojo por animal, visible en AnimalHistoryModal)
   ✓ AnimalHistoryModal: tab Reproducción + ICA badge en header
   ✓ Endpoints: /analytics/animals/{id}/history, /ica-compliance, /upcoming-events
F7 SSE real-time + IA predictiva        ▶ IN PROGRESS
   ✓ LiveStats SSE (conectado)
   ✓ cortex_service.py base (prompt builder)
   ✓ Endpoint API Claude (alertas predictivas) — /analytics/ai-insights
   ✓ DEVBRAIN HARDENED (Security 100%, Perf 100%, Arch 100%)
   ✓ DDD Namespaces Refactor
   ○ Informe ICA (exportar PDF)
   ○ Quick-add forms (campos rápidos móvil)
```

### Archivos de contexto a mantener sincronizados

| Archivo | Cuándo actualizar |
|---|---|
| `CLAUDE.md` → sección "Árbol de fases" | Al completar cualquier ítem ✓ |
| `MULTI_TENANT_SPEC.md` | Al cambiar decisiones de arquitectura |
| `memory/roadmap_campesinos.md` | Al cambiar prioridades del roadmap |
| `memory/known_bugs.md` | Al cerrar o descubrir bugs |
| `scripts/update_project_context.py` | Al completar una fase (sincroniza DevBrain PG) |

### Sincronizar con DevBrain PostgreSQL (persiste entre sesiones)

```bash
# Actualizar estado (DevBrain PG en WSL 172.19.44.126:5432)
python scripts/update_project_context.py

# Ver estado actual
python scripts/update_project_context.py --show

# Marcar fase completada
python scripts/update_project_context.py --phase F6 --status done
```

### Hooks offline — regla de oro

Antes de cualquier feature nuevo: **¿funciona sin conexión?**
- Si escribe datos → usar `offlineQueue.enqueue()` + `useOfflineSync` para mostrar pendientes
- Si lee datos → verificar que hay caché en `VillaLuzCache` (IndexedDB) o `StaleWhileRevalidate` en sw.ts
- Si navega → página de fallback offline en sw.ts para rutas clave
