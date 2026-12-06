
import sys
import json
import builtins
import threading
import traceback

from pathlib import Path

ROOT = Path(__file__).resolve().parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

wire = sys.stdout
input_stream = sys.stdin
output_lock = threading.RLock()
input_lock = threading.Lock()


def emit(kind, **data):
    with output_lock:
        wire.write(json.dumps(
            {"kind": kind, **data},
            ensure_ascii=True
        ) + "\n")
        wire.flush()


class OutputBridge:

    encoding = "utf-8"
    errors = "replace"

    def write(self, text):
        if text:
            emit("output", text=str(text))
        return len(text)

    def flush(self):
        wire.flush()

    def isatty(self):
        return False


def request_input(prompt="", secret=False):
    with input_lock:
        emit(
            "prompt",
            text=str(prompt),
            secret=bool(secret)
        )

        line = input_stream.readline()

        if not line:
            raise EOFError()

        data = json.loads(line)

        if data.get("kind") != "answer":
            raise EOFError()

        return str(data.get("value", ""))


def gui_input(prompt=""):
    return request_input(prompt, False)


def gui_getpass(prompt="Password: ", stream=None):
    return request_input(prompt, True)


sys.stdout = OutputBridge()
sys.stderr = OutputBridge()

builtins.input = gui_input

import getpass
getpass.getpass = gui_getpass

try:
    import main
    import security.auth_manager as auth_module
    import setup.first_run as setup_module

    auth_module.getpass = gui_getpass
    setup_module.getpass = gui_getpass

    emit("status", text="BACKEND CONNECTED")

    main.main()

except (EOFError, KeyboardInterrupt):
    emit("status", text="SESSION CLOSED")

except Exception:
    emit("error", text=traceback.format_exc())

finally:
    emit("finished")
