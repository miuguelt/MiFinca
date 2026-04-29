"""
Configuración compartida para pytest.

IMPORTANTE: los os.environ.setdefault deben ejecutarse antes de cualquier
import de la app porque config.py valida JWT_SECRET_KEY y
SQLALCHEMY_DATABASE_URI al definir la clase Config.
"""
import os

os.environ.setdefault("FLASK_ENV", "testing")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "test-secret-key-for-villaluz-testing-only-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
)
os.environ.setdefault("SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")

import pytest
from flask_jwt_extended import create_access_token
from werkzeug.security import generate_password_hash

from app import create_app, db as _db
from app.models.finca import Finca, FarmType
from app.models.user import User, Role, ApprovalStatus


# ---------------------------------------------------------------------------
# App y DB — session-scoped para velocidad
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def app():
    """Instancia Flask configurada para testing. Contexto activo durante toda la sesión."""
    application = create_app("testing")
    ctx = application.app_context()
    ctx.push()
    _db.create_all()
    yield application
    _db.session.remove()
    _db.drop_all()
    ctx.pop()


@pytest.fixture
def client(app):
    """Test client con cookies deshabilitadas (usamos Bearer header en testing)."""
    return app.test_client()


# ---------------------------------------------------------------------------
# Finca base reutilizable (session-scoped, se crea una vez)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def finca_id(app):
    """Finca de prueba que existe durante toda la sesión."""
    existing = Finca.query.filter_by(name="__pytest_finca__").first()
    if existing:
        return existing.id
    finca = Finca.create(name="__pytest_finca__", type=FarmType.Educativa, is_active=True)
    _db.session.commit()
    return finca.id


# ---------------------------------------------------------------------------
# Helper: generar Authorization header con JWT para cualquier rol
# ---------------------------------------------------------------------------

def make_auth_headers(role: str, finca_id_val: int, finca_type: str = "Educativa", user_id: int = 9000) -> dict:
    """
    Crea un header `Authorization: Bearer <token>` con los claims del rol indicado.
    Debe llamarse con el app context activo (siempre que se use dentro de un test
    que recibió el fixture `app`).
    """
    token = create_access_token(
        identity=str(user_id),
        additional_claims={
            "id": user_id,
            "identification": user_id,
            "role": role,
            "fullname": f"Test {role}",
            "finca_id": finca_id_val,
            "finca_type": finca_type,
        },
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def token_for(finca_id):
    """Fixture que retorna la función make_auth_headers con finca_id ya inyectado."""
    def _make(role: str, finca_type: str = "Educativa", user_id: int = 9000) -> dict:
        return make_auth_headers(role, finca_id, finca_type, user_id)
    return _make


# ---------------------------------------------------------------------------
# Usuario de prueba para tests de auth (function-scoped, limpia después)
# ---------------------------------------------------------------------------

@pytest.fixture
def test_user(app, finca_id):
    """Crea un usuario activo y aprobado; lo elimina al terminar el test."""
    user = User(
        identification=777000001,
        fullname="Usuario Pytest",
        email="pytest@test.villaluz",
        phone="3009990001",
        password=generate_password_hash("TestPass123!"),
        role=Role.Administrador,
        status=True,
        approval_status=ApprovalStatus.Approved,
        finca_id=finca_id,
    )
    _db.session.add(user)
    _db.session.commit()

    yield {"identification": 777000001, "password": "TestPass123!", "id": user.id}

    _db.session.delete(user)
    _db.session.commit()


@pytest.fixture
def inactive_user(app, finca_id):
    """Usuario inactivo para test de login denegado."""
    user = User(
        identification=777000002,
        fullname="Usuario Inactivo",
        email="inactive@test.villaluz",
        phone="3009990002",
        password=generate_password_hash("TestPass123!"),
        role=Role.Aprendiz,
        status=False,
        approval_status=ApprovalStatus.Approved,
        finca_id=finca_id,
    )
    _db.session.add(user)
    _db.session.commit()

    yield {"identification": 777000002, "password": "TestPass123!"}

    _db.session.delete(user)
    _db.session.commit()


@pytest.fixture
def pending_user(app, finca_id):
    """Usuario con aprobación pendiente."""
    user = User(
        identification=777000003,
        fullname="Usuario Pendiente",
        email="pending@test.villaluz",
        phone="3009990003",
        password=generate_password_hash("TestPass123!"),
        role=Role.Aprendiz,
        status=True,
        approval_status=ApprovalStatus.Pending,
        finca_id=finca_id,
    )
    _db.session.add(user)
    _db.session.commit()

    yield {"identification": 777000003, "password": "TestPass123!"}

    _db.session.delete(user)
    _db.session.commit()
