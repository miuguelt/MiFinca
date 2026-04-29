# Contribuir a 4VillaLuz

## Requisitos previos

- Python 3.11+
- Node.js 22+
- Git

## Arranque local

```bash
# Backend
cd BackFinca
cp .env.production.template .env   # Editar con valores locales
./venv_win/Scripts/python.exe -m pip install -r requirements.txt
./venv_win/Scripts/python.exe -m flask --app wsgi db upgrade
./venv_win/Scripts/python.exe wsgi.py

# Frontend
cd VillaLuzFront
npm install
npm run dev -- --host
```

Credenciales de dev: ver sección **Credenciales de desarrollo** en `CLAUDE.md`.

## Flujo de trabajo

1. Crea una rama desde `develop` con el formato `tipo/descripcion-breve`.
   - Tipos: `feat/`, `fix/`, `refactor/`, `docs/`, `test/`
2. Haz commits atómicos con mensajes en español o inglés, máximo 72 chars en la primera línea.
3. Abre un PR hacia `develop`. La rama `main` solo recibe merges desde `develop` en releases.
4. El CI debe pasar antes del merge (ver sección CI más abajo).

## Tests

### Backend

```bash
cd BackFinca
# Ejecutar toda la suite
./venv_win/Scripts/python.exe -m pytest

# Con cobertura
./venv_win/Scripts/python.exe -m pytest --cov=app --cov-report=term-missing

# Solo tests de un módulo
./venv_win/Scripts/python.exe -m pytest tests/test_rbac_middleware.py -v
```

La suite actual cubre:
- **RBAC**: cada rol bloqueado/permitido vía HTTP (`test_rbac_middleware.py`)
- **Auth**: login, usuario inactivo, aprobación pendiente (`test_auth_endpoints.py`)
- **Tenant isolation**: datos de una finca no visibles en otra (`test_tenant_isolation.py`)
- **Multi-finca**: registro y acceso multi-finca (`test_multi_finca.py`)

Umbral mínimo de cobertura: **30 %**. El CI falla si no se alcanza.

### Frontend

```bash
cd VillaLuzFront
npm test           # Jest (unit + component)
npm run test:e2e   # Playwright (E2E)
npx tsc --noEmit   # Type check
```

## CI (GitHub Actions)

El pipeline en `.github/workflows/ci.yml` ejecuta en cada push/PR:

| Paso | Descripción |
|---|---|
| `pip-audit` | CVEs conocidos (continue-on-error) |
| `bandit -ll` | Análisis estático de seguridad Python (bloquea en HIGH) |
| `pytest --cov-fail-under=30` | Suite completa con umbral de cobertura |
| `tsc --noEmit` | Type checking TypeScript |
| `npm run build` | Build de producción Vite |

## Convenciones de código

### Backend (Python)

- Estilo PEP 8. Usar `ruff` si está disponible localmente.
- Modelos: heredar de `BaseModel`. Nunca saltear `get_namespace_query()` para queries tenant-aware.
- Enums: definir con `.value` en español (ej. `Sex.Hembra = 'Hembra'`).
- No usar `datetime.utcnow()` — usar `datetime.now(timezone.utc)`.
- No hardcodear `finca_id` en tests; usar el fixture `finca_id` del `conftest.py`.

### Frontend (TypeScript/React)

- Feature-Sliced Design: `entities/` para modelos, `features/` para casos de uso.
- Toda escritura offline debe pasar por `offlineQueue.enqueue()`.
- Usar `useQuery`/`useMutation` de React Query para llamadas API.
- Formularios: React Hook Form + Zod.

## Checklist de PR

- [ ] Los tests pasan localmente (`pytest` y `npm test`)
- [ ] No hay `console.log` ni `print` de debug
- [ ] Si hay nuevo modelo: está en `TENANT_MODELS` (si aplica) y tiene índice `finca_id`
- [ ] Si hay nueva ruta pública: está en `public_paths` del `security_middleware.py`
- [ ] Si hay nueva ruta privada: tiene el rol correcto en el RBAC y un test de integración
- [ ] Si hay migración: fue generada con `flask db migrate` y revisada antes de subir

## Variables de entorno requeridas

Ver `BackFinca/.env.production.template` para el listado completo con descripción de cada variable.

## Arquitectura

Ver `CLAUDE.md` para la arquitectura completa, decisiones de diseño y fases del roadmap.
