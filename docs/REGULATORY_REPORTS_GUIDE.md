# Guía de Reportes Regulatorios (ICA/SENA)

## Resumen

Sistema para generar reportes regulatorios requeridos por:
- **ICA** (Instituto Colombiano Agropecuario)
- **SENA** (Servicio Nacional de Aprendizaje)

Los reportes son necesarios para:
- Certificación sanitaria
- Trazabilidad de ganado
- Control de vacunaciones (Brucelosis, Tuberculosis)
- Inventarios para seguros agropecuarios

---

## Backend (Flask)

### Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| `app/namespaces/regulatory_reports_namespace.py` | 4 endpoints REST |
| `app/api.py` | Namespace registrado en API |

### Endpoints

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/regulatory-reports/inventory` | Inventario de ganado |
| `GET` | `/api/v1/regulatory-reports/movements` | Movimientos (nacimientos, muertes, ventas) |
| `GET` | `/api/v1/regulatory-reports/health` | Sanidad (vacunaciones, tratamientos) |
| `GET` | `/api/v1/regulatory-reports/formats` | Info de formatos disponibles |

### Parámetros de Consulta

#### Reporte de Inventario
```
GET /api/v1/regulatory-reports/inventory?format=csv&date_from=2024-01-01&date_to=2024-12-31

Parámetros:
- format: json (default) | csv
- date_from: Fecha inicio (YYYY-MM-DD)
- date_to: Fecha fin (YYYY-MM-DD)
```

**Campos del Reporte:**
```csv
id_animal,numero_arete,especie,raza,sexo,fecha_nacimiento,edad_meses,peso_kg,ubicacion,estado,fecha_ingreso,observaciones
```

#### Reporte de Movimientos
```
GET /api/v1/regulatory-reports/movements?format=csv&type=all&date_from=2024-01-01

Parámetros:
- format: json (default) | csv
- type: all (default) | births | deaths | sales
- date_from: Fecha inicio
- date_to: Fecha fin
```

**Tipos de Movimiento:**
- `births`: Nacimientos
- `deaths`: Muertes
- `sales`: Ventas
- `all`: Todos

#### Reporte de Sanidad
```
GET /api/v1/regulatory-reports/health?format=csv&type=vaccinations&date_from=2024-01-01

Parámetros:
- format: json (default) | csv
- type: all (default) | vaccinations | treatments | controls
- date_from: Fecha inicio
- date_to: Fecha fin
```

**Tipos de Registro:**
- `vaccinations`: Vacunaciones (especialmente Brucelosis y Tuberculosis)
- `treatments`: Tratamientos veterinarios
- `controls`: Controles sanitarios
- `all`: Todos

---

## Frontend (React/TypeScript)

### Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| `src/features/regulatory-reports/api/regulatoryReports.service.ts` | Servicio API |
| `src/features/regulatory-reports/hooks/useRegulatoryReports.ts` | Hook para generar/descargar |
| `src/features/regulatory-reports/components/ReportExporter.tsx` | Componente UI |
| `src/features/regulatory-reports/index.ts` | Exports |
| `src/pages/regulatory-reports/RegulatoryReportsPage.tsx` | Página completa |

### Uso del Componente

```tsx
import { ReportExporter } from '@/features/regulatory-reports';

// En tu componente
function MiPagina() {
  return (
    <div>
      <ReportExporter />
    </div>
  );
}
```

### Uso del Hook

```tsx
import { useRegulatoryReports } from '@/features/regulatory-reports';

function MiComponente() {
  const { downloadReport, generateReport, isLoading } = useRegulatoryReports();

  // Descargar directamente como CSV
  const handleDownload = async () => {
    await downloadReport('inventory', {
      dateFrom: '2024-01-01',
      dateTo: '2024-12-31',
      format: 'csv'
    }, 'mi_reporte.csv');
  };

  // Generar y obtener datos JSON
  const handleGenerate = async () => {
    const data = await generateReport('health', {
      dateFrom: '2024-01-01',
      type: 'vaccinations'
    });
    console.log(data);
  };
}
```

---

## Acceso y Permisos

### Restricciones
- **Solo fincas tradicionales**: Los reportes solo aplican a fincas de tipo "Tradicional"
- **Roles permitidos**: Propietario, Capataz
- **Restricción educativa**: Fincas educativas (SENA/Universidad) no requieren estos reportes

### Verificación en Backend
```python
finca_type = get_current_finca_type()
if finca_type == 'Educativa':
    return APIResponse.error(
        'Los reportes regulatorios solo aplican a fincas tradicionales',
        status_code=403
    )
```

### Verificación en Frontend
```tsx
const { user, role } = useAuth();
const isTradicional = user?.finca_type === 'Tradicional';
const canAccess = role === 'Propietario' || role === 'Capataz';
```

---

## Formatos de Reporte

### Formato CSV (Recomendado para ICA)
Los reportes en CSV son compatibles con:
- Microsoft Excel
- LibreOffice Calc
- Google Sheets
- Sistemas de ICA (carga masiva)

### Ejemplo de Uso con Excel
1. Descargar archivo CSV
2. Abrir en Excel
3. Usar "Datos" → "Texto en columnas" si es necesario
4. Seleccionar codificación UTF-8

---

## Testing

### Tests Unitarios (Backend)
```bash
cd BackFinca
python -m pytest tests/test_regulatory_reports.py -v
```

### Tests E2E (Frontend)
```bash
cd VillaLuzFront
npm test -- ReportExporter.test.tsx
```

### Probar Endpoints Manualmente

```bash
# Inventario en CSV
curl -X GET "http://localhost:5000/api/v1/regulatory-reports/inventory?format=csv" \
  -H "Authorization: Bearer TU_TOKEN" \
  --output inventario.csv

# Movimientos (nacimientos)
curl -X GET "http://localhost:5000/api/v1/regulatory-reports/movements?type=births&format=json" \
  -H "Authorization: Bearer TU_TOKEN"

# Vacunaciones
curl -X GET "http://localhost:5000/api/v1/regulatory-reports/health?type=vaccinations&format=csv&date_from=2024-01-01" \
  -H "Authorization: Bearer TU_TOKEN" \
  --output vacunaciones.csv
```

---

## Integración con Sidebar/Dashboard

### Agregar en el Menú de Navegación
Para Propietarios y Capataces de fincas tradicionales:

```tsx
// En tu configuración de navegación
{
  label: 'Reportes ICA/SENA',
  path: '/regulatory-reports',
  icon: FileText,
  roles: ['Propietario', 'Capataz'],
  condition: (user) => user?.finca_type === 'Tradicional'
}
```

---

## Notas Importantes

### Frecuencia de Reportes
- **Inventario**: Mensual o trimestral (según requerimiento de ICA)
- **Movimientos**: Mensual
- **Sanidad**: Según plan sanitario (cada vacunación)

### Vacunaciones Obligatorias (Colombia)
1. **Brucelosis bovina**: Anual
2. **Tuberculosis bovina**: Según zona (anual o semestral)

### Campos Requeridos por ICA
- Número de arete (identificación oficial)
- Especie y raza
- Sexo
- Fecha de nacimiento
- Ubicación (municipio, departamento)

---

## Troubleshooting

### Error 403 - Finca Educativa
Verifica que la finca sea de tipo "Tradicional". Las fincas educativas no pueden generar estos reportes.

### Error 403 - Sin Permisos
Solo los roles "Propietario" y "Capataz" pueden generar reportes regulatorios.

### Datos Vacíos
Verifica que:
1. Hay animales registrados en la finca
2. Las fechas seleccionadas incluyen registros
3. Los animales tienen número de arete (record)

### Problemas con CSV en Excel
1. Usar codificación UTF-8
2. Separador: coma (,)
3. Si hay caracteres especiales, usar importación de datos

---

## Contacto y Recursos

- **ICA**: https://www.ica.gov.co
- **Soporte**: Documentación API en `/api/v1/docs/`
- **Ejemplos**: Endpoint `/api/v1/regulatory-reports/formats`

---

## Regulación Vigente

### Colombia
- **Resolución ICA**: Normas para certificación sanitaria
- **Decreto**: Trazabilidad de animales
- **Ley**: Sanidad agropecuaria

> **Nota**: Esta implementación sigue los lineamientos generales de ICA. Para requerimientos específicos, consulte la normatividad vigente en www.ica.gov.co
