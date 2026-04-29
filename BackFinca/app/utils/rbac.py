"""
RBAC - Control de Acceso Basado en Roles
========================================

Utilidades para gestionar permisos granulares por rol y entidad.
"""

from functools import wraps
from flask import request, g
from flask_jwt_extended import get_jwt, verify_jwt_in_request
from app.utils.response_handler import APIResponse
import logging

logger = logging.getLogger(__name__)

# Definición de permisos por rol (Configuración Centralizada)
# Formato: { 'Rol': { 'entidad': ['action1', 'action2'] } }
ROLE_PERMISSIONS = {
    'Administrador': '*', # Acceso total
    'Propietario': '*',   # Acceso total
    'Capataz': {
        'animals': ['read', 'create', 'update'],
        'fields': ['read', 'create', 'update'],
        'animal_fields': ['read', 'create', 'update'],
        'breeds': ['read'],
        'species': ['read'],
        'vaccinations': ['read', 'create'],
        'treatments': ['read', 'create'],
        'controls': ['read', 'create'],
        'users': ['read'],
    },
    'Veterinario': {
        'animals': ['read'],
        'vaccinations': ['read', 'create', 'update'],
        'treatments': ['read', 'create', 'update'],
        'controls': ['read', 'create', 'update'],
        'animal_diseases': ['read', 'create', 'update'],
        'vaccines': ['read'],
        'medications': ['read'],
    },
    'Instructor': {
        'animals': ['read'],
        'vaccinations': ['read', 'create'],
        'treatments': ['read', 'create'],
        'controls': ['read', 'create'],
        'breeds': ['read'],
        'species': ['read'],
    },
    'Operario': {
        'animals': ['read'],
        'controls': ['read', 'create'],
        'animal_fields': ['read', 'create'], # Traslados
        'fields': ['read'],
    },
    'Aprendiz': {
        'animals': ['read'],
        'breeds': ['read'],
        'species': ['read'],
        'vaccinations': ['read'],
        'treatments': ['read'],
        'controls': ['read'],
    }
}

def has_permission(role: str, entity: str, action: str) -> bool:
    """Verifica si un rol tiene permiso para una acción sobre una entidad."""
    if not role:
        return False
    
    perms = ROLE_PERMISSIONS.get(role)
    if not perms:
        return False
    
    if perms == '*':
        return True
    
    entity_perms = perms.get(entity, [])
    if entity_perms == '*' or action in entity_perms:
        return True
        
    return False

def require_permission(entity: str, action: str):
    """Decorador para proteger endpoints basado en RBAC."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            try:
                verify_jwt_in_request()
                jwt_data = get_jwt()
                role = jwt_data.get('role')
                
                if not has_permission(role, entity, action):
                    logger.warning(f"RBAC: Usuario con rol {role} intentó realizar {action} en {entity}")
                    return APIResponse.error(
                        message=f"No tienes permisos para realizar esta acción ({action} en {entity})",
                        status_code=403,
                        error_code='INSUFFICIENT_PERMISSIONS'
                    )
                
                return f(*args, **kwargs)
            except Exception as e:
                return APIResponse.error(
                    message="Error de autorización",
                    details={'error': str(e)},
                    status_code=401
                )
        return decorated_function
    return decorator
