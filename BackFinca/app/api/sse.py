import logging
import time
import json
import threading
import queue
from flask import Response, request, current_app
from ..utils.response_handler import APIResponse

def init_sse_bus(app):
    logger = logging.getLogger(__name__)
    try:
        from ..utils.redis_bus import RedisEventBus, InMemoryEventBus
        redis_client = app.extensions.get('redis')
        
        if redis_client:
            app.extensions["event_bus"] = RedisEventBus(redis_client)
            logger.info("SSE Bus: Utilizando Redis (Escalable)")
        else:
            app.extensions["event_bus"] = InMemoryEventBus()
            if not app.debug:
                logger.warning(
                    "SSE Bus: Utilizando InMemory en producción. "
                    "Eventos SSE NO se propagan entre workers de Gunicorn. "
                    "Configurar REDIS_URL para corregir."
                )
            else:
                logger.info("SSE Bus: Utilizando Memoria (dev - sin Redis)")
            
        sse_ip_lock = threading.Lock()
        sse_ip_counts = {}
        sse_ip_cooldowns = {}
        app.extensions["sse_ip_lock"] = sse_ip_lock
        app.extensions["sse_ip_counts"] = sse_ip_counts
        app.extensions["sse_ip_cooldowns"] = sse_ip_cooldowns
    except Exception:
        logging.getLogger(__name__).exception('No se pudo inicializar event_bus')

def sse_events_handler():
    try:
        if request.method == 'HEAD':
            return APIResponse.success(message='SSE endpoint ready')

        bus = current_app.extensions.get("event_bus")
        if not bus:
            return APIResponse.error('Eventos no disponibles', status_code=503)
        
        def event_generator():
            q = bus.subscribe()
            try:
                # Enviar retry y ping inicial
                yield f"retry: 5000\n\n"
                yield f"data: {json.dumps({'endpoint':'system','action':'connected'})}\n\n"
                
                last_ping = time.time()
                while True:
                    try:
                        # Esperar evento con timeout para enviar pings
                        payload = q.get(timeout=25)
                        yield f"data: {payload}\n\n"
                        last_ping = time.time()
                    except queue.Empty:
                        # Enviar ping para mantener conexión viva
                        now = time.time()
                        if now - last_ping >= 25:
                            yield f"data: {json.dumps({'endpoint':'system','action':'ping'})}\n\n"
                            last_ping = now
            finally:
                bus.unsubscribe(q)

        return Response(
            event_generator(),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache, no-transform',
                'Connection': 'keep-alive',
                'X-Accel-Buffering': 'no',  # Deshabilitar buffering en Nginx
                'Access-Control-Allow-Origin': request.headers.get('Origin', '*')
            }
        )
    except Exception as e:
        logging.getLogger(__name__).error(f"SSE Error: {e}")
        return APIResponse.error('Error inicializando stream de eventos', status_code=500)
