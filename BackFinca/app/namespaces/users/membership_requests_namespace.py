from flask import request
from app.models.membership_request import MembershipRequest, RequestStatus
from app.models.user import User, ApprovalStatus
from app.models.user_finca import UserFinca
from app.utils.namespace_helpers import create_optimized_namespace
from flask_restx import Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.utils.response_handler import APIResponse
from app.utils.tenant_context import get_current_finca_id
from app.services.push_notification_service import PushNotificationService
from app import db
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

membership_ns = create_optimized_namespace(
    name='membership',
    description='🛡️ Gestión de Solicitudes de Membresía',
    model_class=MembershipRequest,
    path='/membership'
)

# Modelos de entrada
request_input_model = membership_ns.model('MembershipRequestInput', {
    'finca_id': fields.Integer(required=True, description='ID de la finca a la que desea unirse'),
    'requested_role': fields.String(required=True, description='Rol solicitado'),
    'message': fields.String(description='Mensaje para el administrador')
})

approval_input_model = membership_ns.model('MembershipApprovalInput', {
    'role': fields.String(required=True, description='Rol final asignado')
})

@membership_ns.route('/request')
class MembershipRequestResource(Resource):
    @membership_ns.doc('create_membership_request', security=['Bearer'])
    @membership_ns.expect(request_input_model)
    @jwt_required()
    def post(self):
        """Usuario solicita unirse a una finca"""
        try:
            user_id = get_jwt_identity()
            data = request.json
            
            finca_id = data.get('finca_id')
            requested_role = data.get('requested_role')
            message = data.get('message')
            
            # Verificar si ya existe una solicitud pendiente
            existing = MembershipRequest.query.filter_by(
                user_id=user_id, 
                finca_id=finca_id, 
                status=RequestStatus.Pending
            ).first()
            
            if existing:
                return APIResponse.error('Ya tienes una solicitud pendiente para esta finca', status_code=400)
                
            # Verificar si ya es miembro
            is_member = UserFinca.query.filter_by(user_id=user_id, finca_id=finca_id).first()
            if is_member:
                return APIResponse.error('Ya eres miembro de esta finca', status_code=400)
                
            new_request = MembershipRequest.create(
                user_id=user_id,
                finca_id=finca_id,
                requested_role=requested_role,
                message=message,
                status=RequestStatus.Pending,
                commit=True
            )
            
            # Enviar notificación push al administrador de la finca
            try:
                user = User.get_by_id(user_id)
                PushNotificationService.send_membership_request_notification(
                    request_id=new_request.id,
                    finca_id=finca_id,
                    user_name=user.fullname if user else 'Un usuario'
                )
            except Exception as notify_err:
                logger.warning('No se pudo enviar notificación de membresía: %s', notify_err)
            
            return APIResponse.success(
                data=new_request.to_namespace_dict(), 
                message='Solicitud enviada correctamente. Espera la aprobación del administrador.'
            )
        except Exception as e:
            logger.error('Error creando solicitud de membresía: %s', e)
            return APIResponse.error('Error al enviar la solicitud', details={'error': str(e)}, status_code=500)

@membership_ns.route('/pending')
class PendingRequestsResource(Resource):
    @membership_ns.doc('get_pending_requests', security=['Bearer'])
    @jwt_required()
    def get(self):
        """Obtiene solicitudes pendientes para la finca actual (solo para admins)"""
        try:
            finca_id = get_current_finca_id()
            if not finca_id:
                return APIResponse.error('Contexto de finca no encontrado', status_code=400)
                
            requests = MembershipRequest.query.filter_by(
                finca_id=finca_id, 
                status=RequestStatus.Pending
            ).all()
            
            return APIResponse.success(
                data=[r.to_namespace_dict(include_relations=True) for r in requests],
                message='Solicitudes pendientes obtenidas'
            )
        except Exception as e:
            logger.error('Error obteniendo solicitudes pendientes: %s', e)
            return APIResponse.error('Error al obtener solicitudes', status_code=500)

@membership_ns.route('/pending/count')
class PendingCountResource(Resource):
    @membership_ns.doc('get_pending_count', security=['Bearer'])
    @jwt_required()
    def get(self):
        """Obtiene el conteo de solicitudes pendientes para la finca actual"""
        try:
            finca_id = get_current_finca_id()
            if not finca_id:
                return APIResponse.error('Contexto de finca no encontrado', status_code=400)
                
            count = MembershipRequest.query.filter_by(
                finca_id=finca_id, 
                status=RequestStatus.Pending
            ).count()
            
            return APIResponse.success(
                data={'count': count},
                message='Conteo de solicitudes pendientes obtenido'
            )
        except Exception as e:
            logger.error('Error obteniendo conteo de solicitudes pendientes: %s', e)
            return APIResponse.error('Error al obtener conteo', status_code=500)

@membership_ns.route('/<int:request_id>/approve')
class ApproveRequestResource(Resource):
    @membership_ns.doc('approve_membership_request', security=['Bearer'])
    @membership_ns.expect(approval_input_model)
    @jwt_required()
    def post(self, request_id):
        """Administrador aprueba una solicitud"""
        try:
            admin_id = get_jwt_identity()
            finca_id = get_current_finca_id()
            data = request.json
            role = data.get('role')
            
            m_request = MembershipRequest.get_by_id(request_id)
            if not m_request:
                return APIResponse.error('Solicitud no encontrada', status_code=404)
                
            if m_request.finca_id != finca_id:
                return APIResponse.error('No tienes permisos para aprobar esta solicitud', status_code=403)
                
            if m_request.status != RequestStatus.Pending:
                return APIResponse.error('Esta solicitud ya ha sido procesada', status_code=400)
                
            # Aprobar solicitud
            m_request.update(
                status=RequestStatus.Approved,
                processed_by=admin_id,
                processed_at=datetime.utcnow(),
                commit=False
            )
            
            # Asignar a la finca
            UserFinca.assign(
                user_id=m_request.user_id,
                finca_id=m_request.finca_id,
                role=role or m_request.requested_role,
                is_active=True,
                commit=False
            )
            
            # Si el usuario estaba pendiente de aprobación global, activarlo
            target_user = User.get_by_id(m_request.user_id)
            if target_user and target_user.approval_status == ApprovalStatus.Pending:
                target_user.update(approval_status=ApprovalStatus.Approved, commit=False)
            
            db.session.commit()
            
            return APIResponse.success(message='Solicitud aprobada y usuario asignado a la finca')
        except Exception as e:
            db.session.rollback()
            logger.error('Error aprobando solicitud: %s', e)
            return APIResponse.error('Error al procesar la aprobación', status_code=500)

@membership_ns.route('/<int:request_id>/reject')
class RejectRequestResource(Resource):
    @membership_ns.doc('reject_membership_request', security=['Bearer'])
    @jwt_required()
    def post(self, request_id):
        """Administrador rechaza una solicitud"""
        try:
            admin_id = get_jwt_identity()
            finca_id = get_current_finca_id()
            
            m_request = MembershipRequest.get_by_id(request_id)
            if not m_request:
                return APIResponse.error('Solicitud no encontrada', status_code=404)
                
            if m_request.finca_id != finca_id:
                return APIResponse.error('No tienes permisos para procesar esta solicitud', status_code=403)
                
            m_request.update(
                status=RequestStatus.Rejected,
                processed_by=admin_id,
                processed_at=datetime.utcnow(),
                commit=True
            )
            
            return APIResponse.success(message='Solicitud rechazada')
        except Exception as e:
            logger.error('Error rechazando solicitud: %s', e)
            return APIResponse.error('Error al procesar el rechazo', status_code=500)
