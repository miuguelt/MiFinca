import { test, expect } from '@playwright/test';

test('Inspeccionar login Operario', async ({ page }) => {
  const errors: string[] = [];
  const warnings: string[] = [];
  const logs: string[] = [];
  page.on('console', msg => {
    const text = msg.text();
    if (msg.type() === 'error') {
      errors.push(text);
    }
    if (msg.type() === 'warning') {
      warnings.push(text);
    }
    // Capturar todos los logs para ver el flujo del AuthProvider
    logs.push(`[${msg.type()}] ${text}`);
  });

  // Interceptar solicitudes de red
  const apiResponses: any[] = [];
  page.on('response', async (response) => {
    if (response.url().includes('/api/')) {
      const url = response.url();
      const status = response.status();
      let body = '';
      try {
        body = await response.text();
      } catch (e) {
        body = 'Error reading body';
      }
      apiResponses.push({ url, status, body });
    }
  });

  // Navegar a login
  await page.goto('https://localhost:5180/login');
  await page.waitForTimeout(3000);
  
  // Limpiar sessionStorage para evitar bloqueo de auto-login
  await page.evaluate(() => {
    sessionStorage.removeItem('auth:auto_login_block');
  });
  
  await page.waitForSelector('#documento', { timeout: 10000 });
  
  // Llenar formulario
  await page.fill('#documento', '55555555');
  await page.fill('#password', 'Operario1234!');
  
  // Click submit
  await page.click('button[type="submit"]');
  
  // Esperar respuesta y posible redirección
  await page.waitForTimeout(8000);
  
  // Verificar URL actual
  const currentURL = page.url();
  console.log('=== URL actual ===');
  console.log(currentURL);
  
  // Verificar respuestas de API
  console.log('=== Respuestas de API ===');
  for (const resp of apiResponses) {
    console.log(`URL: ${resp.url}`);
    console.log(`Status: ${resp.status}`);
    console.log(`Body completo: ${resp.body}`);
  }
  
  // Verificar si hay errores de consola
  if (errors.length > 0) {
    console.log('=== Errores de consola ===');
    errors.forEach(err => console.log(err));
  }
  
  if (warnings.length > 0) {
    console.log('=== Warnings de consola ===');
    warnings.forEach(warn => console.log(warn));
  }
  
  // Mostrar todos los logs para ver el flujo del AuthProvider
  console.log('=== Todos los logs de consola ===');
  logs.forEach(log => console.log(log));
  
  // Verificar si hay mensajes de error en la página
  const errorMessages = await page.locator('.text-red-500, .text-red-600, [role="alert"], .error').all();
  console.log('=== Mensajes de error en página ===');
  for (const msg of errorMessages) {
    const text = await msg.textContent();
    console.log(text);
  }
  
  // Verificar si hay mensajes de éxito
  const successMessages = await page.locator('text=exitoso, text=Exitoso').all();
  console.log('=== Mensajes de éxito en página ===');
  for (const msg of successMessages) {
    const text = await msg.textContent();
    console.log(text);
  }
  
  // Verificar localStorage para ver qué rol se guardó
  const localStorageContent = await page.evaluate(() => {
    const authUser = localStorage.getItem('auth:user');
    return authUser ? JSON.parse(authUser) : null;
  });
  console.log('=== localStorage auth:user ===');
  console.log(JSON.stringify(localStorageContent, null, 2));
  
  // Verificar sessionStorage también
  const sessionStorageContent = await page.evaluate(() => {
    const keys = [];
    for (let i = 0; i < sessionStorage.length; i++) {
      const key = sessionStorage.key(i);
      if (key) {
        keys.push({ key, value: sessionStorage.getItem(key) });
      }
    }
    return keys;
  });
  console.log('=== sessionStorage ===');
  console.log(JSON.stringify(sessionStorageContent, null, 2));
  
  // Capturar screenshot
  await page.screenshot({ path: 'operario-login-debug.png' });
});
