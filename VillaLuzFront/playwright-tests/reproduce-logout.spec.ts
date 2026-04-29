import { test, expect } from '@playwright/test';

test.use({
  ignoreHTTPSErrors: true,
  baseURL: 'https://localhost:5180',
});

test('Reproduce immediate logout issue', async ({ page }) => {
  console.log('--- Iniciando prueba de reproducción ---');
  
  // Suscribirse a logs de la consola del navegador
  page.on('console', msg => {
    console.log(`[BROWSER ${msg.type()}]: ${msg.text()}`);
  });

  // Monitorear todas las peticiones a la API
  page.on('request', request => {
    if (request.url().includes('/api/v1')) {
      console.log(` >> REQ: ${request.method()} ${request.url()}`);
    }
  });

  page.on('response', response => {
    if (response.url().includes('/api/v1')) {
      console.log(` << RES: ${response.status()} ${response.url()}`);
    }
  });

  // Ir a la página de login
  await page.goto('/login');
  
  // Llenar credenciales
  await page.fill('#documento', '1098');
  await page.fill('#password', '12345678Ab');
  
  console.log('Haciendo clic en el botón de login...');
  await page.click('button[type="submit"]');

  // Esperar a que cambie la URL (indicando éxito inicial)
  try {
    await page.waitForURL(/dashboard/, { timeout: 10000 });
    console.log('✅ Redirección inicial a dashboard exitosa.');
  } catch (e) {
    console.error('❌ No se redirigió al dashboard tras el login.');
    throw e;
  }

  // Esperar un momento para ver si ocurre el logout automático
  console.log('Esperando 5 segundos para observar estabilidad de la sesión...');
  
  try {
    // Si somos redirigidos de vuelta al login en menos de 5s, el test fallará aquí
    await page.waitForURL(/login/, { timeout: 5000 });
    console.error('🔴 ¡DETECTADO! Redirección automática a /login detectada.');
  } catch (e) {
    console.log('La sesión parece estable después de 5 segundos.');
  }

  // Verificar si seguimos en el dashboard
  const currentUrl = page.url();
  console.log(`URL actual: ${currentUrl}`);
  
  if (currentUrl.includes('login')) {
     throw new Error('Fallo de sesión: redirigido a login inmediatamente.');
  }
  
  console.log('--- Prueba de reproducción finalizada ---');
});
