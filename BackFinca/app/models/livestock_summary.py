from app import db
from app.models.base_model import BaseModel
from datetime import datetime, timezone

class LivestockSummary(BaseModel):
    """
    Tabla de resumen (Materialized View manual) para estadísticas rápidas.
    Evita conteos pesados en tablas transaccionales durante la carga del Dashboard.
    """
    __tablename__ = "livestock_summary"
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    finca_id = db.Column(db.Integer, db.ForeignKey('finca.id'), unique=True, nullable=False)
    
    # Conteos rápidos
    total_animals = db.Column(db.Integer, default=0)
    active_animals = db.Column(db.Integer, default=0)
    sold_animals = db.Column(db.Integer, default=0)
    dead_animals = db.Column(db.Integer, default=0)
    
    # Distribución por sexo
    male_count = db.Column(db.Integer, default=0)
    female_count = db.Column(db.Integer, default=0)
    
    # Salud
    sick_animals = db.Column(db.Integer, default=0) # Animales con tratamientos activos
    
    # Metadatos de actualización
    last_recalculation = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @classmethod
    def get_for_finca(cls, finca_id):
        """Obtiene o crea el resumen para una finca."""
        summary = cls.query.filter_by(finca_id=finca_id).first()
        if not summary:
            summary = cls(finca_id=finca_id)
            db.session.add(summary)
            db.session.commit()
            summary.recalculate()
        return summary

    def recalculate(self):
        """Recalcula todos los valores desde las tablas transaccionales."""
        from app.models.animals import Animals, AnimalStatus, Sex
        from app.models.treatments import Treatments
        from datetime import datetime, timedelta

        # Conteos básicos
        self.total_animals = Animals.query.filter_by(finca_id=self.finca_id).count()
        self.active_animals = Animals.query.filter_by(finca_id=self.finca_id, status=AnimalStatus.Vivo).count()
        self.sold_animals = Animals.query.filter_by(finca_id=self.finca_id, status=AnimalStatus.Vendido).count()
        self.dead_animals = Animals.query.filter_by(finca_id=self.finca_id, status=AnimalStatus.Muerto).count()

        self.male_count = Animals.query.filter_by(finca_id=self.finca_id, sex=Sex.Macho).count()
        self.female_count = Animals.query.filter_by(finca_id=self.finca_id, sex=Sex.Hembra).count()

        # Animales enfermos (con tratamientos activos en los últimos 30 días)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        self.sick_animals = db.session.query(db.func.count(db.func.distinct(Treatments.animal_id))).filter(
            Treatments.finca_id == self.finca_id,
            Treatments.treatment_date >= thirty_days_ago
        ).scalar() or 0

        self.last_recalculation = datetime.now(timezone.utc)
        db.session.commit()

    _namespace_fields = [
        "finca_id", "total_animals", "active_animals", "male_count", "female_count", "sick_animals", "last_recalculation"
    ]

