"""Teleion Opportunity × Situation × Use-Case Strategic Ideation Engine."""

from .opportunity_engine import (
    ARENAS,
    compute_composite_score,
    export_markdown_playbook,
    filter_opportunities,
    load_opportunities,
    match_situation,
    rank_opportunities,
    validate_opportunities,
)

__all__ = [
    "ARENAS",
    "compute_composite_score",
    "export_markdown_playbook",
    "filter_opportunities",
    "load_opportunities",
    "match_situation",
    "rank_opportunities",
    "validate_opportunities",
]
