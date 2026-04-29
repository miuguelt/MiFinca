"""
Namespace de Búsqueda Semántica (P3.4)
Expone endpoints para búsqueda vectorial
"""

from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required, get_jwt_identity
from flask import request

from app.services.semantic_search_service import semantic_search_service
from app.utils.tenant_context import require_finca_access
from app.utils.response import success_response, error_response

search_ns = Namespace(
    'search',
    description='Búsqueda semántica unificada',
    path='/search'
)

# Modelos de respuesta
search_result_model = search_ns.model('SearchResult', {
    'id': fields.Integer(description='ID del resultado'),
    'name': fields.String(description='Nombre'),
    'title': fields.String(description='Título'),
    'description': fields.String(description='Descripción'),
    'score': fields.Float(description='Score de similitud (0-1)'),
    'type': fields.String(description='Tipo: animal, treatment, etc.'),
    'url': fields.String(description='URL para navegar'),
})

search_response_model = search_ns.model('SearchResponse', {
    'animals': fields.List(fields.Nested(search_result_model)),
    'records': fields.List(fields.Nested(search_result_model)),
})


@search_ns.route('/')
class SearchResource(Resource):
    """Búsqueda semántica unificada"""
    
    @jwt_required()
    @require_finca_access
    @search_ns.doc(
        'search_unified',
        params={
            'q': {'description': 'Query de búsqueda', 'type': 'string', 'required': True},
            'limit': {'description': 'Límite de resultados', 'type': 'integer', 'default': 20},
        },
        responses={
            200: 'Resultados de búsqueda',
            400: 'Query inválido',
            403: 'Sin acceso a la finca'
        }
    )
    @search_ns.marshal_with(search_response_model)
    def get(self):
        """
        Realiza búsqueda semántica unificada.
        
        Busca en animales, tratamientos, vacunaciones y controles.
        """
        query = request.args.get('q', '').strip()
        limit = min(int(request.args.get('limit', 20)), 50)
        
        if not query:
            return error_response('Query de búsqueda requerido', 400)
        
        if len(query) < 2:
            return error_response('Query debe tener al menos 2 caracteres', 400)
        
        # Obtener finca del usuario
        user = get_jwt_identity()
        finca_id = user.get('finca_id')
        
        if not finca_id:
            return error_response('Finca no seleccionada', 400)
        
        # Realizar búsqueda
        results = semantic_search_service.unified_search(
            query=query,
            finca_id=finca_id,
            limit=limit
        )
        
        return success_response(data=results)


@search_ns.route('/animals')
class AnimalSearchResource(Resource):
    """Búsqueda específica de animales"""
    
    @jwt_required()
    @require_finca_access
    @search_ns.doc(
        'search_animals',
        params={
            'q': {'description': 'Query de búsqueda', 'type': 'string', 'required': True},
            'limit': {'description': 'Límite de resultados', 'type': 'integer', 'default': 20},
            'include_inactive': {'description': 'Incluir animales inactivos', 'type': 'boolean', 'default': False},
        }
    )
    def get(self):
        """Busca animales por nombre, ID, especie o raza"""
        query = request.args.get('q', '').strip()
        limit = min(int(request.args.get('limit', 20)), 50)
        include_inactive = request.args.get('include_inactive', 'false').lower() == 'true'
        
        if not query or len(query) < 2:
            return error_response('Query debe tener al menos 2 caracteres', 400)
        
        user = get_jwt_identity()
        finca_id = user.get('finca_id')
        
        if not finca_id:
            return error_response('Finca no seleccionada', 400)
        
        results = semantic_search_service.search_animals(
            query=query,
            finca_id=finca_id,
            limit=limit,
            include_inactive=include_inactive
        )
        
        return success_response(data={'results': results})
