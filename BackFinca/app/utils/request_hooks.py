import json
import logging
from flask import request, current_app

def register_request_hooks(app):
    
    @app.after_request
    def force_json_response(response):
        try:
            if response.mimetype in ('application/json', 'text/csv', 'application/octet-stream'):
                return response
            data_prefix = (response.get_data(as_text=False) or b'')[:1]
            if data_prefix in (b'{', b'['):
                response.headers['Content-Type'] = 'application/json; charset=utf-8'
        except Exception:
            pass
        return response

    @app.after_request
    def attach_access_token_to_json(response):
        """Inyecta access_token en el cuerpo JSON si está presente."""
        try:
            data_bytes = response.get_data(as_text=False) or b''
            is_json_like = (response.mimetype and response.mimetype.startswith('application/json')) or (data_bytes[:1] in (b'{', b'['))
            if not is_json_like:
                return response

            token = None
            try:
                auth = request.headers.get('Authorization', '')
                if isinstance(auth, str) and auth.lower().startswith('bearer '):
                    token = auth.split(' ', 1)[1].strip()
                if not token:
                    cookie_name = current_app.config.get('JWT_ACCESS_COOKIE_NAME', 'access_token_cookie')
                    token = request.cookies.get(cookie_name)
            except Exception:
                token = None

            if not token:
                return response

            try:
                data_text = response.get_data(as_text=True) or ''
                payload = json.loads(data_text) if data_text else None
            except Exception:
                return response

            if isinstance(payload, dict):
                if 'success' in payload and ('data' in payload or 'error' in payload):
                    return response
                payload['access_token'] = token
                response.set_data(json.dumps(payload))
                response.headers['Content-Type'] = 'application/json; charset=utf-8'
        except Exception:
            pass
        return response
