#!/usr/bin/env python3
"""Find faces without Apple Vision (Windows / Linux).   face_tool.py boxes|faces|gaze <files...>
Same output as the Swift helpers it replaces. Uses OpenCV's YuNet model when install.sh fetched it, else the face
finder that ships inside OpenCV (a little less exact: look at the face check sheet)."""
import json, os, subprocess, sys
import cv2

MODEL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".tools", "face_detection_yunet_2023mar.onnx")


def detect(img):
    h, w = img.shape[:2]
    s = min(1.0, 960 / max(h, w))
    small = cv2.resize(img, (round(w * s), round(h * s))) if s < 1 else img
    if not os.path.exists(MODEL):
        c = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
        m = max(24, small.shape[1] // 14)
        f = c.detectMultiScale(cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)), 1.08, 6, minSize=(m, m))
        return [[float(v) / s for v in r] for r in f]
    d = cv2.FaceDetectorYN.create(MODEL, "", (small.shape[1], small.shape[0]), 0.7)
    _, f = d.detect(small)
    return [] if f is None else [[float(v) / s for v in r[:4]] for r in f]


def main():
    mode, files = sys.argv[1], sys.argv[2:]
    if mode == "gaze":          # no eye tracking here: report "none" so the section stays in split screen
        p = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames,r_frame_rate", "-of", "json", files[0]])
        st = json.loads(p)["streams"][0]
        a, b = st["r_frame_rate"].split("/")
        for i in range(int(st.get("nb_frames") or 0)):
            print(f"{i * float(b) / float(a):.2f} none")
        print("NOTE no eye tracking on this computer: choose the full-screen moments by hand", file=sys.stderr)
        return
    out = {}
    for p in files:
        img = cv2.imread(p)
        if img is None:
            if mode == "boxes":
                print(f"{p} none")
            continue
        h, w = img.shape[:2]
        fs = detect(img)
        if mode == "boxes":
            if fs:
                x, y, fw, fh = max(fs, key=lambda r: r[2] * r[3])
                print(f"{p} {x:.0f} {y:.0f} {fw:.0f} {fh:.0f}")
            else:
                print(f"{p} none")
        else:
            out[p] = {"w": w, "h": h, "faces": [[x / w, y / h, fw / w, fh / h] for x, y, fw, fh in fs]}
    if mode == "faces":
        print(json.dumps(out))


if __name__ == "__main__":
    main()
