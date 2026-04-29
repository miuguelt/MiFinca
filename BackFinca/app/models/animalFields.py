from app import db
from app.models.base_model import BaseModel
from typing import List

class AnimalFields(BaseModel):
    """Modelo para asignaciones de animales a campos/potreros"""
    __tablename__ = 'animal_fields'
    __table_args__ = (
        db.UniqueConstraint('animal_id', 'field_id', 'assignment_date', name='uq_animal_fields_animal_field_date'),
        db.Index('ix_animal_fields_finca_id', 'finca_id'),
        db.Index('ix_animal_fields_field_id', 'field_id'),
    )
    
    id = db.Column(db.Integer, autoincrement=True, primary_key=True)
    animal_id = db.Column(db.Integer, db.ForeignKey('animals.id'), nullable=False)
    field_id = db.Column(db.Integer, db.ForeignKey('fields.id'), nullable=False)
    assignment_date = db.Column(db.Date, nullable=False)
    # Nullable to allow creating assignments without removal_date/notes in tests
    removal_date = db.Column(db.Date, nullable=True)  # nullable for tests
    notes    = db.Column(db.Text, nullable=True)  # nullable for tests
    finca_id = db.Column(db.Integer, db.ForeignKey('finca.id'), nullable=False)

    # Relaciones
    animal = db.relationship('Animals', back_populates='animal_fields', lazy='selectin')
    field  = db.relationship('Fields', back_populates='animal_fields', lazy='selectin')

    # Campos / relaciones para namespaces
    _namespace_fields = ['id', 'animal_id', 'field_id', 'assignment_date', 'removal_date', 'notes', 'finca_id', 'created_at', 'updated_at']
    _namespace_relations = {
        'animal': {'fields': ['id', 'record', 'sex', 'status'], 'depth': 1},
        'field': {'fields': ['id', 'name', 'ubication', 'capacity'], 'depth': 1}
    }
    # Configuraciones del modelo base
    _searchable_fields = ['notes']
    _filterable_fields = ['animal_id', 'field_id', 'assignment_date', 'removal_date', 'finca_id']
    _sortable_fields = ['id', 'assignment_date', 'removal_date']
    _required_fields = ['animal_id', 'field_id', 'assignment_date']

    @classmethod
    def batch_transfer(cls, animal_ids: List[int], field_id: int, assignment_date: str, notes: str = None):
        """
        Traslada un grupo de animales a un nuevo potrero.
        Cierra las asignaciones actuales de los animales y crea las nuevas.
        """
        from datetime import datetime
        from app.models.base_model import ValidationError
        from app.utils.tenant_context import get_current_finca_id

        finca_id = get_current_finca_id()
        if not finca_id:
            raise ValidationError("Contexto de finca no encontrado")

        # 1. Cerrar asignaciones activas para estos animales
        cls.query.filter(
            cls.animal_id.in_(animal_ids),
            cls.removal_date == None,
            cls.finca_id == finca_id
        ).update({cls.removal_date: assignment_date}, synchronize_session=False)

        # 2. Crear las nuevas asignaciones
        new_assignments = []
        for a_id in animal_ids:
            new_assignments.append({
                'animal_id': a_id,
                'field_id': field_id,
                'assignment_date': assignment_date,
                'notes': notes or "Traslado masivo de lote",
                'finca_id': finca_id
            })
        
        return cls.bulk_create(new_assignments)

    @classmethod
    def create(cls, **kwargs):
        """Sobreescribe create para añadir lógica de negocio específica"""
        from app.models.animals import Animals
        from app.models.fields import Fields
        from app.models.base_model import ValidationError

        animal_id = kwargs.get('animal_id')
        field_id = kwargs.get('field_id')

        # 1. Verificar existencia de entidades (necesario porque SQLite no siempre valida FKs por defecto en tests)
        if animal_id and not Animals.query.get(animal_id):
            raise ValidationError(f"Animal con ID {animal_id} no encontrado", code="not_found")
        if field_id and not Fields.query.get(field_id):
            raise ValidationError(f"Potrero con ID {field_id} no encontrado", code="not_found")

        # 2. Verificar si el animal ya tiene una asignación activa (removal_date IS NULL)
        if animal_id:
            active_assignment = cls.query.filter(
                cls.animal_id == animal_id,
                cls.removal_date == None
            ).first()

            if active_assignment:
                from app.models.fields import Fields
                current_field = Fields.query.get(active_assignment.field_id)
                field_name = current_field.name if current_field else "desconocido"
                
                raise ValidationError(
                    f"El animal ya está en el potrero '{field_name}'", 
                    code="conflict",
                    errors={
                        'animal_id': f"Ya está asignado al potrero {field_name}",
                        'current_field_id': active_assignment.field_id,
                        'current_field_name': field_name
                    }
                )

        return super().create(**kwargs)

    @classmethod
    def _validate_namespace_data(cls, data):
        errors = []
        if 'assignment_date' in data and not data['assignment_date']:
            errors.append("La fecha de asignación no puede estar vacía")
        super()._validate_namespace_data(data)
        if errors:
            from app.models.base_model import ValidationError
            raise ValidationError('; '.join(errors), code="validation_error")

    def __repr__(self):
        return f'<AnimalField {self.id}: Animal {self.animal_id} - Field {self.field_id}>'
