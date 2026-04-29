"""
Configuración VAPID para Web Push
=================================

VAPID (Voluntary Application Server Identification) es el estándar
para autenticar servidores de aplicaciones en Web Push.

Este archivo gestiona las claves VAPID para enviar notificaciones push.

Uso:
    from app.utils.vapid_config import get_vapid_keys, generate_vapid_keys

    # Obtener claves existentes o generar nuevas
    keys = get_vapid_keys()

    # Generar nuevas claves (solo si es necesario rotar)
    new_keys = generate_vapid_keys()
"""

import os
import base64
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

# Nombres de variables de entorno
VAPID_PUBLIC_KEY_ENV = 'VAPID_PUBLIC_KEY'
VAPID_PRIVATE_KEY_ENV = 'VAPID_PRIVATE_KEY'
VAPID_CLAIMS_SUB_ENV = 'VAPID_CLAIMS_SUB'  # Email del contacto


def get_vapid_keys() -> Dict[str, str]:
    """
    Obtener las claves VAPID desde variables de entorno.

    Si no existen, genera nuevas claves automáticamente.

    Returns:
        Dict con 'public_key', 'private_key', 'claims_sub'
    """
    public_key = os.environ.get(VAPID_PUBLIC_KEY_ENV)
    private_key = os.environ.get(VAPID_PRIVATE_KEY_ENV)
    claims_sub = os.environ.get(VAPID_CLAIMS_SUB_ENV, 'mailto:admin@fincavillaluz.com')

    if not public_key or not private_key:
        logger.warning('Claves VAPID no configuradas. Las notificaciones push no funcionarán.')
        logger.info('Para configurar VAPID, establece las variables de entorno:')
        logger.info(f'  {VAPID_PUBLIC_KEY_ENV}=tu_clave_publica')
        logger.info(f'  {VAPID_PRIVATE_KEY_ENV}=tu_clave_privada')

    return {
        'public_key': public_key or '',
        'private_key': private_key or '',
        'claims_sub': claims_sub,
    }


def generate_vapid_keys() -> Dict[str, str]:
    """
    Generar nuevas claves VAPID usando py-vapid.

    Esto requiere la librería py-vapid:
        pip install py-vapid

    Returns:
        Dict con las nuevas claves
    """
    try:
        from py_vapid import Vapid

        # Generar nuevo par de claves
        vapid = Vapid()
        vapid.generate_keys()

        # Exportar claves
        private_key = vapid.private_key()
        public_key = vapid.public_key()

        # Convertir a formato base64 URL-safe
        private_key_b64 = base64.urlsafe_b64encode(private_key).decode('utf-8').rstrip('=')
        public_key_b64 = base64.urlsafe_b64encode(public_key).decode('utf-8').rstrip('=')

        logger.info('Nuevas claves VAPID generadas')

        return {
            'public_key': public_key_b64,
            'private_key': private_key_b64,
            'claims_sub': 'mailto:admin@fincavillaluz.com',
        }

    except ImportError:
        logger.error('py-vapid no está instalado. Ejecuta: pip install py-vapid')
        raise RuntimeError('py-vapid no está instalado')


def save_vapid_keys_to_env(keys: Dict[str, str]):
    """
    Guardar claves VAPID en variables de entorno (solo para sesión actual).

    Para persistencia permanente, agregar al archivo .env
    """
    os.environ[VAPID_PUBLIC_KEY_ENV] = keys['public_key']
    os.environ[VAPID_PRIVATE_KEY_ENV] = keys['private_key']
    os.environ[VAPID_CLAIMS_SUB_ENV] = keys['claims_sub']
    logger.info('Claves VAPID configuradas en entorno')


def print_vapid_setup_instructions():
    """
    Imprimir instrucciones para configurar VAPID.
    """
    print("""
=== Configuración VAPID para Web Push ===

1. Generar claves VAPID:
   pip install py-vapid
   python -c "from vapid import Vapid; v = Vapid(); v.generate_keys(); print('Public:', v.public_key()); print('Private:', v.private_key())"

2. O usar openssl:
   openssl ecparam -genkey -name prime256v1 -noout -out vapid_private.pem
   openssl ec -in vapid_private.pem -pubout -out vapid_public.pem

3. Configurar en .env:
   VAPID_PUBLIC_KEY=tu_clave_publica_base64
   VAPID_PRIVATE_KEY=tu_clave_privada_base64
   VAPID_CLAIMS_SUB=mailto:admin@fincavillaluz.com

4. La clave pública debe usarse en el frontend para suscribirse:
   navigator.serviceWorker.pushManager.subscribe({
     userVisibleOnly: true,
     applicationServerKey: urlBase64ToUint8Array(VAPID_PUBLIC_KEY)
   })

=========================================
""")


# Verificar configuración al importar
_vapid_keys = get_vapid_keys()
if not _vapid_keys['public_key'] or not _vapid_keys['private_key']:
    logger.warning('=' * 60)
    logger.warning('CONFIGURACIÓN VAPID INCOMPLETA')
    logger.warning('Las notificaciones push no funcionarán hasta que configures VAPID_KEYS')
    logger.warning('Ver: app/utils/vapid_config.py para instrucciones')
    logger.warning('=' * 60)
