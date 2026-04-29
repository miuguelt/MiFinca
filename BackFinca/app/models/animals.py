from app import db 
import enum
import logging
from datetime import date
from app.models.base_model import BaseModel, ValidationError

logger = logging.getLogger(__name__)

class Sex(enum.Enum):
    """Enumeración para el sexo de los animales"""
    Hembra = 'Hembra'
    Macho = 'Macho'
    
    @classmethod
    def get_choices(cls):
        return [(choice.value, choice.value) for choice in cls]
        
    def __str__(self):
        """Devuelve el valor como string para facilitar la conversión"""
        return str(self.value)
        
    def __repr__(self):
        """Representación detallada para debug"""
        return f"{self.__class__.__name__}.{self.name}"

class AnimalStatus(enum.Enum):
    """Enumeración para el estado de los animales"""
    Vivo = 'Vivo'
    Vendido = 'Vendido'
    Muerto = 'Muerto'
    
    @classmethod
    def get_choices(cls):
        return [(choice.value, choice.value) for choice in cls]
        
    def __str__(self):
        """Devuelve el valor como string para facilitar la conversión"""
        return str(self.value)
        
    def __repr__(self):
        """Representación detallada para debug"""
        return f"{self.__class__.__name__}.{self.name}"
    
class Animals(BaseModel):
    """Modelo para animales optimizado para namespaces - Multi-tenant"""
    __tablename__ = 'animals'
    # Índices de rendimiento: búsquedas frecuentes por (breeds_id,status) y ordenaciones/filtrado recientes
    # Unique constraint compuesto: record debe ser único POR finca (no global)
    __table_args__ = (
        db.Index('ix_animals_breeds_status', 'breeds_id', 'status'),
        db.Index('ix_animals_created_at', 'created_at'),
        db.Index('ix_animals_updated_at', 'updated_at'),  # Para ?since= y /metadata
        db.Index('ix_animals_finca_id', 'finca_id'),  # Índice para filtrado tenant
        db.UniqueConstraint('record', 'finca_id', name='uq_animals_record_finca'),
    )

    id = db.Column(db.Integer, primary_key=True)
    sex = db.Column(db.Enum(Sex), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    weight = db.Column(db.Integer, nullable=False)
    record = db.Column(db.String(255), nullable=False)  # unique=True removido - ahora es compuesto con finca_id
    status = db.Column(db.Enum(AnimalStatus), default=AnimalStatus.Vivo)
    
    # Campos Regulatorios (ICA/SENA)
    entry_date = db.Column(db.Date, nullable=True, default=date.today)
    purchase_date = db.Column(db.Date, nullable=True)
    sale_date = db.Column(db.Date, nullable=True)
    exit_date = db.Column(db.Date, nullable=True)
    exit_reason = db.Column(db.String(255), nullable=True)

    # Foreign Keys
    finca_id = db.Column(db.Integer, db.ForeignKey('finca.id'), nullable=False)
    breeds_id = db.Column(db.Integer, db.ForeignKey('breeds.id'), nullable=False)
    idFather = db.Column(db.Integer, db.ForeignKey('animals.id'), nullable=True)
    idMother = db.Column(db.Integer, db.ForeignKey('animals.id'), nullable=True)
    
    # Configuración específica para namespaces
    _namespace_fields = [
        'id', 'record', 'sex', 'birth_date', 'weight', 'status', 'finca_id', 'breeds_id', 
        'idFather', 'idMother', 'entry_date', 'purchase_date', 'sale_date', 'exit_date', 
        'exit_reason', 'pending_alerts_count', 'created_at', 'updated_at'
    ]
    _filterable_fields = ['sex', 'status', 'finca_id', 'breeds_id', 'birth_date', 'weight', 'entry_date', 'created_at', 'idFather', 'idMother']
    _namespace_relations = {
        'breed': {'fields': ['id', 'name', 'species_id'], 'depth': 1},
        'father': {'fields': ['id', 'record', 'sex'], 'depth': 1},
        'mother': {'fields': ['id', 'record', 'sex'], 'depth': 1},
        'treatments': {'fields': ['id', 'treatment_date', 'medication_id'], 'depth': 1},
        'vaccinations': {'fields': ['id', 'vaccination_date', 'vaccine_id'], 'depth': 1},
        'diseases': {'fields': ['id', 'disease_id', 'diagnosis_date'], 'depth': 1},
        'controls': {'fields': ['id', 'checkup_date', 'weight', 'height'], 'depth': 1},
        'images': {'fields': ['id', 'filename', 'filepath', 'is_primary'], 'depth': 1}
    }
    _searchable_fields = ['record']
    _filterable_fields = ['sex', 'status', 'breeds_id', 'birth_date', 'weight', 'created_at', 'idFather', 'idMother']
    _sortable_fields = ['id', 'record', 'birth_date', 'weight', 'created_at', 'updated_at']
    _required_fields = ['sex', 'birth_date', 'weight', 'record', 'breeds_id']
    _unique_fields = ['record']
    _enum_fields = {'sex': Sex, 'status': AnimalStatus}
    # Compatibilidad con claves usadas por frontend / legacy
    _input_aliases = {'father_id': 'idFather', 'mother_id': 'idMother'}
    _field_mapping = {
        'idFather': 'father_id', 
        'idMother': 'mother_id',
        'animals_id': 'animal_id'
    }

    # Relaciones optimizadas
    finca = db.relationship('Finca', backref='animals', lazy='selectin')
    breed = db.relationship('Breeds', back_populates='animals', lazy='selectin')
    # OPTIMIZED: Changed from lazy='select' to lazy='joined' to prevent N+1 queries in genealogy
    father = db.relationship('Animals', remote_side=[id], foreign_keys=[idFather], lazy='joined')
    mother = db.relationship('Animals', remote_side=[id], foreign_keys=[idMother], lazy='joined')

    # Relaciones con lazy loading optimizado y cascade delete
    treatments = db.relationship('Treatments', back_populates='animals', lazy='dynamic', cascade='all, delete-orphan')
    vaccinations = db.relationship('Vaccinations', back_populates='animals', lazy='dynamic', cascade='all, delete-orphan')
    diseases = db.relationship('AnimalDiseases', back_populates='animal', lazy='dynamic', cascade='all, delete-orphan')
    controls = db.relationship('Control', back_populates='animals', lazy='dynamic',
                              order_by='desc(Control.checkup_date)', cascade='all, delete-orphan')
    genetic_improvements = db.relationship('GeneticImprovements', back_populates='animals', lazy='dynamic', cascade='all, delete-orphan')
    animal_fields = db.relationship('AnimalFields', back_populates='animal', lazy='dynamic', cascade='all, delete-orphan')
    images = db.relationship('AnimalImages', back_populates='animal', lazy='dynamic', cascade='all, delete-orphan')
    alerts = db.relationship('AnimalAlert', back_populates='animal', lazy='dynamic', cascade='all, delete-orphan')
    alert_configs = db.relationship('AnimalAlertConfig', back_populates='animal', lazy='dynamic', cascade='all, delete-orphan')

    @classmethod
    def create(cls, **kwargs):
        """Sobreescribe create para disparar el recálculo de estadísticas rápidas."""
        instance = super().create(**kwargs)
        if instance and instance.finca_id:
            from app.models.livestock_summary import LivestockSummary
            summary = LivestockSummary.get_for_finca(instance.finca_id)
            summary.recalculate()
        return instance

    def update(self, commit=True, **kwargs):
        """Sobreescribe update para disparar el recálculo si cambian campos clave."""
        # Campos que disparan recálculo: status, sex, finca_id
        trigger_fields = {'status', 'sex', 'finca_id'}
        should_recalc = any(f in kwargs for f in trigger_fields)
        
        updated_instance = super().update(commit=commit, **kwargs)
        if should_recalc and self.finca_id:
            from app.models.livestock_summary import LivestockSummary
            summary = LivestockSummary.get_for_finca(self.finca_id)
            summary.recalculate()
        return updated_instance

    def delete(self, commit=True):
        """Sobreescribe para disparar el recálculo y limpiar archivos físicos del animal al eliminar."""
        from app.utils.file_storage import delete_animal_directory, delete_animal_image
        
        # Capturar contexto para recálculo
        f_id = self.finca_id
        
        # Capturar rutas de imágenes antes de la eliminación de la BD
        image_filepaths = []
        try:
            image_filepaths = [img.filepath for img in self.images if img.filepath]
        except Exception:
            pass
            
        animal_id = self.id
        
        # Llamar al borrado base de BaseModel
        result = super().delete(commit=commit)
        
        # Disparar recálculo de estadísticas rápidas
        if f_id:
            try:
                from app.models.livestock_summary import LivestockSummary
                summary = LivestockSummary.get_for_finca(f_id)
                summary.recalculate()
            except Exception as e:
                logger.error(f"Error recalculando resumen tras delete: {e}")

        # Limpieza de archivos físicos (fuera de la transacción de BD)
        try:
            # Intentar eliminar el directorio completo primero
            directory_deleted = delete_animal_directory(animal_id)
            if not directory_deleted:
                # Fallback: eliminar archivo por archivo
                for filepath in image_filepaths:
                    delete_animal_image(filepath)
        except Exception as e:
            logger.warning(f"Error limpiando archivos del animal {animal_id}: {e}")
            
        return result

    @classmethod
    def _validate_and_normalize(cls, data, is_update=False, instance_id=None):
        """
        Sobrescribe para añadir validaciones y normalizaciones específicas de Animales.
        """
        # Validar fecha de nacimiento (la normalización str -> date ya la hizo BaseModel)
        if 'birth_date' in data and data['birth_date']:
            if data['birth_date'] > date.today():
                raise ValidationError("La fecha de nacimiento no puede ser futura")

        # Validar fechas ICA
        for date_field in ['entry_date', 'purchase_date', 'sale_date', 'exit_date']:
            if date_field in data and data[date_field]:
                if data[date_field] > date.today():
                    raise ValidationError(f"La fecha de {date_field.replace('_', ' ')} no puede ser futura")

        # Validar peso
        if 'weight' in data and data.get('weight') is not None:
            if not isinstance(data['weight'], int) or data['weight'] <= 0:
                raise ValidationError("El peso debe ser un número entero positivo")

        # Validar genealogía
        if data.get('idFather') and data.get('idMother') and data['idFather'] == data['idMother']:
            raise ValidationError("El padre y la madre no pueden ser el mismo animal")

        # Llamar a la validación base para requeridos, únicos y enums
        return super()._validate_and_normalize(data, is_update, instance_id)

    @property
    def age_in_days(self):
        """Calcula la edad del animal en días."""
        if not self.birth_date:
            return None
        return (date.today() - self.birth_date).days

    @property
    def age_in_months(self):
        """Calcula la edad aproximada del animal en meses."""
        days = self.age_in_days
        return round(days / 30.44) if days is not None else None

    def is_adult(self, adult_age_months=12):
        """Determina si el animal es adulto basado en una edad en meses."""
        months = self.age_in_months
        return months is not None and months >= adult_age_months

    @property
    def pending_alerts_count(self):
        """Devuelve el número de alertas no leídas para este animal."""
        from app.models.alerts import AnimalAlert
        return AnimalAlert.query.filter_by(animal_id=self.id, is_read=False).count()

    @property
    def max_pending_priority(self):
        """Devuelve la prioridad más alta de las alertas no leídas."""
        from app.models.alerts import AnimalAlert
        highest = AnimalAlert.query.filter_by(animal_id=self.id, is_read=False)\
            .order_by(db.case(
                { 'Crítica': 0, 'Alta': 1, 'Media': 2, 'Baja': 3 },
                value=AnimalAlert.priority
            ).asc()).first()
        return highest.priority.value if highest else None

    def to_namespace_dict(self, include_relations=False, depth=1, fields=None):
        """
        Añade campos calculados a la serialización del modelo de forma eficiente.
        """
        # Si no hay campos especificados, usamos los por defecto + calculados
        # Si hay campos especificados, solo calculamos los que están en la lista
        is_full = fields is None
        
        data = super().to_namespace_dict(include_relations, depth, fields)
        
        # Campos calculados básicos (ligeros)
        if is_full or (fields and 'age_in_days' in fields):
            data['age_in_days'] = self.age_in_days
        if is_full or (fields and 'age_in_months' in fields):
            data['age_in_months'] = self.age_in_months
        if is_full or (fields and 'is_adult' in fields):
            data['is_adult'] = self.is_adult()
            
        # Campos pesados (con queries)
        if is_full or (fields and 'pending_alerts_count' in fields):
            data['pending_alerts_count'] = self.pending_alerts_count
        if is_full or (fields and 'max_pending_priority' in fields):
            data['max_pending_priority'] = self.max_pending_priority
            
        return data

    def to_ai_context(self):
        """Genera un resumen textual enriquecido del animal para procesamiento por IA."""
        # Obtener el último peso registrado en controles, o el peso inicial
        last_control = self.controls.first()
        current_weight = last_control.weight if last_control else self.weight
        
        # Obtener enfermedades recientes
        recent_diseases = []
        try:
            recent_diseases = [d.disease.name for d in self.diseases.limit(3).all() if d.disease]
        except Exception:
            pass
        
        # Obtener últimas 3 vacunas
        recent_vaccines = []
        try:
            recent_vaccines = [f"{v.vaccine.name} ({v.vaccination_date})" for v in self.vaccinations.order_by(db.desc('vaccination_date')).limit(3).all() if v.vaccine]
        except Exception:
            pass

        # Obtener últimos 3 tratamientos
        recent_treatments = []
        try:
            recent_treatments = [f"{t.description} ({t.treatment_date})" for t in self.treatments.order_by(db.desc('treatment_date')).limit(3).all()]
        except Exception:
            pass

        # Obtener potrero actual
        current_field = "Sin potrero"
        try:
            active_af = self.animal_fields.filter_by(removal_date=None).first()
            if active_af:
                current_field = active_af.field.name
        except Exception:
            pass

        diseases_text = ", ".join(recent_diseases) if recent_diseases else "Ninguna"
        vaccines_text = ", ".join(recent_vaccines) if recent_vaccines else "Sin registros recientes"
        treatments_text = ", ".join(recent_treatments) if recent_treatments else "Sin registros recientes"
        
        return f"""ANIMAL ID: {self.id} (Récord: {self.record})
- Raza: {self.breed.name if self.breed else 'Desconocida'}
- Sexo: {self.sex.value}
- Edad: {self.age_in_months} meses
- Peso actual: {current_weight} kg
- Estado: {self.status.value}
- Potrero actual: {current_field}
- Historial médico: {diseases_text}
- Últimas vacunas: {vaccines_text}
- Últimos tratamientos: {treatments_text}
"""

    def __repr__(self):
        return f'<Animal {self.id}: {self.record}>'

