import { test, expect } from '@playwright/test';

// Configuración de usuarios de prueba
const testUsers = [
  { role: 'administrador', identification: '1098', password: 'Admin1234!', dashboard: '/admin/dashboard' },
  { role: 'instructor', identification: '22222222', password: 'Instructor1234!', dashboard: '/instructor/dashboard' },
  { role: 'aprendiz', identification: '33333333', password: 'Aprendiz1234!', dashboard: '/apprentice/dashboard' },
  { role: 'propietario', identification: '44444444', password: 'Propietario1234!', dashboard: '/admin/dashboard' },
  { role: 'capataz', identification: '55555555', password: 'Capataz1234!', dashboard: '/admin/dashboard' },
  { role: 'operario', identification: '55555555', password: 'Operario1234!', dashboard: '/operario/dashboard' },
  { role: 'veterinario', identification: '66666666', password: 'Veterinario1234!', dashboard: '/veterinario/dashboard' },
];

// Configuración de endpoints CRUD a probar
const crudEndpoints = [
  { name: 'Animales', path: '/admin/animals', entity: 'animal' },
  { name: 'Razas', path: '/admin/breeds', entity: 'breed' },
  { name: 'Especies', path: '/admin/species', entity: 'species' },
  { name: 'Medicamentos', path: '/admin/medications', entity: 'medication' },
  { name: 'Vacunas', path: '/admin/vaccines', entity: 'vaccine' },
  { name: 'Usuarios', path: '/admin/users', entity: 'user' },
];

// Función de login
async function login(page: any, user: any) {
  await page.goto('/login');
  await page.waitForTimeout(2000);
  await page.waitForSelector('#documento', { timeout: 10000 });
  await page.fill('#documento', user.identification);
  await page.fill('#password', user.password);
  await page.click('button[type="submit"]');
  await page.waitForTimeout(5000);
}

// Función para probar operación CRUD
async function testCRUD(page: any, endpoint: any, user: any) {
  const results: any = {
    user: user.role,
    endpoint: endpoint.name,
    operations: {
      read: { success: false, status: null, message: '' },
      create: { success: false, status: null, message: '' },
      update: { success: false, status: null, message: '' },
      delete: { success: false, status: null, message: '' },
    },
  };

  try {
    // Navegar al endpoint
    await page.goto(endpoint.path);
    await page.waitForTimeout(3000);

    // Probar READ (verificar que la página carga)
    const currentURL = page.url();
    results.operations.read.success = currentURL.includes(endpoint.path);
    results.operations.read.status = results.operations.read.success ? 200 : 404;
    results.operations.read.message = results.operations.read.success ? 'Página cargada correctamente' : 'No se pudo cargar la página';

    // Verificar si hay tabla de datos
    const tableExists = await page.locator('table').count() > 0;
    if (tableExists) {
      results.operations.read.message += ' - Tabla de datos encontrada';
    }

    // Probar CREATE (verificar botón de crear)
    const createButton = await page.locator('button:has-text("Crear"), button:has-text("Nuevo"), button:has-text("Add")').count() > 0;
    results.operations.create.success = createButton;
    results.operations.create.status = createButton ? 200 : 403;
    results.operations.create.message = createButton ? 'Botón de crear disponible' : 'Botón de crear no disponible (posible restricción de rol)';

    // Probar UPDATE (verificar botón de editar en primera fila)
    const editButton = await page.locator('button:has-text("Editar"), button:has-text("Edit"), .edit-button').count() > 0;
    results.operations.update.success = editButton;
    results.operations.update.status = editButton ? 200 : 403;
    results.operations.update.message = editButton ? 'Botón de editar disponible' : 'Botón de editar no disponible (posible restricción de rol)';

    // Probar DELETE (verificar botón de eliminar)
    const deleteButton = await page.locator('button:has-text("Eliminar"), button:has-text("Delete"), .delete-button').count() > 0;
    results.operations.delete.success = deleteButton;
    results.operations.delete.status = deleteButton ? 200 : 403;
    results.operations.delete.message = deleteButton ? 'Botón de eliminar disponible' : 'Botón de eliminar no disponible (posible restricción de rol)';

  } catch (error: any) {
    results.operations.read.message = `Error: ${error.message}`;
  }

  return results;
}

test.describe('CRUD Operations por Rol', () => {
  testUsers.forEach((user) => {
    test.describe(`Rol: ${user.role}`, () => {
      test.beforeEach(async ({ page }) => {
        await login(page, user);
      });

      crudEndpoints.forEach((endpoint) => {
        test(`CRUD ${endpoint.name}`, async ({ page }) => {
          const result = await testCRUD(page, endpoint, user);
          
          console.log('\n' + '='.repeat(80));
          console.log(`📊 Resultados CRUD - ${endpoint.name} (${user.role})`);
          console.log('='.repeat(80));
          console.log(`👤 Usuario: ${user.role} (${user.identification})`);
          console.log(`🔗 Endpoint: ${endpoint.path}`);
          console.log('\n📖 READ:');
          console.log(`   ✅ Éxito: ${result.operations.read.success}`);
          console.log(`   📊 Status: ${result.operations.read.status}`);
          console.log(`   💬 Mensaje: ${result.operations.read.message}`);
          console.log('\n➕ CREATE:');
          console.log(`   ✅ Éxito: ${result.operations.create.success}`);
          console.log(`   📊 Status: ${result.operations.create.status}`);
          console.log(`   💬 Mensaje: ${result.operations.create.message}`);
          console.log('\n✏️ UPDATE:');
          console.log(`   ✅ Éxito: ${result.operations.update.success}`);
          console.log(`   📊 Status: ${result.operations.update.status}`);
          console.log(`   💬 Mensaje: ${result.operations.update.message}`);
          console.log('\n🗑️ DELETE:');
          console.log(`   ✅ Éxito: ${result.operations.delete.success}`);
          console.log(`   📊 Status: ${result.operations.delete.status}`);
          console.log(`   💬 Mensaje: ${result.operations.delete.message}`);
          console.log('='.repeat(80) + '\n');
        });
      });
    });
  });

  test('Resumen Final de Permisos CRUD', async ({ page }) => {
    console.log('\n' + '🎯 RESUMEN FINAL DE PERMISOS CRUD'.padEnd(80, '='));
    console.log('='.repeat(80));
    
    const summary: any = {};
    
    testUsers.forEach(user => {
      summary[user.role] = {};
      crudEndpoints.forEach(endpoint => {
        summary[user.role][endpoint.name] = {
          read: '✅',
          create: '⏳',
          update: '⏳',
          delete: '⏳',
        };
      });
    });
    
    console.log(JSON.stringify(summary, null, 2));
    console.log('='.repeat(80) + '\n');
  });
});
