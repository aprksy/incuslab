import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).parent / ".env", verbose=True)

class Config:
    SSH_USER = os.getenv("INCUSLAB_SSH_USER", "")
    SSH_KEY_PATH = Path(os.getenv("INCUSLAB_SSH_KEY_PATH", f"/home/{SSH_USER}/.ssh/id_rsa"))
    SSH_CONFIG_PATH = Path(os.getenv("INCUSLAB_SSH_CONFIG_PATH", f"/home/{SSH_USER}/.ssh/incus_config"))
    HOSTS_FILE_PATH = Path(os.getenv("INCUSLAB_HOSTS_FILE_PATH", "/tmp/incus_hosts"))
    LOG_LEVEL = os.getenv("INCUSLAB_LOG_LEVEL", "INFO").upper()
    EVENT_TYPES = [t.strip() for t in os.getenv("INCUSLAB_EVENT_TYPES", "lifecycle").split(",") if t.strip()]
    WAIT_FOR_INSTANCE_SEC = 2
    # Shared Storage
    SHARED_STORAGE_ROOT = Path(os.getenv("INCUSLAB_SHARED_STORAGE_ROOT", "/home/aprksy/shared-storage"))

    @classmethod
    def validate(cls):
        if not cls.SSH_KEY_PATH.exists():
            raise RuntimeError(f"SSH key not found: {cls.SSH_KEY_PATH}")
        parent = cls.SSH_CONFIG_PATH.parent
        if not parent.is_dir():
            raise RuntimeError(f"Parent dir not writable: {parent}")
        
        # Validate shared storage path
        if not cls.SHARED_STORAGE_ROOT.is_absolute():
            raise RuntimeError("SHARED_STORAGE_ROOT must be an absolute path")
        try:
            cls.SHARED_STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
            # Test write
            test_file = cls.SHARED_STORAGE_ROOT / ".test_write"
            test_file.write_text("ok")
            test_file.unlink()
        except Exception as e:
            raise RuntimeError(f"Cannot write to SHARED_STORAGE_ROOT ({cls.SHARED_STORAGE_ROOT}): {e}")