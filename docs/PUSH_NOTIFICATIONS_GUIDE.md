# Guía de Notificaciones Push (Web Push)

## Resumen

Sistema completo de notificaciones push para alertar a usuarios sobre:
- Alertas de animales (cuarentena, salud)
- Recordatorios de tareas
- Sincronización offline completada
- Avisos importantes de la finca

Basado en la API Web Push estándar con VAPID para autenticación.

---

## Arquitectura

### Flujo de Notificación Push

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Backend   │────→│  Push Svc   │────→│  Navegador  │
│  (Python)   │     │  (FCM/APNs) │     │     (SW)    │
└─────────────┘     └─────────────┘     └─────────────┘
      ↑                                       │
      └────────── Suscripción ────────────────┘
```

### Componentes

#### Backend
- **Modelo**: `PushSubscription` - Almacena suscripciones
- **Servicio**: `PushNotificationService` - Envía notificaciones
- **Namespace**: `push_notifications_namespace.py` - Endpoints REST

#### Frontend
- **Service Worker**: `service-worker-push.js` - Recibe notificaciones
- **Hook**: `usePushNotifications` - Gestiona suscripción
- **Componente**: `NotificationPermission` - UI de configuración

---

## Backend (Flask)

### Configuración

#### 1. Generar Claves VAPID

```bash
# Instalar dependencias
pip install py-vapid pywebpush

# Generar claves
python -c "
from vapid import Vapid
v = Vapid()
v.generate_keys()
print('Public:', v.public_key())
print('Private:', v.private_key())
"
```

#### 2. Configurar Variables de Entorno

```bash
# .env
VAPID_PUBLIC_KEY=tu_clave_publica_aqui
VAPID_PRIVATE_KEY=tu_clave_privada_aqui
VAPID_CLAIMS_SUB=mailto:admin@fincavillaluz.com
```

#### 3. Ejecutar Migración

```bash
cd BackFinca
python docs/migrations/003_add_push_subscriptions.py
```

### Endpoints

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/push/vapid-public-key` | Obtener clave pública VAPID |
| `POST` | `/api/v1/push/subscribe` | Suscribir dispositivo |
| `POST` | `/api/v1/push/unsubscribe` | Desuscribir dispositivo |
| `GET` | `/api/v1/push/subscriptions` | Listar suscripciones del usuario |
| `DELETE` | `/api/v1/push/subscriptions` | Eliminar todas las suscripciones |
| `POST` | `/api/v1/push/test` | Enviar notificación de prueba |
| `GET` | `/api/v1/push/stats` | Estadísticas (admin) |

### Enviar Notificaciones desde el Backend

```python
from app.services.push_notification_service import PushNotificationService

# Enviar a un usuario
PushNotificationService.send_to_user(
    user_id=1,
    title='Nueva alerta',
    body='Animal #123 requiere atención',
    data={'url': '/animals/123', 'alert_id': 456}
)

# Enviar a múltiples usuarios
PushNotificationService.send_to_users(
    user_ids=[1, 2, 3],
    title='Recordatorio',
    body='Revisar animales en cuarentena'
)

# Enviar a toda una finca
PushNotificationService.send_to_finca(
    finca_id=1,
    title='Aviso importante',
    body='Mantenimiento programado mañana',
    roles=['Propietario', 'Capataz']
)

# Notificación de alerta del sistema
PushNotificationService.send_alert_notification(
    alert_id=123,
    user_id=1
)

# Notificación de sincronización
PushNotificationService.send_sync_complete_notification(
    user_id=1,
    items_synced=5
)
```

---

## Frontend (React/TypeScript)

### Uso del Componente

```tsx
import { NotificationPermission } from '@/features/push-notifications';

// Vista completa
<NotificationPermission />

// Vista compacta
<NotificationPermission compact />
```

### Uso del Hook

```tsx
import { usePushNotifications } from '@/features/push-notifications';

function MiComponente() {
  const {
    isSupported,        // Boolean - Si el navegador soporta push
    permission,         // 'default' | 'granted' | 'denied'
    isSubscribed,       // Boolean - Si está suscrito
    isLoading,          // Boolean - Si está cargando
    subscribe,          // () => Promise<boolean> - Suscribirse
    unsubscribe,        // () => Promise<boolean> - Desuscribirse
    sendTestNotification, // () => Promise<void> - Enviar prueba
    subscriptionCount,  // Number - Dispositivos suscritos
  } = usePushNotifications();

  return (
    <div>
      {isSupported ? (
        isSubscribed ? (
          <button onClick={unsubscribe}>Desactivar</button>
        ) : (
          <button onClick={subscribe}>Activar notificaciones</button>
        )
      ) : (
        <p>Tu navegador no soporta notificaciones</p>
      )}
    </div>
  );
}
```

### Service Worker

El Service Worker ya está creado en `public/service-worker-push.js`.

Para registrarlo en la aplicación:

```tsx
// En main.tsx o App.tsx
if ('serviceWorker' in navigator) {
  navigator.serviceWorker
    .register('/service-worker-push.js')
    .then((registration) => {
      console.log('SW Push registrado:', registration);
    })
    .catch((error) => {
      console.error('Error registrando SW Push:', error);
    });
}
```

---

## Testing

### Tests Unitarios (Backend)

```bash
cd BackFinca
python -m pytest tests/test_push_notifications.py -v
```

### Probar Endpoints

```bash
# 1. Obtener clave pública
curl http://localhost:5000/api/v1/push/vapid-public-key

# 2. Suscribirse (desde frontend)
# El frontend hace esto automáticamente con PushManager.subscribe()

# 3. Enviar notificación de prueba
curl -X POST http://localhost:5000/api/v1/push/test \
  -H "Authorization: Bearer TU_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Prueba","body":"Funciona!"}'
```

### Testing Manual en Navegador

1. Abrir DevTools → Application → Service Workers
2. Verificar que el SW esté registrado
3. En DevTools → Application → Push
4. Enviar notificación de prueba

### Chrome DevTools

```
DevTools → Application → Service Workers
├─ Check "Push" en Event Listener Breakpoints
├─ Click "Push" para simular notificación
└─ Ver console logs del Service Worker
```

---

## Compatibilidad de Navegadores

| Navegador | Soporte | Notas |
|-----------|---------|-------|
| Chrome | ✅ | Completo en Windows, macOS, Android |
| Firefox | ✅ | Completo en Windows, macOS, Android |
| Edge | ✅ | Basado en Chromium |
| Safari | ✅ | iOS 16.4+, macOS 13+ (requiere User Gesture) |
| Opera | ✅ | Basado en Chromium |

### Requisitos

- **HTTPS**: Obligatorio en producción
- **User Gesture**: Safari requiere interacción del usuario para solicitar permiso
- **Service Worker**: El navegador debe soportar Service Workers

---

## Estructura de Datos

### Suscripción Web Push

```typescript
interface PushSubscription {
  endpoint: string;        // URL única del endpoint push
  keys: {
    p256dh: string;         // Clave pública del cliente
    auth: string;          // Auth secret
  };
}
```

### Payload de Notificación

```typescript
interface NotificationPayload {
  title: string;           // Título de la notificación
  body: string;           // Cuerpo del mensaje
  icon?: string;          // URL del icono (192x192)
  badge?: string;         // URL del badge (72x72)
  tag?: string;           // Tag para agrupar notificaciones
  requireInteraction?: boolean; // Si requiere interacción
  data?: {                // Datos adicionales
    url?: string;
    alert_id?: number;
    type?: string;
  };
  actions?: Array<{        // Botones en la notificación
    action: string;
    title: string;
    icon?: string;
  }>;
}
```

---

## Seguridad

### VAPID (Voluntary Application Server Identification)

- **Autenticación**: Identifica el servidor de aplicaciones
- **Privacidad**: El endpoint push no puede ser usado para tracking
- **Rotación**: Las claves VAPID pueden rotarse periódicamente

### Mejores Prácticas

1. **Almacenamiento seguro**: Las claves privadas en variables de entorno
2. **HTTPS obligatorio**: En producción
3. **Permiso explícito**: Siempre solicitar permiso al usuario
4. **Suscripciones expiradas**: Limpiar automáticamente (410 Gone)

---

## Troubleshooting

### Notificaciones no llegan

1. Verificar claves VAPID configuradas
2. Verificar que el Service Worker esté registrado
3. Verificar permisos en DevTools → Permissions
4. Verificar logs del Service Worker

### Error "VAPID not configured"

```bash
# Verificar variables de entorno
echo $VAPID_PUBLIC_KEY
echo $VAPID_PRIVATE_KEY

# Si están vacías, configurarlas
export VAPID_PUBLIC_KEY="tu_clave"
export VAPID_PRIVATE_KEY="tu_clave"
```

### Suscripción expirada (410 Gone)

El sistema maneja esto automáticamente:
- Cuando se recibe 410, la suscripción se marca como inactiva
- Se limpian periódicamente suscripciones inactivas

### Safari en iOS

Safari requiere:
1. Añadir a pantalla de inicio (Add to Home Screen)
2. Interacción del usuario para solicitar permiso
3. iOS 16.4+ para notificaciones push en PWA

---

## Integración con Otras Funcionalidades

### Con Alertas del Sistema

```python
# En alert service
from app.services.push_notification_service import PushNotificationService

def create_alert(animal_id, alert_type, message):
    # Crear alerta en DB
    alert = AnimalAlert.create(...)

    # Enviar notificación push
    PushNotificationService.send_alert_notification(
        alert_id=alert.id,
        user_id=animal.owner_id
    )
```

### Con Sincronización Offline

```typescript
// En useOfflineSync
import { pushNotificationsService } from '@/features/push-notifications';

async function syncPendingOperations() {
  const result = await syncWithServer();

  if (result.synced > 0) {
    // Notificar al usuario
    await pushNotificationsService.sendTestNotification(
      'Sincronización completada',
      `${result.synced} registros sincronizados`
    );
  }
}
```

---

## Recursos Adicionales

- [Web Push Protocol](https://datatracker.ietf.org/doc/html/draft-ietf-webpush-protocol)
- [Push API - MDN](https://developer.mozilla.org/en-US/docs/Web/API/Push_API)
- [VAPID Specification](https://datatracker.ietf.org/doc/html/rfc8292)
- [Web Push Libraries](https://github.com/web-push-libs)

---

## Contacto

Para soporte o reportar issues:
- Documentación API: `/api/v1/docs/`
- Health Check: `/api/v1/health`
