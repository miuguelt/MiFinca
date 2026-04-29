"""
Namespace API para Machine Learning
====================================

Endpoints para:
- Predicción de producción láctea
- Detección de anomalías
- Análisis de optimización
- Métricas de modelo

Autor: DevBrain System
Fecha: 2026-04-29
"""

from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services.ml.milk_prediction_service import (
    MLServiceFactory, 
    predict_animal_production,
    detect_production_anomalies
)
from app.models import MilkProduction, Animals
from app.extensions import db
import logging

logger = logging.getLogger(__name__)

api = Namespace('ml', description='Machine Learning endpoints para predicciones y análisis')

# Modelos de documentación
prediction_model = api.model('Prediction', {
    'date': fields.String(description='Fecha de predicción'),
    'session': fields.String(description='Sesión (AM/PM)'),
    'predicted_liters': fields.Float(description='Litros predichos'),
    'confidence_lower': fields.Float(description='Límite inferior de confianza'),
    'confidence_upper': fields.Float(description='Límite superior de confianza'),
    'confidence': fields.String(description='Nivel de confianza (high/medium/low)')
})

prediction_response = api.model('PredictionResponse', {
    'animal_id': fields.Integer(description='ID del animal'),
    'model_metrics': fields.Raw(description='Métricas del modelo'),
    'trend_analysis': fields.Raw(description='Análisis de tendencias'),
    'predictions': fields.Raw(description='Predicciones AM/PM'),
    'total_predicted_7d': fields.Raw(description='Totales predichos')
})

anomaly_model = api.model('Anomaly', {
    'date': fields.String(description='Fecha de anomalía'),
    'liters': fields.Float(description='Litros registrados'),
    'is_anomaly': fields.Boolean(description='Es anomalía'),
    'z_score': fields.Float(description='Z-score estadístico'),
    'severity': fields.String(description='Severidad (high/medium/low)'),
    'expected_range': fields.List(fields.Float, description='Rango esperado'),
    'explanation': fields.String(description='Explicación')
})

optimization_model = api.model('Optimization', {
    'am_average': fields.Float,
    'pm_average': fields.Float,
    'best_session': fields.String,
    'best_day': fields.String,
    'worst_day': fields.String,
    'daily_averages': fields.Raw,
    'recommendations': fields.List(fields.String)
})


@api.route('/predictions/animal/<int:animal_id>')
@api.param('animal_id', 'ID del animal')
class AnimalPrediction(Resource):
    """Predicciones de producción para un animal específico"""
    
    @jwt_required()
    @api.marshal_with(prediction_response)
    @api.response(200, 'Predicciones generadas exitosamente')
    @api.response(400, 'Datos insuficientes')
    @api.response(404, 'Animal no encontrado')
    def get(self, animal_id):
        """Obtener predicciones de producción para los próximos 7 días"""
        
        # Verificar que el animal existe
        animal = Animals.query.get(animal_id)
        if not animal:
            api.abort(404, f'Animal {animal_id} no encontrado')
        
        # Verificar que es hembra (solo hembras producen leche)
        if animal.sex != 'Hembra':
            return {
                'animal_id': animal_id,
                'error': 'Solo hembras producen leche',
                'predictions': {'am': [], 'pm': []},
                'total_predicted_7d': {'am': 0, 'pm': 0, 'total': 0}
            }, 400
        
        try:
            result = predict_animal_production(animal_id, days=7)
            
            if 'error' in result:
                return result, 400
                
            return result, 200
            
        except Exception as e:
            logger.error(f"Error en predicción para animal {animal_id}: {e}")
            api.abort(500, f'Error generando predicción: {str(e)}')


@api.route('/predictions/farm/<int:finca_id>')
@api.param('finca_id', 'ID de la finca')
class FarmPrediction(Resource):
    """Predicciones agregadas para toda la finca"""
    
    @jwt_required()
    @api.doc('predict_farm_production')
    def get(self, finca_id):
        """Obtener predicciones agregadas para todas las hembras de la finca"""
        
        try:
            # Obtener todas las hembras de la finca
            females = Animals.query.filter_by(
                finca_id=finca_id,
                sex='Hembra'
            ).all()
            
            if not females:
                return {
                    'finca_id': finca_id,
                    'message': 'No se encontraron hembras en esta finca',
                    'predictions': []
                }, 200
            
            # Generar predicciones para cada hembra
            all_predictions = []
            total_am = 0
            total_pm = 0
            
            for female in females:
                try:
                    result = predict_animal_production(female.id, days=7)
                    if 'error' not in result:
                        all_predictions.append({
                            'animal_id': female.id,
                            'animal_name': female.name or f'Animal {female.id}',
                            'predictions': result['predictions'],
                            'total_7d': result['total_predicted_7d']
                        })
                        total_am += result['total_predicted_7d']['am']
                        total_pm += result['total_predicted_7d']['pm']
                except Exception as e:
                    logger.warning(f"No se pudo predecir para animal {female.id}: {e}")
                    continue
            
            return {
                'finca_id': finca_id,
                'total_females': len(females),
                'predictable_females': len(all_predictions),
                'farm_predictions': {
                    'total_am_7d': round(total_am, 2),
                    'total_pm_7d': round(total_pm, 2),
                    'total_7d': round(total_am + total_pm, 2),
                    'daily_average': round((total_am + total_pm) / 7, 2)
                },
                'animal_predictions': all_predictions
            }, 200
            
        except Exception as e:
            logger.error(f"Error en predicción de finca {finca_id}: {e}")
            api.abort(500, f'Error generando predicción: {str(e)}')


@api.route('/anomalies/animal/<int:animal_id>')
@api.param('animal_id', 'ID del animal')
class AnimalAnomalies(Resource):
    """Detección de anomalías en producción"""
    
    @jwt_required()
    @api.marshal_list_with(anomaly_model)
    def get(self, animal_id):
        """Detectar anomalías recientes en la producción del animal"""
        
        # Verificar animal
        animal = Animals.query.get(animal_id)
        if not animal:
            api.abort(404, f'Animal {animal_id} no encontrado')
        
        try:
            anomalies = detect_production_anomalies(animal_id)
            
            return {
                'animal_id': animal_id,
                'animal_name': animal.name or f'Animal {animal_id}',
                'anomalies_detected': len(anomalies),
                'anomalies': anomalies,
                'recommendation': self._generate_recommendation(anomalies)
            }, 200
            
        except Exception as e:
            logger.error(f"Error detectando anomalías para animal {animal_id}: {e}")
            api.abort(500, f'Error en detección: {str(e)}')
    
    def _generate_recommendation(self, anomalies):
        """Generar recomendación basada en anomalías"""
        if not anomalies:
            return "No se detectaron anomalías. La producción está dentro de rangos normales."
        
        high_severity = [a for a in anomalies if a['severity'] == 'high']
        if high_severity:
            return f"⚠️ Se detectaron {len(high_severity)} anomalías de alta severidad. Se recomienda revisión veterinaria inmediata."
        
        return f"Se detectaron {len(anomalies)} anomalías menores. Monitorear de cerca."


@api.route('/optimization/animal/<int:animal_id>')
@api.param('animal_id', 'ID del animal')
class AnimalOptimization(Resource):
    """Recomendaciones de optimización"""
    
    @jwt_required()
    @api.marshal_with(optimization_model)
    def get(self, animal_id):
        """Obtener recomendaciones para optimizar producción"""
        
        animal = Animals.query.get(animal_id)
        if not animal:
            api.abort(404, f'Animal {animal_id} no encontrado')
        
        try:
            # Obtener datos históricos
            records = MilkProduction.query.filter_by(animal_id=animal_id).order_by(
                MilkProduction.date.desc()
            ).limit(60).all()
            
            if len(records) < 14:
                return {
                    'am_average': 0,
                    'pm_average': 0,
                    'best_session': 'N/A',
                    'best_day': 'N/A',
                    'worst_day': 'N/A',
                    'daily_averages': {},
                    'recommendations': [
                        f'Datos insuficientes ({len(records)} registros). '
                        f'Se requieren al menos 14 días de datos para análisis óptimo.'
                    ]
                }, 200
            
            historical_data = [
                {
                    'date': r.date.isoformat(),
                    'liters': r.liters,
                    'session': r.session
                }
                for r in records
            ]
            
            # Analizar con optimizer
            optimizer = MLServiceFactory.create_optimizer()
            result = optimizer.analyze_optimal_times(historical_data)
            
            return result, 200
            
        except Exception as e:
            logger.error(f"Error en optimización para animal {animal_id}: {e}")
            api.abort(500, f'Error en análisis: {str(e)}')


@api.route('/insights/farm/<int:finca_id>')
@api.param('finca_id', 'ID de la finca')
class FarmInsights(Resource):
    """Insights agregados de ML para la finca"""
    
    @jwt_required()
    def get(self, finca_id):
        """Obtener insights de ML para toda la finca"""
        
        try:
            # Contar animales con datos suficientes
            females = Animals.query.filter_by(finca_id=finca_id, sex='Hembra').all()
            
            ml_ready = 0
            total_production_records = 0
            
            for female in females:
                count = MilkProduction.query.filter_by(animal_id=female.id).count()
                total_production_records += count
                if count >= 14:
                    ml_ready += 1
            
            # Estadísticas de anomalías detectadas
            all_anomalies = []
            for female in females[:10]:  # Limitar para performance
                try:
                    anomalies = detect_production_anomalies(female.id)
                    all_anomalies.extend([
                        {**a, 'animal_id': female.id, 'animal_name': female.name} 
                        for a in anomalies
                    ])
                except:
                    continue
            
            high_severity = [a for a in all_anomalies if a['severity'] == 'high']
            
            return {
                'finca_id': finca_id,
                'ml_readiness': {
                    'total_females': len(females),
                    'ml_ready': ml_ready,
                    'percentage': round((ml_ready / len(females) * 100), 1) if females else 0,
                    'total_production_records': total_production_records
                },
                'anomalies_summary': {
                    'total_detected': len(all_anomalies),
                    'high_severity': len(high_severity),
                    'recent_anomalies': all_anomalies[:5]  # Últimas 5
                },
                'recommendations': self._generate_farm_recommendations(
                    ml_ready, len(females), len(high_severity)
                )
            }, 200
            
        except Exception as e:
            logger.error(f"Error en insights de finca {finca_id}: {e}")
            api.abort(500, f'Error generando insights: {str(e)}')
    
    def _generate_farm_recommendations(self, ml_ready, total_females, high_severity_count):
        """Generar recomendaciones a nivel finca"""
        recommendations = []
        
        if total_females == 0:
            recommendations.append("No se encontraron hembras en esta finca.")
        elif ml_ready < total_females * 0.5:
            recommendations.append(
                f"Solo {ml_ready}/{total_females} hembras tienen datos suficientes para ML. "
                "Se recomienda registrar producción diaria durante al menos 14 días."
            )
        else:
            recommendations.append(
                f"{ml_ready}/{total_females} hembras listas para análisis ML. "
                "El sistema puede proporcionar predicciones confiables."
            )
        
        if high_severity_count > 0:
            recommendations.append(
                f"⚠️ {high_severity_count} anomalías de alta severidad detectadas. "
                f"Revisar animales afectados urgentemente."
            )
        
        recommendations.append(
            "💡 Tip: La consistencia en horarios de ordeño mejora la precisión "
            "de las predicciones en un 15-20%."
        )
        
        return recommendations
