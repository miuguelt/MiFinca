import sys
import os
import time
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Configuración de rutas
ROOT_DIR = "c:/Users/Miguel/Documents/Aplicaciones/4VillaLuz"
sys.path.append(os.path.join(ROOT_DIR, "BackFinca/app/services"))

from local_ai_service import LocalIntelligenceService

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("DevBrainWatchdog")

class KnowledgeUpdateHandler(FileSystemEventHandler):
    def __init__(self, service):
        self.service = service
        self.last_processed = {}

    def on_modified(self, event):
        if event.is_directory:
            return
        
        filename = event.src_path
        ext = os.path.splitext(filename)[1].lower()
        
        if ext in ['.py', '.md', '.tsx', '.json']:
            # Debounce: Evitar procesar el mismo archivo varias veces en 2 segundos
            now = time.time()
            if filename in self.last_processed and now - self.last_processed[filename] < 2:
                return
            
            self.last_processed[filename] = now
            self.process_change(filename)

    def process_change(self, filepath):
        try:
            logger.info(f"🔄 Cambio detectado en: {os.path.basename(filepath)}. Re-indexando...")
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Indexar fragmentos del archivo
            chunks = content.split('\n\n')
            for chunk in chunks:
                if len(chunk.strip()) > 50:
                    self.service.add_to_index(chunk, metadata={"source": filepath, "updated_at": time.time()})
            
            # Persistir índice
            self.service.save_index()
            logger.info(f"✅ Cerebro actualizado con {len(chunks)} fragmentos de {os.path.basename(filepath)}")
        except Exception as e:
            logger.error(f"❌ Error procesando {filepath}: {e}")

def main():
    logger.info("🚀 Iniciando Agente de Vigilancia GLOBAL DevBrain...")
    service = LocalIntelligenceService()
    service.load_index() # Cargar índice existente
    
    event_handler = KnowledgeUpdateHandler(service)
    observer = Observer()
    
    # Monitorizar toda la carpeta de Aplicaciones de forma recursiva
    if os.path.exists(GLOBAL_APPS_DIR):
        observer.schedule(event_handler, GLOBAL_APPS_DIR, recursive=True)
        logger.info(f"👀 Vigilancia GLOBAL activa en: {GLOBAL_APPS_DIR}")

    observer.start()
    logger.info("💯 Sistema de vigilancia activo. Presiona Ctrl+C para detener.")
    
    try:
        while True:
            time.sleep(5)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("🛑 Vigilancia detenida.")
    
    observer.join()

if __name__ == "__main__":
    main()
