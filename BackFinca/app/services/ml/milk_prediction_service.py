"""
Servicio de Machine Learning para Predicción de Producción Láctea
=================================================================

Implementa modelos de ML para:
- Predicción de producción futura
- Detección de anomalías
- Recomendaciones de optimización

Autor: DevBrain System
Fecha: 2026-04-29
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import mean_absolute_error, r2_score
import logging

logger = logging.getLogger(__name__)


class MilkProductionPredictor:
    """
    Predictor de producción láctea usando regresión polinomial.
    
    Features:
    - Tendencia histórica (7, 14, 30 días)
    - Estacionalidad (día de la semana, mes)
    - Animal ID (para patrones individuales)
    """
    
    def __init__(self, degree: int = 2):
        self.degree = degree
        self.model = LinearRegression()
        self.poly_features = PolynomialFeatures(degree=degree, include_bias=False)
        self.is_fitted = False
        self.metrics = {}
        
    def _extract_features(self, data: List[Dict]) -> np.ndarray:
        """Extraer features de los datos históricos"""
        features = []
        
        for record in data:
            date = pd.to_datetime(record['date'])
            
            # Features temporales
            day_of_week = date.dayofweek
            month = date.month
            day_of_year = date.dayofyear
            
            # Features cíclicas (para capturar estacionalidad)
            day_sin = np.sin(2 * np.pi * day_of_year / 365.25)
            day_cos = np.cos(2 * np.pi * day_of_year / 365.25)
            
            # Features numéricas
            liters = record.get('liters', 0)
            session_am = 1 if record.get('session') == 'AM' else 0
            session_pm = 1 if record.get('session') == 'PM' else 0
            
            features.append([
                day_of_week,
                month,
                day_of_year,
                day_sin,
                day_cos,
                liters,
                session_am,
                session_pm
            ])
            
        return np.array(features)
    
    def fit(self, historical_data: List[Dict]) -> 'MilkProductionPredictor':
        """
        Entrenar el modelo con datos históricos.
        
        Args:
            historical_data: Lista de dicts con {'date', 'liters', 'session', 'animal_id'}
            
        Returns:
            self para method chaining
        """
        if len(historical_data) < 14:
            logger.warning(f"Datos insuficientes: {len(historical_data)} registros. Mínimo recomendado: 14")
            
        try:
            X = self._extract_features(historical_data)
            y = np.array([r['liters'] for r in historical_data])
            
            # Transformar features polinómicas
            X_poly = self.poly_features.fit_transform(X)
            
            # Entrenar modelo
            self.model.fit(X_poly, y)
            self.is_fitted = True
            
            # Calcular métricas
            y_pred = self.model.predict(X_poly)
            self.metrics = {
                'mae': mean_absolute_error(y, y_pred),
                'r2': r2_score(y, y_pred),
                'samples': len(historical_data),
                'degree': self.degree
            }
            
            logger.info(f"Modelo entrenado - MAE: {self.metrics['mae']:.2f}, R²: {self.metrics['r2']:.3f}")
            
        except Exception as e:
            logger.error(f"Error entrenando modelo: {e}")
            raise
            
        return self
    
    def predict_next_days(self, days: int = 7, session: str = 'AM') -> List[Dict]:
        """
        Predecir producción para los próximos días.
        
        Args:
            days: Número de días a predecir
            session: 'AM' o 'PM'
            
        Returns:
            Lista de predicciones con fecha y litros estimados
        """
        if not self.is_fitted:
            raise ValueError("El modelo debe ser entrenado antes de predecir")
            
        predictions = []
        base_date = datetime.now()
        
        for i in range(days):
            future_date = base_date + timedelta(days=i)
            
            # Crear features para fecha futura
            features = np.array([[
                future_date.dayofweek,
                future_date.month,
                future_date.timetuple().tm_yday,
                np.sin(2 * np.pi * future_date.timetuple().tm_yday / 365.25),
                np.cos(2 * np.pi * future_date.timetuple().tm_yday / 365.25),
                0,  # liters (no disponible para futuro)
                1 if session == 'AM' else 0,
                1 if session == 'PM' else 0
            ]])
            
            # Transformar y predecir
            features_poly = self.poly_features.transform(features)
            predicted_liters = max(0, self.model.predict(features_poly)[0])
            
            # Calcular intervalo de confianza (±10% del MAE)
            uncertainty = self.metrics.get('mae', 2.0)
            
            predictions.append({
                'date': future_date.strftime('%Y-%m-%d'),
                'session': session,
                'predicted_liters': round(predicted_liters, 2),
                'confidence_lower': round(max(0, predicted_liters - uncertainty), 2),
                'confidence_upper': round(predicted_liters + uncertainty, 2),
                'confidence': 'high' if uncertainty < 3 else 'medium' if uncertainty < 5 else 'low'
            })
            
        return predictions
    
    def get_trend_analysis(self) -> Dict:
        """Análisis de tendencias del modelo"""
        if not self.is_fitted:
            return {'error': 'Modelo no entrenado'}
            
        return {
            'model_type': 'Polynomial Regression',
            'degree': self.degree,
            'metrics': self.metrics,
            'recommendation': self._generate_recommendation()
        }
    
    def _generate_recommendation(self) -> str:
        """Generar recomendación basada en métricas"""
        if self.metrics.get('r2', 0) > 0.8:
            return "El modelo tiene alta precisión. Las predicciones son confiables."
        elif self.metrics.get('r2', 0) > 0.6:
            return "El modelo tiene precisión moderada. Considerar más datos históricos."
        else:
            return "El modelo tiene baja precisión. Se recomienda revisar los datos de entrada."


class AnomalyDetector:
    """
    Detector de anomalías en producción láctea.
    
    Usa método estadístico (Z-score) para detectar valores atípicos.
    """
    
    def __init__(self, threshold: float = 2.5):
        self.threshold = threshold
        self.mean = None
        self.std = None
        
    def fit(self, historical_data: List[Dict]) -> 'AnomalyDetector':
        """Calcular estadísticas base"""
        values = [r['liters'] for r in historical_data]
        self.mean = np.mean(values)
        self.std = np.std(values)
        return self
    
    def detect(self, data_point: Dict) -> Dict:
        """
        Detectar si un punto de datos es anómalo.
        
        Returns:
            Dict con resultado de detección
        """
        if self.mean is None or self.std is None:
            raise ValueError("Detector debe ser entrenado primero")
            
        liters = data_point.get('liters', 0)
        z_score = (liters - self.mean) / self.std if self.std > 0 else 0
        
        is_anomaly = abs(z_score) > self.threshold
        
        return {
            'date': data_point.get('date'),
            'liters': liters,
            'is_anomaly': is_anomaly,
            'z_score': round(z_score, 2),
            'severity': 'high' if abs(z_score) > 3.5 else 'medium' if abs(z_score) > 2.5 else 'low',
            'expected_range': [
                round(self.mean - self.threshold * self.std, 2),
                round(self.mean + self.threshold * self.std, 2)
            ],
            'explanation': self._explain_anomaly(z_score, liters)
        }
    
    def _explain_anomaly(self, z_score: float, liters: float) -> str:
        """Generar explicación de la anomalía"""
        if abs(z_score) <= self.threshold:
            return "Producción dentro del rango normal"
        
        direction = "superior" if z_score > 0 else "inferior"
        percentage = abs((liters - self.mean) / self.mean * 100) if self.mean > 0 else 0
        
        return f"Producción {percentage:.1f}% {direction} al promedio. Posible causa: cambio en alimentación, estrés o enfermedad."


class ProductionOptimizer:
    """
    Optimizador de producción basado en ML.
    
    Recomienda horarios óptimos de ordeño y ajustes.
    """
    
    def analyze_optimal_times(self, historical_data: List[Dict]) -> Dict:
        """
        Analizar horarios óptimos de producción.
        
        Returns:
            Recomendaciones de horarios
        """
        df = pd.DataFrame(historical_data)
        
        if df.empty:
            return {'error': 'No hay datos suficientes'}
            
        # Agrupar por sesión
        am_data = df[df['session'] == 'AM']
        pm_data = df[df['session'] == 'PM']
        
        am_avg = am_data['liters'].mean() if not am_data.empty else 0
        pm_avg = pm_data['liters'].mean() if not pm_data.empty else 0
        
        # Análisis por día de la semana
        df['date'] = pd.to_datetime(df['date'])
        df['day_of_week'] = df['date'].dt.day_name()
        daily_avg = df.groupby('day_of_week')['liters'].mean().to_dict()
        
        best_day = max(daily_avg, key=daily_avg.get) if daily_avg else 'N/A'
        worst_day = min(daily_avg, key=daily_avg.get) if daily_avg else 'N/A'
        
        return {
            'am_average': round(am_avg, 2),
            'pm_average': round(pm_avg, 2),
            'best_session': 'AM' if am_avg > pm_avg else 'PM',
            'best_day': best_day,
            'worst_day': worst_day,
            'daily_averages': {k: round(v, 2) for k, v in daily_avg.items()},
            'recommendations': self._generate_optimization_recommendations(
                am_avg, pm_avg, best_day, worst_day
            )
        }
    
    def _generate_optimization_recommendations(self, am_avg: float, pm_avg: float, 
                                               best_day: str, worst_day: str) -> List[str]:
        """Generar lista de recomendaciones"""
        recommendations = []
        
        if abs(am_avg - pm_avg) > 3:
            better = "mañana" if am_avg > pm_avg else "tarde"
            recommendations.append(
                f"Las sesiones de {better} tienen mejor producción. "
                f"Considerar ajustar horarios de alimentación antes del ordeño {better}."
            )
            
        if best_day and worst_day and best_day != worst_day:
            recommendations.append(
                f"{best_day} muestra la mejor producción semanal. "
                f"Revisar qué condiciones especiales existen ese día."
            )
            
        recommendations.append(
            "Monitorear temperatura y humedad durante el ordeño. "
            "Condiciones extremas pueden reducir producción hasta 15%."
        )
        
        return recommendations


# Factory para crear servicios ML
class MLServiceFactory:
    """Factory para instanciar servicios de ML"""
    
    @staticmethod
    def create_predictor(degree: int = 2) -> MilkProductionPredictor:
        return MilkProductionPredictor(degree=degree)
    
    @staticmethod
    def create_anomaly_detector(threshold: float = 2.5) -> AnomalyDetector:
        return AnomalyDetector(threshold=threshold)
    
    @staticmethod
    def create_optimizer() -> ProductionOptimizer:
        return ProductionOptimizer()


# Funciones de utilidad para API
def predict_animal_production(animal_id: int, days: int = 7, 
                               historical_data: List[Dict] = None) -> Dict:
    """
    Función de conveniencia para predecir producción de un animal.
    
    Args:
        animal_id: ID del animal
        days: Días a predecir
        historical_data: Datos históricos (opcional, si no se usa se obtienen de DB)
        
    Returns:
        Dict con predicciones y metadatos
    """
    from app.models import MilkProduction
    
    if historical_data is None:
        # Obtener datos de la base de datos
        records = MilkProduction.query.filter_by(animal_id=animal_id).order_by(
            MilkProduction.date.desc()
        ).limit(30).all()
        
        historical_data = [
            {
                'date': r.date.isoformat(),
                'liters': r.liters,
                'session': r.session,
                'animal_id': r.animal_id
            }
            for r in records
        ]
    
    if len(historical_data) < 7:
        return {
            'error': 'Datos insuficientes',
            'message': f'Se requieren al menos 7 registros. Actual: {len(historical_data)}',
            'predictions': []
        }
    
    # Crear y entrenar predictor
    predictor = MLServiceFactory.create_predictor(degree=2)
    predictor.fit(historical_data)
    
    # Generar predicciones
    am_predictions = predictor.predict_next_days(days=days, session='AM')
    pm_predictions = predictor.predict_next_days(days=days, session='PM')
    
    return {
        'animal_id': animal_id,
        'model_metrics': predictor.metrics,
        'trend_analysis': predictor.get_trend_analysis(),
        'predictions': {
            'am': am_predictions,
            'pm': pm_predictions
        },
        'total_predicted_7d': {
            'am': sum(p['predicted_liters'] for p in am_predictions),
            'pm': sum(p['predicted_liters'] for p in pm_predictions),
            'total': sum(p['predicted_liters'] for p in am_predictions) + 
                     sum(p['predicted_liters'] for p in pm_predictions)
        }
    }


def detect_production_anomalies(animal_id: int, recent_data: List[Dict] = None) -> List[Dict]:
    """
    Detectar anomalías recientes en producción.
    
    Args:
        animal_id: ID del animal
        recent_data: Datos recientes a analizar
        
    Returns:
        Lista de anomalías detectadas
    """
    from app.models import MilkProduction
    
    if recent_data is None:
        # Obtener últimos 30 días como base
        base_records = MilkProduction.query.filter_by(animal_id=animal_id).order_by(
            MilkProduction.date.desc()
        ).limit(30).all()
        
        base_data = [
            {'date': r.date.isoformat(), 'liters': r.liters, 'session': r.session}
            for r in base_records
        ]
        
        # Obtener últimos 7 días para detectar
        recent_records = MilkProduction.query.filter_by(animal_id=animal_id).order_by(
            MilkProduction.date.desc()
        ).limit(7).all()
        
        recent_data = [
            {'date': r.date.isoformat(), 'liters': r.liters, 'session': r.session}
            for r in recent_records
        ]
    else:
        base_data = recent_data[-30:] if len(recent_data) > 30 else recent_data
    
    if len(base_data) < 14:
        return []
    
    # Entrenar detector
    detector = MLServiceFactory.create_anomaly_detector(threshold=2.5)
    detector.fit(base_data)
    
    # Detectar anomalías
    anomalies = []
    for record in recent_data:
        result = detector.detect(record)
        if result['is_anomaly']:
            anomalies.append(result)
    
    return anomalies
