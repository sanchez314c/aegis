"""AEGIS Analysis Server — Entry Point"""
import argparse
import uvicorn


def main():
    parser = argparse.ArgumentParser(description="AEGIS Analysis Server")
    parser.add_argument("--port", type=int, default=0, help="Port to listen on")
    parser.add_argument("--auth-token", type=str, default="", help="Authentication token")
    parser.add_argument("--data-dir", type=str, default="", help="Data/media storage directory")
    args = parser.parse_args()

    # Store auth token and media dir in environment for the app to read
    import os
    os.environ["AEGIS_AUTH_TOKEN"] = args.auth_token
    os.environ["AEGIS_MEDIA_DIR"] = args.data_dir

    uvicorn.run(
        "aegis_server.app:app",
        host="127.0.0.1",
        port=args.port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
