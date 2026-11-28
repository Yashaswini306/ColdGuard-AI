"""
FastAPI Compatibility Patch for Starlette 1.x.
FastAPI 0.121.x passes and accesses on_startup and on_shutdown on starlette.routing.Router.
In Starlette 1.x, these attributes were moved to Lifespan.
This patch restores the attributes so FastAPI's include_router works seamlessly.
"""
import starlette.routing

if not getattr(starlette.routing.Router, "_patched_for_fastapi", False):
    orig_router_init = starlette.routing.Router.__init__

    def patched_router_init(self, *args, on_startup=None, on_shutdown=None, **kwargs):
        orig_router_init(self, *args, **kwargs)
        self.on_startup = [] if on_startup is None else list(on_startup)
        self.on_shutdown = [] if on_shutdown is None else list(on_shutdown)

    starlette.routing.Router.__init__ = patched_router_init
    starlette.routing.Router._patched_for_fastapi = True
