"""
Automatically creates and mounts a shared host directory for each container.
Host path: <SHARED_STORAGE_ROOT>/<container-name>
Mount path inside container: /shared
"""

import logging
import subprocess
from pathlib import Path
from config import Config

logger = logging.getLogger(__name__)

INTERESTED_ACTIONS = {
    "instance-created",
}

def handle_event(event) -> None:
    metadata = event.get("metadata", {})
    action = metadata.get("action")
    etype = event.get("type")
    name = metadata.get("name", "unknown")

    if etype != "lifecycle" or action not in INTERESTED_ACTIONS:
        return

    logger.info(f"📁 Handling container creation: {name}")

    # --- Step 1: Create host directory ---
    host_dir: Path = Config.SHARED_STORAGE_ROOT / name
    try:
        host_dir.mkdir(exist_ok=True)
        # Set ownership: assume container runs as user with UID 1000
        subprocess.run(
            ["chown", "-R", "1000:1000", str(host_dir)],
            check=True,
            timeout=5
        )
        logger.debug(f"✅ Created and chowned host dir: {host_dir}")
    except Exception as e:
        logger.error(f"❌ Failed to create or set permissions on {host_dir}: {e}")
        return  # Don't continue if mount won't work

    # --- Step 2: Add Incus bind mount device ---
    device_config = {
        "path": "/shared",
        "source": str(host_dir),
        "type": "disk",
    }

    try:
        # Use incus config device add
        cmd = [
            "incus", "config", "device", "add",
            name,
            "shared-storage",  # device name
            "disk",
            f"path={device_config['path']}",
            f"source={device_config['source']}"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

        if result.returncode == 0:
            logger.info(f"✅ Mounted {host_dir} → {name}:/shared")
        else:
            error_msg = result.stderr.strip()
            if "already has a device" in error_msg:
                logger.warning(f"⚠️ Container {name} already has a 'shared-storage' device.")
            else:
                logger.error(f"❌ Failed to add device: {error_msg}")

    except Exception as e:
        logger.error(f"💥 Unexpected failure adding shared storage to {name}: {e}", exc_info=True)