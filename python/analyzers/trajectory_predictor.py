"""AEGIS Wrapper — TrajectoryPredictor"""
from ._loader import load_uap_class

try:
    TrajectoryPredictor = load_uap_class("trajectory_predictor.py", "TrajectoryPredictor")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load TrajectoryPredictor: {e}")

    class TrajectoryPredictor:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "TrajectoryPredictor"}
