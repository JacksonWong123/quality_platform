from urllib.parse import unquote

from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert

from qp.db.models import Endpoint, Module, Service

HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def expand_refs(value, document, ancestors=frozenset()):
    if isinstance(value, list):
        return [expand_refs(item, document, ancestors) for item in value]
    if not isinstance(value, dict):
        return value
    ref = value.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/components/") and ref not in ancestors:
        target = document
        try:
            for part in unquote(ref[2:]).split("/"):
                target = target[part.replace("~1", "/").replace("~0", "~")]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Unknown OpenAPI reference: {ref}") from exc
        resolved = expand_refs(target, document, ancestors | {ref})
        siblings = {k: expand_refs(v, document, ancestors) for k, v in value.items() if k != "$ref"}
        return {**resolved, **siblings}
    return {k: expand_refs(v, document, ancestors) for k, v in value.items()}


async def sync_service(factory, *, name, base_url, document, openapi_url=None, common_headers=None):
    if not isinstance(document, dict) or not isinstance(document.get("paths"), dict):
        raise ValueError("OpenAPI document must contain a paths object")
    async with factory.begin() as s:
        values = dict(
            name=name,
            base_url=base_url,
            openapi_url=openapi_url,
            openapi_spec=document,
            common_headers=common_headers or {},
        )
        # Acquire the service row lock even on its first concurrent import.
        await s.execute(insert(Service).values(**values).on_duplicate_key_update(name=name))
        service = await s.scalar(select(Service).where(Service.name == name).with_for_update())
        for key, value in values.items():
            setattr(service, key, value)
        existing = {
            (e.method, e.path): e
            for e in await s.scalars(select(Endpoint).where(Endpoint.service_id == service.id))
        }
        modules = set(await s.scalars(select(Module.name).where(Module.service_id == service.id)))
        for path, item in document["paths"].items():
            for method, operation in item.items():
                if method not in HTTP_METHODS:
                    continue
                tag = (operation.get("tags") or ["default"])[0]
                if tag not in modules:
                    modules.add(tag)
                    s.add(Module(service_id=service.id, name=tag))
                key = (method.upper(), path)
                endpoint = existing.pop(key, None)
                if endpoint is None:
                    endpoint = Endpoint(service_id=service.id, method=key[0], path=path)
                    s.add(endpoint)
                endpoint.spec = expand_refs(operation, document)
                endpoint.summary = operation.get("summary")
                endpoint.tag = tag
                endpoint.is_deleted = False
        for endpoint in existing.values():
            endpoint.is_deleted = True
        return service.id
