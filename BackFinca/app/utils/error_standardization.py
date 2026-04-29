"""
Estandarización de códigos de error HTTP para toda la aplicación.
"""

from functools import wraps
from flask import request, jsonify
from marshmallow import ValidationError
from app.utils.response_handler import APIResponse
import logging

logger = logging.getLogger(__name__)

class HTTPErrorCodes:
    """Códigos de error HTTP estandarizados."""
    
    # Errores de cliente (4xx)
    BAD_REQUEST = 400          # Datos inválidos o malformados
    UNAUTHORIZED = 401         # No autenticado
    FORBIDDEN = 403           # No tiene permisos
    NOT_FOUND = 404           # Recurso no encontrado
    METHOD_NOT_ALLOWED = 405  # Método no permitido
    CONFLICT = 409            # Conflicto de datos
    UNPROCESSABLE_ENTITY = 422 # Validación fallida
    TOO_MANY_REQUESTS = 429   # Rate limit excedido
    
    # Errores de servidor (5xx)
    INTERNAL_SERVER_ERROR = 500 # Error interno
    NOT_IMPLEMENTED = 501       # No implementado
    BAD_GATEWAY = 502          # Gateway inválido
    SERVICE_UNAVAILABLE = 503  # Servicio no disponible
    GATEWAY_TIMEOUT = 504      # Timeout de gateway

class ErrorMessages:
    """Mensajes de error estandarizados."""
    
    # Errores de validación
    INVALID_DATA = "Datos inválidos"
    MISSING_REQUIRED_FIELD = "Campo requerido faltante"
    INVALID_FORMAT = "Formato de datos inválido"
    VALIDATION_FAILED = "Validación fallida"
    
    # Errores de autenticación
    UNAUTHORIZED = "No autorizado"
    INVALID_CREDENTIALS = "Credenciales inválidas"
    TOKEN_EXPIRED = "Token expirado"
    TOKEN_INVALID = "Token inválido"
    
    # Errores de permisos
    FORBIDDEN = "Acceso denegado"
    INSUFFICIENT_PERMISSIONS = "Permisos insuficientes"
    
    # Errores de recursos
    NOT_FOUND = "Recurso no encontrado"
    ALREADY_EXISTS = "El recurso ya existe"
    CONFLICT = "Conflicto de datos"
    
    # Errores de servidor
    INTERNAL_ERROR = "Error interno del servidor"
    SERVICE_UNAVAILABLE = "Servicio no disponible"
    TEMPORARY_ERROR = "Error temporal, intente nuevamente"

def standardize_validation_error(validation_errors):
    """Estandariza errores de validación marshmallow."""
    if isinstance(validation_errors, ValidationError):
        # Convertir errores de marshmallow a formato estándar
        standardized_errors = {}
        for field, errors in validation_errors.messages.items():
            if isinstance(errors, list):
                standardized_errors[field] = errors[0]  # Tomar primer error
            else:
                standardized_errors[field] = str(errors)
        
        return {
            "code": HTTPErrorCodes.UNPROCESSABLE_ENTITY,
            "message": ErrorMessages.VALIDATION_FAILED,
            "details": {
                "validation_errors": standardized_errors,
                "field_count": len(standardized_errors)
            }
        }
    
    return {
        "code": HTTPErrorCodes.BAD_REQUEST,
        "message": ErrorMessages.INVALID_DATA,
        "details": {"error": str(validation_errors)}
    }

def handle_validation_errors(f):
    """Decorador para manejar errores de validación de manera estandarizada."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except ValidationError as e:
            error_info = standardize_validation_error(e)
            logger.warning(f"Validation error in {f.__name__}: {error_info}")
            
            return APIResponse.error(
                message=error_info["message"],
                status_code=error_info["code"],
                error_code="VALIDATION_ERROR",
                details=error_info["details"]
            )
        except ValueError as e:
            logger.warning(f"Value error in {f.__name__}: {str(e)}")
            return APIResponse.error(
                message=ErrorMessages.INVALID_DATA,
                status_code=HTTPErrorCodes.BAD_REQUEST,
                error_code="INVALID_VALUE",
                details={"error": str(e)}
            )
        except KeyError as e:
            logger.warning(f"Missing field in {f.__name__}: {str(e)}")
            return APIResponse.error(
                message=ErrorMessages.MISSING_REQUIRED_FIELD,
                status_code=HTTPErrorCodes.BAD_REQUEST,
                error_code="MISSING_FIELD",
                details={"missing_field": str(e)}
            )
        except Exception as e:
            logger.error(f"Unexpected error in {f.__name__}: {str(e)}")
            return APIResponse.error(
                message=ErrorMessages.INTERNAL_ERROR,
                status_code=HTTPErrorCodes.INTERNAL_SERVER_ERROR,
                error_code="UNEXPECTED_ERROR"
            )
    
    return decorated_function

def validate_required_fields(data, required_fields):
    """Valida campos requeridos y retorna error estandarizado."""
    missing_fields = []
    
    for field in required_fields:
        if field not in data or data[field] is None or data[field] == '':
            missing_fields.append(field)
    
    if missing_fields:
        return {
            "valid": False,
            "error": {
                "code": HTTPErrorCodes.BAD_REQUEST,
                "message": ErrorMessages.MISSING_REQUIRED_FIELD,
                "details": {
                    "missing_fields": missing_fields,
                    "required_count": len(required_fields),
                    "missing_count": len(missing_fields)
                }
            }
        }
    
    return {"valid": True}

def standardize_api_response(data=None, message="Success", status_code=200, error_code=None, details=None):
    """Crea una respuesta API estandarizada."""
    if status_code >= 400:
        # Es un error
        return APIResponse.error(
            message=message,
            status_code=status_code,
            error_code=error_code or "API_ERROR",
            details=details or {}
        )
    else:
        # Es éxito
        return APIResponse.success(
            data=data,
            message=message,
            details=details
        )

# Mapeo de errores comunes a códigos HTTP
ERROR_MAPPING = {
    "validation": HTTPErrorCodes.UNPROCESSABLE_ENTITY,
    "authentication": HTTPErrorCodes.UNAUTHORIZED,
    "authorization": HTTPErrorCodes.FORBIDDEN,
    "not_found": HTTPErrorCodes.NOT_FOUND,
    "conflict": HTTPErrorCodes.CONFLICT,
    "rate_limit": HTTPErrorCodes.TOO_MANY_REQUESTS,
    "internal": HTTPErrorCodes.INTERNAL_SERVER_ERROR,
    "service_unavailable": HTTPErrorCodes.SERVICE_UNAVAILABLE,
}

def get_http_error_code(error_type):
    """Obtiene código HTTP estandarizado para tipo de error."""
    return ERROR_MAPPING.get(error_type, HTTPErrorCodes.INTERNAL_SERVER_ERROR)

def create_error_response(error_type, message=None, details=None):
    """Crea respuesta de error estandarizada."""
    status_code = get_http_error_code(error_type)
    
    # Mensaje por defecto si no se proporciona
    if not message:
        message_map = {
            "validation": ErrorMessages.VALIDATION_FAILED,
            "authentication": ErrorMessages.UNAUTHORIZED,
            "authorization": ErrorMessages.FORBIDDEN,
            "not_found": ErrorMessages.NOT_FOUND,
            "conflict": ErrorMessages.CONFLICT,
            "rate_limit": "Límite de solicitudes excedido",
            "internal": ErrorMessages.INTERNAL_ERROR,
            "service_unavailable": ErrorMessages.SERVICE_UNAVAILABLE,
        }
        message = message_map.get(error_type, ErrorMessages.INTERNAL_ERROR)
    
    return APIResponse.error(
        message=message,
        status_code=status_code,
        error_code=error_type.upper(),
        details=details or {}
    )
