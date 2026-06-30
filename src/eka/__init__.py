"""Enterprise Knowledge Assistant (EKA).

A production-grade Retrieval-Augmented Generation (RAG) platform.

The package follows a Clean Architecture layout:

* ``eka.domain``         -- enterprise business rules (framework-free).
* ``eka.application``    -- use cases orchestrating the domain.
* ``eka.infrastructure``-- adapters implementing the domain ports.
* ``eka.api``            -- HTTP delivery layer (FastAPI).
* ``eka.core``           -- cross-cutting concerns (config, logging, errors).
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
