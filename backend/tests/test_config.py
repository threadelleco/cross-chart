from app.core.config import PROJECT_ROOT, Settings


def test_blank_values_in_env_file_fall_back_to_defaults():
    s = Settings(THREADELLE_STORAGE_DIR="", THREADELLE_DATABASE_URL="")
    assert s.storage_dir == PROJECT_ROOT / "storage"
    assert s.resolved_database_url.endswith("/storage/threadelle.db")


def test_relative_storage_dir_is_relative_to_project_root():
    s = Settings(THREADELLE_STORAGE_DIR="data")
    assert s.storage_dir == PROJECT_ROOT / "data"
