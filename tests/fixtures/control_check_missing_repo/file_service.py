from pathlib import Path


class Storage:
    def read(self, path: Path) -> bytes:
        return b""


storage = Storage()


def serve_download(user_path: str) -> bytes:
    resolved = Path(user_path).resolve()
    return storage.read(resolved)
