# 4VillaLuz - Base de Conocimiento y Auditoría del Sistema

## 1. Arquitectura General y Tecnologías Clave

El sistema 4VillaLuz está compuesto por dos componentes principales que siguen un enfoque desacoplado:
- **Backend (BackFinca):** Construido con Python y Flask. Utiliza SQLAlchemy como ORM para la gestión de base de datos. Emplea JWT para la autenticación y protección de rutas a través de middleware de seguridad y control de roles (RBAC).
- **Frontend (VillaLuzFront):** Desarrollado con React y TypeScript, empaquetado con Vite. Implementa la arquitectura **Feature-Sliced Design (FSD)**, organizando el código en `app`, `pages`, `widgets`, `features`, `entities` y `shared`. Además, está configurado como una PWA (Progressive Web App) apoyando una estrategia "offline-first".

## 2. Modelo de Datos y Multi-Tenancy

La aplicación implementa un sistema **Multi-Tenant** a nivel de base de datos utilizando la estrategia de aislamiento por filas (Row-Level Isolation). 
- El contexto de la finca (`finca_id`) se inyecta a través de los tokens JWT y se valida en las peticiones mediante el `BaseModel` (`apply_tenant_filter`, `_validate_and_normalize`).
- **Entidades Clave:** Usuarios (`users`), Fincas (`fincas`), Animales (`animals`), Lotes/Potreros (`fields`), Razas (`breeds`), Controles (`control`), Tratamientos (`treatments`), etc.
- Existe una relación de `user_finca` que conecta administradores/usuarios con múltiples fincas.

## 3. Estructura de la API (Backend)

La API está dividida en `namespaces` que manejan los diferentes dominios del negocio:
- `/auth`, `/security`, `/users`: Gestión de identidad y control de acceso basado en roles (RBAC).
- `/animals`, `/breeds`, `/species`, `/reproduction`, `/growth`: Core del negocio ganadero/agropecuario.
- `/analytics`, `/dashboard`, `/reports`: Generación de estadísticas y visualización de datos de rendimiento.
- Integraciones modernas como Push Notifications (`/push_notifications`) y reportes regulatorios.

## 4. Composición del Frontend

La estructura FSD en `src/` está muy bien delimitada:
- **Entities:** Contiene la lógica de negocio, hooks (`useAnimals.ts`), tipos y llamadas a la API (servicios) de cada dominio (animal, finca, breed, disease, etc.).
- **Features:** Funcionalidades complejas como autenticación, analytics, exportación PWA, y manejo de multi-finca.
- **Widgets:** Componentes complejos de la UI como el `DashboardLayout`, `AnimalCard`, Modales de Árboles Genealógicos, etc.
- **Pages:** Vistas completas que agrupan widgets (ej. `AdminDashboard`, `AnalyticsDashboardPage`).
- **Shared:** Utilidades, cliente API PWA (offline queue/sync), Hooks genéricos (CRUD), configuración de tema y componentes UI reutilizables.

## 5. Deuda Técnica y Áreas de Mejora Identificadas

1. **Normalización del Modelo de Usuario:** El modelo de usuario tiene posibles redundancias relacionadas con la asignación a fincas y roles, que deben simplificarse.
2. **Consistencia en Rutas del Frontend:** Existen inconsistencias menores en las estrategias de enrutamiento y el prefixing de los endpoints de la API.
3. **Aislamiento de Datos (Finca ID):** La columna `finca_id` no está fuertemente tipada como `NOT NULL` en algunas de las tablas base, lo que supone un riesgo potencial de fuga de datos entre inquilinos.

## 6. Recomendaciones Accionables

- **Backend (Seguridad e Integridad):** Aplicar restricciones `NOT NULL` en el esquema a todas las columnas `finca_id` de las tablas que dependen del tenant. Implementar validaciones extra en el interceptor del ORM para bloquear guardados si falta el `finca_id`.
- **Frontend (Estabilidad y Refactorización):** Consolidar las instancias del API Client (`client.ts`, `base-service.ts`) asegurando que el mecanismo de offline queue y la validación de seguridad (authGate) sean procesadas de manera 100% centralizada.
- **Optimización General:** Reforzar las pruebas de aislamiento entre tenants asegurando una cobertura del 100% sobre endpoints de lectura críticos para evitar fugas de datos.
