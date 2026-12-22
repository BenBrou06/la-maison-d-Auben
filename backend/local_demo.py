import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

from local_demo_config import local_demo_enabled, validate_local_demo


def main():
    backend_dir = Path(__file__).resolve().parent
    load_dotenv(backend_dir / ".env", override=True)
    if not local_demo_enabled():
        raise RuntimeError("Activez AUBEN_LOCAL_DEMO_MODE=1 dans backend/.env.")

    os.environ.pop("ADMIN_EMAIL", None)
    os.environ.pop("ADMIN_PASSWORD", None)
    os.environ["AUBEN_LOCAL_DEMO_RUNNER"] = "1"
    validate_local_demo()
    os.environ["JWT_SECRET"] = secrets.token_urlsafe(48)

    import uvicorn
    import server

    uvicorn.run(server.app, host="127.0.0.1", port=8765, reload=False)


if __name__ == "__main__":
    main()
