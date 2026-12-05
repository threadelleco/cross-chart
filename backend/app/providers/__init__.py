"""Provider-independent AI adapters.

Each provider (any image or text model vendor) implements the abstract
interfaces in ``base``. The rest of the app depends only on those interfaces,
never on a vendor SDK. No concrete provider is implemented in Phase 0.
"""
