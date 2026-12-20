"""Merged catalogue of the added international and Chinese domain templates."""
from __future__ import annotations

from .template_pack_std import STD_TEMPLATES
from .template_pack_zh import ZH_TEMPLATES

EXTRA_TEMPLATES: dict = {}
EXTRA_TEMPLATES.update(STD_TEMPLATES)
EXTRA_TEMPLATES.update(ZH_TEMPLATES)