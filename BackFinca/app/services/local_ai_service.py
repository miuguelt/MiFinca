import os
import logging
import numpy as np
from datetime import datetime

# Intentar importar OpenVINO
try:
    import openvino as ov
    from optimum.intel.openvino import OVModelForFeatureExtraction
    from transformers import AutoTokenizer
    OPENVINO_AVAILABLE = True
except ImportError:
    OPENVINO_AVAILABLE = False

logger = logging.getLogger(__name__)

class LocalIntelligenceService:
    """
    Servicio de IA Local optimizado para Intel NPU usando OpenVINO.
    Permite indexación semántica y búsqueda local (RAG).
    """
    
    def __init__(self, model_id="BAAI/bge-small-en-v1.5"):
        self.model_id = model_id
        self.model = None
        self.tokenizer = None
        self.vector_store = []  # List of dicts: {"text": str, "vector": np.array, "metadata": dict}
        self.is_ready = False
        
        if OPENVINO_AVAILABLE:
            self._initialize_model()
        else:
            logger.warning("OpenVINO no disponible. LocalIntelligenceService operando en modo degradado.")

    def _initialize_model(self):
        try:
            logger.info("Cargando modelo %s...", self.model_id)
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_id)
            
            # Intentar cargar en NPU primero
            try:
                logger.info("Intentando cargar en NPU...")
                self.model = OVModelForFeatureExtraction.from_pretrained(
                    self.model_id, export=True, device="NPU"
                )
                device = "NPU"
            except Exception as e:
                logger.warning("Fallo al cargar en NPU: %s. Haciendo fallback a CPU.", e)
                self.model = OVModelForFeatureExtraction.from_pretrained(
                    self.model_id, export=True, device="CPU"
                )
                device = "CPU"
            
            self.is_ready = True
            logger.info("Modelo cargado exitosamente en %s", device)
        except Exception as e:
            logger.error("Error crítico inicializando modelo local: %s", e)
            self.is_ready = False

    def get_embeddings(self, text):
        """Genera vector de embeddings para un texto."""
        if not self.is_ready:
            return None
            
        inputs = self.tokenizer(text, padding=True, truncation=True, return_tensors="pt")
        outputs = self.model(**inputs)
        
        # Mean Pooling
        embeddings = outputs.last_hidden_state.mean(dim=1)
        return embeddings.detach().numpy()[0]

    def add_to_index(self, text, metadata=None):
        """Agrega un fragmento de texto al almacén de vectores local."""
        vector = self.get_embeddings(text)
        if vector is not None:
            self.vector_store.append({
                "text": text,
                "vector": vector,
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat()
            })
            return True
        return False

    def search(self, query, top_k=3):
        """Busca los fragmentos más similares a la consulta."""
        query_vector = self.get_embeddings(query)
        if query_vector is None or not self.vector_store:
            return []

        results = []
        for item in self.vector_store:
            # Similitud de coseno simple
            score = np.dot(query_vector, item["vector"]) / (
                np.linalg.norm(query_vector) * np.linalg.norm(item["vector"])
            )
            results.append((score, item))

        # Ordenar por score descendente
        results.sort(key=lambda x: x[0], reverse=True)
        return results[:top_k]

    def save_index(self, path=None):
        """Guarda el almacén de vectores en disco (Global por defecto)."""
        if path is None:
            path = "C:/Users/Miguel/.gemini/antigravity/brain/global_index.npy"
            
        # Asegurar que el directorio existe
        os.makedirs(os.path.dirname(path), exist_ok=True)
            
        try:
            np.save(path, self.vector_store)
            logger.info("Índice GLOBAL guardado en %s", path)
        except Exception as e:
            logger.error("Error guardando índice: %s", e)

    def load_index(self, path=None):
        """Carga el almacén de vectores desde disco (Global por defecto)."""
        if path is None:
            path = "C:/Users/Miguel/.gemini/antigravity/brain/global_index.npy"
            
        if os.path.exists(path):
            try:
                self.vector_store = np.load(path, allow_pickle=True).tolist()
                logger.info("Índice GLOBAL cargado con %d elementos", len(self.vector_store))
            except Exception as e:
                logger.error("Error cargando índice: %s", e)

