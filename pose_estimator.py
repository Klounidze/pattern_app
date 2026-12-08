"""
Оценка позы по фото (MediaPipe Pose).
Дает пропорции тела (в долях роста) — не абсолютные сантиметры.
"""
import cv2
import numpy as np
import mediapipe as mp

mp_pose = mp.solutions.pose

def _px(a, b):
    return float(np.linalg.norm(np.array(a[:2]) - np.array(b[:2])))

def estimate_proportions(image_bytes: bytes, height_cm: float) -> dict:
    """
    Возвращает словарь пропорций (в долях роста) + confidence.
    Если поза не распознана — вернет fallback-пропорции.
    """
    arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return _fallback()

    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    with mp_pose.Pose(static_image_mode=True,
                      model_complexity=1,
                      min_detection_confidence=0.5) as pose:
        res = pose.process(rgb)

    if not res.pose_landmarks:
        return _fallback()

    lm = res.pose_landmarks.landmark
    P = mp_pose.PoseLandmark

    def L(idx):
        return (lm[idx].x, lm[idx].y, lm[idx].visibility)

    nose = L(P.NOSE)
    l_sh = L(P.LEFT_SHOULDER); r_sh = L(P.RIGHT_SHOULDER)
    l_hip = L(P.LEFT_HIP);     r_hip = L(P.RIGHT_HIP)
    l_kn = L(P.LEFT_KNEE);     r_kn = L(P.RIGHT_KNEE)
    l_an = L(P.LEFT_ANKLE);    r_an = L(P.RIGHT_ANKLE)
    l_wr = L(P.LEFT_WRIST);    r_wr = L(P.RIGHT_WRIST)
    l_el = L(P.LEFT_ELBOW);    r_el = L(P.RIGHT_ELBOW)

    shoulder_mid = ((l_sh[0]+r_sh[0])/2, (l_sh[1]+r_sh[1])/2)
    hip_mid = ((l_hip[0]+r_hip[0])/2, (l_hip[1]+r_hip[1])/2)
    ankle_mid = ((l_an[0]+r_an[0])/2, (l_an[1]+r_an[1])/2)

    body_len_px = _px(nose, ankle_mid)
    if body_len_px < 1:
        return _fallback()

    # нормируем на «видимую длину тела» (нос→середина лодыжек)
    torso = _px(shoulder_mid, hip_mid) / body_len_px
    thigh = ((_px(l_hip, l_kn) + _px(r_hip, r_kn)) / 2) / body_len_px
    shin  = ((_px(l_kn, l_an) + _px(r_kn, r_an)) / 2) / body_len_px
    arm   = (((_px(l_sh, l_el) + _px(l_el, l_wr)) +
              (_px(r_sh, r_el) + _px(r_el, r_wr))) / 2) / body_len_px
    shoulder_w = _px(l_sh, r_sh) / body_len_px
    hip_w      = _px(l_hip, r_hip) / body_len_px

    vis = float(np.mean([l_sh[2], r_sh[2], l_hip[2], r_hip[2],
                         l_kn[2], r_kn[2], l_an[2], r_an[2]]))

    # переводим в см (приблизительно)
    # body_len_px ~ расстояние нос→лодыжки; считаем его ≈ 0.95 * рост
    k = (height_cm * 0.95) / 1.0  # масштаб: доля * k = см

    return {
        "confidence": round(vis, 3),
        "torso_cm": round(torso * k, 1),
        "thigh_cm": round(thigh * k, 1),
        "shin_cm":  round(shin * k, 1),
        "arm_cm":   round(arm * k, 1),
        "shoulder_w_cm": round(shoulder_w * k, 1),
        "hip_w_cm":      round(hip_w * k, 1),
        "source": "mediapipe",
    }

def _fallback() -> dict:
    return {
        "confidence": 0.0,
        "torso_cm": 44.0,
        "thigh_cm": 42.0,
        "shin_cm": 42.0,
        "arm_cm": 58.0,
        "shoulder_w_cm": 39.0,
        "hip_w_cm": 34.0,
        "source": "fallback",
    }