"""Process entry point.

``create_app`` is referenced as an import string so uvicorn can enable
reloading and multiple workers. ``main()`` is exposed as the ``eka`` console
script (see ``pyproject.toml``).
"""

from __future__ import annotations

import uvicorn

from eka.api.app import create_app
from eka.core.config import get_settings

# Module-level ASGI app for `uvicorn eka.main:app` and Docker/Gunicorn.
app = create_app()


def main() -> None:
    """Run the development server."""
    settings = get_settings()
    uvicorn.run(
        "eka.main:app",
        host="0.0.0.0",  # listen on all interfaces (containers/orchestrators)
        port=8000,
        reload=not settings.is_production,
        log_config=None,  # logging is configured by `configure_logging`
    )


if __name__ == "__main__":
    main()
