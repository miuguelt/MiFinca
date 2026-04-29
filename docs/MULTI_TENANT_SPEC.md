# Especificación Multi-tenant — 4VillaLuz

> **Para IAs que continúan este trabajo:** Este documento es autosuficiente.
> Contiene todas las decisiones de arquitectura, archivos exactos a crear/modificar,
> fragmentos de código y criterios de aceptación. No se necesita contexto previo.
> Ejecuta las fases en orden. Cada fase tiene su propia sección de verificación.

---

## Estado Actual del Sistema (punto de partida)

- **Backend:** `BackFinca/` — Flask 3.1.2 + Flask-RESTX + SQLAlchemy + SQLite (dev) / MySQL (prod)
- **Frontend:** `VillaLuzFront/` — React 18 + Vite + TypeScript + Tailwind CSS
- **Auth:** JWT en cookies HttpOnly + Bearer headers (`flask-jwt-extended`)
- **Cache:** Redis en WSL `172.19.44.126:6379`
- **Arranque backend:** `cd BackFinca && ./venv_win/Scripts/python.exe wsgi.py` → `http://localhost:8081`
- **Arranque frontend:** `cd VillaLuzFront && npm run dev -- --host` → `https://localhost:5180`

### Sistema actual: **single-tenant**
No existe tabla `Finca`. Todos los datos son de una sola organización (Villa Luz).
El objetivo es transformarlo en **multi-tenant row-level**: una tabla `finca` + columna
`finca_id` en 16 tablas + filtro automático en el query engine central.

---

## Arquitectura Decidida

### Estrategia: Row-level tenancy con `finca_id`
Compatible con SQLite (dev) y MySQL (prod). Sin cambio de motor de BD.

### Tablas que reciben `finca_id` (16 — datos de la finca)
```
users, animals, fields, food_types, inventory, alerts,
activity_log, activity_daily_agg, controls, treatments,
vaccinations, genetic_improvements, reproduction,
animal_diseases, animal_images, animal_fields
```

### Tablas que NO cambian (catálogos globales compartidos)
```
breeds, species, diseases, vaccines, medications,
route_administrations, treatment_medications, treatment_vaccines
```
Razón: Brahman es Brahman en cualquier finca. La vacuna de Fiebre Aftosa es global.
`treatment_medications` y `treatment_vaccines` son pivotes de `treatments` — heredan
aislamiento por la FK a `treatments.finca_id`.

### Punto de inyección del filtro: `BaseModel.get_namespace_query()`
Archivo: `BackFinca/app/models/base_model.py`, línea 289.
Un cambio aquí protege los 31 namespaces automáticamente.

### JWT Claims (estado deseado)
```json
{
  "sub": "user_id_string",
  "id": 123,
  "identification": 1098,
  "role": "Propietario",
  "fullname": "Carlos Ruiz",
  "finca_id": 1,
  "finca_type": "Tradicional"
}
```

### Roles del sistema (7 roles)
```python
# Finca Educativa
Administrador  # acceso total a su finca
Instructor     # GET todo + crear diagnósticos y controles
Aprendiz       # solo GET

# Finca Tradicional
Propietario    # acceso total a su finca (como Administrador)
Capataz        # editar animales y potreros; no puede borrar usuarios ni ver /users
Operario       # GET + POST solo en /controls y /animal-fields
Veterinario    # GET + POST solo en /vaccinations, /treatments, /animal-diseases, /controls
```

### Tipos de finca
```python
Educativa   # roles: Administrador, Instructor, Aprendiz
Tradicional # roles: Propietario, Capataz, Operario, Veterinario
```

---

## Orden de Ejecución de Fases

```
F1 → F2 → F3 → F5 → F4 → F6 → F7
```

| # | Fase | Backend | Frontend | Riesgo |
|---|---|---|---|---|
| F1 | Modelo Finca + Migración BD | 8h | 0h | Alto |
| F2 | JWT + TenantMiddleware | 4h | 1h | Medio |
| F3 | Unicidad tenant-aware | 3h | 0h | Bajo |
| F4 | Registro público | 6h | 8h | Bajo |
| F5 | RBAC 7 roles | 3h | 2h | Bajo |
| F6 | Mobile / PWA Offline | 0h | 8h | Bajo |
| F7 | Dashboard real-time (SSE) | 4h | 4h | Bajo |

---

## FASE 1 — Modelo Finca + Migración de Base de Datos

### 1.1 Crear modelo Finca

**Archivo a crear:** `BackFinca/app/models/finca.py`

```python
from app import db
import enum
from app.models.base_model import BaseModel


class FarmType(enum.Enum):
    Educativa   = 'Educativa'
    Tradicional = 'Tradicional'

    def __str__(self):
        return str(self.value)


class Finca(BaseModel):
    __tablename__ = 'finca'

    id           = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name         = db.Column(db.String(255), nullable=False)
    type         = db.Column(db.Enum(FarmType), nullable=False)
    nit          = db.Column(db.String(20),  nullable=True)
    department   = db.Column(db.String(100), nullable=True)
    municipality = db.Column(db.String(100), nullable=True)
    address      = db.Column(db.String(255), nullable=True)
    is_active    = db.Column(db.Boolean, default=True, nullable=False)
    logo_url     = db.Column(db.String(500), nullable=True)

    _namespace_fields   = ['id', 'name', 'type', 'nit', 'department',
                           'municipality', 'address', 'is_active', 'logo_url',
                           'created_at', 'updated_at']
    _required_fields    = ['name', 'type']
    _unique_fields      = ['name']
    _enum_fields        = {'type': FarmType}
    _searchable_fields  = ['name', 'department', 'municipality']
    _filterable_fields  = ['type', 'is_active']
    _sortable_fields    = ['id', 'name', 'created_at']

    def __repr__(self):
        return f'<Finca {self.id}: {self.name} ({self.type.value})>'
```

### 1.2 Registrar modelo en `__init__.py`

**Archivo:** `BackFinca/app/models/__init__.py`

Agregar al final de las importaciones:
```python
from app.models.finca import Finca, FarmType
```

### 1.3 Script de migración

**Archivo a crear:** `BackFinca/migrations/001_add_multi_tenant.py`

```python
"""
Migración 001: Agregar multi-tenancy.
Crea tabla finca, agrega finca_id a 16 tablas, migra datos existentes
a Finca id=1 (Villa Luz - Educativa).

Ejecutar: ./venv_win/Scripts/python.exe migrations/001_add_multi_tenant.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from sqlalchemy import text

TENANT_TABLES = [
    'user', 'animals', 'fields', 'food_types', 'inventory',
    'alerts', 'activity_log', 'activity_daily_agg', 'controls',
    'treatments', 'vaccinations', 'genetic_improvements',
    'reproduction', 'animal_diseases', 'animal_images', 'animal_fields'
]

def upgrade():
    app = create_app()
    with app.app_context():
        # 1. Crear tabla finca
        db.create_all()
        print("Tabla 'finca' creada.")

        # 2. Insertar Finca default (Villa Luz)
        existing = db.session.execute(text("SELECT id FROM finca WHERE id = 1")).fetchone()
        if not existing:
            db.session.execute(text(
                "INSERT INTO finca (id, name, type, is_active, created_at, updated_at) "
                "VALUES (1, 'Villa Luz', 'Educativa', 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            ))
            db.session.commit()
            print("Finca default 'Villa Luz' (id=1) creada.")
        else:
            print("Finca id=1 ya existe, omitiendo inserción.")

        # 3. Agregar finca_id a cada tabla tenant
        for table in TENANT_TABLES:
            # Verificar si ya existe la columna
            try:
                db.session.execute(text(f"SELECT finca_id FROM {table} LIMIT 1"))
                print(f"  [{table}] finca_id ya existe, omitiendo.")
                continue
            except Exception:
                pass

            print(f"  [{table}] Agregando finca_id...")
            # SQLite no soporta NOT NULL sin default en ALTER TABLE,
            # por eso primero nullable, luego update, luego el constraint
            # se gestiona a nivel de aplicación (SQLAlchemy)
            db.session.execute(text(
                f"ALTER TABLE {table} ADD COLUMN finca_id INTEGER REFERENCES finca(id)"
            ))
            db.session.execute(text(f"UPDATE {table} SET finca_id = 1"))
            db.session.commit()
            print(f"  [{table}] finca_id asignado = 1 para todos los registros.")

        # 4. Corregir unicidad de animals.record: global → por finca
        # En SQLite no se puede DROP CONSTRAINT directamente.
        # Se requiere recrear la tabla (usar script manual o Alembic en producción MySQL).
        # Para MySQL/MariaDB (producción):
        # ALTER TABLE animals DROP INDEX uq_animals_record;
        # ALTER TABLE animals ADD UNIQUE KEY uq_animals_record_finca (record, finca_id);
        print("\nMigración completada.")
        print("NOTA: En MySQL/producción ejecutar manualmente:")
        print("  ALTER TABLE animals DROP INDEX record;")
        print("  ALTER TABLE animals ADD UNIQUE KEY uq_animals_record_finca (record, finca_id);")

if __name__ == '__main__':
    upgrade()
```

### 1.4 Agregar `finca_id` a los 16 modelos SQLAlchemy

Para cada uno de los siguientes archivos, agregar la columna y la relación.
El patrón es idéntico en todos:

```python
# Patrón a agregar en CADA modelo de la lista TENANT_TABLES:
finca_id = db.Column(db.Integer, db.ForeignKey('finca.id'), nullable=True)
# nullable=True por compatibilidad con migración; la app garantiza que siempre viene del JWT
```

**Archivos a modificar y dónde insertar la línea** (después del último `db.Column`
de FK existente, o antes de `_namespace_fields`):

| Archivo | Insertar después de |
|---|---|
| `app/models/user.py` | línea 43 (`status = db.Column(...)`) |
| `app/models/animals.py` | línea 59 (`idMother = db.Column(...)`) |
| `app/models/fields.py` | después de `food_type_id = db.Column(...)` |
| `app/models/foodTypes.py` | después del último `db.Column` |
| `app/models/inventory.py` | después del último `db.Column` |
| `app/models/alerts.py` | después del último `db.Column` |
| `app/models/activity_log.py` | después del último `db.Column` |
| `app/models/activity_daily_agg.py` | después del último `db.Column` |
| `app/models/control.py` | después del último `db.Column` |
| `app/models/treatments.py` | después del último `db.Column` |
| `app/models/vaccinations.py` | después del último `db.Column` |
| `app/models/geneticImprovements.py` | después del último `db.Column` |
| `app/models/reproduction.py` | después del último `db.Column` |
| `app/models/animalDiseases.py` | después del último `db.Column` |
| `app/models/animal_images.py` | después del último `db.Column` |
| `app/models/animalFields.py` | después del último `db.Column` |

También agregar `'finca_id'` a `_namespace_fields` y `_filterable_fields` de cada modelo.

### Verificación F1
```bash
cd BackFinca
./venv_win/Scripts/python.exe migrations/001_add_multi_tenant.py
./venv_win/Scripts/python.exe -c "
from app import create_app, db
from app.models.finca import Finca
app = create_app()
with app.app_context():
    f = Finca.query.first()
    print('Finca creada:', f.name, f.type)
    from app.models.animals import Animals
    a = Animals.query.first()
    print('Animal finca_id:', a.finca_id)
"
```
Resultado esperado: `Finca creada: Villa Luz FarmType.Educativa` y `Animal finca_id: 1`

---

## FASE 2 — JWT Extendido + TenantMiddleware

### 2.1 Archivo de contexto de tenant

**Archivo a crear:** `BackFinca/app/utils/tenant_context.py`

```python
"""
Utilidades para obtener y aplicar el contexto de tenant (finca) desde el JWT.
"""
from flask_jwt_extended import get_jwt, verify_jwt_in_request
import logging

logger = logging.getLogger(__name__)

# Modelos que tienen finca_id y deben ser filtrados por tenant
TENANT_MODEL_NAMES = {
    'User', 'Animals', 'Fields', 'FoodTypes', 'Inventory',
    'Alerts', 'ActivityLog', 'Controls', 'Treatments',
    'Vaccinations', 'GeneticImprovements', 'Reproduction',
    'AnimalDiseases', 'AnimalImages', 'AnimalFields',
    'ActivityDailyAgg',
}


def get_current_finca_id() -> int | None:
    """Extrae finca_id del JWT activo. Retorna None si no hay JWT o no tiene finca_id."""
    try:
        claims = get_jwt()
        return claims.get('finca_id')
    except Exception:
        return None


def get_current_finca_type() -> str | None:
    """Extrae finca_type del JWT activo."""
    try:
        claims = get_jwt()
        return claims.get('finca_type')
    except Exception:
        return None


def is_tenant_model(model_class) -> bool:
    """Retorna True si el modelo debe ser filtrado por finca_id."""
    return model_class.__name__ in TENANT_MODEL_NAMES
```

### 2.2 Extender JWT claims en login

**Archivo:** `BackFinca/app/namespaces/auth_namespace.py`
**Línea actual 224–228** (bloque `user_claims = {...}`):

Reemplazar:
```python
user_claims = {
    'id': user.id,
    'identification': user.identification,
    'role': user.role.value,
    'fullname': user.fullname
}
```

Por:
```python
user_claims = {
    'id':           user.id,
    'identification': user.identification,
    'role':         user.role.value,
    'fullname':     user.fullname,
    'finca_id':     user.finca_id,
    'finca_type':   user.finca.type.value if user.finca else None,
}
```

También hacer lo mismo en `RefreshTokenResource` (busca el bloque donde se regeneran
los claims del refresh token, típicamente obtiene el usuario de la BD y recrea los claims).

### 2.3 Inyectar filtro de tenant en BaseModel

**Archivo:** `BackFinca/app/models/base_model.py`
**Línea 289** (`query = cls.query` al inicio de `get_namespace_query`):

Reemplazar:
```python
query = cls.query
```

Por:
```python
query = cls.query
# Inyectar filtro de tenant automáticamente
try:
    from app.utils.tenant_context import get_current_finca_id, is_tenant_model
    if is_tenant_model(cls):
        finca_id = get_current_finca_id()
        if finca_id and hasattr(cls, 'finca_id'):
            query = query.filter(cls.finca_id == finca_id)
except Exception:
    pass  # Fuera de contexto JWT (seeds, tests) — no filtrar
```

También aplicar en `get_all()` (línea ~876), `get_by_id()` (línea ~834) y
`get_filtered()` (línea ~891) con el mismo patrón.

### 2.4 Agregar `finca` a User para poder acceder a `user.finca`

**Archivo:** `BackFinca/app/models/user.py`

Agregar después de las relaciones existentes (línea ~71):
```python
finca = db.relationship('Finca', foreign_keys=[finca_id], lazy='joined')
```

### Verificación F2
```bash
# Login y verificar que el token incluye finca_id
curl -X POST http://localhost:8081/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier": "1098", "password": "Admin1234!"}' | python -m json.tool
# En el token decodificado deben aparecer: finca_id: 1, finca_type: "Educativa"

# Verificar aislamiento: el token de Admin debe retornar solo animales de finca_id=1
curl -H "Authorization: Bearer <token>" http://localhost:8081/api/v1/animals | python -m json.tool
```

---

## FASE 3 — Unicidad Tenant-Aware

### Problema
`BaseModel._validate_and_normalize()` línea 133–140 valida unicidad globalmente.
Post-migración, si Finca A tiene un animal con `record="001"`, Finca B no puede crear
otro con `record="001"`, lo cual es incorrecto.

### Solución

**Archivo:** `BackFinca/app/models/base_model.py`
**Línea 133–140** (bloque de validación de `_unique_fields`):

Reemplazar:
```python
for field in cls._unique_fields:
    if field in data and data[field] is not None:
        query = cls.query.filter(getattr(cls, field) == data[field])
        if is_update and instance_id:
            query = query.filter(cls.id != instance_id)
        
        if query.first():
            val = data.get(field)
            errors.append(f"El valor '{val}' ya existe para el campo '{field}'")
```

Por:
```python
# Campos que deben ser únicos GLOBALMENTE (cross-finca)
GLOBAL_UNIQUE_FIELDS = {'email', 'identification', 'phone'}

for field in cls._unique_fields:
    if field in data and data[field] is not None:
        query = cls.query.filter(getattr(cls, field) == data[field])
        if is_update and instance_id:
            query = query.filter(cls.id != instance_id)

        # Para modelos tenant con campos no-globales, limitar unicidad por finca
        if field not in GLOBAL_UNIQUE_FIELDS and hasattr(cls, 'finca_id'):
            try:
                from app.utils.tenant_context import get_current_finca_id
                finca_id = data.get('finca_id') or get_current_finca_id()
                if finca_id:
                    query = query.filter(cls.finca_id == finca_id)
            except Exception:
                pass

        if query.first():
            val = data.get(field)
            errors.append(f"El valor '{val}' ya existe para el campo '{field}'")
```

### Reglas resultantes
- `user.email` → único globalmente (una persona, un email en todo el sistema)
- `user.identification` → único globalmente (cédula es única en Colombia)
- `user.phone` → único globalmente
- `animals.record` → único por finca (el arete "001" puede existir en múltiples fincas)
- Todos los demás campos en `_unique_fields` de modelos tenant → únicos por finca

### Verificación F3
```bash
# Crear una segunda finca manualmente en la BD
# Crear un animal con record="TEST-001" en finca_id=1 (ya existe de seed)
# Intentar crear animal con record="TEST-001" en finca_id=2 → debe PERMITIRLO
# Intentar crear animal con record="TEST-001" en finca_id=1 → debe RECHAZARLO
```

---

## FASE 4 — Registro Público de Finca

### 4.1 Namespace público

**Archivo a crear:** `BackFinca/app/namespaces/public_namespace.py`

```python
from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import create_access_token, create_refresh_token, set_access_cookies, set_refresh_cookies
from flask import jsonify
from app import db
from app.models.finca import Finca, FarmType
from app.models.user import User, Role
from app.models.base_model import ValidationError
from app.utils.response_handler import APIResponse
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

public_ns = Namespace('public', description='Endpoints públicos de registro', path='/public')

register_model = public_ns.model('RegisterFinca', {
    'finca': public_ns.model('FincaData', {
        'name':         fields.String(required=True,  example='Finca El Paraíso'),
        'type':         fields.String(required=True,  example='Tradicional',
                                      enum=['Educativa', 'Tradicional']),
        'department':   fields.String(required=False, example='Antioquia'),
        'municipality': fields.String(required=False, example='Medellín'),
        'nit':          fields.String(required=False, example='900123456-1'),
    }),
    'owner': public_ns.model('OwnerData', {
        'identification': fields.Integer(required=True,  example=1234567890),
        'fullname':       fields.String(required=True,  example='Carlos Ruiz'),
        'email':          fields.String(required=True,  example='carlos@example.com'),
        'phone':          fields.String(required=True,  example='3001234567'),
        'password':       fields.String(required=True,  example='Segura123!'),
    }),
})


@public_ns.route('/register')
class RegisterFincaResource(Resource):
    @public_ns.expect(register_model)
    def post(self):
        """Crear nueva finca con su primer usuario administrador/propietario."""
        data = request.get_json() or {}
        finca_data = data.get('finca', {})
        owner_data = data.get('owner', {})

        if not finca_data or not owner_data:
            return APIResponse.validation_error({
                'finca': 'Datos de finca requeridos',
                'owner': 'Datos del propietario requeridos',
            })

        try:
            # Atomicidad: rollback si falla cualquier parte
            finca = Finca.create(**finca_data)

            # El primer usuario de la finca es Administrador (Educativa) o Propietario (Tradicional)
            role = 'Administrador' if finca.type == FarmType.Educativa else 'Propietario'
            owner_data['finca_id'] = finca.id
            owner_data['role'] = role
            owner = User.create(**owner_data)

            # Generar tokens de bienvenida con finca_id incluido
            claims = {
                'id':             owner.id,
                'identification': owner.identification,
                'role':           owner.role.value,
                'fullname':       owner.fullname,
                'finca_id':       finca.id,
                'finca_type':     finca.type.value,
            }
            access_token  = create_access_token(str(owner.id), additional_claims=claims)
            refresh_token = create_refresh_token(str(owner.id), additional_claims=claims)

            response_data = {
                'finca':        finca.to_namespace_dict(),
                'user':         owner.to_namespace_dict(),
                'access_token': access_token,
                'message':      f'Bienvenido a {finca.name}',
            }
            api_response, status_code = APIResponse.success(
                message='Finca registrada exitosamente',
                data=response_data
            )
            resp = jsonify(api_response)
            set_access_cookies(resp, access_token)
            set_refresh_cookies(resp, refresh_token)
            resp.status_code = 201
            return resp

        except ValidationError as e:
            db.session.rollback()
            return APIResponse.validation_error(e.errors or [e.message])
        except Exception as e:
            db.session.rollback()
            logger.error('Error en registro de finca: %s', e, exc_info=True)
            return APIResponse.error('Error interno del servidor', status_code=500)


@public_ns.route('/fincas/check-name')
class CheckFincaNameResource(Resource):
    def get(self):
        """Verificar si el nombre de finca está disponible."""
        name = request.args.get('name', '').strip()
        if not name:
            return APIResponse.validation_error({'name': 'Nombre requerido'})
        exists = Finca.query.filter(Finca.name.ilike(name)).first() is not None
        return APIResponse.success({'available': not exists})
```

### 4.2 Registrar namespace en la app

**Archivo:** `BackFinca/app/__init__.py` (o donde se registran los namespaces)

Buscar el bloque donde se importan y registran namespaces (usualmente `api.add_namespace(...)`).
Agregar:
```python
from app.namespaces.public_namespace import public_ns
api.add_namespace(public_ns)
```

### 4.3 Agregar rutas al whitelist del middleware

**Archivo:** `BackFinca/app/utils/security_middleware.py`
**Línea ~40** (bloque `public_paths = {...}`):

Agregar:
```python
'/api/v1/public/register',
'/api/v1/public/fincas/check-name',
'/api/v1/public',
```

### 4.4 Frontend — Pantallas de registro

**Estructura de archivos nuevos:**
```
VillaLuzFront/src/pages/auth/register/
├── index.tsx              # Contenedor con stepper (3 pasos)
├── StepFarmType.tsx       # Paso 1: selector tipo Educativa | Tradicional
├── StepFarmData.tsx       # Paso 2: nombre, municipio, departamento, NIT
└── StepOwnerData.tsx      # Paso 3: identificación, nombre, email, teléfono, contraseña
```

**Archivo:** `VillaLuzFront/src/entities/finca/api/finca.service.ts`
```typescript
import { apiClient } from '@/shared/api/client'

export interface RegisterFincaPayload {
  finca: {
    name: string
    type: 'Educativa' | 'Tradicional'
    department?: string
    municipality?: string
    nit?: string
  }
  owner: {
    identification: number
    fullname: string
    email: string
    phone: string
    password: string
  }
}

export const fincaService = {
  register: (payload: RegisterFincaPayload) =>
    apiClient.post('/api/v1/public/register', payload),

  checkName: (name: string) =>
    apiClient.get(`/api/v1/public/fincas/check-name?name=${encodeURIComponent(name)}`),
}
```

**Agregar ruta en `AppRoutes.tsx`:**
```tsx
import RegisterPage from '@/pages/auth/register/index'
// Dentro de <Routes>:
<Route path="/register" element={<RegisterPage />} />
```

**Agregar link en `LandingPage` y en `LoginPage`:**
```tsx
<Link to="/register">Registrar mi finca gratis</Link>
```

### Verificación F4
```bash
curl -X POST http://localhost:8081/api/v1/public/register \
  -H "Content-Type: application/json" \
  -d '{
    "finca": {"name": "Finca El Roble", "type": "Tradicional", "department": "Antioquia"},
    "owner": {"identification": 9999999, "fullname": "Juan Test",
              "email": "juan@test.com", "phone": "3009999999", "password": "Test1234!"}
  }' | python -m json.tool
# Esperado: 201 con finca.id, user.role="Propietario", access_token presente
```

---

## FASE 5 — RBAC con 7 Roles

### 5.1 Extender enum Role

**Archivo:** `BackFinca/app/models/user.py`
**Línea 10–13** (clase `Role`):

Reemplazar:
```python
class Role(enum.Enum):
    Aprendiz      = 'Aprendiz'
    Instructor    = 'Instructor'
    Administrador = 'Administrador'
```

Por:
```python
class Role(enum.Enum):
    # Finca Educativa
    Aprendiz      = 'Aprendiz'
    Instructor    = 'Instructor'
    Administrador = 'Administrador'
    # Finca Tradicional
    Propietario   = 'Propietario'
    Capataz       = 'Capataz'
    Operario      = 'Operario'
    Veterinario   = 'Veterinario'
```

**IMPORTANTE:** En MySQL, esta migración requiere:
```sql
ALTER TABLE user MODIFY COLUMN role ENUM(
  'Aprendiz','Instructor','Administrador',
  'Propietario','Capataz','Operario','Veterinario'
) NOT NULL;
```

### 5.2 Reemplazar lógica RBAC en middleware

**Archivo:** `BackFinca/app/utils/security_middleware.py`
**Línea 92–120** (bloque `need_admin = (...)` y el `if need_admin`):

Reemplazar todo el bloque de RBAC por:
```python
from flask_jwt_extended import get_jwt
user_claims = get_jwt() if user_id else {}
role         = user_claims.get('role')
finca_type   = user_claims.get('finca_type')

# Rutas que siempre requieren Administrador o Propietario (gestión de usuarios)
OWNER_ONLY_PREFIXES = ('/api/v1/users', '/api/v1/security')

# Rutas de salud accesibles por Veterinario y roles superiores
HEALTH_PATHS = (
    '/api/v1/vaccinations', '/api/v1/treatments',
    '/api/v1/animal-diseases', '/api/v1/controls',
)

# Rutas donde Operario puede crear (POST)
OPERARIO_POST_PATHS = ('/api/v1/controls', '/api/v1/animal-fields')

# Roles con escritura total en su finca
WRITE_ROLES = {'Administrador', 'Propietario'}

denied = None

if role in WRITE_ROLES:
    # Acceso total a su propia finca
    if any(path.startswith(p) for p in OWNER_ONLY_PREFIXES) and request.method in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE'):
        pass  # Permitido
    # Administrador no puede ver usuarios de otras fincas — el filtro de tenant en BaseModel lo garantiza

elif role == 'Instructor':
    if request.method in ('PUT', 'PATCH', 'DELETE'):
        denied = 'Instructores no pueden modificar ni eliminar registros'
    elif any(path.startswith(p) for p in OWNER_ONLY_PREFIXES):
        denied = 'Instructores no tienen acceso a usuarios ni seguridad'

elif role == 'Aprendiz':
    if request.method != 'GET':
        denied = 'Aprendices solo tienen acceso de lectura'
    elif any(path.startswith(p) for p in OWNER_ONLY_PREFIXES):
        denied = 'Aprendices no tienen acceso a usuarios ni seguridad'

elif role == 'Capataz':
    if request.method == 'DELETE':
        denied = 'Capataces no pueden eliminar registros'
    elif any(path.startswith(p) for p in OWNER_ONLY_PREFIXES):
        denied = 'Capataces no tienen acceso a usuarios ni seguridad'

elif role == 'Veterinario':
    if not any(path.startswith(p) for p in HEALTH_PATHS):
        if request.method != 'GET':
            denied = 'Veterinarios solo pueden escribir en módulos de salud'
    elif request.method in ('PUT', 'PATCH', 'DELETE'):
        denied = 'Veterinarios solo pueden crear registros de salud, no modificarlos'

elif role == 'Operario':
    if request.method == 'GET':
        # Operarios pueden ver animales y potreros de su finca
        if any(path.startswith(p) for p in OWNER_ONLY_PREFIXES):
            denied = 'Operarios no tienen acceso a usuarios'
    elif request.method == 'POST':
        if not any(path.startswith(p) for p in OPERARIO_POST_PATHS):
            denied = 'Operarios solo pueden registrar pesajes y traslados'
    else:
        denied = 'Operarios no pueden modificar ni eliminar registros'

else:
    denied = f'Rol desconocido: {role}'

if denied:
    return APIResponse.error(
        f'Acceso prohibido: {denied}',
        status_code=403,
        error_code='FORBIDDEN',
        details={'role': role, 'method': request.method, 'path': raw_path},
    )
```

### 5.3 Validar rol coherente con tipo de finca

**Archivo:** `BackFinca/app/namespaces/public_namespace.py` (ya creado en F4)

Agregar en `RegisterFincaResource.post()` antes de crear el usuario:
```python
FINCA_TYPE_ROLES = {
    'Educativa':   {'Administrador', 'Instructor', 'Aprendiz'},
    'Tradicional': {'Propietario', 'Capataz', 'Operario', 'Veterinario'},
}
```

### 5.4 Validar rol al crear usuarios dentro de una finca

**Archivo:** `BackFinca/app/namespaces/users_namespace.py` (o el namespace que gestiona usuarios)

En el endpoint POST de creación de usuario, agregar validación:
```python
from flask_jwt_extended import get_jwt
finca_type = get_jwt().get('finca_type')
requested_role = data.get('role')

FINCA_TYPE_ROLES = {
    'Educativa':   {'Administrador', 'Instructor', 'Aprendiz'},
    'Tradicional': {'Propietario', 'Capataz', 'Operario', 'Veterinario'},
}
valid_roles = FINCA_TYPE_ROLES.get(finca_type, set())
if requested_role and requested_role not in valid_roles:
    return APIResponse.validation_error({
        'role': f"Rol '{requested_role}' no válido para finca {finca_type}. "
                f"Roles permitidos: {', '.join(valid_roles)}"
    })
```

### 5.5 Frontend — actualizar ProtectedRoute y rutas

**Archivo:** `VillaLuzFront/src/app/routes/AppRoutes.tsx`

Las rutas admin deben también permitir `Propietario`:
```tsx
// Antes:
<ProtectedRoute allowedRoles={['Administrador']}>
// Después:
<ProtectedRoute allowedRoles={['Administrador', 'Propietario']}>
```

Agregar dashboard de operario:
```tsx
// Nueva ruta:
<Route path="/dashboard/operario/*" element={
  <ProtectedRoute allowedRoles={['Operario']}>
    <Outlet />
  </ProtectedRoute>
}>
  <Route path="home" element={<OperarioDashboard />} />
</Route>
```

**Archivo:** `VillaLuzFront/src/features/auth/model/useAuth.ts` (o donde esté el tipo User)

Agregar los nuevos roles al tipo:
```typescript
export type UserRole =
  | 'Administrador' | 'Instructor' | 'Aprendiz'    // Educativa
  | 'Propietario'  | 'Capataz'    | 'Operario'     // Tradicional
  | 'Veterinario'                                    // Tradicional
```

**Archivo:** `VillaLuzFront/src/pages/dashboard/RoleDashboardRedirect.tsx`

Agregar los nuevos roles al redirect:
```typescript
const ROLE_PATHS: Record<string, string> = {
  Administrador: '/dashboard/admin/home',
  Propietario:   '/dashboard/admin/home',    // mismo dashboard
  Instructor:    '/dashboard/instructor/home',
  Capataz:       '/dashboard/instructor/home', // mismo nivel que instructor por ahora
  Aprendiz:      '/dashboard/apprentice/home',
  Operario:      '/dashboard/operario/home',
  Veterinario:   '/dashboard/veterinario/home',
}
```

### Verificación F5
```bash
# Crear usuario Operario en la finca (con token de Propietario)
# Hacer login con el Operario
# Intentar GET /animals → debe funcionar
# Intentar POST /animals → debe retornar 403
# Intentar POST /controls → debe funcionar
# Intentar POST /vaccines → debe retornar 403
```

---

## FASE 6 — Mobile-First y PWA Offline

### Objetivo
Permitir que un operario registre pesajes, traslados y partos sin conexión a internet.
Los datos se sincronizan cuando hay señal.

### 6.1 Cola offline en IndexedDB

**Archivo a crear:** `VillaLuzFront/src/shared/lib/offline-queue.ts`

```typescript
const DB_NAME = 'villaluz-offline'
const STORE   = 'pending-ops'

export interface PendingOp {
  id:        string
  url:       string
  method:    'POST' | 'PATCH'
  body:      unknown
  timestamp: number
  finca_id:  number
  retries:   number
}

async function openDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1)
    req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: 'id' })
    req.onsuccess = () => resolve(req.result)
    req.onerror   = () => reject(req.error)
  })
}

export async function enqueueOp(op: Omit<PendingOp, 'id' | 'retries'>): Promise<void> {
  const db    = await openDB()
  const store = db.transaction(STORE, 'readwrite').objectStore(STORE)
  store.add({ ...op, id: crypto.randomUUID(), retries: 0 })
}

export async function getPendingOps(): Promise<PendingOp[]> {
  const db    = await openDB()
  const store = db.transaction(STORE, 'readonly').objectStore(STORE)
  return new Promise((resolve, reject) => {
    const req = store.getAll()
    req.onsuccess = () => resolve(req.result)
    req.onerror   = () => reject(req.error)
  })
}

export async function removeOp(id: string): Promise<void> {
  const db    = await openDB()
  const store = db.transaction(STORE, 'readwrite').objectStore(STORE)
  store.delete(id)
}

export async function flushQueue(authToken: string): Promise<number> {
  const ops = await getPendingOps()
  let synced = 0
  for (const op of ops) {
    try {
      const res = await fetch(op.url, {
        method:  op.method,
        headers: { 'Content-Type': 'application/json',
                   'Authorization': `Bearer ${authToken}` },
        body:    JSON.stringify(op.body),
      })
      if (res.ok) {
        await removeOp(op.id)
        synced++
      }
    } catch {
      // Dejar en cola para el próximo intento
    }
  }
  return synced
}
```

### 6.2 Hook de sync automático

**Archivo a crear:** `VillaLuzFront/src/shared/hooks/useOfflineSync.ts`

```typescript
import { useEffect, useCallback } from 'react'
import { flushQueue } from '@/shared/lib/offline-queue'
import { useAuth } from '@/features/auth/model/useAuth'

export function useOfflineSync() {
  const { accessToken } = useAuth() as any

  const sync = useCallback(async () => {
    if (!accessToken || !navigator.onLine) return
    const synced = await flushQueue(accessToken)
    if (synced > 0) {
      // Disparar evento global para que componentes refresquen
      window.dispatchEvent(new CustomEvent('offline-sync-complete', { detail: { synced } }))
    }
  }, [accessToken])

  useEffect(() => {
    window.addEventListener('online', sync)
    return () => window.removeEventListener('online', sync)
  }, [sync])

  return { sync }
}
```

### 6.3 Dashboard Operario

**Archivo a crear:** `VillaLuzFront/src/pages/dashboard/operario/OperarioDashboard.tsx`

Flujo de 3 toques para cada acción:
```tsx
// Acciones disponibles:
// 1. [+ Pesaje]   → SearchAnimal → InputPeso (input numérico grande) → Guardar
// 2. [+ Traslado] → SearchAnimal → SelectPotrero → Guardar
// 3. [+ Parto]    → SearchMadre → FechaParto → DatosNeonato → Guardar

// Reglas de UI obligatorias:
// - Botones: min h-14 (56px), texto text-lg
// - Sin tablas, solo cards
// - Input numérico: inputmode="decimal" para teclado numérico en móvil
// - Soporte modo oscuro: dark: clases Tailwind
// - Al hacer POST sin conexión → enqueueOp() + toast "Guardado offline"
```

### Verificación F6
- Abrir la app en móvil (o DevTools → móvil)
- Activar modo offline en DevTools → Network → Offline
- Registrar un pesaje → debe mostrar "Guardado offline"
- Volver online → debe sincronizar y mostrar "1 registro sincronizado"

---

## FASE 7 — Dashboard Real-Time con SSE

### 7.1 Endpoint SSE en backend

**Archivo:** `BackFinca/app/namespaces/analytics_namespace.py`

Agregar nuevo endpoint (sin cambiar el existente `/dashboard/complete`):

```python
import json, time
from flask import Response, stream_with_context
from flask_jwt_extended import jwt_required, get_jwt
from sqlalchemy import func

@analytics_ns.route('/live')
class LiveFeedResource(Resource):
    @jwt_required()
    def get(self):
        """Stream SSE con KPIs en tiempo real de la finca actual."""
        finca_id = get_jwt().get('finca_id')

        def generate():
            while True:
                try:
                    stats = _get_quick_stats(finca_id)
                    yield f"data: {json.dumps(stats)}\n\n"
                except Exception as e:
                    yield f"data: {json.dumps({'error': str(e)})}\n\n"
                time.sleep(30)  # Actualizar cada 30 segundos

        return Response(
            stream_with_context(generate()),
            mimetype='text/event-stream',
            headers={
                'Cache-Control':    'no-cache',
                'X-Accel-Buffering': 'no',  # Deshabilitar buffering de Nginx
                'Connection':       'keep-alive',
            }
        )


def _get_quick_stats(finca_id: int) -> dict:
    """4 queries livianas para los KPIs del dashboard."""
    from app.models.animals import Animals, AnimalStatus
    from app.models.alerts  import Alerts
    from app.models.vaccinations import Vaccinations
    from app.models.fields  import Fields
    from datetime import date, timedelta

    animales_vivos = Animals.query.filter_by(finca_id=finca_id, status=AnimalStatus.Vivo).count()

    alertas_urgentes = Alerts.query.filter_by(finca_id=finca_id, status='Pendiente').count()

    proxima_semana = date.today() + timedelta(days=7)
    vacunas_proximas = Vaccinations.query.filter(
        Vaccinations.finca_id == finca_id,
        Vaccinations.next_vaccination_date <= proxima_semana,
        Vaccinations.next_vaccination_date >= date.today(),
    ).count()

    # Potreros con capacidad excedida (animal_count > capacity) — query simple
    potreros_llenos = Fields.query.filter_by(finca_id=finca_id, state='Ocupado').count()

    return {
        'animales_vivos':   animales_vivos,
        'alertas_urgentes': alertas_urgentes,
        'vacunas_proximas': vacunas_proximas,
        'potreros_llenos':  potreros_llenos,
        'timestamp':        date.today().isoformat(),
    }
```

**Agregar `/api/v1/analytics/live` al whitelist parcial** (requiere JWT, no es público,
pero sí necesita estar fuera del rate limiter agresivo si existe).

### 7.2 Componente SSE en frontend

**Archivo a crear:** `VillaLuzFront/src/widgets/dashboard/LiveStats.tsx`

```tsx
import { useState, useEffect, useRef } from 'react'

interface LiveKPIs {
  animales_vivos:   number
  alertas_urgentes: number
  vacunas_proximas: number
  potreros_llenos:  number
  timestamp:        string
}

export function LiveStats() {
  const [stats, setStats] = useState<LiveKPIs | null>(null)
  const [connected, setConnected] = useState(false)
  const esRef = useRef<EventSource | null>(null)

  useEffect(() => {
    const es = new EventSource('/api/v1/analytics/live', { withCredentials: true })
    esRef.current = es

    es.onopen    = () => setConnected(true)
    es.onerror   = () => setConnected(false)
    es.onmessage = (e) => {
      try { setStats(JSON.parse(e.data)) } catch { /* ignorar */ }
    }

    return () => { es.close(); setConnected(false) }
  }, [])

  if (!stats) return <div className="animate-pulse h-24 bg-gray-100 rounded-lg" />

  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
      <KPICard label="Animales vivos"    value={stats.animales_vivos}   color="green" />
      <KPICard label="Alertas urgentes"  value={stats.alertas_urgentes} color="red"   />
      <KPICard label="Vacunas (7 días)"  value={stats.vacunas_proximas} color="yellow"/>
      <KPICard label="Potreros ocupados" value={stats.potreros_llenos}  color="blue"  />
      <div className="col-span-2 md:col-span-4 text-xs text-gray-400 text-right">
        {connected ? '● En vivo' : '○ Desconectado'} · {stats.timestamp}
      </div>
    </div>
  )
}

function KPICard({ label, value, color }: { label: string; value: number; color: string }) {
  const colors = {
    green:  'bg-green-50  border-green-200  text-green-700',
    red:    'bg-red-50    border-red-200    text-red-700',
    yellow: 'bg-yellow-50 border-yellow-200 text-yellow-700',
    blue:   'bg-blue-50   border-blue-200   text-blue-700',
  }
  return (
    <div className={`border rounded-xl p-4 ${colors[color as keyof typeof colors]}`}>
      <div className="text-3xl font-bold">{value}</div>
      <div className="text-sm mt-1">{label}</div>
    </div>
  )
}
```

**Usar en AdminDashboard y en OperarioDashboard:**
```tsx
import { LiveStats } from '@/widgets/dashboard/LiveStats'
// En el JSX:
<LiveStats />
```

### Verificación F7
```bash
# En terminal:
curl -H "Authorization: Bearer <token>" \
     -H "Accept: text/event-stream" \
     http://localhost:8081/api/v1/analytics/live
# Debe emitir: data: {"animales_vivos": N, "alertas_urgentes": N, ...}
# cada 30 segundos
```

---

## Mejoras Adicionales (Post-Sprint 1)

### Exportación ICA/SENA
```
GET /api/v1/exports/finca/historial-sanitario
→ Excel/PDF con: animales, vacunas, tratamientos, diagnósticos del último año
→ Formato compatible con formularios ICA Colombia
```

Pendiente de implementar. El namespace `/exports` ya existe — agregar ruta con filtro de finca.

### Invitación de usuarios a finca
```
POST /api/v1/fincas/invite
→ Email con link: /register/invite?token=<jwt_temporal>
→ El token incluye finca_id predefinido
→ El usuario elige contraseña; el admin/propietario asigna el rol
```

### Soporte para un usuario en múltiples fincas (fase futura)
Requiere tabla pivote `user_fincas(user_id, finca_id, role)`.
**No implementar ahora** — requeriría un selector de finca post-login y
cambio completo en la estructura del JWT. Diseñar para ello pero no construir.

---

## Guía de Verificación End-to-End

Una vez completas las 7 fases, verificar este flujo completo:

```
1. Ir a /register → crear "Finca La Esperanza" tipo "Tradicional"
2. Login con el Propietario creado → acceso total al dashboard
3. Crear un Operario desde /users → role=Operario
4. Login con el Operario → ver solo dashboard operario
5. Operario: registrar pesaje → verificar en BD con finca_id correcto
6. Operario: intentar crear animal → recibir 403
7. Login con Admin de Villa Luz (finca_id=1) → NO debe ver animales de La Esperanza
8. Activar offline en DevTools → registrar pesaje → debe ir a la cola
9. Volver online → sincronizar → verificar en BD
10. Dashboard ejecutivo → los 4 KPIs se actualizan solos cada 30s
```

---

## Archivos Clave de Referencia

| Propósito | Ruta |
|---|---|
| Modelo base de todos los modelos | `BackFinca/app/models/base_model.py` |
| Middleware de seguridad (RBAC + JWT) | `BackFinca/app/utils/security_middleware.py` |
| Login y generación de JWT | `BackFinca/app/namespaces/auth_namespace.py` (línea 224) |
| Modelo usuario | `BackFinca/app/models/user.py` |
| Modelo animales | `BackFinca/app/models/animals.py` |
| Rutas del frontend | `VillaLuzFront/src/app/routes/AppRoutes.tsx` |
| Protección de rutas | `VillaLuzFront/src/app/routes/ProtectedRoute.tsx` |
| Redirect por rol | `VillaLuzFront/src/pages/dashboard/RoleDashboardRedirect.tsx` |
| Seed de datos dev | `BackFinca/seed_data.py` |
| Config BD y Redis | `BackFinca/config.py` |

---

## Convenciones del Proyecto

- **Español** para todos los mensajes de error, logs y UI
- **Sin comentarios en código** salvo invariantes no obvias
- **Enums** siempre en español (Hembra/Macho, Vivo/Vendido/Muerto, etc.)
- **Respuestas API** siempre via `APIResponse.success()` / `APIResponse.error()`
- **Serialización** siempre via `model.to_namespace_dict()`, nunca acceso directo a columnas
- **Peso de animales** en entero (kg), no float
- **Timestamps** en UTC, serializar como ISO 8601
- **Paginación** via `get_namespace_query(page=N, per_page=M)` — no reinventar
