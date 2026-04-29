"""
Sistema de credenciales de prueba automatizadas para testing.
"""

import os
from datetime import datetime
from flask import current_app
from app import db
from app.models import User, Role, Finca
from werkzeug.security import generate_password_hash
import logging

logger = logging.getLogger(__name__)

class TestCredentials:
    """Gestor de credenciales de prueba automatizadas."""
    
    def __init__(self):
        self.test_user_email = os.getenv('TEST_USER_EMAIL', 'test@villaluz.com')
        self.test_user_password = os.getenv('TEST_USER_PASSWORD', 'Test123456!')
        self.test_user_documento = os.getenv('TEST_USER_DOCUMENTO', '123456789')
        self.test_user_name = os.getenv('TEST_USER_NAME', 'Usuario Test')
        self.test_user_role = os.getenv('TEST_USER_ROLE', 'admin')
    
    def create_test_user_if_not_exists(self):
        """Crea usuario de prueba si no existe."""
        try:
            # Verificar si ya existe
            existing_user = User.query.filter_by(email=self.test_user_email).first()
            if existing_user:
                logger.info(f"Usuario de prueba ya existe: {self.test_user_email}")
                return {
                    'email': self.test_user_email,
                    'password': self.test_user_password,
                    'documento': self.test_user_documento,
                    'created': False
                }
            
            # Crear finca de prueba si no existe
            test_finca = Finca.query.filter_by(name='Finca Test Automatizado').first()
            if not test_finca:
                test_finca = Finca(
                    name='Finca Test Automatizado',
                    location='Ubicación Test',
                    description='Finca creada para pruebas automatizadas',
                    created_at=datetime.utcnow()
                )
                db.session.add(test_finca)
                db.session.flush()
                logger.info("Finca de prueba creada")
            
            # Obtener rol de prueba
            test_role = Role.query.filter_by(name=self.test_user_role).first()
            if not test_role:
                test_role = Role.query.first()  # Usar primer rol disponible
                if not test_role:
                    # Crear rol básico si no existe ninguno
                    test_role = Role(
                        name=self.test_user_role,
                        description='Rol de prueba automatizado'
                    )
                    db.session.add(test_role)
                    db.session.flush()
                    logger.info(f"Rol de prueba creado: {self.test_user_role}")
            
            # Crear usuario de prueba
            test_user = User(
                email=self.test_user_email,
                documento=self.test_user_documento,
                fullname=self.test_user_name,
                password_hash=generate_password_hash(self.test_user_password),
                role_id=test_role.id,
                finca_id=test_finca.id,
                is_active=True,
                created_at=datetime.utcnow()
            )
            
            db.session.add(test_user)
            db.session.commit()
            
            logger.info(f"Usuario de prueba creado: {self.test_user_email}")
            
            return {
                'email': self.test_user_email,
                'password': self.test_user_password,
                'documento': self.test_user_documento,
                'created': True,
                'user_id': test_user.id,
                'finca_id': test_finca.id
            }
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creando usuario de prueba: {str(e)}")
            raise
    
    def get_test_credentials(self):
        """Obtiene credenciales de prueba."""
        return {
            'email': self.test_user_email,
            'password': self.test_user_password,
            'documento': self.test_user_documento
        }
    
    def cleanup_test_data(self):
        """Limpia datos de prueba (solo en entorno de testing)."""
        if not current_app.config.get('TESTING', False):
            logger.warning("Cleanup solo permitido en entorno de testing")
            return False
        
        try:
            # Eliminar usuario de prueba
            test_user = User.query.filter_by(email=self.test_user_email).first()
            if test_user:
                db.session.delete(test_user)
                logger.info("Usuario de prueba eliminado")
            
            # Eliminar finca de prueba
            test_finca = Finca.query.filter_by(name='Finca Test Automatizado').first()
            if test_finca:
                db.session.delete(test_finca)
                logger.info("Finca de prueba eliminada")
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error limpiando datos de prueba: {str(e)}")
            return False

# Instancia global
test_credentials = TestCredentials()

def init_test_user():
    """Inicializa usuario de prueba al arrancar la aplicación."""
    try:
        if not current_app.config.get('TESTING', False):
            # Solo crear en desarrollo/producción si no existe
            result = test_credentials.create_test_user_if_not_exists()
            if result['created']:
                logger.info("Usuario de prueba creado para testing")
            return result
    except Exception as e:
        logger.warning(f"No se pudo inicializar usuario de prueba: {str(e)}")
        return None
