import { test, expect } from '@playwright/test';

test('Inspeccionar DOM del formulario de login', async ({ page }) => {
  // Verificar errores de consola antes de navegar
  const errors: string[] = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });
  
  // Primero probar la página raíz
  console.log('=== Probando página raíz ===');
  await page.goto('https://localhost:5180/');
  await page.waitForTimeout(5000);
  await page.waitForLoadState('networkidle', { timeout: 10000 });
  await page.screenshot({ path: 'home-page.png' });
  
  const homeHTML = await page.evaluate(() => document.body.innerHTML);
  console.log('=== HTML de la página raíz (primeros 5000 caracteres) ===');
  console.log(homeHTML.substring(0, 5000));
  
  // Ahora probar la página de login
  console.log('\n=== Probando página de login ===');
  await page.goto('https://localhost:5180/login');
  await page.waitForTimeout(5000);
  await page.waitForLoadState('networkidle', { timeout: 10000 });
  await page.screenshot({ path: 'login-page.png' });
  
  // Inspeccionar el DOM
  const bodyHTML = await page.evaluate(() => document.body.innerHTML);
  console.log('=== HTML del body (primeros 10000 caracteres) ===');
  console.log(bodyHTML.substring(0, 10000));
  
  // Buscar elementos con id="documento"
  const documentoElement = await page.$('#documento');
  console.log('=== Elemento #documento ===');
  console.log(documentoElement ? 'Encontrado' : 'NO encontrado');
  
  // Buscar elementos con id="password"
  const passwordElement = await page.$('#password');
  console.log('=== Elemento #password ===');
  console.log(passwordElement ? 'Encontrado' : 'NO encontrado');
  
  // Listar todos los inputs
  const inputs = await page.$$('input');
  console.log('=== Todos los inputs ===');
  for (const input of inputs) {
    const id = await input.getAttribute('id');
    const name = await input.getAttribute('name');
    const type = await input.getAttribute('type');
    console.log(`Input: id=${id}, name=${name}, type=${type}`);
  }
  
  // Mostrar errores de consola
  if (errors.length > 0) {
    console.log('=== Errores de consola ===');
    errors.forEach(err => console.log(err));
  }
});
