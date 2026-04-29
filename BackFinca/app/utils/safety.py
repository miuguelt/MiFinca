import logging
import time

logger = logging.getLogger(__name__)

def safe_loop(iterable, max_iterations=5000, timeout_seconds=30):
    """
    Un iterador seguro que garantiza que un bucle no se vuelva infinito.
    
    Uso:
    for item, i in safe_loop(mi_lista):
        ...
    """
    start_time = time.time()
    count = 0
    
    for item in iterable:
        count += 1
        
        # Protector por cantidad de vueltas
        if count > max_iterations:
            logger.error(f"🛡️ SEGURIDAD: Bucle abortado por exceder {max_iterations} iteraciones.")
            break
            
        # Protector por tiempo transcurrido
        if count % 100 == 0: # Comprobar tiempo cada 100 iteraciones para no penalizar performance
            if time.time() - start_time > timeout_seconds:
                logger.error(f"🛡️ SEGURIDAD: Bucle abortado por exceder {timeout_seconds} segundos.")
                break
                
        yield item, count

def check_timeout(start_time, limit=10):
    """Lanza una excepción si se ha superado el tiempo límite."""
    if time.time() - start_time > limit:
        raise TimeoutError(f"Proceso abortado tras {limit} segundos para proteger el servidor.")
