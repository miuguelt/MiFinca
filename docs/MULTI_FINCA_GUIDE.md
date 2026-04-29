# Guía de Multi-Finca (Selector de Finca)

## Resumen

Esta funcionalidad permite que un usuario pertenezca a múltiples fincas con diferentes roles en cada una. Incluye:

- **Backend**: Modelo UserFinca, endpoints REST, JWT actualizado
- **Frontend**: Componente FincaSelector, hook useFincaSwitcher, tipos actualizados

---

## Backend (Python/Flask)

### Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| `app/models/user_finca.py` | Modelo N:M entre User y Finca |
| `app/namespaces/multi_finca_namespace.py` | Endpoints REST |
| `docs/migrations/002_add_user_finca.py` | Migración de BD |

### Endpoints

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/multi-finca/my-fincas` | Listar fincas del usuario |
| `GET` | `/api/v1/multi-finca/current` | Obtener finca activa |
| `POST` | `/api/v1/multi-finca/switch` | Cambiar finca activa |
| `GET` | `/api/v1/multi-finca/check-access/{id}` | Verificar acceso |
| `POST` | `/api/v1/multi-finca/invite-user` | Invitar usuario a finca |

### Ejemplo de Uso (Backend)

```python
from app.models.user_finca import UserFinca

# Asignar usuario a finca
UserFinca.assign(user_id=1, finca_id=2, role='Capataz')

# Obtener fincas del usuario
fincas = UserFinca.get_user_fincas(user_id=1)

# Cambiar finca activa
UserFinca.set_active_finca(user_id=1, finca_id=2)

# Verificar acceso
tiene_acceso = UserFinca.has_access(user_id=1, finca_id=2)
```

---

## Frontend (React/TypeScript)

### Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| `src/features/multi-finca/api/multiFinca.service.ts` | Servicio API |
| `src/features/multi-finca/hooks/useFincaSwitcher.ts` | Hook para cambio |
| `src/features/multi-finca/components/FincaSelector.tsx` | Componente UI |
| `src/features/multi-finca/index.ts` | Exports |

### Uso del Componente

```tsx
import { FincaSelector } from '@/features/multi-finca';

// En tu componente
function Header() {
  return (
    <header>
      <FincaSelector />
    </header>
  );
}
```

### Uso del Hook

```tsx
import { useFincaSwitcher } from '@/features/multi-finca';

function MiComponente() {
  const {
    fincas,
    currentFinca,
    isMultiFinca,
    isLoading,
    switchFinca,
    refreshFincas,
  } = useFincaSwitcher();

  // Mostrar finca actual
  return (
    <div>
      <p>Finca actual: {currentFinca?.finca_name}</p>
      <p>Rol: {currentFinca?.role}</p>

      {/* Cambiar de finca programáticamente */}
      <button onClick={() => switchFinca(2)}>
        Cambiar a Finca 2
      </button>
    </div>
  );
}
```

### Actualización de Tipos

La interfaz `User` ahora incluye:

```typescript
interface User {
  // ... campos existentes
  finca_id?: number;
  finca_name?: string;
  finca_type?: 'Educativa' | 'Tradicional';
  fincas?: UserFinca[];
  is_multi_finca?: boolean;
}

interface UserFinca {
  id: number;
  finca_id: number;
  finca_name: string;
  finca_type: 'Educativa' | 'Tradicional';
  role: string;
  is_active: boolean;
  is_primary: boolean;
}
```

---

## Instalación y Configuración

### 1. Ejecutar Migración de BD

```bash
cd BackFinca
python docs/migrations/002_add_user_finca.py
```

### 2. Registrar Usuario en Múltiples Fincas

```python
from app.models.user_finca import UserFinca

# Asignar usuario a segunda finca
UserFinca.assign(
    user_id=1,
    finca_id=3,
    role='Instructor',
    is_active=True,
    is_primary=False  # No es la principal
)
```

### 3. Verificar Funcionamiento

1. Login con usuario multi-finca
2. Verificar que aparece el selector de finca en la UI
3. Cambiar entre fincas y verificar que los datos cambian
4. Verificar que el token JWT se actualiza correctamente

---

## Flujo de Cambio de Finca

```
1. Usuario hace clic en FincaSelector
2. Selecciona otra finca del dropdown
3. Frontend llama POST /multi-finca/switch
4. Backend:
   - Verifica acceso del usuario
   - Actualiza finca principal (is_primary)
   - Genera nuevos tokens JWT con finca_id actualizado
5. Frontend recibe nuevos tokens
6. Actualiza localStorage/sessionStorage
7. Recarga la página para aplicar nuevo contexto
```

---

## Caché por Finca

El sistema de IndexedDB offline automáticamente separa la caché por finca usando el finca_id como prefijo en las keys.

```typescript
// La caché de animales se almacena como:
// `animals:${finca_id}`

// La caché de potreros:
// `fields:${finca_id}`
```

---

## Testing

### Tests Unitarios (Backend)

```bash
cd BackFinca
python -m pytest tests/test_multi_finca.py -v
```

### Tests E2E (Frontend)

```bash
cd VillaLuzFront
npm test -- FincaSelector.test.tsx
```

---

## Notas Importantes

1. **Rol por Finca**: Cada finca puede tener un rol diferente para el mismo usuario
2. **Finca Principal**: Solo una finca puede ser `is_primary=true` por usuario
3. **JWT**: Al cambiar de finca se generan nuevos tokens con el finca_id actualizado
4. **Caché**: La caché offline se separa automáticamente por finca
5. **Permisos**: Los permisos RBAC se evalúan según el rol en la finca actual

---

## Troubleshooting

### Problema: No aparece el selector de finca
- Verificar que el usuario tenga más de una finca (`is_multi_finca=true`)
- Revisar que la migración se haya ejecutado correctamente

### Problema: Error al cambiar de finca
- Verificar que el usuario tenga acceso activo a la finca destino
- Revisar logs del backend para errores de JWT

### Problema: Datos de finca incorrectos
- Limpiar caché de sessionStorage/localStorage
- Refrescar datos del usuario (`refreshFincas()`)

---

## Contacto

Para soporte o reportar issues:
- Documentación API: `/api/v1/docs/`
- Health Check: `/api/v1/health`
