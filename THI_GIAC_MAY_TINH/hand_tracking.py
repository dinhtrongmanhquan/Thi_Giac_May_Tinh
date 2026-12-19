from collections import deque
import math
import time
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

MODEL_PATH = "hand_landmarker.task"
MAX_HANDS = 2

base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.5,
    min_tracking_confidence=0.5,
)
detector = vision.HandLandmarker.create_from_options(options)

HAND_CONNECTIONS = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (5, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (9, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (13, 17),
    (0, 17),
    (17, 18),
    (18, 19),
    (19, 20),
]


def is_finger_extended(lm, tip_idx, pip_idx):
    """Kiểm tra ngón tay duỗi thẳng (trục y hướng từ trên xuống nên tip < pip)."""
    return lm[tip_idx].y < lm[pip_idx].y - 0.02


def detect_static_skill(lm):
    """Nhận diện skill tĩnh: FIST (Nắm tay) hoặc SHURIKEN (2 ngón)."""
    index_ext = is_finger_extended(lm, 8, 6)
    middle_ext = is_finger_extended(lm, 12, 10)
    ring_ext = is_finger_extended(lm, 16, 14)
    pinky_ext = is_finger_extended(lm, 20, 18)

    extended_count = sum([index_ext, middle_ext, ring_ext, pinky_ext])

    # Skill 2: Giơ 2 ngón trỏ + giữa, gập áp út + út
    if index_ext and middle_ext and not ring_ext and not pinky_ext:
        return "SHURIKEN (An quyet 2 ngon)"

    # Skill 1: Nắm chặt tay (không ngón nào duỗi)
    if extended_count == 0:
        return "GUARD (Nam tay phong thu)"

    return "IDLE / OPEN HAND"


def get_hand_tilt_angle(lm):
    """
    Tính góc nghiêng bàn tay (độ) từ cổ tay (0) -> gốc ngón giữa (9)
    so với trục thẳng đứng hướng lên (0, -1).
    Âm = nghiêng trái, Dương = nghiêng phải (sau khi đã lật ảnh).
    """
    dx = lm[9].x - lm[0].x
    dy = lm[9].y - lm[0].y
    # Góc lệch so với phương thẳng đứng hướng lên trên
    angle_deg = math.degrees(math.atan2(dx, -dy))
    return angle_deg


# Lưu lịch sử vị trí cổ tay (x, timestamp) để bắt cú vung tay chém
wrist_history = deque(maxlen=6)
last_slash_time = 0.0
SLASH_COOLDOWN = 0.6  # giây

cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    now = time.time()

    skill_text = "NO HAND"
    tilt_angle = 0.0

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
    timestamp_ms = int(now * 1000)

    result = detector.detect_for_video(mp_image, timestamp_ms)

    if result.hand_landmarks:
        lm = result.hand_landmarks[0]

        # Vẽ 21 khớp và khung xương
        points = [(int(p.x * w), int(p.y * h)) for p in lm]
        for px, py in points:
            cv2.circle(frame, (px, py), 5, (0, 255, 0), -1)
        for s_idx, e_idx in HAND_CONNECTIONS:
            cv2.line(frame, points[s_idx], points[e_idx], (255, 255, 255), 2)

        # Kiểm tra nghiêng tay (Skill 4)
        tilt_angle = get_hand_tilt_angle(lm)

        # Kiểm tra vung tay chém ngang (Skill 3) qua vận tốc cổ tay trên trục X
        wrist_x = lm[0].x
        wrist_history.append((wrist_x, now))

        slash_detected = False
        if len(wrist_history) >= 2 and (now - last_slash_time) > SLASH_COOLDOWN:
            old_x, old_t = wrist_history[0]
            dt = now - old_t
            if dt > 0:
                vx = (wrist_x - old_x) / dt  # đơn vị chuẩn hóa / giây
                if abs(vx) > 1.35:  # ngưỡng vung nhanh ngang khung hình
                    slash_detected = True
                    last_slash_time = now
                    wrist_history.clear()

        if slash_detected:
            skill_text = "SLASH (Vung tay chem)"
        elif abs(tilt_angle) > 35:
            direction = "PHAI" if tilt_angle > 0 else "TRAI"
            skill_text = f"DODGE {direction} (Nghieng tay {tilt_angle:.0f} deg)"
        else:
            skill_text = detect_static_skill(lm)
    else:
        wrist_history.clear()

    # Hiển thị trạng thái skill và góc nghiêng lên màn hình
    cv2.rectangle(frame, (10, 10), (540, 85), (20, 20, 20), -1)
    cv2.putText(
        frame,
        f"SKILL: {skill_text}",
        (20, 42),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (0, 245, 212),
        2,
    )
    cv2.putText(
        frame,
        f"Tilt Angle: {tilt_angle:.1f} deg | Press 'q' to quit",
        (20, 72),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (200, 200, 200),
        1,
    )

    cv2.imshow("Ninja Webcam Skills", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()