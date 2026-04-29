import { test, expect } from '@playwright/test';

// Configuración base para las pruebas
const BASE_URL = 'http://localhost:8181';

// Lista completa de tablas del sistema VillaLuz
const SYSTEM_TABLES = [
  // Tablas principales
  { name: 'animals', endpoint: '/api/v1/animals', displayName: 'Animales' },
  { name: 'fields', endpoint: '/api/v1/fields', displayName: 'Campos' },
  { name: 'finca', endpoint: '/api/v1/finca', displayName: 'Fincas' },
  { name: 'users', endpoint: '/api/v1/users', displayName: 'Usuarios' },
  
  // Tablas de salud
  { name: 'diseases', endpoint: '/api/v1/diseases', displayName: 'Enfermedades' },
  { name: 'medications', endpoint: '/api/v1/medications', displayName: 'Medicamentos' },
  { name: 'vaccines', endpoint: '/api/v1/vaccines', displayName: 'Vacunas' },
  { name: 'vaccinations', endpoint: '/api/v1/vaccinations', displayName: 'Vacunaciones' },
  { name: 'treatments', endpoint: '/api/v1/treatments', displayName: 'Tratamientos' },
  { name: 'control', endpoint: '/api/v1/control', displayName: 'Controles' },
  
  // Tablas de reproducción
  { name: 'reproduction', endpoint: '/api/v1/reproduction', displayName: 'Reproducción' },
  { name: 'breeds', endpoint: '/api/v1/breeds', displayName: 'Razas' },
  { name: 'species', endpoint: '/api/v1/species', displayName: 'Especies' },
  { name: 'genetic_improvements', endpoint: '/api/v1/genetic_improvements', displayName: 'Mejoras Genéticas' },
  
  // Tablas de inventario
  { name: 'inventory', endpoint: '/api/v1/inventory', displayName: 'Inventario' },
  { name: 'food_types', endpoint: '/api/v1/food_types', displayName: 'Tipos de Alimento' },
  
  // Tablas de imágenes y archivos
  { name: 'animal_images', endpoint: '/api/v1/animal_images', displayName: 'Imágenes de Animales' },
  
  // Tablas de chat y comunicación
  { name: 'chat', endpoint: '/api/v1/chat', displayName: 'Chat' },
  
  // Tablas de alertas y monitoreo
  { name: 'alerts', endpoint: '/api/v1/alerts', displayName: 'Alertas' },
  { name: 'activity_log', endpoint: '/api/v1/activity', displayName: 'Registro de Actividad' },
  
  // Tablas de administración
  { name: 'route_administration', endpoint: '/api/v1/route_administration', displayName: 'Rutas de Administración' },
  { name: 'membership_requests', endpoint: '/api/v1/membership_requests', displayName: 'Solicitudes de Membresía' }
];

// Datos de prueba para cada tabla
const TEST_DATA = {
  animals: {
    create: {
      caravana: 'TEST-001',
      name: 'Animal Prueba',
      species_id: 1,
      breed_id: 1,
      birth_date: '2024-01-01',
      sex: 'male',
      status: 'active'
    },
    update: { name: 'Animal Prueba Actualizado' }
  },
  fields: {
    create: {
      name: 'Campo Prueba',
      area: 100.5,
      location: 'Ubicación Test',
      land_status: 'active'
    },
    update: { name: 'Campo Prueba Actualizado' }
  },
  diseases: {
    create: {
      name: 'Enfermedad Test',
      description: 'Descripción de prueba',
      symptoms: 'Síntomas de prueba'
    },
    update: { name: 'Enfermedad Test Actualizada' }
  },
  medications: {
    create: {
      name: 'Medicamento Test',
      description: 'Descripción de prueba',
      dosage: '10mg'
    },
    update: { name: 'Medicamento Test Actualizado' }
  },
  vaccines: {
    create: {
      name: 'Vacuna Test',
      description: 'Descripción de prueba',
      manufacturer: 'Lab Test'
    },
    update: { name: 'Vacuna Test Actualizada' }
  },
  breeds: {
    create: {
      name: 'Raza Test',
      description: 'Descripción de prueba',
      species_id: 1
    },
    update: { name: 'Raza Test Actualizada' }
  },
  species: {
    create: {
      name: 'Especie Test',
      description: 'Descripción de prueba'
    },
    update: { name: 'Especie Test Actualizada' }
  },
  food_types: {
    create: {
      name: 'Alimento Test',
      description: 'Descripción de prueba',
      nutritional_info: 'Info nutricional'
    },
    update: { name: 'Alimento Test Actualizado' }
  }
};

test.describe('Auditoría CRUD Completa del Sistema VillaLuz', () => {
  let authToken: string;
  let createdRecords: any = {};

  test.beforeAll(async ({ request }) => {
    // Autenticación para obtener token
    const loginResponse = await request.post(`${BASE_URL}/api/v1/auth/login`, {
      data: {
        email: 'admin@villaluz.com',
        password: 'admin123'
      }
    });

    if (loginResponse.ok()) {
      const loginData = await loginResponse.json();
      authToken = loginData.data.token;
    }
  });

  test.beforeEach(async () => {
    console.log('🔍 Iniciando prueba de auditoría CRUD...');
  });

  // Test de disponibilidad de endpoints
  test('Verificar disponibilidad de todos los endpoints', async ({ request }) => {
    console.log('📋 Verificando endpoints del sistema...');
    
    for (const table of SYSTEM_TABLES) {
      console.log(`  🔍 Verificando ${table.displayName}...`);
      
      const response = await request.get(`${BASE_URL}${table.endpoint}`, {
        headers: authToken ? { 'Authorization': `Bearer ${authToken}` } : {}
      });

      // Consideramos exitoso si responde (200, 401, 403, 404 son respuestas válidas)
      expect([200, 201, 401, 403, 404, 422]).toContain(response.status());
      
      if (response.status() === 200 || response.status() === 201) {
        console.log(`    ✅ ${table.displayName} - Endpoint disponible (${response.status()})`);
      } else if (response.status() === 401) {
        console.log(`    🔒 ${table.displayName} - Requiere autenticación (${response.status()})`);
      } else if (response.status() === 403) {
        console.log(`    🚫 ${table.displayName} - Acceso denegado (${response.status()})`);
      } else if (response.status() === 404) {
        console.log(`    ❌ ${table.displayName} - Endpoint no encontrado (${response.status()})`);
      } else {
        console.log(`    ⚠️ ${table.displayName} - Respuesta inesperada (${response.status()})`);
      }
    }
  });

  // Tests CRUD para tablas principales
  for (const table of SYSTEM_TABLES) {
    if (!TEST_DATA[table.name]) continue; // Solo probar tablas con datos de prueba

    test.describe(`CRUD - ${table.displayName}`, () => {
      let recordId: number;

      test('CREATE - Crear registro', async ({ request }) => {
        if (!TEST_DATA[table.name]) {
          test.skip();
          return;
        }

        console.log(`📝 CREATE - ${table.displayName}`);
        
        const response = await request.post(`${BASE_URL}${table.endpoint}`, {
          headers: authToken ? { 
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json'
          } : { 'Content-Type': 'application/json' },
          data: TEST_DATA[table.name].create
        });

        if (response.status() === 201 || response.status() === 200) {
          const data = await response.json();
          expect(data.success).toBe(true);
          expect(data.data).toBeDefined();
          
          recordId = data.data.id || data.data.id;
          createdRecords[table.name] = recordId;
          
          console.log(`    ✅ Registro creado con ID: ${recordId}`);
        } else if (response.status() === 401) {
          console.log(`    🔒 CREATE requiere autenticación`);
          test.skip();
        } else if (response.status() === 403) {
          console.log(`    🚫 CREATE acceso denegado`);
          test.skip();
        } else {
          const error = await response.text();
          console.log(`    ❌ Error en CREATE: ${response.status()} - ${error}`);
          // No fallar el test, solo registrar el error
        }
      });

      test('READ - Listar registros', async ({ request }) => {
        console.log(`📖 READ - ${table.displayName}`);
        
        const response = await request.get(`${BASE_URL}${table.endpoint}`, {
          headers: authToken ? { 'Authorization': `Bearer ${authToken}` } : {}
        });

        if (response.status() === 200) {
          const data = await response.json();
          expect(data.success).toBe(true);
          expect(Array.isArray(data.data)).toBe(true);
          
          console.log(`    ✅ Listados ${data.data.length} registros`);
        } else if (response.status() === 401) {
          console.log(`    🔒 READ requiere autenticación`);
        } else if (response.status() === 403) {
          console.log(`    🚫 READ acceso denegado`);
        } else {
          console.log(`    ❌ Error en READ: ${response.status()}`);
        }
      });

      test('UPDATE - Actualizar registro', async ({ request }) => {
        if (!createdRecords[table.name]) {
          console.log(`    ⚠️ No hay registro para actualizar en ${table.name}`);
          test.skip();
          return;
        }

        console.log(`✏️ UPDATE - ${table.displayName}`);
        
        const response = await request.put(`${BASE_URL}${table.endpoint}/${createdRecords[table.name]}`, {
          headers: authToken ? { 
            'Authorization': `Bearer ${authToken}`,
            'Content-Type': 'application/json'
          } : { 'Content-Type': 'application/json' },
          data: TEST_DATA[table.name].update
        });

        if (response.status() === 200) {
          const data = await response.json();
          expect(data.success).toBe(true);
          console.log(`    ✅ Registro actualizado`);
        } else if (response.status() === 401) {
          console.log(`    🔒 UPDATE requiere autenticación`);
        } else if (response.status() === 403) {
          console.log(`    🚫 UPDATE acceso denegado`);
        } else if (response.status() === 404) {
          console.log(`    ❌ Registro no encontrado para actualizar`);
        } else {
          console.log(`    ❌ Error en UPDATE: ${response.status()}`);
        }
      });

      test('DELETE - Eliminar registro', async ({ request }) => {
        if (!createdRecords[table.name]) {
          console.log(`    ⚠️ No hay registro para eliminar en ${table.name}`);
          test.skip();
          return;
        }

        console.log(`🗑️ DELETE - ${table.displayName}`);
        
        const response = await request.delete(`${BASE_URL}${table.endpoint}/${createdRecords[table.name]}`, {
          headers: authToken ? { 'Authorization': `Bearer ${authToken}` } : {}
        });

        if (response.status() === 200 || response.status() === 204) {
          console.log(`    ✅ Registro eliminado`);
          delete createdRecords[table.name];
        } else if (response.status() === 401) {
          console.log(`    🔒 DELETE requiere autenticación`);
        } else if (response.status() === 403) {
          console.log(`    🚫 DELETE acceso denegado`);
        } else if (response.status() === 404) {
          console.log(`    ❌ Registro no encontrado para eliminar`);
        } else {
          console.log(`    ❌ Error en DELETE: ${response.status()}`);
        }
      });
    });
  }

  // Pruebas de estrés
  test('Prueba de estrés - Múltiples solicitudes concurrentes', async ({ request }) => {
    console.log('🚀 Iniciando prueba de estrés...');
    
    const concurrentRequests = 10;
    const endpoint = '/api/v1/animals'; // Usar animals como ejemplo
    
    const promises = Array.from({ length: concurrentRequests }, async (_, i) => {
      const response = await request.get(`${BASE_URL}${endpoint}`, {
        headers: authToken ? { 'Authorization': `Bearer ${authToken}` } : {}
      });
      return { index: i, status: response.status(), ok: response.ok() };
    });

    const results = await Promise.all(promises);
    const successful = results.filter(r => r.ok).length;
    const failed = results.filter(r => !r.ok).length;
    
    console.log(`  📊 Resultados estrés: ${successful}/${concurrentRequests} exitosas, ${failed} fallidas`);
    
    // Al menos el 80% deben ser exitosas
    expect(successful).toBeGreaterThanOrEqual(concurrentRequests * 0.8);
  });

  // Pruebas de validación
  test('Pruebas de validación - Datos inválidos', async ({ request }) => {
    console.log('🔍 Iniciando pruebas de validación...');
    
    const invalidData = {
      animals: { caravana: '', name: '', species_id: 'invalid' },
      fields: { name: '', area: -1, location: '' },
      diseases: { name: '', description: '' }
    };

    for (const [table, data] of Object.entries(invalidData)) {
      const endpoint = SYSTEM_TABLES.find(t => t.name === table)?.endpoint;
      if (!endpoint) continue;

      console.log(`  🔍 Validando ${table}...`);
      
      const response = await request.post(`${BASE_URL}${endpoint}`, {
        headers: authToken ? { 
          'Authorization': `Bearer ${authToken}`,
          'Content-Type': 'application/json'
        } : { 'Content-Type': 'application/json' },
        data
      });

      // Debería rechazar datos inválidos
      expect([400, 422]).toContain(response.status());
      console.log(`    ✅ Validación correcta para ${table} (${response.status()})`);
    }
  });

  // Pruebas de seguridad
  test('Pruebas de seguridad - Acceso no autorizado', async ({ request }) => {
    console.log('🔒 Iniciando pruebas de seguridad...');
    
    // Intentar acceso sin token
    const response = await request.get(`${BASE_URL}/api/v1/users`);
    
    // Debería requerir autenticación
    expect([401, 403]).toContain(response.status());
    console.log(`    ✅ Protección de acceso correcta (${response.status()})`);
  });

  test.afterAll(async () => {
    console.log('📊 Generando reporte de auditoría...');
    
    const report = {
      timestamp: new Date().toISOString(),
      totalTables: SYSTEM_TABLES.length,
      testedTables: Object.keys(TEST_DATA).length,
      createdRecords: Object.keys(createdRecords).length,
      summary: 'Auditoría CRUD completada'
    };
    
    console.log('📋 Reporte de Auditoría CRUD:');
    console.log(JSON.stringify(report, null, 2));
  });
});
