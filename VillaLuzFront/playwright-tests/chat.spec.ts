/**
 * Chat Tests
 * ==========
 * Tests E2E para el sistema de chat/mensajería.
 */

import { test, expect, Page } from '@playwright/test';

type JsonValue = Record<string, unknown> | unknown[];

const adminUser = {
  id: 1,
  role: 'Administrador',
  fullname: 'Test User',
  identification: '12345678',
  status: true,
};
const jwtToken =
  'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZXhwIjo0MTAyNDQ0ODAwLCJpYXQiOjE3MDAwMDAwMDAsInJvbGUiOiJBZG1pbmlzdHJhZG9yIn0.sig';

const jsonResponse = async (route: any, payload: JsonValue, status = 200) => {
  await route.fulfill({
    status,
    contentType: 'application/json',
    body: JSON.stringify(payload),
  });
};

const mockApi = async (page: Page) => {
  const handler = async (route: any) => {
    const url = route.request().url();
    const method = route.request().method();

    if (url.includes('/auth/login')) {
      return jsonResponse(route, { access_token: jwtToken, user: adminUser });
    }
    if (url.includes('/auth/me')) {
      return jsonResponse(route, { user: adminUser });
    }
    if (url.includes('/auth/refresh')) {
      return jsonResponse(route, { access_token: jwtToken });
    }
    if (url.includes('/auth/logout')) {
      return jsonResponse(route, { ok: true });
    }
    if (url.includes('/chat/contacts')) {
      return jsonResponse(route, {
        data: [
          { id: 2, fullname: 'Juan Pérez', role: 'Operario', email: 'juan@test.com' },
          { id: 3, fullname: 'María García', role: 'Veterinario', email: 'maria@test.com' },
        ],
      });
    }
    if (url.includes('/chat/history')) {
      return jsonResponse(route, {
        data: [
          {
            id: 1,
            sender_id: 1,
            recipient_id: 2,
            message: 'Hola, ¿cómo estás?',
            is_read: true,
            created_at: new Date().toISOString(),
          },
        ],
      });
    }
    if (url.includes('/chat/unread-count')) {
      return jsonResponse(route, { data: { unread_count: 2 } });
    }
    if (url.includes('/chat/send')) {
      return jsonResponse(route, {
        data: {
          id: 2,
          sender_id: 1,
          recipient_id: 2,
          message: 'Mensaje de prueba',
          is_read: false,
          created_at: new Date().toISOString(),
        },
      });
    }

    if (method === 'HEAD') {
      return route.fulfill({ status: 200, body: '' });
    }

    if (method === 'GET') {
      return jsonResponse(route, {
        data: [],
        items: [],
        total: 0,
        page: 1,
        page_size: 10,
        pages: 0,
      });
    }

    return jsonResponse(route, { data: {}, ok: true });
  };

  await page.route('**/api/v1/**', handler);
  await page.route('**/api/analytics/**', handler);
};

const login = async (page: Page) => {
  await page.goto('/login');
  await page.fill('#documento', '12345678');
  await page.fill('#password', 'password1234');
  await page.locator('form button[type="submit"]').click();
  await page.waitForURL(/dashboard/);
};

test.beforeEach(async ({ page }) => {
  await mockApi(page);
});

test.describe('Sistema de Chat', () => {
  test('debería mostrar la página de chat', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Verificar elementos principales
    await expect(page.locator('h1')).toContainText('Mensajes');
    await expect(page.locator('input[placeholder="Buscar contactos..."]')).toBeVisible();
  });

  test('debería mostrar lista de contactos', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Esperar que carguen los contactos
    await page.waitForTimeout(1000);

    // Verificar que hay contactos en la lista
    const contacts = page.locator('button').filter({ hasText: /Juan|María/ });
    const count = await contacts.count();

    expect(count).toBeGreaterThan(0);
  });

  test('debería permitir buscar contactos', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    const searchInput = page.locator('input[placeholder="Buscar contactos..."]');

    // Escribir búsqueda
    await searchInput.fill('Juan');

    // Esperar filtrado
    await page.waitForTimeout(500);

    // Verificar que el input tiene el valor
    await expect(searchInput).toHaveValue('Juan');
  });

  test('debería abrir conversación al seleccionar contacto', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Esperar carga de contactos
    await page.waitForTimeout(1000);

    // Seleccionar primer contacto
    const firstContact = page.locator('button').filter({ hasText: /Juan|María/ }).first();
    await firstContact.click();

    // Verificar que se abrió el área de chat
    await expect(page.locator('input[placeholder*="Escribe un mensaje"]')).toBeVisible();
  });

  test('debería mostrar botón de emoji', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Verificar botón de emoji
    const emojiButton = page.locator('button svg').filter({ hasText: /Smile/ });
    await expect(emojiButton).toBeVisible();
  });

  test('debería mostrar botón de adjuntar archivo', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Verificar botón de adjuntar
    const attachButton = page.locator('button svg').filter({ hasText: /Paperclip/ });
    await expect(attachButton).toBeVisible();
  });

  test('debería abrir picker de emojis al hacer clic', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Click en botón de emoji
    const emojiButton = page.locator('button svg').filter({ hasText: /Smile/ }).locator('..');
    await emojiButton.click();

    // Verificar que se abre el picker
    const emojiPicker = page.locator('.grid').filter({ hasText: /😀/ });
    await expect(emojiPicker).toBeVisible();
  });

  test('debería mostrar indicador de conexión', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Seleccionar un contacto
    await page.waitForTimeout(1000);
    const firstContact = page.locator('button').filter({ hasText: /Juan|María/ }).first();
    await firstContact.click();

    // Verificar indicador de conexión
    const connectionIndicator = page.locator('text=/En línea|Sin conexión/');
    await expect(connectionIndicator).toBeVisible();
  });

  test('debería mostrar badge de mensajes no leídos en header', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Verificar botón de chat en header
    const chatButton = page.locator('button svg').filter({ hasText: /MessageCircle/ }).locator('..');
    await expect(chatButton).toBeVisible();
  });
});

test.describe('Chat - Envío de Mensajes', () => {
  test('debería enviar mensaje de texto', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Seleccionar contacto
    await page.waitForTimeout(1000);
    const firstContact = page.locator('button').filter({ hasText: /Juan|María/ }).first();
    await firstContact.click();

    // Escribir mensaje
    const messageInput = page.locator('input[placeholder*="Escribe un mensaje"]');
    await messageInput.fill('Mensaje de prueba E2E');

    // Enviar mensaje
    const sendButton = page.locator('button svg').filter({ hasText: /Send/ }).locator('..');
    await sendButton.click();

    // Verificar que el input se limpió
    await expect(messageInput).toHaveValue('');
  });

  test('debería insertar emoji al seleccionar del picker', async ({ page }) => {
    await login(page);
    await page.goto('/chat');

    // Seleccionar contacto
    await page.waitForTimeout(1000);
    const firstContact = page.locator('button').filter({ hasText: /Juan|María/ }).first();
    await firstContact.click();

    // Abrir picker de emojis
    const emojiButton = page.locator('button svg').filter({ hasText: /Smile/ }).locator('..');
    await emojiButton.click();

    // Seleccionar primer emoji
    const firstEmoji = page.locator('button').filter({ hasText: '😀' }).first();
    await firstEmoji.click();

    // Verificar que el emoji se insertó en el input
    const messageInput = page.locator('input[placeholder*="Escribe un mensaje"]');
    await expect(messageInput).toHaveValue(/😀/);
  });
});
