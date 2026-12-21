"""FastAPI application entrypoint for Social Cove engine."""

from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from social_cove import __version__
from social_cove.api.routes import router, set_start_time
from social_cove.config import get_settings
from social_cove.db.schema import init_db
from social_cove.embeddings.encoder import EmbeddingEncoder
from social_cove.embeddings.store import VectorStore
from social_cove.graph.concept_graph import ConceptGraph
from social_cove.loop.scheduler import CycleScheduler

logger = logging.getLogger("social_cove")

# ---------------------------------------------------------------------------
# Background processing loop
# ---------------------------------------------------------------------------


async def _background_loop(app: FastAPI) -> None:
    """Run scheduler.run_cycle() on the configured interval until shutdown."""
    while True:
        try:
            await asyncio.to_thread(app.state.scheduler.run_cycle)
        except asyncio.CancelledError:
            logger.info("Background loop cancelled")
            break
        except Exception as exc:
            logger.error("Cycle error: %s", exc, exc_info=True)
        await asyncio.sleep(app.state.settings.cycle_interval_seconds)


# ---------------------------------------------------------------------------
# Lifespan context manager
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: init DB, encoder, store, graph, scheduler. Shutdown: checkpoint."""
    settings = get_settings()
    app.state.settings = settings

    # Record startup time for uptime tracking
    start_t = time.time()
    set_start_time(start_t)

    # 1. Init DB
    logger.info("Initialising database at %s", settings.db_path)
    db_conn = init_db(settings.db_path)
    app.state.db_conn = db_conn

    # 2. Load embedding encoder singleton
    logger.info("Loading embedding encoder: %s on %s", settings.embedding_model, settings.embedding_device)
    encoder = EmbeddingEncoder.get(
        model_name=settings.embedding_model,
        device=settings.embedding_device,
    )
    app.state.encoder = encoder

    # 3. Init vector store
    logger.info("Initialising vector store at %s", settings.chroma_path)
    store = VectorStore(persist_path=settings.chroma_path)
    app.state.store = store

    # 4. Load or create concept graph
    graph_path = Path(settings.graph_path)
    if graph_path.exists():
        logger.info("Loading concept graph from %s", graph_path)
        graph = ConceptGraph.load(graph_path)
    else:
        logger.info("Creating new concept graph")
        graph = ConceptGraph()
    app.state.graph = graph

    # 5. Create scheduler
    scheduler = CycleScheduler(
        settings=settings,
        db_conn=db_conn,
        encoder=encoder,
        store=store,
        graph=graph,
    )
    app.state.scheduler = scheduler

    # 6. Start background processing loop
    bg_task = asyncio.create_task(_background_loop(app))
    app.state.bg_task = bg_task

    logger.info("Social Cove engine v%s started on port %d", __version__, settings.port)

    yield

    # --- Shutdown ---
    logger.info("Shutting down Social Cove engine")

    # Cancel background loop
    bg_task.cancel()
    try:
        await bg_task
    except asyncio.CancelledError:
        pass

    # Checkpoint graph before exit
    try:
        graph.checkpoint(graph_path)
        logger.info("Graph checkpointed on shutdown")
    except Exception:
        logger.exception("Failed to checkpoint graph on shutdown")

    # Close DB connection
    try:
        db_conn.close()
    except Exception:
        logger.exception("Failed to close DB connection")


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    application = FastAPI(
        title="Social Cove Engine",
        version=__version__,
        lifespan=lifespan,
    )

    # CORS for local dev
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(router)

    return application


app = create_app()

# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    settings = get_settings()
    uvicorn.run(
        "social_cove.main:app",
        host="0.0.0.0",
        port=settings.port,
        log_level="info",
    )
