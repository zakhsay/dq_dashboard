"""Import des modules de règles : chaque @rule s'enregistre dans REGISTRY."""
from . import contacts, identite, reglementaire  # noqa: F401
from .base import REGISTRY, Ctx, RuleOutput

__all__ = ["REGISTRY", "Ctx", "RuleOutput"]
