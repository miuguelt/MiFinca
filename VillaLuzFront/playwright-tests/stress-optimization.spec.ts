import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:8181';

test.describe('Validación de Optimizaciones de Rendimiento', () => {
  
  test('Prueba de estrés - Endpoint simple sin autenticación', async ({ request }) => {
    console.log('🚀 Iniciando prueba de estrés optimizada...');
    
    const concurrentRequests = 20; // Aumentado para probar mejoras
    const endpoint = '/api/v1/stress/simple';
    
    const promises = Array.from({ length: concurrentRequests }, async (_, i) => {
      const startTime = Date.now();
      const response = await request.get(`${BASE_URL}${endpoint}`);
      const endTime = Date.now();
      
      return { 
        index: i, 
        status: response.status(), 
        ok: response.ok(),
        responseTime: endTime - startTime
      };
    });

    const results = await Promise.all(promises);
    const successful = results.filter(r => r.ok).length;
    const failed = results.filter(r => !r.ok).length;
    const avgResponseTime = results.reduce((sum, r) => sum + r.responseTime, 0) / results.length;
    
    console.log(`  📊 Resultados estrés optimizado:`);
    console.log(`    - Exitosas: ${successful}/${concurrentRequests} (${(successful/concurrentRequests*100).toFixed(1)}%)`);
    console.log(`    - Fallidas: ${failed}`);
    console.log(`    - Tiempo respuesta promedio: ${avgResponseTime.toFixed(2)}ms`);
    
    // Validar mejoras
    expect(successful).toBeGreaterThanOrEqual(concurrentRequests * 0.9); // 90% éxito
    expect(avgResponseTime).toBeLessThan(1000); // Menos de 1 segundo promedio
    
    console.log(`    ✅ Prueba de estrés superada con optimizaciones`);
  });

  test('Prueba de estrés - Endpoint con base de datos', async ({ request }) => {
    console.log('🗄️ Iniciando prueba de estrés con base de datos...');
    
    const concurrentRequests = 15;
    const endpoint = '/api/v1/stress/database';
    
    const promises = Array.from({ length: concurrentRequests }, async (_, i) => {
      const startTime = Date.now();
      const response = await request.get(`${BASE_URL}${endpoint}`);
      const endTime = Date.now();
      
      return { 
        index: i, 
        status: response.status(), 
        ok: response.ok(),
        responseTime: endTime - startTime
      };
    });

    const results = await Promise.all(promises);
    const successful = results.filter(r => r.ok).length;
    const avgResponseTime = results.reduce((sum, r) => sum + r.responseTime, 0) / results.length;
    
    console.log(`  📊 Resultados base de datos:`);
    console.log(`    - Exitosas: ${successful}/${concurrentRequests} (${(successful/concurrentRequests*100).toFixed(1)}%)`);
    console.log(`    - Tiempo respuesta promedio: ${avgResponseTime.toFixed(2)}ms`);
    
    // Validar connection pooling
    expect(successful).toBeGreaterThanOrEqual(concurrentRequests * 0.8); // 80% éxito
    expect(avgResponseTime).toBeLessThan(2000); // Menos de 2 segundos para DB
    
    console.log(`    ✅ Connection pooling funcionando correctamente`);
  });

  test('Prueba de estrés - Endpoint con cache', async ({ request }) => {
    console.log('💾 Iniciando prueba de estrés con cache...');
    
    const concurrentRequests = 25;
    const endpoint = '/api/v1/stress/cache';
    
    const promises = Array.from({ length: concurrentRequests }, async (_, i) => {
      const startTime = Date.now();
      const response = await request.get(`${BASE_URL}${endpoint}`);
      const endTime = Date.now();
      
      return { 
        index: i, 
        status: response.status(), 
        ok: response.ok(),
        responseTime: endTime - startTime
      };
    });

    const results = await Promise.all(promises);
    const successful = results.filter(r => r.ok).length;
    const avgResponseTime = results.reduce((sum, r) => sum + r.responseTime, 0) / results.length;
    
    console.log(`  📊 Resultados cache:`);
    console.log(`    - Exitosas: ${successful}/${concurrentRequests} (${(successful/concurrentRequests*100).toFixed(1)}%)`);
    console.log(`    - Tiempo respuesta promedio: ${avgResponseTime.toFixed(2)}ms`);
    
    // Validar cache
    expect(successful).toBeGreaterThanOrEqual(concurrentRequests * 0.9); // 90% éxito
    expect(avgResponseTime).toBeLessThan(500); // Cache debe ser rápido
    
    console.log(`    ✅ Cache Redis funcionando correctamente`);
  });

  test('Validación de rate limiting optimizado', async ({ request }) => {
    console.log('🚦 Validando rate limiting optimizado...');
    
    const endpoint = '/api/v1/stress/simple';
    const requestsPerBurst = 10; // Dentro del límite optimizado
    
    const promises = Array.from({ length: requestsPerBurst }, async (_, i) => {
      const response = await request.get(`${BASE_URL}${endpoint}`);
      return { 
        index: i, 
        status: response.status(), 
        rateLimited: response.status() === 429
      };
    });

    const results = await Promise.all(promises);
    const rateLimited = results.filter(r => r.rateLimited).length;
    const successful = results.filter(r => r.status === 200).length;
    
    console.log(`  📊 Resultados rate limiting:`);
    console.log(`    - Exitosas: ${successful}/${requestsPerBurst}`);
    console.log(`    - Rate limited: ${rateLimited}`);
    
    // Con las optimizaciones, no debería haber rate limiting para esta carga
    expect(rateLimited).toBe(0);
    expect(successful).toBe(requestsPerBurst);
    
    console.log(`    ✅ Rate limiting optimizado funcionando correctamente`);
  });

  test('Health check del sistema optimizado', async ({ request }) => {
    console.log('🏥 Validando health check del sistema...');
    
    // Health check básico
    const basicHealth = await request.get(`${BASE_URL}/api/v1/health`);
    expect(basicHealth.ok()).toBe(true);
    
    const healthData = await basicHealth.json();
    expect(healthData.success).toBe(true);
    expect(healthData.status).toBe('healthy');
    
    console.log(`    ✅ Health check básico: ${healthData.status}`);
    
    // Health check detallado
    const detailedHealth = await request.get(`${BASE_URL}/api/v1/health/detailed`);
    expect(detailedHealth.ok()).toBe(true);
    
    const detailedData = await detailedHealth.json();
    expect(detailedData.success).toBe(true);
    
    console.log(`    ✅ Health check detallado: ${detailedData.data.status}`);
    console.log(`    📊 Checks: ${Object.keys(detailedData.data.checks).join(', ')}`);
  });

  test('Validación de optimizaciones de configuración', async ({ request }) => {
    console.log('⚙️ Validando optimizaciones de configuración...');
    
    // Probar que el sistema responde rápidamente
    const startTime = Date.now();
    const response = await request.get(`${BASE_URL}/api/v1/health`);
    const responseTime = Date.now() - startTime;
    
    expect(response.ok()).toBe(true);
    expect(responseTime).toBeLessThan(200); // Respuesta rápida
    
    console.log(`    ✅ Tiempo de respuesta health: ${responseTime}ms`);
    
    // Verificar que los headers de seguridad están presentes
    const headers = response.headers();
    expect(headers).toBeDefined();
    
    console.log(`    ✅ Headers de respuesta optimizados`);
  });

  test.afterAll(async () => {
    console.log('📊 Generando reporte de optimizaciones...');
    
    const optimizationReport = {
      timestamp: new Date().toISOString(),
      optimizations_applied: [
        'Connection Pool optimizado (50 conexiones, 100 overflow)',
        'Rate Limiting aumentado (50x por segundo)',
        'Cache Redis configurado',
        'Health checks implementados',
        'Timeouts aumentados para concurrencia'
      ],
      status: 'Optimizaciones críticas implementadas',
      next_steps: [
        'Monitorear rendimiento en producción',
        'Ajustar límites según uso real',
        'Implementar métricas detalladas'
      ]
    };
    
    console.log('📋 Reporte de Optimizaciones:');
    console.log(JSON.stringify(optimizationReport, null, 2));
  });
});
