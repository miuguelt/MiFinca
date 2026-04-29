# Guía del Dashboard de Analytics

## Resumen

Dashboard completo de analytics con visualizaciones interactivas usando Recharts.
Incluye tendencias, comparativas, distribuciones y exportación a Excel.

---

## Componentes Implementados

### Gráficos

#### 1. TrendChart - Gráfico de Líneas

**Archivo**: `src/features/analytics/components/charts/TrendChart.tsx`

Muestra tendencias a lo largo del tiempo.

**Uso**:
```tsx
import { TrendChart } from '@/features/analytics';

<TrendChart
  data={[
    { month: 'Ene', births: 10, deaths: 2 },
    { month: 'Feb', births: 15, deaths: 1 },
  ]}
  xKey="month"
  yKey={['births', 'deaths']}
  title="Nacimientos vs Muertes"
  colors={['#2563eb', '#dc2626']}
  height={300}
/>
```

**Props**:
- `data`: Array de datos
- `xKey`: Clave para eje X
- `yKey`: Clave(s) para eje Y
- `title`: Título del gráfico
- `colors`: Array de colores
- `valueFormatter`: Función para formatear valores

#### 2. ComparisonChart - Gráfico de Barras

**Archivo**: `src/features/analytics/components/charts/ComparisonChart.tsx`

Compara datos entre categorías o períodos.

**Uso**:
```tsx
import { ComparisonChart } from '@/features/analytics';

<ComparisonChart
  data={[
    { category: 'Vacas', actual: 50, previous: 45 },
    { category: 'Toros', actual: 10, previous: 12 },
  ]}
  xKey="category"
  bars={[
    { key: 'actual', name: 'Este año', color: '#2563eb' },
    { key: 'previous', name: 'Año pasado', color: '#94a3b8' },
  ]}
  title="Comparación Anual"
  horizontal={false}
/>
```

#### 3. DistributionChart - Gráfico Circular

**Archivo**: `src/features/analytics/components/charts/DistributionChart.tsx`

Muestra distribución porcentual.

**Uso**:
```tsx
import { DistributionChart } from '@/features/analytics';

<DistributionChart
  data={[
    { sex: 'Machos', count: 60 },
    { sex: 'Hembras', count: 40 },
  ]}
  nameKey="sex"
  valueKey="count"
  title="Distribución por Sexo"
  variant="donut" // o 'pie'
/>
```

---

## Hook useAnalytics

**Archivo**: `src/features/analytics/hooks/useAnalytics.ts`

Gestiona el estado y operaciones de analytics.

**Uso**:
```tsx
import { useAnalytics } from '@/features/analytics';

function MiComponente() {
  const {
    stats,           // Estadísticas del dashboard
    kpis,           // KPIs
    trends,         // Datos de tendencias
    isLoading,      // Si está cargando
    isLiveConnected, // Conexión SSE activa
    filters,        // Filtros actuales
    setFilters,     // Actualizar filtros
    refresh,        // Refrescar datos
    exportToExcel,  // Exportar a Excel
  } = useAnalytics();
}
```

**Filtros disponibles**:
```typescript
interface AnalyticsFilters {
  date_from?: string;    // YYYY-MM-DD
  date_to?: string;      // YYYY-MM-DD
  period?: 'day' | 'week' | 'month' | 'year';
  category?: string;
  finca_id?: number;
}
```

---

## Dashboard Page

**Archivo**: `src/pages/analytics/AnalyticsDashboardPage.tsx`

Página completa con 4 tabs:

### 1. Resumen (Overview)
- Tarjetas KPI: Total animales, vacunaciones, tratamientos, tareas
- Comparación de actividad entre períodos
- Gráfico de tendencias

### 2. Tendencias
- Gráfico de movimientos (nacimientos, muertes, ventas, compras)
- Gráfico de actividad de salud (vacunaciones, tratamientos)

### 3. Distribución
- Gráfico de distribución por sexo
- Gráfico de distribución por estado

### 4. KPIs
- Valor del inventario
- Tasa de reproducción
- Tasa de mortalidad
- Cobertura de vacunación
- Peso promedio
- Conversión alimenticia

---

## Integración con Backend

### Endpoints Requeridos

```
GET  /api/v1/analytics/dashboard    → DashboardStats
GET  /api/v1/analytics/kpis         → KPIs
GET  /api/v1/analytics/trends       → TrendData[]
GET  /api/v1/analytics/comparison   → ComparisonData
GET  /api/v1/analytics/export       → Excel blob
GET  /api/v1/analytics/live         → SSE stream
```

### Datos de Respuesta

```typescript
// DashboardStats
{
  total_animals: 150,
  animals_by_sex: [{ sex: 'Macho', count: 80 }, { sex: 'Hembra', count: 70 }],
  animals_by_status: [{ status: 'Activo', count: 145 }],
  recent_vaccinations: 25,
  recent_treatments: 8,
  upcoming_tasks: 12,
  growth_rate: 5.2,
  monthly_births: [{ month: '2024-01', count: 10 }],
  monthly_deaths: [{ month: '2024-01', count: 2 }],
}

// KPIs
{
  inventory_value: 45000000,
  reproduction_rate: 0.85,
  mortality_rate: 0.02,
  vaccination_coverage: 0.92,
  average_weight: 420.5,
  feed_conversion: 6.8,
}
```

---

## Exportación a Excel

El dashboard permite exportar datos a Excel:

```typescript
// En el componente
const { exportToExcel } = useAnalytics();

// Exportar reporte
await exportToExcel('dashboard'); // o 'animals', 'health', etc.
```

El archivo se descarga automáticamente con nombre:
`reporte_{tipo}_{fecha}.xlsx`

---

## Live Data (SSE)

El dashboard se conecta a Server-Sent Events para actualizaciones en tiempo real:

```typescript
// El hook useAnalytics maneja esto automáticamente
const { isLiveConnected } = useAnalytics();

// Muestra indicador de "En vivo" cuando está conectado
```

---

## Personalización

### Colores

Los gráficos usan una paleta por defecto que puede personalizarse:

```typescript
const customColors = ['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7'];

<TrendChart
  data={data}
  xKey="month"
  yKey="value"
  colors={customColors}
/>
```

### Altura

Ajustar altura de los gráficos:

```tsx
<TrendChart height={400} />  // Default: 300
```

### Formato de Valores

Personalizar cómo se muestran los valores:

```tsx
<TrendChart
  valueFormatter={(value) => `$${value.toLocaleString()}`}
/>
```

---

## Dependencias

Instalar Recharts:

```bash
npm install recharts
```

O si usas yarn:

```bash
yarn add recharts
```

---

## Mejores Prácticas

1. **Memoizar datos**: Si los datos no cambian frecuentemente, usa `useMemo`
2. **Lazy loading**: Carga los gráficos solo cuando son visibles
3. **Virtualización**: Para listas grandes de datos, usa VirtualList
4. **Debouncing**: Para filtros de fecha, aplica debounce antes de hacer fetch

---

## Testing

```tsx
// Test básico del componente
import { render } from '@testing-library/react';
import { TrendChart } from '@/features/analytics';

test('renders trend chart', () => {
  const data = [
    { month: 'Ene', value: 10 },
    { month: 'Feb', value: 20 },
  ];

  const { container } = render(
    <TrendChart data={data} xKey="month" yKey="value" />
  );

  expect(container.querySelector('svg')).toBeInTheDocument();
});
```

---

## Recursos

- [Recharts Documentation](https://recharts.org/en-US)
- [Recharts Examples](https://recharts.org/en-US/examples)
- [D3.js Color Schemes](https://github.com/d3/d3-scale-chromatic)

---

## Troubleshooting

### Gráfico no renderiza

1. Verificar que `data` no esté vacío
2. Verificar que `xKey` y `yKey` existan en los datos
3. Asegurar que el contenedor tenga altura definida

### Tooltip no aparece

- El tooltip aparece al hacer hover sobre puntos/barras
- Verificar que el mouse event esté habilitado

### Performance lento

- Reducir número de puntos de datos
- Usar `ResponsiveContainer` con `debounce`
- Considerar virtualización para datasets grandes (>1000 puntos)
