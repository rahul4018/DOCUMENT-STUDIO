import pytest


@pytest.fixture(autouse=True)
def _media_dirs(settings, tmp_path):
    settings.STORAGE_ROOT = tmp_path
    settings.PRIVATE_STORAGE = tmp_path / "private"
    settings.OUTPUT_STORAGE = tmp_path / "outputs"
    settings.TEMP_STORAGE = tmp_path / "temporary"
    settings.QUARANTINE_STORAGE = tmp_path / "quarantine"
    for p in (
        settings.PRIVATE_STORAGE,
        settings.OUTPUT_STORAGE,
        settings.TEMP_STORAGE,
        settings.QUARANTINE_STORAGE,
    ):
        p.mkdir(parents=True, exist_ok=True)
