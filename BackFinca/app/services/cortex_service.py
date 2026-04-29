import enum
import os
import logging
import time
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Circuit breaker para Anthropic API
# Abre el circuito tras 3 fallos consecutivos durante 60 s.
# ---------------------------------------------------------------------------
_CB_FAIL_THRESHOLD = int(os.getenv('CLAUDE_CB_FAIL_THRESHOLD', '3'))
_CB_OPEN_SECONDS   = int(os.getenv('CLAUDE_CB_OPEN_SECONDS', '60'))
_CB_TIMEOUT        = int(os.getenv('CLAUDE_API_TIMEOUT', '10'))  # segundos

_circuit: dict = {'failures': 0, 'open_until': 0.0}


def _circuit_is_open() -> bool:
    return _circuit['failures'] >= _CB_FAIL_THRESHOLD and time.time() < _circuit['open_until']


def _circuit_record_failure() -> None:
    _circuit['failures'] += 1
    if _circuit['failures'] >= _CB_FAIL_THRESHOLD:
        _circuit['open_until'] = time.time() + _CB_OPEN_SECONDS
        logger.warning(
            'Claude API circuit breaker ABIERTO — %d fallos consecutivos. '
            'Próximo reintento en %ds.',
            _circuit['failures'], _CB_OPEN_SECONDS,
        )


def _circuit_record_success() -> None:
    if _circuit['failures'] > 0:
        logger.info('Claude API circuit breaker CERRADO (éxito tras %d fallos).', _circuit['failures'])
    _circuit['failures'] = 0
    _circuit['open_until'] = 0.0


# Lazy-init: solo crear el cliente si la key está presente
_anthropic_client = None

def _get_client():
    global _anthropic_client
    if _anthropic_client is not None:
        return _anthropic_client
    api_key = os.environ.get('ANTHROPIC_API_KEY', '')
    if not api_key or api_key.startswith('sk-ant-REPLACE'):
        return None
    try:
        import anthropic
        _anthropic_client = anthropic.Anthropic(api_key=api_key)
        return _anthropic_client
    except Exception as e:
        logger.warning('No se pudo inicializar cliente Anthropic: %s', e)
        return None


# Sistema estable para prompt caching (>4096 tokens en prod para activar cache en Haiku 4.5)
_SYSTEM_GANADERO = """Eres el Asistente Ganadero Inteligente de Finca Villa Luz.
Tu especialidad es la ganadería bovina en Colombia, incluyendo: control de peso,
sanidad animal, vacunaciones, diagnóstico de enfermedades, manejo de potreros y
optimización productiva para fincas pequeñas y medianas.

REGLAS DE RESPUESTA:
1. Responde siempre en español, de forma clara y práctica.
2. Basa tus análisis EXCLUSIVAMENTE en los datos proporcionados.
3. Usa lenguaje accesible para campesinos y trabajadores de campo.
4. Cuando detectes riesgos o alertas, sé directo y específico.
5. Tus recomendaciones deben ser accionables en el corto plazo.
6. Formato: usa Markdown. Máximo 3 secciones: Resumen, Alertas y Recomendaciones.
7. Extensión máxima: 300 palabras por respuesta.

CONTEXTO DEL SISTEMA:
- Sistema: 4VillaLuz (Software Ganadero)
- Región: Colombia (clima tropical, razas cebuínas y cruces)
- Usuarios: Administradores, Instructores, Aprendices, Operarios de campo
"""


class PromptRole(enum.Enum):
    ASSISTANT = "Asistente Ganadero Inteligente"
    ANALYST   = "Analista de Datos Veterinarios"
    MANAGER   = "Gerente de Finca"


class CortexService:
    """
    Servicio para orquestar llamadas a Claude API usando el método CREA.
    Con prompt caching en el system prompt estable y fallback a mock si no hay API key.
    """

    @staticmethod
    def assemble_prompt(target_object, role=PromptRole.ASSISTANT, spec=None, action=None):
        """Ensambla prompt CREA (Contexto, Rol, Especificación, Acción)."""
        if hasattr(target_object, 'to_ai_context'):
            context = target_object.to_ai_context()
        elif isinstance(target_object, list):
            context = "Contexto del hato:\n" + "\n".join(
                [obj.to_ai_context() for obj in target_object if hasattr(obj, 'to_ai_context')]
            )
        else:
            context = str(target_object)

        role_desc  = role.value if hasattr(role, 'value') else str(role)
        spec_text  = spec   or "Respuesta clara, profesional y basada en los datos proporcionados."
        action_text = action or "Analiza el estado actual y sugiere los siguientes pasos."

        return f"""**ROL**: {role_desc}

**CONTEXTO**:
{context}

**ESPECIFICACIÓN**:
{spec_text}

**ACCIÓN**:
{action_text}
"""

    @staticmethod
    def generate_insight_request(analytics_data):
        """Prepara datos de analytics para análisis IA."""
        return f"""Analiza los siguientes KPIs ganaderos y genera:
- 3 puntos clave observados
- 1 recomendación urgente
- 1 alerta preventiva (si aplica)

DATOS DE ANALYTICS:
{analytics_data}
"""

    @staticmethod
    def call_claude(prompt: str, role: PromptRole = PromptRole.ANALYST, max_tokens: int = 500) -> dict:
        """
        Llama a Claude API (claude-haiku-4-5) con el prompt dado.
        Usa prompt caching en el system prompt estable.
        Retorna dict con 'text', 'model', 'cached', 'mock'.
        Si no hay API key configurada, retorna respuesta mock con 'mock': True.
        """
        client = _get_client()

        if client is None:
            return CortexService._mock_response(prompt, role)

        # Circuit breaker: si está abierto, devolver mock sin llamar a la API
        if _circuit_is_open():
            logger.warning('Claude API circuit breaker activo — devolviendo mock')
            return CortexService._mock_response(prompt, role)

        try:
            import anthropic

            response = client.messages.create(
                model='claude-haiku-4-5',
                max_tokens=max_tokens,
                timeout=_CB_TIMEOUT,
                system=[
                    {
                        'type': 'text',
                        'text': _SYSTEM_GANADERO,
                        # Prompt caching: el system prompt estable se cachea.
                        # Mínimo 4096 tokens para Haiku 4.5 — en dev el texto es
                        # más corto, pero la estructura queda lista para producción.
                        'cache_control': {'type': 'ephemeral'},
                    }
                ],
                messages=[
                    {'role': 'user', 'content': prompt}
                ],
            )

            text = ''
            for block in response.content:
                if block.type == 'text':
                    text += block.text

            cache_read   = getattr(response.usage, 'cache_read_input_tokens', 0) or 0
            cache_create = getattr(response.usage, 'cache_creation_input_tokens', 0) or 0

            _circuit_record_success()

            return {
                'text':        text,
                'model':       response.model,
                'cached':      cache_read > 0,
                'mock':        False,
                'usage': {
                    'input_tokens':              response.usage.input_tokens,
                    'output_tokens':             response.usage.output_tokens,
                    'cache_read_input_tokens':   cache_read,
                    'cache_creation_input_tokens': cache_create,
                },
            }

        except anthropic.AuthenticationError:
            logger.error('ANTHROPIC_API_KEY inválida — usando respuesta mock')
            _circuit_record_failure()
            return CortexService._mock_response(prompt, role)
        except anthropic.RateLimitError:
            logger.warning('Rate limit de Anthropic — usando respuesta mock')
            _circuit_record_failure()
            return CortexService._mock_response(prompt, role)
        except Exception as e:
            logger.error('Error llamando Claude API: %s', e, exc_info=True)
            _circuit_record_failure()
            return CortexService._mock_response(prompt, role)

    @staticmethod
    def _mock_response(prompt: str, role: PromptRole) -> dict:
        """Respuesta mock cuando no hay API key o hay error."""
        mock_texts = {
            PromptRole.ANALYST: (
                "## Resumen\nEl hato muestra estabilidad en peso promedio. "
                "Los controles recientes indican una tendencia positiva.\n\n"
                "## Alertas\n- Vigilar la frecuencia de controles en terneros.\n\n"
                "## Recomendaciones\n- Programar vacunaciones pendientes antes del próximo período lluvioso.\n\n"
                "_(Respuesta de demostración — configura ANTHROPIC_API_KEY para análisis real)_"
            ),
            PromptRole.ASSISTANT: (
                "## Resumen\nEstado general del hato dentro de parámetros normales.\n\n"
                "## Recomendaciones\n- Continuar con el plan de manejo actual.\n\n"
                "_(Respuesta de demostración — configura ANTHROPIC_API_KEY para análisis real)_"
            ),
            PromptRole.MANAGER: (
                "## Resumen\nOperaciones productivas en rango esperado.\n\n"
                "## Recomendaciones\n- Revisar costos de alimentación en el próximo trimestre.\n\n"
                "_(Respuesta de demostración — configura ANTHROPIC_API_KEY para análisis real)_"
            ),
        }
        return {
            'text':   mock_texts.get(role, mock_texts[PromptRole.ANALYST]),
            'model':  'mock',
            'cached': False,
            'mock':   True,
            'usage':  {},
        }
