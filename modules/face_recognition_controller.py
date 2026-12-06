"""
modules/face_recognition_controller.py — Ghost-141 Face Recognition v3.0
SECURITY MODE:
  - Face recognised     → Full access, memories unlocked, greets by name
  - Face NOT recognised → Guest mode, no memories, no personal data exposed
  - Guest cannot access user memories even if they ask
"""
import os, json, threading, time
import numpy as np

FACES_DIR = os.path.expanduser("~/.ghost141/faces")
FACES_DB  = os.path.expanduser("~/.ghost141/faces/db.json")


class FaceController:
    def __init__(self, settings, speaker, memory):
        self.settings  = settings
        self.faces_dir = os.fspath(getattr(
            settings, "faces_dir",
            os.path.expanduser("~/.ghost141/faces")
        ))
        self.faces_db = os.path.join(self.faces_dir, "db.json")
        self.sp        = speaker
        self.memory    = memory
        self.running   = False
        self.greeted   = False
        self._known_encodings = []
        self._known_names     = []
        self._cv2       = None
        self._fr        = None
        self._available = False
        self._load_libs()
        self._load_known_faces()

    def _load_libs(self):
        try:
            import cv2
            import face_recognition as fr
            self._cv2 = cv2
            self._fr  = fr
            self._available = True
            print("[FACE] Face recognition ready.")
        except ImportError:
            print("[FACE] face_recognition not installed. Face features disabled.")

    def _load_known_faces(self):
        if not self._available:
            return
        os.makedirs(self.faces_dir, exist_ok=True)
        if not os.path.exists(self.faces_db):
            return
        try:
            with open(self.faces_db) as f:
                db = json.load(f)
            for name, enc_list in db.items():
                self._known_names.append(name)
                self._known_encodings.append(np.array(enc_list))
            print(f"[FACE] Loaded {len(self._known_names)} known face(s): {self._known_names}")
        except Exception as e:
            print(f"[FACE] Error loading face DB: {e}")

    def register_face(self, name: str, num_samples: int = 8):
        if not self._available:
            print("[FACE] Face recognition unavailable.")
            return False

        if not name.strip() or num_samples < 2:
            return False

        cv2 = self._cv2
        fr = self._fr
        address = getattr(self.settings, "preferred_address", "sir")

        print(f"[FACE] Registering face for: {name}")
        print("[FACE] Please ensure only your face is visible.")

        if self.sp:
            self.sp.say(f"Please look at the camera, {address}.")

        cap = cv2.VideoCapture(0)
        encodings = []
        attempts = 0

        try:
            if not cap.isOpened():
                print("[FACE] Cannot open webcam.")
                return False

            while len(encodings) < num_samples and attempts < 80:
                attempts += 1
                ret, frame = cap.read()

                if not ret:
                    time.sleep(0.1)
                    continue

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                locs = fr.face_locations(rgb, model="hog")

                if len(locs) != 1:
                    time.sleep(0.2)
                    continue

                encs = fr.face_encodings(rgb, locs)

                if len(encs) == 1:
                    if encodings:
                        distance = np.linalg.norm(
                            encs[0] - np.array(encodings[0])
                        )
                        if distance >= 0.48:
                            continue

                    encodings.append(encs[0].tolist())
                    print(f"[FACE] Sample {len(encodings)}/{num_samples}")
                    time.sleep(0.3)

        except Exception:
            print("[FACE] Camera registration failed.")
            return False

        finally:
            cap.release()
            cv2.destroyAllWindows()

        if len(encodings) < num_samples:
            print("[FACE] Not enough valid samples.")
            return False

        avg_enc = np.mean(encodings, axis=0).tolist()

        os.makedirs(self.faces_dir, exist_ok=True)
        db = {}

        try:
            if os.path.exists(self.faces_db):
                with open(self.faces_db, encoding="utf-8") as f:
                    db = json.load(f)

            db[name] = avg_enc

            temporary = self.faces_db + ".tmp"

            with open(temporary, "w", encoding="utf-8") as f:
                json.dump(db, f)

            os.replace(temporary, self.faces_db)

        except Exception:
            print("[FACE] Unable to save face data.")
            return False

        if name in self._known_names:
            index = self._known_names.index(name)
            self._known_encodings[index] = np.array(avg_enc)
        else:
            self._known_names.append(name)
            self._known_encodings.append(np.array(avg_enc))

        print(f"[FACE] Registered: {name}")

        if self.sp:
            self.sp.say(f"Face registered successfully, {address}.")

        return True


    def recognize_once(self, timeout: int = 8):
        """
        Scan webcam. Returns recognised name string, or None if not seen/matched.
        None means GUEST — no personal data should be shared.
        """
        if not self._available or not self._known_encodings:
            return None
        cv2 = self._cv2
        fr  = self._fr
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return None
        found_name = None
        deadline   = time.time() + timeout
        while time.time() < deadline:
            ret, frame = cap.read()
            if not ret:
                continue
            rgb  = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locs = fr.face_locations(rgb, model="hog")
            encs = fr.face_encodings(rgb, locs)
            for enc in encs:
                distances = fr.face_distance(self._known_encodings, enc)
                if len(distances) == 0:
                    continue
                best_idx = int(np.argmin(distances))
                if distances[best_idx] < 0.48:   # Slightly tighter threshold for security
                    found_name = self._known_names[best_idx]
                    break
            if found_name:
                break
            time.sleep(0.2)
        cap.release()
        return found_name

    def greet_on_startup(self, brain=None):

        # Legacy face-based login is intentionally disabled.
        # Authentication is handled by the local PIN login.

        print("[FACE] Automatic face-based unlock disabled.")

    def stop(self):
        self.running = False

    @property
    def is_available(self):
        return self._available

    @property
    def known_faces(self):
        return list(self._known_names)

