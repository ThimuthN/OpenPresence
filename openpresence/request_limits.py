"""Authenticate mutations before parsing and bound actual ASGI request bodies."""
import secrets
from starlette.datastructures import Headers
from starlette.responses import JSONResponse


class BoundedRequests:
    def __init__(self, app, *, owner_token, authorize_delegate, limits):
        self.app = app
        self.owner_token = owner_token
        self.authorize_delegate = authorize_delegate
        self.limits = limits

    async def __call__(self, scope, receive, send):
        path = scope.get('path', '')
        if scope['type'] != 'http' or not path.startswith('/api/') or scope['method'] not in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)

        async def reject(status, detail):
            await JSONResponse({'detail': detail}, status_code=status)(scope, receive, send)

        if path in {'/api/delegation/proposal', '/api/delegation/run-assignment'}:
            try:
                self.authorize_delegate(headers.get('x-op-delegate', ''))
            except PermissionError:
                return await reject(403, 'Pairing missing, expired or revoked.')
        elif not secrets.compare_digest(headers.get('x-op-token', '').encode(), self.owner_token.encode()):
            return await reject(403, 'Invalid session token. Reload the app.')
        limit = self.limits.get(path, 4 * 1024 * 1024)
        lengths = headers.getlist('content-length')
        declared = None
        if lengths:
            raw = lengths[0]
            if len(lengths) != 1 or not raw.isascii() or not raw.isdecimal() or len(raw) > 10:
                return await reject(400, 'Invalid Content-Length.')
            declared = int(raw)
            if declared > limit:
                return await reject(413, 'Request exceeds its size limit.')
        # The whole request is bounded before JSON/multipart parsing. These endpoints
        # already require complete bodies. Replay once and preserve disconnect events.
        body = bytearray()
        while True:
            event = await receive()
            if event['type'] == 'http.disconnect':
                return
            chunk = event.get('body', b'')
            if len(body) + len(chunk) > limit:
                return await reject(413, 'Request exceeds its size limit.')
            body.extend(chunk)
            if not event.get('more_body', False):
                break
        if declared is not None and declared != len(body):
            return await reject(400, 'Request length does not match Content-Length.')
        payload = bytes(body)
        del body
        delivered = False

        async def replay():
            nonlocal delivered, payload
            if delivered:
                return await receive()
            delivered = True
            event = {'type': 'http.request', 'body': payload, 'more_body': False}
            payload = b''
            return event

        await self.app(scope, replay, send)
