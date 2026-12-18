"""Spec-only targets: a served OpenAPI document and a health route, nothing else.

`clrsig agent-readiness` reads a spec and sends no request, so these targets implement no operation,
keep no store and have no reset route. They are not API families.
"""

from fastapi import APIRouter, Request, Response

from app.config import Settings
from app.specs import render_spec


def build_spec_only_router(prefix: str, spec_file: str, settings: Settings) -> APIRouter:
    router = APIRouter(prefix=prefix)

    @router.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @router.get("/openapi.yaml", include_in_schema=False)
    async def openapi_yaml(request: Request) -> Response:
        base = (settings.public_base_url or str(request.base_url)).rstrip("/")
        return Response(content=render_spec(spec_file, f"{base}{prefix}"), media_type="application/yaml")

    return router
