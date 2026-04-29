# Exponer modelos principales con alias que coinciden con nombres esperados por pruebas
from .base_model import BaseModel
from .finca import Finca, FarmType
from .user import User, Role, ApprovalStatus, is_role_valid_for_finca, get_default_role_for_finca
from .animals import Animals, Animals as Animal
from .species import Species
from .breeds import Breeds, Breeds as Breed
from .fields import Fields, Fields as Field
from .diseases import Diseases, Diseases as Disease
from .animalDiseases import AnimalDiseases, AnimalDiseases as AnimalDisease
from .animalFields import AnimalFields, AnimalFields as AnimalField
from .vaccinations import Vaccinations, Vaccinations as Vaccination
from .vaccines import Vaccines, Vaccines as Vaccine
from .medications import Medications, Medications as Medication
from .treatments import Treatments, Treatments as Treatment
from .treatment_medications import TreatmentMedications, TreatmentMedications as TreatmentMedication
from .treatment_vaccines import TreatmentVaccines, TreatmentVaccines as TreatmentVaccine
from .control import Control
from .foodTypes import FoodTypes, FoodTypes as FoodType
from .geneticImprovements import GeneticImprovements, GeneticImprovements as GeneticImprovement
from .route_administration import RouteAdministration
from .animal_images import AnimalImages as AnimalImage
from .activity_log import ActivityLog
from .activity_daily_agg import ActivityDailyAgg
from .alerts import AnimalAlertConfig, AnimalAlert
from .inventory import InventoryLot, InventoryMovement
from .reproduction import ReproductiveEvent, Offspring
from .milk_production import MilkProduction
from .user_finca import UserFinca
from .push_subscription import PushSubscription
from .membership_request import MembershipRequest, RequestStatus
from .chat_message import ChatMessage
from .user_location import UserLocation
from .financial import Transaction, TransactionType, TransactionCategory

__all__ = [
    'BaseModel',
    'Finca',
    'FarmType',
    'User',
    'Role',
    'is_role_valid_for_finca',
    'get_default_role_for_finca',
    'Animal', 'Animals',
    'Species',
    'Breed', 'Breeds',
    'Field', 'Fields',
    'Disease', 'Diseases',
    'AnimalDisease', 'AnimalDiseases',
    'AnimalField', 'AnimalFields',
    'Vaccination', 'Vaccinations',
    'Vaccine', 'Vaccines',
    'Medication', 'Medications',
    'Treatment', 'Treatments',
    'TreatmentMedication', 'TreatmentMedications',
    'TreatmentVaccine', 'TreatmentVaccines',
    'Control',
    'FoodType', 'FoodTypes',
    'GeneticImprovement', 'GeneticImprovements',
    'RouteAdministration',
    'AnimalImage',
    'ActivityLog',
    'AnimalAlertConfig',
    'AnimalAlert',
    'InventoryLot',
    'InventoryMovement',
    'ReproductiveEvent',
    'Offspring',
    'MilkProduction',
    'UserFinca',
    'PushSubscription',
    'MembershipRequest',
    'RequestStatus',
    'ApprovalStatus',
    'ChatMessage',
    'UserLocation',
    'Transaction',
    'TransactionType',
    'TransactionCategory',
]
