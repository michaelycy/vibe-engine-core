import importlib
import os
import sys

DEFAULT_DOCKER_WORKSPACE_DIR = "/workspace"
DEFAULT_DOCKER_APP_DIR = "/app"
LOCAL_APP_DIR = os.path.dirname(os.path.abspath(__file__))


def resolve_runtime_paths():
    """Resolve runtime paths for both Docker and local development."""
    app_dir = os.path.abspath(
        os.environ.get(
            "VIBE_APP_DIR",
            DEFAULT_DOCKER_APP_DIR if os.path.exists(DEFAULT_DOCKER_APP_DIR) else LOCAL_APP_DIR,
        )
    )
    workspace_dir = os.path.abspath(
        os.environ.get(
            "VIBE_WORKSPACE_DIR",
            DEFAULT_DOCKER_WORKSPACE_DIR
            if os.path.exists(DEFAULT_DOCKER_WORKSPACE_DIR)
            else os.getcwd(),
        )
    )
    return workspace_dir, app_dir


def prepare_runtime():
    """统一准备运行时目录和模块搜索路径。"""
    workspace_dir, app_dir = resolve_runtime_paths()
    if not os.path.isdir(workspace_dir):
        raise RuntimeError(
            f"Vibe workspace directory does not exist: {workspace_dir}. "
            "Set VIBE_WORKSPACE_DIR to a valid project directory."
        )
    if not os.path.isdir(app_dir):
        raise RuntimeError(
            f"Vibe app directory does not exist: {app_dir}. "
            "Set VIBE_APP_DIR to the vibe-engine-server source directory."
        )
    os.chdir(workspace_dir)
    if app_dir not in sys.path:
        sys.path.insert(0, app_dir)
    return workspace_dir, app_dir


def get_runtime_summary():
    """Expose resolved runtime paths for UI and debugging."""
    workspace_dir, app_dir = resolve_runtime_paths()
    return {
        "workspace_dir": workspace_dir,
        "app_dir": app_dir,
        "mode": "docker"
        if workspace_dir == DEFAULT_DOCKER_WORKSPACE_DIR and app_dir == DEFAULT_DOCKER_APP_DIR
        else "local",
    }


def load_vibe_core():
    """为 UI / Server 入口延迟加载核心模块，避免各自维护重复引导逻辑。"""
    prepare_runtime()
    return importlib.import_module("vibe_core")
