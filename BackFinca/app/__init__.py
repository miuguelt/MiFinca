import os
import sys
import logging
import time
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

# Importar configuraciones
from config import config

# Importar extensiones centralizadas
from app.extensions import db, jwt, migrate, cache, init_extensions
from app.utils.logging_config import configure_logging
from app.utils.request_hooks import register_request_hooks

def create_app(config_name='development'):
    # Detectar si estamos en un test de pytest
    try:
        if config_name != 'testing' and ('PYTEST_CURRENT_TEST' in os.environ or 'pytest' in sys.modules):
            config_name = 'testing'
    except Exception:
        pass

    app = Flask(__name__)
    app.config['START_TIME'] = time.time()
    app.url_map.strict_slashes = False

    # ProxyFix para entornos con balanceadores
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

    # Configuración de la app
    app_config = config.get(config_name, 'default')
    app.config.from_object(app_config)
    app.config['CONFIG_NAME'] = config_name

    # Configurar el logging
    configure_logging(app)
    logger = logging.getLogger(__name__)
    logger.info(f"Iniciando App Flask en modo: {config_name}")

    # Configurar Encoders JSON y Enums
    from app.utils.enum_registry import EnumJSONEncoder, register_application_enums
    register_application_enums()
    app.json_encoder = EnumJSONEncoder

    # Inicializar Sentry (solo en producción/staging)
    _init_sentry(app, config_name, logger)

    # Inicializar Extensiones (DB, JWT, Cache, Compress, Migrate)
    init_extensions(app)

    # Registrar Hooks de Request (CORS, JSON Force, Token Injection)
    register_request_hooks(app)

    # Optimizaciones y Middlewares
    from app.utils.db_optimization import init_db_optimizations
    from app.utils.cors_setup import init_cors
    from app.utils.jwt_handlers import configure_jwt_handlers
    from app.utils.security_logger import setup_security_logging
    from app.utils.error_handlers import register_error_handlers
    from app.middleware import register_middleware
    from app.utils.security_middleware import init_security_middlewares
    from app.utils.db_protector import init_db_protector
    from app.celery_ext import init_celery

    init_db_optimizations(app)
    init_cors(app, logger)
    configure_jwt_handlers(jwt)
    setup_security_logging(app)
    register_error_handlers(app)
    register_middleware(app)
    init_security_middlewares(app)
    init_db_protector(app, db)
    init_celery(app)

    # Rate limiter
    if app.config.get('RATE_LIMIT_ENABLED', True):
        from app.utils.rate_limiter import init_rate_limiter
        limiter = init_rate_limiter(app)
    else:
        limiter = None

    # Registrar API v1 (Modularizada)
    from app.api import register_api
    register_api(app, limiter=limiter)

    return app

def _init_sentry(app, config_name, logger):
    _sentry_dsn = os.getenv('SENTRY_DSN')
    if _sentry_dsn and config_name != 'testing':
        try:
            import sentry_sdk
            from sentry_sdk.integrations.flask import FlaskIntegration
            from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
            sentry_sdk.init(
                dsn=_sentry_dsn,
                integrations=[FlaskIntegration(), SqlalchemyIntegration()],
                traces_sample_rate=float(os.getenv('SENTRY_TRACES_SAMPLE_RATE', '0.05')),
                environment=config_name,
                release=os.getenv('APP_VERSION', 'unknown'),
            )
            logger.info('Sentry inicializado')
        except Exception as e:
            logger.warning(f'No se pudo inicializar Sentry: {e}')
