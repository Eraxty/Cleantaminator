"""Tests for supported purifier model identifiers and shared MIoT mapping."""
from pathlib import Path
import runpy

INTEGRATION_DIR = Path(__file__).parents[1] / "homeassistant" / "custom_components" / "xiaomi_air_purifier_4_compact"
CONST = runpy.run_path(str(INTEGRATION_DIR / "const.py"))
DEFAULT_MODEL = CONST["DEFAULT_MODEL"]
SUPPORTED_MODELS = CONST["SUPPORTED_MODELS"]
POLLED_PROPERTIES = CONST["POLLED_PROPERTIES"]
Prop = CONST["Prop"]


def test_cpa4m_is_supported_without_changing_default_model():
    assert "xiaomi.airp.cpa4" in SUPPORTED_MODELS
    assert "xiaomi.airp.cpa4m" in SUPPORTED_MODELS
    assert DEFAULT_MODEL == "xiaomi.airp.cpa4"


def test_both_models_use_the_existing_cpa4_property_map():
    assert POLLED_PROPERTIES[Prop.PM25] == (3, 4)
    assert POLLED_PROPERTIES[Prop.FILTER_LIFE] == (4, 1)
    assert POLLED_PROPERTIES[Prop.FILTER_USED_TIME] == (4, 3)
    assert POLLED_PROPERTIES[Prop.FILTER_LEFT_TIME] == (4, 4)
    assert POLLED_PROPERTIES[Prop.MOTOR_SPEED] == (9, 1)
    assert POLLED_PROPERTIES[Prop.FAVORITE_LEVEL] == (9, 11)
