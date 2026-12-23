import threading
_locks = [threading.Lock() for _ in range(256)]
import hashlib
import json
import time
from pathlib import Path
from http.client import HTTPException
from memo_siliconflow import Client, usage_tokens


class Cached(Client):
    def __init__(self, key, cap, folder=Path(".cache")):
        super().__init__(key, cap)
        self.folder = folder
        folder.mkdir(exist_ok=True)
        self.calls = []

    def reserve(self, data):
        pass

    def settle(self, bound, result):
        pass

    def transport(self,path,data):
        return super().post(path,data)

    def post(self, path, data):
        key = hashlib.sha256(json.dumps([path,data],sort_keys=True).encode()).hexdigest()
        with _locks[int(key[:2],16)]:
            return self._post(path,data,key)

    def _post(self,path,data,key):
        file = self.folder / key
        if file.exists():
            result, ms = json.loads(file.read_bytes())
        else:
            if self.path is None:
                raise ValueError("Cache miss during offline replay")
            start = time.perf_counter()
            for attempt in range(4):
                bound = self.reserve(data)
                try:
                    result = self.transport(path,data)
                    self.settle(bound, result)
                    break
                except (OSError,HTTPException,ValueError) as exc:
                    if attempt == 3 or (isinstance(exc,ValueError) and
                            not str(exc).endswith(("429","500","502","503","504"))):
                        raise
                    time.sleep(2**attempt)
            ms = (time.perf_counter()-start)*1000
            temp = file.with_suffix(f".{time.time_ns()}.tmp")
            temp.write_text(json.dumps([result,ms]),encoding="utf8")
            temp.replace(file)
        self.calls.append((ms,usage_tokens(result)))
        return result


