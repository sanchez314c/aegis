"""AEGIS Analyzer Registry — Discovers and manages all analysis engines."""
import importlib
import traceback
from typing import Optional


# Analyzer metadata definitions
ANALYZER_CATALOG = [
    {
        "id": "motion",
        "name": "Motion Analyzer",
        "description": "Optical flow tracking, motion vectors, velocity estimation",
        "category": "kinematics",
        "module": "analyzers.motion_analyzer",
        "class": "MotionAnalyzer",
    },
    {
        "id": "luminosity",
        "name": "Luminosity Analyzer",
        "description": "Light intensity analysis, pulse pattern detection, spectral estimation",
        "category": "electromagnetic",
        "module": "analyzers.luminosity_analyzer",
        "class": "LuminosityAnalyzer",
    },
    {
        "id": "atmospheric",
        "name": "Atmospheric Analyzer",
        "description": "Heat distortion, air displacement, atmospheric lensing effects",
        "category": "environmental",
        "module": "analyzers.atmospheric_analyzer",
        "class": "AtmosphericAnalyzer",
    },
    {
        "id": "physics",
        "name": "Physics Analyzer",
        "description": "Trajectory analysis, acceleration profiles, energy estimation",
        "category": "kinematics",
        "module": "analyzers.physics_analyzer",
        "class": "PhysicsAnalyzer",
    },
    {
        "id": "signature",
        "name": "Signature Analyzer",
        "description": "EM signatures, thermal profiles, propulsion signature detection",
        "category": "electromagnetic",
        "module": "analyzers.signature_analyzer",
        "class": "SignatureAnalyzer",
    },
    {
        "id": "ml_classifier",
        "name": "ML Classifier",
        "description": "Machine learning pattern classification and anomaly scoring",
        "category": "classification",
        "module": "analyzers.ml_classifier",
        "class": "MLClassifier",
    },
    {
        "id": "depth",
        "name": "Depth Analyzer",
        "description": "Monocular depth estimation using MiDaS neural network",
        "category": "spatial",
        "module": "analyzers.depth_analyzer",
        "class": "DepthAnalyzer",
    },
    {
        "id": "acoustic",
        "name": "Acoustic Analyzer",
        "description": "Audio frequency analysis, infrasound detection, spectral patterns",
        "category": "acoustic",
        "module": "analyzers.acoustic_analyzer",
        "class": "AcousticAnalyzer",
    },
    {
        "id": "environmental",
        "name": "Environmental Analyzer",
        "description": "Environmental context extraction, weather correlation",
        "category": "environmental",
        "module": "analyzers.environmental_analyzer",
        "class": "EnvironmentalAnalyzer",
    },
    {
        "id": "trajectory",
        "name": "Trajectory Predictor",
        "description": "Motion prediction, path extrapolation, behavior modeling",
        "category": "kinematics",
        "module": "analyzers.trajectory_predictor",
        "class": "TrajectoryPredictor",
    },
    {
        "id": "multispectral",
        "name": "Multispectral Analyzer",
        "description": "Multi-band spectral analysis, thermal band extraction",
        "category": "electromagnetic",
        "module": "analyzers.multispectral_analyzer",
        "class": "MultispectralAnalyzer",
    },
    {
        "id": "light_reconstruction",
        "name": "Light Reconstruction Analyzer",
        "description": "3D light source reconstruction from video frames",
        "category": "spatial",
        "module": "analyzers.light_reconstruction_analyzer",
        "class": "LightReconstructionAnalyzer",
    },
    {
        "id": "reconstruction",
        "name": "3D Reconstruction Analyzer",
        "description": "3D object shape reconstruction from multiple views",
        "category": "spatial",
        "module": "analyzers.reconstruction_analyzer",
        "class": "ReconstructionAnalyzer",
    },
    {
        "id": "stereo_vision",
        "name": "Stereo Vision Analyzer",
        "description": "Stereo depth estimation, parallax analysis, 3D positioning",
        "category": "spatial",
        "module": "analyzers.stereo_vision_analyzer",
        "class": "StereoVisionAnalyzer",
    },
    {
        "id": "database_matcher",
        "name": "Database Matcher",
        "description": "Pattern matching against known UAP/aircraft signature databases",
        "category": "classification",
        "module": "analyzers.database_matcher",
        "class": "DatabaseMatcher",
    },
    {
        "id": "dimensional",
        "name": "Dimensional Analyzer",
        "description": "Object dimensional analysis, size estimation, aspect ratios",
        "category": "spatial",
        "module": "analyzers.dimensional_analyzer",
        "class": "DimensionalAnalyzer",
    },
]


class AnalyzerRegistry:
    """Registry that discovers and manages all AEGIS analyzers."""

    def __init__(self):
        self._catalog = {a["id"]: a for a in ANALYZER_CATALOG}
        self._instances: dict[str, object] = {}
        self._available: set[str] = set()
        self._probe_all()

    def _probe_all(self):
        """Probe which analyzers can be imported."""
        for aid, meta in self._catalog.items():
            try:
                mod = importlib.import_module(meta["module"])
                cls = getattr(mod, meta["class"])
                self._available.add(aid)
            except Exception:
                # Analyzer not available (missing deps, etc.)
                pass

        print(f"[Registry] {len(self._available)}/{len(self._catalog)} analyzers available")

    def list_analyzers(self) -> list[dict]:
        """Return metadata for all registered analyzers."""
        result = []
        for aid, meta in self._catalog.items():
            result.append({
                "id": meta["id"],
                "name": meta["name"],
                "description": meta["description"],
                "category": meta["category"],
                "available": aid in self._available,
            })
        return result

    def get_analyzer(self, analyzer_id: str) -> Optional[object]:
        """Get or create an analyzer instance."""
        if analyzer_id not in self._catalog:
            return None

        if analyzer_id not in self._available:
            return None

        if analyzer_id not in self._instances:
            meta = self._catalog[analyzer_id]
            try:
                mod = importlib.import_module(meta["module"])
                cls = getattr(mod, meta["class"])
                # Initialize with default config
                self._instances[analyzer_id] = cls(config={})
            except Exception as e:
                print(f"[Registry] Failed to instantiate {analyzer_id}: {e}")
                traceback.print_exc()
                return None

        return self._instances[analyzer_id]
