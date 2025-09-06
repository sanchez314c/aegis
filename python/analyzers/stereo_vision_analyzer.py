"""AEGIS Wrapper — StereoVisionAnalyzer"""
from ._loader import load_uap_class

try:
    StereoVisionAnalyzer = load_uap_class("stereo_vision_analyzer.py", "StereoVisionAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load StereoVisionAnalyzer: {e}")

    class StereoVisionAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "StereoVisionAnalyzer"}
