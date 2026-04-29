import json
import logging
from flask import current_app
from typing import Optional, Any

logger = logging.getLogger(__name__)

class EventService:
    """
    Servicio para centralizar el envío de eventos a través del EventBus.
    Soporta eventos de sistema y eventos dirigidos a usuarios.
    """
    
    @staticmethod
    def _get_bus():
        return current_app.extensions.get('event_bus')

    @classmethod
    def emit(cls, endpoint: str, action: str, record_id: Optional[Any] = None, data: Optional[dict] = None):
        """Emite un evento genérico al bus."""
        bus = cls._get_bus()
        if not bus:
            logger.warning("EventBus no configurado. El evento no se emitirá.")
            return

        payload = {
            "endpoint": endpoint,
            "action": action,
            "id": record_id,
            "data": data
        }
        
        # El bus actual solo tiene el método publish con firma (endpoint, action, record_id)
        # Por ahora lo llamamos así, pero ideally deberíamos actualizar el bus para aceptar el payload completo.
        # Como medida inmediata, pasamos la data como JSON string en el record_id o similar si es necesario,
        # pero es mejor actualizar el bus.
        
        try:
            # Intentamos llamar a un nuevo método 'publish_payload' si existe, si no fallback a publish
            if hasattr(bus, 'publish_payload'):
                bus.publish_payload(payload)
            else:
                bus.publish(endpoint, action, record_id)
        except Exception as e:
            logger.error(f"Error al emitir evento: {e}")

    @classmethod
    def emit_to_user(cls, user_id: int, event_type: str, data: dict):
        """Emite un evento dirigido a un usuario específico."""
        bus = cls._get_bus()
        if not bus:
            return

        payload = {
            "event": event_type,
            "recipient_id": user_id,
            "data": data
        }

        try:
            if hasattr(bus, 'publish_payload'):
                bus.publish_payload(payload)
            else:
                # Fallback: codificamos el evento en el campo action/id
                bus.publish(endpoint="user_notification", action=event_type, record_id=json.dumps(payload))
        except Exception as e:
            logger.error(f"Error al emitir evento a usuario {user_id}: {e}")
