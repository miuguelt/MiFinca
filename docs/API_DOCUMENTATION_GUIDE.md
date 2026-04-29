# Guía de Documentación de API

## Resumen

Sistema completo de documentación de API que incluye:
- Exportación a Postman Collection
- Guía de integración móvil (Android/iOS)
- Ejemplos de código en múltiples lenguajes
- OpenAPI/Swagger spec
- Página de documentación interactiva

---

## Backend (Flask)

### Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| `app/namespaces/api_docs_namespace.py` | 4 endpoints de documentación |
| `app/api.py` | Namespace registrado |

### Endpoints de Documentación

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/v1/docs/postman` | Exportar colección Postman |
| `GET` | `/api/v1/docs/mobile-guide` | Guía de integración móvil |
| `GET` | `/api/v1/docs/examples` | Ejemplos de código |
| `GET` | `/api/v1/docs/openapi.json` | Spec OpenAPI completo |

### Colección Postman

La colección incluye:
- 🔐 **Autenticación**: Login, refresh, perfil
- 🐄 **Animales**: CRUD completo con ejemplos
- 🏥 **Salud**: Vacunaciones, tratamientos
- 📊 **Analytics**: Dashboard, KPIs, Live stats
- 🏘️ **Multi-Finca**: Mis fincas, cambiar finca
- 🔔 **Push Notifications**: Suscripción VAPID
- 📋 **Reportes ICA/SENA**: Inventario, movimientos

Variables de entorno incluidas:
- `baseUrl`: URL base de la API
- `apiVersion`: Versión (v1)
- `accessToken`: Token JWT

### Guía de Integración Móvil

Incluye ejemplos para:
- **Android (Kotlin)**: Autenticación, requests, almacenamiento seguro
- **iOS (Swift)**: Login, Keychain, URLSession
- **Flutter (Dart)**: Auth, offline sync, SQLite

Temas cubiertos:
1. Autenticación JWT
2. Sincronización offline
3. Push notifications
4. Manejo de errores
5. Mejores prácticas

---

## Frontend (React/TypeScript)

### Archivos Creados

| Archivo | Descripción |
|---------|-------------|
| `src/features/api-docs/api/apiDocs.service.ts` | Servicio API |
| `src/features/api-docs/hooks/useApiDocs.ts` | Hook |
| `src/pages/api-docs/ApiDocsPage.tsx` | Página de documentación |
| `src/features/api-docs/index.ts` | Exports |

### Uso de la Página de Documentación

La página `/api-docs` incluye 4 tabs:

1. **Overview**: Resumen general con tarjetas
2. **Postman**: Descarga de colección
3. **Móvil**: Guía con ejemplos de código
4. **Ejemplos**: Código en JS, Python, cURL

### Componentes

```tsx
// Importar servicio
import { apiDocsService } from '@/features/api-docs';

// Descargar colección Postman
const collection = await apiDocsService.getPostmanCollection();
apiDocsService.downloadPostmanCollection(collection);

// Obtener guía móvil
const guide = await apiDocsService.getMobileGuide();

// Obtener ejemplos de código
const examples = await apiDocsService.getCodeExamples();
```

---

## Testing

### Backend

```bash
cd BackFinca

# Probar endpoints
curl http://localhost:5000/api/v1/docs/postman \
  -H "Authorization: Bearer TU_TOKEN"

curl http://localhost:5000/api/v1/docs/mobile-guide

curl http://localhost:5000/api/v1/docs/examples

# Descargar Postman collection
curl http://localhost:5000/api/v1/docs/postman \
  -H "Authorization: Bearer TU_TOKEN" \
  --output finca-villa-luz.postman_collection.json
```

### Frontend

```bash
cd VillaLuzFront

# Iniciar dev server
npm run dev

# Navegar a
http://localhost:5173/api-docs
```

---

## Integración con Swagger UI

La API ya tiene Swagger UI integrado en `/api/v1/docs/`.

Para acceder desde el frontend:
- Botón "Abrir Swagger UI" en la página de documentación
- O navegar directamente a `/api/v1/docs/`

### Mejoras en Swagger

La documentación incluye:
- Descripciones detalladas de endpoints
- Ejemplos de request/response
- Autenticación JWT configurada
- Schemas de modelos
- Errores documentados

---

## Uso de Postman

### Importar Colección

1. Descargar archivo: `finca-villa-luz-api.postman_collection.json`
2. Abrir Postman
3. Click en Import → Upload Files
4. Seleccionar archivo descargado

### Configurar Variables

```
baseUrl: http://localhost:5000
apiVersion: v1
accessToken: (obtener del login)
```

### Flujo de Trabajo

1. **Login**: POST `/auth/login` → Guarda access_token
2. **Otras requests**: Usan variable `{{accessToken}}`
3. **Refresh**: POST `/auth/refresh` cuando expire

---

## Guía Móvil - Ejemplos Rápidos

### Android (Kotlin)

```kotlin
// Login y guardar tokens
val response = api.login(identifier, password)
encryptedPrefs.edit()
    .putString("access_token", response.accessToken)
    .putString("refresh_token", response.refreshToken)
    .apply()

// Request autenticado
val client = OkHttpClient.Builder()
    .addInterceptor { chain ->
        val token = encryptedPrefs.getString("access_token", "")
        val request = chain.request().newBuilder()
            .addHeader("Authorization", "Bearer $token")
            .build()
        chain.proceed(request)
    }
    .build()
```

### iOS (Swift)

```swift
// Login
let response = try await api.login(identifier: "99999999", password: "password123")
Keychain.save(response.accessToken, forKey: "access_token")

// Request con token
var request = URLRequest(url: url)
if let token = Keychain.get("access_token") {
    request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
}
```

### Flutter (Dart)

```dart
// Login
final response = await api.login(identifier, password);
await secureStorage.write(key: 'access_token', value: response.accessToken);

// Sincronización offline
final pendingOps = await sqlite.getPendingOperations();
for (final op in pendingOps) {
  try {
    await api.createAnimal(op.data);
    await sqlite.markAsSynced(op.id);
  } catch (e) {
    await sqlite.markAsFailed(op.id, e.message);
  }
}
```

---

## Estructura de Respuestas

### Respuesta Exitosa

```json
{
  "success": true,
  "message": "Operación exitosa",
  "data": { ... }
}
```

### Respuesta de Error

```json
{
  "success": false,
  "error": "Tipo de error",
  "message": "Descripción del error",
  "details": { ... }
}
```

---

## Endpoints Importantes

### Autenticación
```
POST   /api/v1/auth/login
POST   /api/v1/auth/refresh
GET    /api/v1/auth/me
```

### Animales
```
GET    /api/v1/animals              (listar)
POST   /api/v1/animals              (crear)
GET    /api/v1/animals/{id}         (obtener)
PUT    /api/v1/animals/{id}         (actualizar)
DELETE /api/v1/animals/{id}         (eliminar)
```

### Salud
```
GET    /api/v1/vaccinations
POST   /api/v1/vaccinations
GET    /api/v1/treatments
POST   /api/v1/treatments
```

### Analytics
```
GET    /api/v1/analytics/dashboard
GET    /api/v1/analytics/kpis
GET    /api/v1/analytics/live       (SSE)
```

### Multi-Finca
```
GET    /api/v1/multi-finca/my-fincas
POST   /api/v1/multi-finca/switch
```

### Reportes
```
GET    /api/v1/regulatory-reports/inventory
GET    /api/v1/regulatory-reports/movements
GET    /api/v1/regulatory-reports/health
```

### Push Notifications
```
GET    /api/v1/push/vapid-public-key
POST   /api/v1/push/subscribe
POST   /api/v1/push/unsubscribe
```

---

## Recursos

### Documentación Oficial
- [Swagger/OpenAPI](https://swagger.io/specification/)
- [Postman Collections](https://learning.postman.com/docs/sending-requests/intro-to-collections/)
- [Web Push Protocol](https://datatracker.ietf.org/doc/html/draft-ietf-webpush-protocol)

### Librerías Móviles Recomendadas
- **Android**: Retrofit, OkHttp, EncryptedSharedPreferences
- **iOS**: Alamofire, KeychainAccess
- **Flutter**: dio, flutter_secure_storage, sqflite

---

## Contacto

Para soporte o reportar issues:
- Documentación: `/api/v1/docs/`
- Health Check: `/api/v1/health`
