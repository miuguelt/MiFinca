/**
 * Chat Tests - Simplified
 * =========================
 * Tests E2E básicos para el sistema de chat.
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

test.describe('Sistema de Chat - Tests Básicos', () => {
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
    const contactButtons = page.locator('button').filter({ hasText: /Juan Pérez|María García/ });
    const count = await contactButtons.count();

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
    const firstContact = page.locator('button').filter({ hasText: /Juan Pérez|María García/ }).first();
    await firstContact.click();

    // Verificar que se abrió el área de chat
    await expect(page.locator('input[placeholder*="Escribe un mensaje"]')).toBeVisible();
  });
});
