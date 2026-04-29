import { test, expect } from '@playwright/test';

test('debug - verificar carga de chat page', async ({ page }) => {
  // Mock de autenticación
  await page.route('**/api/v1/auth/me', route => {
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: {
          id: 1,
          fullname: 'Usuario Test',
          email: 'test@example.com',
          role: 'admin',
          finca_id: 1
        }
      })
    });
  });

  // Mock de API de chat
  await page.route('**/api/v1/chat/contacts', route => {
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: [
          {
            id: 2,
            fullname: 'Juan Pérez',
            email: 'juan@example.com',
            role: 'operario'
          },
          {
            id: 3,
            fullname: 'María García',
            email: 'maria@example.com',
            role: 'veterinario'
          }
        ]
      })
    });
  });

  await page.route('**/api/v1/chat/unread-count', route => {
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        success: true,
        data: { unread_count: 0 }
      })
    });
  });
  
  // Capturar errores
  page.on('pageerror', error => {
    console.error('Page error:', error);
  });
  
  page.on('console', msg => {
    if (msg.type() === 'error') {
      console.error('Console error:', msg.text());
    }
  });

  // Ir directamente a chat
  await page.goto('/chat');
  await page.waitForTimeout(3000);
  
  // Capturar screenshot para debug
  await page.screenshot({ path: 'debug-chat-page.png' });
  
  // Verificar contenido actual
  try {
    const pageTitle = await page.locator('h1').textContent();
    console.log('Título de página:', pageTitle);
  } catch (e) {
    console.log('No se encontró h1');
  }
  
  // Verificar si hay error boundaries
  const errorElement = await page.locator('text=Algo salió mal').count();
  console.log('Error detectado:', errorElement > 0);
  
  // Verificar si el componente se renderizó
  const chatContainer = await page.locator('.h-[calc(100vh-4rem)]').count();
  console.log('Contenedor de chat encontrado:', chatContainer > 0);
  
  // Si hay error, mostrar el HTML completo
  if (errorElement > 0) {
    const bodyText = await page.locator('body').textContent();
    console.log('Contenido de la página:', bodyText?.substring(0, 500));
  }
});
