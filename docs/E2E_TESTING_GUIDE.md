# Guía de Testing E2E con Playwright

## Resumen

Suite completa de tests End-to-End para validar flujos críticos de la aplicación.

---

## Estructura de Tests

```
e2e/
├── fixtures/
│   └── auth.fixture.ts      # Fixture de autenticación
├── pages/
│   ├── LoginPage.ts         # Page Object: Login
│   ├── DashboardPage.ts     # Page Object: Dashboard
│   └── AnimalsPage.ts       # Page Object: Animales
├── tests/
│   ├── auth.spec.ts         # Tests de autenticación
│   ├── animals.spec.ts      # Tests de gestión de animales
│   ├── multi-finca.spec.ts  # Tests de multi-finca
│   ├── offline.spec.ts      # Tests de offline/online
│   └── regulatory-reports.spec.ts # Tests de reportes ICA/SENA
└── index.ts                 # Exports
```

---

## Usuarios de Test

| Rol | Identificación | Contraseña |
|-----|----------------|------------|
| Propietario | 99999999 | password123 |
| Admin | 88888888 | admin123 |
| Operario | 77777777 | operario123 |
| Veterinario | 66666666 | vet123 |

---

## Ejecutar Tests

```bash
# Todos los tests
npm run test:e2e

# UI Mode (interactivo)
npm run test:e2e:ui

# Debug
npm run test:e2e:debug

# Solo un archivo
npx playwright test e2e/tests/auth.spec.ts

# Con headed (ver browser)
npx playwright test --headed

# Solo chromium
npx playwright test --project=chromium

# Generar reporte HTML
npx playwright test --reporter=html
```

---

## Page Objects

### LoginPage

```typescript
const loginPage = new LoginPage(page);

await loginPage.goto();
await loginPage.login('99999999', 'password123');
await loginPage.expectLoginSuccess();
```

### DashboardPage

```typescript
const dashboardPage = new DashboardPage(page);

await dashboardPage.expectLoaded();
await dashboardPage.navigateToAnimals();
await dashboardPage.selectFinca('Finca Principal');
await dashboardPage.logout();
```

### AnimalsPage

```typescript
const animalsPage = new AnimalsPage(page);

await animalsPage.goto();
await animalsPage.clickAddAnimal();
await animalsPage.fillAnimalForm({
  record: 'ARETE-001',
  sex: 'Macho',
  birthDate: '2023-01-15',
  weight: '450',
});
await animalsPage.submitForm();
await animalsPage.expectAnimalInTable('ARETE-001');
```

---

## Fixtures

### Uso de Fixtures

```typescript
import { test, expect } from '../fixtures/auth.fixture';

test('test con usuario logueado', async ({ authenticatedPage }) => {
  // La página ya viene autenticada
  await expect(authenticatedPage.locator('[data-testid="user-menu"]')).toBeVisible();
});

test('login como rol específico', async ({ loginAs }) => {
  const page = await loginAs('admin');
  // Page autenticada como admin
});
```

---

## Tests Implementados

### 1. Autenticación (`auth.spec.ts`)

- ✅ Mostrar página de login
- ✅ Login con credenciales válidas
- ✅ Login con credenciales inválidas
- ✅ Validación de campos vacíos
- ✅ Logout correcto
- ✅ Redirección a login si no autenticado
- ✅ Mantener sesión después de refresh

### 2. Gestión de Animales (`animals.spec.ts`)

- ✅ Mostrar lista de animales
- ✅ Crear nuevo animal
- ✅ Buscar animal por número de arete
- ✅ Mostrar detalles de animal
- ✅ Validar campos requeridos
- ✅ Filtrar por estado
- ✅ Navegar entre páginas
- ✅ CRUD completo (crear, ver, editar, eliminar)

### 3. Multi-Finca (`multi-finca.spec.ts`)

- ✅ Mostrar selector de finca
- ✅ Cambiar de finca correctamente
- ✅ Persistir finca seleccionada después de refresh
- ✅ Filtrar datos por finca automáticamente
- ✅ Mostrar dashboard según tipo de finca

### 4. Offline/Online (`offline.spec.ts`)

- ✅ Mostrar indicador de conexión
- ✅ Funcionar offline después de carga inicial
- ✅ Sincronizar datos cuando vuelve la conexión
- ✅ Mostrar página offline cuando no hay caché
- ✅ Cachear recursos estáticos
- ✅ Verificar Service Worker registrado

### 5. Reportes Regulatorios (`regulatory-reports.spec.ts`)

- ✅ Mostrar página de reportes
- ✅ Generar reporte de inventario CSV
- ✅ Generar reporte de movimientos con filtros
- ✅ Generar reporte de sanidad
- ✅ Bloquear acceso a fincas educativas
- ✅ Mostrar información de formatos ICA/SENA

---

## Selectores de Test

Para que los tests funcionen, agrega estos atributos `data-testid`:

```tsx
// User menu
<div data-testid="user-menu">...</div>

// Finca selector
<div data-testid="finca-selector">...</div>

// Animals table
<table data-testid="animals-table">...</table>
<tr data-testid="animal-row">...</tr>

// Stat cards
<div data-testid="stat-card">...</div>

// Add button
<button data-testid="add-animal-button">...</button>

// Connection status
<div data-testid="connection-status">...</div>

// Notifications bell
<button data-testid="notifications-bell">...</button>

// Pagination
<div data-testid="pagination">...</div>
```

---

## Buenas Prácticas

### 1. Usar Page Objects

```typescript
// ✅ Bien
const loginPage = new LoginPage(page);
await loginPage.login('user', 'pass');

// ❌ Mal
await page.fill('input[name="identifier"]', 'user');
await page.fill('input[name="password"]', 'pass');
await page.click('button[type="submit"]');
```

### 2. Esperas Explícitas

```typescript
// ✅ Bien
await page.waitForURL('**/dashboard');
await expect(page.locator('[data-testid="user-menu"]')).toBeVisible();

// ❌ Mal
await page.waitForTimeout(2000);
```

### 3. Tests Independientes

```typescript
// ✅ Bien
test.beforeEach(async ({ page }) => {
  await page.goto('/login');
});

// Cada test empieza desde cero
```

### 4. Manejo de Datos de Test

```typescript
// Usar timestamps para evitar conflictos
const testRecord = `TEST-${Date.now()}`;

// Limpiar después del test
test.afterEach(async ({ authenticatedPage }) => {
  // Eliminar datos de test
});
```

---

## Debugging

### UI Mode

```bash
npx playwright test --ui
```

- Ver ejecución en tiempo real
- Inspeccionar DOM
- Reproducir paso a paso
- Ver logs de red

### Debug Mode

```bash
# Con debugger
npx playwright test --debug

# Solo headed
npx playwright test --headed

# Con inspector
PWDEBUG=1 npx playwright test
```

### Screenshots en Fallo

```bash
# Screenshot automático en fallo
npx playwright test --screenshot=on

# Video de la ejecución
npx playwright test --video=on
```

---

## CI/CD

```yaml
# .github/workflows/e2e.yml
name: E2E Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: 18
      - run: npm ci
      - run: npx playwright install --with-deps
      - run: npm run test:e2e
      - uses: actions/upload-artifact@v3
        if: failure()
        with:
          name: playwright-report
          path: playwright-report/
```

---

## Recursos

- [Playwright Docs](https://playwright.dev/)
- [Best Practices](https://playwright.dev/docs/best-practices)
- [Page Object Model](https://playwright.dev/docs/pom)
- [Fixtures](https://playwright.dev/docs/test-fixtures)

---

## Troubleshooting

### Tests fallan intermitentemente

- Aumentar timeouts
- Agregar más esperas explícitas
- Verificar que el backend está corriendo

### Elemento no encontrado

- Verificar `data-testid` correcto
- Esperar a que el elemento esté visible
- Revisar si hay animaciones

### Timeout en carga

- Aumentar `timeout` en `playwright.config.ts`
- Verificar que el dev server está corriendo
- Revisar logs de red en UI Mode

### Tests pasan local pero fallan en CI

- Usar `headless: true` en CI
- Instalar dependencias del browser: `npx playwright install --with-deps`
- Verificar variables de entorno
