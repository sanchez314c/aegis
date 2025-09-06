"""AEGIS Analysis Manager — Orchestrates analyzer execution pipeline."""
import asyncio
import traceback
from datetime import datetime
from typing import Callable, Optional


class AnalysisManager:
    def __init__(self, registry):
        self.registry = registry
        self._analyses: dict[str, dict] = {}
        self._cancel_flags: dict[str, bool] = {}

    async def run_analysis(
        self,
        analysis_id: str,
        media_path: str,
        analyzer_ids: list[str],
        options: dict,
        progress_callback: Optional[Callable] = None,
    ):
        """Run a series of analyzers on media file."""
        self._analyses[analysis_id] = {
            "id": analysis_id,
            "status": "running",
            "progress": 0.0,
            "current_analyzer": None,
            "started_at": datetime.utcnow().isoformat(),
            "completed_at": None,
            "error": None,
            "results": {},
            "errors": {},
        }
        self._cancel_flags[analysis_id] = False

        total = len(analyzer_ids)

        for i, aid in enumerate(analyzer_ids):
            if self._cancel_flags.get(analysis_id):
                self._analyses[analysis_id]["status"] = "cancelled"
                break

            self._analyses[analysis_id]["current_analyzer"] = aid
            self._analyses[analysis_id]["progress"] = i / total

            if progress_callback:
                await progress_callback(analysis_id, {
                    "type": "progress",
                    "analyzer": aid,
                    "progress": i / total,
                    "step": i + 1,
                    "total": total,
                })

            try:
                analyzer = self.registry.get_analyzer(aid)
                if not analyzer:
                    self._analyses[analysis_id]["errors"][aid] = f"Analyzer '{aid}' not found"
                    continue

                # Run analyzer in thread pool to avoid blocking
                result = await asyncio.get_event_loop().run_in_executor(
                    None, analyzer.analyze, media_path, options
                )

                self._analyses[analysis_id]["results"][aid] = result

                if progress_callback:
                    await progress_callback(analysis_id, {
                        "type": "analyzer_complete",
                        "analyzer": aid,
                        "progress": (i + 1) / total,
                        "result_summary": _summarize_result(result),
                    })

            except Exception as e:
                error_msg = f"{type(e).__name__}: {str(e)}"
                self._analyses[analysis_id]["errors"][aid] = error_msg
                if progress_callback:
                    await progress_callback(analysis_id, {
                        "type": "analyzer_error",
                        "analyzer": aid,
                        "error": error_msg,
                    })
                traceback.print_exc()

        # Finalize
        status = self._analyses[analysis_id]
        if status["status"] != "cancelled":
            status["status"] = "completed" if not status["errors"] else "completed_with_errors"
        status["progress"] = 1.0
        status["current_analyzer"] = None
        status["completed_at"] = datetime.utcnow().isoformat()

        if progress_callback:
            await progress_callback(analysis_id, {
                "type": "complete",
                "status": status["status"],
                "progress": 1.0,
            })

        # Clean up cancel flag
        self._cancel_flags.pop(analysis_id, None)

    def get_status(self, analysis_id: str) -> Optional[dict]:
        analysis = self._analyses.get(analysis_id)
        if not analysis:
            return None
        return {
            "id": analysis["id"],
            "status": analysis["status"],
            "progress": analysis["progress"],
            "current_analyzer": analysis["current_analyzer"],
            "started_at": analysis["started_at"],
            "completed_at": analysis["completed_at"],
            "error": analysis.get("error"),
        }

    def get_result(self, analysis_id: str) -> Optional[dict]:
        analysis = self._analyses.get(analysis_id)
        if not analysis:
            return None
        return {
            "id": analysis["id"],
            "status": analysis["status"],
            "results": analysis["results"],
            "errors": analysis["errors"],
        }

    def cancel(self, analysis_id: str) -> bool:
        if analysis_id not in self._analyses:
            return False
        if self._analyses[analysis_id]["status"] in ("completed", "cancelled", "completed_with_errors"):
            return False
        self._cancel_flags[analysis_id] = True
        return True


def _summarize_result(result: dict) -> dict:
    """Create a brief summary of analyzer result for progress updates."""
    if not isinstance(result, dict):
        return {"type": type(result).__name__}
    summary = {}
    if "anomaly_score" in result:
        summary["anomaly_score"] = result["anomaly_score"]
    if "classification" in result:
        summary["classification"] = result["classification"]
    if "confidence" in result:
        summary["confidence"] = result["confidence"]
    if "findings" in result:
        summary["findings_count"] = len(result["findings"]) if isinstance(result["findings"], list) else 1
    return summary or {"keys": list(result.keys())[:5]}
