"""Engagement scraper stub. Full implementation deferred to Phase 6."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class EngagementScraper:
    """Stub for Phase 5. Full implementation deferred to Phase 6."""

    async def schedule_scrape(self, draft_id: str, posted_url: str) -> None:
        """Schedule engagement scrape. Currently logs intent only."""
        logger.info(
            "Engagement scrape scheduled (stub): draft=%s url=%s",
            draft_id,
            posted_url,
        )
