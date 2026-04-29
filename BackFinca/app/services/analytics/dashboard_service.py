from sqlalchemy import func, and_
from datetime import datetime, timedelta, timezone
from app import db
from app.models.animals import Animals, AnimalStatus
from app.models.treatments import Treatments
from app.models.vaccinations import Vaccinations
from app.models.control import Control, HealthStatus
from app.models.user import User
from app.models.fields import Fields
from app.models.medications import Medications
from app.models.vaccines import Vaccines
from app.models.diseases import Diseases
from app.models.species import Species
from app.models.breeds import Breeds
from app.models.animalFields import AnimalFields
from app.models.animalDiseases import AnimalDiseases
from app.models.geneticImprovements import GeneticImprovements
from app.models.foodTypes import FoodTypes
import logging

logger = logging.getLogger(__name__)

from app.models.livestock_summary import LivestockSummary
from app.utils.tenant_context import get_current_finca_id, apply_tenant_filter

class DashboardService:
    @staticmethod
    def _round(val, precision=0):
        if val is None: return 0.0
        try:
            if precision == 0: return round(float(val))
            factor = 10 ** precision
            return round(float(val) * factor) / float(factor)
        except (ValueError, TypeError):
            return 0.0

    @staticmethod
    def calculate_percentage_change(current_value, previous_value, cap=999.0):
        current = current_value or 0
        previous = previous_value or 0
        if previous == 0:
            return 100.0 if current > 0 else 0.0
        try:
            change = ((float(current) - float(previous)) / float(previous)) * 100
            if cap is not None:
                change = max(min(change, float(cap)), -float(cap))
            return DashboardService._round(change, 1)
        except Exception:
            return 0.0

    @staticmethod
    def safe_percentage(part, whole, precision=1):
        if not whole: return 0.0
        try:
            return DashboardService._round((float(part) / float(whole)) * 100, precision)
        except Exception:
            return 0.0

    @staticmethod
    def get_basic_stats(finca_id=None):
        if finca_id is None:
            finca_id = get_current_finca_id()
        
        # Usar LivestockSummary para los datos core (Super rápido)
        summary = LivestockSummary.get_for_finca(finca_id)
        
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        
        # Filtros de tenant manuales para queries complejas
        status_rows = db.session.query(Animals.status, func.count(Animals.id)).filter_by(finca_id=finca_id).group_by(Animals.status).all()
        sex_rows = db.session.query(Animals.sex, func.count(Animals.id)).filter_by(finca_id=finca_id).group_by(Animals.sex).all()
        avg_weight = db.session.query(func.avg(Animals.weight)).filter_by(finca_id=finca_id, status=AnimalStatus.Vivo).scalar() or 0
        health_rows = db.session.query(Control.health_status, func.count(Control.id)).filter_by(finca_id=finca_id).group_by(Control.health_status).all()

        return {
            'total_animals': summary.total_animals,
            'active_animals': summary.active_animals,
            'animals_by_status': {s.value: c for s, c in status_rows},
            'animals_by_sex': {s.value: c for s, c in sex_rows},
            'average_weight': round(float(avg_weight), 2),
            'total_treatments': db.session.query(func.count(Treatments.id)).filter_by(finca_id=finca_id).scalar() or 0,
            'recent_treatments_week': Treatments.query.filter_by(finca_id=finca_id).filter(Treatments.created_at >= week_ago).count(),
            'total_vaccinations': db.session.query(func.count(Vaccinations.id)).filter_by(finca_id=finca_id).scalar() or 0,
            'recent_vaccinations_week': Vaccinations.query.filter_by(finca_id=finca_id).filter(Vaccinations.created_at >= week_ago).count(),
            'total_controls': db.session.query(func.count(Control.id)).filter_by(finca_id=finca_id).scalar() or 0,
            'health_summary': {(h.value if hasattr(h, 'value') else str(h)): c for h, c in health_rows},
            'total_users': db.session.query(func.count(User.id)).filter_by(finca_id=finca_id).scalar() or 0,
            'active_users': db.session.query(func.count(User.id)).filter_by(finca_id=finca_id, status=True).count(),
            'last_summary_update': summary.last_recalculation.isoformat() if summary.last_recalculation else None
        }

    @staticmethod
    def get_complete_stats(finca_id=None):
        if finca_id is None:
            finca_id = get_current_finca_id()

        summary = LivestockSummary.get_for_finca(finca_id)
        
        current_date = datetime.now(timezone.utc)
        thirty_days_ago = current_date - timedelta(days=30)
        sixty_days_ago = current_date - timedelta(days=60)
        
        current_date_date = current_date.date()
        thirty_days_ago_date = thirty_days_ago.date()
        six_months_ago_date = (current_date - timedelta(days=180)).date()

        # Helper para envolver en el formato que el frontend espera (DashboardStat)
        def to_stat(valor, current_total=None, prev_total=None):
            return {
                'valor': valor,
                'cambio_porcentual': DashboardService.calculate_percentage_change(current_total, prev_total) if current_total is not None else 0,
                'tendencia': {
                    'periodo_actual': current_total if current_total is not None else valor,
                    'periodo_anterior': prev_total if prev_total is not None else valor
                }
            }

        # 1. Usuarios
        total_users = db.session.query(func.count(User.id)).filter_by(finca_id=finca_id).scalar() or 0
        total_users_prev = db.session.query(func.count(User.id)).filter_by(finca_id=finca_id).filter(User.created_at < thirty_days_ago).scalar() or 0
        active_users = db.session.query(func.count(User.id)).filter_by(finca_id=finca_id).filter(User.updated_at >= thirty_days_ago).scalar() or 0
        active_users_prev = db.session.query(func.count(User.id)).filter_by(finca_id=finca_id).filter(and_(User.updated_at >= sixty_days_ago, User.updated_at < thirty_days_ago)).scalar() or 0

        # 2. Animales (usando LivestockSummary)
        total_animals_prev = db.session.query(func.count(Animals.id)).filter_by(finca_id=finca_id).filter(Animals.created_at < thirty_days_ago).scalar() or 0

        # 3. Tratamientos y Salud
        total_treatments = db.session.query(func.count(Treatments.id)).filter_by(finca_id=finca_id).scalar() or 0
        total_treatments_prev = db.session.query(func.count(Treatments.id)).filter_by(finca_id=finca_id).filter(Treatments.created_at < thirty_days_ago).scalar() or 0
        
        # Alertas de salud (para alertas_sistema)
        animals_no_control = db.session.query(func.count(Animals.id)).filter(
            Animals.finca_id == finca_id,
            Animals.status == AnimalStatus.Vivo,
            ~Animals.id.in_(db.session.query(Control.animal_id).filter_by(finca_id=finca_id).filter(Control.checkup_date >= thirty_days_ago_date))
        ).scalar() or 0
        
        animals_no_vacc = db.session.query(func.count(Animals.id)).filter(
            Animals.finca_id == finca_id,
            Animals.status == AnimalStatus.Vivo,
            ~Animals.id.in_(db.session.query(Vaccinations.animal_id).filter_by(finca_id=finca_id).filter(Vaccinations.vaccination_date >= six_months_ago_date))
        ).scalar() or 0

        animals_critical = db.session.query(func.count(func.distinct(Control.animal_id))).join(Animals).filter(
            Animals.finca_id == finca_id,
            Animals.status == AnimalStatus.Vivo,
            Control.health_status.in_([HealthStatus.Malo, HealthStatus.Regular]),
            Control.checkup_date >= thirty_days_ago_date
        ).scalar() or 0

        total_alerts = animals_no_control + animals_no_vacc + animals_critical

        # 4. Operaciones
        total_fields = db.session.query(func.count(Fields.id)).filter_by(finca_id=finca_id).scalar() or 0
        total_controls = db.session.query(func.count(Control.id)).filter_by(finca_id=finca_id).scalar() or 0
        total_vaccinations = db.session.query(func.count(Vaccinations.id)).filter_by(finca_id=finca_id).scalar() or 0

        # 5. Catálogos (Globales o por finca según lógica)
        num_vaccines = db.session.query(func.count(Vaccines.id)).scalar() or 0
        num_meds = db.session.query(func.count(Medications.id)).scalar() or 0
        num_diseases = db.session.query(func.count(Diseases.id)).scalar() or 0
        num_species = db.session.query(func.count(Species.id)).scalar() or 0
        num_breeds = db.session.query(func.count(Breeds.id)).scalar() or 0
        num_food = db.session.query(func.count(FoodTypes.id)).filter_by(finca_id=finca_id).scalar() or 0

        # 6. Relaciones y Mejoras
        animals_fields_count = db.session.query(func.count(AnimalFields.id)).join(Animals).filter(Animals.finca_id == finca_id).scalar() or 0
        animals_diseases_count = db.session.query(func.count(AnimalDiseases.id)).join(Animals).filter(Animals.finca_id == finca_id).scalar() or 0
        genetic_improvements_count = db.session.query(func.count(GeneticImprovements.id)).filter_by(finca_id=finca_id).scalar() or 0

        # RETORNO CON ESTRUCTURA EXACTA DEL FRONTEND (CompleteDashboardStats)
        return {
            # Usuarios
            'usuarios_registrados': to_stat(total_users, total_users, total_users_prev),
            'usuarios_activos': to_stat(active_users, active_users, active_users_prev),

            # Animales
            'animales_registrados': to_stat(summary.total_animals, summary.total_animals, total_animals_prev),
            'animales_activos': to_stat(summary.active_animals),

            # Tratamientos
            'tratamientos_totales': to_stat(total_treatments, total_treatments, total_treatments_prev),
            'tratamientos_activos': to_stat(summary.sick_animals),

            # Alertas y Tareas
            'tareas_pendientes': to_stat(0), # TODO: Implementar tareas
            'alertas_sistema': to_stat(total_alerts),

            # Vacunas y Controles
            'vacunas_aplicadas': to_stat(total_vaccinations),
            'controles_realizados': to_stat(total_controls),
            'campos_registrados': to_stat(total_fields),

            # Catálogos
            'catalogo_vacunas': to_stat(num_vaccines),
            'catalogo_medicamentos': to_stat(num_meds),
            'catalogo_enfermedades': to_stat(num_diseases),
            'catalogo_especies': to_stat(num_species),
            'catalogo_razas': to_stat(num_breeds),
            'catalogo_tipos_alimento': to_stat(num_food),

            # Relaciones
            'animales_por_campo': to_stat(animals_fields_count),
            'animales_por_enfermedad': to_stat(animals_diseases_count),

            # Mejoras
            'mejoras_geneticas': to_stat(genetic_improvements_count),
            'tratamientos_medicamentos': to_stat(0), # Detalle no requerido por ahora
            'tratamientos_vacunas': to_stat(0)
        }
