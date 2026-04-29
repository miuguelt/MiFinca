# Guía de PWA (Progressive Web App)

## Resumen

Finca Villa Luz implementa PWA completa para funcionar como app nativa en dispositivos móviles y desktop.

---

## Características Implementadas

✅ **Manifest.json completo**
✅ **Service Worker con estrategias de caché**
✅ **App Shell architecture**
✅ **Offline support**
✅ **Install prompt personalizado**
✅ **Background sync**
✅ **Push notifications**

---

## Archivos Creados

### Backend
| Archivo | Descripción |
|---------|-------------|
| `public/manifest.json` | Configuración PWA |
| `public/service-worker.js` | Service Worker principal |
| `public/offline.html` | Página de fallback offline |

### Frontend
| Archivo | Descripción |
|---------|-------------|
| `src/features/pwa/hooks/usePWA.ts` | Hook para gestionar PWA |
| `src/features/pwa/components/InstallPrompt.tsx` | Prompt de instalación |
| `src/features/pwa/index.ts` | Exports |

---

## Uso

### Hook usePWA

```tsx
import { usePWA } from '@/features/pwa';

function App() {
  const {
    isInstalled,        // Boolean - App instalada
    canInstall,         // Boolean - Puede instalarse
    isUpdateAvailable,  // Boolean - Actualización disponible
    isOnline,           // Boolean - Estado de conexión
    promptInstall,      // () => void - Instalar app
    updateApp,          // () => void - Actualizar app
  } = usePWA();
}
```

### Componente InstallPrompt

```tsx
import { InstallPrompt } from '@/features/pwa';

// Variante card (por defecto)
<InstallPrompt />

// Variante banner (top de página)
<InstallPrompt variant="banner" />

// Variante toast (flotante)
<InstallPrompt variant="toast" />

// Variante minimal (solo badges)
<InstallPrompt variant="minimal" />
```

---

## Service Worker - Estrategias de Caché

### 1. Cache First (CSS, JS, Fuentes)
```javascript
// Intenta caché primero, luego network
// Útil para assets estáticos
```

### 2. Network First (API)
```javascript
// Intenta network primero, luego caché
// Útil para datos de API
// Agrega header X-SW-Cache: stale si viene de caché
```

### 3. Stale While Revalidate (Páginas)
```javascript
// Sirve caché inmediatamente, actualiza en background
// Útil para contenido que puede ser stale
```

### 4. Network Only (POST, PUT, DELETE)
```javascript
// Solo network, no cachea
// Útil para mutaciones
```

---

## Caches

| Cache | Propósito | Límite |
|-------|-----------|--------|
| `static-v1` | App Shell (HTML, CSS, JS) | ~1MB |
| `dynamic-v1` | Páginas dinámicas | ~5MB |
| `images-v1` | Imágenes | ~10MB |
| `api-v1` | Respuestas de API | ~5MB |

---

## Instalación

### Requisitos para mostrar prompt
1. HTTPS (excepto localhost)
2. Manifest válido con iconos 192x192 y 512x512
3. Service Worker registrado
4. Usuario ha interactuado con la página

### Instalar manualmente

**Android (Chrome)**:
1. Menú → "Agregar a pantalla de inicio"

**iOS (Safari)**:
1. Compartir → "Agregar a pantalla de inicio"

**Desktop (Chrome/Edge)**:
1. Menú → "Instalar Finca Villa Luz"

---

## Atajos (Shortcuts)

Accesos rápidos desde el ícono de la app:

1. **Ver Animales** → `/animals`
2. **Dashboard** → `/dashboard`
3. **Registrar Animal** → `/animals/new`

---

## Testing

### Chrome DevTools
1. Application → Manifest
2. Application → Service Workers
3. Application → Storage

### Lighthouse
```bash
npx lighthouse http://localhost:5173 --output=html
```

### Comprobar instalación
```javascript
// En consola
window.matchMedia('(display-mode: standalone)').matches
// true = instalada
```

---

## Troubleshooting

### Prompt no aparece
- Verificar HTTPS
- Verificar manifest con iconos 192+ px
- Verificar SW registrado
- Usuario debe interactuar primero

### Caché no funciona
- Verificar en Application → Cache Storage
- Limpiar caché: `caches.keys().then(names => names.forEach(name => caches.delete(name)))`

### Service Worker no se actualiza
- Forzar actualización en DevTools
- O usar `skipWaiting` mensaje

---

## Recursos

- [Web App Manifest](https://developer.mozilla.org/en-US/docs/Web/Manifest)
- [Service Workers](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API)
- [PWA Checklist](https://web.dev/pwa-checklist/)
- [Workbox](https://developer.chrome.com/docs/workbox/)
