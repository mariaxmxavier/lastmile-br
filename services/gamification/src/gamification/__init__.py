"""Gamification service: missions, badges, Fidelidade loyalty tier and city ranking."""

from gamification.bootstrap import build_service, seed
from gamification.service_layer.service import GamificationService

__all__ = ["GamificationService", "build_service", "seed"]
