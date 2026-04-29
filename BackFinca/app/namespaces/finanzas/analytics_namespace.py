from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func, extract, desc, literal, and_, select
from sqlalchemy.orm import aliased
from datetime import datetime, timedelta, timezone
import logging
from typing import Any, Dict, List, Optional, Union, Type, Iterable, Callable, cast
import decimal

from app import db
from app import cache as app_cache
from app.models.animals import Animals, AnimalStatus, Sex
from app.models.treatments import Treatments
from app.models.vaccinations import Vaccinations
from app.models.control import Control, HealthStatus
from app.models.user import User
from app.models.breeds import Breeds
from app.models.diseases import Diseases
from app.models.medications import Medications
from app.models.vaccines import Vaccines
from app.models.species import Species

from app.utils.response_handler import APIResponse
from app.utils.cache_utils import safe_cached, build_cache_key
from app.services.cortex_service import CortexService, PromptRole
from app.utils.tenant_context import apply_tenant_filter, get_current_finca_id
from app.services.analytics.prediction_service import PredictionService
from app.services.analytics.dashboard_service import DashboardService
from datetime import date

analytics_ns = Namespace(
    'analytics',
    description='📊 Analytics y Dashboard - Sistema de Gestión Integral',
    path='/analytics'
)

logger = logging.getLogger(__name__)

def _tf(query, model_class):
    """Helper local para aplicar filtro de tenant de forma concisa."""
    return apply_tenant_filter(query, model_class)


def _round(val, precision=0):
    """Helper for environments with limited round() overloads."""
    if val is None: return 0.0
    try:
        if precision == 0: return round(float(val))
        factor = 10 ** precision
        return round(float(val) * factor) / float(factor)
    except (ValueError, TypeError):
        return 0.0


def calculate_percentage_change(current_value, previous_value, cap=999.0):
    """Calcula variaciones porcentuales controlando desbordes por bases muy pequeñas."""
    current = current_value or 0
    previous = previous_value or 0

    if previous == 0:
        return 100.0 if current > 0 else 0.0

    try:
        current_f = float(current)
        prev_f = float(previous)
        change = ((current_f - prev_f) / prev_f) * 100
    except Exception:
        return 0.0

    if cap is not None:
        max_change = float(cap)
        if change > max_change:
            change = max_change
        elif change < -max_change:
            change = -max_change

    return _round(change, 1)


def safe_percentage(part, whole, precision=1):
    """Calcula porcentajes evitando divisiones por cero."""
    if not whole:
        return 0.0
    try:
        return _round((float(part) / float(whole)) * 100, precision)
    except Exception:
        return 0.0


def percentage_point_delta(current_value, previous_value):
    """Diferencia en puntos porcentuales o valores directos entre periodos."""
    current = float(current_value or 0)
    previous = float(previous_value or 0)
    return _round(current - previous, 1)


def build_kpi_cards(context):
    """Genera las tarjetas KPI utilizadas por el dashboard del frontend."""
    window_days = context.get('window_days', 30)
    active_animals = context.get('active_animals') or 0
    total_animals = context.get('total_animals') or 0
    cards = []

    def create_card(card_id, title, value, previous, unit, description, icon, extra=None):
        cards.append({
            'id': card_id,
            'titulo': title,
            'valor': _round(value, 2) if isinstance(value, float) else value,
            'unidad': unit,
            'cambio': percentage_point_delta(value, previous),
            'tendencia': {
                'periodo_actual': _round(value, 2),
                'periodo_anterior': _round(previous, 2),
                'ventana_dias': window_days
            },
            'descripcion': description,
            'icono': icon,
            'detalle': extra or {}
        })

    # Índice de salud general (animales con estado Sano/Bueno/Excelente)
    health_stats = context.get('health_status_stats') or {}
    healthy_animals = sum(health_stats.get(key, 0) for key in ('excelente', 'bueno', 'sano'))
    previous_healthy = max(active_animals - (context.get('animals_critical_health_prev') or 0), 0)
    health_value = safe_percentage(healthy_animals, active_animals)
    health_previous = safe_percentage(previous_healthy, active_animals)
    create_card(
        'health_index',
        'Índice de salud del hato',
        health_value,
        health_previous,
        '%',
        'Porcentaje de animales evaluados como Sano/Bueno/Excelente en los últimos controles.',
        'heart-pulse',
        {
            'animales_saludables': healthy_animals,
            'animales_criticos': context.get('animals_critical_health', 0),
            'total_activos': active_animals
        }
    )

    # Cumplimiento de vacunación (animales vacunados últimos 6 meses)
    animals_without_vaccination = context.get('animals_without_vaccination') or 0
    animals_without_vaccination_prev = context.get('animals_without_vaccination_prev') or 0
    vaccination_value = max(0.0, 100.0 - safe_percentage(animals_without_vaccination, active_animals))
    vaccination_previous = max(0.0, 100.0 - safe_percentage(animals_without_vaccination_prev, active_animals))
    create_card(
        'vaccination_coverage',
        'Cobertura de vacunación',
        vaccination_value,
        vaccination_previous,
        '%',
        'Animales con esquemas de vacunación actualizados (≤ 6 meses).',
        'shield-check',
        {
            'pendientes': animals_without_vaccination,
            'pendientes_prev': animals_without_vaccination_prev
        }
    )

    # Cumplimiento de controles (animales con control < 30 días)
    animals_without_control = context.get('animals_without_control') or 0
    animals_without_control_prev = context.get('animals_without_control_prev') or 0
    control_value = max(0.0, 100.0 - safe_percentage(animals_without_control, active_animals))
    control_previous = max(0.0, 100.0 - safe_percentage(animals_without_control_prev, active_animals))
    create_card(
        'control_compliance',
        'Cumplimiento de controles',
        control_value,
        control_previous,
        '%',
        'Porcentaje de animales con chequeo veterinario en los últimos 30 días.',
        'stethoscope',
        {
            'sin_control': animals_without_control,
            'sin_control_prev': animals_without_control_prev
        }
    )

    # Mortalidad y ventas (últimos 30 días)
    recent_deaths = context.get('recent_deaths') or 0
    recent_deaths_previous = context.get('recent_deaths_previous') or 0
    mortality_value = safe_percentage(recent_deaths, total_animals)
    mortality_previous = safe_percentage(recent_deaths_previous, total_animals)
    create_card(
        'mortality_rate_30d',
        'Tasa de mortalidad 30d',
        mortality_value,
        mortality_previous,
        '%',
        'Bajas registradas en los últimos 30 días sobre el total del hato.',
        'skull',
        {
            'muertes_30d': recent_deaths,
            'muertes_previas': recent_deaths_previous
        }
    )

    recent_sales = context.get('recent_sales') or 0
    recent_sales_previous = context.get('recent_sales_previous') or 0
    sales_value = safe_percentage(recent_sales, total_animals)
    sales_previous = safe_percentage(recent_sales_previous, total_animals)
    create_card(
        'sales_rate_30d',
        'Tasa de ventas 30d',
        sales_value,
        sales_previous,
        '%',
        'Animales marcados como vendidos durante los últimos 30 días.',
        'shopping-cart',
        {
            'ventas_30d': recent_sales,
            'ventas_previas': recent_sales_previous
        }
    )

    # Intensidad de tratamientos y controles
    avg_treatments = context.get('avg_treatments_per_animal') or 0
    avg_treatments_prev = context.get('avg_treatments_per_animal_prev') or 0
    create_card(
        'treatments_intensity',
        'Intensidad de tratamientos',
        avg_treatments,
        avg_treatments_prev,
        'tratamientos/animal',
        'Promedio de tratamientos iniciados por animal en los últimos 30 días.',
        'pill',
        {
            'tratamientos_activos': context.get('active_treatments', 0),
            'tratamientos_previos': context.get('active_treatments_previous', 0)
        }
    )

    avg_controls = context.get('avg_controls_per_animal') or 0
    avg_controls_prev = context.get('avg_controls_per_animal_prev') or 0
    create_card(
        'controls_frequency',
        'Frecuencia de controles',
        avg_controls,
        avg_controls_prev,
        'controles/animal',
        'Controles clínicos realizados por animal en los últimos 30 días.',
        'clipboard-check',
        {
            'controles_30d': context.get('recent_controls_count', 0),
            'controles_previos': context.get('recent_controls_previous', 0)
        }
    )

    # Crecimiento del hato (altas recientes)
    recent_animals = context.get('recent_animals') or 0
    new_animals_previous_period = context.get('new_animals_previous_period') or 0
    herd_growth_value = safe_percentage(recent_animals, total_animals)
    herd_growth_previous = safe_percentage(new_animals_previous_period, total_animals)
    create_card(
        'herd_growth_rate',
        'Crecimiento del hato 30d',
        herd_growth_value,
        herd_growth_previous,
        '%',
        'Ingreso de nuevos animales respecto al tamaño total del hato.',
        'trending-up',
        {
            'altas_30d': recent_animals,
            'altas_previas': new_animals_previous_period
        }
    )

    # Presión de alertas (alertas vs animales activos)
    total_alerts = context.get('total_alerts') or 0
    total_alerts_previous = context.get('total_alerts_previous') or 0
    alert_pressure_value = safe_percentage(total_alerts, active_animals)
    alert_pressure_previous = safe_percentage(total_alerts_previous, active_animals)
    create_card(
        'alert_pressure',
        'Presión de alertas',
        alert_pressure_value,
        alert_pressure_previous,
        '%',
        'Alertas activas comparadas con el número de animales en seguimiento.',
        'alert-triangle',
        {
            'alertas_actuales': total_alerts,
            'alertas_previas': total_alerts_previous
        }
    )

    # Carga operativa (tareas pendientes frente a animales activos)
    pending_tasks = context.get('pending_tasks') or 0
    pending_tasks_previous = context.get('pending_tasks_previous') or 0
    task_load_value = safe_percentage(pending_tasks, active_animals) if active_animals else pending_tasks
    task_load_previous = safe_percentage(pending_tasks_previous, active_animals) if active_animals else pending_tasks_previous
    create_card(
        'task_load_index',
        'Índice de carga operativa',
        task_load_value,
        task_load_previous,
        '%' if active_animals else 'tareas',
        'Relación de tareas pendientes frente a la capacidad del hato activo.',
        'list-checks',
        {
            'tareas_pendientes': pending_tasks,
            'tareas_previas': pending_tasks_previous
        }
    )

    return cards

# Modelos de respuesta
dashboard_model = analytics_ns.model('Dashboard', {
    'total_animals': fields.Integer(description='Total de animales'),
    'active_animals': fields.Integer(description='Animales activos'),
    'animals_by_status': fields.Raw(description='Animales por estado'),
    'animals_by_sex': fields.Raw(description='Animales por sexo'),
    'average_weight': fields.Float(description='Peso promedio'),
    'total_treatments': fields.Integer(description='Total de tratamientos'),
    'recent_treatments_week': fields.Integer(description='Tratamientos últimos 7 días'),
    'total_vaccinations': fields.Integer(description='Total de vacunaciones'),
    'recent_vaccinations_week': fields.Integer(description='Vacunaciones últimos 7 días'),
    'total_controls': fields.Integer(description='Total de controles'),
    'health_summary': fields.Raw(description='Resumen de salud'),
    'total_users': fields.Integer(description='Total de usuarios'),
    'active_users': fields.Integer(description='Usuarios activos'),
    'last_summary_update': fields.DateTime(description='Última actualización del resumen')
})

alerts_model = analytics_ns.model('Alerts', {
    'alerts': fields.List(fields.Raw, description='Lista de alertas'),
    'statistics': fields.Raw(description='Estadísticas de alertas'),
    'generated_at': fields.DateTime(description='Fecha de generación'),
    'filters_applied': fields.Raw(description='Filtros aplicados')
})

custom_report_model = analytics_ns.model('CustomReport', {
    'report': fields.Raw(description='Datos del informe'),
    'metadata': fields.Raw(description='Metadatos del informe')
})

medical_history_model = analytics_ns.model('MedicalHistory', {
    'animal_info': fields.Raw(description='Información del animal'),
    'summary': fields.Raw(description='Resumen médico'),
    'timeline': fields.List(fields.Raw, description='Línea de tiempo médica'),
    'treatments': fields.List(fields.Raw, description='Tratamientos'),
    'vaccinations': fields.List(fields.Raw, description='Vacunaciones'),
    'controls': fields.List(fields.Raw, description='Controles'),
    'alerts': fields.List(fields.Raw, description='Alertas')
})

production_stats_model = analytics_ns.model('ProductionStats', {
    'weight_trends': fields.List(fields.Raw, description='Tendencias de peso'),
    'growth_rates': fields.List(fields.Raw, description='Tasas de crecimiento'),
    'productivity_metrics': fields.Raw(description='Métricas de productividad'),
    'best_performers': fields.List(fields.Raw, description='Mejores performers'),
    'group_statistics': fields.Raw(description='Estadísticas por grupo'),
    'summary': fields.Raw(description='Resumen')
})

animal_stats_model = analytics_ns.model('AnimalStats', {
    'by_status': fields.Raw(description='Por estado'),
    'by_sex': fields.Raw(description='Por sexo'),
    'by_breed': fields.List(fields.Raw, description='Por raza'),
    'by_age_group': fields.Raw(description='Por grupo de edad'),
    'weight_distribution': fields.Raw(description='Distribución de pesos'),
    'total_animals': fields.Integer(description='Total de animales'),
    'average_weight': fields.Float(description='Peso promedio')
})

health_stats_model = analytics_ns.model('HealthStats', {
    'treatments_by_month': fields.List(fields.Raw, description='Tratamientos por mes'),
    'vaccinations_by_month': fields.List(fields.Raw, description='Vacunaciones por mes'),
    'health_status_distribution': fields.Raw(description='Distribución de estados de salud'),
    'common_diseases': fields.List(fields.Raw, description='Enfermedades comunes'),
    'medication_usage': fields.List(fields.Raw, description='Uso de medicamentos'),
    'summary': fields.Raw(description='Resumen')
})

ai_insight_model = analytics_ns.model('AIInsight', {
    'prompt': fields.String(description='Prompt generado siguiendo el método CREA'),
    'prediction_mock': fields.String(description='Predicción/Insight de ejemplo'),
    'generated_at': fields.DateTime(description='Fecha de generación')
})


@analytics_ns.route('/dashboard')
class DashboardStats(Resource):
    @analytics_ns.doc(
        'get_dashboard_stats',
        description='''
        **Estadísticas principales del dashboard**

        Retorna un resumen completo de las métricas clave del sistema:
        - Total de animales y distribución por estado
        - Actividad médica (tratamientos y vacunaciones)
        - Usuarios del sistema
        - Actividades recientes

        **Casos de uso:**
        - Dashboard principal de la aplicación
        - Vista general del estado de la finca
        - Métricas para toma de decisiones
        ''',
        security=['Bearer', 'Cookie'],
        responses={
            200: ('Estadísticas del dashboard', dashboard_model),
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    @safe_cached(timeout=60, key_prefix='dashboard_stats_basic')
    def get(self):
        """Obtener estadísticas principales del dashboard"""
        try:
            finca_id = get_current_finca_id()
            dashboard_data = DashboardService.get_basic_stats(finca_id)
            return APIResponse.success(dashboard_data, "Estadísticas del dashboard obtenidas exitosamente")

        except Exception as e:
            logger.error("Error fetching dashboard stats: %s", e, exc_info=True)
            return APIResponse.error("Error interno del servidor al obtener estadísticas.", status_code=500)

@analytics_ns.route('/dashboard/complete')
class CompleteDashboardStats(Resource):
    @analytics_ns.doc(
        'get_complete_dashboard_stats',
        description='''
        **Estadísticas completas del dashboard optimizadas**

        Retorna TODAS las métricas del sistema calculadas en el backend de forma optimizada.
        ''',
        security=['Bearer', 'Cookie'],
        responses={
            200: 'Estadísticas completas del dashboard',
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    @safe_cached(timeout=120, key_prefix='dashboard_complete_stats')
    def get(self):
        """Obtener estadísticas completas del dashboard con máxima optimización"""
        try:
            finca_id = get_current_finca_id()
            complete_stats = DashboardService.get_complete_stats(finca_id)
            return APIResponse.success(complete_stats, "Estadísticas completas del dashboard obtenidas exitosamente")

        except Exception as e:
            logger.error(f"Error obteniendo estadísticas completas del dashboard: {str(e)}")
            return APIResponse.error(
                message="Error interno del servidor al obtener estadísticas completas.",
                status_code=500,
                details={'error': str(e)}
            )

@analytics_ns.route('/alerts')
class SystemAlerts(Resource):
    @analytics_ns.doc(
        'get_system_alerts',
        description='''
        **Sistema de alertas y notificaciones automáticas**
        
        Retorna alertas disparadas por el motor de reglas (hitos biológicos y reglas personalizadas).
        ''',
        security=['Bearer', 'Cookie'],
        params={
            'priority': {'description': 'Filtrar por prioridad (Alta, Media, Baja, Crítica)', 'type': 'string'},
            'animal_id': {'description': 'ID del animal', 'type': 'integer'},
            'is_read': {'description': '¿Leída?', 'type': 'boolean'},
            'limit': {'description': 'Número máximo de alertas', 'type': 'integer', 'default': 50}
        },
        responses={
            200: 'Lista de alertas del sistema',
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self):
        """Obtener alertas y notificaciones del sistema"""
        try:
            from app.models.alerts import AnimalAlert, AlertPriority
            
            priority_filter = request.args.get('priority')
            animal_id = request.args.get('animal_id')
            is_read = request.args.get('is_read')
            limit = int(request.args.get('limit', 50))

            query = _tf(AnimalAlert.query, AnimalAlert)
            
            if priority_filter:
                query = query.filter(AnimalAlert.priority == priority_filter)
            if animal_id:
                query = query.filter_by(animal_id=animal_id)
            if is_read is not None:
                query = query.filter_by(is_read=is_read.lower() == 'true')
                
            db_alerts = query.order_by(AnimalAlert.triggered_at.desc()).limit(limit).all()
            
            formatted_alerts = []
            for alert in db_alerts:
                formatted_alerts.append({
                    'id': f"alert_{alert.id}",
                    'db_id': alert.id,
                    'type': alert.alert_type.value,
                    'priority': alert.priority.value.lower(),
                    'title': f"{alert.alert_type.value} - {alert.animal.record}",
                    'message': alert.message,
                    'animal_id': alert.animal_id,
                    'animal_record': alert.animal.record,
                    'is_read': alert.is_read,
                    'created_at': alert.triggered_at.isoformat(),
                    'icon': '⚠️' if alert.priority == AlertPriority.MEDIUM else '🚨' if alert.priority in [AlertPriority.HIGH, AlertPriority.CRITICAL] else 'ℹ️',
                    'color': 'orange' if alert.priority == AlertPriority.MEDIUM else 'red' if alert.priority in [AlertPriority.HIGH, AlertPriority.CRITICAL] else 'blue'
                })

            alert_stats = {
                'total': len(formatted_alerts),
                'unread': len([a for a in formatted_alerts if not a['is_read']]),
                'by_priority': {
                    'high': len([a for a in formatted_alerts if a['priority'] in ['alta', 'crítica']]),
                    'medium': len([a for a in formatted_alerts if a['priority'] == 'media']),
                    'low': len([a for a in formatted_alerts if a['priority'] == 'baja']),
                }
            }

            return {
                "success": True,
                "data": {
                    "alerts": formatted_alerts,
                    "statistics": alert_stats,
                    "generated_at": datetime.now().isoformat()
                },
                "message": f"Se recuperaron {len(formatted_alerts)} alertas"
            }, 200
            
        except Exception as e:
            logger.error(f"Error recuperando alertas: {str(e)}")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )


@analytics_ns.route('/reports/custom')
class CustomReports(Resource):
    @analytics_ns.doc(
        'generate_custom_report',
        description='''
        **Generador de informes personalizables**
        
        Crea informes personalizados basados en criterios específicos:
        - Informes de salud animal
        - Reportes de productividad
        - Análisis de costos
        - Informes de inventario
        - Reportes de actividades
        
        **Parámetros requeridos:**
        - `report_type`: Tipo de informe (health, productivity, inventory, activities)
        - `start_date`: Fecha de inicio (YYYY-MM-DD)
        - `end_date`: Fecha de fin (YYYY-MM-DD)
        
        **Parámetros opcionales:**
        - `animal_ids`: Lista de IDs de animales específicos
        - `breed_ids`: Lista de IDs de razas
        - `format`: Formato de salida (json, summary)
        - `group_by`: Agrupar por (breed, sex, age_group, month)
        
        **Útil para:**
        - Informes ejecutivos
        - Análisis de tendencias
        - Reportes regulatorios
        ''',
        security=['Bearer', 'Cookie'],
        params={
            'report_type': {'description': 'Tipo de informe', 'type': 'string', 'enum': ['health', 'productivity', 'inventory', 'activities'], 'required': True},
            'start_date': {'description': 'Fecha de inicio (YYYY-MM-DD)', 'type': 'string', 'required': True},
            'end_date': {'description': 'Fecha de fin (YYYY-MM-DD)', 'type': 'string', 'required': True},
            'animal_ids': {'description': 'IDs de animales (separados por coma)', 'type': 'string'},
            'breed_ids': {'description': 'IDs de razas (separados por coma)', 'type': 'string'},
            'format': {'description': 'Formato de salida', 'type': 'string', 'enum': ['json', 'summary'], 'default': 'json'},
            'group_by': {'description': 'Agrupar por', 'type': 'string', 'enum': ['breed', 'sex', 'age_group', 'month']}
        },
        responses={
            200: 'Informe personalizado generado',
            400: 'Parámetros inválidos',
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def post(self):
        """Generar informe personalizado"""
        try:
            data = request.get_json() or {}
            
            # Obtener parámetros de la petición
            report_type = data.get('report_type') or request.args.get('report_type')
            start_date_str = data.get('start_date') or request.args.get('start_date')
            end_date_str = data.get('end_date') or request.args.get('end_date')
            
            if not all([report_type, start_date_str, end_date_str]):
                return APIResponse.error(
                    message='Parámetros requeridos faltantes',
                    status_code=400,
                    details={'required_fields': 'report_type, start_date y end_date son requeridos'}
                )
            
            # Validar fechas
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            except ValueError:
                return APIResponse.error(
                    message='Formato de fecha inválido. Use YYYY-MM-DD',
                    status_code=400,
                    details={'date_format': 'Formato de fecha inválido'}
                )
            
            if start_date > end_date:
                return APIResponse.error(
                    message='Rango de fechas inválido',
                    status_code=400,
                    details={'date_range': 'La fecha de inicio debe ser anterior a la fecha de fin'}
                )
            
            # Parámetros opcionales
            animal_ids = data.get('animal_ids') or request.args.get('animal_ids')
            breed_ids = data.get('breed_ids') or request.args.get('breed_ids')
            format_type = data.get('format') or request.args.get('format', 'json')
            group_by = data.get('group_by') or request.args.get('group_by')
            
            # Convertir IDs a listas
            if animal_ids:
                animal_ids = [int(id.strip()) for id in animal_ids.split(',') if id.strip().isdigit()]
            if breed_ids:
                breed_ids = [int(id.strip()) for id in breed_ids.split(',') if id.strip().isdigit()]
            
            # Generar informe según el tipo
            if report_type == 'health':
                report_data = self._generate_health_report(start_date, end_date, animal_ids, breed_ids, group_by)
            elif report_type == 'productivity':
                report_data = self._generate_productivity_report(start_date, end_date, animal_ids, breed_ids, group_by)
            elif report_type == 'inventory':
                report_data = self._generate_inventory_report(start_date, end_date, animal_ids, breed_ids, group_by)
            elif report_type == 'activities':
                report_data = self._generate_activities_report(start_date, end_date, animal_ids, breed_ids, group_by)
            else:
                return APIResponse.error(
                    message='Tipo de informe inválido',
                    status_code=400,
                    details={'report_type': 'Use: health, productivity, inventory, activities'}
                )
            
            # Formatear respuesta
            if format_type == 'summary':
                report_data = self._format_summary(report_data, report_type)
            
            return APIResponse.success(
                data={
                    'report': report_data,
                    'metadata': {
                        'report_type': report_type,
                        'period': {
                            'start_date': start_date.isoformat(),
                            'end_date': end_date.isoformat(),
                            'days': (end_date - start_date).days
                        },
                        'filters': {
                            'animal_ids': animal_ids,
                            'breed_ids': breed_ids,
                            'group_by': group_by
                        },
                        'generated_at': datetime.now().isoformat(),
                        'generated_by': get_jwt_identity().get('fullname', 'Usuario')
                    }
                },
                message=f"Informe {report_type} generado exitosamente"
            )
            
        except Exception as e:
            logger.error("Error generando informe personalizado")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )
    
    def _generate_health_report(self, start_date, end_date, animal_ids, breed_ids, group_by):
        """Genera informe de salud"""
        # Implementar lógica específica del informe de salud
        return {
            'treatments_summary': 'Resumen de tratamientos',
            'vaccinations_summary': 'Resumen de vacunaciones',
            'health_status_distribution': 'Distribución de estados de salud'
        }
    
    def _generate_productivity_report(self, start_date, end_date, animal_ids, breed_ids, group_by):
        """Genera informe de productividad"""
        # Implementar lógica específica del informe de productividad
        return {
            'weight_gains': 'Ganancias de peso',
            'growth_rates': 'Tasas de crecimiento',
            'performance_metrics': 'Métricas de rendimiento'
        }
    
    def _generate_inventory_report(self, start_date, end_date, animal_ids, breed_ids, group_by):
        """Genera informe de inventario"""
        # Implementar lógica específica del informe de inventario
        return {
            'animal_count': 'Conteo de animales',
            'status_distribution': 'Distribución por estado',
            'breed_composition': 'Composición por raza'
        }
    
    def _generate_activities_report(self, start_date, end_date, animal_ids, breed_ids, group_by):
        """Genera informe de actividades"""
        # Implementar lógica específica del informe de actividades
        return {
            'treatments_log': 'Registro de tratamientos',
            'vaccinations_log': 'Registro de vacunaciones',
            'controls_log': 'Registro de controles'
        }
    
    def _format_summary(self, report_data, report_type):
        """Formatea el informe como resumen ejecutivo"""
        return {
            'executive_summary': f'Resumen ejecutivo del informe {report_type}',
            'key_metrics': 'Métricas clave',
            'recommendations': 'Recomendaciones'
        }

@analytics_ns.route('/animals/<int:animal_id>/medical-history')
class AnimalMedicalHistory(Resource):
    @analytics_ns.doc(
        'get_animal_medical_history',
        description='''
        **Historial médico completo de un animal**
        
        Proporciona el historial médico detallado de un animal específico:
        - Todos los tratamientos aplicados
        - Vacunaciones recibidas
        - Controles de peso y salud
        - Línea de tiempo médica
        - Alertas y recomendaciones
        
        **Parámetros:**
        - `animal_id`: ID del animal
        - `limit`: Número máximo de registros (default: 50)
        - `start_date`: Fecha de inicio (YYYY-MM-DD)
        - `end_date`: Fecha de fin (YYYY-MM-DD)
        
        **Útil para:**
        - Ficha médica individual
        - Seguimiento de tratamientos
        - Análisis de efectividad
        ''',
        security=['Bearer', 'Cookie'],
        params={
            'limit': {'description': 'Número máximo de registros', 'type': 'integer', 'default': 50},
            'start_date': {'description': 'Fecha de inicio (YYYY-MM-DD)', 'type': 'string'},
            'end_date': {'description': 'Fecha de fin (YYYY-MM-DD)', 'type': 'string'}
        },
        responses={
            200: 'Historial médico del animal',
            401: 'Token JWT requerido o inválido',
            404: 'Animal no encontrado',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self, animal_id):
        """Obtener historial médico completo de un animal"""
        try:
            # Verificar que el animal existe
            animal = db.session.get(Animals, animal_id)
            if not animal:
                return APIResponse.error("Animal no encontrado", status_code=404)
            
            limit = int(request.args.get('limit', 50))
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            
            # Filtros de fecha
            date_filter = True
            if start_date:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if end_date:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Obtener tratamientos
            treatments_query = _tf(db.session.query(
                Treatments.id,
                Treatments.treatment_date.label('treatment_date'),
                Treatments.description.label('diagnosis'),
                Treatments.dosis.label('treatment_type'),  # Campo correcto
                literal(None).label('veterinarian')
            ), Treatments).filter(Treatments.animal_id == animal_id)
            
            if start_date:
                treatments_query = treatments_query.filter(Treatments.treatment_date >= start_date)
            if end_date:
                treatments_query = treatments_query.filter(Treatments.treatment_date <= end_date)
            
            treatments = treatments_query.order_by(
                desc(Treatments.treatment_date)
            ).limit(limit).all()
            
            # Obtener vacunaciones
            vaccinations_query = _tf(db.session.query(
                Vaccinations.id,
                Vaccinations.vaccination_date,
                Vaccines.name,
                User.fullname.label('applied_by')
            ), Vaccinations).join(Vaccines).join(
                User, User.id == Vaccinations.instructor_id
            ).filter(Vaccinations.animal_id == animal_id)
            
            if start_date:
                vaccinations_query = vaccinations_query.filter(Vaccinations.vaccination_date >= start_date)
            if end_date:
                vaccinations_query = vaccinations_query.filter(Vaccinations.vaccination_date <= end_date)
            
            vaccinations = vaccinations_query.order_by(
                desc(Vaccinations.vaccination_date)
            ).limit(limit).all()
            
            # Obtener controles
            controls_query = _tf(db.session.query(
                Control.id,
                Control.checkup_date,
                Control.id.label('control_id'),
                Control.weight,  # Asumiendo que Control tiene weight, sino Animals.weight
                Control.health_status
            ), Control).outerjoin(Animals, Animals.id == Control.animal_id).filter(Control.animal_id == animal_id)
            
            if start_date:
                controls_query = controls_query.filter(Control.checkup_date >= start_date)
            if end_date:
                controls_query = controls_query.filter(Control.checkup_date <= end_date)
            
            controls = controls_query.order_by(
                desc(Control.checkup_date)
            ).limit(limit).all()
            
            # Crear línea de tiempo médica
            timeline = []
            
            # Agregar tratamientos
            for treatment in treatments:
                timeline.append({
                    'type': 'treatment',
                    'date': treatment.treatment_date.isoformat(),
                    'title': f'Tratamiento: {treatment.diagnosis}',
                    'description': f'Tipo: {treatment.treatment_type}',
                    'details': {
                        'id': treatment.id,
                        'diagnosis': treatment.diagnosis,
                        'treatment_type': treatment.treatment_type,
                        'veterinarian': treatment.veterinarian
                    },
                    'icon': '💊',
                    'color': 'red'
                })
            
            # Agregar vacunaciones
            for vaccination in vaccinations:
                timeline.append({
                    'type': 'vaccination',
                    'date': vaccination.vaccination_date.isoformat(),
                    'title': f'Vacunación: {vaccination.name}',
                    'description': f'Aplicada por: {vaccination.applied_by}',
                    'details': {
                        'id': vaccination.id,
                        'vaccine': vaccination.name,
                        'applied_by': vaccination.applied_by
                    },
                    'icon': '💉',
                    'color': 'green'
                })
            
            # Agregar controles
            for control in controls:
                weight = control.weight if hasattr(control, 'weight') and control.weight else (animal.weight if animal else None)
                timeline.append({
                    'type': 'control',
                    'date': control.checkup_date.isoformat(),
                    'title': f'Control de Salud',
                    'description': f'Peso: {weight}kg - Estado: {control.health_status.value if control.health_status else "N/D"}',
                    'details': {
                        'id': control.id,
                        'weight': weight,
                        'health_status': control.health_status.value if control.health_status else None
                    },
                    'icon': '📊',
                    'color': 'blue'
                })
            
            # Ordenar timeline por fecha
            timeline.sort(key=lambda x: x['date'], reverse=True)
            
            # Calcular estadísticas del animal
            total_treatments = len(treatments)
            total_vaccinations = len(vaccinations)
            total_controls = len(controls)
            
            # Tendencia de peso
            weight_trend = 'stable'
            if len(controls) >= 2:
                recent_weight = controls[0].weight
                older_weight = controls[-1].weight
                if recent_weight > older_weight * 1.05:
                    weight_trend = 'increasing'
                elif recent_weight < older_weight * 0.95:
                    weight_trend = 'decreasing'
            
            # Estado de salud actual
            current_health = controls[0].health_status.value if controls else 'Sin datos'
            
            medical_history = {
                'animal_info': {
                    'id': animal.id,
                    'record': animal.record,
                    'sex': animal.sex.value,
                    'birth_date': animal.birth_date.isoformat() if animal.birth_date else None,
                    'current_weight': animal.weight,
                    'status': animal.status.value
                },
                'summary': {
                    'total_treatments': total_treatments,
                    'total_vaccinations': total_vaccinations,
                    'total_controls': total_controls,
                    'current_health_status': current_health,
                    'weight_trend': weight_trend,
                    'last_control_date': controls[0].checkup_date.isoformat() if controls else None
                },
                'timeline': [item for i, item in enumerate(list(timeline)) if i < int(limit)],
                'treatments': [
                    {
                        'id': t.id,
                        'date': t.treatment_date.isoformat(),
                        'diagnosis': t.diagnosis,
                        'treatment_type': t.treatment_type,
                        'veterinarian': t.veterinarian
                    } for t in treatments
                ],
                'vaccinations': [
                    {
                        'id': v.id,
                        'date': v.vaccination_date.isoformat(),
                        'vaccine': v.name,
                        'applied_by': v.applied_by
                    } for v in vaccinations
                ],
                'controls': [
                    {
                        'id': c.id,
                        'date': c.checkup_date.isoformat(),
                        'weight': c.weight,
                        'health_status': c.health_status.value
                    } for c in controls
                ],
                'alerts': self._generate_health_alerts(animal, controls, treatments)
            }
            
            return APIResponse.success(
                data=medical_history,
                message=f"Historial médico de {animal.record} obtenido exitosamente"
            )
            
        except ValueError as e:
            return APIResponse.error(
                message='Formato de fecha inválido. Use YYYY-MM-DD',
                status_code=400,
                details={'field': 'date_format'}
            )
        except Exception as e:
            logger.error("Error obteniendo historial médico del animal")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )
    
    def _generate_health_alerts(self, animal, controls, treatments):
        """Genera alertas de salud para el animal"""
        alerts = []
        
        # Sin control reciente
        if controls:
            last_control = controls[0].checkup_date
            days_since_control = (datetime.now().date() - last_control).days
            
            if days_since_control > 30:
                alerts.append({
                    'type': 'warning',
                    'message': f'Sin control hace {days_since_control} días',
                    'priority': 'medium',
                    'recommendation': 'Programar control de salud'
                })
            
            # Estado de salud preocupante
            if controls[0].health_status in [HealthStatus.Malo, HealthStatus.Regular]:
                alerts.append({
                    'type': 'danger',
                    'message': f'Estado de salud: {controls[0].health_status.value}',
                    'priority': 'high',
                    'recommendation': 'Evaluación veterinaria urgente'
                })
        else:
            alerts.append({
                'type': 'info',
                'message': 'Sin registros de control',
                'priority': 'low',
                'recommendation': 'Realizar primer control de salud'
            })
        
        # Tratamientos frecuentes
        if len(treatments) > 5:
            alerts.append({
                'type': 'warning',
                'message': f'{len(treatments)} tratamientos registrados',
                'priority': 'medium',
                'recommendation': 'Revisar plan sanitario preventivo'
            })
        
        return alerts

@analytics_ns.route('/production/statistics')
class ProductionStatistics(Resource):
    @analytics_ns.doc(
        'get_production_statistics',
        description='''
        **Estadísticas de producción y rendimiento**
        
        Análisis de productividad del hato ganadero:
        - Tendencias de peso y crecimiento
        - Tasas de conversión alimenticia
        - Métricas de rendimiento por grupo
        - Comparativas de productividad
        
        **Parámetros opcionales:**
        - `period`: Período de análisis (6m, 1y, 2y)
        - `group_by`: Agrupar por (breed, sex, age_group)
        
        **Útil para:**
        - Gráficos de tendencias
        - Análisis de rentabilidad
        - Optimización de alimentación
        ''',
        security=['Bearer', 'Cookie'],
        params={
            'period': {'description': 'Período de análisis', 'type': 'string', 'enum': ['6m', '1y', '2y'], 'default': '1y'},
            'group_by': {'description': 'Agrupar por', 'type': 'string', 'enum': ['breed', 'sex', 'age_group']}
        },
        responses={
            200: ('Estadísticas de producción', production_stats_model),
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self):
        """Obtener estadísticas de producción y rendimiento"""
        try:
            period = request.args.get('period', '1y')
            group_by = request.args.get('group_by')
            
            # Calcular fecha de inicio según período
            period_days = {
                '6m': 180,
                '1y': 365,
                '2y': 730
            }
            
            start_date = datetime.now() - timedelta(days=period_days.get(period, 365))
            
            # Tendencias de peso (basado en controles) con join correcto para evitar producto cartesiano
            weight_trends = (
                _tf(db.session.query(
                    extract('year', Control.checkup_date).label('year'),
                    extract('month', Control.checkup_date).label('month'),
                    func.avg(Control.weight).label('avg_weight'),
                    func.count(Control.id).label('count')
                ), Control)
                .join(Animals, Animals.id == Control.animal_id)
                .filter(
                    Control.checkup_date >= start_date,
                    Animals.status == AnimalStatus.Vivo
                )
                .group_by(
                    extract('year', Control.checkup_date),
                    extract('month', Control.checkup_date)
                )
                .order_by('year', 'month')
                .all()
            )
            
            # Crecimiento por animal (comparar primer y último control)
            growth_analysis = _tf(db.session.query(
                Animals.id,
                Animals.record,
                Animals.birth_date,
                func.min(Animals.weight).label('initial_weight'),
                func.max(Animals.weight).label('current_weight'),
                func.min(Control.checkup_date).label('first_control'),
                func.max(Control.checkup_date).label('last_control')
            ), Animals).join(Control).filter(
                Control.checkup_date >= start_date,
                Animals.status == AnimalStatus.Vivo
            ).group_by(
                Animals.id, Animals.record, Animals.birth_date
            ).having(
                func.count(Control.id) >= 2
            ).all()
            
            # Calcular tasas de crecimiento
            growth_rates: List[Dict[str, Any]] = []
            for animal in growth_analysis:
                # Explicitly cast to Any to ensure subtraction is supported by linter
                first_date = cast(Any, animal.first_control)
                last_date = cast(Any, animal.last_control)
                days_diff = (last_date - first_date).days
                if days_diff > 0:
                    weight_gain = animal.current_weight - animal.initial_weight
                    daily_gain = weight_gain / days_diff
                    
                    # Calcular edad aproximada con casts
                    birth_date_val = cast(Any, animal.birth_date)
                    age_days = (datetime.now().date() - birth_date_val).days if birth_date_val else 0
                    age_months = age_days / 30.44
                    
                    growth_rates.append({
                        'animal_id': animal.id,
                        'record': animal.record,
                        'initial_weight': animal.initial_weight,
                        'current_weight': animal.current_weight,
                        'weight_gain': weight_gain,
                        'daily_gain': _round(daily_gain, 3),
                        'period_days': days_diff,
                        'age_months': _round(age_months, 1)
                    })
            
            # Estadísticas por grupo si se especifica
            group_stats = {}
            if group_by == 'breed':
                group_stats = db.session.query(
                    Breeds.name,
                    func.avg(Animals.weight).label('avg_weight'),
                    func.count(func.distinct(Animals.id)).label('animal_count')
                ).join(Animals).join(Control).filter(
                    Control.checkup_date >= start_date,
                    Animals.status == AnimalStatus.Vivo
                ).group_by(Breeds.name).all()

                group_stats = {
                    breed: {
                        'avg_weight': _round(avg_weight, 2),
                        'animal_count': animal_count
                    }
                    for breed, avg_weight, animal_count in group_stats
                }
            
            elif group_by == 'sex':
                group_stats = db.session.query(
                    Animals.sex,
                    func.avg(Animals.weight).label('avg_weight'),
                    func.count(func.distinct(Animals.id)).label('animal_count')
                ).join(Control).filter(
                    Control.checkup_date >= start_date,
                    Animals.status == AnimalStatus.Vivo
                ).group_by(Animals.sex).all()
                
                group_stats = {
                    sex.value: {
                        'avg_weight': _round(avg_weight, 2),
                        'animal_count': animal_count
                    }
                    for sex, avg_weight, animal_count in group_stats
                }
            
            # Métricas de productividad
            total_animals = len(growth_rates)
            avg_daily_gain = sum(gr['daily_gain'] for gr in growth_rates) / total_animals if total_animals > 0 else 0
            
            # Obtener mejor y peor ganancia diaria, asegurando que sean float
            best_daily_gain = max((gr['daily_gain'] for gr in growth_rates), default=0)
            worst_daily_gain = min((gr['daily_gain'] for gr in growth_rates), default=0)
            
            if isinstance(best_daily_gain, decimal.Decimal):
                best_daily_gain = float(best_daily_gain)
            if isinstance(worst_daily_gain, decimal.Decimal):
                worst_daily_gain = float(worst_daily_gain)
            
            # Linter-safe slicing using iteration instead of list[:5]
            best_performers = []
            sorted_growth = sorted(growth_rates, key=lambda x: x['daily_gain'], reverse=True)
            for i, item in enumerate(sorted_growth):
                if i >= 5: break
                best_performers.append(item)
            
            # Procesar weight_trends de forma segura para el linter
            processed_weight_trends = []
            for item in cast(List[Any], weight_trends):
                year, month, avg_weight, count = item
                if isinstance(avg_weight, decimal.Decimal):
                    avg_weight = float(avg_weight)
                processed_weight_trends.append({
                    'year': int(year),
                    'month': int(month),
                    'avg_weight': _round(avg_weight, 2),
                    'sample_size': count,
                    'period': f"{int(year)}-{int(month):02d}"
                })
            
            production_data = {
                'weight_trends': processed_weight_trends,
                'growth_rates': growth_rates,
                'productivity_metrics': {
                    'total_animals_analyzed': total_animals,
                    'average_daily_gain_kg': _round(avg_daily_gain, 3),
                    'best_daily_gain_kg': best_daily_gain,
                    'worst_daily_gain_kg': worst_daily_gain,
                    'period_analyzed': period
                },
                'best_performers': best_performers,
                'group_statistics': group_stats if group_by else {},
                'summary': {
                    'period': period,
                    'start_date': start_date.isoformat(),
                    'total_controls': sum(count for _, _, _, count in weight_trends),
                    'animals_with_growth_data': total_animals
                }
            }
            
            return APIResponse.success(
                data=production_data,
                message="Estadísticas de producción obtenidas exitosamente"
            )
            
        except Exception as e:
            logger.error("Error obteniendo estadísticas de producción")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )
    
    def _get_health_alerts(self):
        """Obtiene alertas de salud importantes"""
        alerts = []
        
        # Animales sin control reciente (más de 30 días)
        month_ago = datetime.now() - timedelta(days=30)
        animals_without_control = _tf(db.session.query(Animals), Animals).filter(
            ~Animals.id.in_(
                _tf(db.session.query(Control.animal_id), Control).filter(
                    Control.checkup_date >= month_ago
                )
            ),
            Animals.status == AnimalStatus.Vivo
        ).count()
        
        if animals_without_control > 0:
            alerts.append({
                'type': 'warning',
                'message': f'{animals_without_control} animales sin control en los últimos 30 días',
                'priority': 'medium'
            })
        
        # Animales con estado de salud malo o regular
        unhealthy_animals = _tf(db.session.query(Control), Control).filter(
            Control.health_status.in_([HealthStatus.Malo, HealthStatus.Regular])
        ).join(Animals).filter(
            Animals.status == AnimalStatus.Vivo
        ).count()
        
        if unhealthy_animals > 0:
            alerts.append({
                'type': 'danger',
                'message': f'{unhealthy_animals} animales con estado de salud preocupante',
                'priority': 'high'
            })
        
        return alerts
    
    def _get_productivity_summary(self):
        """Obtiene resumen de productividad"""
        # Promedio de peso por grupo de edad
        current_year = datetime.now().year
        
        weight_avg = _tf(db.session.query(
            func.avg(Animals.weight).label('avg_weight')
        ), Animals).filter(
            Animals.status == AnimalStatus.Vivo
        ).scalar() or 0
        
        # Tasa de crecimiento (basada en controles)
        growth_rate = _tf(db.session.query(
            func.avg(Animals.weight).label('avg_control_weight')
        ), Animals).join(Control, Control.animal_id == Animals.id).filter(
            Control.checkup_date >= datetime(current_year, 1, 1)
        ).scalar() or 0
        
        return {
            'average_weight': _round(weight_avg, 2),
            'average_control_weight': _round(growth_rate, 2),
            'weight_trend': 'stable'  # Se puede calcular comparando períodos
        }

@analytics_ns.route('/animals/statistics')
class AnimalStatistics(Resource):
    @analytics_ns.doc(
        'get_animal_statistics',
        description='''
        **Estadísticas detalladas de animales**
        
        Proporciona análisis completo del inventario ganadero:
        - Distribución por estado (vivo, vendido, muerto)
        - Distribución por sexo y raza
        - Grupos de edad y distribución de pesos
        - Tendencias de crecimiento
        
        **Ideal para:**
        - Gráficos de torta y barras
        - Análisis de composición del hato
        - Planificación de reproducción
        ''',
        security=['Bearer', 'Cookie'],
        responses={
            200: ('Estadísticas de animales', animal_stats_model),
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self):
        """Obtener estadísticas detalladas de animales"""
        try:
            # Estadísticas por estado
            status_stats = _tf(db.session.query(
                Animals.status,
                func.count(Animals.id).label('count')
            ), Animals).group_by(Animals.status).all()
            
            # Estadísticas por sexo
            sex_stats = _tf(db.session.query(
                Animals.sex,
                func.count(Animals.id).label('count')
            ), Animals).group_by(Animals.sex).all()
            
            # Estadísticas por raza
            breed_stats = _tf(db.session.query(
                Breeds.name,
                func.count(Animals.id).label('count')
            ), Breeds).join(Animals).group_by(Breeds.name).order_by(
                desc(func.count(Animals.id))
            ).limit(10).all()
            
            # Grupos de edad
            current_date = datetime.now().date()
            age_groups = {
                'Terneros (0-1 año)': 0,
                'Jóvenes (1-2 años)': 0,
                'Adultos (2-5 años)': 0,
                'Maduros (5+ años)': 0
            }
            
            animals_with_age = _tf(db.session.query(Animals.birth_date), Animals).filter(
                Animals.status == AnimalStatus.Vivo
            ).all()
            
            for animal in animals_with_age:
                if animal.birth_date:
                    age_years = (current_date - animal.birth_date).days / 365.25
                    if age_years < 1:
                        age_groups['Terneros (0-1 año)'] += 1
                    elif age_years < 2:
                        age_groups['Jóvenes (1-2 años)'] += 1
                    elif age_years < 5:
                        age_groups['Adultos (2-5 años)'] += 1
                    else:
                        age_groups['Maduros (5+ años)'] += 1
            
            # Distribución de pesos
            weight_ranges = {
                '0-200 kg': 0,
                '201-400 kg': 0,
                '401-600 kg': 0,
                '601+ kg': 0
            }
            
            animals_weights = _tf(db.session.query(Animals.weight), Animals).filter(
                Animals.status == AnimalStatus.Vivo
            ).all()
            
            for animal in animals_weights:
                weight = animal.weight
                if weight <= 200:
                    weight_ranges['0-200 kg'] += 1
                elif weight <= 400:
                    weight_ranges['201-400 kg'] += 1
                elif weight <= 600:
                    weight_ranges['401-600 kg'] += 1
                else:
                    weight_ranges['601+ kg'] += 1
            
            # Calcular el peso promedio y convertirlo a float para evitar problemas de serialización
            avg_weight = _tf(db.session.query(
                func.avg(Animals.weight)
            ), Animals).filter(Animals.status == AnimalStatus.Vivo).scalar() or 0
            
            if isinstance(avg_weight, decimal.Decimal):
                avg_weight = float(avg_weight)
            
            statistics_data = {
                'by_status': {
                    status.value: count for status, count in status_stats
                },
                'by_sex': {
                    sex.value: count for sex, count in sex_stats
                },
                'by_breed': [
                    {'breed': breed, 'count': count} 
                    for breed, count in breed_stats
                ],
                'by_age_group': age_groups,
                'weight_distribution': weight_ranges,
                'total_animals': sum(count for _, count in status_stats),
                'average_weight': avg_weight
            }
            
            return APIResponse.success(
                data=statistics_data,
                message="Estadísticas de animales obtenidas exitosamente"
            )
            
        except Exception as e:
            logger.error("Error obteniendo estadísticas de animales")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )

@analytics_ns.route('/health/statistics')
class HealthStatistics(Resource):
    @analytics_ns.doc(
        'get_health_statistics',
        description='''
        **Estadísticas de salud animal**
        
        Análisis completo del estado sanitario del hato:
        - Tratamientos y vacunaciones por período
        - Distribución de estados de salud
        - Enfermedades más comunes
        - Uso de medicamentos y vacunas
        
        **Parámetros opcionales:**
        - `months`: Número de meses hacia atrás (default: 12)
        - `animal_id`: Filtrar por animal específico
        
        **Útil para:**
        - Gráficos de líneas temporales
        - Análisis de tendencias de salud
        - Planificación de programas sanitarios
        ''',
        security=['Bearer', 'Cookie'],
        params={
            'months': {'description': 'Meses hacia atrás para el análisis', 'type': 'integer', 'default': 12},
            'animal_id': {'description': 'ID de animal específico', 'type': 'integer'}
        },
        responses={
            200: ('Estadísticas de salud', health_stats_model),
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self):
        """Obtener estadísticas de salud animal"""
        try:
            months_back = int(request.args.get('months', 12))
            animal_id = request.args.get('animal_id')
            
            start_date = datetime.now() - timedelta(days=months_back * 30)
            
            # Filtros base
            treatment_query = _tf(db.session.query(Treatments), Treatments).filter(
                Treatments.treatment_date >= start_date
            )
            vaccination_query = _tf(db.session.query(Vaccinations), Vaccinations).filter(
                Vaccinations.vaccination_date >= start_date
            )
            
            if animal_id:
                treatment_query = treatment_query.filter(Treatments.animal_id == animal_id)
                vaccination_query = vaccination_query.filter(Vaccinations.animal_id == animal_id)
            
            # Tratamientos por mes
            treatments_by_month = _tf(db.session.query(
                extract('year', Treatments.treatment_date).label('year'),
                extract('month', Treatments.treatment_date).label('month'),
                func.count(Treatments.id).label('count')
            ), Treatments).filter(
                Treatments.treatment_date >= start_date
            ).group_by(
                extract('year', Treatments.treatment_date),
                extract('month', Treatments.treatment_date)
            ).order_by('year', 'month').all()
            
            # Vacunaciones por mes
            vaccinations_by_month = _tf(db.session.query(
                extract('year', Vaccinations.vaccination_date).label('year'),
                extract('month', Vaccinations.vaccination_date).label('month'),
                func.count(Vaccinations.id).label('count')
            ), Vaccinations).filter(
                Vaccinations.vaccination_date >= start_date
            ).group_by(
                extract('year', Vaccinations.vaccination_date),
                extract('month', Vaccinations.vaccination_date)
            ).order_by('year', 'month').all()
            
            # Estados de salud más recientes
            health_status_dist = _tf(db.session.query(
                Control.health_status,
                func.count(Control.id).label('count')
            ), Control).filter(
                Control.checkup_date >= start_date
            ).group_by(Control.health_status).all()
            
            # Enfermedades más comunes (basado en diagnósticos)
            common_diseases = _tf(db.session.query(
                Treatments.description,
                func.count(Treatments.id).label('count')
            ), Treatments).filter(
                Treatments.treatment_date >= start_date
            ).group_by(Treatments.description).order_by(
                desc(func.count(Treatments.id))
            ).limit(10).all()
            
            # Uso de medicamentos
            medication_usage = _tf(db.session.query(
                Medications.name,
                func.count(Treatments.id).label('usage_count')
            ), Medications).join(
                Treatments, Treatments.description.ilike(func.concat('%', Medications.name, '%'))
            ).filter(
                Treatments.treatment_date >= start_date
            ).group_by(Medications.name).order_by(
                desc(func.count(Treatments.id))
            ).limit(10).all()
            
            health_data = {
                'treatments_by_month': [
                    {
                        'year': int(year),
                        'month': int(month),
                        'count': count,
                        'period': f"{int(year)}-{int(month):02d}"
                    }
                    for year, month, count in treatments_by_month
                ],
                'vaccinations_by_month': [
                    {
                        'year': int(year),
                        'month': int(month),
                        'count': count,
                        'period': f"{int(year)}-{int(month):02d}"
                    }
                    for year, month, count in vaccinations_by_month
                ],
                'health_status_distribution': {
                    status.value: count for status, count in health_status_dist
                },
                'common_diseases': [
                    {'diagnosis': diagnosis, 'count': count}
                    for diagnosis, count in common_diseases
                ],
                'medication_usage': [
                    {'medication': medication, 'usage_count': count}
                    for medication, count in medication_usage
                ],
                'summary': {
                    'total_treatments': sum(count for _, _, count in treatments_by_month),
                    'total_vaccinations': sum(count for _, _, count in vaccinations_by_month),
                    'period_months': months_back
                }
            }
            
            return APIResponse.success(
                data=health_data,
                message="Estadísticas de salud obtenidas exitosamente"
            )
            
        except Exception as e:
            logger.error("Error obteniendo estadísticas de salud")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )

@analytics_ns.route('/ai-insights')
class AIInsights(Resource):
    @analytics_ns.doc(
        'get_ai_insights',
        description='''
        **Generador de Insights Inteligentes (Método CREA)**
        
        Utiliza el contexto de los modelos y el estado actual de la finca para pre-generar 
        prompts descriptivos que pueden ser consumidos por un LLM.
        
        **Acciones soportadas:**
        - `general_status`: Análisis general del hato.
        - `health_warning`: Análisis de riesgos sanitarios.
        - `productivity_opt`: Sugerencias de optimización de producción.
        ''',
        security=['Bearer', 'Cookie'],
        params={
            'action': {'description': 'Tipo de análisis deseado', 'type': 'string', 'enum': ['general_status', 'health_warning', 'productivity_opt'], 'default': 'general_status'},
            'animal_id': {'description': 'ID de animal para análisis individual', 'type': 'integer'}
        },
        responses={
            200: ('Insight generado', ai_insight_model),
            401: 'Token JWT requerido o inválido',
            404: 'Animal no encontrado',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self):
        """Generar insights basados en IA"""
        try:
            action_type = request.args.get('action', 'general_status')
            animal_id = request.args.get('animal_id')
            
            target_obj = None
            role = PromptRole.ASSISTANT
            action_desc = ""
            
            if animal_id:
                target_obj = _tf(Animals.query, Animals).get(animal_id)
                if not target_obj:
                    return APIResponse.error("Animal no encontrado", status_code=404)
                
                if action_type == 'health_warning':
                    role = PromptRole.ANALYST
                    action_desc = f"Analiza el historial de salud del animal {target_obj.record} y determina si requiere intervención inmediata."
                else:
                    action_desc = f"Proporciona un resumen ejecutivo del estado del animal {target_obj.record}."
            else:
                # Contexto general (Muestra de animales activos)
                target_obj = _tf(Animals.query, Animals).filter_by(status=AnimalStatus.Vivo).limit(5).all()
                action_desc = "Analiza el estado general de estos animales representativos y sugiere mejoras operativas."
            
            prompt = CortexService.assemble_prompt(
                target_object=target_obj,
                role=role,
                action=action_desc
            )

            result = CortexService.call_claude(prompt=prompt, role=role)

            return APIResponse.success({
                'insight':      result['text'],
                'model':        result['model'],
                'cached':       result['cached'],
                'is_mock':      result['mock'],
                'usage':        result.get('usage', {}),
                'generated_at': datetime.now(timezone.utc).isoformat(),
            })
            
        except Exception as e:
            logger.error(f"Error generando AI insights: {str(e)}")
            return APIResponse.error("Error al generar insights de IA", status_code=500)


# --- IA Y PREDICCIÓN DE CRECIMIENTO ---

@analytics_ns.route('/prediction/weight/<int:animal_id>')
class AnimalWeightPrediction(Resource):
    @jwt_required()
    @analytics_ns.doc('predict_animal_weight', params={'date': 'Fecha objetivo (YYYY-MM-DD)'})
    def get(self, animal_id):
        """Predice el peso de un animal para una fecha futura basándose en historial."""
        target_date_str = request.args.get('date')
        try:
            target_date = date.fromisoformat(target_date_str) if target_date_str else date.today() + timedelta(days=30)
        except ValueError:
            return APIResponse.error('Formato de fecha inválido (YYYY-MM-DD)', status_code=400)
            
        prediction = PredictionService.predict_animal_weight(animal_id, target_date)
        return APIResponse.success(prediction)


@analytics_ns.route('/prediction/market-readiness/<int:animal_id>')
class AnimalMarketReadiness(Resource):
    @jwt_required()
    @analytics_ns.doc('predict_market_readiness', params={'target_weight': 'Peso objetivo en kg (default: 450)'})
    def get(self, animal_id):
        """Estima cuándo el animal llegará al peso de venta ideal."""
        target_w = request.args.get('target_weight', default=450, type=int)
        readiness = PredictionService.estimate_market_readiness(animal_id, target_w)
        return APIResponse.success(readiness)


@analytics_ns.route('/prediction/monitor-anomalies')
class GrowthAnomalyMonitor(Resource):
    @jwt_required()
    def post(self):
        """Dispara el análisis de anomalías de crecimiento para la finca actual."""
        finca_id = get_current_finca_id()
        if not finca_id:
            return APIResponse.error("No se pudo determinar la finca", status_code=400)
            
        results = PredictionService.monitor_growth_anomalies(finca_id)
        return APIResponse.success(results, message="Análisis de anomalías completado")


# =============================================================================
# Real-Time Analytics - Server-Sent Events (SSE)
# =============================================================================

from flask import Response, stream_with_context
from app.utils.tenant_context import get_current_finca_id
import json
import time


def calculate_live_kpis(finca_id: int | None = None) -> dict:
    """Calcula KPIs en tiempo real para el dashboard live."""
    try:
        # Base query para animales (con filtro de tenant)
        animals_query = _tf(Animals.query, Animals)

        total_animals = animals_query.count()
        active_animals = animals_query.filter(Animals.status == AnimalStatus.Vivo).count()

        # Animales enfermos (con enfermedad activa)
        from app.models.animalDiseases import AnimalDiseases
        sick_animals = _tf(db.session.query(func.count(func.distinct(AnimalDiseases.animal_id))), AnimalDiseases)\
            .filter(AnimalDiseases.status == 'En Tratamiento')
        sick_count = sick_animals.scalar() or 0

        # Vacunas últimos 30 días
        thirty_days_ago = datetime.now() - timedelta(days=30)
        vaccinations_query = _tf(Vaccinations.query, Vaccinations).filter(Vaccinations.date >= thirty_days_ago)
        vaccinations_30d = vaccinations_query.count()

        # Tratamientos activos
        treatments_query = _tf(Treatments.query, Treatments).filter(
            Treatments.status.in_(['En progreso', 'Pendiente'])
        )
        active_treatments = treatments_query.count()

        # Controles últimos 7 días
        seven_days_ago = datetime.now() - timedelta(days=7)
        controls_query = _tf(Control.query, Control).filter(Control.checkup_date >= seven_days_ago)
        controls_7d = controls_query.count()

        return {
            'timestamp': datetime.now().isoformat(),
            'kpis': {
                'total_animals': total_animals,
                'active_animals': active_animals,
                'sick_animals': sick_count,
                'health_rate': round(((active_animals - sick_count) / active_animals * 100), 1) if active_animals > 0 else 100,
                'vaccinations_30d': vaccinations_30d,
                'active_treatments': active_treatments,
                'controls_7d': controls_7d,
            }
        }
    except Exception as e:
        logger.error(f"Error calculando KPIs live: {e}")
        return {
            'timestamp': datetime.now().isoformat(),
            'kpis': {},
            'error': str(e)
        }


@analytics_ns.route('/predictive/run')
class RunPredictiveAnalysis(Resource):
    @analytics_ns.doc(
        'run_predictive_analysis',
        description='Ejecuta el motor de IA para detectar anomalías y generar alertas predictivas.',
        security=['Bearer', 'Cookie']
    )
    @jwt_required()
    def post(self):
        """Ejecutar análisis predictivo de IA (Asíncrono)"""
        try:
            from app.tasks.predictive_tasks import run_finca_predictive_analysis
            finca_id = get_current_finca_id()
            if not finca_id:
                return APIResponse.error("No se pudo determinar la finca", status_code=400)
            
            # Disparar tarea en background
            task = run_finca_predictive_analysis.delay(finca_id)
            
            return APIResponse.success({
                "task_id": task.id,
                "status": "pending",
                "message": "El análisis predictivo se ha iniciado en segundo plano. Los resultados aparecerán en las alertas pronto."
            }, "Análisis iniciado", status_code=202)
        except Exception as e:
            logger.error("Error al disparar análisis predictivo: %s", e)
            return APIResponse.error("Error al iniciar el análisis predictivo")

@analytics_ns.route('/predictive/insights')
class PredictiveInsights(Resource):
    @analytics_ns.doc(
        'get_predictive_insights',
        description='Obtiene un resumen ejecutivo generado por IA sobre la salud y productividad del hato.',
        security=['Bearer', 'Cookie']
    )
    @jwt_required()
    def get(self):
        """Obtener insights ejecutivos de IA"""
        try:
            from app.services.predictive_engine_service import PredictiveEngineService
            finca_id = get_current_finca_id()
            insight = PredictiveEngineService.get_finca_insights_summary(finca_id)
            return APIResponse.success({"insight": insight}, "Insights obtenidos exitosamente")
        except Exception as e:
            logger.error("Error obteniendo insights: %s", e)
            return APIResponse.error("Error al obtener insights de IA")


@analytics_ns.route('/live')
class LiveAnalyticsResource(Resource):
    """Endpoint SSE para analytics en tiempo real."""

    @jwt_required()
    def get(self):
        """
        Stream de KPIs en tiempo real via Server-Sent Events.

        Envía actualizaciones cada 30 segundos:
        - total_animals: Total de animales
        - active_animals: Animales vivos activos
        - sick_animals: Animales con enfermedad en tratamiento
        - health_rate: Porcentaje de salud del hato
        - vaccinations_30d: Vacunas aplicadas últimos 30 días
        - active_treatments: Tratamientos en curso
        - controls_7d: Controles sanitarios últimos 7 días
        """
        def generate_sse():
            finca_id = get_current_finca_id()

            while True:
                try:
                    data = calculate_live_kpis(finca_id)
                    yield f"data: {json.dumps(data)}\n\n"
                    time.sleep(30)  # Actualizar cada 30 segundos
                except Exception as e:
                    logger.error(f"Error en SSE stream: {e}")
                    error_data = {'error': str(e), 'timestamp': datetime.now().isoformat()}
                    yield f"data: {json.dumps(error_data)}\n\n"
                    time.sleep(30)

        return Response(
            stream_with_context(generate_sse()),
            mimetype='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',  # Deshabilitar buffering de nginx
            }
        )

@analytics_ns.route('/fields/health-map')
class FieldHealthMap(Resource):
    """Mapa de salud de potreros con datos de ocupación y sensores IoT simulados."""

    @analytics_ns.doc(
        'get_field_health_map',
        description='''
        **Mapa de salud y ocupación de potreros**

        Retorna información de todos los potreros con:
        - Estado de salud (healthy, warning, critical, resting)
        - Ocupación actual (número de animales)
        - Capacidad del potrero
        - Datos de sensores IoT simulados (temperatura, humedad, pH)
        - Coordenadas para visualización

        **Útil para:**
        - Dashboard de monitoreo de potreros
        - Visualización de ocupación
        - Alertas de sobrepoblación
        ''',
        security=['Bearer', 'Cookie'],
        responses={
            200: 'Mapa de salud de potreros',
            401: 'Token JWT requerido o inválido',
            500: 'Error interno del servidor'
        }
    )
    @jwt_required()
    def get(self):
        """Obtener mapa de salud de potreros"""
        try:
            from app.models.fields import Fields, LandStatus
            from app.models.animalFields import AnimalFields
            from sqlalchemy import func

            finca_id = get_current_finca_id()

            # Obtener todos los potreros de la finca
            fields = Fields.query.filter_by(finca_id=finca_id).all()

            # Contar animales por potrero en una sola query
            field_ids = [f.id for f in fields]
            animal_counts = {}
            if field_ids:
                counts = (
                    db.session.query(AnimalFields.field_id, func.count(AnimalFields.id))
                    .filter(AnimalFields.field_id.in_(field_ids), AnimalFields.removal_date.is_(None))
                    .group_by(AnimalFields.field_id)
                    .all()
                )
                animal_counts = {fid: int(cnt) for fid, cnt in counts}

            # Mapear estados de LandStatus a estados de salud del frontend
            status_mapping = {
                'Activo': 'healthy',
                'Disponible': 'healthy',
                'Ocupado': 'warning',
                'Mantenimiento': 'resting',
                'Restringido': 'critical',
                'Dañado': 'critical'
            }

            result = []
            for idx, field in enumerate(fields):
                occupation = animal_counts.get(field.id, 0)
                capacity = int(field.capacity) if field.capacity and field.capacity.isdigit() else 50

                # Determinar estado basado en ocupación y estado del potrero
                base_status = status_mapping.get(str(field.state.value), 'healthy')

                # Si está muy ocupado, marcar como warning
                if occupation > capacity * 0.8:
                    status = 'critical'
                elif occupation > capacity * 0.6:
                    status = 'warning'
                else:
                    status = base_status

                # Generar datos de sensores simulados (para demo/IoT futuro)
                import random
                sensors = {
                    'temp': round(22 + random.uniform(-3, 8), 1),
                    'humidity': round(60 + random.uniform(-10, 25), 1),
                    'soil_ph': round(6.0 + random.uniform(-0.5, 1.5), 2),
                    'last_update': datetime.now().isoformat()
                }

                # Coordenadas simuladas en grid si no tiene lat/lng
                coords = {
                    'x': field.latitude if field.latitude else (idx % 4) * 150,
                    'y': field.longitude if field.longitude else (idx // 4) * 150
                }

                result.append({
                    'id': field.id,
                    'name': field.name,
                    'status': status,
                    'occupation': occupation,
                    'capacity': capacity,
                    'sensors': sensors,
                    'coords': coords,
                    'state': str(field.state.value),
                    'area': field.area
                })

            return APIResponse.success(result, "Mapa de salud de potreros obtenido exitosamente")

        except Exception as e:
            logger.error(f"Error obteniendo mapa de salud de potreros: {str(e)}")
            return APIResponse.error(
                message="Error interno del servidor",
                status_code=500,
                details={'error': str(e)}
            )

