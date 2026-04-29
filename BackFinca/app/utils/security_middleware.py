"""
Middlewares de seguridad y utilidades asociadas.
"""
import logging
from flask import request, jsonify, redirect
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity, unset_access_cookies
from app.utils.response_handler import APIResponse


def init_security_middlewares(app):
    logger = logging.getLogger('app.auth')

    # Protección global con JWT para endpoints (excepto lista blanca)
    @app.before_request
    def enforce_jwt_protection():
        # Permitir preflight CORS
        if request.method == 'OPTIONS':
            return
        # Normalizar doble prefijo "/api/v1/api/v1" que puede venir del frontend
        raw_path = request.path or ''
        if raw_path.startswith('/api/v1/api/v1/'):
            normalized_path = '/api/v1/' + raw_path[len('/api/v1/api/v1/'):]
            return redirect(normalized_path, code=308)
        if raw_path == '/api/v1/api/v1':
            return redirect('/api/v1', code=308)
        # Alias dash→underscore para rutas que históricamente usaban guion
        _DASH_ALIASES = {
            '/api/v1/food-types': '/api/v1/food_types',
            '/api/v1/route_administrations': '/api/v1/route-administrations',
        }
        for dash_path, us_path in _DASH_ALIASES.items():
            if raw_path == dash_path or raw_path.startswith(dash_path + '/'):
                target = us_path + raw_path[len(dash_path):]
                qs = request.query_string.decode()
                if qs:
                    target = target + '?' + qs
                return redirect(target, code=308)
        # Normalizar path quitando barra final para comparar correctamente
        path = raw_path.rstrip('/') or '/'
        public_paths = {
            '/api/v1/auth/login',
            '/api/v1/auth/refresh',
            '/api/v1/auth/logout',
            '/api/v1/auth/recover',
            '/api/v1/auth/reset-password',
            '/api/v1/auth/public-confirm',
            '/api/v1/public',           # Registro público de fincas
            '/api/v1/public/register',  # Endpoint de registro
            '/api/v1/health',
            '/api/v1/health/detailed',
            '/api/v1/health/database',
            '/api/v1/health/cache',
            '/api/v1',  # raíz pública del blueprint
            # Endpoints de stress test para pruebas de rendimiento
            '/api/v1/stress',
            '/api/v1/stress/simple',
            '/api/v1/stress/database',
            '/api/v1/stress/cache',
            '/',        # raíz de la app accesible sin JWT
            '/health',
            '/favicon.ico',  # permitir favicon sin JWT
            '/api/v1/docs',
            '/api/v1/docs/schema',
            '/api/v1/docs/examples',
            '/api/v1/docs/guia-frontend',  # nueva guía pública
            '/api/v1/docs/guia-frontend-html',
            '/api/v1/swagger.json',
            # Rutas raíz generadas por Flask-RESTX para Swagger
            '/swagger.json',
            # Rutas raíz de conveniencia para UI
            '/docs',
            '/api/v1/events',
            # Permitir assets de Swagger UI sin JWT
            '/api/v1/swaggerui',
            '/api/v1/swaggerui/',
            '/api/v1/swaggerui/o2c.html',
            # Permitir archivos estáticos (imágenes, CSS, JS) sin JWT
            '/static',
            # Permitir imágenes públicas sin JWT
            '/public',
            '/api/v1/push/vapid-public-key',
        }
        # Permitir recursos estáticos de Swagger UI y documentación sin JWT (wildcards)
        if (
            path.startswith('/api/v1/swaggerui/')
            or path.startswith('/swaggerui/')
            or raw_path.startswith('/api/v1/docs/')  # cubrir /api/v1/docs/*
            or path.startswith('/static/')  # permitir todos los archivos estáticos
            or path.startswith('/public/')  # permitir imágenes públicas y endpoints públicos
        ):
            return

        # Permitir la creación de usuarios sin JWT solo en ruta pública dedicada
        if request.method == 'POST' and path == '/api/v1/users/public':
            return
            
        # Permitir rutas públicas sin JWT
        if path in public_paths:
            return
        try:
            verify_jwt_in_request()
            from flask_jwt_extended import get_jwt
            user_id = get_jwt_identity()
            user_claims = get_jwt() if user_id else {}
            role = user_claims.get('role')
            method = request.method
            path = raw_path

            # ============================================================================
            # RBAC Multi-Tenant - 7 Roles
            # ============================================================================

            # Rutas de salud (solo Veterinario y roles admin)
            HEALTH_PATHS = (
                '/api/v1/vaccinations',
                '/api/v1/treatments',
                '/api/v1/animal-diseases',
                '/api/v1/controls',
            )

            # Rutas donde Operario puede POST
            OPERARIO_POST_PATHS = (
                '/api/v1/controls',
                '/api/v1/animal-fields',
            )

            # Roles con acceso total sobre su finca
            FULL_ACCESS_ROLES  = {'Administrador', 'Propietario'}
            # Rutas solo para Administrador/Propietario
            ADMIN_ONLY_PATHS   = ('/api/v1/users', '/api/v1/security')

            # 1. Administrador y Propietario: control total sobre su finca
            if role in FULL_ACCESS_ROLES:
                pass  # Permitir todo

            # 2. Aprendiz: solo GET, sin usuarios ni seguridad
            elif role == 'Aprendiz':
                if method != 'GET':
                    return APIResponse.error(
                        message='Acceso prohibido: rol Aprendiz solo permite lectura',
                        status_code=403, error_code='READONLY_ROLE',
                        details={'required_methods': ['GET'], 'current_method': method}
                    )
                if any(path.startswith(p) for p in ADMIN_ONLY_PATHS):
                    return APIResponse.error(
                        message='Acceso prohibido: Aprendiz no puede ver usuarios ni seguridad',
                        status_code=403, error_code='APRENDIZ_NO_USERS',
                    )

            # 3. Instructor: GET + POST en salud/control, sin PUT/PATCH/DELETE, sin usuarios
            elif role == 'Instructor':
                if any(path.startswith(p) for p in ADMIN_ONLY_PATHS):
                    return APIResponse.error(
                        message='Acceso prohibido: Instructor no puede ver usuarios ni seguridad',
                        status_code=403, error_code='INSTRUCTOR_NO_USERS',
                    )
                if method in ('PUT', 'PATCH', 'DELETE'):
                    return APIResponse.error(
                        message='Acceso prohibido: Instructor no puede modificar o eliminar registros',
                        status_code=403, error_code='INSTRUCTOR_NO_MODIFY',
                    )
                if method == 'POST' and not any(path.startswith(p) for p in HEALTH_PATHS):
                    return APIResponse.error(
                        message='Acceso prohibido: Instructor solo puede crear registros de salud/control',
                        status_code=403, error_code='INSTRUCTOR_HEALTH_ONLY',
                    )

            # 4. Capataz: GET + POST + PUT/PATCH (animales y potreros), no DELETE, no /users
            elif role == 'Capataz':
                if method == 'DELETE':
                    return APIResponse.error(
                        message='Acceso prohibido: Capataz no puede eliminar registros',
                        status_code=403,
                        error_code='CAPATAZ_NO_DELETE',
                    )
                if path.startswith('/api/v1/users'):
                    return APIResponse.error(
                        message='Acceso prohibido: Capataz no puede gestionar usuarios',
                        status_code=403,
                        error_code='CAPATAZ_NO_USERS',
                    )
                # Capataz solo puede modificar animales, potreros, y sus relaciones
                if method in ('PUT', 'PATCH'):
                    allowed_prefixes = (
                        '/api/v1/animals',
                        '/api/v1/fields',
                        '/api/v1/animal-fields',
                    )
                    if not any(path.startswith(p) for p in allowed_prefixes):
                        return APIResponse.error(
                            message='Acceso prohibido: Capataz solo puede editar animales y potreros',
                            status_code=403,
                            error_code='CAPATAZ_EDIT_LIMITED',
                        )

            # 5. Veterinario: Solo rutas de salud
            elif role == 'Veterinario':
                if not any(path.startswith(p) for p in HEALTH_PATHS):
                    return APIResponse.error(
                        message='Acceso solo a módulo de salud',
                        status_code=403,
                        error_code='VET_HEALTH_ONLY',
                        details={'allowed_paths': list(HEALTH_PATHS)}
                    )
                if method in ('PUT', 'PATCH', 'DELETE'):
                    return APIResponse.error(
                        message='Acceso prohibido: Veterinario solo puede crear registros de salud',
                        status_code=403,
                        error_code='VET_CREATE_ONLY',
                    )

            # 6. Operario: Solo GET + crear controles y traslados
            elif role == 'Operario':
                if any(path.startswith(p) for p in ADMIN_ONLY_PATHS):
                    return APIResponse.error(
                        message='Acceso prohibido: Operario no puede ver usuarios ni seguridad',
                        status_code=403,
                        error_code='OPERARIO_NO_USERS',
                    )
                if method not in ('GET', 'POST'):
                    return APIResponse.error(
                        message='Acceso prohibido: Operario solo puede consultar y registrar',
                        status_code=403,
                        error_code='OPERARIO_LIMITED',
                    )
                if method == 'POST' and not any(path.startswith(p) for p in OPERARIO_POST_PATHS):
                    return APIResponse.error(
                        message='Acceso prohibido: Operario solo puede registrar controles y traslados',
                        status_code=403,
                        error_code='OPERARIO_POST_LIMITED',
                        details={'allowed_paths': list(OPERARIO_POST_PATHS)}
                    )

            # 7. Rol desconocido: denegar
            else:
                return APIResponse.error(
                    message=f'Rol no reconocido: {role}',
                    status_code=403,
                    error_code='UNKNOWN_ROLE',
                )
        except Exception as e:
            # Diagnóstico detallado de la causa del fallo de autenticación
            err_cls = e.__class__.__name__
            msg_map = {
	                'NoAuthorizationError': 'Token ausente (header/cookie no presente)',
	                'ExpiredSignatureError': 'Token expirado',
	                'FreshTokenRequired': 'Se requiere token fresco',
	                'RevokedTokenError': 'Token revocado',
	                'UserLoadError': 'Error cargando usuario para el token',
	                'CSRFError': 'CSRF token inválido o ausente',
            }
            human_msg = msg_map.get(err_cls, 'Token faltante o inválido')
            # logger.debug(
            #     'JWT verification failed: %s -> %s path=%s auth_header_present=%s cookies=%s',
            #     err_cls, str(e), raw_path, bool(request.headers.get('Authorization')),
            #     list(request.cookies.keys()) if request.cookies else []
            # )
            logger.debug('JWT verification failed for %s %s: %s', request.method, raw_path, err_cls)
            # Expiracin de token: estandarizar respuesta para que el frontend pueda actuar
            if err_cls == 'ExpiredSignatureError':
                payload, status_code = APIResponse.error(
                    'Token expirado',
                    status_code=401,
                    error_code='TOKEN_EXPIRED',
                    details={
                        'exception_class': err_cls,
                        'exception': str(e),
                        'path': raw_path,
                        'token_type': 'access',
                        'client_action': 'ATTEMPT_REFRESH',
                        'should_clear_auth': False,
                        'refresh_url': '/api/v1/auth/refresh',
                        'logout_url': '/api/v1/auth/logout'
                    }
                )
                resp = jsonify(payload)
                unset_access_cookies(resp)
                resp.status_code = status_code
                resp.headers['Cache-Control'] = 'no-store'
                return resp
            if err_cls == 'CSRFError':
                return APIResponse.error(
	                    'CSRF token inválido o ausente',
	                    status_code=401,
	                    error_code='CSRF_ERROR',
	                    details={
	                        'exception_class': err_cls,
	                        'exception': str(e),
	                        'path': raw_path,
	                        'client_action': 'RETRY_WITH_CSRF',
	                    },
	                )
            return APIResponse.error(
                human_msg,
                status_code=401,
                error_code="JWT_ERROR",
                details={
                    'exception_class': err_cls,
                    'exception': str(e),
                    'path': raw_path,
                    'method': request.method
                }
            )

    # Logging de debug selectivo
    @app.before_request
    def log_request_info():
        if app.config.get('DEBUG', False):
            if any(path in request.path for path in ['/login', '/refresh', '/protected', '/debug']):
                logger.debug(f"REQUEST: {request.method} {request.path}")
                logger.debug(f"Headers: {dict(request.headers)}")
                if request.cookies:
                    logger.debug(f"Cookies present: {list(request.cookies.keys())}")
