# Guía de Integración: Sistema MCP Resiliente

## 🎯 Resumen

Esta guía explica cómo integrar el sistema de **Alta Disponibilidad MCP** en componentes de VillaLuz para que funcionen incluso cuando los servicios MCP de DevBrain están caídos.

---

## 📦 Componentes Disponibles

### 1. **Hook `useMCPResilient`**
Hook React para ejecutar herramientas MCP con fallback automático.

**Ubicación**: `src/shared/hooks/useMCPResilient.ts`

### 2. **Hook `useMCPHealth`**
Hook para monitorear el estado de todos los MCPs configurados.

**Ubicación**: `src/shared/hooks/useMCPResilient.ts` (exportado junto con `useMCPResilient`)

### 3. **Widget `MCPStatusWidget`**
Componente de ejemplo que muestra el estado del ecosistema MCP.

**Ubicación**: `src/widgets/dashboard/MCPStatusWidget.tsx`

### 4. **Cliente `mcpResilientClient`**
Cliente de bajo nivel para casos de uso avanzados.

**Ubicación**: `src/shared/api/mcpResilientClient.ts`

---

## 🚀 Uso Básico

### Ejemplo 1: Obtener Datos con Fallback

```tsx
import { useMCPResilient } from '@/shared/hooks/useMCPResilient';
import { useEffect } from 'react';

const MyComponent = () => {
  const { 
    data, 
    isLoading, 
    error, 
    source, 
    execute 
  } = useMCPResilient<HealthData>({
    mcpName: 'devbrain-universal',
    toolName: 'dashboard_status',
    fallbackFn: async () => {
      // Tu fallback: llamar API directamente
      const res = await fetch('/api/v1/health');
      return await res.json();
    },
    autoExecute: true // Ejecutar al montar
  });

  if (isLoading) return <div>Cargando...</div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div>
      <p>Fuente: {source === 'mcp' ? 'MCP' : 'API Directa'}</p>
      <p>Status: {data?.status}</p>
    </div>
  );
};
```

### Ejemplo 2: Monitorear Estado de MCPs

```tsx
import { useMCPHealth } from '@/shared/hooks/useMCPResilient';

const SystemStatus = () => {
  const { allStatus, anyAvailable, refresh } = useMCPHealth();

  return (
    <div>
      <h3>Estado del Sistema</h3>
      {Object.entries(allStatus).map(([name, status]) => (
        <div key={name}>
          {name}: {status.available ? '✅' : '❌'}
          {status.fallbackActive && ' (fallback)'}
        </div>
      ))}
      <button onClick={refresh}>Refrescar</button>
    </div>
  );
};
```

### Ejemplo 3: Ejecución Manual con Parámetros

```tsx
import { useMCPResilient } from '@/shared/hooks/useMCPResilient';

const SearchComponent = () => {
  const [query, setQuery] = useState('');
  
  const { data, isLoading, execute } = useMCPResilient<SearchResults, { q: string }>({
    mcpName: 'devbrain-universal',
    toolName: 'search_semantic',
    fallbackFn: async (params) => {
      // Fallback: búsqueda simple en base de datos
      const res = await fetch(`/api/search?q=${params?.q}`);
      return await res.json();
    }
  });

  const handleSearch = () => {
    execute({ q: query });
  };

  return (
    <div>
      <input value={query} onChange={e => setQuery(e.target.value)} />
      <button onClick={handleSearch} disabled={isLoading}>
        Buscar
      </button>
      {data && <Results data={data} />}
    </div>
  );
};
```

---

## 🔧 API del Hook `useMCPResilient`

### Opciones

| Opción | Tipo | Descripción | Default |
|--------|------|-------------|---------|
| `mcpName` | `string` | Nombre del servidor MCP | - |
| `toolName` | `string` | Nombre de la herramienta | - |
| `fallbackFn` | `Function` | Función fallback | - |
| `initialParams` | `object` | Parámetros iniciales | `undefined` |
| `autoExecute` | `boolean` | Ejecutar al montar | `false` |
| `timeout` | `number` | Timeout en ms | `5000` |

### Retorno

| Propiedad | Tipo | Descripción |
|-----------|------|-------------|
| `data` | `T \| null` | Datos obtenidos |
| `isLoading` | `boolean` | Si está cargando |
| `error` | `string \| null` | Error si falló todo |
| `source` | `'mcp' \| 'fallback' \| null` | Fuente de los datos |
| `isAvailable` | `boolean` | Si el MCP está disponible |
| `isFallback` | `boolean` | Si está usando fallback |
| `status` | `object` | Estado completo del MCP |
| `execute` | `Function` | Ejecutar con parámetros |
| `retry` | `Function` | Reintentar última llamada |
| `attemptRecovery` | `Function` | Intentar recuperar MCP |
| `lastDuration` | `number \| null` | Tiempo de ejecución (ms) |

---

## 🎨 Integración en Dashboard

### Agregar Widget de Estado MCP

```tsx
// src/pages/dashboard/admin/AdminDashboard.tsx
import { MCPStatusWidget } from '@/widgets/dashboard/MCPStatusWidget';

const AdminDashboard = () => {
  return (
    <div className="dashboard-grid">
      {/* Otros widgets... */}
      <MCPStatusWidget />
    </div>
  );
};
```

### Agregar Indicador Compacto en Header

```tsx
// src/widgets/dashboard/Header.tsx
import { MCPStatusIndicator } from '@/widgets/dashboard/MCPStatusWidget';

const Header = () => {
  return (
    <header className="flex items-center justify-between">
      <Logo />
      <div className="flex items-center gap-4">
        <MCPStatusIndicator />
        <UserMenu />
      </div>
    </header>
  );
};
```

---

## 🔍 Patrones de Fallback Comunes

### Pattern 1: MCP → API REST
```typescript
fallbackFn: async () => {
  const res = await fetch('/api/v1/endpoint');
  if (!res.ok) throw new Error('API Error');
  return await res.json();
}
```

### Pattern 2: MCP → LocalStorage
```typescript
fallbackFn: async () => {
  const cached = localStorage.getItem('cache-key');
  if (cached) return JSON.parse(cached);
  throw new Error('No cache available');
}
```

### Pattern 3: MCP → IndexedDB
```typescript
fallbackFn: async () => {
  const db = await openDB('my-db', 1);
  return await db.get('store', 'key');
}
```

### Pattern 4: MCP → Shell/Comandos
```typescript
fallbackFn: async () => {
  // Para operaciones del sistema
  const result = await runCommand('systemctl status service');
  return parseStatus(result);
}
```

---

## ⚙️ Configuración del Monitor (Backend)

Para que el sistema de alta disponibilidad funcione completamente, ejecutar el monitor Python:

```bash
# En terminal separada
python scripts/mcp_health_monitor.py

# O con configuración personalizada
python scripts/mcp_health_monitor.py --config ~/.windsurf/mcp_config.json --interval 60
```

### Auto-inicio en Windows

1. Abrir Task Scheduler (`taskschd.msc`)
2. Crear tarea básica:
   - **Nombre**: `MCP Monitor`
   - **Trigger**: At startup
   - **Action**: Start a program
   - **Program**: `pythonw.exe`
   - **Arguments**: `C:\Users\Miguel\Documents\Aplicaciones\4VillaLuz\scripts\mcp_health_monitor.py`

---

## 📊 Debugging

### Ver Logs del Monitor
```bash
# Windows
type logs\mcp_monitor.log

# Últimas líneas
type logs\mcp_monitor.log | findstr /C:"2024-01"
```

### Ver Estado en Tiempo Real
```typescript
const { allStatus } = useMCPHealth();
console.log('MCP Status:', allStatus);
```

### Forzar Reintento
```typescript
const { retry, attemptRecovery } = useMCPResilient({...});

// Resetear estado y reintentar
retry();

// O intentar recuperar MCP del cooldown
await attemptRecovery();
```

---

## 🚨 Troubleshooting

### "MCP no disponible"
- Verificar que el monitor Python está corriendo
- Revisar logs en `logs/mcp_monitor.log`

### "Fallback no funciona"
- Verificar que `fallbackFn` no lanza errores
- Agregar try/catch en fallback

### "Datos desactualizados"
- Usar `refresh()` de `useMCPHealth` para forzar actualización
- O usar `retry()` en `useMCPResilient`

---

## 📚 Referencias

- [MCP Health Monitor](MCP_HA_STRATEGY.md) - Arquitectura completa
- [README Monitor](../scripts/README_MCP_MONITOR.md) - Guía del monitor Python
- [Model Context Protocol](https://modelcontextprotocol.io/) - Especificación oficial

---

## ✅ Checklist de Integración

- [ ] Hook `useMCPResilient` funciona en componente de prueba
- [ ] Fallback retorna datos correctos
- [ ] Widget `MCPStatusWidget` muestra estado correcto
- [ ] Monitor Python está corriendo
- [ ] Logs se generan correctamente
- [ ] UI responde cuando MCP falla (modo fallback visible)
- [ ] Recuperación automática funciona cuando MCP vuelve

---

**Estado**: Documentación completa
**Versión**: 1.0.0
**Última actualización**: 2026-04-27
