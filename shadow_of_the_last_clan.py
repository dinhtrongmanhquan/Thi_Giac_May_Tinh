# -*- coding: utf-8 -*-
"""
SHADOW OF THE LAST CLAN — RAGEBOUND EDITION
Hi-Bit Pixel Art (640x360 Nearest-Neighbor -> 1280x720) | 60 FPS Multithreaded
Điều khiển 2 bàn tay song song toàn khung hình qua Webcam (OpenCV + MediaPipe HandLandmarker)
Phong cách đồ họa, nhịp độ & cơ chế chiến đấu lấy cảm hứng từ Ninja Gaiden: Ragebound.
"""

from collections import deque
from datetime import datetime
import json
import math
import os
import random
import threading
import time
import wave
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import numpy as np
import pygame


# ==============================================================================
# 1. CẤU HÌNH CONSOLE HI-BIT PIXEL ART (640x360 -> 1280x720) & HẰNG SỐ GAME
# ==============================================================================
PIXEL_W = 640
PIXEL_H = 360
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
PIXEL_SCALE = 2
WORLD_WIDTH = 2400        # 2400px nội bộ = 4800px hiển thị trên màn hình 1280x720
GROUND_Y = 304            # Mặt mái ngói đền cổ trên hệ tọa độ 640x360
CAMERA_LEAD_RATIO = 0.34
FPS = 60

STATE_INTRO = "STATE_INTRO"
INTRO_FALLBACK_DURATION = 5.0
INTRO_TITLE_FADE_SEC = 1.5
INTRO_FADE_OUT_DURATION = 0.40
TFT_CUTIN_DURATION = 0.45
TFT_FINISHER_DURATION = 3.50

DWELL_CLICK_SECONDS = 1.50
MENU_HITBOX_EXPAND = 0.22
PINCH_DIST_THRESHOLD = 0.062
STAGE_TIME_LIMIT = 180.0
SLOWMO_DURATION = 0.22
SLOWMO_SCALE = 0.28
PERFECT_PARRY_WINDOW = 0.24

# Khung hình Webcam "Gương Thần Nhẫn Thuật" góc trên phải (rộng rãi 16:9 350x198 cho 2 tay cử động cực thoải mái)
WEBCAM_BOX_W = 350
WEBCAM_BOX_H = 198
WEBCAM_BOX_X = SCREEN_WIDTH - WEBCAM_BOX_W - 18
WEBCAM_BOX_Y = 16

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "hand_landmarker.task")
SOUND_DIR = os.path.join(BASE_DIR, "assets", "sounds")
VIDEO_DIR = os.path.join(BASE_DIR, "assets", "videos")
SCREENSHOT_DIR = os.path.join(BASE_DIR, "screenshots")
HIGH_SCORES_PATH = os.path.join(BASE_DIR, "high_scores.json")
BGM_VOLUME = 0.34

# Tham số cử chỉ 2 nửa Webcam linh hoạt, dễ dùng, vừa tay
MOVE_STABLE_FRAMES = 2
JUMP_STABLE_FRAMES = 2
STABLE_FRAMES_REQUIRED = 3
NORMAL_SLASH_COOLDOWN = 0.32
SKILL_COOLDOWN = 0.45
ULTIMATE_COOLDOWN = 7.0
SHADOW_DASH_VELOCITY_MIN = 0.78
INDEX_MOVE_DX = 0.08
INDEX_JUMP_DY = 0.17
INDEX_JUMP_VY = -0.82
HAND_EMA_PREV = 0.62
HAND_EMA_RAW = 0.38
DEADZONE_1H_MIN = 0.38
DEADZONE_1H_MAX = 0.62
DEADZONE_2H_MIN = 0.17
DEADZONE_2H_MAX = 0.33
HAND_JUMP_Y_MAX = 0.36
FINGER_CURL_MARGIN = 0.02
WRIST_HISTORY_MAXLEN = 6
HEAVY_SLASH_SPEED = 1.65
Z_PUSH_GROWTH_RATIO = 1.30
Z_PUSH_WINDOW_SEC = 0.26
Z_PUSH_COOLDOWN = 1.35
WEAPON_SWITCH_COOLDOWN = 0.95
ULTIMATE_JOIN_DIST = 0.22
HAND_TRACK_MATCH_DIST = 0.35
HAND_TRACK_TIMEOUT = 0.60

# Vật lý di chuyển đầm chắc, dễ kiểm soát (hệ tọa độ pixel 640x360 -> scale x2 lên 1280x720)
KENJI_MAX_SPEED = 128.0       # ~55% tốc độ cũ -> ~4.27 px/frame ở 1280x720 (cực kỳ đầm & dễ chỉnh!)
KENJI_SPRINT_SPEED = KENJI_MAX_SPEED
KENJI_ACCEL = 840.0           # Gia tốc nới lỏng mượt mà khi bắt đầu di chuyển
KENJI_GROUND_FRICTION = 2150.0 # Ma sát mặt đất cao -> dừng gọn trong 3-4 frame khi đưa tay về vùng giữa
KENJI_AIR_FRICTION = 680.0
KENJI_DASH_SPEED = 315.0      # Lướt né vừa phải (~10.5 px/frame ở 1280x720), không văng quá xa
KENJI_JUMP_VEL = -390.0
KENJI_GUILLOTINE_VEL = -395.0
KENJI_WALL_JUMP_VX = 180.0
KENJI_WALL_JUMP_VY = -345.0
KENJI_WALL_SLIDE_MAX = 60.0
GRAVITY = 1020.0

# Bảng màu đặc trưng Ninja Gaiden: Ragebound (Ma Giới rực lửa + Kiếm khí Xanh Ngọc + Quỷ Đỏ Thẫm)
COL_BG_ABYSS = (18, 9, 28)
COL_BG_CRIMSON = (88, 16, 36)
COL_BG_EMBER = (210, 68, 28)
COL_WHITE = (244, 246, 252)
COL_GRAY = (148, 156, 176)
COL_CYAN = (0, 245, 212)         # #00F5D4 Kiếm khí / Guillotine Boost
COL_CYAN_DARK = (12, 118, 130)
COL_DEMON_RED = (255, 42, 75)    # #FF2A4B Năng lượng Quỷ Ma Giới
COL_CRIMSON_DARK = (128, 16, 36)
COL_PURPLE = (188, 72, 255)      # Kumori Spider Clan & Hypercharge
COL_PURPLE_DARK = (76, 22, 128)
COL_GOLD = (255, 208, 68)        # Hypercharge / Điểm số / Vinh danh
COL_BRASS = (212, 175, 55)       # #D4AF37 Vàng đồng cổ điển Fluid Motion UI
COL_VERMILION_DEEP = (139, 30, 36) # #8B1E24 Đỏ son trầm khi hover thẻ đao
COL_CRIMSON_HP = (217, 43, 58)   # #D92B3A Dải lụa HP đỏ son đậm
COL_TEAL_CHAKRA = (46, 196, 182) # #2EC4B6 Thanh Chakra xanh ngọc trầm
COL_RAGE_PURPLE = (157, 78, 221) # #9D4EDD Thanh Nộ ánh tím rực
COL_SAKURA = (255, 168, 196)     # Cánh hoa anh đào bay chéo màn hình
COL_IVORY = (242, 238, 228)      # Trắng ngà cổ điển
COL_ORANGE = (255, 108, 36)
COL_GREEN = (62, 236, 138)
COL_BLUE = (58, 176, 255)

DIFFICULTY_ORDER = ("EASY", "NORMAL", "HARD")
DIFFICULTY_CONFIGS = {
    "EASY": {
        "label": "DỄ",
        "hp_mult": 0.55,
        "speed_mult": 0.72,
        "dmg_mult": 0.55,
        "atk_cd_mult": 1.45,
        "player_hp": 220,
        "hp_regen": 2.2,
        "chakra_mult": 1.40,
        "parry_window": 0.36,
        "extra_enemies": -1,
        "score_mult": 0.80,
        "color": COL_GREEN,
    },
    "NORMAL": {
        "label": "CHUẨN",
        "hp_mult": 1.00,
        "speed_mult": 1.00,
        "dmg_mult": 1.00,
        "atk_cd_mult": 1.00,
        "player_hp": 160,
        "hp_regen": 0.0,
        "chakra_mult": 1.00,
        "parry_window": 0.24,
        "extra_enemies": 0,
        "score_mult": 1.00,
        "color": COL_GOLD,
    },
    "HARD": {
        "label": "ÁC MỘNG",
        "hp_mult": 1.65,
        "speed_mult": 1.35,
        "dmg_mult": 1.65,
        "atk_cd_mult": 0.68,
        "player_hp": 115,
        "hp_regen": 0.0,
        "chakra_mult": 0.85,
        "parry_window": 0.16,
        "extra_enemies": 2,
        "score_mult": 1.60,
        "color": COL_DEMON_RED,
    },
}

STYLE_RANKS = [
    (0, "D", "SHINOBI", (155, 168, 195), 1.00),
    (3, "C", "SHADOW", (72, 228, 150), 1.15),
    (6, "B", "BLADE", COL_CYAN, 1.30),
    (10, "A", "KUMORI", COL_PURPLE, 1.50),
    (15, "S", "SAVAGE!", COL_GOLD, 1.75),
    (22, "SS", "RAGEBOUND!", COL_ORANGE, 2.10),
    (30, "SSS", "MASTER NINJA!", COL_DEMON_RED, 2.50),
]

DOJO_CHECKLIST_ITEMS = [
    ("MOVE", "1 Ngón: Chạy / Lộn Nhào"),
    ("WALL", "Bám Tường & Bật Tường"),
    ("GUILLOTINE", "Guillotine Boost Trên Không"),
    ("HYPER", "Hypercharge -> Hyper Slash"),
    ("DEFLECT", "Chém Phản Cầu Quỷ (Deflect)"),
    ("WEAPON", "Đổi 3 Vũ Khí [Thumbs Up / Q]"),
    ("HEAVY_Z", "Trọng Trảm / Z-Force Push [G]"),
    ("FINISHER", "Kết Liễu Ma Vương 3.5s"),
]

# Hệ thống 3 Vũ Khí Chiến Thuật (chuyển bằng Thumbs Up hoặc [Q])
WEAPONS = [
    {
        "id": "KATANA",
        "name": "Katana Huyết Ảnh",
        "short": "KATANA",
        "desc": "Cân bằng • Phóng kiếm khí xa",
        "color": COL_CYAN,
        "dmg_mult": 1.00,
        "cd_mult": 1.00,
        "range_bonus": 6.0,
        "breaks_armor": False,
        "thunder_aoe": False,
    },
    {
        "id": "TWIN_BLADES",
        "name": "Song Đao Nhện Đêm",
        "short": "SONG ĐAO",
        "desc": "Tốc độ x2 • Chuyên phá giáp Oni",
        "color": COL_PURPLE,
        "dmg_mult": 0.82,
        "cd_mult": 0.50,
        "range_bonus": -4.0,
        "breaks_armor": True,
        "thunder_aoe": False,
    },
    {
        "id": "THUNDER_GREATSWORD",
        "name": "Trọng Kiếm Lôi Thần",
        "short": "LÔI KIẾM",
        "desc": "Chém chậm • Cột sét choáng diện rộng",
        "color": COL_GOLD,
        "dmg_mult": 1.48,
        "cd_mult": 1.55,
        "range_bonus": 18.0,
        "breaks_armor": False,
        "thunder_aoe": True,
    },
]

TOTAL_STAGES = 5
BOSS_KINDS = ("BOSS_BAMBOO", "BOSS_MIST", "BOSS_FLAME", "BOSS_ABYSS", "DEMON_LORD")
STAGE_CONFIGS = {
    1: {
        "act_code": "ACT 1-1",
        "title": "RỪNG TRÚC MƯA ĐÊM",
        "sky_theme": "BAMBOO_RAIN",
        "has_puddles": True,
        "shrine_x": 1180,
        "hint": "Vung tay nhanh (>1.8) tung Trọng Trảm hất tung quái! Chém đèn lồng đốt sàn & dùng cổng Torii giữa màn!",
        "story_lines": [
            "Đêm Huyết Nguyệt phủ kín rừng trúc cổ, nơi gia tộc cuối cùng từng ngã xuống trong biển máu.",
            "Sau bảy năm lưu vong, nhẫn giả Kage trở về cùng thanh Katana Huyết Ảnh trên lưng.",
            "Những vong hồn xương trắng và yêu ma Ma Giới đã tràn ra từ khe nứt địa ngục.",
            "Hành trình báo thù bắt đầu — hãy chém tan màn mưa đêm và thức tỉnh sức mạnh cổ xưa.",
        ],
        "walls": [
            {"x": 420, "y": 244, "w": 22, "h": 60},
            {"x": 960, "y": 240, "w": 24, "h": 64},
            {"x": 1520, "y": 242, "w": 24, "h": 62},
            {"x": 1980, "y": 240, "w": 24, "h": 64},
        ],
        "platforms": [
            {"x": 300, "y": 234, "w": 96},
            {"x": 740, "y": 226, "w": 120},
            {"x": 1310, "y": 226, "w": 118},
            {"x": 1760, "y": 230, "w": 125},
        ],
        "props": [
            (350, 240, "LANTERN"), (520, 212, "BANNER"), (790, 232, "LANTERN"),
            (1080, 206, "BANNER"), (1360, 232, "LANTERN"), (1640, 212, "LANTERN"), (1820, 236, "BANNER"),
        ],
        "puddles": [(180, 145), (560, 155), (1020, 130), (1440, 160), (1860, 150)],
        "waves": [
            {"x": 480, "enemies": [("SKELETON", False), ("TENGU", True), ("SKELETON", False)]},
            {"x": 1020, "enemies": [("WARLOCK", True), ("TENGU", False), ("SKELETON", False)]},
            {"x": 1660, "enemies": [("ARMORED_ONI", False), ("TENGU", True), ("SKELETON", False)]},
            {"x": 2120, "enemies": [("SKELETON", True), ("BOSS_BAMBOO", False)]},
        ],
    },
    2: {
        "act_code": "ACT 1-2",
        "title": "LÀNG CỔ SƯƠNG MÙ",
        "sky_theme": "MIST_VILLAGE",
        "has_puddles": True,
        "shrine_x": 1180,
        "hint": "Đổi Song Đao [Thumbs Up / Q] để phá giáp Oni! Xòe 5 ngón đẩy thẳng vào camera tung Force Push!",
        "story_lines": [
            "Sương mù dày đặc nuốt chửng ngôi làng cổ vốn từng yên bình dưới chân núi.",
            "Bọn Pháp Sư Hắc Ám đang dệt tà thuật, biến tro tàn dân làng thành binh đoàn quỷ dữ.",
            "Những chiếc đèn lồng đỏ vẫn đung đưa trong gió — hãy dùng chính ngọn lửa ấy thiêu rụi chúng.",
            "Vượt qua màn sương chết chóc này, ngươi sẽ chạm tới bậc thềm của Ngôi Đền Đỏ.",
        ],
        "walls": [
            {"x": 390, "y": 242, "w": 24, "h": 62},
            {"x": 910, "y": 238, "w": 24, "h": 66},
            {"x": 1480, "y": 242, "w": 24, "h": 62},
            {"x": 1960, "y": 238, "w": 24, "h": 66},
        ],
        "platforms": [
            {"x": 260, "y": 230, "w": 110},
            {"x": 660, "y": 220, "w": 128},
            {"x": 1290, "y": 224, "w": 122},
            {"x": 1720, "y": 222, "w": 130},
        ],
        "props": [
            (310, 236, "LANTERN"), (610, 210, "BANNER"), (720, 226, "LANTERN"),
            (1110, 212, "LANTERN"), (1350, 230, "LANTERN"), (1780, 228, "LANTERN"), (2040, 208, "BANNER"),
        ],
        "puddles": [(210, 150), (620, 165), (1060, 140), (1500, 160), (1920, 155)],
        "waves": [
            {"x": 500, "enemies": [("SKELETON", True), ("WARLOCK", False), ("TENGU", False)]},
            {"x": 1040, "enemies": [("ARMORED_ONI", False), ("TENGU", True), ("SKELETON", False), ("WARLOCK", False)]},
            {"x": 1680, "enemies": [("ARMORED_ONI", False), ("WARLOCK", True), ("TENGU", True), ("SKELETON", False)]},
            {"x": 2140, "enemies": [("WARLOCK", True), ("BOSS_MIST", False)]},
        ],
    },
    3: {
        "act_code": "ACT 1-3",
        "title": "MÁI ĐỀN RỰC LỬA",
        "sky_theme": "INFERNO",
        "has_puddles": False,
        "shrine_x": 1180,
        "hint": "Chém trên không trúng Quỷ Bay để Guillotine Boost! Dùng Trọng Kiếm Lôi Thần giáng sét làm choáng!",
        "story_lines": [
            "Ngọn lửa Ma Giới đã bùng cháy dữ dội trên những mái ngói cong ngàn năm tuổi.",
            "Từ bầu trời đỏ rực, bầy Quỷ Bay Tengu lao xuống như những mũi tên tử thần.",
            "Hãy bật tường, tung kỹ thuật Guillotine Boost giữa không trung và làm chủ bầu trời.",
            "Đằng sau biển lửa kia chính là cánh cổng dẫn thẳng xuống vực sâu Địa Ngục.",
        ],
        "walls": [
            {"x": 420, "y": 242, "w": 24, "h": 62},
            {"x": 960, "y": 238, "w": 24, "h": 66},
            {"x": 1520, "y": 242, "w": 24, "h": 62},
            {"x": 2000, "y": 238, "w": 24, "h": 66},
        ],
        "platforms": [
            {"x": 310, "y": 236, "w": 96},
            {"x": 760, "y": 228, "w": 120},
            {"x": 1280, "y": 224, "w": 115},
            {"x": 1760, "y": 230, "w": 125},
        ],
        "props": [
            (360, 242, "LANTERN"), (560, 212, "LANTERN"), (820, 234, "BANNER"),
            (1340, 230, "LANTERN"), (1660, 210, "BANNER"), (1820, 236, "LANTERN"),
        ],
        "puddles": [],
        "waves": [
            {"x": 480, "enemies": [("SKELETON", False), ("TENGU", True), ("SKELETON", False), ("WARLOCK", False)]},
            {"x": 1060, "enemies": [("WARLOCK", True), ("TENGU", False), ("SKELETON", False), ("TENGU", True)]},
            {"x": 1680, "enemies": [("ARMORED_ONI", False), ("TENGU", True), ("SKELETON", False), ("WARLOCK", False)]},
            {"x": 2140, "enemies": [("TENGU", True), ("BOSS_FLAME", False)]},
        ],
    },
    4: {
        "act_code": "ACT 1-4",
        "title": "CỔNG ĐỊA NGỤC MA GIỚI",
        "sky_theme": "ABYSS",
        "has_puddles": False,
        "shrine_x": 1180,
        "hint": "Dùng Bám Tường bật qua đầu Võ Sĩ Oni! Chém phản cầu tím của Pháp Sư Hắc Ám!",
        "story_lines": [
            "Không khí đặc quánh mùi lưu huỳnh trước cánh Cổng Địa Ngục khổng lồ.",
            "Đội cận vệ Võ Sĩ Quỷ Giáp Sắt (Armored Oni) giơ chùy thép chặn đứng mọi kẻ xâm nhập.",
            "Kiếm thường khó lòng xuyên giáp — hãy kết hợp Song Đao, Trọng Kiếm và kết ấn nhẫn thuật.",
            "Chỉ còn một bước nữa là tới Đại Sảnh nơi kẻ chủ mưu diệt tộc đang chờ đợi.",
        ],
        "walls": [
            {"x": 380, "y": 240, "w": 24, "h": 64},
            {"x": 890, "y": 236, "w": 24, "h": 68},
            {"x": 1450, "y": 240, "w": 24, "h": 64},
            {"x": 1960, "y": 236, "w": 24, "h": 68},
        ],
        "platforms": [
            {"x": 250, "y": 232, "w": 105},
            {"x": 640, "y": 218, "w": 130},
            {"x": 1260, "y": 226, "w": 120},
            {"x": 1690, "y": 218, "w": 130},
        ],
        "props": [
            (300, 238, "LANTERN"), (700, 224, "LANTERN"), (1020, 206, "BANNER"),
            (1320, 232, "LANTERN"), (1750, 224, "LANTERN"), (2060, 208, "BANNER"),
        ],
        "puddles": [],
        "waves": [
            {"x": 500, "enemies": [("TENGU", True), ("TENGU", False), ("WARLOCK", False), ("SKELETON", False)]},
            {"x": 1060, "enemies": [("ARMORED_ONI", False), ("SKELETON", True), ("WARLOCK", False), ("TENGU", True)]},
            {"x": 1680, "enemies": [("ARMORED_ONI", False), ("ARMORED_ONI", False), ("TENGU", True), ("WARLOCK", True)]},
            {"x": 2140, "enemies": [("ARMORED_ONI", False), ("BOSS_ABYSS", False)]},
        ],
    },
    5: {
        "act_code": "ACT 1-5",
        "title": "ĐẠI SẢNH MA VƯƠNG",
        "sky_theme": "BLOOD_CITADEL",
        "has_puddles": False,
        "shrine_x": 1160,
        "hint": "ĐẠI CHIẾN GIANT DEMON LORD! Né cú đấm rung đất, Guillotine Boost qua thiên thạch & tung Kết Liễu 3.5s!",
        "story_lines": [
            "Huyết Thành rung chuyển. Trên ngai vàng xương trắng, Ma Vương Khổng Lồ Kurogane đang thức giấc.",
            "Chính hắn đã ra lệnh tàn sát gia tộc năm xưa, để lại Kage là bóng ma duy nhất còn sống sót.",
            "Hãy dồn toàn bộ Nộ Khí, hợp thể cùng Kumori và tung đòn Kết Liễu Hoàn Mỹ!",
            "Đêm nay, hoặc Huyết Nguyệt sẽ lặn vĩnh viễn... hoặc truyền thuyết cuối cùng sẽ khép lại.",
        ],
        "walls": [
            {"x": 460, "y": 240, "w": 24, "h": 64},
            {"x": 1020, "y": 238, "w": 24, "h": 66},
            {"x": 1640, "y": 238, "w": 24, "h": 66},
        ],
        "platforms": [
            {"x": 660, "y": 228, "w": 115},
            {"x": 1320, "y": 225, "w": 115},
            {"x": 1880, "y": 228, "w": 115},
        ],
        "props": [
            (720, 234, "LANTERN"), (1080, 206, "BANNER"), (1380, 231, "LANTERN"), (1940, 234, "LANTERN"),
        ],
        "puddles": [],
        "waves": [
            {"x": 600, "enemies": [("SKELETON", True), ("TENGU", False), ("WARLOCK", False), ("ARMORED_ONI", False)]},
            {"x": 1340, "enemies": [("TENGU", True), ("WARLOCK", True), ("ARMORED_ONI", False), ("SKELETON", False)]},
            {"x": 2120, "enemies": [("DEMON_LORD", False)]},
        ],
    },
}

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]


def load_high_scores(path: str = HIGH_SCORES_PATH) -> list:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return sorted(data, key=lambda item: int(item.get("score", 0)), reverse=True)[:5]
    except Exception:
        pass
    return []


def save_high_score(score: int, mode: str, progress: str, difficulty: str, rank: str, path: str = HIGH_SCORES_PATH) -> list:
    scores = load_high_scores(path)
    scores.append({
        "score": int(score),
        "mode": mode,
        "progress": progress,
        "difficulty": difficulty,
        "rank": rank,
        "date": datetime.now().strftime("%d/%m %H:%M"),
    })
    scores = sorted(scores, key=lambda item: int(item.get("score", 0)), reverse=True)[:5]
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scores, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return scores


def _load_unicode_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("Segoe UI", "Tahoma", "Arial", "DejaVu Sans"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            try:
                return pygame.font.Font(path, size)
            except Exception:
                pass
    return pygame.font.SysFont(None, size, bold=bold)


def _load_jp_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("Yu Gothic", "Meiryo", "MS Gothic", "Yu Mincho", "Segoe UI"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            try:
                return pygame.font.Font(path, size)
            except Exception:
                pass
    return _load_unicode_font(size, bold=bold)


def _draw_text_shadow(surface: pygame.Surface, text: str, font: pygame.font.Font, color: tuple, x: int, y: int, center: bool = False, right: bool = False):
    sh = font.render(text, True, (6, 5, 10))
    fg = font.render(text, True, color)
    if center:
        dx = x - fg.get_width() // 2
    elif right:
        dx = x - fg.get_width()
    else:
        dx = x
    surface.blit(sh, (dx + 2, y + 2))
    surface.blit(fg, (dx, y))


def lerp(a: float, b: float, t: float) -> float:
    """Nội suy tuyến tính mượt mà."""
    return a + (b - a) * max(0.0, min(1.0, float(t)))


def ease_out_cubic(t: float) -> float:
    """Đường cong giảm tốc mượt mà (Cubic Ease-Out)."""
    u = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - u) ** 3


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    """Đường cong nội suy có độ nảy nhẹ đàn hồi (Back Ease-Out)."""
    u = max(0.0, min(1.0, float(t)))
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((u - 1.0) ** 3) + overshoot * ((u - 1.0) ** 2)


def _draw_spaced_text(surface: pygame.Surface, text: str, font: pygame.font.Font, color: tuple, x: int, y: int, spacing: int = 3, center: bool = False):
    """Vẽ chữ in hoa giãn cách tinh tế kèm bóng đổ 2px phong cách Ghost of Tsushima."""
    if not text:
        return
    glyphs = []
    total_w = 0
    for ch in text:
        g_fg = font.render(ch, True, color)
        g_sh = font.render(ch, True, (6, 5, 10))
        glyphs.append((g_sh, g_fg))
        total_w += g_fg.get_width() + spacing
    total_w = max(0, total_w - spacing)
    cx = (x - total_w // 2) if center else x
    for g_sh, g_fg in glyphs:
        surface.blit(g_sh, (cx + 2, y + 2))
        surface.blit(g_fg, (cx, y))
        cx += g_fg.get_width() + spacing


# ==============================================================================
# 2A. BỘ NHẬN DIỆN HÌNH HỌC VẼ CHƯỞNG TRÊN KHÔNG (AIR-DRAWING JUTSU RECOGNIZER)
# ==============================================================================
class AirDrawingRecognizer:
    """
    Thuật toán nhận diện hình học nét vẽ trên không từ quỹ đạo đầu ngón trỏ (tối đa 40 điểm):
    - Chuẩn hóa Bounding Box, lấy mẫu đều (Resampling), đơn giản hóa đa giác (RDP),
      đếm số đỉnh góc nhọn, số giao điểm tự cắt, tổng góc quay và độ đồng đều bán kính.
    - Nhận diện chính xác 5 ấn chú: STAR (☆), CIRCLE (○), V_SHAPE (∨), CROSS (X), LINE (―).
    """

    @staticmethod
    def _path_length(pts: list) -> float:
        return sum(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) for i in range(1, len(pts)))

    @classmethod
    def _resample(cls, pts: list, n: int = 28) -> list:
        if len(pts) < 2:
            return list(pts)
        total = cls._path_length(pts)
        if total < 1e-6:
            return [pts[0]] * n
        step = total / float(n - 1)
        out = [pts[0]]
        acc = 0.0
        src = list(pts)
        i = 1
        while i < len(src) and len(out) < n:
            d = math.hypot(src[i][0] - src[i - 1][0], src[i][1] - src[i - 1][1])
            if acc + d >= step and d > 1e-6:
                t = (step - acc) / d
                nx = src[i - 1][0] + t * (src[i][0] - src[i - 1][0])
                ny = src[i - 1][1] + t * (src[i][1] - src[i - 1][1])
                out.append((nx, ny))
                src.insert(i, (nx, ny))
                acc = 0.0
            else:
                acc += d
            i += 1
        while len(out) < n:
            out.append(pts[-1])
        return out

    @classmethod
    def _rdp(cls, pts: list, eps: float) -> list:
        if len(pts) < 3:
            return list(pts)
        x1, y1 = pts[0]
        x2, y2 = pts[-1]
        dx, dy = x2 - x1, y2 - y1
        denom = math.hypot(dx, dy)
        best_d, best_i = -1.0, 0
        for i in range(1, len(pts) - 1):
            px, py = pts[i]
            if denom < 1e-6:
                d = math.hypot(px - x1, py - y1)
            else:
                d = abs(dy * px - dx * py + x2 * y1 - y2 * x1) / denom
            if d > best_d:
                best_d, best_i = d, i
        if best_d > eps:
            left = cls._rdp(pts[: best_i + 1], eps)
            right = cls._rdp(pts[best_i:], eps)
            return left[:-1] + right
        return [pts[0], pts[-1]]

    @staticmethod
    def _seg_intersect(a, b, c, d) -> bool:
        def orient(p, q, r):
            v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
            return 0 if abs(v) < 1e-6 else (1 if v > 0 else -1)
        def on_seg(p, q, r):
            return min(p[0], r[0]) - 1e-5 <= q[0] <= max(p[0], r[0]) + 1e-5 and min(p[1], r[1]) - 1e-5 <= q[1] <= max(p[1], r[1]) + 1e-5
        o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
        if o1 != o2 and o3 != o4:
            return True
        return (o1 == 0 and on_seg(a, c, b)) or (o2 == 0 and on_seg(a, d, b)) or (o3 == 0 and on_seg(c, a, d)) or (o4 == 0 and on_seg(c, b, d))

    @classmethod
    def recognize(cls, raw_pts: list) -> str:
        """Trả về 'STAR' | 'CIRCLE' | 'V_SHAPE' | 'CROSS' | 'LINE' | 'NONE'."""
        if len(raw_pts) < 6:
            return "NONE"
        pts = [(float(p[0]), float(p[1])) for p in raw_pts]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        bw = max(xs) - min(xs)
        bh = max(ys) - min(ys)
        diag = math.hypot(bw, bh)
        plen = cls._path_length(pts)
        if diag < 0.10 or plen < 0.14:
            return "NONE"

        res = cls._resample(pts, 28)
        start_end = math.hypot(res[-1][0] - res[0][0], res[-1][1] - res[0][1])
        se_ratio = start_end / max(1e-5, diag)
        straightness = start_end / max(1e-5, plen)

        # 1. ĐƯỜNG NGANG LƯỚT NHANH (Horizontal Line -> Thuấn Bộ Phong Trảm)
        net_dx = abs(res[-1][0] - res[0][0])
        net_dy = abs(res[-1][1] - res[0][1])
        if straightness >= 0.78 and bw >= 0.14 and net_dx >= net_dy * 1.85 and bh <= bw * 0.48:
            return "LINE"

        # Tính số đỉnh gấp khúc (Sharp Corners) qua đơn giản hóa RDP
        simp = cls._rdp(res, max(0.015, diag * 0.088))
        sharp_corners = 0
        for i in range(1, len(simp) - 1):
            v1x, v1y = simp[i][0] - simp[i - 1][0], simp[i][1] - simp[i - 1][1]
            v2x, v2y = simp[i + 1][0] - simp[i][0], simp[i + 1][1] - simp[i][1]
            m1, m2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
            if m1 > 1e-5 and m2 > 1e-5:
                cos_a = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (m1 * m2)))
                turn_deg = math.degrees(math.acos(cos_a))
                if turn_deg >= 46.0:
                    sharp_corners += 1

        # Đếm số điểm tự cắt nhau (Self-Intersections) trên đường gấp khúc
        crossings = 0
        n_r = len(res)
        for i in range(n_r - 3):
            for j in range(i + 2, n_r - 1):
                if i == 0 and j == n_r - 2:
                    continue
                if cls._seg_intersect(res[i], res[i + 1], res[j], res[j + 1]):
                    crossings += 1

        # Tổng góc quay (Winding Angle) và độ tròn (Radial Uniformity)
        total_turn = 0.0
        for i in range(1, n_r - 1):
            v1x, v1y = res[i][0] - res[i - 1][0], res[i][1] - res[i - 1][1]
            v2x, v2y = res[i + 1][0] - res[i][0], res[i + 1][1] - res[i][1]
            if (v1x * v1x + v1y * v1y) > 1e-8 and (v2x * v2x + v2y * v2y) > 1e-8:
                ang = math.atan2(v1x * v2y - v1y * v2x, v1x * v2x + v1y * v2y)
                total_turn += ang
        cx_c = sum(p[0] for p in res) / float(n_r)
        cy_c = sum(p[1] for p in res) / float(n_r)
        rads = [math.hypot(p[0] - cx_c, p[1] - cy_c) for p in res]
        mean_r = sum(rads) / float(n_r)
        rad_cv = (math.sqrt(sum((r - mean_r) ** 2 for r in rads) / float(n_r)) / max(1e-5, mean_r)) if mean_r > 1e-5 else 1.0

        # 2. HÌNH NGÔI SAO (Star ☆: >= 4 đỉnh sắc & đan chéo hoặc chuỗi 5 đỉnh dài)
        if (sharp_corners >= 4 and crossings >= 2) or (sharp_corners >= 5 and (plen / max(1e-5, diag)) >= 2.35):
            return "STAR"

        # 3. HÌNH DẤU X (Cross: tự cắt chéo 1-2 lần với 1-3 đỉnh góc rõ ràng)
        if crossings >= 1 and 1 <= sharp_corners <= 3 and se_ratio >= 0.25:
            return "CROSS"

        # 4. HÌNH VÒNG TRÒN (Circle ○: điểm đầu gần điểm cuối, quay >= 230°, bán kính đều)
        if se_ratio <= 0.48 and abs(total_turn) >= 4.0 and rad_cv <= 0.36 and crossings <= 2:
            return "CIRCLE"

        # 5. HÌNH CHỮ V / TAM GIÁC MỞ (V-Shape ∨: 1-2 đỉnh đổi hướng dọc rõ rệt)
        if 1 <= sharp_corners <= 2 and straightness < 0.78 and se_ratio >= 0.22 and bh >= diag * 0.32:
            # Kiểm tra đổi chiều dọc (đi xuống rồi lên hoặc đi lên rồi xuống)
            mid_idx = n_r // 2
            dy1 = res[mid_idx][1] - res[0][1]
            dy2 = res[-1][1] - res[mid_idx][1]
            if (dy1 * dy2) < -0.002 or (abs(dy1) + abs(dy2)) > diag * 0.45:
                return "V_SHAPE"

        return "NONE"


# ==============================================================================
# 2. BỘ NHẬN DIỆN 2 BÀN TAY SONG SONG TOÀN KHUNG HÌNH (OPENCV + MEDIAPIPE)
# ==============================================================================
class HandGestureController:
    """
    Chạy Webcam + MediaPipe HandLandmarker (num_hands=2) trên luồng nền độc lập (60 FPS):
    - KHÔNG chia đôi webcam: nhận diện tự do tối đa 2 bàn tay ở mọi vị trí trên khung hình.
    - 2 bàn tay hoạt động SONG SONG: 1 tay chỉ ngón trỏ chạy/nhảy/cúi trong khi tay kia
      chém kiếm (2 ngón), bật khiên (nắm), phi tiêu (trỏ+út), Lôi Độn (3 ngón), Hỏa Độn (nắm->xòe),
      hoặc 2 tay phối hợp gọi Hợp Thể Kumori / Ragebound Obliteration!
    """

    def __init__(self, model_path: str = MODEL_PATH, camera_index: int = 0):
        self.model_path = model_path
        self.camera_index = camera_index
        self.lock = threading.Lock()
        self.running = False
        self.thread = None

        self.camera_available = False
        self.error_message = ""
        self.latest_frame_bytes = None
        self.raw_gesture = "NO HAND"
        self.confirmed_gesture = "IDLE"
        self.hand1_confirmed = "IDLE"
        self.hand2_confirmed = "IDLE"
        self.detected_hand_count = 0
        self.move_state = "NONE"
        self.analog_move = 0.0
        self._analog_smooth = 0.0
        self.wrist_vx = 0.0
        self.wrist_speed = 0.0
        self.z_growth = 1.0
        self.index_dx = 0.0
        self.index_pos = None
        self.is_pinching = False
        self.is_open_palm_active = False
        self._open_palm_streak = 0
        self.ultimate_cooldown = ULTIMATE_COOLDOWN
        self.streak_count = 0

        self.last_skill_time = 0.0
        self.last_ultimate_time = -ULTIMATE_COOLDOWN
        self.last_jump_time = 0.0
        self.last_pause_toggle_time = 0.0
        self.last_awakening_time = 0.0
        self.last_jutsu_time = 0.0
        self.last_exec_time = 0.0
        self.skill_queue = deque()

        self._infer_ms_ema = 0.0
        self._cv_prev_t = time.time()
        self._cv_fps_ema = 0.0
        self.cv_telemetry = {
            "hands": 0, "cv_fps": 0.0, "infer_ms": 0.0,
            "h1_fingers": "-----", "h2_fingers": "-----",
            "h1_tag": "NONE", "h2_tag": "NONE", "vx": 0.0, "speed": 0.0, "z_growth": 1.0, "hand_dist": 0.0,
            "active_fingers": (False, False, False, False, False),
            "gesture_conf": 0.0,
        }

        self.hand_histories = {
            "H1": {"wx": deque(maxlen=WRIST_HISTORY_MAXLEN), "wy": deque(maxlen=WRIST_HISTORY_MAXLEN),
                   "wxy": deque(maxlen=5), "area": deque(maxlen=16),
                   "iy": deque(maxlen=WRIST_HISTORY_MAXLEN), "jutsu": deque(maxlen=24), "trail": deque(maxlen=7)},
            "H2": {"wx": deque(maxlen=WRIST_HISTORY_MAXLEN), "wy": deque(maxlen=WRIST_HISTORY_MAXLEN),
                   "wxy": deque(maxlen=5), "area": deque(maxlen=16),
                   "iy": deque(maxlen=WRIST_HISTORY_MAXLEN), "jutsu": deque(maxlen=24), "trail": deque(maxlen=7)},
        }
        self.side_filters = {
            "H1": {"prev_raw": None, "streak": 0, "last_skill_time": 0.0, "last_slash_time": 0.0, "last_exec_time": 0.0, "last_jutsu_time": 0.0, "last_zpush_time": 0.0, "last_weapon_time": 0.0, "last_confirmed": None, "last_change_t": 0.0},
            "H2": {"prev_raw": None, "streak": 0, "last_skill_time": 0.0, "last_slash_time": 0.0, "last_exec_time": 0.0, "last_jutsu_time": 0.0, "last_zpush_time": 0.0, "last_weapon_time": 0.0, "last_confirmed": None, "last_change_t": 0.0},
        }
        self._tracked_hands = {"H1": None, "H2": None}
        self._smooth_nav = {"H1": None, "H2": None}
        self._smooth_tip = {"H1": None, "H2": None}
        self._smooth_dir = {"H1": None, "H2": None}
        self._jump_locked = {"H1": False, "H2": False}
        self._move_lock_until = {"H1": 0.0, "H2": 0.0}
        self.gesture_locked = False
        self.spellcasting_enabled = False
        self.is_spellcasting = False
        self._air_points = deque(maxlen=140)
        self._air_last_move_t = 0.0
        self._air_last_cast_t = 0.0
        self._air_fade_points = []
        self._air_fade_until = 0.0
        self._air_fade_shape = "NONE"
        self._air_preview_shape = "NONE"
        self._air_hold_progress = 0.0
        self._air_wait_move_after_cast = False
        self._air_cast_anchor = None
        self._prev_raw_move = None
        self._move_streak = 0
        self._pause_cross_streak = 0
        self._awakening_streak = 0
        self.awakening_ready = False
        self._awakening_hold_t = 0.0
        self._awakening_charging = False
        self._awakening_charge_prog = 0.0
        self._awakening_prev_t = time.time()
        self.ten_thousand_swords_ready = False
        self._sword_summon_hold_t = 0.0
        self._sword_summon_prog = 0.0
        self._last_sword_summon_t = 0.0
        self._last_sword_launch_t = 0.0
        self._coop_streak = 0
        self._prev_coop_skill = None
        self._prev_pinching = False
        self._last_timestamp_ms = 0
        self._vignette_cache = {}
        self._reconnect_requested = False
        self.cap = None
        self.detector = None

    def request_reconnect(self):
        self._reconnect_requested = True
        if not self.running and self.detector is not None:
            self.running = True
            self.thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.thread.start()

    def toggle_gesture_lock(self) -> bool:
        with self.lock:
            self.gesture_locked = not self.gesture_locked
            if self.gesture_locked:
                self.skill_queue.clear()
                self.analog_move = 0.0
                self.move_state = "NONE"
                self.confirmed_gesture = "LOCKED"
            return self.gesture_locked

    def is_gesture_locked(self) -> bool:
        with self.lock:
            return self.gesture_locked

    def set_spellcasting_enabled(self, enabled: bool):
        with self.lock:
            self.spellcasting_enabled = bool(enabled)
            if not enabled:
                self.is_spellcasting = False
                self._air_points.clear()
                self._air_preview_shape = "NONE"
                self._air_hold_progress = 0.0
                self._air_wait_move_after_cast = False

    def get_air_draw_state(self) -> tuple:
        with self.lock:
            pts = [(p[0], p[1]) for p in self._air_points]
            fade = list(self._air_fade_points) if time.time() < self._air_fade_until else []
            return self.is_spellcasting, pts, fade

    def get_air_draw_meta(self) -> tuple:
        with self.lock:
            f_shape = self._air_fade_shape if time.time() < self._air_fade_until else "NONE"
            return self._air_preview_shape, self._air_hold_progress, f_shape

    def set_awakening_ready(self, ready: bool):
        with self.lock:
            self.awakening_ready = bool(ready)
            if not ready:
                self._awakening_hold_t = 0.0
                self._awakening_charging = False
                self._awakening_charge_prog = 0.0

    def get_awakening_charge(self) -> tuple:
        with self.lock:
            return self._awakening_charging, self._awakening_charge_prog

    def set_swords_ready(self, ready: bool):
        with self.lock:
            self.ten_thousand_swords_ready = bool(ready)
            if ready:
                self._sword_summon_hold_t = 0.0
                self._sword_summon_prog = 0.0

    def get_sword_summon_prog(self) -> float:
        with self.lock:
            return self._sword_summon_prog

    def _get_vignette(self, h: int, w: int) -> np.ndarray:
        key = (h, w)
        if key not in self._vignette_cache:
            yy, xx = np.ogrid[:h, :w]
            cy, cx = h * 0.5, w * 0.5
            r2 = ((xx - cx) / max(1.0, cx)) ** 2 + ((yy - cy) / max(1.0, cy)) ** 2
            # Lớp tối nhẹ ở 4 góc gương camera giúp 21 điểm khớp xương phát sáng rực nổi bật
            mask = np.clip(1.0 - 0.52 * np.power(np.clip(r2, 0.0, 2.0) * 0.55, 1.35), 0.36, 1.0).astype(np.float32)
            self._vignette_cache[key] = mask[:, :, None]
        return self._vignette_cache[key]

    def start(self):
        if not os.path.exists(self.model_path):
            self.error_message = f"Thiếu model: {os.path.basename(self.model_path)}"
            return
        try:
            base_options = mp_python.BaseOptions(model_asset_path=self.model_path)
            options = mp_vision.HandLandmarkerOptions(
                base_options=base_options,
                running_mode=mp_vision.RunningMode.VIDEO,
                num_hands=2,
                min_hand_detection_confidence=0.35,
                min_hand_presence_confidence=0.35,
                min_tracking_confidence=0.35,
            )
            self.detector = mp_vision.HandLandmarker.create_from_options(options)
        except Exception as exc:
            self.error_message = f"Lỗi MediaPipe: {exc}"
            return
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()

    def _open_camera(self):
        """Mở Webcam bền bỉ trên Windows (DirectShow -> MSMF -> ANY) kèm warm-up frame."""
        backends = (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY)
        for idx in (self.camera_index, 1, 2):
            for backend in backends:
                if not self.running:
                    return None
                cap = None
                try:
                    cap = cv2.VideoCapture(idx, backend)
                    if not cap.isOpened():
                        cap.release()
                        continue
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    # Warm-up tối đa 12 khung hình (tránh lỗi frame đầu rỗng ở laptop)
                    for _ in range(12):
                        ok, fr = cap.read()
                        if ok and fr is not None and fr.size > 0:
                            self.error_message = ""
                            return cap
                        time.sleep(0.03)
                    cap.release()
                except Exception:
                    if cap is not None:
                        try:
                            cap.release()
                        except Exception:
                            pass
        return None

    def stop(self):
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap is not None:
            self.cap.release()
        if self.detector is not None:
            self.detector.close()

    @staticmethod
    def _dist(p1, p2) -> float:
        return math.hypot(p1.x - p2.x, p1.y - p2.y)

    @staticmethod
    def _joint_cos_angle(a, b, c) -> float:
        """Cos góc tại khớp b (tạo bởi vector b->a và b->c). Góc thẳng 180° -> cos = -1.0; góc gập 90° -> cos = 0.0."""
        v1x, v1y = a.x - b.x, a.y - b.y
        v2x, v2y = c.x - b.x, c.y - b.y
        n1 = math.hypot(v1x, v1y)
        n2 = math.hypot(v2x, v2y)
        if n1 < 1e-6 or n2 < 1e-6:
            return 0.0
        return max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (n1 * n2)))

    @classmethod
    def _is_finger_extended(cls, lm, tip_idx: int, pip_idx: int) -> bool:
        """Kiểm tra ngón tay duỗi thẳng bằng cả tỷ lệ khoảng cách + độ thẳng góc khớp PIP (>117°), chống nhiễu nghiêng tay."""
        mcp_idx = pip_idx - 1
        d_tip = cls._dist(lm[tip_idx], lm[0])
        d_pip = cls._dist(lm[pip_idx], lm[0])
        d_mcp = cls._dist(lm[mcp_idx], lm[0])
        cos_pip = cls._joint_cos_angle(lm[mcp_idx], lm[pip_idx], lm[tip_idx])
        return (d_tip > d_pip * 1.07) and ((d_tip - d_pip) > 0.010) and (d_tip > d_mcp * 1.12) and (cos_pip < -0.45)

    @classmethod
    def _is_finger_curled(cls, lm, tip_idx: int, pip_idx: int) -> bool:
        """Ngón tay gập gọn (tách biệt tuyệt đối với duỗi, kết hợp góc khớp PIP)."""
        if cls._is_finger_extended(lm, tip_idx, pip_idx):
            return False
        mcp_idx = pip_idx - 1
        d_tip = cls._dist(lm[tip_idx], lm[0])
        d_pip = cls._dist(lm[pip_idx], lm[0])
        cos_pip = cls._joint_cos_angle(lm[mcp_idx], lm[pip_idx], lm[tip_idx])
        return (d_tip < d_pip * 1.04) or ((d_tip - d_pip) <= 0.008) or (cos_pip > -0.15)

    @classmethod
    def _is_thumb_extended_raw(cls, lm) -> bool:
        """Kiểm tra ngón cái đang duỗi tách ra khỏi lòng bàn tay (dùng hiển thị 5 ngón & nhận diện Thumbs Up)."""
        cos_ip = cls._joint_cos_angle(lm[2], lm[3], lm[4])
        d_tip_w = cls._dist(lm[4], lm[0])
        d_mcp_w = cls._dist(lm[2], lm[0])
        d_tip_idx = cls._dist(lm[4], lm[5])
        return (cos_ip < -0.35) and (d_tip_w > d_mcp_w * 1.16) and (d_tip_idx > 0.044)

    @classmethod
    def _get_finger_states(cls, lm) -> dict:
        te = cls._is_thumb_extended_raw(lm)
        ie = cls._is_finger_extended(lm, 8, 6)
        me = cls._is_finger_extended(lm, 12, 10)
        re_ = cls._is_finger_extended(lm, 16, 14)
        pe = cls._is_finger_extended(lm, 20, 18)
        ic = cls._is_finger_curled(lm, 8, 6)
        mc = cls._is_finger_curled(lm, 12, 10)
        rc = cls._is_finger_curled(lm, 16, 14)
        pc = cls._is_finger_curled(lm, 20, 18)
        return {
            "thb_ext": te,
            "idx_ext": ie, "mid_ext": me, "rng_ext": re_, "pnk_ext": pe,
            "idx_cur": ic, "mid_cur": mc, "rng_cur": rc, "pnk_cur": pc,
            "extended_count": sum([ie, me, re_, pe]),
            "curled_count": sum([ic, mc, rc, pc]),
        }

    @staticmethod
    def _is_peace_sign(fs: dict) -> bool:
        """Chém kiếm (SLASH): Đúng 2 ngón Trỏ + Giữa duỗi thẳng, Áp út + Út gập xuống."""
        return fs["idx_ext"] and fs["mid_ext"] and (not fs["rng_ext"]) and (not fs["pnk_ext"])

    @staticmethod
    def _is_open_palm(fs: dict) -> bool:
        """Xòe 5 ngón: cả 4 ngón chính (Trỏ, Giữa, Áp út, Út) đều duỗi thẳng."""
        return fs["extended_count"] == 4

    @staticmethod
    def _is_index_only(fs: dict) -> bool:
        """Chỉ 1 ngón Trỏ duỗi thẳng, 3 ngón còn lại không duỗi."""
        return fs["idx_ext"] and (not fs["mid_ext"]) and (not fs["rng_ext"]) and (not fs["pnk_ext"])

    @classmethod
    def _is_pinch(cls, lm) -> bool:
        """Chụm ngón OK (Trỏ + Cái chạm nhau, ít nhất 2 ngón kia duỗi) — không bị nhầm với nắm tay!"""
        if lm is None:
            return False
        if cls._dist(lm[8], lm[4]) >= PINCH_DIST_THRESHOLD:
            return False
        fs = cls._get_finger_states(lm)
        other_ext = sum([fs["mid_ext"], fs["rng_ext"], fs["pnk_ext"]])
        return other_ext >= 2

    @staticmethod
    def _bbox_area(lm) -> float:
        xs = [p.x for p in lm]
        ys = [p.y for p in lm]
        return max(0.0, (max(xs) - min(xs)) * (max(ys) - min(ys)))

    @classmethod
    def _is_spell_index_only(cls, lm, fs: dict) -> bool:
        """Nhận diện tư thế Vẽ Chưởng trên không: chỉ duỗi ngón trỏ (lm[8]), gập 3 ngón [12,16,20], ngón cái thu gọn."""
        if not (fs["idx_ext"] and fs["mid_cur"] and fs["rng_cur"] and fs["pnk_cur"]):
            return False
        return not cls._is_thumbs_up(lm, fs)

    def _finalize_air_drawing(self, now: float, from_hold: bool = False, quiet_fail: bool = False):
        """Chốt quỹ đạo vẽ chưởng trên không, giữ nguyên nét vẽ trên Webcam (1.35s) để nhận biết và ra chưởng."""
        pts = list(self._air_points)
        self._air_points.clear()
        self.is_spellcasting = False
        self._air_preview_shape = "NONE"
        self._air_hold_progress = 0.0
        if len(pts) < 6 or (now - self._air_last_cast_t) < 1.15:
            return None
        shape = AirDrawingRecognizer.recognize(pts)
        self._air_fade_points = [(p[0], p[1]) for p in pts]
        if shape != "NONE":
            self._air_last_cast_t = now
            self._air_fade_shape = shape
            self._air_fade_until = now + 1.80
            return (f"JUTSU_{shape}", 0.0, now)
        self._air_fade_shape = "NONE"
        self._air_fade_until = now + 0.55
        if (not quiet_fail) and from_hold and AirDrawingRecognizer._path_length(pts) >= 0.22:
            return ("JUTSU_FAIL", 0.0, now)
        return None

    @classmethod
    def _is_thumbs_up(cls, lm, fs: dict) -> bool:
        """Nhận diện giơ Ngón Cái (Thumbs Up) nhạy cao: 4 ngón kia không duỗi, ngón cái dựng lên."""
        if fs["extended_count"] > 0 or fs["curled_count"] < 3:
            return False
        thumb_up = (lm[4].y < lm[3].y - 0.010) and (lm[3].y < lm[2].y - 0.006) and (lm[4].y < lm[5].y - 0.008)
        thumb_ext = (cls._dist(lm[4], lm[0]) / (cls._dist(lm[2], lm[0]) + 1e-6)) > 1.18
        away_from_idx = cls._dist(lm[4], lm[5]) > 0.045
        return thumb_up and thumb_ext and away_from_idx

    def _update_ema_pos(self, slot: str, lm):
        """Bộ lọc làm mượt trung bình động EMA: smooth = 0.7 * prev + 0.3 * raw."""
        raw_nav_x = (lm[0].x + lm[9].x) * 0.5
        raw_nav_y = (lm[0].y + lm[9].y) * 0.5
        prev_nav = self._smooth_nav[slot]
        if prev_nav is None:
            s_nav = (raw_nav_x, raw_nav_y)
        else:
            s_nav = (HAND_EMA_PREV * prev_nav[0] + HAND_EMA_RAW * raw_nav_x,
                     HAND_EMA_PREV * prev_nav[1] + HAND_EMA_RAW * raw_nav_y)
        self._smooth_nav[slot] = s_nav

        raw_tx, raw_ty = lm[8].x, lm[8].y
        prev_tip = self._smooth_tip[slot]
        if prev_tip is None:
            s_tip = (raw_tx, raw_ty)
        else:
            s_tip = (HAND_EMA_PREV * prev_tip[0] + HAND_EMA_RAW * raw_tx,
                     HAND_EMA_PREV * prev_tip[1] + HAND_EMA_RAW * raw_ty)
        self._smooth_tip[slot] = s_tip
        return s_nav, s_tip

    def _track_hands(self, hands_lm, now: float):
        for slot in ("H1", "H2"):
            info = self._tracked_hands[slot]
            if info is not None and (now - info["last_seen"]) > HAND_TRACK_TIMEOUT:
                self._tracked_hands[slot] = None
        if not hands_lm:
            return None, None
        cands = list(hands_lm[:2])
        centers = [((lm[0].x + lm[9].x) * 0.5, (lm[0].y + lm[9].y) * 0.5) for lm in cands]
        matched = {"H1": None, "H2": None}
        used = set()
        pairs = []
        for slot in ("H1", "H2"):
            info = self._tracked_hands[slot]
            if info is None:
                continue
            sx, sy = info["pos"]
            for ci, (cx, cy) in enumerate(centers):
                d = math.hypot(cx - sx, cy - sy)
                if d <= HAND_TRACK_MATCH_DIST:
                    pairs.append((d, slot, ci))
        pairs.sort(key=lambda item: item[0])
        for _d, slot, ci in pairs:
            if matched[slot] is not None or ci in used:
                continue
            matched[slot] = cands[ci]
            self._tracked_hands[slot] = {"pos": centers[ci], "last_seen": now}
            used.add(ci)
        for ci in range(len(cands)):
            if ci in used:
                continue
            for slot in ("H1", "H2"):
                if matched[slot] is None:
                    matched[slot] = cands[ci]
                    self._tracked_hands[slot] = {"pos": centers[ci], "last_seen": now}
                    used.add(ci)
                    break
        return matched["H1"], matched["H2"]

    def _classify_index_move(self, lm, slot: str, now: float, hand_count: int = 1, allow_open_steer: bool = False):
        """
        Điều hướng SIÊU ỔN ĐỊNH ở Nửa Trái Webcam (x < 0.50) bằng 2 ngón Trỏ + Giữa (✌️):
        - Nới lỏng kiểm tra ngón (chỉ cần ngón Trỏ hoặc Giữa đang duỗi -> không bao giờ bị rớt tín hiệu khi nghiêng tay!).
        - Hỗ trợ CẢ 2 cách điều khiển tự nhiên, khớp 100% hướng gương (không bị ngược):
          * Nghiêng 2 ngón sang Trái (ux < -0.25) HOẶC đưa tay sang mép trái (hx < 0.16) -> Chạy Trái
          * Nghiêng 2 ngón sang Phải (ux > +0.25) HOẶC đưa tay sang mép phải nửa trái (hx > 0.34) -> Chạy Phải
          * Giơ 2 ngón lên cao (tip_y < 0.42 và hướng lên uy < -0.60) -> Bật Nhảy (Edge-Lock)
          * Chỉ xuống dưới (uy > 0.52) -> Cúi
          * Khép nắm tay hoặc giữ yên vùng giữa -> Đứng yên gọn gàng
        """
        fs = self._get_finger_states(lm)
        if not (fs["idx_ext"] or fs["mid_ext"]):
            self._smooth_dir[slot] = None
            self._jump_locked[slot] = False
            return "NONE", 0.0, 0.0

        if now < self._move_lock_until[slot]:
            return "IDLE_AIM", 0.0, 0.0

        base_x = (lm[0].x + lm[5].x + lm[9].x) / 3.0
        base_y = (lm[0].y + lm[5].y + lm[9].y) / 3.0
        tip_x = (lm[8].x + lm[12].x) * 0.5
        tip_y = (lm[8].y + lm[12].y) * 0.5
        hx = (lm[0].x + lm[9].x) * 0.5

        raw_dx = tip_x - base_x
        raw_dy = tip_y - base_y
        prev_d = self._smooth_dir[slot]
        if prev_d is None:
            sdx, sdy = raw_dx, raw_dy
        else:
            sdx = HAND_EMA_PREV * prev_d[0] + HAND_EMA_RAW * raw_dx
            sdy = HAND_EMA_PREV * prev_d[1] + HAND_EMA_RAW * raw_dy
        self._smooth_dir[slot] = (sdx, sdy)

        mag = math.hypot(sdx, sdy)
        ux = (sdx / mag) if mag > 0.025 else 0.0
        uy = (sdy / mag) if mag > 0.025 else 0.0

        # Mở khóa nhảy khi hạ 2 ngón xuống dưới mức cao (tip_y > 0.48)
        if tip_y > 0.48:
            self._jump_locked[slot] = False

        # 1. Giơ 2 ngón lên cao -> Bật Nhảy 1 lần (Edge-Lock chống nhảy lặp)
        if tip_y < 0.42 and uy < -0.58 and abs(ux) <= 0.45:
            if not self._jump_locked[slot]:
                self._jump_locked[slot] = True
                return "JUMP", 0.0, ux

        # 2. Nghiêng 2 ngón sang Trái HOẶC đưa tay sang mép trái -> Chạy Trái (không bị ngược!)
        if ux < -0.25 or hx < 0.16:
            strength = max((-ux - 0.25) / 0.75 if ux < -0.25 else 0.0, (0.16 - hx) / 0.16 if hx < 0.16 else 0.0)
            analog = -min(1.0, 0.58 + strength * 0.42)
            return "MOVE_LEFT", analog, ux

        # 3. Nghiêng 2 ngón sang Phải HOẶC đưa tay sang mép phải nửa trái -> Chạy Phải (không bị ngược!)
        if ux > 0.25 or hx > 0.34:
            strength = max((ux - 0.25) / 0.75 if ux > 0.25 else 0.0, (hx - 0.34) / 0.16 if hx > 0.34 else 0.0)
            analog = min(1.0, 0.58 + strength * 0.42)
            return "MOVE_RIGHT", analog, ux

        # 4. Chỉ xuống dưới -> Cúi
        if uy > 0.52 and abs(ux) <= 0.45:
            return "CROUCH", 0.0, ux

        return "IDLE_AIM", 0.0, ux

    def _classify_hand_skill(self, lm, slot: str, now: float):
        fs = self._get_finger_states(lm)
        hist = self.hand_histories[slot]
        flt = self.side_filters[slot]
        wrist_x, wrist_y = lm[0].x, lm[0].y
        hist["wx"].append((wrist_x, now))
        hist["wy"].append((wrist_y, now))
        hist["wxy"].append((wrist_x, wrist_y, now))

        vx = 0.0
        if len(hist["wx"]) >= 2 and (now - hist["wx"][0][1]) > 0.015:
            vx = (wrist_x - hist["wx"][0][0]) / (now - hist["wx"][0][1])
        vy = 0.0
        if len(hist["wy"]) >= 2 and (now - hist["wy"][0][1]) > 0.015:
            vy = (wrist_y - hist["wy"][0][0]) / (now - hist["wy"][0][1])

        # Vận tốc 2D tức thời cổ tay trong 5 frame gần nhất (phục vụ Trọng Trảm > 1.8)
        wrist_speed = 0.0
        if len(hist["wxy"]) >= 2:
            ox, oy, ot = hist["wxy"][0]
            dt_w = now - ot
            if dt_w > 0.012:
                wrist_speed = math.hypot(wrist_x - ox, wrist_y - oy) / dt_w

        # Cảm biến Trục Z: CHỈ theo dõi diện tích khi bàn tay ĐANG XÒE 5 NGÓN (tránh mở nắm tay bị nhận nhầm thành đẩy Force Push!)
        is_open = self._is_open_palm(fs)
        cur_area = self._bbox_area(lm)
        ahist = hist["area"]
        z_growth = 1.0
        if is_open:
            ahist.append((cur_area, now))
            while ahist and (now - ahist[0][1]) > (Z_PUSH_WINDOW_SEC + 0.06):
                ahist.popleft()
            recent_areas = [a for a, t_a in ahist if (now - t_a) <= Z_PUSH_WINDOW_SEC and a > 1e-4]
            if len(recent_areas) >= 2:
                base_area = min(recent_areas[:-1])
                if base_area > 0.008:
                    z_growth = cur_area / base_area
        else:
            ahist.clear()

        if self._is_index_only(fs):
            return "IDLE", vx, wrist_speed, z_growth

        # Phân loại dáng tay tách biệt hoàn toàn, không chồng lấn:
        is_thumb = self._is_thumbs_up(lm, fs)
        is_pinky_only = fs["pnk_ext"] and (not fs["idx_ext"]) and (not fs["mid_ext"]) and (not fs["rng_ext"])
        is_three_fingers = fs["idx_ext"] and fs["mid_ext"] and fs["rng_ext"] and fs["pnk_cur"]
        is_spider_shuriken = fs["idx_ext"] and fs["pnk_ext"] and (not fs["mid_ext"]) and (not fs["rng_ext"])
        is_fist = (fs["extended_count"] == 0 and fs["curled_count"] >= 3 and not is_thumb)

        # 1. Xòe 5 ngón (Open Palm):
        #    - Đẩy thẳng vào Camera (diện tích tăng >= 38%, không vẩy ngang) -> Z-Depth Force Push
        #    - Vẩy ngang nhanh (|vx| > 0.90) -> Shadow Dash
        #    - Giữ yên 5 ngón -> IDLE (không tự kích hoạt Hỏa Độn gây loạn chiêu!)
        if is_open:
            if cur_area > 0.018 and z_growth >= Z_PUSH_GROWTH_RATIO and abs(vx) < 0.80 and (now - flt["last_zpush_time"]) >= Z_PUSH_COOLDOWN:
                ahist.clear()
                flt["last_zpush_time"] = now
                return "FORCE_PUSH", z_growth, wrist_speed, z_growth
            if abs(vx) > SHADOW_DASH_VELOCITY_MIN:
                return "SHADOW_DASH", vx, wrist_speed, z_growth
            return "IDLE", vx, wrist_speed, z_growth

        # 2. Giơ duy nhất Ngón Út -> Đổi 3 Vũ Khí Chiến Thuật (3 ngón Trỏ+Giữa+Áp út dành riêng cho VẠN KIẾM QUY TÔNG!)
        if is_pinky_only:
            if (now - flt["last_weapon_time"]) >= WEAPON_SWITCH_COOLDOWN:
                return "WEAPON_SWITCH", 0.0, wrist_speed, z_growth
            return "IDLE", vx, wrist_speed, z_growth

        # 3. Giơ 2 ngón (Trỏ + Giữa) -> Trảm Kiếm (vung nhanh -> Trọng Trảm Hỏa Diễm)
        if self._is_peace_sign(fs):
            return "NORMAL_SLASH", wrist_speed, wrist_speed, z_growth

        # 4. Giơ Ngón Cái (Thumbs Up) hoặc Ngón Trỏ + Ngón Út -> Phi Tiêu (SHURIKEN)
        if is_thumb or is_spider_shuriken:
            return "SHURIKEN", vx, wrist_speed, z_growth

        # 5. Nắm chặt tay (0 ngón duỗi, không giơ ngón cái) -> Khiên Phòng Thủ (GUARD)
        if is_fist:
            return "GUARD", vx, wrist_speed, z_growth

        return "IDLE", vx, wrist_speed, z_growth

    def _classify_two_hands(self, h1, h2) -> bool:
        if h1 is None or h2 is None or self._dist(h1[0], h2[0]) >= ULTIMATE_JOIN_DIST:
            return False
        fs1, fs2 = self._get_finger_states(h1), self._get_finger_states(h2)
        return self._is_peace_sign(fs1) and self._is_peace_sign(fs2)

    @classmethod
    def _classify_awakening_clap(cls, h1, h2) -> bool:
        """Nhận diện nắm chặt cả 2 bàn tay (Double Fist) để gồng Ki biến hình Super Saiyan."""
        if h1 is None or h2 is None:
            return False
        fs1, fs2 = cls._get_finger_states(h1), cls._get_finger_states(h2)
        fist1 = (fs1["curled_count"] >= 3 and (not fs1["idx_ext"]) and (not fs1["mid_ext"]))
        fist2 = (fs2["curled_count"] >= 3 and (not fs2["idx_ext"]) and (not fs2["mid_ext"]))
        return fist1 and fist2

    @classmethod
    def _classify_pause_cross(cls, h1, h2) -> bool:
        if h1 is None or h2 is None or cls._dist(h1[0], h2[0]) > 0.14:
            return False
        mid_x = (h1[0].x + h2[0].x) * 0.5
        if not (0.25 < mid_x < 0.75):
            return False
        t1, t2 = h1[5].x - h1[0].x, h2[5].x - h2[0].x
        return (t1 > 0.03 and t2 < -0.03) or (t1 < -0.03 and t2 > 0.03)

    def _step_side_skill_filter(self, slot: str, raw_skill: str, param: float, now: float):
        valid = ("NORMAL_SLASH", "GUARD", "SHURIKEN", "SHADOW_DASH", "FIREBALL_JUTSU", "LIGHTNING_JUTSU", "EXECUTION", "FORCE_PUSH", "WEAPON_SWITCH")
        flt = self.side_filters[slot]
        if raw_skill in valid:
            flt["streak"] = flt["streak"] + 1 if raw_skill == flt["prev_raw"] else 1
            flt["prev_raw"] = raw_skill
        else:
            flt["prev_raw"] = None
            flt["streak"] = 0
        req = 2 if raw_skill == "FORCE_PUSH" else (6 if raw_skill == "LIGHTNING_JUTSU" else (5 if raw_skill == "WEAPON_SWITCH" else STABLE_FRAMES_REQUIRED))
        confirmed, triggered = "IDLE", None
        if flt["streak"] >= req:
            # Chống loạn khi chuyển giữa 2 cử chỉ: chờ nhịp ổn định 0.28s khi đổi nhóm chiêu
            prev_c = flt.get("last_confirmed")
            if prev_c is not None and prev_c != raw_skill and (now - flt.get("last_change_t", 0.0)) < 0.28 and raw_skill not in ("GUARD", "FORCE_PUSH"):
                return "IDLE", None, flt["streak"]
            if prev_c != raw_skill:
                flt["last_confirmed"] = raw_skill
                flt["last_change_t"] = now
            confirmed = raw_skill
            self._move_lock_until[slot] = max(self._move_lock_until[slot], now + 0.26)
            if raw_skill == "FORCE_PUSH":
                triggered = (raw_skill, param, now)
                flt["last_skill_time"] = self.last_skill_time = now
                flt["streak"] = 0
            elif raw_skill == "LIGHTNING_JUTSU":
                if (now - flt["last_jutsu_time"]) >= 1.4:
                    triggered = ("LIGHTNING_JUTSU", param, now)
                    flt["last_jutsu_time"] = flt["last_skill_time"] = self.last_skill_time = now
                    flt["streak"] = 0
            elif raw_skill == "WEAPON_SWITCH":
                if (now - flt["last_weapon_time"]) >= WEAPON_SWITCH_COOLDOWN:
                    triggered = ("WEAPON_SWITCH", 0.0, now)
                    flt["last_weapon_time"] = flt["last_skill_time"] = self.last_skill_time = now
                    flt["streak"] = 0
            elif raw_skill == "NORMAL_SLASH":
                if (now - flt["last_slash_time"]) >= NORMAL_SLASH_COOLDOWN:
                    triggered = ("NORMAL_SLASH", param, now)
                    flt["last_slash_time"] = flt["last_skill_time"] = self.last_skill_time = now
            else:
                if (now - flt["last_skill_time"]) >= SKILL_COOLDOWN:
                    triggered = (raw_skill, param, now)
                    flt["last_skill_time"] = self.last_skill_time = now
                    if raw_skill == "SHADOW_DASH":
                        self.hand_histories[slot]["wx"].clear()
                        flt["streak"] = 0
        return confirmed, triggered, flt["streak"]

    def _capture_loop(self):
        fail_reads = 0
        while self.running:
            if self._reconnect_requested or self.cap is None or not self.cap.isOpened():
                self._reconnect_requested = False
                if self.cap is not None:
                    try:
                        self.cap.release()
                    except Exception:
                        pass
                    self.cap = None
                self.cap = self._open_camera()
                if self.cap is None or not self.cap.isOpened():
                    self.error_message = "Đang chờ Webcam... ([F2] thử lại)"
                    self.camera_available = False
                    # Chờ 2.2s rồi tự động thử kết nối lại (không tắt hẳn luồng)
                    for _ in range(22):
                        if not self.running or self._reconnect_requested:
                            break
                        time.sleep(0.1)
                    continue
                self.camera_available = True
                fail_reads = 0

            try:
                ret, frame = self.cap.read()
                if not ret or frame is None:
                    fail_reads += 1
                    if fail_reads >= 25:
                        self._reconnect_requested = True
                    time.sleep(0.015)
                    continue
                fail_reads = 0
                frame = cv2.flip(frame, 1)
                # Giữ trọn 100% chiều ngang cảm biến Webcam (KHÔNG cắt 2 mép trái/phải để 2 tay vung cực rộng & linh hoạt!)
                fh, fw = frame.shape[:2]
                if fw > 640:
                    nh_s = max(180, int(round(fh * (640.0 / fw))))
                    frame = cv2.resize(frame, (640, nh_s), interpolation=cv2.INTER_AREA)
                    fh, fw = frame.shape[:2]
                target_ar = WEBCAM_BOX_W / float(WEBCAM_BOX_H)
                cur_ar = fw / float(max(1, fh))
                if cur_ar < target_ar - 0.04:
                    nh = max(64, int(fw / target_ar))
                    y0 = max(0, (fh - nh) // 2)
                    frame = frame[y0 : y0 + nh, :]
                frame = np.ascontiguousarray(frame)
                h, w, _ = frame.shape
                now = time.time()
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
                ts_ms = max(self._last_timestamp_ms + 1, int(now * 1000))
                self._last_timestamp_ms = ts_ms

                t0 = time.perf_counter()
                result = self.detector.detect_for_video(mp_image, ts_ms)
                inf_ms = (time.perf_counter() - t0) * 1000.0
                self._infer_ms_ema = inf_ms if self._infer_ms_ema <= 0 else (self._infer_ms_ema * 0.85 + inf_ms * 0.15)
                dt_cam = max(1e-4, now - self._cv_prev_t)
                self._cv_prev_t = now
                self._cv_fps_ema = min(120.0, 1.0 / dt_cam) if self._cv_fps_ema <= 0 else (self._cv_fps_ema * 0.88 + min(120.0, 1.0 / dt_cam) * 0.12)

                raw_h1, raw_h2, coop_raw, raw_move = "IDLE", "IDLE", "IDLE", "NONE"
                analog_move, vx1, vx2, sp1, sp2, zg1, zg2, index_dx, hand_dist = 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0
                h1_f, h2_f, tag1_l, tag2_l = "----", "----", "NONE", "NONE"
                primary_lm = None
                pinch_active = pinch_exec = pause_raw = pause_trig = awk_raw = awk_trig = open_palm_raw = False
                sword_summon_trig = sword_launch_trig = False
                h1_lm = h2_lm = None
                right_slot = None
                air_jutsu_ev = None
                hand_count = 0

                if result.hand_landmarks:
                    hands_lm = result.hand_landmarks[:2]
                    hand_count = len(hands_lm)
                    h1_lm, h2_lm = self._track_hands(hands_lm, now)
                    if h1_lm is None:
                        self._smooth_nav["H1"] = self._smooth_tip["H1"] = self._smooth_dir["H1"] = None
                        self._jump_locked["H1"] = False
                        for k in ("wx", "wy", "wxy", "area", "iy", "jutsu", "trail"):
                            self.hand_histories["H1"][k].clear()
                    else:
                        self._update_ema_pos("H1", h1_lm)
                    if h2_lm is None:
                        self._smooth_nav["H2"] = self._smooth_tip["H2"] = self._smooth_dir["H2"] = None
                        self._jump_locked["H2"] = False
                        for k in ("wx", "wy", "wxy", "area", "iy", "jutsu", "trail"):
                            self.hand_histories["H2"][k].clear()
                    else:
                        self._update_ema_pos("H2", h2_lm)

                    # CHIA WEBCAM THÀNH 2 NỬA BẰNG NHAU (50% / 50%):
                    # - Nửa Trái (x < 0.50): CHỈ dùng để Di Chuyển (Trái / Phải / Nhảy / Cúi)
                    # - Nửa Phải (x >= 0.50): CHỈ dùng cho mọi Cử Chỉ Chiêu Thức & Vẽ Chưởng trên không!
                    def _palm_x(lm):
                        return (lm[0].x + lm[9].x) * 0.5

                    h1_is_left = (h1_lm is not None and _palm_x(h1_lm) < 0.50)
                    h2_is_left = (h2_lm is not None and _palm_x(h2_lm) < 0.50)
                    h1_is_right = (h1_lm is not None and not h1_is_left)
                    h2_is_right = (h2_lm is not None and not h2_is_left)

                    left_slot = "H1" if h1_is_left else ("H2" if h2_is_left else None)
                    right_slot = "H1" if h1_is_right else ("H2" if h2_is_right else None)

                    # VẼ CHƯỞNG TRÊN KHÔNG CHỈ Ở NỬA PHẢI (x >= 0.50):
                    # Giơ 1 ngón trỏ ở nửa phải vẽ hình (☆ ○ ∨ ✕ ―) rồi giữ yên 0.28s để nhận biết & ra chưởng!
                    draw_slot = right_slot
                    r_lm = (h1_lm if draw_slot == "H1" else h2_lm) if draw_slot else None
                    if self.spellcasting_enabled and (not self.gesture_locked) and r_lm is not None:
                        r_fs = self._get_finger_states(r_lm)
                        if self._is_spell_index_only(r_lm, r_fs):
                            s_rtip = self._smooth_tip.get(draw_slot) or (r_lm[8].x, r_lm[8].y)
                            pt_now = (float(s_rtip[0]), float(s_rtip[1]), now)
                            if self._air_wait_move_after_cast:
                                if self._air_cast_anchor is None or math.hypot(pt_now[0] - self._air_cast_anchor[0], pt_now[1] - self._air_cast_anchor[1]) >= 0.036:
                                    self._air_wait_move_after_cast = False
                                    self._air_cast_anchor = None
                                    self._air_points.append(pt_now)
                                    self._air_last_move_t = now
                                    self.is_spellcasting = True
                            else:
                                if not self._air_points:
                                    self._air_points.append(pt_now)
                                    self._air_last_move_t = now
                                    self.is_spellcasting = True
                                else:
                                    lp = self._air_points[-1]
                                    if math.hypot(pt_now[0] - lp[0], pt_now[1] - lp[1]) >= 0.007:
                                        self._air_points.append(pt_now)
                                        self._air_last_move_t = now
                                        self._air_hold_progress = 0.0
                                        self.is_spellcasting = True
                                        if len(self._air_points) >= 6:
                                            ap_list = list(self._air_points)
                                            xs_a = [p[0] for p in ap_list]
                                            ys_a = [p[1] for p in ap_list]
                                            span_a = max(max(xs_a) - min(xs_a), max(ys_a) - min(ys_a))
                                            if AirDrawingRecognizer._path_length(ap_list) >= 0.12 and span_a >= 0.07:
                                                self._air_preview_shape = AirDrawingRecognizer.recognize(ap_list)
                                    else:
                                        ap_list = list(self._air_points)
                                        if len(ap_list) >= 6:
                                            xs_a = [p[0] for p in ap_list]
                                            ys_a = [p[1] for p in ap_list]
                                            span_a = max(max(xs_a) - min(xs_a), max(ys_a) - min(ys_a))
                                            plen = AirDrawingRecognizer._path_length(ap_list)
                                        else:
                                            span_a, plen = 0.0, 0.0
                                        if len(ap_list) >= 6 and plen >= 0.14 and span_a >= 0.09:
                                            hold_t = now - self._air_last_move_t
                                            self._air_hold_progress = min(1.0, hold_t / 1.10)
                                            self._air_preview_shape = AirDrawingRecognizer.recognize(ap_list)
                                            if hold_t >= 1.10:
                                                air_jutsu_ev = self._finalize_air_drawing(now, from_hold=True, quiet_fail=False)
                                                self._air_wait_move_after_cast = True
                                                self._air_cast_anchor = (pt_now[0], pt_now[1])
                        else:
                            self._air_wait_move_after_cast = False
                            self._air_cast_anchor = None
                            if self.is_spellcasting:
                                air_jutsu_ev = self._finalize_air_drawing(now, from_hold=False, quiet_fail=True)
                    else:
                        self._air_wait_move_after_cast = False
                        self._air_cast_anchor = None
                        if self.is_spellcasting:
                            air_jutsu_ev = self._finalize_air_drawing(now, from_hold=False, quiet_fail=True)

                    # NỬA TRÁI (x < 0.50): CHỈ chạy điều hướng di chuyển! Nửa phải KHÔNG bao giờ điều hướng di chuyển!
                    m1, a1, dx1 = self._classify_index_move(h1_lm, "H1", now, hand_count) if h1_is_left else ("NONE", 0.0, 0.0)
                    m2, a2, dx2 = self._classify_index_move(h2_lm, "H2", now, hand_count) if h2_is_left else ("NONE", 0.0, 0.0)
                    # Con trỏ Menu vẫn nhận bất kỳ tay nào đang giơ (ưu tiên tay phải -> tay trái) để chọn Menu dễ dàng
                    primary_slot = right_slot if right_slot is not None else left_slot
                    primary_lm = h1_lm if primary_slot == "H1" else (h2_lm if primary_slot == "H2" else None)

                    # Chụm ngón OK (Kết liễu / Bấm Menu): ưu tiên tay bên phải (trên Menu nhận cả 2 tay)
                    pinch_active = (self._is_pinch(h1_lm) if (h1_is_right or not self.spellcasting_enabled) else False) or (
                        self._is_pinch(h2_lm) if (h2_is_right or not self.spellcasting_enabled) else False
                    )
                    if self._prev_pinching and not pinch_active and (now - self.last_exec_time) >= 0.9:
                        pinch_exec = True
                        self.last_exec_time = now
                    self._prev_pinching = pinch_active

                    if m1 in ("JUMP", "CROUCH", "MOVE_LEFT", "MOVE_RIGHT"):
                        raw_move, raw_analog, index_dx = m1, a1, dx1
                    elif m2 in ("JUMP", "CROUCH", "MOVE_LEFT", "MOVE_RIGHT"):
                        raw_move, raw_analog, index_dx = m2, a2, dx2
                    else:
                        raw_move, raw_analog, index_dx = "NONE", 0.0, 0.0

                    # Làm mượt tín hiệu tốc độ analog & ngắt gọn ngay khi vào Deadzone
                    if abs(raw_analog) < 0.05:
                        self._analog_smooth = 0.0
                    else:
                        self._analog_smooth = HAND_EMA_PREV * self._analog_smooth + HAND_EMA_RAW * raw_analog
                    analog_move = 0.0 if abs(self._analog_smooth) < 0.05 else self._analog_smooth

                    if h1_lm is not None and self._is_open_palm(self._get_finger_states(h1_lm)):
                        open_palm_raw = True
                    if h2_lm is not None and self._is_open_palm(self._get_finger_states(h2_lm)):
                        open_palm_raw = True

                    if h1_lm is not None and h2_lm is not None:
                        pause_raw = self._classify_pause_cross(h1_lm, h2_lm)
                        awk_raw = (not pause_raw) and self._classify_awakening_clap(h1_lm, h2_lm)

                    # NỬA PHẢI (x >= 0.50): CHỈ nhận các cử chỉ chiêu thức! Nửa trái tuyệt đối không kích hoạt chiêu!
                    sword_summon_trig = False
                    sword_launch_trig = False
                    with self.lock:
                        sw_ready_now = self.ten_thousand_swords_ready and (not self.gesture_locked)
                    r_skill_lm = (h1_lm if right_slot == "H1" else h2_lm) if right_slot else None
                    r_sw_holding = False
                    if r_skill_lm is not None and self.spellcasting_enabled and (not self.gesture_locked):
                        r_fs_sw = self._get_finger_states(r_skill_lm)
                        is_three_up = r_fs_sw["idx_ext"] and r_fs_sw["mid_ext"] and r_fs_sw["rng_ext"] and (not r_fs_sw["pnk_ext"])
                        # Nhịp 1 (Vạn Kiếm Quy Tông): Giơ 3 ngón Trỏ + Giữa + Áp út chĩa thẳng lên trời (uy < -0.68), giữ 0.45s -> SWORD_SUMMON
                        if (not sw_ready_now) and is_three_up and (now - self._last_sword_summon_t) >= 2.0:
                            bx_s = (r_skill_lm[0].x + r_skill_lm[9].x) * 0.5
                            by_s = (r_skill_lm[0].y + r_skill_lm[9].y) * 0.5
                            tx_s = (r_skill_lm[8].x + r_skill_lm[12].x + r_skill_lm[16].x) / 3.0
                            ty_s = (r_skill_lm[8].y + r_skill_lm[12].y + r_skill_lm[16].y) / 3.0
                            mag_s = math.hypot(tx_s - bx_s, ty_s - by_s)
                            uy_s = (ty_s - by_s) / max(1e-5, mag_s)
                            if mag_s > 0.05 and uy_s < -0.68:
                                r_sw_holding = True
                                self._sword_summon_hold_t += min(0.12, dt_cam)
                                self._sword_summon_prog = min(1.0, self._sword_summon_hold_t / 0.75)
                                if self._sword_summon_hold_t >= 0.75:
                                    sword_summon_trig = True
                                    self._last_sword_summon_t = now
                                    self._sword_summon_hold_t = 0.0
                                    self._sword_summon_prog = 0.0
                            else:
                                self._sword_summon_hold_t = max(0.0, self._sword_summon_hold_t - dt_cam * 2.0)
                                self._sword_summon_prog = min(1.0, self._sword_summon_hold_t / 0.75)
                        else:
                            self._sword_summon_hold_t = max(0.0, self._sword_summon_hold_t - dt_cam * 2.5)
                            self._sword_summon_prog = min(1.0, self._sword_summon_hold_t / 0.75)

                    if h1_is_right and not (right_slot == "H1" and r_sw_holding):
                        raw_h1, vx1, sp1, zg1 = self._classify_hand_skill(h1_lm, "H1", now)
                    if h2_is_right and not (right_slot == "H2" and r_sw_holding):
                        raw_h2, vx2, sp2, zg2 = self._classify_hand_skill(h2_lm, "H2", now)

                    # Nhịp 2 (Phóng Vạn Kiếm): Khi đang có kiếm lơ lửng, vung nhanh tay phải sang ngang hoặc chém xuống -> SWORD_LAUNCH!
                    if sw_ready_now and right_slot is not None and (now - self._last_sword_launch_t) >= 0.5:
                        rh = self.hand_histories[right_slot]
                        rvx = 0.0
                        rvy = 0.0
                        if len(rh["wx"]) >= 2 and (now - rh["wx"][0][1]) > 0.015:
                            rvx = (rh["wx"][-1][0] - rh["wx"][0][0]) / (now - rh["wx"][0][1])
                        if len(rh["wy"]) >= 2 and (now - rh["wy"][0][1]) > 0.015:
                            rvy = (rh["wy"][-1][0] - rh["wy"][0][0]) / (now - rh["wy"][0][1])
                        if abs(rvx) > 0.72 or rvy > 0.72:
                            sword_launch_trig = True
                            self._last_sword_launch_t = now
                            raw_h1 = raw_h2 = "IDLE"

                    if h1_lm is not None and h2_lm is not None and self._classify_two_hands(h1_lm, h2_lm):
                        coop_raw = "ULTIMATE_STORM"
                        raw_h1 = raw_h2 = "IDLE"

                    def _fmt(lm):
                        fs = self._get_finger_states(lm)
                        return ("T" if fs["thb_ext"] else "-") + ("I" if fs["idx_ext"] else "-") + ("M" if fs["mid_ext"] else "-") + ("R" if fs["rng_ext"] else "-") + ("P" if fs["pnk_ext"] else "-")

                    def _draw_sk(lm, slot, bcol, tcol, _tag, move_dir="NONE"):
                        pts = [(int(p.x * w), int(p.y * h)) for p in lm]
                        fs = self._get_finger_states(lm)
                        tip_ext = {4: fs["thb_ext"], 8: fs["idx_ext"], 12: fs["mid_ext"], 16: fs["rng_ext"], 20: fs["pnk_ext"]}
                        tr = self.hand_histories[slot]["trail"]
                        tr.append(pts[8])
                        for ti in range(1, len(tr)):
                            cv2.line(frame, tr[ti - 1], tr[ti], tcol, max(1, ti // 2))
                        # Khung xương bàn tay rõ nét + tô màu phân biệt rõ ngón DUỖI (sáng xanh-vàng) vs ngón GẬP (xám tối)
                        for s_i, e_i in HAND_CONNECTIONS:
                            cv2.line(frame, pts[s_i], pts[e_i], bcol, 2, cv2.LINE_AA)
                        for idx, (px, py) in enumerate(pts):
                            if idx in tip_ext:
                                is_up = tip_ext[idx]
                                c_fill = (120, 255, 80) if is_up else (92, 96, 110)
                                cv2.circle(frame, (px, py), 7 if is_up else 4, c_fill, -1, cv2.LINE_AA)
                                if is_up:
                                    cv2.circle(frame, (px, py), 11, (212, 245, 0), 2, cv2.LINE_AA)
                            elif idx == 0:
                                cv2.circle(frame, (px, py), 5, tcol, -1, cv2.LINE_AA)
                            else:
                                cv2.circle(frame, (px, py), 3, (220, 235, 245), -1, cv2.LINE_AA)
                        # Mũi tên chỉ hướng trực quan ngay đầu 2 ngón Trỏ+Giữa khi đang điều hướng Trái/Phải/Lên/Xuống
                        if move_dir in ("MOVE_LEFT", "MOVE_RIGHT", "JUMP", "CROUCH"):
                            ax = (pts[8][0] + pts[12][0]) // 2
                            ay = (pts[8][1] + pts[12][1]) // 2
                            dd = {"MOVE_LEFT": (-26, 0), "MOVE_RIGHT": (26, 0), "JUMP": (0, -26), "CROUCH": (0, 26)}[move_dir]
                            cv2.arrowedLine(frame, (ax, ay), (ax + dd[0], ay + dd[1]), (120, 255, 110), 3, cv2.LINE_AA, tipLength=0.45)

                    # Phủ lớp tối góc (vignette) trước khi vẽ 21 khớp xương để bàn tay phát sáng rực rỡ
                    frame = np.clip(frame.astype(np.float32) * self._get_vignette(h, w), 0, 255).astype(np.uint8)

                    if h1_lm is not None and h2_lm is not None:
                        hand_dist = self._dist(h1_lm[0], h2_lm[0])
                        if hand_dist < ULTIMATE_JOIN_DIST * 1.45:
                            p1 = (int(h1_lm[0].x * w), int(h1_lm[0].y * h))
                            p2 = (int(h2_lm[0].x * w), int(h2_lm[0].y * h))
                            cv2.line(frame, p1, p2, (221, 78, 157) if hand_dist < ULTIMATE_JOIN_DIST else (212, 245, 0), 3, cv2.LINE_AA)

                    active_fingers_tuple = (False, False, False, False, False)
                    if h1_lm is not None:
                        h1_f = _fmt(h1_lm)
                        tag1_l = coop_raw if coop_raw != "IDLE" else (raw_h1 if raw_h1 != "IDLE" else (m1 if m1 not in ("NONE", "IDLE_AIM") else "READY"))
                        _draw_sk(h1_lm, "H1", (212, 245, 0), (212, 245, 0), tag1_l, m1)
                        fs_a = self._get_finger_states(h1_lm)
                        active_fingers_tuple = (fs_a["thb_ext"], fs_a["idx_ext"], fs_a["mid_ext"], fs_a["rng_ext"], fs_a["pnk_ext"])
                    if h2_lm is not None:
                        h2_f = _fmt(h2_lm)
                        tag2_l = coop_raw if coop_raw != "IDLE" else (raw_h2 if raw_h2 != "IDLE" else (m2 if m2 not in ("NONE", "IDLE_AIM") else "READY"))
                        _draw_sk(h2_lm, "H2", (89, 160, 197), (68, 208, 255), tag2_l, m2)
                        if h1_lm is None or raw_h2 != "IDLE":
                            fs_b = self._get_finger_states(h2_lm)
                            active_fingers_tuple = (fs_b["thb_ext"], fs_b["idx_ext"], fs_b["mid_ext"], fs_b["rng_ext"], fs_b["pnk_ext"])
                else:
                    frame = np.clip(frame.astype(np.float32) * self._get_vignette(h, w), 0, 255).astype(np.uint8)
                    active_fingers_tuple = (False, False, False, False, False)
                    if self.is_spellcasting:
                        air_jutsu_ev = self._finalize_air_drawing(now)
                    primary_slot = None
                    self._analog_smooth = 0.0
                    self._pause_cross_streak = self._awakening_streak = self._coop_streak = 0
                    self._prev_coop_skill = None
                    self._prev_pinching = False
                    self._smooth_nav["H1"] = self._smooth_nav["H2"] = None
                    self._smooth_tip["H1"] = self._smooth_tip["H2"] = None
                    self._smooth_dir["H1"] = self._smooth_dir["H2"] = None
                    self._jump_locked["H1"] = self._jump_locked["H2"] = False
                    for s in ("H1", "H2"):
                        for k in ("wx", "wy", "wxy", "area", "iy", "jutsu", "trail"):
                            self.hand_histories[s][k].clear()

                # Vẽ đường chia đôi Webcam 50% / 50% (Trái: DI CHUYỂN | Phải: CHIÊU THỨC)
                mid_x_cam = w // 2
                for dy_s in range(6, h - 26, 14):
                    cv2.line(frame, (mid_x_cam, dy_s), (mid_x_cam, min(h - 26, dy_s + 8)), (110, 190, 210), 2, cv2.LINE_AA)
                cv2.rectangle(frame, (0, h - 26), (mid_x_cam - 1, h), (10, 22, 20), -1)
                cv2.rectangle(frame, (mid_x_cam + 1, h - 26), (w, h), (16, 14, 28), -1)
                cv2.putText(frame, "DI CHUYEN", (max(8, mid_x_cam // 2 - 44), h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (120, 245, 175), 1, cv2.LINE_AA)
                cv2.putText(frame, "CHIEU THUC", (mid_x_cam + max(8, mid_x_cam // 2 - 50), h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (90, 225, 255), 1, cv2.LINE_AA)

                # Vẽ & GIỮ NGUYÊN các đường vẽ chưởng (chỉ vẽ khi đã có nét vẽ thật sự, không nhấp nháy lúc chỉ hướng đi!)
                live_draw_ready = False
                if len(self._air_points) >= 5:
                    ap_chk = list(self._air_points)
                    xs_c = [p[0] for p in ap_chk]
                    ys_c = [p[1] for p in ap_chk]
                    live_draw_ready = (AirDrawingRecognizer._path_length(ap_chk) >= 0.14 and max(max(xs_c) - min(xs_c), max(ys_c) - min(ys_c)) >= 0.09)
                cam_draw_pts = list(self._air_points) if live_draw_ready else (
                    list(self._air_fade_points) if (now < self._air_fade_until and len(self._air_fade_points) >= 2) else []
                )
                is_cam_fade = (not live_draw_ready and len(cam_draw_pts) >= 2)
                if len(cam_draw_pts) >= 2:
                    na = len(cam_draw_pts)
                    fade_k = max(0.25, min(1.0, (self._air_fade_until - now) / 1.35)) if is_cam_fade else 1.0
                    for ai in range(1, na):
                        u = ai / float(na - 1)
                        if is_cam_fade and self._air_fade_shape != "NONE":
                            # Nét đã chốt thành công phát sáng Vàng Kim rực rỡ giữ nguyên trên Webcam
                            col_bgr = (int(40 * fade_k), int(225 * fade_k), int(255 * fade_k))
                        else:
                            b_c = int(212 * (1.0 - u) * fade_k)
                            g_c = int((245 - 30 * u) * fade_k)
                            r_c = int(255 * u * fade_k)
                            col_bgr = (b_c, g_c, r_c)
                        p0 = (int(cam_draw_pts[ai - 1][0] * w), int(cam_draw_pts[ai - 1][1] * h))
                        p1 = (int(cam_draw_pts[ai][0] * w), int(cam_draw_pts[ai][1] * h))
                        cv2.line(frame, p0, p1, col_bgr, max(3, int((7 if is_cam_fade else 6) * max(0.45, u))), cv2.LINE_AA)
                        cv2.line(frame, p0, p1, (255, 255, 255), max(1, int(2 * max(0.5, u))), cv2.LINE_AA)
                    # Vòng tiến trình "Giữ nguyên cử chỉ để ra chưởng" ngay tại đầu ngón trỏ trên Webcam
                    if (not is_cam_fade) and self._air_hold_progress > 0.04:
                        tip_p = (int(cam_draw_pts[-1][0] * w), int(cam_draw_pts[-1][1] * h))
                        ang_end = int(360 * self._air_hold_progress)
                        cv2.ellipse(frame, tip_p, (22, 22), -90, 0, ang_end, (0, 215, 255), 3, cv2.LINE_AA)
                    # Hiển thị tên hình đang nhận diện / vừa xuất chiêu ngay góc trên khung Webcam
                    shown_sh = self._air_fade_shape if is_cam_fade else self._air_preview_shape
                    if shown_sh and shown_sh != "NONE":
                        sh_tag = {"STAR": "STAR", "CIRCLE": "CIRCLE", "V_SHAPE": "V-BOLT", "CROSS": "X-SLASH", "LINE": "DASH"}.get(shown_sh, shown_sh)
                        cv2.rectangle(frame, (8, 8), (118, 34), (10, 12, 20), -1)
                        cv2.rectangle(frame, (8, 8), (118, 34), (0, 215, 255), 1)
                        cv2.putText(frame, sh_tag, (16, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 235, 255), 2, cv2.LINE_AA)

                # Vòng tụ lực Kiếm Chỉ ("KIEM CHI...") trên khung Webcam khi đang giữ 2 ngón hướng lên 0.45s
                if self._sword_summon_prog > 0.06 and h1_lm is not None or (self._sword_summon_prog > 0.06 and h2_lm is not None):
                    sw_lm = (h1_lm if right_slot == "H1" else h2_lm) if right_slot else None
                    if sw_lm is not None:
                        sx_k = int(((sw_lm[8].x + sw_lm[12].x) * 0.5) * w)
                        sy_k = int(((sw_lm[8].y + sw_lm[12].y) * 0.5) * h)
                        cv2.ellipse(frame, (sx_k, sy_k), (24, 24), -90, 0, int(360 * self._sword_summon_prog), (212, 245, 0), 3, cv2.LINE_AA)
                        cv2.putText(frame, "KIEM CHI", (max(6, sx_k - 36), max(18, sy_k - 28)), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 225, 255), 2, cv2.LINE_AA)

                self._open_palm_streak = min(10, self._open_palm_streak + 1) if open_palm_raw else 0
                if pause_raw:
                    self._pause_cross_streak += 1
                    if self._pause_cross_streak >= 3 and (now - self.last_pause_toggle_time) >= 1.2:
                        pause_trig = True
                        self.last_pause_toggle_time = now
                        self._pause_cross_streak = 0
                else:
                    self._pause_cross_streak = 0
                awk_dt = min(0.12, max(0.0, now - self._awakening_prev_t))
                self._awakening_prev_t = now
                with self.lock:
                    awk_rdy = self.awakening_ready and (not self.gesture_locked)
                if awk_raw and awk_rdy and (now - self.last_awakening_time) >= 1.5:
                    self._awakening_hold_t += awk_dt
                    awk_prog = min(1.0, self._awakening_hold_t / 1.2)
                    # Vẽ vòng tiến trình tụ lực "ĐANG GỒNG KI..." trực tiếp trên khung Webcam!
                    if h1_lm is not None and h2_lm is not None:
                        cx_k = int(((h1_lm[0].x + h2_lm[0].x) * 0.5) * w)
                        cy_k = int(((h1_lm[9].y + h2_lm[9].y) * 0.5) * h)
                        cv2.circle(frame, (cx_k, cy_k), 34, (40, 22, 68), 2, cv2.LINE_AA)
                        cv2.ellipse(frame, (cx_k, cy_k), (34, 34), -90, 0, int(360 * awk_prog), (0, 215, 255), 4, cv2.LINE_AA)
                        cv2.ellipse(frame, (cx_k, cy_k), (27, 27), -90, 0, int(360 * awk_prog), (255, 80, 220), 2, cv2.LINE_AA)
                        cv2.rectangle(frame, (max(4, cx_k - 58), max(4, cy_k - 58)), (min(w - 4, cx_k + 58), max(26, cy_k - 36)), (12, 10, 22), -1)
                        cv2.putText(frame, "GONG KI...", (max(10, cx_k - 48), max(21, cy_k - 41)), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 225, 255), 2, cv2.LINE_AA)
                    if self._awakening_hold_t >= 1.2:
                        awk_trig = True
                        self.last_awakening_time = now
                        self._awakening_hold_t = 0.0
                        awk_prog = 0.0
                else:
                    self._awakening_hold_t = max(0.0, self._awakening_hold_t - awk_dt * 2.5)
                    awk_prog = min(1.0, self._awakening_hold_t / 1.2) if awk_rdy else 0.0
                with self.lock:
                    self._awakening_charging = (awk_prog > 0.03 and awk_rdy)
                    self._awakening_charge_prog = awk_prog

                active_move = "NONE"
                jump_trig = False
                if raw_move == "JUMP":
                    # Edge-triggered Jump (đã có khóa chống nhảy nhầm trong _classify_index_move)
                    active_move = "JUMP"
                    if (now - self.last_jump_time) >= 0.65:
                        jump_trig = True
                        self.last_jump_time = now
                elif raw_move in ("MOVE_LEFT", "MOVE_RIGHT", "CROUCH"):
                    self._move_streak = self._move_streak + 1 if raw_move == self._prev_raw_move else 1
                    self._prev_raw_move = raw_move
                    if self._move_streak >= MOVE_STABLE_FRAMES:
                        active_move = raw_move
                else:
                    self._prev_raw_move = None
                    self._move_streak = 0

                triggered_events = []
                h1_c = h2_c = coop_c = "IDLE"
                max_st = 0
                if coop_raw == "ULTIMATE_STORM":
                    self._coop_streak = self._coop_streak + 1 if coop_raw == self._prev_coop_skill else 1
                    self._prev_coop_skill = coop_raw
                    max_st = self._coop_streak
                    if self._coop_streak >= STABLE_FRAMES_REQUIRED and (now - self.last_ultimate_time) >= self.ultimate_cooldown:
                        coop_c = coop_raw
                        triggered_events.append(("ULTIMATE_STORM", 0.0, now))
                        self.last_ultimate_time = self.last_skill_time = now
                        self._coop_streak = 0
                    self.side_filters["H1"]["streak"] = self.side_filters["H2"]["streak"] = 0
                else:
                    self._prev_coop_skill = None
                    self._coop_streak = 0
                    h1_c, ev1, s1 = self._step_side_skill_filter("H1", raw_h1, vx1, now)
                    h2_c, ev2, s2 = self._step_side_skill_filter("H2", raw_h2, vx2, now)
                    if ev1:
                        triggered_events.append(ev1)
                    if ev2:
                        triggered_events.append(ev2)
                    max_st = max(s1, s2)

                confirmed = coop_c if coop_c != "IDLE" else (f"{h1_c}+{h2_c}" if (h1_c != "IDLE" and h2_c != "IDLE") else (h1_c if h1_c != "IDLE" else h2_c))
                raw_sum = "NO HAND" if not result.hand_landmarks else (coop_raw if coop_raw != "IDLE" else (f"{raw_h1}+{raw_h2}" if (raw_h1 != "IDLE" and raw_h2 != "IDLE") else (raw_h1 if raw_h1 != "IDLE" else (raw_h2 if raw_h2 != "IDLE" else raw_move))))

                small_rgb = cv2.cvtColor(cv2.resize(frame, (WEBCAM_BOX_W, WEBCAM_BOX_H)), cv2.COLOR_BGR2RGB)
                frame_bytes = small_rgb.tobytes()

                with self.lock:
                    self.latest_frame_bytes = frame_bytes
                    locked = self.gesture_locked
                    self.raw_gesture = "LOCKED" if locked else raw_sum
                    self.confirmed_gesture = "LOCKED" if locked else confirmed
                    self.hand1_confirmed = "LOCKED" if locked else (coop_c if coop_c != "IDLE" else h1_c)
                    self.hand2_confirmed = "LOCKED" if locked else (coop_c if coop_c != "IDLE" else h2_c)
                    self.detected_hand_count = hand_count
                    self.move_state = "NONE" if locked else active_move
                    self.analog_move = 0.0 if locked else analog_move
                    self.wrist_vx = 0.0 if locked else (vx1 if abs(vx1) >= abs(vx2) else vx2)
                    self.wrist_speed = 0.0 if locked else max(sp1, sp2)
                    self.z_growth = 1.0 if locked else max(zg1, zg2)
                    self.index_dx = 0.0 if locked else index_dx
                    s_ptr = self._smooth_tip.get(primary_slot) if primary_slot else None
                    self.index_pos = None if locked else ((float(s_ptr[0]), float(s_ptr[1])) if s_ptr is not None else ((float(primary_lm[8].x), float(primary_lm[8].y)) if primary_lm is not None else None))
                    self.is_pinching = False if locked else pinch_active
                    self.is_open_palm_active = False if locked else (self._open_palm_streak >= 3)
                    self.streak_count = 0 if locked else max_st
                    self.cv_telemetry = {
                        "hands": hand_count, "cv_fps": self._cv_fps_ema, "infer_ms": self._infer_ms_ema,
                        "h1_fingers": h1_f, "h2_fingers": h2_f, "h1_tag": "LOCKED" if locked else tag1_l, "h2_tag": "LOCKED" if locked else tag2_l,
                        "vx": self.wrist_vx, "speed": self.wrist_speed, "z_growth": self.z_growth, "hand_dist": hand_dist,
                        "active_fingers": (False, False, False, False, False) if locked else active_fingers_tuple,
                        "gesture_conf": 0.0 if locked else (1.0 if (confirmed != "IDLE" or active_move != "NONE") else min(1.0, max_st / float(max(1, STABLE_FRAMES_REQUIRED)))),
                    }
                    if not locked:
                        if pause_trig:
                            self.skill_queue.append(("PAUSE_TOGGLE", 0.0, now))
                        if awk_trig:
                            self.skill_queue.append(("AWAKENING", 0.0, now))
                        if pinch_exec:
                            self.skill_queue.append(("EXECUTION_PINCH", 0.0, now))
                        if jump_trig:
                            self.skill_queue.append(("JUMP", 0.0, now))
                        if sword_summon_trig:
                            self.skill_queue.append(("SWORD_SUMMON", 0.0, now))
                        if sword_launch_trig:
                            self.skill_queue.append(("SWORD_LAUNCH", 0.0, now))
                        if air_jutsu_ev is not None:
                            self.skill_queue.append(air_jutsu_ev)
                        for tev in triggered_events:
                            self.skill_queue.append(tev)
            except Exception as exc:
                self.error_message = f"Lỗi Cam: {exc}"
                time.sleep(0.05)

    def poll_skills(self):
        with self.lock:
            items = list(self.skill_queue)
            self.skill_queue.clear()
            fb = self.latest_frame_bytes
            res = (items, self.raw_gesture, self.confirmed_gesture, self.move_state, self.index_dx, self.last_skill_time, self.last_ultimate_time, self.streak_count)
        cam_surf = None
        if fb is not None and len(fb) == WEBCAM_BOX_W * WEBCAM_BOX_H * 3:
            cam_surf = pygame.image.frombuffer(fb, (WEBCAM_BOX_W, WEBCAM_BOX_H), "RGB")
        return (res[0], cam_surf, res[1], res[2], res[3], res[4], res[5], res[6], res[7])

    def get_cursor_state(self):
        with self.lock:
            return self.index_pos, self.is_pinching

    def get_control_status(self) -> float:
        with self.lock:
            return self.analog_move

    def get_cv_telemetry(self) -> dict:
        with self.lock:
            return dict(self.cv_telemetry)

    def get_open_palm_active(self) -> bool:
        with self.lock:
            return self.is_open_palm_active

    def set_ultimate_cooldown(self, cd: float):
        with self.lock:
            self.ultimate_cooldown = max(1.0, float(cd))


# ==============================================================================
# 3. HỆ THỐNG ÂM THANH ĐA LỚP (4-LAYER JAPANESE DARK SYNTH, TAIKO & SHAMISEN)
# ==============================================================================
class SoundManager:
    """
    Bộ tổng hợp âm thanh DSP đa lớp chuẩn Ninja Gaiden (NumPy + Wave):
    - Nhạc nền Chiến Đấu 145 BPM (bgm_ragebound.wav): 4 lớp hòa âm trên thang ngũ cung
      Hirajoshi / In-sen (Trống Taiko 55-90Hz + Hyoshigi, FM Synth Bass móc đơn,
      Shamisen Karplus-Strong gảy sắc bén, Dark Synth Pad).
    - Nhạc Boss riêng biệt 165 BPM (bgm_boss.wav): hợp âm thứ căng thẳng & trống Taiko dồn liên hồi.
    - Hỗ trợ chèn nhạc ngoài tùy chọn: ưu tiên phát assets/sounds/custom_bgm.mp3 (.ogg) nếu có.
    - Hiệu ứng va chạm uy lực (Punchy SFX): Katana rít kim loại + gió, Parry leng keng vang 0.6s,
      và Nổ chưởng Sub-drop trầm sâu.
    """

    AUDIO_DSP_VERSION = "v2_4layer_taiko_shamisen_b"
    SAMPLE_RATE = 44100
    SFX_VOLUMES = {
        "slash": 0.76,
        "shuriken": 0.58,
        "guard": 0.80,
        "deflect": 0.90,
        "dodge": 0.62,
        "boost": 0.84,
        "walljump": 0.58,
        "hypercharge": 0.88,
        "hyperslash": 0.94,
        "kumori": 0.88,
        "boss_slam": 0.96,
        "explosion": 0.92,
        "ultimate": 0.90,
        "hit": 0.74,
        "jump": 0.50,
        "step": 0.30,
        "victory": 0.80,
        "gameover": 0.80,
        "cutin_flash": 0.90,
        "finisher_riser": 0.86,
        "finisher_whoosh": 0.80,
        "finisher_sheathe": 0.92,
        "finisher_boom": 0.96,
        "force_push": 0.92,
        "weapon_swap": 0.84,
        "shrine_heal": 0.86,
        "heavy_flame": 0.95,
        "thunder_strike": 0.92,
    }

    def __init__(self, sound_dir: str = SOUND_DIR):
        self.sound_dir = sound_dir
        self.mixer_ready = False
        self.muted = False
        self.sounds = {}
        self.bgm_path = os.path.join(self.sound_dir, "bgm_ragebound.wav")
        self.bgm_calm_path = os.path.join(self.sound_dir, "bgm_calm.wav")
        self.bgm_boss_path = os.path.join(self.sound_dir, "bgm_boss.wav")
        self.custom_bgm_path = self._find_custom_bgm()
        self.using_custom_bgm = False
        self.bgm_calm_snd = None
        self.bgm_battle_snd = None
        self.bgm_boss_snd = None
        self.ch_calm = None
        self.ch_battle = None
        self.ch_boss = None
        self.combat_blend = 0.0   # 0.0 = sáo trúc/mưa -> 1.0 = trống Taiko 145 BPM
        self.boss_blend = 0.0     # 0.0 = thường -> 1.0 = Boss Theme 165 BPM
        self.bgm_active = False
        self._ensure_all_wavs()
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=self.SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(3)  # Dành riêng Channel 0, 1, 2 cho 3 lớp nhạc nền (Calm / Battle / Boss)
            self.ch_calm = pygame.mixer.Channel(0)
            self.ch_battle = pygame.mixer.Channel(1)
            self.ch_boss = pygame.mixer.Channel(2)
            self.mixer_ready = True
        except Exception:
            self.mixer_ready = False
            return
        for name, vol in self.SFX_VOLUMES.items():
            p = os.path.join(self.sound_dir, f"{name}.wav")
            try:
                snd = pygame.mixer.Sound(p)
                snd.set_volume(vol)
                self.sounds[name] = snd
            except Exception:
                pass
        try:
            if os.path.exists(self.bgm_calm_path):
                self.bgm_calm_snd = pygame.mixer.Sound(self.bgm_calm_path)
            if os.path.exists(self.bgm_path):
                self.bgm_battle_snd = pygame.mixer.Sound(self.bgm_path)
            if os.path.exists(self.bgm_boss_path):
                self.bgm_boss_snd = pygame.mixer.Sound(self.bgm_boss_path)
        except Exception:
            pass

    def _find_custom_bgm(self):
        """Ưu tiên phát file nhacNen.mp3 (thư mục gốc hoặc assets/sounds/), sau đó tới custom_bgm.mp3/.ogg."""
        candidates = (
            os.path.join(BASE_DIR, "nhacNen.mp3"),
            os.path.join(self.sound_dir, "nhacNen.mp3"),
            os.path.join(BASE_DIR, "assets", "nhacNen.mp3"),
            os.path.join(self.sound_dir, "custom_bgm.mp3"),
            os.path.join(self.sound_dir, "custom_bgm.ogg"),
        )
        for p in candidates:
            if os.path.exists(p) and os.path.getsize(p) > 256:
                return p
        return None

    @classmethod
    def _write_wav(cls, path: str, samples: np.ndarray):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        clipped = np.clip(samples, -1.0, 1.0)
        pcm = (clipped * 32767.0).astype("<i2")
        with wave.open(path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(cls.SAMPLE_RATE)
            wf.writeframes(pcm.tobytes())

    @classmethod
    def _sweep(cls, dur: float, f0: float, f1: float, sr: int) -> np.ndarray:
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
        freqs = f0 * ((f1 / max(1.0, f0)) ** (t / max(1e-6, dur)))
        return 2.0 * np.pi * np.cumsum(freqs) / sr

    @staticmethod
    def _fm_note(t: np.ndarray, freq: float, mod_ratio: float = 2.0, mod_idx: float = 2.8, decay: float = 7.0) -> np.ndarray:
        """Tổng hợp 2-operator FM kiểu chip YM2612 (Sega Genesis / 16-bit Arcade)."""
        mod_env = mod_idx * np.exp(-t * (decay * 1.35))
        mod = np.sin(2.0 * np.pi * freq * mod_ratio * t) * mod_env
        car = np.sin(2.0 * np.pi * freq * t + mod)
        return car * np.minimum(1.0, t / 0.004) * np.exp(-t * decay)

    @staticmethod
    def _bitcrush_noise(rng, n: int, hold: int = 4) -> np.ndarray:
        """Tạo nhiễu 16-bit LFSR giòn tan cho tiếng nổ pixel & trống snare retro."""
        raw = rng.choice([-1.0, 1.0], size=max(1, n // hold + 1))
        return np.repeat(raw, hold)[:n]

    @staticmethod
    def _karplus_strong(freq: float, dur: float, sr: int, rng, decay: float = 0.992, bright: float = 0.58) -> np.ndarray:
        """Tổng hợp tiếng đàn Shamisen Nhật Bản sắc gọn bằng thuật toán Karplus-Strong Plucked String."""
        n = max(16, int(sr * dur))
        period = max(2, int(round(sr / max(40.0, freq))))
        # Xung gảy miếng gảy Bachi giòn sắc đầu nốt
        buf = rng.uniform(-1.0, 1.0, period).astype(np.float64)
        buf -= np.mean(buf)
        out = np.zeros(n, dtype=np.float64)
        pos = 0
        b1 = bright
        b2 = 1.0 - bright
        for i in range(n):
            nxt = (pos + 1) % period
            val = buf[pos]
            out[i] = val
            buf[pos] = decay * (b1 * val + b2 * buf[nxt])
            pos = nxt
        # Thêm cú đập nhẹ vào mặt da đàn Shamisen ở 8ms đầu cho độ gắt chân thực
        t = np.linspace(0.0, dur, n, endpoint=False)
        bachi = np.sin(2.0 * np.pi * min(1800.0, freq * 2.5) * t) * np.exp(-t * 140.0) * 0.25
        fade_out = np.minimum(1.0, (dur - t) / 0.015)
        return (out + bachi) * fade_out

    @classmethod
    def _taiko_hit(cls, dur: float, sr: int, rng, f_hi: float = 90.0, f_lo: float = 55.0) -> np.ndarray:
        """Trống cái Taiko trầm uy lực (Sub-bass 90Hz -> 55Hz có độ ngân) + tiếng đập mặt da."""
        n = max(16, int(sr * dur))
        t = np.linspace(0.0, dur, n, endpoint=False)
        ph = cls._sweep(dur, f_hi, f_lo, sr)
        body = np.sin(ph) * np.exp(-t * 6.2) * 0.82
        overtone = np.sin(ph * 1.58) * np.exp(-t * 15.0) * 0.24
        slap = rng.normal(0.0, 0.35, n) * np.exp(-t * 58.0)
        return (body + overtone + slap) * np.minimum(1.0, t / 0.0025)

    @staticmethod
    def _hyoshigi_clack(dur: float, sr: int, rng) -> np.ndarray:
        """Tiếng gõ phách gỗ Hyoshigi Nhật Bản sắc gọn ở phách nghịch."""
        n = max(16, int(sr * dur))
        t = np.linspace(0.0, dur, n, endpoint=False)
        wood = (np.sin(2.0 * np.pi * 2260.0 * t) * 0.45
                + np.sin(2.0 * np.pi * 3490.0 * t) * 0.38
                + np.sin(2.0 * np.pi * 4980.0 * t) * 0.22)
        click = rng.normal(0.0, 0.30, n) * np.exp(-t * 120.0)
        return (wood * np.exp(-t * 46.0) + click) * np.minimum(1.0, t / 0.001)

    def _synthesize_4layer_track(self, bpm: float, is_boss: bool, rng) -> np.ndarray:
        """
        Tổng hợp nhạc nền 4 lớp Japanese Dark Synth & Taiko trên thang âm ngũ cung Hirajoshi / In-sen:
        - Lớp 1: Trống Taiko trầm (55-90Hz) + Phách gỗ Hyoshigi ở phách nghịch (+ dồn trống Boss).
        - Lớp 2: Driving FM Synth Bassline chạy nốt móc đơn liên tục (145 BPM / 165 BPM).
        - Lớp 3: Shamisen Riff gảy sắc bén bằng thuật toán Karplus-Strong.
        - Lớp 4: Dark Synth Pad & Hợp âm thứ căng thẳng.
        """
        sr = self.SAMPLE_RATE
        step = 60.0 / bpm / 4.0  # 16th-note
        total_steps = 128        # 8 ô nhịp 4/4 liền mạch
        dur = total_steps * step
        n = int(sr * dur)
        out = np.zeros(n, dtype=np.float64)

        # Thang âm ngũ cung Nhật Bản In-sen / Hirajoshi (E, F, A, B, C, D)
        N = {
            "E1": 41.20, "F1": 43.65, "A1": 55.00, "Bb1": 58.27, "B1": 61.74, "C2": 65.41, "D2": 73.42,
            "E2": 82.41, "F2": 87.31, "A2": 110.00, "Bb2": 116.54, "B2": 123.47, "C3": 130.81, "D3": 146.83,
            "E3": 164.81, "F3": 174.61, "A3": 220.00, "Bb3": 233.08, "B3": 246.94, "C4": 261.63, "D4": 293.66,
            "E4": 329.63, "F4": 349.23, "A4": 440.00, "Bb4": 466.16, "B4": 493.88, "C5": 523.25, "D5": 587.33,
            "E5": 659.25, "F5": 698.46, "A5": 880.00,
        }

        # LỚP 4 (Nền hòa âm Dark Synth Pad / Hợp âm thứ căng thẳng)
        chords = (
            [("E3", "B3", "F4"), ("F3", "C4", "Bb4"), ("A3", "E4", "F4"), ("B3", "F4", "E5")] * 2
            if is_boss else
            [("E3", "B3", "E4"), ("F3", "C4", "E4"), ("A3", "E4", "B4"), ("B3", "F4", "D5")] * 2
        )
        bar_len = 16 * step
        for b_i, ch in enumerate(chords):
            i0 = int(b_i * bar_len * sr)
            m = min(n - i0, int(bar_len * sr))
            if m <= 0:
                continue
            lt = np.linspace(0.0, m / sr, m, endpoint=False)
            pad = np.zeros(m, dtype=np.float64)
            for note in ch:
                f = N[note]
                pad += (np.sin(2.0 * np.pi * f * lt) * 0.55 + np.sin(2.0 * np.pi * f * 1.004 * lt) * 0.45)
            trem = (0.78 + 0.22 * np.sin(2.0 * np.pi * (8.0 if is_boss else 4.0) * lt))
            env = np.minimum(1.0, lt / 0.04) * np.minimum(1.0, (m / sr - lt) / 0.04)
            out[i0 : i0 + m] += pad * trem * env * (0.13 if is_boss else 0.10)

        # LỚP 2 (Driving FM Synth Bassline chạy nốt móc đơn liên tục 145/165 BPM)
        bass_bars = (
            [
                ["E2", "E2", "F2", "E2", "Bb2", "E2", "F2", "B2"],
                ["E2", "E3", "F2", "E2", "C3", "B2", "A2", "F2"],
                ["A2", "A2", "Bb2", "A2", "C3", "B2", "F2", "E2"],
                ["B2", "F2", "B2", "C3", "B2", "A2", "F2", "E2"],
            ] * 2
            if is_boss else
            [
                ["E2", "E2", "E3", "E2", "F2", "E2", "D2", "E2"],
                ["E2", "E2", "A2", "E2", "B2", "A2", "F2", "E2"],
                ["A2", "A2", "A3", "A2", "B2", "A2", "F2", "E2"],
                ["F2", "F2", "B2", "B2", "D3", "B2", "A2", "F2"],
            ] * 2
        )
        eighth = step * 2.0
        for b_i, bar in enumerate(bass_bars):
            for e_i, note in enumerate(bar):
                i0 = int((b_i * 8 + e_i) * eighth * sr)
                ndur = eighth * 0.94
                m = min(n - i0, int(ndur * sr))
                if m <= 0:
                    continue
                lt = np.linspace(0.0, m / sr, m, endpoint=False)
                out[i0 : i0 + m] += self._fm_note(lt, N[note], mod_ratio=1.0, mod_idx=4.8 if is_boss else 4.2, decay=11.0) * 0.44

        # LỚP 3 (Shamisen Riff gảy nhanh, sắc bằng Karplus-Strong)
        if is_boss:
            shamisen_seq = [
                (0,"E5",2),(2,"F5",2),(4,"E5",2),(6,"B4",2),(8,"C5",2),(10,"B4",2),(12,"F4",2),(14,"E4",2),
                (16,"E5",1),(17,"E5",1),(18,"F5",2),(20,"E5",2),(22,"Bb4",2),(24,"B4",2),(26,"C5",2),(28,"F5",2),(30,"E5",2),
                (32,"A5",2),(34,"F5",2),(36,"E5",2),(38,"C5",2),(40,"B4",2),(42,"Bb4",2),(44,"A4",2),(46,"F4",2),
                (48,"B4",1),(49,"C5",1),(50,"D5",2),(52,"F5",2),(54,"E5",2),(56,"B4",2),(58,"F5",2),(60,"E5",4),
                (64,"E5",1),(65,"F5",1),(66,"E5",1),(67,"F5",1),(68,"A5",2),(70,"F5",2),(72,"E5",2),(74,"B4",2),(76,"F5",2),(78,"E5",2),
                (80,"C5",2),(82,"B4",2),(84,"A4",2),(86,"F4",2),(88,"E4",2),(90,"F4",2),(92,"B4",2),(94,"E5",2),
                (96,"F5",2),(98,"E5",2),(100,"D5",2),(102,"B4",2),(104,"C5",2),(106,"B4",2),(108,"A4",2),(110,"F4",2),
                (112,"B4",1),(113,"B4",1),(114,"E5",2),(116,"F5",2),(118,"A5",2),(120,"F5",2),(122,"E5",2),(124,"B4",4),
            ]
        else:
            shamisen_seq = [
                (0,"E5",3),(3,"B4",1),(4,"D5",2),(6,"B4",2),(8,"A4",2),(10,"F4",2),(12,"E4",2),(14,"B4",2),
                (16,"E5",2),(18,"F5",2),(20,"E5",2),(22,"D5",2),(24,"B4",2),(26,"A4",2),(28,"F4",2),(30,"A4",2),
                (32,"A4",2),(34,"B4",2),(36,"E5",3),(39,"D5",1),(40,"B4",2),(42,"A4",2),(44,"F4",2),(46,"E4",2),
                (48,"F4",2),(50,"A4",2),(52,"B4",2),(54,"D5",2),(56,"E5",4),(60,"B4",4),
                (64,"E5",2),(66,"D5",2),(68,"B4",2),(70,"A4",2),(72,"B4",2),(74,"D5",2),(76,"E5",2),(78,"F5",2),
                (80,"E5",2),(82,"B4",2),(84,"A4",2),(86,"F4",2),(88,"E4",4),(92,"B4",2),(94,"D5",2),
                (96,"E5",2),(98,"F5",2),(100,"E5",2),(102,"B4",2),(104,"A4",2),(106,"B4",2),(108,"D5",2),(110,"B4",2),
                (112,"F4",2),(114,"A4",2),(116,"B4",2),(118,"D5",2),(120,"E5",6),(126,"B4",2),
            ]
        for st_i, note, slen in shamisen_seq:
            i0 = int(st_i * step * sr)
            ndur = max(0.11, slen * step * 1.08)
            m = min(n - i0, int(ndur * sr))
            if m <= 0:
                continue
            ks = self._karplus_strong(N[note], m / sr, sr, rng, decay=0.994, bright=0.60)
            out[i0 : i0 + m] += ks * (0.58 if is_boss else 0.54)

        # LỚP 1 (Trống Taiko trầm 55-90Hz + Phách gỗ Hyoshigi sắc gọn ở phách nghịch)
        taiko_heavy = self._taiko_hit(0.32, sr, rng, f_hi=90.0, f_lo=55.0)
        taiko_mid = self._taiko_hit(0.20, sr, rng, f_hi=96.0, f_lo=62.0)
        hyoshigi = self._hyoshigi_clack(0.085, sr, rng)
        for s_idx in range(total_steps):
            i0 = int(s_idx * step * sr)
            pos = s_idx % 16
            bar_n = s_idx // 16
            # Trống cái Taiko dồn dập (Boss dồn thêm 16th-note cuối mỗi 2 ô nhịp!)
            if pos in (0, 6, 8, 10) or (is_boss and pos in (3, 14)):
                hit = taiko_heavy if pos in (0, 8) else taiko_mid
                m = min(n - i0, len(hit))
                out[i0 : i0 + m] += hit[:m] * (0.64 if pos in (0, 8) else 0.46)
            if is_boss and (bar_n % 2 == 1) and pos >= 12:
                # Dồn trống Taiko liên hồi kịch tính cuối ô nhịp Boss
                m = min(n - i0, len(taiko_mid))
                out[i0 : i0 + m] += taiko_mid[:m] * 0.44
            # Phách gỗ Hyoshigi sắc gọn ở phách nghịch
            if pos in (4, 12) or (pos == 14 and bar_n % 2 == 0):
                m = min(n - i0, len(hyoshigi))
                out[i0 : i0 + m] += hyoshigi[:m] * 0.48
            # Snare/rim phụ giữ nhịp tốc độ cao
            if pos in (4, 12):
                m = min(n - i0, int(0.095 * sr))
                lt = np.linspace(0.0, m / sr, m, endpoint=False)
                sn = self._bitcrush_noise(rng, m, 3) * 0.28 * np.exp(-lt * 26.0)
                out[i0 : i0 + m] += sn

        fade_n = int(0.025 * sr)
        out[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
        out[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
        return np.tanh(out * 0.94) * 0.88

    def _ensure_all_wavs(self):
        os.makedirs(self.sound_dir, exist_ok=True)
        sr = self.SAMPLE_RATE
        rng = np.random.default_rng(1337)
        ver_path = os.path.join(self.sound_dir, ".audio_ver")
        force_upgrade = True
        if os.path.exists(ver_path):
            try:
                with open(ver_path, "r", encoding="utf-8") as vf:
                    force_upgrade = (vf.read().strip() != self.AUDIO_DSP_VERSION)
            except Exception:
                force_upgrade = True

        upgraded_files = {"bgm_ragebound.wav", "bgm_boss.wav", "slash.wav", "guard.wav", "deflect.wav", "explosion.wav"}

        def need(fname: str):
            p = os.path.join(self.sound_dir, fname)
            if force_upgrade and fname in upgraded_files:
                return p
            return None if (os.path.exists(p) and os.path.getsize(p) > 44) else p

        # 1A. bgm_ragebound.wav — 145 BPM 4-Layer Japanese Dark Synth, Taiko & Karplus-Strong Shamisen
        if (p := need("bgm_ragebound.wav")):
            self._write_wav(p, self._synthesize_4layer_track(bpm=145.0, is_boss=False, rng=rng))

        # 1B. bgm_boss.wav — 165 BPM Boss Theme riêng biệt (hợp âm thứ căng thẳng & Taiko dồn liên hồi)
        if (p := need("bgm_boss.wav")):
            self._write_wav(p, self._synthesize_4layer_track(bpm=165.0, is_boss=True, rng=rng))

        # 2. SFX Retro-Modern 16-bit (bổ sung mới cho cơ chế Ragebound)
        if (p := need("boost.wav")):  # Guillotine Boost ping + bật cao
            dur = 0.24
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            ph = self._sweep(dur, 480.0, 1980.0, sr)
            sig = np.sign(np.sin(ph)) * 0.35 + self._fm_note(t, 1180.0, 2.0, 3.5, 11.0) * 0.65
            self._write_wav(p, np.tanh(sig * np.exp(-t * 9.0) * 1.6) * 0.90)

        if (p := need("hypercharge.wav")):  # Hấp thụ năng lượng Hypercharge!
            dur = 0.42
            n = int(sr * dur)
            out = np.zeros(n)
            for idx_n, freq in enumerate((523.25, 659.25, 783.99, 1046.50)):
                i0 = int(idx_n * 0.065 * sr)
                m = min(n - i0, int(0.18 * sr))
                lt = np.linspace(0.0, m / sr, m, endpoint=False)
                out[i0 : i0 + m] += self._fm_note(lt, freq, 2.0, 2.6, 8.5) * 0.72
            self._write_wav(p, np.tanh(out * 1.3) * 0.92)

        if (p := need("hyperslash.wav")):  # Hyper Slash xuyên giáp khổng lồ
            dur = 0.48
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            ph = self._sweep(dur, 2600.0, 120.0, sr)
            nz = self._bitcrush_noise(rng, n, 3) * 0.65
            sub = np.sin(self._sweep(dur, 140.0, 38.0, sr)) * 0.75
            self._write_wav(p, np.tanh((np.sin(ph) * 0.5 + nz + sub) * np.exp(-t * 5.2) * 1.8) * 0.95)

        if (p := need("slash.wav")):  # Chém Katana uy lực: kim loại rít cao tần + gió rít sắc lẹm!
            dur = 0.22
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            metal_zing = (self._fm_note(t, 4400.0, 1.41, 3.6, 22.0) * 0.46
                          + np.sin(self._sweep(dur, 6200.0, 1550.0, sr)) * np.exp(-t * 16.0) * 0.36)
            raw_w = rng.normal(0.0, 0.75, n)
            wind_whoosh = np.convolve(raw_w, np.ones(5) / 5.0, mode="same") * np.sin(np.pi * (t / dur) ** 0.75) * np.exp(-t * 9.5)
            snap = np.sin(self._sweep(dur, 980.0, 180.0, sr)) * np.exp(-t * 30.0) * 0.45
            self._write_wav(p, np.tanh((metal_zing + wind_whoosh * 0.72 + snap) * 1.55) * 0.94)

        if (p := need("explosion.wav")):  # Tiếng nổ chưởng Sub-drop trầm sâu rung uy lực!
            dur = 0.62
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            sub_drop = np.sin(self._sweep(dur, 120.0, 24.0, sr)) * np.exp(-t * 3.8) * 0.98
            punch = np.sin(self._sweep(dur, 260.0, 48.0, sr)) * np.exp(-t * 18.0) * 0.60
            crackle = self._bitcrush_noise(rng, n, 5) * np.exp(-t * 6.8) * 0.72
            self._write_wav(p, np.tanh((sub_drop + punch + crackle) * 1.65) * 0.96)

        if (p := need("guard.wav")):  # Đỡ đòn Parry: leng keng kim loại vang ngân 0.6s!
            dur = 0.60
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            clang = (np.sin(2.0 * np.pi * 1140.0 * t) * np.exp(-t * 4.6) * 0.42
                     + np.sin(2.0 * np.pi * 1910.0 * t) * np.exp(-t * 5.2) * 0.36
                     + np.sin(2.0 * np.pi * 2840.0 * t) * np.exp(-t * 6.5) * 0.28
                     + self._fm_note(t, 3960.0, 1.41, 3.2, 8.5) * 0.34)
            impact = self._bitcrush_noise(rng, n, 2) * np.exp(-t * 90.0) * 0.55
            self._write_wav(p, np.tanh((clang + impact) * 1.45) * 0.93)

        if (p := need("deflect.wav")):  # Perfect Parry / Deflect: leng keng thép vang ngân 0.62s sắc bén!
            dur = 0.62
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            clang = (np.sin(2.0 * np.pi * 1380.0 * t) * np.exp(-t * 4.2) * 0.44
                     + np.sin(2.0 * np.pi * 2280.0 * t) * np.exp(-t * 4.8) * 0.38
                     + np.sin(2.0 * np.pi * 3420.0 * t) * np.exp(-t * 6.0) * 0.30
                     + self._fm_note(t, 4850.0, 1.41, 3.8, 7.5) * 0.36)
            spark = self._bitcrush_noise(rng, n, 2) * np.exp(-t * 85.0) * 0.58
            self._write_wav(p, np.tanh((clang + spark) * 1.55) * 0.95)

        if (p := need("walljump.wav")):  # Bật tường sắc gọn
            dur = 0.12
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            ph = self._sweep(dur, 320.0, 880.0, sr)
            self._write_wav(p, (np.sign(np.sin(ph)) * 0.35 + np.sin(ph) * 0.45) * np.exp(-t * 18.0))

        if (p := need("kumori.wav")):  # Triệu hồi nữ nhẫn giả Kumori Tộc Nhện
            dur = 0.65
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            ph1 = self._sweep(dur, 330.0, 1320.0, sr)
            ph2 = self._sweep(dur, 165.0, 660.0, sr)
            sig = (np.sin(ph1) * 0.45 + np.sin(ph2) * 0.45 + self._bitcrush_noise(rng, n, 4) * 0.25) * np.sin(np.pi * t / dur)
            self._write_wav(p, np.tanh(sig * 1.7) * 0.92)

        if (p := need("boss_slam.wav")):  # Cú đấm Ma Vương rung chuyển mặt đất
            dur = 0.78
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            sub = np.sin(self._sweep(dur, 125.0, 26.0, sr)) * 0.95
            cr = self._bitcrush_noise(rng, n, 8) * 0.78
            self._write_wav(p, np.tanh((sub + cr) * np.exp(-t * 3.4) * 1.8) * 0.95)

        # 3. Nhạc nền Tĩnh Lặng Thích Ứng (bgm_calm.wav): Sáo trúc Shakuhachi + Tiếng mưa đêm rì rào
        if (p := need("bgm_calm.wav")):
            dur = 12.8
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            # Tiếng mưa nhẹ (nhiễu lọc trung bình trượt mượt)
            raw_rain = rng.normal(0.0, 0.14, n)
            kernel = np.ones(14) / 14.0
            rain = np.convolve(raw_rain, kernel, mode="same") * (0.85 + 0.15 * np.sin(2.0 * np.pi * 0.25 * t))
            # Nền đệm dây trầm tĩnh lặng (E2 + B2)
            drone = (np.sin(2.0 * np.pi * 82.41 * t) * 0.14 + np.sin(2.0 * np.pi * 123.47 * t) * 0.10) * (0.7 + 0.3 * np.sin(2.0 * np.pi * 0.15 * t))
            out = rain + drone
            # Giai điệu sáo trúc Shakuhachi ngũ cung Nhật Bản (Hirajoshi: E4, F4, A4, B4, C5, E5)
            flute_notes = [
                (0.4, 329.63, 1.8), (2.4, 349.23, 1.1), (3.7, 440.00, 2.0),
                (6.0, 493.88, 1.5), (7.8, 523.25, 1.2), (9.2, 440.00, 1.5), (10.9, 329.63, 1.6),
            ]
            for st_s, freq, ndur in flute_notes:
                i0 = int(st_s * sr)
                m = min(n - i0, int(ndur * sr))
                if m <= 0:
                    continue
                lt = np.linspace(0.0, m / sr, m, endpoint=False)
                vib = 1.0 + 0.011 * np.sin(2.0 * np.pi * 4.8 * lt)
                ph = 2.0 * np.pi * np.cumsum(freq * vib) / sr
                tone = np.sin(ph) * 0.55 + np.sin(2.0 * ph) * 0.16 + np.sin(3.0 * ph) * 0.06
                breath = rng.normal(0.0, 0.045, m) * np.exp(-lt * 1.4)
                env = np.minimum(1.0, lt / 0.16) * np.minimum(1.0, (ndur - lt) / 0.24)
                out[i0 : i0 + m] += (tone + breath) * env * 0.48
            fade_n = int(0.05 * sr)
            out[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
            out[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)
            self._write_wav(p, np.tanh(out * 0.95) * 0.82)

        if (p := need("force_push.wav")):  # Sóng xung kích đẩy lực Trục Z
            dur = 0.45
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            sub = np.sin(self._sweep(dur, 190.0, 32.0, sr)) * 0.85
            whoosh = self._bitcrush_noise(rng, n, 4) * np.sin(np.pi * t / dur) * 0.65
            self._write_wav(p, np.tanh((sub + whoosh) * np.exp(-t * 4.8) * 1.7) * 0.94)

        if (p := need("weapon_swap.wav")):  # Tiếng rút & đổi vũ khí kim loại sắc gọn
            dur = 0.20
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            sig = self._fm_note(t, 1680.0, 1.41, 3.8, 16.0) + self._fm_note(t, 2480.0, 1.5, 2.2, 22.0) * 0.5
            self._write_wav(p, np.tanh(sig * 1.6) * 0.90)

        if (p := need("shrine_heal.wav")):  # Tiếng chuông đền Torii hồi phục thanh tịnh
            dur = 0.85
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            bell = (self._fm_note(t, 523.25, 2.0, 1.2, 3.2) * 0.55
                    + self._fm_note(t, 783.99, 2.0, 1.0, 3.8) * 0.42
                    + self._fm_note(t, 1046.50, 1.5, 0.8, 4.5) * 0.30)
            self._write_wav(p, np.tanh(bell * 1.35) * 0.88)

        if (p := need("heavy_flame.wav")):  # Trọng Trảm Bùng Lửa Đỏ Cam (180% DMG)
            dur = 0.44
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            sw = np.sin(self._sweep(dur, 1850.0, 95.0, sr)) * 0.60
            fire = self._bitcrush_noise(rng, n, 5) * 0.72
            sub = np.sin(self._sweep(dur, 150.0, 36.0, sr)) * 0.78
            self._write_wav(p, np.tanh((sw + fire + sub) * np.exp(-t * 5.0) * 1.85) * 0.96)

        if (p := need("thunder_strike.wav")):  # Cột Sét Trọng Kiếm Lôi Thần
            dur = 0.52
            n = int(sr * dur)
            t = np.linspace(0.0, dur, n, endpoint=False)
            crack = self._bitcrush_noise(rng, n, 2) * np.exp(-t * 9.5) * 0.90
            rumble = np.sin(self._sweep(dur, 140.0, 30.0, sr)) * np.exp(-t * 3.8) * 0.85
            zap = np.sign(np.sin(self._sweep(dur, 2400.0, 260.0, sr))) * np.exp(-t * 14.0) * 0.40
            self._write_wav(p, np.tanh((crack + rumble + zap) * 1.7) * 0.95)

        # Giữ đầy đủ fallback cho các SFX nền tảng còn lại nếu thư mục sounds bị xóa
        basic_defs = {
            "shuriken.wav": (0.11, 3600.0, 1550.0, 18.0),
            "dodge.wav": (0.18, 420.0, 120.0, 10.0),
            "ultimate.wav": (0.72, 160.0, 44.0, 3.0),
            "hit.wav": (0.14, 240.0, 48.0, 18.0),
            "jump.wav": (0.13, 280.0, 740.0, 10.0),
            "step.wav": (0.06, 150.0, 55.0, 35.0),
            "victory.wav": (1.20, 440.0, 880.0, 2.2),
            "gameover.wav": (1.10, 440.0, 180.0, 2.4),
            "cutin_flash.wav": (0.42, 880.0, 2400.0, 6.0),
            "finisher_riser.wav": (0.80, 48.0, 220.0, 1.0),
            "finisher_whoosh.wav": (0.22, 3600.0, 620.0, 9.0),
            "finisher_sheathe.wav": (0.20, 2800.0, 4600.0, 18.0),
            "finisher_boom.wav": (1.10, 120.0, 28.0, 2.5),
        }
        for fname, (d, f0, f1, dec) in basic_defs.items():
            if (p := need(fname)):
                n = int(sr * d)
                t = np.linspace(0.0, d, n, endpoint=False)
                ph = self._sweep(d, f0, f1, sr)
                nz = self._bitcrush_noise(rng, n, 4) * 0.35
                self._write_wav(p, np.tanh((np.sin(ph) * 0.65 + nz) * np.exp(-t * dec) * 1.5) * 0.90)

        try:
            with open(ver_path, "w", encoding="utf-8") as vf:
                vf.write(self.AUDIO_DSP_VERSION)
        except Exception:
            pass

    def _apply_adaptive_volumes(self):
        if not self.mixer_ready or not self.bgm_active:
            return
        if self.using_custom_bgm:
            try:
                pygame.mixer.music.set_volume(0.0 if self.muted else BGM_VOLUME)
            except Exception:
                pass
            return
        if self.muted:
            for ch in (self.ch_calm, self.ch_battle, self.ch_boss):
                if ch:
                    ch.set_volume(0.0)
            return
        b = max(0.0, min(1.0, self.combat_blend))
        bs = max(0.0, min(1.0, self.boss_blend))
        if self.ch_calm:
            self.ch_calm.set_volume(BGM_VOLUME * (1.0 - max(b, bs) * 0.90))
        if self.ch_battle:
            self.ch_battle.set_volume(BGM_VOLUME * b * (1.0 - bs) if (b * (1.0 - bs)) > 0.02 else 0.0)
        if self.ch_boss:
            self.ch_boss.set_volume(BGM_VOLUME * bs if bs > 0.02 else 0.0)

    def start_bgm(self):
        if not self.mixer_ready:
            return
        try:
            # Ưu tiên phát nhạc ngoài custom_bgm.mp3 / custom_bgm.ogg nếu người dùng đã đặt vào assets/sounds/
            self.custom_bgm_path = self._find_custom_bgm()
            if self.custom_bgm_path:
                for ch in (self.ch_calm, self.ch_battle, self.ch_boss):
                    if ch:
                        ch.stop()
                pygame.mixer.music.load(self.custom_bgm_path)
                pygame.mixer.music.set_volume(0.0 if self.muted else BGM_VOLUME)
                pygame.mixer.music.play(-1)
                self.using_custom_bgm = True
                self.bgm_active = True
                return

            self.using_custom_bgm = False
            pygame.mixer.music.stop()
            if self.ch_calm and self.bgm_calm_snd and not self.ch_calm.get_busy():
                self.ch_calm.play(self.bgm_calm_snd, loops=-1)
            if self.ch_battle and self.bgm_battle_snd and not self.ch_battle.get_busy():
                self.ch_battle.play(self.bgm_battle_snd, loops=-1)
            if self.ch_boss and self.bgm_boss_snd and not self.ch_boss.get_busy():
                self.ch_boss.play(self.bgm_boss_snd, loops=-1)
            self.bgm_active = True
            self._apply_adaptive_volumes()
        except Exception:
            pass

    def update_adaptive_bgm(self, dt: float, in_combat: bool, is_boss: bool = False):
        """Chuyển đổi mượt mà giữa 3 lớp nhạc nền: Sáo trúc tĩnh lặng <-> Taiko 145 BPM <-> Boss Theme 165 BPM."""
        if not self.mixer_ready or not self.bgm_active or self.using_custom_bgm:
            return
        tgt_c = 1.0 if (in_combat or is_boss) else 0.0
        tgt_b = 1.0 if is_boss else 0.0
        self.combat_blend += (tgt_c - self.combat_blend) * min(1.0, (2.8 if tgt_c > self.combat_blend else 0.85) * dt)
        self.boss_blend += (tgt_b - self.boss_blend) * min(1.0, (3.2 if tgt_b > self.boss_blend else 1.1) * dt)
        self._apply_adaptive_volumes()

    def start_intro_bgm(self) -> bool:
        if not self.mixer_ready:
            return False
        for fname in ("intro_bgm.wav", "intro.mp3"):
            p = os.path.join(self.sound_dir, fname)
            if os.path.exists(p):
                try:
                    pygame.mixer.music.load(p)
                    pygame.mixer.music.set_volume(0.0 if self.muted else 0.72)
                    pygame.mixer.music.play(0)
                    return True
                except Exception:
                    pass
        return False

    def fadeout_music(self, ms: int = 350):
        if not self.mixer_ready:
            return
        try:
            pygame.mixer.music.fadeout(max(50, int(ms)))
        except Exception:
            pass

    def play(self, name: str, volume_scale: float = 1.0):
        if not self.mixer_ready or self.muted:
            return
        snd = self.sounds.get(name)
        if snd is None:
            return
        try:
            snd.set_volume(max(0.0, min(1.0, self.SFX_VOLUMES.get(name, 0.7) * volume_scale)))
            snd.play()
        except Exception:
            pass

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        if not self.mixer_ready:
            return self.muted
        try:
            pygame.mixer.music.set_volume(0.0 if self.muted else BGM_VOLUME)
            self._apply_adaptive_volumes()
            for name, snd in self.sounds.items():
                snd.set_volume(0.0 if self.muted else self.SFX_VOLUMES.get(name, 0.7))
        except Exception:
            pass
        return self.muted


# ==============================================================================
# 4. PIXEL-SPACE MULTI-LAYER ADDITIVE GLOW ENGINE (BLEND_ADD 640x360)
# ==============================================================================
class _PixelGlow:
    """Vẽ ánh sáng đa lớp BLEND_ADD (lõi trắng -> lớp giữa rực rỡ -> quầng rộng) ở độ phân giải gốc."""

    _circle_cache = {}
    _scratch = {}

    @classmethod
    def _get_scratch(cls, size: tuple) -> pygame.Surface:
        s = cls._scratch.get(size)
        if s is None:
            s = pygame.Surface(size)
            s.fill((0, 0, 0))
            cls._scratch[size] = s
        return s

    @staticmethod
    def _sc(col: tuple, f: float) -> tuple:
        f = max(0.0, f)
        return (min(255, int(col[0] * f)), min(255, int(col[1] * f)), min(255, int(col[2] * f)))

    @classmethod
    def circle(cls, surface: pygame.Surface, cx: float, cy: float, radius: float, color: tuple, intensity: float = 1.0):
        inten = max(0.0, min(1.3, float(intensity)))
        if inten <= 0.04 or radius <= 1.0:
            return
        ix, iy = int(cx), int(cy)
        r_q = max(3, min(160, int(round(radius / 2.0) * 2)))
        sw, sh = surface.get_size()
        if ix + r_q < 0 or ix - r_q > sw or iy + r_q < 0 or iy - r_q > sh:
            return
        i_q = int(round(inten * 10.0))
        c_q = (int(color[0]) & 0xF8, int(color[1]) & 0xF8, int(color[2]) & 0xF8)
        key = (r_q, c_q, i_q)
        stamp = cls._circle_cache.get(key)
        if stamp is None:
            if len(cls._circle_cache) > 450:
                cls._circle_cache.clear()
            dim = r_q * 2 + 2
            stamp = pygame.Surface((dim, dim))
            stamp.fill((0, 0, 0))
            ctr = (r_q + 1, r_q + 1)
            sc = i_q / 10.0
            pygame.draw.circle(stamp, cls._sc(c_q, 0.22 * sc), ctr, r_q)
            pygame.draw.circle(stamp, cls._sc(c_q, 0.55 * sc), ctr, max(2, int(r_q * 0.62)))
            pygame.draw.circle(stamp, cls._sc(c_q, 0.90 * sc), ctr, max(1, int(r_q * 0.36)))
            pygame.draw.circle(stamp, cls._sc((255, 255, 255), min(1.0, sc)), ctr, max(1, int(r_q * 0.18)))
            cls._circle_cache[key] = stamp
        surface.blit(stamp, (ix - r_q - 1, iy - r_q - 1), special_flags=pygame.BLEND_ADD)

    @classmethod
    def line(cls, surface: pygame.Surface, p1: tuple, p2: tuple, color: tuple, width: int = 3, intensity: float = 1.0):
        inten = max(0.0, min(1.3, float(intensity)))
        if inten <= 0.04:
            return
        x1, y1, x2, y2 = int(p1[0]), int(p1[1]), int(p2[0]), int(p2[1])
        w_out = max(3, int(width * 2.6))
        pad = w_out + 4
        sw, sh = surface.get_size()
        bx0, by0 = max(0, min(x1, x2) - pad), max(0, min(y1, y2) - pad)
        bx1, by1 = min(sw, max(x1, x2) + pad), min(sh, max(y1, y2) + pad)
        bw, bh = bx1 - bx0, by1 - by0
        if bw <= 1 or bh <= 1:
            return
        buf = cls._get_scratch((sw, sh))
        sub = pygame.Rect(0, 0, bw, bh)
        buf.fill((0, 0, 0), sub)
        lp1, lp2 = (x1 - bx0, y1 - by0), (x2 - bx0, y2 - by0)
        pygame.draw.line(buf, cls._sc(color, 0.28 * inten), lp1, lp2, w_out)
        pygame.draw.line(buf, cls._sc(color, 0.82 * inten), lp1, lp2, max(2, int(width * 1.4)))
        pygame.draw.line(buf, cls._sc((255, 255, 255), min(1.0, inten)), lp1, lp2, max(1, width // 2))
        surface.blit(buf, (bx0, by0), area=sub, special_flags=pygame.BLEND_ADD)

    @classmethod
    def polyline(cls, surface: pygame.Surface, pts: list, color: tuple, width: int = 3, intensity: float = 1.0):
        inten = max(0.0, min(1.3, float(intensity)))
        if inten <= 0.04 or len(pts) < 2:
            return
        xs = [int(p[0]) for p in pts]
        ys = [int(p[1]) for p in pts]
        w_out = max(3, int(width * 2.5))
        pad = w_out + 4
        sw, sh = surface.get_size()
        bx0, by0 = max(0, min(xs) - pad), max(0, min(ys) - pad)
        bx1, by1 = min(sw, max(xs) + pad), min(sh, max(ys) + pad)
        bw, bh = bx1 - bx0, by1 - by0
        if bw <= 1 or bh <= 1:
            return
        buf = cls._get_scratch((sw, sh))
        sub = pygame.Rect(0, 0, bw, bh)
        buf.fill((0, 0, 0), sub)
        lpts = [(x - bx0, y - by0) for x, y in zip(xs, ys)]
        pygame.draw.lines(buf, cls._sc(color, 0.28 * inten), False, lpts, w_out)
        pygame.draw.lines(buf, cls._sc(color, 0.82 * inten), False, lpts, max(2, int(width * 1.35)))
        pygame.draw.lines(buf, cls._sc((255, 255, 255), min(1.0, inten)), False, lpts, max(1, width // 2))
        surface.blit(buf, (bx0, by0), area=sub, special_flags=pygame.BLEND_ADD)

    @classmethod
    def arc(cls, surface: pygame.Surface, cx: float, cy: float, w: int, h: int, a0: float, a1: float, color: tuple, width: int = 6, intensity: float = 1.0):
        inten = max(0.0, min(1.3, float(intensity)))
        if inten <= 0.04 or w < 6 or h < 6:
            return
        pad = max(8, width * 2)
        sw, sh = surface.get_size()
        bw, bh = min(sw, w + pad * 2), min(sh, h + pad * 2)
        dx, dy = int(cx - bw // 2), int(cy - bh // 2)
        if dx + bw < 0 or dx > sw or dy + bh < 0 or dy > sh:
            return
        buf = cls._get_scratch((sw, sh))
        sub = pygame.Rect(0, 0, bw, bh)
        buf.fill((0, 0, 0), sub)
        r = pygame.Rect(pad, pad, w, h)
        pygame.draw.arc(buf, cls._sc(color, 0.28 * inten), r.inflate(4, 4), a0, a1, max(4, int(width * 2.0)))
        pygame.draw.arc(buf, cls._sc(color, 0.84 * inten), r, a0, a1, max(2, int(width * 1.1)))
        pygame.draw.arc(buf, cls._sc((255, 255, 255), min(1.0, inten)), r.inflate(-4, -4), a0 + 0.06, a1 - 0.06, max(1, width // 2))
        surface.blit(buf, (dx, dy), area=sub, special_flags=pygame.BLEND_ADD)


def _gen_lightning(p1: tuple, p2: tuple, segs: int = 6, jitter: float = 10.0) -> list:
    x1, y1, x2, y2 = float(p1[0]), float(p1[1]), float(p2[0]), float(p2[1])
    dx, dy = x2 - x1, y2 - y1
    dist = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / dist, dx / dist
    pts = [(x1, y1)]
    for i in range(1, segs):
        t = i / float(segs)
        off = random.uniform(-jitter, jitter)
        pts.append((x1 + dx * t + nx * off, y1 + dy * t + ny * off))
    pts.append((x2, y2))
    return pts


# ==============================================================================
# 5. NGÂN HÀNG SPRITE HI-BIT PIXEL ART (640x360) & BỐI CẢNH MA GIỚI RAGEBOUND
# ==============================================================================
class PixelSpriteBank:
    """
    Khởi tạo toàn bộ bộ Sprite Hi-Bit Pixel Art sắc nét một lần duy nhất lúc khởi động:
    - Kenji/Kage: Idle, Sprint 4 frame (chúi người lao tới), Somersault Flip 4 frame (lộn nhào),
      Slash 3 nhịp, Aerial Spin Slash, Wall Cling, Guard, Dash, Hurt.
    - Kumori (Nữ Nhẫn Giả Tộc Nhện - bóng ma tím hỗ trợ).
    - Quái vật Ma Giới: Skeleton Swordsman, Gargoyle/Tengu (2 frame đập cánh), Demon Warlock,
      Armored Iron Oni (giáp sắt + chùy Kanabo), và Giant Demon Lord (Boss khổng lồ 156x184 pixel).
    """

    def __init__(self):
        self.kenji = {}
        self.kumori = self._bake_kumori()
        self.enemies = {}
        self._bake_kenji_set()
        self._bake_enemies()
        self.shuriken_icon = self._bake_shuriken_icon()
        self.spirit_sword_front, self.spirit_sword_back = self._load_custom_sword_sprites()

    @staticmethod
    def _load_custom_sword_sprites():
        """Tải ảnh assets/kiếm.webp, cắt bỏ viền chữ dưới, tách nền trắng tự động & nhuộm ánh sáng linh kiếm 2 lớp 3D."""
        p = os.path.join(BASE_DIR, "assets", "kiếm.webp")
        if not os.path.exists(p):
            return None, None
        try:
            data = np.fromfile(p, dtype=np.uint8)
            img = cv2.imdecode(data, cv2.IMREAD_COLOR)
            if img is None:
                return None, None
            # Cắt bỏ dòng watermark phía dưới ảnh (y < 80% chiều cao)
            img = img[: int(img.shape[0] * 0.80), :]
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # Flood-fill tách nền trắng bên ngoài để giữ nguyên hoa văn/cổ tự trắng phát sáng bên trong thân kiếm!
            h_i, w_i = gray.shape
            bg_mask = np.zeros((h_i + 2, w_i + 2), dtype=np.uint8)
            white_bin = (gray >= 236).astype(np.uint8) * 255
            for seed in ((0, 0), (w_i - 1, 0), (0, h_i - 1), (w_i - 1, h_i - 1)):
                if white_bin[seed[1], seed[0]] == 255:
                    cv2.floodFill(white_bin, bg_mask, seed, 128)
            fg = (white_bin != 128)
            ys, xs = np.where(fg)
            if len(xs) < 20:
                return None, None
            x0, x1 = max(0, int(xs.min()) - 2), min(w_i, int(xs.max()) + 3)
            y0, y1 = max(0, int(ys.min()) - 2), min(h_i, int(ys.max()) + 3)
            crop_g = gray[y0:y1, x0:x1]
            crop_fg = fg[y0:y1, x0:x1]

            def _make_tint(target_w: int, body_rgb: tuple, rune_rgb: tuple, alpha_max: int) -> pygame.Surface:
                ch, cw = crop_g.shape
                target_h = max(8, int(round(ch * (target_w / float(max(1, cw))))))
                # Nhuộm thân kiếm đen thành body_rgb (cyan/vàng) & cổ tự trắng bên trong thành rune_rgb phát sáng!
                t = (crop_g.astype(np.float32) / 255.0)[:, :, None]
                b_arr = np.array(body_rgb, dtype=np.float32)[None, None, :]
                r_arr = np.array(rune_rgb, dtype=np.float32)[None, None, :]
                rgb = np.clip(b_arr * (1.0 - t) + r_arr * t, 0, 255).astype(np.uint8)
                alp = (crop_fg.astype(np.uint8) * alpha_max)[:, :, None]
                rgba = np.concatenate([rgb, alp], axis=2)
                rgba_s = cv2.resize(rgba, (target_w, target_h), interpolation=cv2.INTER_AREA)
                return pygame.image.frombuffer(rgba_s.tobytes(), (target_w, target_h), "RGBA").convert_alpha()

            front_s = _make_tint(48, (30, 215, 235), (255, 240, 150), 255)
            back_s = _make_tint(36, (20, 122, 158), (165, 235, 250), 215)
            return front_s, back_s
        except Exception:
            return None, None

    @staticmethod
    def _px(surf: pygame.Surface, x: int, y: int, w: int, h: int, col: tuple):
        pygame.draw.rect(surf, col, (int(x), int(y), int(w), int(h)))

    @staticmethod
    def _add_pixel_outline(surf: pygame.Surface, col: tuple = (10, 8, 16)) -> pygame.Surface:
        """Tạo viền pixel 1px sắc nét chuẩn Hi-Bit Console (Ninja Gaiden / Katana ZERO) quanh nhân vật."""
        w, h = surf.get_size()
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        try:
            mask = pygame.mask.from_surface(surf, 32)
            ol = mask.to_surface(setcolor=(*col, 255), unsetcolor=(0, 0, 0, 0))
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                out.blit(ol, (ox, oy))
        except Exception:
            pass
        out.blit(surf, (0, 0))
        return out

    @staticmethod
    def _flip_map(d: dict) -> dict:
        out = {}
        for k, s in d.items():
            out[k] = s
            out[f"{k}_L"] = pygame.transform.flip(s, True, False)
        return out

    def _draw_kenji_base(self, s: pygame.Surface, lean: int = 0, leg_phase: int = 0, pose: str = "IDLE"):
        """Vẽ Hi-Bit Pixel Art Kenji/Kage (46x50px): giáp shinobi nhiều lớp, đai đỏ-vàng, mặt nạ, mắt cyan & katana cong."""
        navy_dk = (14, 18, 36)
        navy = (26, 38, 68)
        navy_mid = (42, 62, 102)
        navy_hi = (78, 106, 152)
        steel_dk = (52, 62, 86)
        steel = (96, 112, 142)
        steel_hi = (176, 198, 224)
        red_dk = (146, 18, 36)
        red = (224, 34, 58)
        red_hi = (255, 102, 114)
        skin = (232, 192, 160)
        blade = (232, 250, 255)
        cx = 21 + lean
        ty = 20 if pose != "SPRINT" else 22

        # Vạt áo shinobi rách phấp phới phía sau
        tail_x = cx - 9 - (2 if pose == "SPRINT" else 0)
        pygame.draw.polygon(s, navy_dk, [(cx - 5, ty + 11), (tail_x - 3, ty + 20), (tail_x + 2, ty + 22), (cx - 1, ty + 14)])
        pygame.draw.line(s, red_dk, (cx - 5, ty + 12), (tail_x - 2, ty + 19), 1)

        # Chân & giáp ống quyển (Suneate) + giày Tabi
        if pose == "SPRINT":
            poses = [
                ((cx - 10, 34, 6, 12), (cx + 3, 36, 6, 11)),
                ((cx - 4, 35, 6, 12), (cx - 1, 33, 6, 11)),
                ((cx + 4, 34, 6, 12), (cx - 10, 36, 6, 11)),
                ((cx - 1, 35, 6, 12), (cx - 5, 33, 6, 11)),
            ]
            l1, l2 = poses[leg_phase % 4]
            self._px(s, *l2, navy_dk)
            self._px(s, l2[0], l2[1] + 6, 6, 5, steel_dk)
            self._px(s, l2[0] + 1, l2[1] + 7, 4, 1, steel)
            self._px(s, *l1, navy)
            self._px(s, l1[0] + 1, l1[1] + 1, 2, 5, navy_mid)
            self._px(s, l1[0], l1[1] + 6, 6, 5, steel)
            self._px(s, l1[0] + 1, l1[1] + 6, 4, 2, steel_hi)
            self._px(s, l1[0], l1[1] + 11, 7, 2, navy_dk)
        elif pose == "WALL":
            self._px(s, cx - 5, 32, 6, 13, navy)
            self._px(s, cx + 1, 28, 6, 12, navy_dk)
            self._px(s, cx - 5, 39, 6, 5, steel)
            self._px(s, cx - 4, 39, 4, 1, steel_hi)
        else:
            self._px(s, cx - 7, 34, 6, 13, navy_dk)
            self._px(s, cx + 2, 34, 6, 13, navy)
            self._px(s, cx + 3, 35, 2, 5, navy_mid)
            self._px(s, cx - 7, 40, 6, 6, steel_dk)
            self._px(s, cx + 2, 40, 6, 6, steel)
            self._px(s, cx + 3, 40, 4, 2, steel_hi)
            self._px(s, cx - 8, 46, 7, 2, navy_dk)
            self._px(s, cx + 2, 46, 7, 2, navy_dk)

        # Thân áo giáp Shinobi nhiều lớp + đai Obi đỏ khóa vàng đồng
        self._px(s, cx - 7, ty, 14, 15, navy)
        self._px(s, cx - 6, ty + 1, 11, 6, navy_mid)
        self._px(s, cx - 5, ty + 2, 8, 2, navy_hi)
        # Dây đai chéo ngực
        pygame.draw.line(s, steel_dk, (cx - 6, ty + 1), (cx + 5, ty + 10), 2)
        pygame.draw.line(s, COL_BRASS, (cx - 5, ty + 2), (cx + 4, ty + 9), 1)
        # Đai Obi đỏ + khóa vàng kim
        self._px(s, cx - 7, ty + 10, 14, 4, red_dk)
        self._px(s, cx - 7, ty + 10, 14, 2, red)
        self._px(s, cx - 4, ty + 10, 8, 1, red_hi)
        self._px(s, cx - 1, ty + 10, 3, 3, COL_GOLD)

        # Giáp vai sắt (Sode) phân tầng sáng tối + cánh tay bọc giáp
        self._px(s, cx - 10, ty, 5, 6, steel_dk)
        self._px(s, cx - 9, ty, 4, 3, steel)
        self._px(s, cx - 9, ty, 3, 1, steel_hi)
        self._px(s, cx + 5, ty, 5, 6, steel)
        self._px(s, cx + 6, ty, 4, 2, steel_hi)
        self._px(s, cx + 6, ty + 6, 4, 6, navy_mid)
        self._px(s, cx + 6, ty + 10, 4, 3, red)

        # Đầu trùm khăn ninja sắc nét + băng trán đỏ nạm kim loại + mắt sáng cyan có ánh trắng
        hx, hy = cx - 5 + (2 if pose == "SPRINT" else 0), ty - 12
        self._px(s, hx, hy, 11, 11, navy_dk)
        self._px(s, hx + 1, hy + 1, 9, 4, navy)
        self._px(s, hx + 2, hy + 1, 6, 2, navy_mid)
        # Băng trán đỏ + mảnh giáp trán (Hitai-ate)
        self._px(s, hx - 1, hy + 3, 13, 3, red_dk)
        self._px(s, hx - 1, hy + 3, 13, 2, red)
        self._px(s, hx + 1, hy + 3, 9, 1, red_hi)
        self._px(s, hx + 5, hy + 3, 4, 2, steel_hi)
        # Khuôn mặt & đôi mắt cyan sắc lẹm
        self._px(s, hx + 5, hy + 6, 5, 3, skin)
        self._px(s, hx + 6, hy + 6, 4, 2, COL_CYAN)
        self._px(s, hx + 8, hy + 6, 2, 1, COL_WHITE)
        # Khăn che mặt dưới
        self._px(s, hx + 1, hy + 8, 9, 3, navy_dk)
        self._px(s, hx + 4, hy + 9, 6, 1, navy_mid)

        # Thanh Katana sắc nét có đốc vàng (Tsuba) & vệt lưỡi kiếm
        if pose == "SLASH1":
            self._px(s, cx + 4, ty + 4, 3, 4, COL_GOLD)
            pygame.draw.line(s, COL_CYAN, (cx + 6, ty + 5), (cx + 22, ty + 4), 3)
            pygame.draw.line(s, blade, (cx + 7, ty + 5), (cx + 22, ty + 4), 1)
        elif pose == "SLASH2":
            self._px(s, cx + 4, ty + 9, 3, 3, COL_GOLD)
            pygame.draw.line(s, COL_CYAN, (cx + 5, ty + 10), (cx + 21, ty - 7), 3)
            pygame.draw.line(s, blade, (cx + 6, ty + 9), (cx + 21, ty - 7), 1)
        elif pose == "SLASH3":
            self._px(s, cx - 2, ty - 4, 3, 3, COL_GOLD)
            pygame.draw.line(s, COL_DEMON_RED, (cx - 2, ty - 4), (cx + 22, ty + 11), 4)
            pygame.draw.line(s, COL_GOLD, (cx, ty - 3), (cx + 22, ty + 11), 2)
            pygame.draw.line(s, blade, (cx + 2, ty - 2), (cx + 22, ty + 11), 1)
        elif pose == "GUARD":
            self._px(s, cx + 8, ty + 10, 4, 2, COL_GOLD)
            self._px(s, cx + 9, ty - 8, 3, 25, COL_CYAN)
            self._px(s, cx + 10, ty - 7, 1, 23, blade)
        else:
            # Katana đeo chéo sau lưng có vỏ đen & chuôi vàng
            pygame.draw.line(s, (34, 38, 56), (cx - 12, ty - 6), (cx + 10, ty + 14), 3)
            pygame.draw.line(s, steel_hi, (cx - 11, ty - 5), (cx + 9, ty + 13), 1)
            self._px(s, cx - 13, ty - 7, 4, 4, COL_GOLD)
            self._px(s, cx - 12, ty - 6, 2, 2, COL_WHITE)

    def _bake_kenji_set(self):
        raw = {}
        for name, lean, lp, pose in (
            ("IDLE", 0, 0, "IDLE"),
            ("SPRINT_0", 3, 0, "SPRINT"),
            ("SPRINT_1", 4, 1, "SPRINT"),
            ("SPRINT_2", 3, 2, "SPRINT"),
            ("SPRINT_3", 4, 3, "SPRINT"),
            ("SLASH_1", 4, 0, "SLASH1"),
            ("SLASH_2", 3, 0, "SLASH2"),
            ("SLASH_3", 5, 0, "SLASH3"),
            ("GUARD", -1, 0, "GUARD"),
            ("WALL", -2, 0, "WALL"),
            ("DASH", 5, 2, "SPRINT"),
        ):
            s = pygame.Surface((46, 50), pygame.SRCALPHA)
            self._draw_kenji_base(s, lean=lean, leg_phase=lp, pose=pose)
            raw[name] = self._add_pixel_outline(s, (10, 8, 18))

        hurt = raw["IDLE"].copy()
        hurt.fill((255, 90, 110, 255), special_flags=pygame.BLEND_RGBA_MULT)
        raw["HURT"] = hurt

        # Somersault Flip (4 góc xoay cuộn tròn tốc độ cao trên không)
        ball = pygame.Surface((34, 34), pygame.SRCALPHA)
        pygame.draw.circle(ball, (18, 28, 56), (17, 17), 12)
        pygame.draw.circle(ball, (64, 92, 140), (17, 17), 12, 2)
        pygame.draw.arc(ball, (238, 42, 66), (4, 4, 26, 26), 0.2, 2.6, 4)
        pygame.draw.arc(ball, COL_CYAN, (2, 2, 30, 30), 3.1, 5.5, 2)
        pygame.draw.circle(ball, COL_WHITE, (17, 17), 3)
        for i in range(4):
            raw[f"FLIP_{i}"] = pygame.transform.rotate(ball, -i * 90)

        # Aerial Spin Slash (Vòng kiếm xoay tròn 360° xanh ngọc trên không)
        spin = pygame.Surface((48, 48), pygame.SRCALPHA)
        pygame.draw.circle(spin, (0, 245, 212, 85), (24, 24), 22)
        pygame.draw.circle(spin, COL_CYAN, (24, 24), 21, 3)
        pygame.draw.circle(spin, COL_WHITE, (24, 24), 17, 1)
        spin.blit(ball, (7, 7))
        raw["AIR_SLASH"] = spin

        self.kenji = self._flip_map(raw)

    def _bake_kumori(self) -> dict:
        """Nữ nhẫn giả Kumori (Spider Clan) — bóng ma tím phát sáng sắc nét với dải lụa & song kunai."""
        s = pygame.Surface((38, 46), pygame.SRCALPHA)
        # Thân áo Kunoichi tím-bạc
        pygame.draw.polygon(s, (72, 20, 122, 235), [(14, 16), (24, 16), (27, 36), (11, 36)])
        self._px(s, 14, 17, 10, 7, (158, 72, 235, 240))
        self._px(s, 14, 24, 10, 2, (255, 212, 110, 240))
        # Đầu, tóc cột cao & trâm trăng khuyết
        self._px(s, 14, 6, 10, 10, (54, 16, 94, 245))
        self._px(s, 13, 8, 12, 2, (238, 108, 255, 250))
        self._px(s, 18, 10, 5, 2, (255, 242, 255, 255))
        pygame.draw.arc(s, COL_GOLD, (15, 2, 8, 6), 0.3, 2.8, 2)
        # Dải lụa linh hồn bay phấp phới & song kunai sáng
        pygame.draw.lines(s, (195, 86, 255, 225), False, [(13, 15), (6, 21), (3, 31), (8, 41)], 3)
        pygame.draw.lines(s, (240, 185, 255, 235), False, [(12, 16), (6, 22), (4, 31)], 1)
        pygame.draw.line(s, COL_CYAN, (24, 21), (34, 15), 2)
        pygame.draw.line(s, COL_WHITE, (25, 20), (34, 15), 1)
        s = self._add_pixel_outline(s, (34, 10, 56))
        return {"R": s, "L": pygame.transform.flip(s, True, False)}

    def _bake_shuriken_icon(self) -> pygame.Surface:
        s = pygame.Surface((20, 20), pygame.SRCALPHA)
        pts = [(10, 1), (12, 7), (19, 10), (12, 13), (10, 19), (8, 13), (1, 10), (8, 7)]
        pygame.draw.polygon(s, COL_CYAN, pts)
        pygame.draw.polygon(s, COL_WHITE, pts, 1)
        pygame.draw.circle(s, (16, 22, 36), (10, 10), 2)
        return s

    def _bake_enemies(self):
        # 1. Skeleton Swordsman (Quỷ Xương Võ Sĩ Samurai — 40x46, 2 frame)
        sk_frames = {}
        bone, bone_hi, bone_dk = (218, 212, 198), (246, 242, 230), (138, 130, 118)
        for fi in range(2):
            sk = pygame.Surface((40, 46), pygame.SRCALPHA)
            # Áo choàng đỏ rách bay phía sau
            cape_x = 30 + fi * 2
            pygame.draw.polygon(sk, (98, 18, 36), [(19, 16), (cape_x, 30), (26, 38), (17, 26)])
            pygame.draw.line(sk, (158, 32, 54), (20, 17), (cape_x - 2, 29), 1)
            # Mũ Kabuto vỡ + Sọ xương chi tiết + mắt đỏ rực
            self._px(sk, 13, 5, 13, 4, (54, 48, 66))
            pygame.draw.polygon(sk, COL_BRASS, [(19, 6), (15, 1), (20, 4), (24, 1)])
            self._px(sk, 14, 9, 11, 9, bone)
            self._px(sk, 15, 9, 8, 2, bone_hi)
            self._px(sk, 15, 12, 3, 2, COL_DEMON_RED)
            self._px(sk, 20, 12, 3, 2, COL_DEMON_RED)
            self._px(sk, 16, 16, 7, 2, (36, 24, 30))
            # Lồng ngực xương sườn & giáp vai vỡ
            self._px(sk, 16, 18, 7, 13, bone_dk)
            for ry in (19, 22, 25):
                self._px(sk, 14, ry, 11, 2, bone)
            self._px(sk, 11, 18, 5, 5, (74, 24, 40))
            # Chân xương bước tiến
            self._px(sk, 13 - fi, 31, 4, 12, bone)
            self._px(sk, 21 + fi, 31, 4, 12, bone_dk)
            # Thanh Odachi rỉ sét sắc bén
            pygame.draw.line(sk, (132, 146, 168), (13, 24), (2, 10 - fi), 3)
            pygame.draw.line(sk, COL_WHITE, (12, 23), (2, 10 - fi), 1)
            self._px(sk, 12, 23, 3, 3, COL_GOLD)
            sk_frames[f"F{fi}"] = self._add_pixel_outline(sk, (12, 8, 16))
        self.enemies["SKELETON"] = self._flip_map(sk_frames)

        # 2. Gargoyle / Tengu (Quỷ Bay Có Cánh — 52x42, 2 frame đập cánh chi tiết)
        tg_frames = {}
        for f_i, wing_y in enumerate((4, 28)):
            tg = pygame.Surface((52, 42), pygame.SRCALPHA)
            wing_dk, wing_mid = (52, 14, 34), (96, 22, 48)
            # Đôi cánh quỷ có gân đỏ & lông sắc
            pygame.draw.polygon(tg, wing_dk, [(24, 19), (3, wing_y), (11, 25), (18, 22)])
            pygame.draw.polygon(tg, wing_dk, [(28, 19), (49, wing_y), (41, 25), (34, 22)])
            pygame.draw.polygon(tg, wing_mid, [(24, 19), (8, wing_y + 4), (15, 22)])
            pygame.draw.polygon(tg, wing_mid, [(28, 19), (44, wing_y + 4), (37, 22)])
            pygame.draw.line(tg, COL_DEMON_RED, (24, 19), (3, wing_y), 2)
            pygame.draw.line(tg, COL_DEMON_RED, (28, 19), (49, wing_y), 2)
            # Thân Tengu giáp đỏ-đen + sừng vàng cong + mặt nạ Tengu mắt vàng
            self._px(tg, 20, 16, 12, 14, (138, 28, 48))
            self._px(tg, 21, 17, 10, 5, (186, 42, 62))
            self._px(tg, 20, 24, 12, 3, (34, 26, 48))
            self._px(tg, 21, 8, 10, 9, (176, 36, 54))
            pygame.draw.polygon(tg, COL_GOLD, [(21, 9), (16, 2), (23, 8)])
            pygame.draw.polygon(tg, COL_GOLD, [(31, 9), (36, 2), (29, 8)])
            self._px(tg, 22, 12, 3, 2, COL_GOLD)
            self._px(tg, 27, 12, 3, 2, COL_GOLD)
            # Móng vuốt vàng
            self._px(tg, 21, 30, 3, 5, COL_GOLD)
            self._px(tg, 28, 30, 3, 5, COL_GOLD)
            tg_frames[f"F{f_i}"] = self._add_pixel_outline(tg, (14, 6, 18))
        self.enemies["TENGU"] = self._flip_map(tg_frames)

        # 3. Demon Warlock (Quỷ Pháp Sư Hắc Ám — 42x50, 2 frame quả cầu ma pháp nhấp nháy)
        wl_frames = {}
        for fi in range(2):
            wl = pygame.Surface((42, 50), pygame.SRCALPHA)
            # Áo choàng pháp sư viền vàng-tím + bùa chú bay
            pygame.draw.polygon(wl, (38, 12, 66), [(21, 8), (8, 46), (34, 46)])
            pygame.draw.polygon(wl, (76, 24, 128), [(21, 12), (12, 44), (30, 44)])
            pygame.draw.polygon(wl, COL_BRASS, [(21, 12), (12, 44), (30, 44)], 1)
            self._px(wl, 19, 18, 4, 24, (132, 38, 186))
            # Mũ trùm sâu + đôi mắt tím rực sáng
            pygame.draw.polygon(wl, (22, 8, 38), [(21, 3), (13, 18), (29, 18)])
            self._px(wl, 16, 12, 3, 2, COL_PURPLE)
            self._px(wl, 23, 12, 3, 2, COL_PURPLE)
            self._px(wl, 17, 12, 1, 1, COL_WHITE)
            self._px(wl, 24, 12, 1, 1, COL_WHITE)
            # Quyền trượng gỗ cổ & quả cầu ma pháp phát sáng
            self._px(wl, 7, 10, 3, 36, (86, 66, 98))
            self._px(wl, 6, 12, 5, 2, COL_GOLD)
            pygame.draw.circle(wl, COL_PURPLE, (8, 8 - fi), 6 + fi)
            pygame.draw.circle(wl, (230, 175, 255), (8, 8 - fi), 3)
            pygame.draw.circle(wl, COL_WHITE, (8, 8 - fi), 1)
            wl_frames[f"F{fi}"] = self._add_pixel_outline(wl, (12, 6, 22))
        self.enemies["WARLOCK"] = self._flip_map(wl_frames)

        # 4. Armored Oni (Võ Sĩ Quỷ Giáp Sắt O-Yoroi — 60x62, chùy Kanabo khổng lồ, 2 frame)
        oni_frames = {}
        iron_dk, iron, iron_hi = (38, 44, 62), (68, 78, 102), (146, 164, 196)
        for fi in range(2):
            oni = pygame.Surface((60, 62), pygame.SRCALPHA)
            by = fi
            # Giáp thân O-yoroi nhiều tầng nạm vàng đồng
            self._px(oni, 16, 18 + by, 28, 28, iron_dk)
            self._px(oni, 18, 20 + by, 24, 8, iron)
            self._px(oni, 20, 21 + by, 20, 3, iron_hi)
            for ty_o in (29, 34, 39):
                self._px(oni, 17, ty_o + by, 26, 3, iron)
                self._px(oni, 17, ty_o + by, 26, 1, COL_BRASS)
            # Cầu vai đỏ sẫm viền vàng (Sode)
            self._px(oni, 11, 18 + by, 9, 12, (152, 24, 46))
            self._px(oni, 11, 18 + by, 9, 2, COL_GOLD)
            self._px(oni, 40, 18 + by, 9, 12, (152, 24, 46))
            self._px(oni, 40, 18 + by, 9, 2, COL_GOLD)
            # Chân giáp nặng
            self._px(oni, 18, 46, 9, 13, iron)
            self._px(oni, 33, 46, 9, 13, iron_dk)
            self._px(oni, 19, 47, 7, 2, iron_hi)
            # Đầu quỷ Oni da đỏ + mũ sừng vàng cong + nanh trắng
            self._px(oni, 21, 7 + by, 18, 13, (156, 30, 46))
            self._px(oni, 22, 8 + by, 16, 4, (198, 46, 62))
            pygame.draw.polygon(oni, COL_GOLD, [(21, 8 + by), (15, 1 + by), (24, 7 + by)])
            pygame.draw.polygon(oni, COL_GOLD, [(39, 8 + by), (45, 1 + by), (36, 7 + by)])
            self._px(oni, 23, 12 + by, 4, 2, COL_GOLD)
            self._px(oni, 33, 12 + by, 4, 2, COL_GOLD)
            self._px(oni, 25, 17 + by, 2, 3, COL_WHITE)
            self._px(oni, 33, 17 + by, 2, 3, COL_WHITE)
            # Chùy gai Kanabo khổng lồ
            self._px(oni, 3, 10 + by, 10, 38, (40, 44, 58))
            self._px(oni, 5, 11 + by, 3, 35, iron)
            for sy in (14, 21, 28, 35):
                self._px(oni, 1, sy + by, 14, 3, iron_hi)
                self._px(oni, 2, sy + by, 2, 2, COL_WHITE)
            oni_frames[f"F{fi}"] = self._add_pixel_outline(oni, (10, 8, 16))
        self.enemies["ARMORED_ONI"] = self._flip_map(oni_frames)

        # 5. Giant Demon Lord Kurogane (Boss Cuối Màn Khổng Lồ — 164x192 pixel, 2 frame thở lửa!)
        boss_frames = {}
        b_dark, b_mid, b_hi, b_red = (22, 10, 30), (58, 18, 46), (96, 36, 72), (186, 22, 48)
        for fi in range(2):
            boss = pygame.Surface((164, 192), pygame.SRCALPHA)
            by = fi * 2
            # Áo choàng rách đen-đỏ đồ sộ phía sau
            pygame.draw.polygon(boss, (32, 8, 22), [(14, 190), (8, 78 + by), (156, 78 + by), (150, 190), (118, 176), (82, 190), (46, 176)])
            # Áo giáp thân & vai Ma Vương nhiều tầng nạm vàng hoàng gia
            pygame.draw.polygon(boss, b_dark, [(28, 188), (20, 70 + by), (56, 44 + by), (108, 44 + by), (144, 70 + by), (136, 188)])
            pygame.draw.polygon(boss, b_mid, [(40, 186), (36, 78 + by), (82, 58 + by), (128, 78 + by), (124, 186)])
            for py_b in (134, 152, 170):
                pygame.draw.line(boss, COL_BRASS, (38, py_b + by), (126, py_b + by), 2)
            # Cầu vai sừng quỷ rực lửa dung nham
            pygame.draw.polygon(boss, b_red, [(4, 82 + by), (30, 44 + by), (60, 68 + by), (36, 108 + by)])
            pygame.draw.polygon(boss, b_red, [(160, 82 + by), (134, 44 + by), (104, 68 + by), (128, 108 + by)])
            pygame.draw.polygon(boss, COL_GOLD, [(4, 82 + by), (20, 48 + by), (32, 62 + by)], 2)
            pygame.draw.polygon(boss, COL_GOLD, [(160, 82 + by), (144, 48 + by), (132, 62 + by)], 2)
            # Lõi dung nham phập phồng trên ngực giáp
            core_r = 4 * fi
            pygame.draw.polygon(boss, COL_DEMON_RED, [(62 - core_r, 94 + by), (82, 72 - core_r + by), (102 + core_r, 94 + by), (82, 132 + core_r + by)])
            pygame.draw.polygon(boss, COL_ORANGE, [(68, 94 + by), (82, 78 + by), (96, 94 + by), (82, 124 + by)])
            pygame.draw.polygon(boss, COL_GOLD, [(74, 95 + by), (82, 85 + by), (90, 95 + by), (82, 114 + by)])
            pygame.draw.circle(boss, COL_WHITE, (82, 97 + by), 4 + fi)
            # Đầu Ma Vương + vương miện lửa + cặp sừng Đại Đế khổng lồ
            self._px(boss, 58, 24 + by, 48, 40, (34, 12, 28))
            self._px(boss, 62, 26 + by, 40, 8, b_hi)
            pygame.draw.polygon(boss, COL_GOLD, [(60, 30 + by), (18, 2 + by), (48, 42 + by)])
            pygame.draw.polygon(boss, COL_GOLD, [(104, 30 + by), (146, 2 + by), (116, 42 + by)])
            pygame.draw.polygon(boss, COL_WHITE, [(22, 6 + by), (44, 24 + by), (36, 24 + by)])
            pygame.draw.polygon(boss, COL_WHITE, [(142, 6 + by), (120, 24 + by), (128, 24 + by)])
            pygame.draw.polygon(boss, COL_ORANGE if fi == 0 else COL_GOLD, [(70, 22 + by), (82, 4 + by), (94, 22 + by)])
            # 4 mắt quỷ rực đỏ-vàng & hàm nanh sắc nhọn
            self._px(boss, 64, 36 + by, 12, 4, COL_DEMON_RED)
            self._px(boss, 88, 36 + by, 12, 4, COL_DEMON_RED)
            self._px(boss, 68, 37 + by, 5, 2, COL_GOLD)
            self._px(boss, 91, 37 + by, 5, 2, COL_GOLD)
            self._px(boss, 68, 50 + by, 28, 8, (14, 4, 12))
            for fx in (70, 76, 82, 88, 92):
                self._px(boss, fx, 50 + by, 3, 5, COL_WHITE)
            # Hai nắm đấm giáp sắt rực vân dung nham
            for gx in (6, 122):
                self._px(boss, gx, 114 + by, 36, 40, (42, 16, 40))
                pygame.draw.rect(boss, COL_DEMON_RED, (gx, 114 + by, 36, 40), 2)
                pygame.draw.line(boss, COL_GOLD, (gx + 6, 124 + by), (gx + 30, 124 + by), 2)
                for cx_k in (gx + 4, gx + 14, gx + 24):
                    self._px(boss, cx_k, 152 + by, 5, 6, COL_GOLD)
            boss_frames[f"F{fi}"] = self._add_pixel_outline(boss, (10, 4, 12))
        self.enemies["DEMON_LORD"] = {"F0": boss_frames["F0"], "F0_L": boss_frames["F0"], "F1": boss_frames["F1"], "F1_L": boss_frames["F1"]}

        # 6. BOSS_BAMBOO (Stage 1 — "THỢ SĂN HUYẾT TRÚC": Ninja quỷ đội nón lá rách, khăn đỏ, song đao — 64x66)
        bb_frames = {}
        for fi in range(2):
            bb = pygame.Surface((64, 66), pygame.SRCALPHA)
            by = fi
            # Khăn choàng đỏ bay dài phía sau
            pygame.draw.polygon(bb, (175, 22, 42), [(32, 24 + by), (58, 18 - by), (62, 26), (40, 32 + by)])
            pygame.draw.line(bb, COL_DEMON_RED, (34, 24 + by), (59, 20 - by), 2)
            # Thân giáp ninja xanh rêu đậm + đai đỏ
            self._px(bb, 22, 26 + by, 20, 22, (18, 38, 40))
            self._px(bb, 24, 28 + by, 16, 8, (32, 68, 66))
            self._px(bb, 22, 40 + by, 20, 4, (210, 32, 52))
            self._px(bb, 23, 48, 7, 15, (14, 26, 30))
            self._px(bb, 34, 48, 7, 15, (22, 42, 46))
            # Nón lá rách rộng vành (Kasa) + mắt quỷ đỏ rực dưới bóng nón
            self._px(bb, 25, 16 + by, 14, 10, (16, 18, 26))
            self._px(bb, 26, 20 + by, 4, 2, COL_DEMON_RED)
            self._px(bb, 33, 20 + by, 4, 2, COL_DEMON_RED)
            pygame.draw.polygon(bb, (132, 102, 58), [(4, 18 + by), (32, 4 + by), (60, 18 + by), (52, 21 + by), (12, 21 + by)])
            pygame.draw.polygon(bb, (182, 146, 84), [(10, 16 + by), (32, 6 + by), (54, 16 + by)], 2)
            pygame.draw.line(bb, COL_DEMON_RED, (14, 19 + by), (50, 19 + by), 2)
            # Song đao Huyết Trúc chéo sắc lẹm
            pygame.draw.line(bb, COL_DEMON_RED, (22, 34 + by), (3, 18 - fi * 3), 4)
            pygame.draw.line(bb, COL_WHITE, (21, 33 + by), (3, 18 - fi * 3), 1)
            pygame.draw.line(bb, COL_CYAN, (24, 40 + by), (5, 50 + fi * 2), 3)
            pygame.draw.line(bb, COL_WHITE, (23, 40 + by), (5, 50 + fi * 2), 1)
            bb_frames[f"F{fi}"] = self._add_pixel_outline(bb, (10, 8, 16))
        self.enemies["BOSS_BAMBOO"] = self._flip_map(bb_frames)

        # 7. BOSS_MIST (Stage 2 — "QUỶ SƯ HUYỀN MỘNG": Pháp sư trùm áo choàng sương mù tím — 66x76)
        bm_frames = {}
        for fi in range(2):
            bm = pygame.Surface((66, 76), pygame.SRCALPHA)
            by = fi * 2
            # Áo choàng sương mù tím nhiều lớp bồng bềnh
            pygame.draw.polygon(bm, (46, 16, 82), [(33, 12 + by), (10, 70), (24, 64), (33, 72), (42, 64), (56, 70)])
            pygame.draw.polygon(bm, (94, 34, 152), [(33, 18 + by), (18, 66), (48, 66)])
            pygame.draw.polygon(bm, COL_BRASS, [(33, 18 + by), (18, 66), (48, 66)], 1)
            # Mũ trùm huyền ảo + mặt nạ quỷ sương mắt tím-vàng
            pygame.draw.polygon(bm, (26, 10, 48), [(33, 3 + by), (18, 24 + by), (48, 24 + by)])
            self._px(bm, 24, 15 + by, 18, 11, (38, 18, 62))
            self._px(bm, 26, 19 + by, 4, 2, COL_CYAN)
            self._px(bm, 36, 19 + by, 4, 2, COL_CYAN)
            pygame.draw.polygon(bm, COL_GOLD, [(24, 14 + by), (19, 6 + by), (27, 13 + by)])
            pygame.draw.polygon(bm, COL_GOLD, [(42, 14 + by), (47, 6 + by), (39, 13 + by)])
            # Đôi cầu sương ma pháp lơ lửng hai bên
            for ox_m in (10, 56):
                pygame.draw.circle(bm, COL_PURPLE, (ox_m, 34 - by), 7 + fi)
                pygame.draw.circle(bm, COL_CYAN, (ox_m, 34 - by), 4)
                pygame.draw.circle(bm, COL_WHITE, (ox_m, 34 - by), 2)
            bm_frames[f"F{fi}"] = self._add_pixel_outline(bm, (14, 6, 26))
        self.enemies["BOSS_MIST"] = self._flip_map(bm_frames)

        # 8. BOSS_FLAME (Stage 3 — "HỎA TƯỚNG THIẾT GIÁP": Samurai giáp đỏ rực cầm đại đao lửa — 76x82)
        bf_frames = {}
        for fi in range(2):
            bf = pygame.Surface((76, 82), pygame.SRCALPHA)
            by = fi
            # Áo giáp Samurai đỏ rực viền vàng hoàng gia
            self._px(bf, 22, 24 + by, 32, 34, (148, 22, 36))
            self._px(bf, 25, 26 + by, 26, 10, (214, 46, 42))
            for ty_f in (38, 45, 52):
                self._px(bf, 23, ty_f + by, 30, 3, (186, 32, 38))
                self._px(bf, 23, ty_f + by, 30, 1, COL_GOLD)
            # Cầu vai lớn (O-Sode) rực lửa
            self._px(bf, 13, 24 + by, 11, 16, (176, 28, 38))
            self._px(bf, 13, 24 + by, 11, 2, COL_GOLD)
            self._px(bf, 52, 24 + by, 11, 16, (176, 28, 38))
            self._px(bf, 52, 24 + by, 11, 2, COL_GOLD)
            # Chân giáp
            self._px(bf, 24, 58, 11, 20, (112, 18, 32))
            self._px(bf, 41, 58, 11, 20, (86, 14, 26))
            # Mũ Kabuto trăng khuyết vàng rực + mắt lửa
            self._px(bf, 27, 10 + by, 22, 15, (92, 14, 24))
            pygame.draw.polygon(bf, COL_GOLD, [(38, 12 + by), (20, 2 + by), (34, 13 + by)])
            pygame.draw.polygon(bf, COL_GOLD, [(38, 12 + by), (56, 2 + by), (42, 13 + by)])
            self._px(bf, 30, 17 + by, 5, 2, COL_ORANGE)
            self._px(bf, 41, 17 + by, 5, 2, COL_ORANGE)
            # Đại Đao Lửa khổng lồ
            pygame.draw.line(bf, COL_ORANGE, (20, 44 + by), (3, 6 - fi * 2), 6)
            pygame.draw.line(bf, COL_GOLD, (20, 44 + by), (3, 6 - fi * 2), 3)
            pygame.draw.line(bf, COL_WHITE, (19, 43 + by), (4, 8 - fi * 2), 1)
            self._px(bf, 17, 42 + by, 7, 4, COL_GOLD)
            bf_frames[f"F{fi}"] = self._add_pixel_outline(bf, (14, 6, 12))
        self.enemies["BOSS_FLAME"] = self._flip_map(bf_frames)

        # 9. BOSS_ABYSS (Stage 4 — "HỘ VỆ LÔI QUỶ": Quỷ khổng lồ tím đen cầm chùy sét — 88x96)
        ba_frames = {}
        for fi in range(2):
            ba = pygame.Surface((88, 96), pygame.SRCALPHA)
            by = fi * 2
            # Thân hình khổng lồ tím đen nứt vân sét cyan-tím
            pygame.draw.polygon(ba, (26, 12, 48), [(20, 92), (14, 34 + by), (44, 22 + by), (74, 34 + by), (68, 92)])
            pygame.draw.polygon(ba, (56, 22, 98), [(26, 88), (24, 38 + by), (44, 30 + by), (64, 38 + by), (62, 88)])
            pygame.draw.lines(ba, COL_CYAN if fi == 0 else COL_PURPLE, False, [(34, 38 + by), (42, 54 + by), (36, 72 + by)], 2)
            pygame.draw.lines(ba, COL_PURPLE if fi == 0 else COL_CYAN, False, [(54, 40 + by), (48, 56 + by), (56, 74 + by)], 2)
            # Cầu vai gai lôi điện
            pygame.draw.polygon(ba, (86, 26, 148), [(6, 44 + by), (22, 26 + by), (32, 42 + by), (18, 56 + by)])
            pygame.draw.polygon(ba, (86, 26, 148), [(82, 44 + by), (66, 26 + by), (56, 42 + by), (70, 56 + by)])
            # Đầu Lôi Quỷ + sừng sét cyan
            self._px(ba, 31, 10 + by, 26, 20, (34, 14, 64))
            pygame.draw.polygon(ba, COL_CYAN, [(32, 13 + by), (14, 2 + by), (28, 20 + by)])
            pygame.draw.polygon(ba, COL_CYAN, [(56, 13 + by), (74, 2 + by), (60, 20 + by)])
            self._px(ba, 35, 19 + by, 6, 3, COL_CYAN)
            self._px(ba, 47, 19 + by, 6, 3, COL_CYAN)
            # Chùy Sét khổng lồ bên tay trái
            self._px(ba, 5, 16 + by, 13, 56, (32, 20, 58))
            for sy_a in (20, 30, 40, 50, 60):
                self._px(ba, 2, sy_a + by, 19, 3, COL_CYAN if (sy_a // 10 + fi) % 2 == 0 else COL_GOLD)
            ba_frames[f"F{fi}"] = self._add_pixel_outline(ba, (10, 4, 22))
        self.enemies["BOSS_ABYSS"] = self._flip_map(ba_frames)


class DemonRealmBackground:
    """
    Hậu cảnh Parallax Hi-Bit Pixel Art (640x360) riêng biệt hoàn toàn cho cả 5 bản đồ:
    - 5 Bầu trời & Mặt trăng riêng biệt (self.skies).
    - 5 Cặp hậu cảnh Parallax 2 tầng cuộn mượt: tầng xa 0.20x (self.far_layers) & tầng gần 0.45x (self.mid_layers).
    - 5 Dải sàn đấu riêng biệt (self.floor_tiles) kèm hiệu ứng sống (cỏ đung đưa, than hồng, dung nham, sét chân trời).
    """

    def __init__(self):
        self.skies = {
            "BAMBOO_RAIN": self._build_sky((8, 18, 28), (18, 44, 54), (36, 54, 58), "BAMBOO_RAIN"),
            "MIST_VILLAGE": self._build_sky((14, 15, 34), (38, 34, 66), (78, 52, 74), "MIST_VILLAGE"),
            "INFERNO": self._build_sky((20, 8, 28), (118, 22, 38), (230, 82, 28), "INFERNO"),
            "ABYSS": self._build_sky((12, 6, 28), (64, 16, 94), (156, 30, 88), "ABYSS"),
            "BLOOD_CITADEL": self._build_sky((16, 4, 14), (118, 10, 28), (208, 36, 32), "BLOOD_CITADEL"),
        }
        self.far_layers = {
            "BAMBOO_RAIN": self._build_far_bamboo(),
            "MIST_VILLAGE": self._build_far_mist_village(),
            "INFERNO": self._build_far_inferno(),
            "ABYSS": self._build_far_abyss(),
            "BLOOD_CITADEL": self._build_far_blood_citadel(),
        }
        self.mid_layers = {
            "BAMBOO_RAIN": self._build_mid_bamboo(),
            "MIST_VILLAGE": self._build_mid_mist_village(),
            "INFERNO": self._build_mid_inferno(),
            "ABYSS": self._build_mid_abyss(),
            "BLOOD_CITADEL": self._build_mid_blood_citadel(),
        }
        self.floor_tiles = {
            "BAMBOO_RAIN": self._build_floor_bamboo(),
            "MIST_VILLAGE": self._build_floor_mist_village(),
            "INFERNO": self._build_floor_inferno(),
            "ABYSS": self._build_floor_abyss(),
            "BLOOD_CITADEL": self._build_floor_blood_citadel(),
        }
        # Pre-baked soft atmospheric overlays (giữ mượt tuyệt đối 60 FPS)
        self._mist_light = self._build_soft_mist((128, 188, 208), 38, 62)
        self._mist_heavy = self._build_soft_mist((152, 168, 212), 62, 82)
        self._cloud_layers = {
            "BAMBOO_RAIN": self._build_soft_clouds((28, 56, 68), (94, 148, 158)),
            "MIST_VILLAGE": self._build_soft_clouds((42, 38, 76), (138, 126, 176)),
            "INFERNO": self._build_soft_clouds((46, 18, 34), (242, 108, 46)),
            "ABYSS": self._build_soft_clouds((34, 14, 62), (178, 64, 212)),
            "BLOOD_CITADEL": self._build_soft_clouds((36, 10, 22), (218, 52, 68)),
        }
        self._god_rays = {
            "BAMBOO_RAIN": self._build_god_rays((140, 232, 220), 22, angle_shift=95),
            "MIST_VILLAGE": self._build_god_rays((212, 204, 245), 18, angle_shift=80),
            "INFERNO": self._build_god_rays((255, 162, 64), 24, angle_shift=115),
            "ABYSS": self._build_god_rays((198, 92, 255), 22, angle_shift=70),
            "BLOOD_CITADEL": self._build_god_rays((255, 76, 86), 24, angle_shift=90),
        }
        self._horizon_glows = {
            "BAMBOO_RAIN": self._build_horizon_glow((46, 138, 132), 42, 92),
            "MIST_VILLAGE": self._build_horizon_glow((126, 112, 176), 46, 98),
            "INFERNO": self._build_horizon_glow((255, 102, 32), 66, 115),
            "ABYSS": self._build_horizon_glow((176, 48, 218), 58, 110),
            "BLOOD_CITADEL": self._build_horizon_glow((220, 32, 48), 58, 110),
        }
        self._moon_pos = {
            "BAMBOO_RAIN": (470, 86, (150, 230, 225), 76),
            "MIST_VILLAGE": (485, 84, (200, 194, 242), 78),
            "INFERNO": (470, 92, (255, 148, 56), 92),
            "ABYSS": (320, 88, (205, 72, 255), 88),
            "BLOOD_CITADEL": (320, 126, (255, 58, 72), 146),
        }
        self._vignettes = {
            "BAMBOO_RAIN": self._build_vignette((6, 20, 26), 72),
            "MIST_VILLAGE": self._build_vignette((14, 12, 30), 76),
            "INFERNO": self._build_vignette((28, 8, 10), 82),
            "ABYSS": self._build_vignette((16, 4, 28), 86),
            "BLOOD_CITADEL": self._build_vignette((24, 4, 10), 88),
        }
        self._smoke_sprite = self._build_soft_orb(18, (34, 22, 32), 72)

        self.embers = [
            [random.uniform(0, PIXEL_W), random.uniform(20, PIXEL_H), random.uniform(-16, 12), -random.uniform(18, 52), random.choice((COL_ORANGE, COL_GOLD, COL_DEMON_RED))]
            for _ in range(44)
        ]
        self.raindrops = [
            [random.uniform(0, PIXEL_W), random.uniform(0, GROUND_Y), random.uniform(210.0, 310.0), random.randint(6, 12)]
            for _ in range(65)
        ]
        self.rain_splashes = [
            [random.uniform(0, PIXEL_W), random.uniform(0.0, 1.0)]
            for _ in range(18)
        ]
        self.fireflies = [
            [random.uniform(0, PIXEL_W), random.uniform(70, GROUND_Y - 12), random.uniform(-10, 10), random.uniform(0, math.tau), random.uniform(1.5, 3.2)]
            for _ in range(26)
        ]
        self.leaves = [
            [random.uniform(0, PIXEL_W), random.uniform(-20, GROUND_Y), random.uniform(-28, -12), random.uniform(18, 34), random.uniform(0, math.tau)]
            for _ in range(18)
        ]
        self.sakura = [
            [random.uniform(0, PIXEL_W), random.uniform(-20, GROUND_Y), random.uniform(-24, -10), random.uniform(14, 28), random.uniform(0, math.tau), random.choice(((255, 190, 212), (248, 152, 182), (255, 220, 232)))]
            for _ in range(24)
        ]
        self.sky_lanterns = [
            [random.uniform(20, PIXEL_W - 20), random.uniform(20, GROUND_Y - 50), random.uniform(5.0, 11.0), random.uniform(0, math.tau), random.uniform(0.75, 1.15)]
            for _ in range(9)
        ]
        self.abyss_wisps = [
            [random.uniform(0, PIXEL_W), random.uniform(40, GROUND_Y), random.uniform(14, 30), random.uniform(0, math.tau), random.choice(((205, 86, 255), (108, 232, 255), (255, 72, 168)))]
            for _ in range(22)
        ]
        self.fg_bokeh = [
            [random.uniform(0, PIXEL_W), random.uniform(30, GROUND_Y + 12), random.uniform(-22, -8), random.uniform(-10, 10), random.uniform(0, math.tau), random.randint(2, 4)]
            for _ in range(14)
        ]
        self.smoke_puffs = [
            [random.choice((110, 355, 550)) + random.uniform(-14, 14), random.uniform(70, 175), random.uniform(12, 24), random.randint(8, 16)]
            for _ in range(18)
        ]
        self._abyss_bolt_t = 0.0
        self._abyss_bolt_pts = []

    @staticmethod
    def _build_soft_orb(radius: int, color: tuple, max_alpha: int) -> pygame.Surface:
        s = pygame.Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
        cx = cy = radius + 1
        steps = max(4, radius // 2)
        for i in range(steps, 0, -1):
            frac = i / float(steps)
            r = max(1, int(radius * frac))
            a = int(max_alpha * ((1.0 - frac * 0.85) ** 1.6))
            pygame.draw.circle(s, (*color, max(2, min(255, a))), (cx, cy), r)
        return s

    @staticmethod
    def _build_soft_mist(color: tuple, max_alpha: int, height: int) -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, height), pygame.SRCALPHA)
        for y in range(height):
            u = y / float(max(1, height - 1))
            # Mềm ở mép trên & dưới, dày dịu ở giữa-dưới
            a = int(max_alpha * math.sin(u * math.pi) ** 1.35)
            pygame.draw.line(s, (*color, a), (0, y), (PIXEL_W, y))
        return s

    @staticmethod
    def _build_horizon_glow(color: tuple, max_alpha: int, height: int) -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, height), pygame.SRCALPHA)
        for y in range(height):
            u = y / float(max(1, height - 1))
            a = int(max_alpha * (u ** 2.1))
            pygame.draw.line(s, (*color, a), (0, y), (PIXEL_W, y))
        return s

    @staticmethod
    def _build_soft_clouds(col_dark: tuple, col_rim: tuple) -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 130), pygame.SRCALPHA)
        rng = random.Random(7331)
        for _ in range(14):
            cx = rng.randint(10, PIXEL_W - 10)
            cy = rng.randint(24, 96)
            rw = rng.randint(36, 78)
            rh = rng.randint(10, 20)
            for layer in range(3):
                shrink = layer * 5
                a = 24 + layer * 18
                pygame.draw.ellipse(s, (*col_dark, a), (cx - rw + shrink, cy - rh + shrink // 2, (rw - shrink) * 2, (rh - shrink // 2) * 2))
            pygame.draw.ellipse(s, (*col_rim, 34), (cx - rw + 8, cy + rh // 3, (rw - 8) * 2, max(4, rh // 2)))
        return s

    @staticmethod
    def _build_god_rays(color: tuple, alpha: int, angle_shift: int = 90) -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, GROUND_Y), pygame.SRCALPHA)
        for bx, bw in ((85, 42), (245, 58), (430, 48), (560, 36)):
            for pad, a_mul in ((12, 0.35), (4, 0.65), (0, 1.0)):
                pts = [
                    (bx - pad, 0),
                    (bx + bw + pad, 0),
                    (bx + bw - angle_shift + pad, GROUND_Y),
                    (bx - angle_shift - pad, GROUND_Y),
                ]
                pygame.draw.polygon(s, (*color, max(2, int(alpha * a_mul))), pts)
        return s

    @staticmethod
    def _build_vignette(color: tuple, max_alpha: int) -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, PIXEL_H), pygame.SRCALPHA)
        # Viền tối mềm điện ảnh ở 4 cạnh giúp nhân vật & hiệu ứng nổi bật
        edge_y = 48
        for i in range(edge_y):
            a = int(max_alpha * ((1.0 - i / float(edge_y)) ** 2.2))
            pygame.draw.line(s, (*color, a), (0, i), (PIXEL_W, i))
            pygame.draw.line(s, (*color, int(a * 0.72)), (0, PIXEL_H - 1 - i), (PIXEL_W, PIXEL_H - 1 - i))
        edge_x = 64
        for i in range(edge_x):
            a = int(max_alpha * 0.85 * ((1.0 - i / float(edge_x)) ** 2.2))
            pygame.draw.line(s, (*color, a), (i, 0), (i, PIXEL_H))
            pygame.draw.line(s, (*color, a), (PIXEL_W - 1 - i, 0), (PIXEL_W - 1 - i, PIXEL_H))
        return s

    @staticmethod
    def _build_sky(c_top: tuple, c_mid: tuple, c_bot: tuple, theme: str) -> pygame.Surface:
        bg = pygame.Surface((PIXEL_W, PIXEL_H))
        # Dải chuyển màu siêu mượt 180 mức (không còn vạch bậc thang cứng)
        bands = 180
        bh = PIXEL_H / float(bands)
        for i in range(bands):
            u = i / float(bands - 1)
            if u < 0.55:
                k = u / 0.55
                col = tuple(int(c_top[j] + (c_mid[j] - c_top[j]) * k) for j in range(3))
            else:
                k = (u - 0.55) / 0.45
                col = tuple(int(c_mid[j] + (c_bot[j] - c_mid[j]) * k) for j in range(3))
            pygame.draw.rect(bg, col, (0, int(i * bh), PIXEL_W, int(bh) + 2))

        # Sao đêm lấp lánh dịu ở tầng trời cao
        star_rng = random.Random(hash(theme) & 0xFFFF)
        star_col = (210, 238, 245) if theme in ("BAMBOO_RAIN", "MIST_VILLAGE") else ((255, 224, 182) if theme == "INFERNO" else (238, 198, 255))
        for _ in range(42):
            sx = star_rng.randint(8, PIXEL_W - 8)
            sy = star_rng.randint(6, 130)
            rad = 1 if star_rng.random() < 0.78 else 2
            bg.set_at((sx, sy), star_col)
            if rad == 2:
                _PixelGlow.circle(bg, sx, sy, 4, star_col, 0.35)

        if theme == "BAMBOO_RAIN":
            # Trăng tròn trắng ngà với quầng sáng mềm đa lớp
            mx, my = 470, 86
            _PixelGlow.circle(bg, mx, my, 82, (118, 196, 198), 0.72)
            pygame.draw.circle(bg, (238, 246, 238), (mx, my), 38)
            pygame.draw.circle(bg, (214, 224, 218), (mx - 10, my - 8), 8)
            pygame.draw.circle(bg, (220, 228, 222), (mx + 12, my + 9), 6)
        elif theme == "MIST_VILLAGE":
            # Trăng bạc mờ sương với quầng ánh lam-tím êm dịu
            mx, my = 485, 84
            _PixelGlow.circle(bg, mx, my, 84, (168, 158, 226), 0.78)
            pygame.draw.circle(bg, (236, 234, 226), (mx, my), 32)
            pygame.draw.circle(bg, (212, 208, 216), (mx - 7, my + 6), 6)
        elif theme == "INFERNO":
            # Trăng cam rực cháy giữa bầu trời bão lửa
            mx, my = 470, 92
            _PixelGlow.circle(bg, mx, my, 102, (255, 112, 38), 0.92)
            pygame.draw.circle(bg, (255, 168, 62), (mx, my), 48)
            pygame.draw.circle(bg, (255, 232, 162), (mx, my), 36)
        elif theme == "ABYSS":
            # Nhật thực Ma Giới viền tím-đỏ phát sáng mềm
            mx, my = 320, 88
            _PixelGlow.circle(bg, mx, my, 96, (192, 54, 240), 0.95)
            pygame.draw.circle(bg, (232, 86, 212), (mx, my), 45)
            pygame.draw.circle(bg, (18, 8, 32), (mx, my), 39)
        else:  # BLOOD_CITADEL
            # Mặt trăng máu đỏ khổng lồ với hào quang huyết sắc rực rỡ
            mx, my = 320, 126
            _PixelGlow.circle(bg, mx, my, 152, (218, 26, 44), 0.95)
            pygame.draw.circle(bg, (216, 28, 44), (mx, my), 94)
            pygame.draw.circle(bg, (246, 56, 62), (mx, my), 84)
            pygame.draw.circle(bg, (176, 20, 36), (mx - 28, my - 18), 22)
            pygame.draw.circle(bg, (158, 16, 32), (mx + 34, my + 12), 18)
            pygame.draw.circle(bg, (182, 24, 40), (mx + 12, my - 38), 14)
        return bg

    # --- 5 TẦNG HẬU CẢNH XA (FAR LAYERS — 0.20x PARALLAX) ---
    @staticmethod
    def _build_far_bamboo() -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        pts = [(0, 220), (0, 150), (95, 118), (195, 146), (315, 108), (440, 144), (560, 114), (640, 140), (640, 220)]
        pygame.draw.polygon(s, (16, 38, 46, 215), pts)
        for bx in range(10, PIXEL_W, 26):
            lean = ((bx // 26) % 3 - 1) * 4
            pygame.draw.line(s, (22, 54, 60, 160), (bx, 220), (bx + lean, 36), 3)
            for ny in range(62, 210, 36):
                nx = bx + int(lean * (220 - ny) / 184.0)
                pygame.draw.line(s, (46, 92, 96, 150), (nx - 2, ny), (nx + 2, ny), 1)
        return s

    @staticmethod
    def _build_far_mist_village() -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        pts = [(0, 220), (0, 162), (110, 126), (240, 152), (370, 118), (510, 150), (640, 130), (640, 220)]
        pygame.draw.polygon(s, (26, 24, 48, 220), pts)
        # Cổng Torii đổ nát & đèn lồng mờ xa trong sương
        for tx in (145, 485):
            pygame.draw.rect(s, (42, 20, 34, 210), (tx - 24, 136, 6, 74))
            pygame.draw.rect(s, (42, 20, 34, 210), (tx + 18, 144, 6, 66))
            pygame.draw.polygon(s, (56, 22, 36, 225), [(tx - 36, 132), (tx + 28, 138), (tx + 24, 144), (tx - 32, 139)])
            pygame.draw.line(s, (145, 58, 66, 180), (tx - 26, 150), (tx + 22, 154), 2)
        for lx, ly in ((90, 166), (260, 160), (410, 168), (580, 158)):
            pygame.draw.circle(s, (255, 198, 102, 110), (lx, ly), 9)
            pygame.draw.rect(s, (255, 224, 148, 220), (lx - 2, ly - 3, 4, 6))
        return s

    @staticmethod
    def _build_far_inferno() -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        pts = [(0, 220), (0, 155), (75, 106), (150, 148), (245, 88), (335, 142), (435, 84), (525, 136), (600, 102), (640, 138), (640, 220)]
        pygame.draw.polygon(s, (34, 12, 28, 235), pts)
        # Đường chân trời rực lửa xa
        for hx in range(0, PIXEL_W, 16):
            pygame.draw.rect(s, (165, 42, 22, 95), (hx, 192, 14, 28))
        return s

    @staticmethod
    def _build_far_abyss() -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        pts = [(0, 220), (0, 164), (120, 128), (240, 162), (320, 140), (410, 160), (540, 120), (640, 156), (640, 220)]
        pygame.draw.polygon(s, (24, 10, 44, 235), pts)
        # Cánh Cổng Địa Ngục Ma Giới khổng lồ phát sáng tím ở chân trời
        gx = 320
        pygame.draw.rect(s, (18, 8, 34, 245), (gx - 54, 72, 16, 142))
        pygame.draw.rect(s, (18, 8, 34, 245), (gx + 38, 72, 16, 142))
        pygame.draw.polygon(s, (28, 10, 48, 250), [(gx - 74, 72), (gx + 74, 72), (gx + 58, 56), (gx - 58, 56)])
        pygame.draw.rect(s, (158, 44, 215, 135), (gx - 38, 76, 76, 134))
        pygame.draw.rect(s, (235, 118, 255, 165), (gx - 22, 90, 44, 120))
        # Trụ đá cổ lơ lửng xa
        for rx, ry, rw, rh in ((78, 76, 18, 52), (175, 58, 14, 44), (470, 62, 16, 48), (568, 82, 20, 54)):
            pygame.draw.rect(s, (30, 14, 54, 225), (rx, ry, rw, rh))
            pygame.draw.line(s, (195, 76, 255, 195), (rx + rw // 2, ry + 8), (rx + rw // 2, ry + rh - 8), 2)
        return s

    @staticmethod
    def _build_far_blood_citadel() -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        # Vòm cung điện Huyết Thành & Bóng Ngai Vàng Xương Trắng đối xứng ngay dưới Trăng Máu
        pygame.draw.rect(s, (20, 6, 16, 230), (0, 178, PIXEL_W, 42))
        cx = 320
        # Ngai vàng xương trắng khổng lồ ở chính giữa
        pygame.draw.polygon(s, (28, 8, 20, 245), [(cx - 52, 214), (cx - 42, 112), (cx - 18, 128), (cx, 84), (cx + 18, 128), (cx + 42, 112), (cx + 52, 214)])
        pygame.draw.line(s, (215, 188, 172, 190), (cx, 88), (cx, 170), 2)
        pygame.draw.line(s, (215, 188, 172, 170), (cx - 38, 116), (cx - 24, 176), 2)
        pygame.draw.line(s, (215, 188, 172, 170), (cx + 38, 116), (cx + 24, 176), 2)
        # Cổng vòm đối xứng hai bên
        for ax in (95, 205, 435, 545):
            pygame.draw.rect(s, (24, 8, 18, 235), (ax - 14, 70, 28, 144))
            pygame.draw.rect(s, (168, 28, 42, 155), (ax - 6, 86, 12, 92))
        return s

    # --- 5 TẦNG HẬU CẢNH GẦN (MID LAYERS — 0.45x PARALLAX) ---
    @staticmethod
    def _build_mid_bamboo() -> pygame.Surface:
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        for bx in range(16, PIXEL_W, 38):
            lean = ((bx // 38) % 3 - 1) * 6
            col = (10, 28, 32, 235) if (bx // 38) % 2 == 0 else (16, 42, 46, 210)
            pygame.draw.line(s, col, (bx, 220), (bx + lean, 12), 5)
            for ny in range(40, 212, 30):
                nx = bx + int(lean * (220 - ny) / 208.0)
                pygame.draw.line(s, (42, 96, 94, 220), (nx - 3, ny), (nx + 3, ny), 1)
                if (ny + bx) % 2 == 0:
                    pygame.draw.line(s, (24, 68, 66, 210), (nx, ny), (nx + 14, ny - 7), 2)
                    pygame.draw.line(s, (18, 54, 52, 200), (nx, ny + 4), (nx - 11, ny - 3), 2)
        return s

    @staticmethod
    def _build_mid_mist_village() -> pygame.Surface:
        """Các mái nhà gỗ Nhật cổ (Machiya) có ô cửa sổ vàng ấm áp & đèn lồng treo."""
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        houses = [(58, 112, 74), (195, 98, 66), (345, 126, 82), (508, 110, 72)]
        for hx, hw, hh in houses:
            hy = 216 - hh
            # Thân nhà gỗ tối
            pygame.draw.rect(s, (18, 16, 30, 245), (hx - hw // 2, hy, hw, hh))
            # Mái ngói Machiya 2 tầng
            pygame.draw.polygon(s, (12, 12, 24, 255), [(hx - hw // 2 - 14, hy + 6), (hx + hw // 2 + 14, hy + 6), (hx + hw // 2 + 2, hy - 14), (hx - hw // 2 - 2, hy - 14)])
            pygame.draw.line(s, (96, 114, 146, 190), (hx - hw // 2 - 12, hy + 6), (hx + hw // 2 + 12, hy + 6), 1)
            # Các ô cửa sổ giấy shoji phát sáng vàng ấm áp
            for wx_off in (-hw // 4, hw // 4 - 14):
                pygame.draw.rect(s, (248, 194, 88, 225), (hx + wx_off, hy + 20, 16, 18))
                pygame.draw.line(s, (56, 36, 24, 220), (hx + wx_off + 8, hy + 20), (hx + wx_off + 8, hy + 38), 1)
                pygame.draw.line(s, (56, 36, 24, 220), (hx + wx_off, hy + 29), (hx + wx_off + 16, hy + 29), 1)
            # Đèn lồng đỏ treo dưới mái hiên
            lx, ly = hx + hw // 2 + 6, hy + 14
            pygame.draw.circle(s, (255, 112, 54, 95), (lx, ly), 8)
            pygame.draw.rect(s, (238, 68, 48, 240), (lx - 2, ly - 3, 5, 7))
        return s

    @staticmethod
    def _build_mid_inferno() -> pygame.Surface:
        """Dãy tháp chùa Pagoda 3 tầng bốc cháy rực lửa."""
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        for px in (110, 355, 550):
            base_y = 204
            for tier in range(3):
                tw = 58 - tier * 12
                ty = base_y - tier * 28
                pygame.draw.rect(s, (16, 8, 22, 250), (px - tw // 2, ty - 20, tw, 22))
                pygame.draw.polygon(s, (12, 6, 18, 255), [(px - tw // 2 - 14, ty - 15), (px + tw // 2 + 14, ty - 15), (px + tw // 2 + 4, ty - 24), (px - tw // 2 - 4, ty - 24)])
                pygame.draw.line(s, (255, 108, 36, 225), (px - tw // 2 - 12, ty - 15), (px + tw // 2 + 12, ty - 15), 2)
                pygame.draw.rect(s, (255, 142, 44, 240), (px - 5, ty - 12, 10, 9))
            pygame.draw.line(s, (255, 206, 78, 235), (px, base_y - 84), (px, base_y - 104), 2)
        return s

    @staticmethod
    def _build_mid_abyss() -> pygame.Surface:
        """Các trụ đá cổ khổng lồ lơ lửng với cổ tự tím phát sáng."""
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        for px, py, pw, ph in ((65, 52, 30, 126), (215, 76, 24, 92), (420, 44, 32, 134), (565, 70, 26, 102)):
            pygame.draw.polygon(s, (20, 10, 38, 245), [(px, py), (px + pw, py + 6), (px + pw - 3, py + ph), (px + 4, py + ph - 8)])
            pygame.draw.rect(s, (38, 18, 66, 235), (px + 3, py + 4, pw - 8, ph - 14), 1)
            for ry in range(py + 18, py + ph - 20, 22):
                pygame.draw.rect(s, (215, 76, 255, 225), (px + pw // 2 - 3, ry, 6, 8))
        return s

    @staticmethod
    def _build_mid_blood_citadel() -> pygame.Surface:
        """Cột đá khổng lồ đối xứng & cờ gia tộc rách đỏ thẫm trong Đại Sảnh Ma Vương."""
        s = pygame.Surface((PIXEL_W, 220), pygame.SRCALPHA)
        for px in (48, 198, 442, 592):
            pygame.draw.rect(s, (16, 6, 14, 250), (px - 18, 0, 36, 218))
            pygame.draw.rect(s, (54, 20, 30, 240), (px - 14, 0, 6, 218))
            pygame.draw.rect(s, (198, 156, 62, 220), (px - 20, 188, 40, 6))
            pygame.draw.rect(s, (198, 156, 62, 220), (px - 20, 34, 40, 5))
            # Cờ đỏ rách treo dọc cột
            pygame.draw.polygon(s, (148, 18, 34, 230), [(px - 9, 42), (px + 9, 42), (px + 9, 132), (px + 1, 118), (px - 9, 136)])
            pygame.draw.line(s, (228, 182, 72, 200), (px - 6, 46), (px - 6, 118), 1)
        return s

    # --- 5 DẢI SÀN ĐẤU RIÊNG BIỆT (FLOOR TILES — 64px TILEABLE) ---
    @staticmethod
    def _build_floor_bamboo() -> pygame.Surface:
        """Màn 1 (BAMBOO_RAIN): Đất rêu ẩm pha đá cuội xanh sẫm & vũng nước bóng."""
        w, h = 64, PIXEL_H - GROUND_Y
        s = pygame.Surface((w, h))
        s.fill((16, 28, 26))
        pygame.draw.rect(s, (34, 78, 58), (0, 0, w, 4))
        pygame.draw.rect(s, (62, 132, 92), (0, 0, w, 2))
        # Vệt nước bóng ẩm mặt đất
        pygame.draw.rect(s, (78, 168, 178), (12, 1, 18, 2))
        pygame.draw.rect(s, (78, 168, 178), (44, 2, 14, 1))
        # Đá cuội xanh sẫm & rêu
        for rx, ry, rw, rh, col in ((4, 8, 14, 8, (26, 48, 46)), (24, 10, 18, 9, (22, 42, 42)), (48, 7, 14, 8, (30, 56, 50)), (10, 22, 20, 10, (20, 36, 36)), (38, 24, 18, 9, (24, 44, 44))):
            pygame.draw.ellipse(s, col, (rx, ry, rw, rh))
            pygame.draw.line(s, (48, 92, 76), (rx + 3, ry + 1), (rx + rw - 4, ry + 1), 1)
        return s

    @staticmethod
    def _build_floor_mist_village() -> pygame.Surface:
        """Màn 2 (MIST_VILLAGE): Đường lát đá cuội xám cổ kính có bậc thềm gỗ & rãnh nước mưa."""
        w, h = 64, PIXEL_H - GROUND_Y
        s = pygame.Surface((w, h))
        s.fill((28, 30, 40))
        # Rãnh nước mưa bóng mờ & bậc thềm gỗ trên cùng
        pygame.draw.rect(s, (74, 54, 42), (0, 0, w, 5))
        pygame.draw.rect(s, (118, 86, 62), (0, 0, w, 2))
        pygame.draw.rect(s, (72, 118, 142), (0, 5, w, 2))
        # Đá lát cổ kính xen kẽ
        for row_i, ty in enumerate(range(9, h, 11)):
            off = 8 if row_i % 2 == 1 else 0
            for tx in range(-8, w + 8, 16):
                pygame.draw.rect(s, (48, 52, 66), (tx + off + 1, ty, 14, 9))
                pygame.draw.line(s, (78, 84, 104), (tx + off + 2, ty + 1), (tx + off + 13, ty + 1), 1)
        return s

    @staticmethod
    def _build_floor_inferno() -> pygame.Surface:
        """Màn 3 (INFERNO): Mái ngói kawara cong Nhật Bản với vệt than hồng phát sáng rực dọc mép ngói."""
        w, h = 64, PIXEL_H - GROUND_Y
        s = pygame.Surface((w, h))
        s.fill((18, 14, 24))
        pygame.draw.rect(s, (68, 66, 92), (0, 0, w, 4))
        pygame.draw.rect(s, (255, 102, 38), (0, 0, w, 2))
        for tx in range(0, w, 16):
            pygame.draw.rect(s, (34, 34, 52), (tx + 1, 5, 14, 10))
            pygame.draw.rect(s, (58, 58, 84), (tx + 2, 6, 12, 3))
            pygame.draw.circle(s, (88, 88, 118), (tx + 8, 12), 4)
            pygame.draw.circle(s, (24, 22, 36), (tx + 8, 12), 2)
            # Vệt than hồng dọc mép ngói
            pygame.draw.rect(s, (255, 146, 48), (tx + 3, 2, 6, 2))
        for ty in range(20, h, 10):
            pygame.draw.line(s, (28, 22, 38), (0, ty), (w, ty), 1)
            off = 8 if (ty // 10) % 2 == 0 else 0
            for tx in range(off, w, 16):
                pygame.draw.line(s, (28, 22, 38), (tx, ty), (tx, ty + 10), 1)
        return s

    @staticmethod
    def _build_floor_abyss() -> pygame.Surface:
        """Màn 4 (ABYSS): Đá đen obsidian nứt nẻ với các khe dung nham tím-đỏ."""
        w, h = 64, PIXEL_H - GROUND_Y
        s = pygame.Surface((w, h))
        s.fill((14, 8, 24))
        pygame.draw.rect(s, (42, 22, 68), (0, 0, w, 4))
        pygame.draw.rect(s, (186, 52, 228), (0, 0, w, 1))
        # Khối obsidian sắc cạnh
        for bx, by, bw, bh in ((2, 6, 28, 16), (34, 6, 28, 16), (14, 26, 36, 18)):
            pygame.draw.rect(s, (26, 14, 42), (bx, by, bw, bh))
            pygame.draw.rect(s, (48, 26, 76), (bx, by, bw, 2))
        # Khe nứt dung nham tím-đỏ
        pygame.draw.lines(s, (220, 48, 118), False, [(10, 4), (16, 16), (12, 30), (22, 46)], 2)
        pygame.draw.lines(s, (255, 118, 215), False, [(46, 4), (40, 18), (48, 34), (42, 50)], 2)
        return s

    @staticmethod
    def _build_floor_blood_citadel() -> pygame.Surface:
        """Màn 5 (BLOOD_CITADEL): Sàn đá cẩm thạch đen-đỏ nạm viền vàng đồng & thảm đỏ rách nát."""
        w, h = 64, PIXEL_H - GROUND_Y
        s = pygame.Surface((w, h))
        s.fill((18, 8, 14))
        # Thảm đỏ hoàng gia rách nát + viền vàng đồng trên mặt sàn
        pygame.draw.rect(s, (152, 18, 32), (0, 0, w, 5))
        pygame.draw.rect(s, (218, 178, 68), (0, 0, w, 1))
        pygame.draw.rect(s, (218, 178, 68), (0, 5, w, 1))
        # Mảng rách trên thảm
        pygame.draw.polygon(s, (24, 10, 18), [(26, 2), (34, 2), (31, 5)])
        # Đá cẩm thạch đen-đỏ nạm chỉ vàng đồng
        for tx in range(0, w, 32):
            pygame.draw.rect(s, (30, 12, 20), (tx + 1, 8, 30, 20))
            pygame.draw.rect(s, (124, 92, 42), (tx + 1, 8, 30, 20), 1)
            pygame.draw.line(s, (86, 20, 34), (tx + 4, 12), (tx + 24, 24), 1)
        return s

    def update(self, dt: float):
        for e in self.embers:
            e[0] += e[2] * dt
            e[1] += e[3] * dt
            if e[1] < -6 or e[0] < -6:
                e[0] = random.uniform(0, PIXEL_W)
                e[1] = float(PIXEL_H + random.uniform(0, 20))
        for rd in self.raindrops:
            rd[0] -= rd[2] * 0.22 * dt
            rd[1] += rd[2] * dt
            if rd[1] > GROUND_Y:
                rd[0] = random.uniform(0, PIXEL_W + 40)
                rd[1] = random.uniform(-30, -4)
        for rs in self.rain_splashes:
            rs[1] += dt * 2.4
            if rs[1] >= 1.0:
                rs[0] = random.uniform(10, PIXEL_W - 10)
                rs[1] = 0.0
        for ff in self.fireflies:
            ff[3] += ff[4] * dt
            ff[0] = (ff[0] + (ff[2] + math.cos(ff[3]) * 12.0) * dt) % PIXEL_W
            ff[1] = max(60.0, min(GROUND_Y - 10.0, ff[1] + math.sin(ff[3] * 1.3) * 14.0 * dt))
        for lf in self.leaves:
            lf[4] += dt * 2.6
            lf[0] += (lf[2] + math.sin(lf[4]) * 14.0) * dt
            lf[1] += lf[3] * dt
            if lf[1] > GROUND_Y + 8 or lf[0] < -16:
                lf[0] = random.uniform(40, PIXEL_W + 40)
                lf[1] = random.uniform(-20, -4)
        for sk in self.sakura:
            sk[4] += dt * 2.2
            sk[0] += (sk[2] + math.sin(sk[4]) * 16.0) * dt
            sk[1] += sk[3] * dt
            if sk[1] > GROUND_Y + 8 or sk[0] < -16:
                sk[0] = random.uniform(40, PIXEL_W + 50)
                sk[1] = random.uniform(-24, -4)
        for lt in self.sky_lanterns:
            lt[3] += dt * 1.4
            lt[1] -= lt[2] * dt
            lt[0] = (lt[0] + math.sin(lt[3]) * 5.0 * dt) % PIXEL_W
            if lt[1] < -18:
                lt[0] = random.uniform(20, PIXEL_W - 20)
                lt[1] = float(GROUND_Y - random.uniform(12, 36))
        for wp in self.abyss_wisps:
            wp[3] += dt * 3.0
            wp[1] -= wp[2] * dt
            wp[0] = (wp[0] + math.sin(wp[3]) * 18.0 * dt) % PIXEL_W
            if wp[1] < 12:
                wp[0] = random.uniform(0, PIXEL_W)
                wp[1] = float(GROUND_Y + random.uniform(0, 12))
        for bk in self.fg_bokeh:
            bk[4] += dt * 1.8
            bk[0] = (bk[0] + (bk[2] + math.sin(bk[4]) * 8.0) * dt) % PIXEL_W
            bk[1] = (bk[1] + (bk[3] + math.cos(bk[4]) * 5.0) * dt) % (GROUND_Y + 20)
        for sp in self.smoke_puffs:
            sp[1] -= sp[2] * dt
            sp[0] += math.sin(sp[1] * 0.08) * 10.0 * dt
            if sp[1] < 10:
                sp[0] = random.choice((110, 355, 550)) + random.uniform(-14, 14)
                sp[1] = random.uniform(155, 195)
        self._abyss_bolt_t -= dt
        if self._abyss_bolt_t <= 0:
            self._abyss_bolt_t = random.uniform(1.6, 3.4)
            bx = random.uniform(60, PIXEL_W - 60)
            self._abyss_bolt_pts = _gen_lightning((bx, 18.0), (bx + random.uniform(-32, 32), float(GROUND_Y - 40)), segs=7, jitter=12.0)

    def draw(self, surface: pygame.Surface, theme: str, camera_x: float, anim_time: float):
        sky = self.skies.get(theme, self.skies["INFERNO"])
        surface.blit(sky, (0, 0))

        # 0. Quầng trăng nhịp thở mềm mại & mây đêm trôi chậm
        mx_m, my_m, mcol, mrad = self._moon_pos.get(theme, (470, 92, (255, 148, 56), 90))
        pulse_m = 0.34 + 0.16 * math.sin(anim_time * 1.9)
        _PixelGlow.circle(surface, mx_m, my_m, int(mrad * (0.95 + 0.08 * math.sin(anim_time * 1.5))), mcol, pulse_m)

        # Cực quang Ma Giới uốn lượn mềm mại ở Màn 4 (ABYSS)
        if theme == "ABYSS":
            for band_i, bcol in enumerate(((165, 52, 238), (94, 210, 255))):
                apts = []
                for ax in range(0, PIXEL_W + 32, 32):
                    ay = int(58 + band_i * 22 + math.sin(ax * 0.014 + anim_time * 1.3 + band_i * 1.7) * 16)
                    apts.append((ax, ay))
                _PixelGlow.polyline(surface, apts, bcol, width=4, intensity=0.45)

        cloud_s = self._cloud_layers.get(theme)
        if cloud_s is not None:
            cx_drift = -int(camera_x * 0.08 + anim_time * 6.5) % PIXEL_W
            surface.blit(cloud_s, (cx_drift - PIXEL_W, 18))
            surface.blit(cloud_s, (cx_drift, 18))

        # 1. Tầng hậu cảnh xa (0.20x Parallax)
        far_s = self.far_layers.get(theme, self.far_layers["INFERNO"])
        fx = -int(camera_x * 0.20) % PIXEL_W
        surface.blit(far_s, (fx - PIXEL_W, GROUND_Y - 208))
        surface.blit(far_s, (fx, GROUND_Y - 208))

        # Đèn trời ấm áp bay lơ lửng xa ở Màn 2 (MIST_VILLAGE)
        if theme == "MIST_VILLAGE":
            for lx, ly, _lspd, lph, lsc in self.sky_lanterns:
                ix = int((lx - camera_x * 0.28) % PIXEL_W)
                iy = int(ly)
                lw = max(4, int(5 * lsc))
                lh = max(5, int(7 * lsc))
                _PixelGlow.circle(surface, ix, iy, int(13 * lsc), (255, 168, 72), 0.58 + 0.14 * math.sin(anim_time * 4.0 + lph))
                pygame.draw.rect(surface, (255, 196, 102), (ix - lw // 2, iy - lh // 2, lw, lh), border_radius=1)
                pygame.draw.rect(surface, (255, 242, 200), (ix - 1, iy, 2, 2))

        # Tia sét xa có hào quang mềm ở Màn 4 (ABYSS)
        if theme == "ABYSS" and self._abyss_bolt_t > 1.25 and len(self._abyss_bolt_pts) >= 2:
            _PixelGlow.polyline(surface, self._abyss_bolt_pts, (215, 96, 255), width=3, intensity=1.1)

        # Ánh sáng chân trời mềm mại (Horizon Volumetric Glow)
        hg = self._horizon_glows.get(theme)
        if hg is not None:
            surface.blit(hg, (0, GROUND_Y - hg.get_height()), special_flags=pygame.BLEND_ADD)

        # Khói mờ dịu bay lên từ chùa cháy ở Màn 3 (INFERNO)
        if theme == "INFERNO":
            for sx_p, sy_p, _spd, rad in self.smoke_puffs:
                ix = int((sx_p - camera_x * 0.45) % PIXEL_W)
                surface.blit(self._smoke_sprite, (ix - 18, int(sy_p) - 18))

        # 2. Tầng hậu cảnh gần (0.45x Parallax)
        mid_s = self.mid_layers.get(theme, self.mid_layers["INFERNO"])
        mx = -int(camera_x * 0.45) % PIXEL_W
        surface.blit(mid_s, (mx - PIXEL_W, GROUND_Y - 210))
        surface.blit(mid_s, (mx, GROUND_Y - 210))

        # Tia nắng / ánh trăng xuyên màn sương (Volumetric God-Rays)
        rays = self._god_rays.get(theme)
        if rays is not None:
            ray_x = int(math.sin(anim_time * 0.45) * 18.0 - (camera_x * 0.12) % 90)
            surface.blit(rays, (ray_x, 0), special_flags=pygame.BLEND_ADD)

        # 3. Thời tiết & hạt khí quyển mềm mại theo từng bản đồ
        if theme == "BAMBOO_RAIN":
            mist_y = GROUND_Y - 58 + int(math.sin(anim_time * 1.1) * 4)
            surface.blit(self._mist_light, (0, mist_y))
            # Đom đóm phát sáng xanh ngọc - vàng dịu bay lượn
            for fx_p, fy_p, _vx, fph, _fs in self.fireflies:
                ix, iy = int(fx_p), int(fy_p)
                glow_i = 0.42 + 0.45 * (0.5 + 0.5 * math.sin(fph * 2.0))
                _PixelGlow.circle(surface, ix, iy, 7, (132, 255, 206), glow_i)
                pygame.draw.rect(surface, (230, 255, 236), (ix, iy, 2, 2))
            # Lá trúc bay nghiêng trong gió
            for lx, ly, _vx, _vy, lang in self.leaves:
                ix, iy = int(lx), int(ly)
                dx_l, dy_l = int(math.cos(lang) * 4), int(math.sin(lang) * 2)
                pygame.draw.line(surface, (82, 168, 128), (ix - dx_l, iy - dy_l), (ix + dx_l, iy + dy_l), 2)
            # Mưa đêm & vòng nước bắn nhẹ trên mặt đất
            for rx, ry, _spd, rlen in self.raindrops:
                ix, iy = int(rx), int(ry)
                pygame.draw.line(surface, (158, 220, 242), (ix, iy), (ix - 2, iy + rlen), 1)
            for sx_r, prog_r in self.rain_splashes:
                rw = max(2, int(prog_r * 10))
                pygame.draw.ellipse(surface, (145, 215, 236), (int(sx_r) - rw // 2, GROUND_Y - 1, rw, 2), 1)
        elif theme == "MIST_VILLAGE":
            # Hai tầng sương mù cuộn sóng êm dịu
            m1_y = GROUND_Y - 78 + int(math.sin(anim_time * 0.9) * 5)
            m2_y = GROUND_Y - 46 + int(math.cos(anim_time * 1.2) * 4)
            surface.blit(self._mist_heavy, (0, m1_y))
            surface.blit(self._mist_light, (0, m2_y))
            # Hoa anh đào bay nhẹ qua làn sương
            for sx_p, sy_p, _vx, _vy, sang, scol in self.sakura:
                ix, iy = int(sx_p), int(sy_p)
                dx_s, dy_s = int(math.cos(sang) * 3), int(math.sin(sang) * 2)
                pygame.draw.line(surface, scol, (ix - dx_s, iy - dy_s), (ix + dx_s, iy + dy_s), 2)
            for rx, ry, _spd, rlen in self.raindrops[:36]:
                ix, iy = int(rx), int(ry)
                pygame.draw.line(surface, (175, 198, 228), (ix, iy), (ix - 1, iy + rlen), 1)
        elif theme == "ABYSS":
            # Tinh linh ma giới & tàn lửa tím-cyan bay lên
            for wx, wy, _wsp, wph, wcol in self.abyss_wisps:
                ix, iy = int(wx), int(wy)
                _PixelGlow.circle(surface, ix, iy, 8, wcol, 0.55 + 0.25 * math.sin(wph))
                pygame.draw.circle(surface, COL_WHITE, (ix, iy), 1)
            for ex, ey, _vx, _vy, col in self.embers[:22]:
                pygame.draw.rect(surface, (218, 92, 255), (int(ex), int(ey), 2, 2))
        elif theme == "BLOOD_CITADEL":
            # Hoa anh đào huyết sắc & tàn tro vàng kim bay chéo đại sảnh
            for sx_p, sy_p, _vx, _vy, sang, _scol in self.sakura:
                ix, iy = int(sx_p), int(sy_p)
                dx_s, dy_s = int(math.cos(sang) * 3), int(math.sin(sang) * 2)
                pygame.draw.line(surface, (242, 78, 108), (ix - dx_s, iy - dy_s), (ix + dx_s, iy + dy_s), 2)
            for ex, ey, _vx, _vy, col in self.embers:
                ix, iy = int(ex), int(ey)
                pygame.draw.rect(surface, col, (ix, iy, 2, 2))
                if (ix + int(anim_time * 10)) % 4 == 0:
                    _PixelGlow.circle(surface, ix, iy, 6, col, 0.55)
        else:  # INFERNO
            for ex, ey, _vx, _vy, col in self.embers:
                ix, iy = int(ex), int(ey)
                pygame.draw.rect(surface, col, (ix, iy, 2, 2))
                if (ix + int(anim_time * 10)) % 4 == 0:
                    _PixelGlow.circle(surface, ix, iy, 6, col, 0.62)

        # 4. Dải sàn đấu riêng biệt cuộn đúng 1:1 theo camera_x
        floor_s = self.floor_tiles.get(theme, self.floor_tiles["INFERNO"])
        rx_off = -int(camera_x) % 64
        for x in range(rx_off - 64, PIXEL_W + 64, 64):
            surface.blit(floor_s, (x, GROUND_Y))

        # Chi tiết động trên bề mặt sàn đấu (cỏ đung đưa Màn 1, than hồng Màn 3, khe dung nham Màn 4, ánh nến Màn 5)
        if theme == "BAMBOO_RAIN":
            sway = int(round(math.sin(anim_time * 3.8) * 2.0))
            for gx in range(rx_off % 24, PIXEL_W, 24):
                pygame.draw.line(surface, (76, 168, 112), (gx, GROUND_Y), (gx + sway, GROUND_Y - 5), 1)
                pygame.draw.line(surface, (48, 122, 82), (gx + 4, GROUND_Y), (gx + 4 + sway, GROUND_Y - 4), 1)
        elif theme == "INFERNO":
            pulse_e = 0.5 + 0.5 * math.sin(anim_time * 7.5)
            col_e = (255, int(110 + 95 * pulse_e), 32)
            for gx in range(rx_off % 32, PIXEL_W, 32):
                pygame.draw.rect(surface, col_e, (gx + 4, GROUND_Y, 8, 2))
                _PixelGlow.circle(surface, gx + 8, GROUND_Y, 8, (255, 118, 34), 0.35 + 0.25 * pulse_e)
        elif theme == "ABYSS":
            pulse_l = 0.5 + 0.5 * math.sin(anim_time * 6.0)
            col_l = (int(180 + 75 * pulse_l), 36, int(140 + 95 * pulse_l))
            for gx in range(rx_off % 64, PIXEL_W, 64):
                pygame.draw.line(surface, col_l, (gx + 10, GROUND_Y + 4), (gx + 16, GROUND_Y + 18), 2)
                pygame.draw.line(surface, col_l, (gx + 46, GROUND_Y + 4), (gx + 40, GROUND_Y + 20), 2)
                _PixelGlow.circle(surface, gx + 14, GROUND_Y + 8, 10, col_l, 0.32)
        elif theme == "BLOOD_CITADEL":
            pulse_g = 0.5 + 0.5 * math.sin(anim_time * 4.2)
            for gx in range(rx_off % 64, PIXEL_W, 64):
                _PixelGlow.circle(surface, gx + 32, GROUND_Y + 2, 11, (255, 178, 72), 0.22 + 0.16 * pulse_g)

    def draw_foreground(self, surface: pygame.Surface, theme: str, camera_x: float, anim_time: float):
        """Lớp tiền cảnh tạo chiều sâu 3D mềm mại (bokeh ánh sáng 1.25x parallax + viền điện ảnh nhẹ)."""
        fg_col = {
            "BAMBOO_RAIN": (136, 255, 212),
            "MIST_VILLAGE": (255, 198, 218),
            "INFERNO": (255, 146, 54),
            "ABYSS": (205, 92, 255),
            "BLOOD_CITADEL": (255, 88, 108),
        }.get(theme, (255, 180, 120))
        for bx, by, _vx, _vy, bph, brad in self.fg_bokeh:
            ix = int((bx - camera_x * 0.25) % PIXEL_W)
            iy = int(by)
            alpha_i = 0.26 + 0.22 * (0.5 + 0.5 * math.sin(bph * 2.0 + anim_time))
            _PixelGlow.circle(surface, ix, iy, brad * 4, fg_col, alpha_i)
        vig = self._vignettes.get(theme)
        if vig is not None:
            surface.blit(vig, (0, 0))


# ==============================================================================
# 6. THỰC THỂ GAMEPLAY HI-BIT PIXEL (640x360): ĐỊA HÌNH, ĐẠN, VFX & QUÁI MA GIỚI
# ==============================================================================
class WallPillar:
    """Cột đá đền cổ / Vách đá Ma Giới hỗ trợ cơ chế Bám Tường & Nhảy Bật Tường (Wall Cling/Jump)."""

    def __init__(self, x: float, y: float, w: int, h: int):
        self.rect = pygame.Rect(int(x), int(y), int(w), int(h))

    def draw(self, surface: pygame.Surface, camera_x: float):
        sx = int(self.rect.x - camera_x)
        if sx + self.rect.w < -16 or sx > PIXEL_W + 16:
            return
        r = pygame.Rect(sx, self.rect.y, self.rect.w, self.rect.h)
        pygame.draw.rect(surface, (28, 22, 42), r)
        pygame.draw.rect(surface, (62, 54, 88), r, 1)
        # Gạch đá cổ + viền rực ánh lửa hai bên để người chơi dễ nhận diện tường bám
        for by in range(r.y + 8, r.bottom, 12):
            pygame.draw.line(surface, (46, 38, 66), (r.x + 1, by), (r.right - 2, by), 1)
        pygame.draw.line(surface, COL_CYAN, (r.x, r.y + 4), (r.x, r.bottom - 4), 1)
        pygame.draw.line(surface, COL_CYAN, (r.right - 1, r.y + 4), (r.right - 1, r.bottom - 4), 1)
        # Đầu cột mái ngói nhỏ
        pygame.draw.rect(surface, (96, 26, 44), (r.x - 3, r.y - 4, r.w + 6, 5))
        pygame.draw.rect(surface, COL_GOLD, (r.x - 2, r.y - 4, r.w + 4, 1))


class RoofPlatform:
    """Mái ngói tầng trên giúp Kenji nhảy lộn nhào & chuỗi Guillotine Boost trên cao."""

    def __init__(self, x: float, y: float, w: int):
        self.x = float(x)
        self.y = float(y)
        self.w = int(w)

    def draw(self, surface: pygame.Surface, camera_x: float):
        sx = int(self.x - camera_x)
        if sx + self.w < -16 or sx > PIXEL_W + 16:
            return
        iy = int(self.y)
        pygame.draw.rect(surface, (36, 30, 52), (sx, iy, self.w, 8))
        pygame.draw.rect(surface, (112, 30, 48), (sx - 4, iy - 2, self.w + 8, 4))
        pygame.draw.line(surface, COL_ORANGE, (sx - 3, iy - 2), (sx + self.w + 3, iy - 2), 1)
        for tx in range(sx + 6, sx + self.w - 4, 12):
            pygame.draw.rect(surface, (58, 52, 82), (tx, iy + 2, 6, 4))


class HangingProp:
    """
    Đèn lồng giấy đỏ & Cờ phướn gia tộc treo trên mái đền/cổng gỗ với vật lý con lắc (Pendulum Physics):
    - Đung đưa tự nhiên khi gió thổi hoặc khi Kenji chạy/lướt ngang qua.
    - Chém trúng đèn lồng sẽ cắt đứt dây -> rơi xuống mặt đất vỡ thành vùng lửa cháy lan đốt quái!
    """

    def __init__(self, x: float, y: float, kind: str = "LANTERN", length: float = 28.0):
        self.anchor_x = float(x)
        self.anchor_y = float(y)
        self.kind = kind  # "LANTERN" | "BANNER"
        self.length = float(length)
        self.angle = random.uniform(-0.14, 0.14)
        self.ang_vel = 0.0
        self.detached = False
        self.alive = True
        self.fx = self.anchor_x
        self.fy = self.anchor_y + self.length
        self.fvx = 0.0
        self.fvy = 0.0

    def tip_pos(self):
        if self.detached:
            return self.fx, self.fy
        return self.anchor_x + math.sin(self.angle) * self.length, self.anchor_y + math.cos(self.angle) * self.length

    def apply_wind_impulse(self, impulse: float):
        if not self.detached:
            self.ang_vel = max(-9.0, min(9.0, self.ang_vel + impulse))

    def cut_rope(self, slash_dir: int):
        if self.detached or not self.alive:
            return False
        if self.kind == "BANNER":
            # Cờ phướn lắc mạnh kịch liệt khi bị chém sượt
            self.apply_wind_impulse(slash_dir * 7.5)
            return False
        self.fx, self.fy = self.tip_pos()
        self.detached = True
        self.fvx = slash_dir * 68.0
        self.fvy = -35.0
        return True

    def update(self, dt: float, anim_time: float, player_x: float, player_y: float, player_vx: float):
        if not self.alive:
            return None
        if self.detached:
            self.fvy += GRAVITY * 0.72 * dt
            self.fx += self.fvx * dt
            self.fy += self.fvy * dt
            if self.fy >= GROUND_Y - 4:
                self.alive = False
                return ("SPAWN_FIRE", self.fx)
            return None

        # Phương trình con lắc đơn có lực cản & gió đêm nhẹ
        wind = math.sin(anim_time * 2.1 + self.anchor_x * 0.02) * 0.65
        ang_acc = -(16.5 / max(10.0, self.length * 0.1)) * math.sin(self.angle) - 2.1 * self.ang_vel + wind * 0.35
        self.ang_vel += ang_acc * dt
        self.angle = max(-1.25, min(1.25, self.angle + self.ang_vel * dt))

        # Gió lùa khi Kenji chạy / lướt bóng qua gần đèn lồng & cờ phướn
        tx, ty = self.tip_pos()
        if abs(player_x - tx) < 30.0 and abs((player_y - 22.0) - ty) < 42.0 and abs(player_vx) > 40.0:
            self.apply_wind_impulse((1.0 if player_vx > 0 else -1.0) * min(5.0, abs(player_vx) * 0.012) * dt * 18.0)
        return None

    def draw(self, surface: pygame.Surface, camera_x: float, anim_time: float):
        if not self.alive:
            return
        ax, ay = int(self.anchor_x - camera_x), int(self.anchor_y)
        tx, ty = self.tip_pos()
        ix, iy = int(tx - camera_x), int(ty)
        if ix < -36 or ix > PIXEL_W + 36:
            return
        if not self.detached:
            # Thanh xà gỗ & dây treo
            pygame.draw.rect(surface, (62, 34, 28), (ax - 5, ay - 3, 10, 4))
            pygame.draw.line(surface, (195, 168, 120), (ax, ay), (ix, iy), 1)
        if self.kind == "LANTERN":
            pulse = 0.80 + 0.20 * math.sin(anim_time * 9.0 + self.anchor_x * 0.1)
            _PixelGlow.circle(surface, ix, iy + 3, 18, COL_ORANGE, intensity=0.65 * pulse)
            pygame.draw.ellipse(surface, (196, 26, 44), (ix - 6, iy - 4, 12, 15))
            pygame.draw.ellipse(surface, (255, 118, 52), (ix - 4, iy - 2, 8, 11))
            pygame.draw.rect(surface, COL_GOLD, (ix - 4, iy - 5, 8, 2))
            pygame.draw.rect(surface, COL_GOLD, (ix - 3, iy + 10, 6, 2))
            pygame.draw.line(surface, COL_DEMON_RED, (ix, iy + 12), (ix, iy + 16), 1)
        else:
            # Cờ phướn gia tộc đung đưa 2 nếp vải
            nx = int(ax + math.sin(self.angle * 1.2) * (self.length + 18))
            ny = int(ay + math.cos(self.angle) * (self.length + 18))
            pts = [(ax - 4, ay + 2), (ax + 4, ay + 2), (nx + 5, ny), (nx, ny - 4), (nx - 5, ny)]
            pygame.draw.polygon(surface, (132, 18, 38), pts)
            pygame.draw.polygon(surface, COL_GOLD, pts, 1)
            pygame.draw.circle(surface, COL_GOLD, ((ax + nx) // 2, (ay + ny) // 2), 2)


class FireZone:
    """Vùng lửa cháy lan khi đèn lồng bị cắt đứt rơi vỡ xuống sàn đấu, gây sát thương đốt quái."""

    def __init__(self, x: float, width: float = 78.0, duration: float = 3.6):
        self.x = float(x)
        self.width = float(width)
        self.life = float(duration)
        self.max_life = float(duration)
        self.tick_cd = 0.0

    def update(self, dt: float) -> bool:
        self.life -= dt
        self.tick_cd = max(0.0, self.tick_cd - dt)
        return self.life > 0

    def can_burn(self) -> bool:
        if self.tick_cd <= 0:
            self.tick_cd = 0.42
            return True
        return False

    def draw(self, surface: pygame.Surface, camera_x: float, anim_time: float):
        sx = int(self.x - camera_x)
        half = int(self.width * 0.5)
        if sx + half < -24 or sx - half > PIXEL_W + 24:
            return
        fade = min(1.0, self.life / max(0.01, self.max_life) * 2.2)
        _PixelGlow.line(surface, (sx - half, GROUND_Y - 2), (sx + half, GROUND_Y - 2), COL_ORANGE, width=4, intensity=0.9 * fade)
        for i in range(-half + 6, half - 4, 10):
            fh = int((8 + 7 * abs(math.sin(anim_time * 15.0 + i * 0.35))) * fade)
            fx = sx + i
            pygame.draw.polygon(surface, COL_DEMON_RED, [(fx - 4, GROUND_Y), (fx, GROUND_Y - fh - 3), (fx + 4, GROUND_Y)])
            pygame.draw.polygon(surface, COL_GOLD, [(fx - 2, GROUND_Y), (fx, GROUND_Y - max(2, fh - 2)), (fx + 2, GROUND_Y)])


class WaterPuddle:
    """
    Vũng nước mưa mặt đất phản chiếu thời gian thực (Water Puddle Reflections):
    Phản chiếu hình ảnh lật ngược bán trong suốt của Kenji, Trăng Máu & luồng kiếm khí xanh cyan.
    """

    def __init__(self, x: float, w: int = 128):
        self.x = float(x)
        self.w = int(w)

    def draw(self, surface: pygame.Surface, camera_x: float, anim_time: float,
             kenji_spr: pygame.Surface, kenji_x: float, kenji_y: float, slashes: list):
        sx = int(self.x - camera_x)
        if sx + self.w < -20 or sx > PIXEL_W + 20:
            return
        py = GROUND_Y + 2
        ph = 34
        # Nền vũng nước tối bóng phản chiếu trời đêm
        puddle = pygame.Surface((self.w, ph), pygame.SRCALPHA)
        pygame.draw.ellipse(puddle, (14, 28, 46, 175), (0, 0, self.w, ph))
        pygame.draw.ellipse(puddle, (62, 130, 165, 120), (2, 1, self.w - 4, ph - 2), 1)

        # Phản chiếu ánh Trăng Máu đỏ rung rinh trên mặt nước
        moon_rx = int(self.w * 0.65 + math.sin(anim_time * 2.6 + self.x * 0.05) * 4)
        pygame.draw.ellipse(puddle, (215, 52, 74, 68), (moon_rx - 14, 6, 28, 12))
        pygame.draw.ellipse(puddle, (255, 196, 172, 58), (moon_rx - 8, 9, 16, 6))

        # Phản chiếu Kenji lật ngược bán trong suốt theo thời gian thực khi đi qua vũng nước
        rel_kx = int(kenji_x - self.x)
        if -26 <= rel_kx <= self.w + 26 and kenji_spr is not None:
            flipped = pygame.transform.flip(kenji_spr, False, True)
            flipped.set_alpha(92)
            # Độ cao trên không làm ảnh phản chiếu lùi xuống & mờ dần
            air_off = int((GROUND_Y - kenji_y) * 0.28)
            wobble = int(math.sin(anim_time * 12.0) * 1.5)
            r = flipped.get_rect(midtop=(rel_kx + wobble, max(0, air_off - 4)))
            puddle.blit(flipped, r)

        # Phản chiếu ánh sáng kiếm khí xanh cyan / lửa đỏ cam khi tung đòn gần vũng nước
        for sl in slashes:
            rel_sx = int(sl["x"] - self.x)
            if -32 <= rel_sx <= self.w + 32:
                ratio = sl["life"] / max(0.01, sl["max_life"])
                col = sl["color"]
                pygame.draw.ellipse(puddle, (*col, int(115 * ratio)), (rel_sx - 20, 4, 40, 14))

        # Gợn sóng nước rơi mưa động
        for k in range(3):
            rp = (anim_time * 1.4 + k * 0.33 + self.x * 0.01) % 1.0
            rx = int((self.w * (0.22 + k * 0.28)))
            ry = int(8 + (k % 2) * 10)
            rad_x = int(3 + rp * 12)
            rad_y = max(1, int(rad_x * 0.32))
            pygame.draw.ellipse(puddle, (145, 225, 245, int(115 * (1.0 - rp))), (rx - rad_x, ry - rad_y, rad_x * 2, rad_y * 2), 1)

        surface.blit(puddle, (sx, py))


class RagdollCorpse:
    """
    Phản hồi vật lý kẻ địch bị hạ gục (Directional Knockback & Ragdoll):
    Bay văng theo đúng góc chém (hất lên trời hoặc trượt dài trên đất) kèm vệt tàn tro trước khi tan biến.
    """

    def __init__(self, spr: pygame.Surface, x: float, y: float, vx: float, vy: float):
        self.base_spr = spr.copy()
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.angle = 0.0
        self.ang_vel = (-540.0 if vx >= 0 else 540.0) if abs(vy) > 120.0 else (-220.0 if vx >= 0 else 220.0)
        self.life = 1.15
        self.max_life = 1.15
        self.ash_cd = 0.0

    def update(self, dt: float, vfx: "PixelVFX") -> bool:
        self.life -= dt
        if self.life <= 0:
            return False
        self.vy += GRAVITY * 0.92 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += self.ang_vel * dt
        if self.y >= GROUND_Y:
            self.y = float(GROUND_Y)
            if abs(self.vy) > 95.0:
                self.vy = -abs(self.vy) * 0.34
                self.vx *= 0.76
                self.ang_vel *= 0.65
            else:
                self.vy = 0.0
                self.vx *= max(0.0, 1.0 - 5.2 * dt)
                self.ang_vel *= max(0.0, 1.0 - 7.0 * dt)
        self.ash_cd -= dt
        if self.ash_cd <= 0:
            self.ash_cd = 0.045
            vfx.add_pixel_explosion(self.x, self.y - 12, (COL_GRAY, COL_ORANGE, COL_DEMON_RED), 2)
        return True

    def draw(self, surface: pygame.Surface, camera_x: float):
        sx, sy = int(self.x - camera_x), int(self.y)
        if sx < -80 or sx > PIXEL_W + 80:
            return
        alpha = max(0, min(230, int(230 * (self.life / self.max_life))))
        rot = pygame.transform.rotate(self.base_spr, self.angle)
        rot.set_alpha(alpha)
        surface.blit(rot, rot.get_rect(center=(sx, sy - 14)))


class ToriiShrine:
    """
    Cổng Đền Hồi Phục (Torii Shrine Checkpoint) đặt giữa mỗi bản đồ:
    Đứng dưới cổng 1.5 giây để hồi phục 50% HP/Chakra và lưu điểm hồi sinh (Checkpoint).
    """

    CHARGE_DURATION = 1.5

    def __init__(self, x: float):
        self.x = float(x)
        self.activated = False
        self.charge_t = 0.0

    def update(self, dt: float, player_x: float, player_y: float) -> bool:
        if self.activated:
            return False
        if abs(player_x - self.x) <= 36.0 and abs(player_y - GROUND_Y) <= 18.0:
            self.charge_t = min(self.CHARGE_DURATION, self.charge_t + dt)
            if self.charge_t >= self.CHARGE_DURATION:
                self.activated = True
                return True
        else:
            self.charge_t = max(0.0, self.charge_t - dt * 1.8)
        return False

    def draw(self, surface: pygame.Surface, camera_x: float, anim_time: float):
        sx = int(self.x - camera_x)
        if sx < -80 or sx > PIXEL_W + 80:
            return
        gy = GROUND_Y
        pulse = 0.75 + 0.25 * math.sin(anim_time * 4.5)
        glow_col = COL_GREEN if self.activated else COL_GOLD
        _PixelGlow.circle(surface, sx, gy - 44, 46, glow_col, intensity=0.45 * pulse)

        # Hai cột đỏ son Torii
        vermilion = (196, 36, 48) if not self.activated else (66, 210, 148)
        dark_base = (24, 18, 32)
        pygame.draw.rect(surface, vermilion, (sx - 26, gy - 82, 7, 82))
        pygame.draw.rect(surface, vermilion, (sx + 19, gy - 82, 7, 82))
        pygame.draw.rect(surface, dark_base, (sx - 28, gy - 14, 11, 14))
        pygame.draw.rect(surface, dark_base, (sx + 17, gy - 14, 11, 14))

        # Thanh ngang dưới (Nuki) & Mái cong trên cùng (Kasagi)
        pygame.draw.rect(surface, vermilion, (sx - 34, gy - 68, 68, 6))
        pygame.draw.rect(surface, vermilion, (sx - 40, gy - 84, 80, 7))
        pygame.draw.polygon(surface, (20, 14, 28), [(sx - 44, gy - 86), (sx + 44, gy - 86), (sx + 38, gy - 81), (sx - 38, gy - 81)])
        # Tấm biển vàng giữa cổng & dây bùa Shimenawa
        pygame.draw.rect(surface, COL_GOLD, (sx - 5, gy - 78, 10, 12))
        pygame.draw.rect(surface, (24, 16, 32), (sx - 3, gy - 76, 6, 8))

        # Vòng nạp năng lượng 1.5s khi đứng dưới cổng đền
        if not self.activated and self.charge_t > 0.02:
            prog = self.charge_t / self.CHARGE_DURATION
            bw = 54
            bx, by = sx - bw // 2, gy - 98
            pygame.draw.rect(surface, (14, 10, 24), (bx - 1, by - 1, bw + 2, 7))
            pygame.draw.rect(surface, COL_GREEN, (bx, by, max(2, int(bw * prog)), 5))
            _PixelGlow.circle(surface, sx, gy - 26, 28, COL_GREEN, intensity=0.55 * prog)


class HomingEnergyOrb:
    """Tia năng lượng Hypercharge bay từ quái vừa bị hạ thẳng vào lưỡi kiếm của Kenji."""

    def __init__(self, x: float, y: float, color: tuple = COL_PURPLE):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-90.0, 90.0)
        self.vy = random.uniform(-140.0, -40.0)
        self.color = color
        self.trail = [(self.x, self.y)]
        self.alive = True

    def update(self, dt: float, tx: float, ty: float) -> bool:
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 14.0:
            self.alive = False
            return True
        spd = 420.0
        self.vx += ((dx / max(1.0, dist)) * spd - self.vx) * min(1.0, 9.5 * dt)
        self.vy += ((dy / max(1.0, dist)) * spd - self.vy) * min(1.0, 9.5 * dt)
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.trail.append((self.x, self.y))
        if len(self.trail) > 6:
            self.trail.pop(0)
        return False

    def draw(self, surface: pygame.Surface, camera_x: float):
        pts = [(px - camera_x, py) for px, py in self.trail]
        if len(pts) >= 2:
            _PixelGlow.polyline(surface, pts, self.color, width=2, intensity=1.1)
        _PixelGlow.circle(surface, self.x - camera_x, self.y, 8, COL_GOLD, intensity=1.15)


class Projectile:
    """Đạn & Sóng kiếm khí trong không gian pixel 640x360 (hỗ trợ Deflect & Hyper Slash!)."""

    def __init__(self, x: float, y: float, vx: float, vy: float, kind: str, damage: int):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.kind = kind  # SHURIKEN, KUMORI_KUNAI, HYPER_WAVE, FIRE_DRAGON, LIGHTNING_BOLT, DEMON_ORB, DEFLECTED_ORB, BOSS_METEOR, BOSS_SHOCKWAVE, BOSS_BLADE
        self.damage = int(damage)
        self.angle = 0.0
        self.hit_ids = set()
        self.life = 0.85 if kind == "STAR_ORB" else (3.8 if kind in ("DEMON_ORB", "BOSS_METEOR", "BOSS_SHOCKWAVE") else 2.4)
        self.alive = True

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle += 20.0 * dt
        self.life -= dt
        if self.life <= 0 or self.x < -80 or self.x > WORLD_WIDTH + 80 or self.y > PIXEL_H + 30:
            self.alive = False

    def draw(self, surface: pygame.Surface, camera_x: float):
        ix, iy = int(self.x - camera_x), int(self.y)
        if ix < -60 or ix > PIXEL_W + 60:
            return
        d = 1 if self.vx >= 0 else -1
        if self.kind == "SHURIKEN":
            _PixelGlow.line(surface, (ix - d * 18, iy), (ix, iy), COL_CYAN, width=2, intensity=0.85)
            pts = [(ix + math.cos(self.angle + i * math.pi * 0.25) * (7 if i % 2 == 0 else 2.5),
                    iy + math.sin(self.angle + i * math.pi * 0.25) * (7 if i % 2 == 0 else 2.5)) for i in range(8)]
            pygame.draw.polygon(surface, COL_CYAN, pts)
            pygame.draw.rect(surface, COL_WHITE, (ix - 1, iy - 1, 3, 3))
        elif self.kind == "KUMORI_KUNAI":
            _PixelGlow.line(surface, (ix - d * 24, iy), (ix + d * 6, iy), COL_PURPLE, width=3, intensity=1.1)
            pygame.draw.polygon(surface, COL_WHITE, [(ix + d * 8, iy), (ix - d * 4, iy - 3), (ix - d * 4, iy + 3)])
        elif self.kind == "HYPER_WAVE":
            # Sóng kiếm xuyên giáp khổng lồ (Hyper Slash) màu tím-vàng rực rỡ!
            if d >= 0:
                _PixelGlow.arc(surface, ix - 8, iy, 54, 92, -1.05, 1.05, COL_PURPLE, width=8, intensity=1.25)
                _PixelGlow.arc(surface, ix - 4, iy, 44, 78, -0.90, 0.90, COL_GOLD, width=5, intensity=1.20)
            else:
                _PixelGlow.arc(surface, ix + 8, iy, 54, 92, math.pi - 1.05, math.pi + 1.05, COL_PURPLE, width=8, intensity=1.25)
                _PixelGlow.arc(surface, ix + 4, iy, 44, 78, math.pi - 0.90, math.pi + 0.90, COL_GOLD, width=5, intensity=1.20)
        elif self.kind == "KATANA_WAVE":
            # Sóng kiếm khí tầm xa của Katana Huyết Ảnh
            if d >= 0:
                _PixelGlow.arc(surface, ix - 4, iy, 32, 54, -1.0, 1.0, COL_CYAN, width=5, intensity=1.15)
            else:
                _PixelGlow.arc(surface, ix + 4, iy, 32, 54, math.pi - 1.0, math.pi + 1.0, COL_CYAN, width=5, intensity=1.15)
        elif self.kind == "STAR_ORB":
            # Quả cầu tinh vân vàng kim từ chiêu NGŨ TINH BỘC PHÁ (☆)
            _PixelGlow.circle(surface, ix, iy, 18, COL_GOLD, intensity=1.2)
            _PixelGlow.circle(surface, ix, iy, 10, COL_PURPLE, intensity=0.9)
            pts = [(ix + math.cos(self.angle + i * math.pi * 0.2) * (9 if i % 2 == 0 else 4),
                    iy + math.sin(self.angle + i * math.pi * 0.2) * (9 if i % 2 == 0 else 4)) for i in range(10)]
            pygame.draw.polygon(surface, COL_GOLD, pts)
            pygame.draw.circle(surface, COL_WHITE, (ix, iy), 3)
        elif self.kind == "X_SLASH_WAVE":
            # Hai vệt chém kiếm khí khổng lồ đan chéo hình chữ X (SONG ĐAO TUYỆT SÁT)
            _PixelGlow.line(surface, (ix - 34, iy - 34), (ix + 34, iy + 34), COL_CYAN, width=7, intensity=1.25)
            _PixelGlow.line(surface, (ix - 34, iy + 34), (ix + 34, iy - 34), COL_GOLD, width=7, intensity=1.25)
            _PixelGlow.line(surface, (ix - 28, iy - 28), (ix + 28, iy + 28), COL_WHITE, width=2, intensity=1.2)
            _PixelGlow.line(surface, (ix - 28, iy + 28), (ix + 28, iy - 28), COL_WHITE, width=2, intensity=1.2)
            _PixelGlow.circle(surface, ix, iy, 18, COL_GOLD, intensity=0.95)
        elif self.kind == "FIRE_DRAGON":
            for k in range(3, 0, -1):
                _PixelGlow.circle(surface, ix - d * k * 10, iy + math.sin(self.angle + k) * 3, 14 - k * 2, COL_ORANGE, 0.8)
            _PixelGlow.circle(surface, ix, iy, 22, COL_DEMON_RED, 1.2)
            _PixelGlow.circle(surface, ix + d * 2, iy, 12, COL_GOLD, 1.15)
        elif self.kind == "LIGHTNING_BOLT":
            pts = _gen_lightning((ix - d * 46, iy), (ix + d * 10, iy), segs=5, jitter=6.0)
            _PixelGlow.polyline(surface, pts, COL_CYAN, width=4, intensity=1.2)
        elif self.kind == "DEMON_ORB":
            _PixelGlow.circle(surface, ix, iy, 14, COL_PURPLE, 1.1)
            pygame.draw.circle(surface, COL_DEMON_RED, (ix, iy), 6)
            pygame.draw.circle(surface, COL_WHITE, (ix, iy), 2)
        elif self.kind == "DEFLECTED_ORB":
            _PixelGlow.circle(surface, ix, iy, 16, COL_CYAN, 1.2)
            pygame.draw.circle(surface, COL_GOLD, (ix, iy), 6)
            pygame.draw.circle(surface, COL_WHITE, (ix, iy), 3)
        elif self.kind == "BOSS_METEOR":
            _PixelGlow.line(surface, (ix - self.vx * 0.08, iy - self.vy * 0.08), (ix, iy), COL_ORANGE, width=6, intensity=1.15)
            _PixelGlow.circle(surface, ix, iy, 18, COL_DEMON_RED, 1.2)
            pygame.draw.circle(surface, COL_GOLD, (ix, iy), 7)
        elif self.kind == "BOSS_SHOCKWAVE":
            # Sóng địa chấn dung nham lướt sát mái đền từ cú đấm của Ma Vương
            _PixelGlow.line(surface, (ix, GROUND_Y), (ix, GROUND_Y - 34), COL_DEMON_RED, width=6, intensity=1.2)
            _PixelGlow.circle(surface, ix, GROUND_Y - 6, 18, COL_ORANGE, 1.1)
            pygame.draw.polygon(surface, COL_GOLD, [(ix - 7, GROUND_Y), (ix, GROUND_Y - 26), (ix + 7, GROUND_Y)])
        elif self.kind == "BOSS_BLADE":
            if d < 0:
                _PixelGlow.arc(surface, ix + 6, iy, 46, 72, math.pi * 0.65, math.pi * 1.35, COL_DEMON_RED, width=7, intensity=1.2)
            else:
                _PixelGlow.arc(surface, ix - 6, iy, 46, 72, -0.9, 0.9, COL_DEMON_RED, width=7, intensity=1.2)


class PixelVFX:
    """Hệ thống hiệu ứng Hi-Bit Pixel Art (640x360): Slash, Guillotine Shockwaves, Curved Sparks, Nổ Pixel & Nứt Dung Nham."""

    def __init__(self):
        self.slashes = []       # {"x", "y", "facing", "color", "r", "life", "max_life", "spin"}
        self.shockwaves = []    # {"x", "y", "max_r", "color", "style", "life", "max_life"}
        self.sparks = []        # Tia lửa cong (Curved Sparks)
        self.pixels = []        # Mảnh nổ pixel 16-bit vuông sắc nét
        self.afterimages = []   # Tàn ảnh (Kenji / Kumori)
        self.lava_cracks = []   # Vết nứt dung nham phát sáng
        self.lightning_pillars = []  # Cột sét giáng xuống từ Trọng Kiếm Lôi Thần
        self.chain_arcs = []    # Tia sét lan truyền giữa nhiều quái (Lôi Thần Giáng Thế ∨)
        self.floats = []        # Chữ thông báo nổi (vẽ sắc nét ở lớp 1280x720)
        self.flash_col = None
        self.flash_timer = 0.0
        self.flash_dur = 0.20

    def clear(self):
        self.slashes.clear()
        self.shockwaves.clear()
        self.sparks.clear()
        self.pixels.clear()
        self.afterimages.clear()
        self.lava_cracks.clear()
        self.lightning_pillars.clear()
        self.chain_arcs.clear()
        self.floats.clear()
        self.flash_timer = 0.0

    def screen_flash(self, color: tuple, dur: float = 0.16):
        self.flash_col = color
        self.flash_timer = dur
        self.flash_dur = max(0.01, dur)

    def add_slash(self, x: float, y: float, facing: int, color: tuple = COL_CYAN, r: int = 34, spin: bool = False):
        if len(self.slashes) >= 12:
            self.slashes = self.slashes[-8:]
        self.slashes.append({"x": float(x), "y": float(y), "facing": facing, "color": color, "r": r, "life": 0.22, "max_life": 0.22, "spin": spin})

    def add_shockwave(self, x: float, y: float, max_r: int = 64, color: tuple = COL_CYAN, style: str = "RING", dur: float = 0.34):
        if len(self.shockwaves) >= 16:
            self.shockwaves = self.shockwaves[-10:]
        self.shockwaves.append({"x": float(x), "y": float(y), "max_r": max_r, "color": color, "style": style, "life": dur, "max_life": dur})

    def add_curved_sparks(self, x: float, y: float, color: tuple = COL_GOLD, count: int = 10, speed: float = 180.0):
        if len(self.sparks) > 85:
            self.sparks = self.sparks[-55:]
        for _ in range(count):
            a = random.uniform(0, math.tau)
            sp = random.uniform(0.55, 1.25) * speed
            life = random.uniform(0.24, 0.52)
            self.sparks.append({
                "x": float(x), "y": float(y), "vx": math.cos(a) * sp, "vy": math.sin(a) * sp - 45.0,
                "omega": random.choice((-1.0, 1.0)) * random.uniform(3.0, 7.0),
                "color": color, "life": life, "max_life": life, "trail": [(float(x), float(y))],
            })

    def add_pixel_explosion(self, x: float, y: float, colors: tuple = (COL_DEMON_RED, COL_ORANGE, COL_GOLD, COL_WHITE), count: int = 18):
        if len(self.pixels) > 160:
            self.pixels = self.pixels[-110:]
        for _ in range(count):
            a = random.uniform(0, math.tau)
            sp = random.uniform(55.0, 210.0)
            self.pixels.append({
                "x": float(x), "y": float(y), "vx": math.cos(a) * sp, "vy": math.sin(a) * sp - 55.0,
                "size": random.randint(2, 4), "color": random.choice(colors),
                "life": random.uniform(0.26, 0.62), "grav": 460.0,
            })

    def add_afterimage(self, spr: pygame.Surface, x: float, y: float, tint: tuple = COL_CYAN, life: float = 0.24):
        if spr is None:
            return
        t = spr.copy()
        t.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
        self.afterimages.append({"spr": t, "x": float(x), "y": float(y), "life": life, "max_life": life})
        if len(self.afterimages) > 10:
            self.afterimages.pop(0)

    def add_lava_crack(self, cx: float, dur: float = 2.0):
        branches = []
        for i in range(6):
            side = -1 if i % 2 == 0 else 1
            pts = [(cx + random.uniform(-6, 6), float(GROUND_Y) + 1)]
            for s in range(1, 5):
                pts.append((cx + side * s * random.uniform(14, 24), min(PIXEL_H - 4, GROUND_Y + 2 + s * random.uniform(4, 9))))
            branches.append(pts)
        self.lava_cracks.append({"cx": cx, "branches": branches, "life": dur, "max_life": dur})

    def add_lightning_pillar(self, cx: float, dur: float = 0.42, color: tuple = COL_CYAN):
        pts = _gen_lightning((cx, 0.0), (cx, float(GROUND_Y)), segs=9, jitter=11.0)
        self.lightning_pillars.append({"cx": float(cx), "pts": pts, "color": color, "life": dur, "max_life": dur})

    def add_chain_arc(self, p1: tuple, p2: tuple, color: tuple = COL_CYAN, dur: float = 0.42):
        pts = _gen_lightning(p1, p2, segs=7, jitter=10.0)
        self.chain_arcs.append({"pts": pts, "color": color, "life": dur, "max_life": dur})

    def add_float(self, text: str, x: float, y: float, color: tuple, big: bool = False):
        self.floats.append({"text": text, "x": float(x), "y": float(y), "vy": -48.0, "color": color, "big": big, "life": 0.95, "max_life": 0.95})

    def update(self, dt: float):
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)
        for lst in (self.slashes, self.shockwaves, self.afterimages, self.lava_cracks, self.lightning_pillars, self.chain_arcs):
            for it in lst:
                it["life"] -= dt
            lst[:] = [it for it in lst if it["life"] > 0]
        for sp in self.sparks:
            ang = sp["omega"] * dt
            ca, sa = math.cos(ang), math.sin(ang)
            sp["vx"], sp["vy"] = (sp["vx"] * ca - sp["vy"] * sa) * 0.96, (sp["vx"] * sa + sp["vy"] * ca + 140.0 * dt) * 0.96
            sp["x"] += sp["vx"] * dt
            sp["y"] += sp["vy"] * dt
            sp["trail"].append((sp["x"], sp["y"]))
            if len(sp["trail"]) > 5:
                sp["trail"].pop(0)
            sp["life"] -= dt
        self.sparks = [s for s in self.sparks if s["life"] > 0]
        for p in self.pixels:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += p["grav"] * dt
            if p["y"] >= GROUND_Y:
                p["y"] = float(GROUND_Y)
                p["vy"] = -abs(p["vy"]) * 0.35
                p["vx"] *= 0.72
            p["life"] -= dt
        self.pixels = [p for p in self.pixels if p["life"] > 0]
        for fl in self.floats:
            fl["y"] += fl["vy"] * dt
            fl["life"] -= dt
        self.floats = [f for f in self.floats if f["life"] > 0]

    def draw_pixel_layer(self, surface: pygame.Surface, camera_x: float):
        # Vết nứt dung nham phát sáng
        for lc in self.lava_cracks:
            fade = min(1.0, (lc["life"] / max(0.01, lc["max_life"])) * 1.8)
            for br in lc["branches"]:
                pts = [(p[0] - camera_x, p[1]) for p in br]
                _PixelGlow.polyline(surface, pts, COL_ORANGE, width=2, intensity=fade)
        # Cột sét giáng xuống từ Trọng Kiếm Lôi Thần
        for lp in self.lightning_pillars:
            fade = lp["life"] / max(0.01, lp["max_life"])
            pts = [(p[0] - camera_x, p[1]) for p in lp["pts"]]
            sx = lp["cx"] - camera_x
            if -60 <= sx <= PIXEL_W + 60:
                _PixelGlow.line(surface, (sx, 0), (sx, GROUND_Y), lp["color"], width=12, intensity=0.55 * fade)
                _PixelGlow.polyline(surface, pts, COL_GOLD, width=4, intensity=1.15 * fade)
                _PixelGlow.circle(surface, sx, GROUND_Y - 4, 24, lp["color"], intensity=0.9 * fade)
        # Tia sét lan truyền giữa nhiều kẻ địch (Lôi Thần Giáng Thế ∨)
        for ca in self.chain_arcs:
            fade = ca["life"] / max(0.01, ca["max_life"])
            pts = [(p[0] - camera_x, p[1]) for p in ca["pts"]]
            _PixelGlow.polyline(surface, pts, ca["color"], width=4, intensity=1.25 * fade)
            _PixelGlow.polyline(surface, pts, COL_GOLD, width=2, intensity=1.10 * fade)
        # Tàn ảnh
        for ai in self.afterimages:
            ratio = ai["life"] / max(0.01, ai["max_life"])
            ai["spr"].set_alpha(int(175 * ratio))
            r = ai["spr"].get_rect(midbottom=(int(ai["x"] - camera_x), int(ai["y"])))
            surface.blit(ai["spr"], r)
        # Vệt chém kiếm 3 lớp BLEND_ADD
        for sl in self.slashes:
            ratio = sl["life"] / max(0.01, sl["max_life"])
            sx, sy = sl["x"] - camera_x, sl["y"]
            if sl["spin"]:
                pygame.draw.circle(surface, sl["color"], (int(sx), int(sy)), int(sl["r"]), 2)
                _PixelGlow.circle(surface, sx, sy, sl["r"], sl["color"], intensity=ratio * 0.95)
            else:
                if sl["facing"] >= 0:
                    _PixelGlow.arc(surface, sx, sy, sl["r"] * 2, int(sl["r"] * 1.7), -1.1, 1.1, sl["color"], width=6, intensity=ratio * 1.2)
                else:
                    _PixelGlow.arc(surface, sx, sy, sl["r"] * 2, int(sl["r"] * 1.7), math.pi - 1.1, math.pi + 1.1, sl["color"], width=6, intensity=ratio * 1.2)
        # Sóng xung kích (Guillotine Boost / Parry / Boss Slam)
        for sw in self.shockwaves:
            prog = 1.0 - sw["life"] / max(0.01, sw["max_life"])
            rad = int(8 + (sw["max_r"] - 8) * (1.0 - (1.0 - prog) ** 2.4))
            fade = max(0.0, 1.0 - prog)
            sx, sy = int(sw["x"] - camera_x), int(sw["y"])
            if sw["style"] == "GROUND":
                rx, ry = max(8, rad), max(3, int(rad * 0.28))
                pygame.draw.ellipse(surface, sw["color"], (sx - rx, sy - ry, rx * 2, ry * 2), max(1, int(3 * fade + 1)))
            else:
                pygame.draw.circle(surface, sw["color"], (sx, sy), max(4, rad), max(1, int(3 * fade + 1)))
                if rad > 10:
                    pygame.draw.circle(surface, COL_WHITE, (sx, sy), max(2, rad - 5), 1)
            _PixelGlow.circle(surface, sx, sy, max(6, rad * 0.5), sw["color"], intensity=fade * 0.45)
        # Tia lửa quỹ đạo cong (Curved Sparks)
        for sp in self.sparks:
            ratio = sp["life"] / max(0.01, sp["max_life"])
            pts = [(px - camera_x, py) for px, py in sp["trail"]]
            if len(pts) >= 2:
                _PixelGlow.polyline(surface, pts, sp["color"], width=2, intensity=ratio * 1.1)
        # Mảnh nổ pixel vuông 16-bit
        for p in self.pixels:
            ix, iy = int(p["x"] - camera_x), int(p["y"])
            if -8 <= ix <= PIXEL_W + 8:
                pygame.draw.rect(surface, p["color"], (ix, iy, p["size"], p["size"]))
        # Chớp màn hình pixel
        if self.flash_timer > 0 and self.flash_col is not None:
            a = int(95 * (self.flash_timer / self.flash_dur))
            ov = pygame.Surface((PIXEL_W, PIXEL_H), pygame.SRCALPHA)
            ov.fill((*self.flash_col, max(0, min(140, a))))
            surface.blit(ov, (0, 0))

    def draw_floats_hd(self, screen: pygame.Surface, font_sm: pygame.font.Font, font_big: pygame.font.Font, camera_x: float):
        """Vẽ chữ nổi sắc nét trên độ phân giải 1280x720 (tọa độ quy đổi x2 từ không gian pixel)."""
        for fl in self.floats:
            sx = int((fl["x"] - camera_x) * PIXEL_SCALE)
            sy = int(fl["y"] * PIXEL_SCALE)
            if -120 <= sx <= SCREEN_WIDTH + 120:
                _draw_text_shadow(screen, fl["text"], font_big if fl["big"] else font_sm, fl["color"], sx, sy, center=True)


class DemonEnemy:
    """
    Hệ thống Quái Vật Ma Giới & Boss Khổng Lồ chuẩn Ninja Gaiden: Ragebound:
    - SKELETON: Quỷ Xương Cầm Kiếm lao nhanh theo bầy đàn.
    - TENGU: Quỷ Bay Có Cánh bay lượn trên không (mồi hoàn hảo cho Guillotine Boost!).
    - WARLOCK: Quỷ Pháp Sư Hắc Ám bắn cầu năng lượng tím có thể bị chém phản (Deflect!).
    - ARMORED_ONI: Võ Sĩ Quỷ Giáp Sắt cầm chùy khổng lồ (phá giáp 1 nhát bằng Hypercharge!).
    - DEMON_LORD: Boss Cuối Màn Khổng Lồ chiếm 1/3 màn hình, 3 tầng máu, Đấm Rung Đất & Mưa Thiên Thạch!
    """

    def __init__(self, kind: str, x: float, difficulty: str = "NORMAL", hypercharged: bool = False, wave_scale: float = 1.0):
        self.kind = kind
        self.is_boss = (kind in BOSS_KINDS)
        self.hypercharged = hypercharged and (not self.is_boss)
        diff = DIFFICULTY_CONFIGS.get(difficulty, DIFFICULTY_CONFIGS["NORMAL"])
        hp_m = diff["hp_mult"] * wave_scale
        spd_m = diff["speed_mult"]
        dmg_m = diff["dmg_mult"]
        self.atk_cd_mult = diff.get("atk_cd_mult", 1.0)

        self.x = float(x)
        self.y = float(GROUND_Y)
        self.base_fly_y = random.uniform(148.0, 212.0)
        self.facing = -1
        self.state = "ADVANCE"
        self.state_timer = 0.0
        self.hurt_timer = 0.0
        self.knockback_vx = 0.0
        self.vy = 0.0
        self.anim_t = random.uniform(0.0, 4.0)
        self.armor_intact = (kind == "ARMORED_ONI")
        self.attack_idx = 0
        self.boss_layers = 3 if kind == "DEMON_LORD" else (2 if self.is_boss else 1)

        if kind == "SKELETON":
            self.name = "Quỷ Xương Cầm Kiếm"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 40, 128.0 * spd_m, 38.0, 12, 26, 38
        elif kind == "TENGU":
            self.name = "Quỷ Bay Tengu"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 35, 118.0 * spd_m, 54.0, 14, 34, 32
            self.y = self.base_fly_y
        elif kind == "WARLOCK":
            self.name = "Pháp Sư Hắc Ám"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 52, 72.0 * spd_m, 235.0, 15, 28, 42
        elif kind == "ARMORED_ONI":
            self.name = "Võ Sĩ Quỷ Giáp Sắt"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 120, 68.0 * spd_m, 48.0, 22, 42, 52
        elif kind == "BOSS_BAMBOO":
            self.name = "THỢ SĂN HUYẾT TRÚC"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 260, 115.0 * spd_m, 145.0, 16, 54, 62
        elif kind == "BOSS_MIST":
            self.name = "QUỶ SƯ HUYỀN MỘNG"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 310, 74.0 * spd_m, 210.0, 17, 58, 72
        elif kind == "BOSS_FLAME":
            self.name = "HỎA TƯỚNG THIẾT GIÁP"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 380, 66.0 * spd_m, 130.0, 19, 68, 78
        elif kind == "BOSS_ABYSS":
            self.name = "HỘ VỆ LÔI QUỶ"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 440, 60.0 * spd_m, 155.0, 20, 78, 92
        else:  # DEMON_LORD (Giant Boss Stage 5)
            self.name = "GIANT DEMON LORD: KUROGANE"
            base_hp, self.speed, self.engage_dist, base_dmg, self.w, self.h = 540, 46.0 * spd_m, 165.0, 20, 130, 174

        self.max_hp = max(25, int(round(base_hp * hp_m)))
        self.hp = self.max_hp
        self.damage = max(8, int(round(base_dmg * dmg_m)))
        self.telegraph_kind = ""

    def center_y(self) -> float:
        return self.y - self.h * 0.5

    def is_finisher_ready(self) -> bool:
        return (self.is_boss or self.kind == "ARMORED_ONI") and self.hp > 0 and (self.state == "STUNNED" or (self.hp / max(1, self.max_hp)) < 0.22)

    def update(self, dt: float, player_x: float, player_y: float):
        """Trả về sự kiện tấn công của quái vật / Boss."""
        self.anim_t += dt
        if self.hurt_timer > 0:
            self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if abs(self.knockback_vx) > 4.0:
            self.x = max(28.0, min(WORLD_WIDTH - 40.0, self.x + self.knockback_vx * dt))
            self.knockback_vx *= max(0.0, 1.0 - 8.5 * dt)
        else:
            self.knockback_vx = 0.0

        # Trọng lực khi quái bị hất tung lên không bởi Trọng Trảm (Heavy Flame Slash)
        if self.kind not in ("TENGU", "DEMON_LORD") and (self.y < GROUND_Y or self.vy < 0.0):
            self.vy += GRAVITY * 0.92 * dt
            self.y += self.vy * dt
            if self.y >= GROUND_Y:
                self.y = float(GROUND_Y)
                self.vy = 0.0

        dx = player_x - self.x
        if abs(dx) > 12:
            self.facing = 1 if dx > 0 else -1

        if self.state == "STUNNED":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "COOLDOWN"
                self.state_timer = 0.5
            return None

        # Quỷ Bay Tengu bay lượn hình sin trên không & sà xuống
        if self.kind == "TENGU":
            target_y = self.base_fly_y + math.sin(self.anim_t * 4.2) * 26.0
            if self.state == "TELEGRAPH":
                target_y = max(130.0, player_y - 42.0)
            self.y += (target_y - self.y) * min(1.0, 5.0 * dt)

        if self.state == "ADVANCE":
            des_x = player_x - self.facing * self.engage_dist
            if abs(self.x - des_x) > 12.0:
                step = self.speed * dt
                self.x += step if des_x > self.x else -step
            else:
                self.state = "COOLDOWN"
                self.state_timer = (0.28 if self.kind == "SKELETON" else 0.45) * self.atk_cd_mult
        elif self.state == "COOLDOWN":
            self.state_timer -= dt
            if abs(dx) > self.engage_dist + 48 and self.kind != "DEMON_LORD":
                self.state = "ADVANCE"
                return None
            if self.state_timer <= 0:
                self.state = "TELEGRAPH"
                self.attack_idx += 1
                if self.kind == "DEMON_LORD":
                    cycle = self.attack_idx % 3
                    self.telegraph_kind = "GROUND_SLAM" if cycle == 1 else ("METEOR_RAIN" if cycle == 2 else "ORB_BARRAGE")
                    self.state_timer = (0.85 if self.hp > self.max_hp * 0.5 else 0.65) * self.atk_cd_mult
                elif self.kind == "BOSS_BAMBOO":
                    self.telegraph_kind = "BAMBOO_DASH" if (self.attack_idx % 2 == 1) else "BAMBOO_FAN"
                    self.state_timer = 0.62 * self.atk_cd_mult
                elif self.kind == "BOSS_MIST":
                    self.telegraph_kind = "MIST_ORBS" if (self.attack_idx % 2 == 1) else "MIST_LIGHTNING"
                    self.state_timer = 0.72 * self.atk_cd_mult
                elif self.kind == "BOSS_FLAME":
                    self.telegraph_kind = "FLAME_WAVE" if (self.attack_idx % 2 == 1) else "FLAME_STOMP"
                    self.state_timer = 0.75 * self.atk_cd_mult
                elif self.kind == "BOSS_ABYSS":
                    self.telegraph_kind = "ABYSS_THUNDER" if (self.attack_idx % 2 == 1) else "ABYSS_BLADES"
                    self.state_timer = 0.78 * self.atk_cd_mult
                elif self.kind == "WARLOCK":
                    self.telegraph_kind = "ORB"
                    self.state_timer = 0.72 * self.atk_cd_mult
                elif self.kind == "ARMORED_ONI":
                    self.telegraph_kind = "SMASH"
                    self.state_timer = 0.78 * self.atk_cd_mult
                else:
                    self.telegraph_kind = "MELEE"
                    self.state_timer = 0.52 * self.atk_cd_mult
        elif self.state == "TELEGRAPH":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "ATTACK"
                self.state_timer = 0.28
                if self.kind == "DEMON_LORD":
                    return f"BOSS_{self.telegraph_kind}"
                if self.kind in ("BOSS_BAMBOO", "BOSS_MIST", "BOSS_FLAME", "BOSS_ABYSS"):
                    return self.telegraph_kind
                if self.kind == "WARLOCK":
                    return "WARLOCK_ORB"
                if self.kind == "ARMORED_ONI":
                    return "ONI_SMASH"
                return "DEMON_MELEE"
        elif self.state == "ATTACK":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = "COOLDOWN"
                self.state_timer = (0.85 if self.is_boss else (0.58 if self.kind == "SKELETON" else 0.88)) * self.atk_cd_mult
        return None

    def draw(self, surface: pygame.Surface, sprites: PixelSpriteBank, camera_x: float):
        sx, sy = int(self.x - camera_x), int(self.y)
        if sx < -120 or sx > PIXEL_W + 120:
            return
        # Bóng đất
        if self.kind != "TENGU":
            pygame.draw.ellipse(surface, (10, 6, 16), (sx - self.w // 2, GROUND_Y - 3, self.w, 6))

        # Hào quang Hypercharge (Tím / Vàng rực rỡ) báo hiệu quái nạp năng lượng!
        if self.hypercharged:
            pulse = 0.75 + 0.25 * math.sin(self.anim_t * 14.0)
            _PixelGlow.circle(surface, sx, int(self.center_y()), max(20, self.h * 0.65), COL_PURPLE, intensity=0.85 * pulse)
            _PixelGlow.circle(surface, sx, int(self.center_y()), max(12, self.h * 0.36), COL_GOLD, intensity=0.70 * pulse)
            # Hạt quỹ đạo xoay quanh quái Hypercharged
            for k in range(2):
                a = self.anim_t * 7.0 + k * math.pi
                ox, oy = sx + math.cos(a) * 16, self.center_y() + math.sin(a) * 14
                pygame.draw.rect(surface, COL_GOLD, (int(ox), int(oy), 3, 3))

        # Sprite pixel theo hướng quay mặt
        f_idx = "F0" if int(self.anim_t * 7.5) % 2 == 0 else "F1"
        s_key = f"{f_idx}_L" if self.facing > 0 else f_idx
        spr = sprites.enemies[self.kind].get(s_key, sprites.enemies[self.kind]["F0"])
        if self.hurt_timer > 0:
            spr = spr.copy()
            spr.fill((255, 220, 220, 255), special_flags=pygame.BLEND_RGBA_ADD)
        rect = spr.get_rect(midbottom=(sx, sy))
        surface.blit(spr, rect)

        # Dấu hiệu cảnh báo ra đòn (Telegraph) cực rõ ràng trên phong cách pixel
        if self.state == "TELEGRAPH":
            col = COL_PURPLE if self.telegraph_kind in ("ORB", "ORB_BARRAGE") else COL_DEMON_RED
            _PixelGlow.circle(surface, sx + self.facing * (self.w // 3), int(self.center_y() - 6), 14 if self.kind != "DEMON_LORD" else 28, col, intensity=1.15)
            pygame.draw.rect(surface, COL_GOLD, (sx - 2, rect.top - 12, 4, 8))
            pygame.draw.rect(surface, COL_WHITE, (sx - 2, rect.top - 3, 4, 2))

        # Thanh máu mini cho quái thường + biểu tượng giáp sắt Oni (Boss dùng Cinema Boss Bar đáy màn hình)
        if not self.is_boss:
            bw = max(24, self.w)
            bx, by = sx - bw // 2, rect.top - 7
            pygame.draw.rect(surface, (16, 10, 22), (bx - 1, by - 1, bw + 2, 5))
            ratio = max(0.0, self.hp / float(max(1, self.max_hp)))
            bar_c = COL_GOLD if self.hypercharged else (COL_GRAY if self.armor_intact else COL_DEMON_RED)
            pygame.draw.rect(surface, bar_c, (bx, by, max(1, int(bw * ratio)), 3))


# ==============================================================================
# 7. TRÌNH PHÁT VIDEO OPENCV, INTRO ĐIỆN ẢNH & CẮT CẢNH KẾT LIỄU RAGEBOUND
# ==============================================================================
class _OpenCVVideoPlayer:
    """Đọc & phát video .mp4 bằng OpenCV giữ nguyên tỷ lệ 1280x720 đồng bộ đúng FPS gốc."""

    def __init__(self, preserve_aspect: bool = True):
        self.cap = None
        self.fps = 30.0
        self.total_frames = 0
        self.duration = 0.0
        self.frame_idx = -1
        self.current_surf = None
        self.finished = False
        self.active = False
        self.preserve_aspect = preserve_aspect
        self._canvas_rgb = np.zeros((SCREEN_HEIGHT, SCREEN_WIDTH, 3), dtype=np.uint8)

    def start(self, video_path: str) -> bool:
        self.stop()
        if not video_path or not os.path.exists(video_path):
            return False
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap or not cap.isOpened():
                if cap:
                    cap.release()
                return False
            fps = cap.get(cv2.CAP_PROP_FPS)
            self.fps = float(fps) if fps and 5.0 <= fps <= 120.0 else 30.0
            self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            self.duration = (self.total_frames / self.fps) if self.total_frames > 0 else 0.0
            self.cap = cap
            self.frame_idx = -1
            self.finished = False
            self.active = True
            self._read_next()
            return self.current_surf is not None
        except Exception:
            self.stop()
            return False

    def _fit_frame_rgb(self, bgr: np.ndarray) -> np.ndarray:
        h, w = bgr.shape[:2]
        if w == SCREEN_WIDTH and h == SCREEN_HEIGHT:
            return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        if not self.preserve_aspect:
            return cv2.cvtColor(cv2.resize(bgr, (SCREEN_WIDTH, SCREEN_HEIGHT)), cv2.COLOR_BGR2RGB)
        sc = min(SCREEN_WIDTH / max(1.0, float(w)), SCREEN_HEIGHT / max(1.0, float(h)))
        nw, nh = max(1, min(SCREEN_WIDTH, int(round(w * sc)))), max(1, min(SCREEN_HEIGHT, int(round(h * sc))))
        rgb = cv2.cvtColor(cv2.resize(bgr, (nw, nh)), cv2.COLOR_BGR2RGB)
        if nw == SCREEN_WIDTH and nh == SCREEN_HEIGHT:
            return rgb
        self._canvas_rgb.fill(0)
        ox, oy = (SCREEN_WIDTH - nw) // 2, (SCREEN_HEIGHT - nh) // 2
        self._canvas_rgb[oy : oy + nh, ox : ox + nw] = rgb
        return self._canvas_rgb

    def _read_next(self):
        if not self.cap:
            self.finished = True
            return
        ret, frame = self.cap.read()
        if not ret or frame is None:
            self.finished = True
            return
        self.frame_idx += 1
        rgb = self._fit_frame_rgb(frame)
        self.current_surf = pygame.image.frombuffer(rgb.tobytes(), (SCREEN_WIDTH, SCREEN_HEIGHT), "RGB")

    def update(self, elapsed: float):
        if not self.active or self.finished or not self.cap:
            return
        target = int(elapsed * self.fps)
        reads = 0
        while self.frame_idx < target and not self.finished and reads < 4:
            self._read_next()
            reads += 1

    def draw(self, surface: pygame.Surface):
        if self.current_surf is not None:
            surface.blit(self.current_surf, (0, 0))

    def stop(self):
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
        self.cap = None
        self.current_surf = None
        self.active = False
        self.finished = False


class CinematicIntroPlayer:
    """
    Video Mở Đầu Điện Ảnh (STATE_INTRO):
    - Ưu tiên phát assets/videos/intro.mp4 đồng bộ FPS gốc & intro_bgm.wav/intro.mp3.
    - Dự phòng tự động 5.0s Hi-Bit Pixel Art (640x360 -> 1280x720): Đêm mưa bão Trăng Máu,
      Kenji đứng trên mái đền Nhật cổ, khăn choàng đỏ bay phấp phới, sét xanh cyan lóe lưỡi kiếm.
    - 1.5s cuối Fade-in tiêu đề "SHADOW OF THE LAST CLAN" ánh vàng đồng cổ điển.
    - Bỏ qua không chạm bằng giơ 5 ngón tay qua Webcam hoặc SPACE/ESC (Fade-to-Black 0.4s).
    """

    def __init__(self, sprites: PixelSpriteBank, font_title, font_ui, font_sm):
        self.sprites = sprites
        self.font_title = font_title
        self.font_ui = font_ui
        self.font_sm = font_sm
        self.video = _OpenCVVideoPlayer(preserve_aspect=True)
        self.px_buf = pygame.Surface((PIXEL_W, PIXEL_H))
        self.fade_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.fade_surf.fill((0, 0, 0))
        self.active = False
        self.using_video = False
        self.elapsed = 0.0
        self.duration = INTRO_FALLBACK_DURATION
        self.fading_out = False
        self.fade_elapsed = 0.0
        self._lightning = 0.0
        self._lpts = []
        self._cues = [False, False, False]
        self._rain = []
        self.ticker = self.font_ui.render(
            "Đêm Trăng Máu, cánh cổng Ma Giới mở toang...  •  Kenji bước lên mái đền cổ cháy rực, tuốt Nguyệt Ảnh Đao đối đầu Đại Ma Vương!  •  RAGEBOUND!",
            True, (236, 212, 178),
        )

    def start(self, sound_mgr=None):
        self.active = True
        self.elapsed = 0.0
        self.fading_out = False
        self.fade_elapsed = 0.0
        self._cues = [False, False, False]
        self._lightning = 0.0
        self._rain = [[random.uniform(0, PIXEL_W), random.uniform(0, PIXEL_H), random.uniform(160, 260)] for _ in range(75)]
        vid = os.path.join(VIDEO_DIR, "intro.mp4")
        if os.path.exists(vid) and self.video.start(vid):
            self.using_video = True
            self.duration = self.video.duration if self.video.duration > 0.5 else 8.0
        else:
            self.using_video = False
            self.video.stop()
            self.duration = INTRO_FALLBACK_DURATION
        if sound_mgr is not None:
            if not sound_mgr.start_intro_bgm():
                sound_mgr.play("finisher_riser", 0.75)

    def request_skip(self, sound_mgr=None):
        if not self.active or self.fading_out:
            return
        self.fading_out = True
        self.fade_elapsed = 0.0
        if sound_mgr is not None:
            sound_mgr.fadeout_music(int(INTRO_FADE_OUT_DURATION * 1000))

    def stop(self):
        self.active = False
        self.video.stop()

    def update(self, dt: float, open_palm_skip: bool = False, sound_mgr=None) -> bool:
        if not self.active:
            return True
        self.elapsed += dt
        if (not self.fading_out) and self.elapsed >= 0.50 and open_palm_skip:
            self.request_skip(sound_mgr)
        if self.using_video:
            self.video.update(self.elapsed)
            if (not self.fading_out) and self.video.finished:
                self.request_skip(sound_mgr)
        else:
            for r in self._rain:
                r[0] -= r[2] * 0.25 * dt
                r[1] += r[2] * dt
                if r[1] > PIXEL_H:
                    r[0], r[1] = random.uniform(-20, PIXEL_W + 60), random.uniform(-40, -4)
            for idx, ct in enumerate((1.05, 2.35, 3.55)):
                if not self._cues[idx] and self.elapsed >= ct:
                    self._cues[idx] = True
                    self._lightning = 0.38
                    bx = (150, 490, 410)[idx]
                    self._lpts = _gen_lightning((bx, 0), (bx + random.randint(-40, 40), 250), segs=8, jitter=18.0)
                    if sound_mgr:
                        sound_mgr.play("finisher_sheathe" if idx == 1 else "ultimate", 0.75)
            if self._lightning > 0:
                self._lightning = max(0.0, self._lightning - dt)
            if (not self.fading_out) and self.elapsed >= self.duration:
                self.request_skip(sound_mgr)
        if self.fading_out:
            self.fade_elapsed += dt
            if self.fade_elapsed >= INTRO_FADE_OUT_DURATION:
                self.stop()
                return True
        return False

    def draw(self, screen: pygame.Surface):
        if not self.active:
            return
        if self.using_video:
            screen.fill((0, 0, 0))
            self.video.draw(screen)
        else:
            p = self.px_buf
            p.fill((16, 7, 24))
            # Trăng máu khổng lồ
            pygame.draw.circle(p, (118, 16, 34), (320, 126), 88)
            pygame.draw.circle(p, (226, 46, 58), (320, 126), 68)
            # Mái đền Nhật cổ cong vút
            roof = [(0, 310), (140, 275), (320, 246), (500, 275), (640, 310), (640, 360), (0, 360)]
            pygame.draw.polygon(p, (12, 10, 20), roof)
            pygame.draw.lines(p, (78, 86, 118), False, roof[:5], 2)
            # Sấm chớp xanh cyan
            if self._lightning > 0 and len(self._lpts) >= 2:
                _PixelGlow.polyline(p, self._lpts, COL_CYAN, width=4, intensity=1.2 * (self._lightning / 0.38))
            # Kenji đứng trên đỉnh mái đền + khăn choàng đỏ bay phấp phới
            kx, ky = 320, 250
            scarf = [(kx - 4, ky - 36)]
            for seg in range(1, 9):
                scarf.append((int(kx - 4 - seg * 12), int(ky - 36 + math.sin(self.elapsed * 10.0 - seg * 0.7) * (3 + seg * 1.4))))
            pygame.draw.lines(p, COL_DEMON_RED, False, scarf, 5)
            spr = self.sprites.kenji["IDLE"]
            p.blit(spr, spr.get_rect(midbottom=(kx, ky)))
            # Lưỡi kiếm Katana phản chiếu sét xanh cyan
            blen = 18 + min(1.0, self.elapsed / 2.2) * 44
            _PixelGlow.line(p, (kx + 6, ky - 20), (kx + 6 + blen * 0.88, ky - 20 - blen * 0.45), COL_CYAN, width=2, intensity=0.95 + self._lightning)
            # Hạt mưa pixel chéo
            for rx, ry, _sp in self._rain:
                pygame.draw.line(p, (150, 210, 240), (int(rx), int(ry)), (int(rx - 3), int(ry + 10)), 1)
            # Phóng to 640x360 -> 1280x720 Nearest-Neighbor
            pygame.transform.scale(p, (SCREEN_WIDTH, SCREEN_HEIGHT), screen)
            pygame.draw.rect(screen, (6, 6, 12), (0, 0, SCREEN_WIDTH, 48))
            pygame.draw.rect(screen, (6, 6, 12), (0, SCREEN_HEIGHT - 68, SCREEN_WIDTH, 68))
            screen.blit(self.ticker, (int(SCREEN_WIDTH - self.elapsed * 210.0), SCREEN_HEIGHT - 52))

        # 1.5s cuối Fade-in tiêu đề "SHADOW OF THE LAST CLAN" ánh vàng đồng cổ điển
        rem = max(0.0, self.duration - self.elapsed)
        if rem <= INTRO_TITLE_FADE_SEC:
            pr = max(0.0, min(1.0, (INTRO_TITLE_FADE_SEC - rem) / INTRO_TITLE_FADE_SEC))
            alpha = int(255 * (1.0 - (1.0 - pr) ** 2))
            bronze = (228, 176, 86)
            sh = self.font_title.render("SHADOW OF THE LAST CLAN", True, (14, 10, 6))
            fg = self.font_title.render("SHADOW OF THE LAST CLAN", True, bronze)
            sh.set_alpha(alpha)
            fg.set_alpha(alpha)
            tx = SCREEN_WIDTH // 2 - fg.get_width() // 2
            screen.blit(sh, (tx + 3, 274))
            screen.blit(fg, (tx, 270))
            sub = self.font_ui.render("RAGEBOUND • HI-BIT PIXEL EDITION", True, (240, 214, 168))
            sub.set_alpha(alpha)
            screen.blit(sub, (SCREEN_WIDTH // 2 - sub.get_width() // 2, 344))

        # Nhắc bỏ qua không chạm góc dưới phải
        ha = int(140 + 55 * math.sin(self.elapsed * 3.0))
        ht = self.font_sm.render("Giơ 5 ngón tay hoặc nhấn SPACE để bỏ qua", True, (218, 224, 236))
        ht.set_alpha(ha)
        screen.blit(ht, (SCREEN_WIDTH - ht.get_width() - 22, SCREEN_HEIGHT - 26))

        if self.fading_out:
            self.fade_surf.set_alpha(int(255 * min(1.0, self.fade_elapsed / max(0.01, INTRO_FADE_OUT_DURATION))))
            screen.blit(self.fade_surf, (0, 0))


class RageboundCutsceneManager:
    """
    Quản lý Cắt Cảnh Khởi Chiêu 0.45s (Cut-in Persona/Ragebound) & Cắt Cảnh Kết Liễu Boss bằng Video ketlieu.mp4:
    - Cut-in 0.45s: Dải băng chéo vàng-cyan/tím lao ngang màn hình kèm mắt phát sáng & tên chiêu.
    - Boss Finisher Hybrid: Ưu tiên phát video kết liễu riêng của từng Boss từng màn
      (ketlieu_1.mp4..ketlieu_5.mp4, ketlieu_bamboo.mp4/mist/flame/abyss/demon_lord.mp4, hoặc ketlieu.mp4);
      nếu chưa có file .mp4 sẽ tự động chạy chuỗi 4 Hồi Huyết Nguyệt Hi-Bit.
    """

    BOSS_VIDEO_SLUGS = {
        "BOSS_BAMBOO": ("bamboo", 1),
        "BOSS_MIST": ("mist", 2),
        "BOSS_FLAME": ("flame", 3),
        "BOSS_ABYSS": ("abyss", 4),
        "DEMON_LORD": ("demon_lord", 5),
    }

    def __init__(self, sprites: PixelSpriteBank, font_calli, font_title, font_ui):
        self.sprites = sprites
        self.font_calli = font_calli
        self.font_title = font_title
        self.font_ui = font_ui
        self.cutin_timer = 0.0
        self.cutin_title = ""
        self.cutin_sub = ""
        self.cutin_col = COL_CYAN
        self.cutin_payload = None

        self.finisher_active = False
        self.finisher_elapsed = 0.0
        self.finisher_target = None
        self.finisher_using_video = False
        self.finisher_video_path = ""
        self.finisher_boss_label = ""
        self.finisher_skip_requested = False
        self.video = _OpenCVVideoPlayer(preserve_aspect=True)
        self._slashes_done = 0
        self._slashes = []
        self._petals = []
        self._sheathe_s = self._boom_s = False
        self.px_buf = pygame.Surface((PIXEL_W, PIXEL_H))
        self.veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)

    def clear(self):
        self.cutin_timer = 0.0
        self.cutin_payload = None
        self.finisher_active = False
        self.finisher_skip_requested = False
        self.video.stop()

    def skip_finisher(self):
        if self.finisher_active and self.finisher_elapsed >= 0.45:
            self.finisher_skip_requested = True

    def _resolve_finisher_video(self, target=None, stage_num=None) -> str:
        """Tìm video kết liễu theo thứ tự ưu tiên: riêng từng Boss/màn -> ketlieu.mp4 -> finisher_boss.mp4."""
        kind = target.kind if target is not None else ""
        slug, default_stage = self.BOSS_VIDEO_SLUGS.get(kind, (kind.lower() if kind else "boss", 0))
        s_num = int(stage_num) if (stage_num is not None and int(stage_num) > 0) else default_stage
        candidates = []
        if s_num > 0:
            candidates.extend([
                f"ketlieu_{s_num}.mp4",
                f"ketlieu_stage{s_num}.mp4",
                f"ketlieu_man{s_num}.mp4",
                f"finisher_stage{s_num}.mp4",
            ])
        if slug:
            candidates.extend([
                f"ketlieu_{slug}.mp4",
                f"finisher_{slug}.mp4",
            ])
        candidates.extend([
            "ketlieu.mp4",
            "finisher_boss.mp4",
        ])
        search_dirs = (VIDEO_DIR, BASE_DIR, os.path.join(BASE_DIR, "assets"))
        for fname in candidates:
            for d in search_dirs:
                p = os.path.join(d, fname)
                if os.path.isfile(p):
                    return p
        return ""

    def trigger_cutin(self, title: str, sub: str, color: tuple, payload: dict, sound_mgr=None):
        self.cutin_timer = TFT_CUTIN_DURATION
        self.cutin_title = title
        self.cutin_sub = sub
        self.cutin_col = color
        self.cutin_payload = payload
        if sound_mgr:
            sound_mgr.play("cutin_flash", 0.95)

    def start_finisher(self, target: DemonEnemy, sound_mgr=None, stage_num=None):
        self.finisher_active = True
        self.finisher_elapsed = 0.0
        self.finisher_target = target
        self.finisher_skip_requested = False
        self.finisher_boss_label = getattr(target, "boss_title", "") or (target.kind if target else "BOSS")
        self._slashes_done = 0
        self._slashes.clear()
        self._petals.clear()
        self._sheathe_s = self._boom_s = False
        vid = self._resolve_finisher_video(target, stage_num=stage_num)
        self.finisher_video_path = vid
        self.finisher_using_video = bool(vid) and self.video.start(vid)
        if sound_mgr:
            sound_mgr.play("finisher_riser", 0.95)

    def update(self, dt: float, sound_mgr=None):
        """Trả về (cutin_done_payload | None, finisher_done_bool)."""
        ready_payload = None
        if self.cutin_timer > 0:
            self.cutin_timer = max(0.0, self.cutin_timer - dt)
            if self.cutin_timer <= 0 and self.cutin_payload is not None:
                ready_payload = self.cutin_payload
                self.cutin_payload = None

        fin_done = False
        if self.finisher_active:
            self.finisher_elapsed += dt
            if self.finisher_skip_requested:
                self.video.stop()
                self.finisher_active = False
                self.finisher_skip_requested = False
                return ready_payload, True
            if self.finisher_using_video:
                self.video.update(self.finisher_elapsed)
                vid_dur = self.video.duration if self.video.duration > 0.5 else 8.0
                if not self._boom_s and self.finisher_elapsed >= max(1.6, vid_dur * 0.72):
                    self._boom_s = True
                    if sound_mgr:
                        sound_mgr.play("finisher_boom", 0.95)
                max_cap = min(24.0, max(9.0, vid_dur + 0.8))
                if self.video.finished or self.finisher_elapsed >= max_cap:
                    self.video.stop()
                    self.finisher_active = False
                    fin_done = True
            else:
                t = self.finisher_elapsed
                if 0.80 <= t < 1.80:
                    while self._slashes_done < 12 and t >= 0.82 + self._slashes_done * 0.075:
                        i = self._slashes_done
                        self._slashes_done += 1
                        a1 = i * (math.tau / 12.0) - math.pi * 0.5
                        a2 = a1 + math.pi * (5.0 / 6.0)
                        r = 148 if i % 2 == 0 else 128
                        p1 = (320 + math.cos(a1) * r, 190 + math.sin(a1) * r)
                        p2 = (320 + math.cos(a2) * r, 190 + math.sin(a2) * r)
                        self._slashes.append((p1, p2, COL_CYAN if i % 2 == 0 else COL_PURPLE))
                        if sound_mgr and (i % 2 == 0 or i == 11):
                            sound_mgr.play("finisher_whoosh", 0.85)
                if not self._sheathe_s and t >= 2.00:
                    self._sheathe_s = True
                    if sound_mgr:
                        sound_mgr.play("finisher_sheathe", 1.0)
                if not self._boom_s and t >= 2.60:
                    self._boom_s = True
                    if sound_mgr:
                        sound_mgr.play("finisher_boom", 1.0)
                    for i in range(140):
                        a = random.uniform(0, math.tau)
                        sp = random.uniform(90, 420)
                        self._petals.append([320.0, 190.0, math.cos(a) * sp, math.sin(a) * sp - 30, random.choice(((255, 155, 195), COL_GOLD, COL_PURPLE, COL_CYAN)), random.randint(2, 5)])
                if t >= 2.60:
                    sc = 1.0 if (t - 2.60) < 0.14 else 0.22
                    for pt in self._petals:
                        pt[0] += pt[2] * dt * sc
                        pt[1] += pt[3] * dt * sc
                        pt[2] *= 0.97
                        pt[3] = pt[3] * 0.97 + 25 * dt * sc
                if t >= TFT_FINISHER_DURATION:
                    self.finisher_active = False
                    fin_done = True
        return ready_payload, fin_done

    def draw_cutin(self, screen: pygame.Surface):
        if self.cutin_timer <= 0:
            return
        t = 1.0 - self.cutin_timer / TFT_CUTIN_DURATION
        self.veil.fill((4, 4, 12, 178))
        screen.blit(self.veil, (0, 0))
        slide = int((1.0 - min(1.0, t / 0.20)) ** 3 * -900)
        cy = SCREEN_HEIGHT // 2
        poly = [(-60 + slide, cy - 90 + 62), (SCREEN_WIDTH + 60 + slide, cy - 90 - 62), (SCREEN_WIDTH + 60 + slide, cy + 90 - 62), (-60 + slide, cy + 90 + 62)]
        pygame.draw.polygon(screen, (14, 10, 26), poly)
        pygame.draw.lines(screen, COL_GOLD, False, [poly[0], poly[1]], 8)
        pygame.draw.lines(screen, self.cutin_col, False, [poly[3], poly[2]], 8)
        # Chân dung pixel Kenji phóng to 4x cực sắc nét + mắt phát sáng rực rỡ
        hero_big = pygame.transform.scale(self.sprites.kenji["SLASH_3"], (168, 184))
        screen.blit(hero_big, (180 + slide, cy - 92))
        _PixelGlow.circle(screen, 286 + slide, cy - 42, 34, self.cutin_col, 1.2)
        _PixelGlow.line(screen, (190 + slide, cy - 38), (380 + slide, cy - 46), self.cutin_col, width=4, intensity=1.2)
        _draw_text_shadow(screen, self.cutin_title, self.font_calli, COL_GOLD, 800 + int(slide * 0.6), cy - 52, center=True)
        _draw_text_shadow(screen, self.cutin_sub, self.font_ui, self.cutin_col, 800 + int(slide * 0.6), cy + 36, center=True)
        bolts = _gen_lightning((0, cy + 52), (SCREEN_WIDTH, cy - 52), segs=12, jitter=22.0)
        _PixelGlow.polyline(screen, bolts, self.cutin_col, width=6, intensity=1.2)

    def draw_finisher(self, screen: pygame.Surface):
        if not self.finisher_active:
            return
        if self.finisher_using_video:
            screen.fill((0, 0, 0))
            self.video.draw(screen)
            vid_dur = self.video.duration if self.video.duration > 0.5 else 7.5
            # Thanh tiêu đề Boss nhỏ gọn ở mép trên & chữ Kết Liễu Hoàn Mỹ ở đoạn cuối video
            if self.finisher_boss_label:
                _draw_text_shadow(screen, f"KẾT LIỄU  •  {self.finisher_boss_label}", self.font_ui, COL_GOLD, SCREEN_WIDTH // 2, 22, center=True)
            if self.finisher_elapsed >= max(2.2, vid_dur - 2.1):
                _draw_text_shadow(screen, "KẾT LIỄU HOÀN MỸ", self.font_calli, COL_GOLD, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 115, center=True)
            if self.finisher_elapsed >= 0.45:
                _draw_text_shadow(screen, "Nhấn SPACE hoặc Click để bỏ qua", self.font_ui, (215, 220, 232), SCREEN_WIDTH - 210, SCREEN_HEIGHT - 34, center=True)
            return
        t = self.finisher_elapsed
        p = self.px_buf
        boss_kind = (self.finisher_target.kind if (self.finisher_target is not None and self.finisher_target.kind in self.sprites.enemies) else "DEMON_LORD")
        if t < 0.80:  # Hồi 1: Huyết Nguyệt & Vòng tròn ma pháp
            p.fill((16, 6, 22))
            pygame.draw.circle(p, (185, 24, 42), (320, 145), 95)
            pygame.draw.ellipse(p, COL_GOLD, (190, 232, 260, 56), 2)
            pygame.draw.ellipse(p, COL_CYAN, (220, 242, 200, 38), 2)
            spr = pygame.transform.scale(self.sprites.kenji["IDLE"], (64, 70))
            p.blit(spr, spr.get_rect(midbottom=(320, int(235 - t * 24))))
            _PixelGlow.circle(p, 320, 190, 38, COL_CYAN, 0.9)
        elif t < 1.80:  # Hồi 2: Speedlines & 12 Nhát Kiếm Ngôi Sao
            p.fill((10, 8, 22))
            for i in range(28):
                a = i * (math.tau / 28.0) + t * 2.0
                pygame.draw.line(p, (58, 36, 98), (320 + math.cos(a) * 90, 190 + math.sin(a) * 90), (320 + math.cos(a) * 380, 190 + math.sin(a) * 380), 2)
            bs = self.sprites.enemies[boss_kind]["F0"]
            p.blit(bs, bs.get_rect(midbottom=(320 + int(math.sin(t * 90) * 4), 285)))
            for p1, p2, col in self._slashes:
                _PixelGlow.line(p, p1, p2, col, width=3, intensity=1.15)
        elif t < 2.60:  # Hồi 3: Tra kiếm "CẠCH!" & 0.18s Impact Frame Đen-Trắng
            bw = (2.18 <= t <= 2.36)
            p.fill((252, 252, 255) if bw else (14, 8, 20))
            bs = self.sprites.enemies[boss_kind]["F0"].copy()
            ks = pygame.transform.scale(self.sprites.kenji["IDLE"], (64, 70))
            if bw:
                bs.fill((8, 8, 12, 255), special_flags=pygame.BLEND_RGBA_MULT)
                ks.fill((8, 8, 12, 255), special_flags=pygame.BLEND_RGBA_MULT)
            p.blit(bs, bs.get_rect(midbottom=(290, 290)))
            p.blit(ks, ks.get_rect(midbottom=(445, 285)))
            if bw:
                pygame.draw.polygon(p, (6, 6, 10), [(0, 290), (640, 62), (640, 96), (0, 326)])
            else:
                for p1, p2, col in self._slashes:
                    _PixelGlow.line(p, p1, p2, COL_GOLD if t > 2.36 else col, width=3, intensity=1.05)
                if 1.98 <= t < 2.18:
                    _PixelGlow.circle(p, 438, 240, 26, COL_GOLD, 1.25)
                    _PixelGlow.line(p, (390, 240), (486, 240), COL_WHITE, width=2, intensity=1.2)
        else:  # Hồi 4: Vụ nổ Hoa Anh Đào Slow-Mo & "KẾT LIỄU HOÀN MỸ"
            p.fill((16, 10, 28))
            p4 = (t - 2.60) / max(0.01, TFT_FINISHER_DURATION - 2.60)
            _PixelGlow.circle(p, 320, 190, int(60 + 110 * p4), COL_PURPLE, 0.9 * (1.0 - p4 * 0.4))
            _PixelGlow.circle(p, 320, 190, int(90 * (1.0 - p4 * 0.5)), COL_GOLD, 1.0 * (1.0 - p4 * 0.5))
            for pt in self._petals:
                pygame.draw.rect(p, pt[4], (int(pt[0]), int(pt[1]), pt[5], pt[5]))

        pygame.transform.scale(p, (SCREEN_WIDTH, SCREEN_HEIGHT), screen)
        pygame.draw.rect(screen, (0, 0, 0), (0, 0, SCREEN_WIDTH, 52))
        pygame.draw.rect(screen, (0, 0, 0), (0, SCREEN_HEIGHT - 52, SCREEN_WIDTH, 52))
        if 1.98 <= t < 2.18:
            _draw_text_shadow(screen, "CẠCH!", self.font_title, COL_GOLD, 875, 400, center=True)
        elif t >= 2.62:
            pygame.draw.rect(screen, (12, 8, 22), (0, 290, SCREEN_WIDTH, 136))
            pygame.draw.line(screen, COL_GOLD, (0, 290), (SCREEN_WIDTH, 290), 4)
            pygame.draw.line(screen, COL_GOLD, (0, 426), (SCREEN_WIDTH, 426), 4)
            _draw_text_shadow(screen, "KẾT LIỄU HOÀN MỸ", self.font_calli, COL_GOLD, SCREEN_WIDTH // 2, 306, center=True)
            _draw_text_shadow(screen, "RAGEBOUND • ĐẠI MA VƯƠNG ĐÃ BỊ TIÊU DIỆT!", self.font_ui, (255, 220, 238), SCREEN_WIDTH // 2, 386, center=True)


# ==============================================================================
# 8. LỚP GAME CHÍNH: SHADOW OF THE LAST CLAN — RAGEBOUND (640x360 HI-BIT)
# ==============================================================================
class ShadowOfTheLastClanGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Shadow of the Last Clan: Ragebound - Hi-Bit Pixel Art & 2-Hand CV")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.pixel_canvas = pygame.Surface((PIXEL_W, PIXEL_H))
        self.shake_buf = pygame.Surface((PIXEL_W, PIXEL_H))
        self.clock = pygame.time.Clock()

        # Bộ font phân cấp rõ ràng phong cách Ghost of Tsushima & Ninja Gaiden
        self.font_hero = _load_unicode_font(50, bold=True)
        self.font_title = _load_unicode_font(44, bold=True)
        self.font_calli = _load_unicode_font(64, bold=True)
        self.font_jp = _load_jp_font(20, bold=False)
        self.font_h1 = _load_unicode_font(28, bold=True)
        self.font_combo = _load_unicode_font(34, bold=True)
        self.font_ui = _load_unicode_font(17, bold=True)
        self.font_sm = _load_unicode_font(14, bold=False)
        self.font_label = _load_unicode_font(13, bold=True)
        self.font_retro = _load_unicode_font(21, bold=True)

        # Tài nguyên Hi-Bit Pixel Art (640x360) & Bối cảnh Ma Giới
        self.sprites = PixelSpriteBank()
        self.bg_world = DemonRealmBackground()
        self.vfx = PixelVFX()
        self.intro_player = CinematicIntroPlayer(self.sprites, self.font_title, self.font_ui, self.font_sm)
        self.cutscene = RageboundCutsceneManager(self.sprites, self.font_calli, self.font_title, self.font_ui)

        # Tấm kính mờ tối giản & mặt nạ bát giác cho Gương Thần Nhẫn Thuật (220x135)
        self.dark_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.cv_panel = self._build_panel(WEBCAM_BOX_W + 4, 124, COL_BRASS, 185)
        self.dojo_panel = self._build_panel(276, 232, COL_BRASS, 185)
        self.showcase_panel = self._build_panel(346, 276, COL_BRASS, 198)
        self.lb_panel = self._build_panel(370, 224, COL_BRASS, 180)
        self.pause_panel = self._build_panel(460, 340, COL_BRASS, 205)
        self.cam_oct_mask = self._build_rounded_mask(WEBCAM_BOX_W, WEBCAM_BOX_H, 14)
        self.cam_masked_buf = pygame.Surface((WEBCAM_BOX_W, WEBCAM_BOX_H), pygame.SRCALPHA)
        self.show_cv_telemetry = False
        self.showcase_mode = False
        self.god_mode = False
        self.ai_autoplay = False
        self.ai_move_in = 0.0
        self.ai_action_cd = 0.0
        self.ai_jutsu_cd = 0.0
        self.ai_jump_cd = 0.0
        self.ai_dash_cd = 0.0
        self.ai_status_txt = "SẴN SÀNG"
        self.ai_jutsu_flip = 0
        self.btn_hover_anim = {}
        self.btn_sweep_t = {}
        self.screen_enter_t = 0.0
        self.transition = None
        self.parallax_x = 0.0
        self.parallax_y = 0.0
        self.cursor_ripples = []
        self.cursor_sparks = []
        self.hp_shake_t = 0.0
        self.chakra_disp = 100.0
        self.rage_disp = 0.0
        self.callouts = []
        self.pill_prev_text = ""
        self.pill_slide_t = 1.0
        self.menu_clouds = [
            [random.uniform(0, SCREEN_WIDTH), random.uniform(35, 290), random.uniform(220, 420), random.uniform(28, 56), random.uniform(8.0, 19.0)]
            for _ in range(7)
        ]
        self.menu_leaves = [
            [random.uniform(240, SCREEN_WIDTH + 80), random.uniform(-40, SCREEN_HEIGHT),
             random.uniform(-46.0, -18.0), random.uniform(16.0, 44.0),
             random.uniform(0.0, math.tau), random.choice(("PETAL", "PETAL", "LEAF", "EMBER"))]
            for _ in range(44)
        ]

        # Webcam 2 tay song song toàn khung hình + Âm thanh 16-bit FM Synth 150 BPM
        self.hand_ctrl = HandGestureController()
        self.hand_ctrl.start()
        self.sound = SoundManager()

        self.difficulty = "NORMAL"
        self.game_mode = "STORY"  # STORY | SURVIVAL | DOJO
        self.high_scores = load_high_scores()
        self.fps_samples = []
        self.fps_uptime = 0.0
        self.fps_accum = 0.0
        self.current_fps = 0.0
        self.anim_time = 0.0

        self.reset_campaign()
        self.game_state = STATE_INTRO
        self.intro_player.start(sound_mgr=self.sound)

    @staticmethod
    def _build_panel(w: int, h: int, border_col: tuple, alpha: int = 185) -> pygame.Surface:
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        c = 12
        pts = [(c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c)]
        pygame.draw.polygon(s, (12, 11, 16, alpha), pts)
        pygame.draw.polygon(s, (*border_col, 195), pts, 1)
        return s

    @staticmethod
    def _build_rounded_mask(w: int, h: int, radius: int = 14) -> pygame.Surface:
        m = pygame.Surface((w, h), pygame.SRCALPHA)
        m.fill((0, 0, 0, 0))
        pygame.draw.rect(m, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)
        return m

    def _begin_transition(self, callback, style: str = "BLADE_WIPE", dur: float = 0.36):
        """Chuyển cảnh mượt mà bằng Lưỡi Kiếm Cắt Màn Hình (Diagonal Blade Wipe) hoặc Crossfade."""
        if self.transition is not None:
            # Nếu đang chuyển cảnh sẵn -> thực thi ngay callback mới để không mất thao tác
            callback()
            self.screen_enter_t = 0.0
            return
        self.transition = {
            "style": style,
            "t": 0.0,
            "dur": max(0.18, float(dur)),
            "mid_done": False,
            "callback": callback,
            "snap": self.screen.copy() if style == "CROSSFADE" else None,
        }
        if style == "BLADE_WIPE":
            self.sound.play("slash", 0.55)

    def _spawn_cursor_ripple(self, x: float, y: float, color: tuple = COL_CYAN):
        """Hiệu ứng sóng gợn tròn (Ripple Effect) + hạt sáng tỏa ra tại điểm chọn Dwell / Pinch."""
        self.cursor_ripples.append({"x": float(x), "y": float(y), "t": 0.0, "dur": 0.45, "max_r": 46.0, "color": color})
        self.cursor_ripples.append({"x": float(x), "y": float(y), "t": -0.06, "dur": 0.42, "max_r": 32.0, "color": COL_GOLD})
        for _ in range(10):
            a = random.uniform(0.0, math.tau)
            spd = random.uniform(65.0, 185.0)
            self.cursor_sparks.append({
                "x": float(x), "y": float(y), "vx": math.cos(a) * spd, "vy": math.sin(a) * spd,
                "life": random.uniform(0.24, 0.46), "max_life": 0.46,
                "color": random.choice((COL_CYAN, COL_GOLD, COL_IVORY)),
            })

    def _add_callout(self, title: str, subtitle: str = "", color: tuple = COL_GOLD, dur: float = 1.65):
        """Thông báo giữa trận kiểu Thư Pháp Động (phóng 1.8x -> 1.0x + vệt mực loang + tan khói)."""
        self.callouts.append({
            "title": title, "subtitle": subtitle, "color": color,
            "t": 0.0, "dur": dur,
            "splatters": [(random.uniform(-210, 210), random.uniform(-24, 24), random.randint(4, 14)) for _ in range(14)],
        })
        if len(self.callouts) > 3:
            self.callouts.pop(0)

    def _update_fluid_ui(self, dt: float):
        """Cập nhật toàn bộ hoạt ảnh Fluid Motion UI (Chuyển cảnh, Parallax, Ripple, Callout, Elastic HUD)."""
        self.screen_enter_t += dt
        if self.hp_shake_t > 0:
            self.hp_shake_t = max(0.0, self.hp_shake_t - dt)
        self.chakra_disp = lerp(self.chakra_disp, self.chakra, min(1.0, 10.0 * dt))
        self.rage_disp = lerp(self.rage_disp, self.rage, min(1.0, 10.0 * dt))
        if self.pill_slide_t < 1.0:
            self.pill_slide_t = min(1.0, self.pill_slide_t + dt * 5.2)

        # Gyro-Parallax theo con trỏ bàn tay (±15px mượt mà)
        if self.pointer_active:
            tx = max(-15.0, min(15.0, ((self.pointer_x / float(SCREEN_WIDTH)) - 0.5) * 30.0))
            ty = max(-15.0, min(15.0, ((self.pointer_y / float(SCREEN_HEIGHT)) - 0.5) * 30.0))
        else:
            tx = math.sin(self.anim_time * 0.65) * 5.0
            ty = math.cos(self.anim_time * 0.45) * 3.5
        self.parallax_x = lerp(self.parallax_x, tx, min(1.0, 6.5 * dt))
        self.parallax_y = lerp(self.parallax_y, ty, min(1.0, 6.5 * dt))

        # Sóng gợn tròn & hạt sáng con trỏ
        for rp in self.cursor_ripples:
            rp["t"] += dt
        self.cursor_ripples = [rp for rp in self.cursor_ripples if rp["t"] < rp["dur"]]
        for sp in self.cursor_sparks:
            sp["x"] += sp["vx"] * dt
            sp["y"] += sp["vy"] * dt
            sp["vx"] *= max(0.0, 1.0 - 4.5 * dt)
            sp["vy"] *= max(0.0, 1.0 - 4.5 * dt)
            sp["life"] -= dt
        self.cursor_sparks = [sp for sp in self.cursor_sparks if sp["life"] > 0]

        # Thông báo thư pháp động
        for co in self.callouts:
            co["t"] += dt
        self.callouts = [co for co in self.callouts if co["t"] < co["dur"]]

        # Chuyển cảnh Lưỡi Kiếm Cắt Màn Hình / Crossfade
        if self.transition is not None:
            tr = self.transition
            tr["t"] += dt
            prog = tr["t"] / tr["dur"]
            if (not tr["mid_done"]) and prog >= 0.5:
                tr["mid_done"] = True
                tr["callback"]()
                self.screen_enter_t = 0.0
                self.btn_hover_anim.clear()
                self.btn_sweep_t.clear()
            if prog >= 1.0:
                self.transition = None

    def _draw_transition_overlay(self):
        if self.transition is None:
            return
        tr = self.transition
        prog = max(0.0, min(1.0, tr["t"] / tr["dur"]))
        if tr["style"] == "CROSSFADE":
            if not tr["mid_done"]:
                a = int(230 * ease_out_cubic(prog * 2.0))
            else:
                a = int(230 * (1.0 - ease_out_cubic((prog - 0.5) * 2.0)))
            self.dark_overlay.fill((9, 8, 14, max(0, min(255, a))))
            self.screen.blit(self.dark_overlay, (0, 0))
            return
        # Diagonal Blade Wipe ("Lưỡi Kiếm Cắt Màn Hình")
        skew = 260
        if prog < 0.5:
            u = ease_out_cubic(prog * 2.0)
            lead_x = int(lerp(-120.0, float(SCREEN_WIDTH + skew + 60), u))
            pts = [(-120, 0), (lead_x, 0), (lead_x - skew, SCREEN_HEIGHT), (-120, SCREEN_HEIGHT)]
            edge_top, edge_bot = (lead_x, 0), (lead_x - skew, SCREEN_HEIGHT)
        else:
            u = ease_out_cubic((prog - 0.5) * 2.0)
            tail_x = int(lerp(-120.0, float(SCREEN_WIDTH + skew + 60), u))
            pts = [(tail_x, 0), (SCREEN_WIDTH + skew + 80, 0), (SCREEN_WIDTH + skew + 80, SCREEN_HEIGHT), (tail_x - skew, SCREEN_HEIGHT)]
            edge_top, edge_bot = (tail_x, 0), (tail_x - skew, SCREEN_HEIGHT)
        veil = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pygame.draw.polygon(veil, (10, 9, 15, 246), pts)
        pygame.draw.line(veil, (*COL_CYAN, 210), edge_top, edge_bot, 7)
        pygame.draw.line(veil, (*COL_GOLD, 240), (edge_top[0] - 4, edge_top[1]), (edge_bot[0] - 4, edge_bot[1]), 2)
        pygame.draw.line(veil, (255, 255, 255, 255), edge_top, edge_bot, 2)
        self.screen.blit(veil, (0, 0))

    def _draw_katana_button(self, rect: pygame.Rect, key: str, label: str, sublabel: str = "", active: bool = False,
                            accent: tuple = COL_BRASS, cut: int = 16, order_idx: int = 0):
        """
        Nút bấm Kiểu Thẻ Đao Mượt Mà (Fluid Katana Tab):
        - Trượt xuất hiện Staggered từ bên trái vào với độ trễ 0.06s mỗi nút bằng ease_out_back.
        - Kính mờ tối màu (Glassmorphism), bo góc nhẹ kết hợp vát chéo 1 đầu, viền mảnh #D4AF37.
        - Khi Hover: phóng to nhẹ 1.05x, trượt phải 16px (ease_out_back) & vệt sáng lướt ngang (Light Sweep).
        """
        u_in = max(0.0, min(1.0, (self.screen_enter_t - order_idx * 0.06) / 0.34))
        if u_in <= 0.001:
            return
        entry_e = ease_out_back(u_in, 1.15)
        entry_alpha = ease_out_cubic(u_in)
        entry_dx = int(round((1.0 - entry_e) * -86.0))

        anim = self.btn_hover_anim.get(key, 0.0)
        hover_e = ease_out_back(anim, 1.35) if anim > 0.01 else 0.0
        shift = int(round(16.0 * hover_e))
        scale = 1.0 + 0.05 * max(0.0, hover_e)

        w = int(round(rect.w * scale))
        h = int(round(rect.h * scale))
        x = rect.x + entry_dx + shift - (w - rect.w) // 2 - int(self.parallax_x * 0.14)
        y = rect.y - (h - rect.h) // 2 - int(self.parallax_y * 0.10)

        blade_s = pygame.Surface((w + 4, h + 4), pygame.SRCALPHA)
        pts = [(6, 0), (w, 0), (max(12, w - cut), h), (6, h), (0, h - 6), (0, 6)]
        if anim > 0.05:
            r_c = int(lerp(14, COL_VERMILION_DEEP[0], anim))
            g_c = int(lerp(13, COL_VERMILION_DEEP[1], anim))
            b_c = int(lerp(20, COL_VERMILION_DEEP[2], anim))
            a_c = int(lerp(178, 220, anim) * entry_alpha)
            fill = (r_c, g_c, b_c, a_c)
        elif active:
            fill = (44, 19, 26, int(196 * entry_alpha))
        else:
            fill = (14, 13, 20, int(176 * entry_alpha))
        pygame.draw.polygon(blade_s, fill, pts)

        # Lớp ánh sáng kính mờ mỏng ở nửa trên (Glassmorphism sheen)
        glass_pts = [(6, 1), (w - 2, 1), (max(12, w - cut // 2 - 2), h // 2), (1, h // 2), (1, 6)]
        pygame.draw.polygon(blade_s, (255, 252, 245, int((16 + 14 * anim) * entry_alpha)), glass_pts)

        # Hiệu ứng vệt sáng lướt ngang qua mặt nút (Light Sweep Effect) khi Hover!
        sw_t = self.btn_sweep_t.get(key, 1.3)
        if sw_t < 1.05 and anim > 0.15:
            sx = int(lerp(-50.0, float(w + 50), ease_out_cubic(sw_t)))
            sw_pts = [(sx, 0), (sx + 34, 0), (sx + 12, h), (sx - 22, h)]
            sw_s = pygame.Surface((w + 4, h + 4), pygame.SRCALPHA)
            pygame.draw.polygon(sw_s, (255, 244, 200, int(92 * (1.0 - sw_t * 0.7))), sw_pts)
            mask_s = pygame.Surface((w + 4, h + 4), pygame.SRCALPHA)
            pygame.draw.polygon(mask_s, (255, 255, 255, 255), pts)
            sw_s.blit(mask_s, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            blade_s.blit(sw_s, (0, 0))

        # Sống kiếm nhấn trái & viền mảnh #D4AF37 phát sáng vàng kim khi hover
        bar_col = COL_GOLD if anim > 0.35 else (accent if active else COL_BRASS)
        pygame.draw.rect(blade_s, (*bar_col, int(235 * entry_alpha)), (0, 6, 4 if (anim > 0.2 or active) else 2, max(2, h - 12)))
        border_col = COL_GOLD if anim > 0.35 else (COL_GOLD if active else COL_BRASS)
        pygame.draw.polygon(blade_s, (*border_col, int((242 if (anim > 0.2 or active) else 178) * entry_alpha)), pts, 2 if anim > 0.45 else 1)
        self.screen.blit(blade_s, (x, y))

        if entry_alpha > 0.15:
            txt_col = COL_IVORY if (anim > 0.25 or active) else (220, 214, 200)
            if sublabel:
                _draw_text_shadow(self.screen, label, self.font_ui, COL_GOLD if anim > 0.4 else txt_col, x + 18, y + 7)
                _draw_text_shadow(self.screen, sublabel, self.font_label, COL_BRASS if anim <= 0.4 else COL_IVORY, x + 18, y + 30)
            else:
                _draw_text_shadow(self.screen, label, self.font_ui, COL_GOLD if (anim > 0.4 or active) else txt_col, x + 18, y + (h - self.font_ui.get_height()) // 2)

    @staticmethod
    def _draw_gesture_icon(surface: pygame.Surface, kind: str, cx: int, cy: int, col: tuple):
        """Vẽ biểu tượng vector siêu nét cho Dải Trạng Thái Cử Chỉ & Thanh Hướng Dẫn Nhanh."""
        if kind == "MOVE":
            pygame.draw.polygon(surface, col, [(cx - 6, cy), (cx - 1, cy - 4), (cx - 1, cy + 4)])
            pygame.draw.polygon(surface, col, [(cx + 6, cy), (cx + 1, cy - 4), (cx + 1, cy + 4)])
        elif kind == "JUMP":
            pygame.draw.polygon(surface, col, [(cx, cy - 6), (cx - 5, cy + 2), (cx + 5, cy + 2)])
            pygame.draw.line(surface, col, (cx, cy - 2), (cx, cy + 6), 2)
        elif kind == "SLASH":
            pygame.draw.line(surface, col, (cx - 6, cy + 5), (cx + 6, cy - 6), 2)
            pygame.draw.line(surface, COL_IVORY, (cx - 4, cy - 5), (cx + 5, cy + 5), 1)
        elif kind == "GUARD":
            pts = [(cx, cy - 6), (cx + 5, cy - 3), (cx + 4, cy + 3), (cx, cy + 6), (cx - 4, cy + 3), (cx - 5, cy - 3)]
            pygame.draw.polygon(surface, col, pts, 2)
        elif kind == "SHURIKEN":
            pts = [(cx, cy - 6), (cx + 2, cy - 2), (cx + 6, cy), (cx + 2, cy + 2), (cx, cy + 6), (cx - 2, cy + 2), (cx - 6, cy), (cx - 2, cy - 2)]
            pygame.draw.polygon(surface, col, pts)
        elif kind == "DASH":
            pygame.draw.line(surface, col, (cx - 6, cy - 3), (cx + 5, cy - 3), 2)
            pygame.draw.line(surface, col, (cx - 3, cy), (cx + 6, cy), 2)
            pygame.draw.line(surface, col, (cx - 6, cy + 3), (cx + 3, cy + 3), 2)
        elif kind == "JUTSU":
            pygame.draw.circle(surface, col, (cx, cy), 5, 2)
            pygame.draw.circle(surface, COL_IVORY, (cx, cy), 2)
        elif kind == "ULTIMATE":
            pygame.draw.polygon(surface, col, [(cx, cy - 7), (cx + 5, cy), (cx, cy + 7), (cx - 5, cy)])
            pygame.draw.circle(surface, COL_IVORY, (cx, cy), 2)
        else:
            pygame.draw.polygon(surface, col, [(cx, cy - 4), (cx + 4, cy), (cx, cy + 4), (cx - 4, cy)], 1)

    def _draw_mon_crest(self, cx: int, cy: int, rad: int = 24):
        """Vẽ huy hiệu gia tộc hình tròn (Kamon Crest) xoay nhẹ phát sáng ở đầu cụm thanh HUD."""
        glow = pygame.Surface((rad * 3, rad * 3), pygame.SRCALPHA)
        g_col = COL_RAGE_PURPLE if (self.rage >= 100.0 or self.kumori_timer > 0) else COL_BRASS
        pulse = 0.72 + 0.28 * math.sin(self.anim_time * 4.2)
        pygame.draw.circle(glow, (*g_col, int(58 * pulse)), (rad * 3 // 2, rad * 3 // 2), int(rad * 1.30))
        self.screen.blit(glow, (cx - rad * 3 // 2, cy - rad * 3 // 2))
        pygame.draw.circle(self.screen, (12, 10, 18), (cx, cy), rad)
        pygame.draw.circle(self.screen, COL_BRASS, (cx, cy), rad, 2)
        pygame.draw.circle(self.screen, (72, 58, 36), (cx, cy), rad - 4, 1)
        # 3 cánh hoa thoi Kamon xoay chậm mượt mà theo thời gian
        spin = self.anim_time * 18.0
        for ang_deg in (-90, 30, 150):
            a = math.radians(ang_deg + spin)
            tx, ty = cx + math.cos(a) * (rad - 8), cy + math.sin(a) * (rad - 8)
            lx, ly = cx + math.cos(a + 0.45) * 7, cy + math.sin(a + 0.45) * 7
            rx, ry = cx + math.cos(a - 0.45) * 7, cy + math.sin(a - 0.45) * 7
            pygame.draw.polygon(self.screen, COL_CRIMSON_HP if self.kumori_timer <= 0 else COL_RAGE_PURPLE, [(cx, cy), (lx, ly), (tx, ty), (rx, ry)])
            pygame.draw.polygon(self.screen, COL_BRASS, [(cx, cy), (lx, ly), (tx, ty), (rx, ry)], 1)
        pygame.draw.circle(self.screen, COL_GOLD, (cx, cy), 3)

    def _draw_slanted_bar(self, x: int, y: int, w: int, h: int, ratio: float, fill_col: tuple,
                          trail_ratio: float = None, skew: int = 10, border_col: tuple = COL_BRASS,
                          pulse_glow: bool = False, flowing: bool = False):
        """Vẽ thanh trạng thái đàn hồi vát chéo với bóng tụt máu trắng mượt & dòng năng lượng chảy liên tục."""
        ratio = max(0.0, min(1.0, ratio))
        surf = pygame.Surface((w + skew + 8, h + 8), pygame.SRCALPHA)
        ox, oy = 4, 4
        bg_pts = [(ox + skew, oy), (ox + w + skew, oy), (ox + w, oy + h), (ox, oy + h)]
        if pulse_glow:
            p_a = int(60 + 48 * math.sin(self.anim_time * 9.0))
            pygame.draw.polygon(surf, (*fill_col, p_a), [(ox + skew - 2, oy - 2), (ox + w + skew + 2, oy - 2), (ox + w + 2, oy + h + 2), (ox - 2, oy + h + 2)])
        pygame.draw.polygon(surf, (12, 10, 16, 198), bg_pts)

        if trail_ratio is not None:
            tr = max(ratio, min(1.0, trail_ratio))
            if tr > 0.005:
                tw = int(w * tr)
                t_pts = [(ox + skew, oy + 1), (ox + tw + skew, oy + 1), (ox + tw, oy + h - 1), (ox + 1, oy + h - 1)]
                pygame.draw.polygon(surf, (255, 252, 244, 238), t_pts)

        if ratio > 0.005:
            fw = max(2, int(w * ratio))
            f_pts = [(ox + skew, oy + 1), (ox + fw + skew, oy + 1), (ox + fw, oy + h - 1), (ox + 1, oy + h - 1)]
            pygame.draw.polygon(surf, (*fill_col, 245), f_pts)
            # Dòng năng lượng chảy liên tục bên trong thanh Nộ khi đạt 100%!
            if flowing and fw > 16:
                fl_s = pygame.Surface((w + skew + 8, h + 8), pygame.SRCALPHA)
                step_px = 22
                off_px = int((self.anim_time * 95.0) % step_px)
                for sx in range(-step_px + off_px, fw + skew + step_px, step_px):
                    b_pts = [(ox + sx, oy + h), (ox + sx + 8, oy + h), (ox + sx + 16, oy), (ox + sx + 8, oy)]
                    pygame.draw.polygon(fl_s, (255, 238, 255, 115), b_pts)
                m_s = pygame.Surface((w + skew + 8, h + 8), pygame.SRCALPHA)
                pygame.draw.polygon(m_s, (255, 255, 255, 255), f_pts)
                fl_s.blit(m_s, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                surf.blit(fl_s, (0, 0))
            hi_col = (min(255, fill_col[0] + 55), min(255, fill_col[1] + 55), min(255, fill_col[2] + 55), 165)
            pygame.draw.line(surf, hi_col, (ox + skew + 1, oy + 2), (ox + fw + skew - 1, oy + 2), 1)

        pygame.draw.polygon(surf, (*border_col, 215), bg_pts, 1)
        self.screen.blit(surf, (x - ox, y - oy))

    def record_fps_tick(self, dt: float):
        fps = float(self.clock.get_fps())
        self.current_fps = fps
        self.fps_uptime += dt
        if self.fps_uptime > 3.0:
            self.fps_accum += dt
            while self.fps_accum >= 1.0:
                self.fps_accum -= 1.0
                if fps > 0:
                    self.fps_samples.append(fps)

    def print_fps_stats(self, context: str = "Thoát game"):
        if not self.fps_samples:
            print(f"[FPS STATS - {context}] FPS hiện tại: {self.current_fps:.2f}")
            return
        print(f"[FPS STATS - {context}] Mẫu: {len(self.fps_samples)}s | Average FPS: {sum(self.fps_samples)/len(self.fps_samples):.2f} | Min: {min(self.fps_samples):.2f} | Max: {max(self.fps_samples):.2f}")

    def reset_campaign(self):
        self.stage = 1
        self.survival_wave = 1
        self.score = 0
        self.stage_timer = STAGE_TIME_LIMIT
        self.combo_count = 0
        self.max_combo = 0
        self.combo_decay = 0.0
        self.style_pulse = 0.0
        self.parries = 0
        self.deflects = 0
        self.boosts = 0
        self.kills = 0
        self.score_saved = False
        self.weapon_idx = 0
        self.slash_cd_timer = 0.0
        self.stage_elapsed = 0.0
        self.stage_perfect_parries = 0
        self.stage_damage_taken = 0
        self.last_stage_medals = []
        self.checkpoint_active = False
        self.checkpoint_x = 96.0
        self.checkpoint_used_respawn = False

        # Trạng thái nhân vật chính Kenji / Kage (áp dụng đúng HP theo Độ Khó: DỄ 220 / CHUẨN 160 / ÁC MỘNG 115)
        dcfg = DIFFICULTY_CONFIGS.get(self.difficulty, DIFFICULTY_CONFIGS["NORMAL"])
        self.player_max_hp = int(dcfg.get("player_hp", 160))
        self.player_hp = self.player_max_hp
        self.player_hp_trail = float(self.player_max_hp)
        self.chakra = 100.0
        self.max_chakra = 100.0
        self.rage = 0.0
        self.hypercharge_ready = False
        self.kumori_timer = 0.0
        self.kumori_fire_cd = 0.0
        self.transform_timer = 0.0
        self.transform_max = 1.4
        self.transform_rocks = []
        self.transform_rock_cd = 0.0
        self.ssj_spark_t = 0.0
        self.ssj_bolts = []
        self.sword_array_state = "NONE"
        self.sword_summon_t = 0.0
        self.sword_ready_t = 0.0
        self.floating_swords = []
        self.launched_swords = []
        self.planted_swords = []
        self.sword_volley_active = False
        self.vortex_barrier_timer = 0.0

        self.px = 96.0
        self.py = float(GROUND_Y)
        self.pvx = 0.0
        self.pvy = 0.0
        self.facing = 1
        self.on_ground = True
        self.air_jumps_left = 1
        self.wall_cling_dir = 0   # -1 bám tường trái, +1 bám tường phải, 0 không bám
        self.wall_jump_lock = 0.0
        self.crouching = False
        self.pstate = "IDLE"
        self.ptimer = 0.0
        self.slash_step = 0
        self.slash_chain_t = 0.0
        self.shield_active = False
        self.guard_elapsed = 9.9
        self.invuln_timer = 0.0
        self.dash_vx = 0.0
        self.dash_trail_t = 0.0
        self.step_t = 0.0
        self.scarf_nodes = [[self.px - i * 5, self.py - 32] for i in range(8)]

        self.camera_x = 0.0
        self.shake_t = 0.0
        self.shake_amp = 4.0
        self.hitstop_t = 0.0
        self.slowmo_t = 0.0
        self.last_manual_t = 0.0
        self.last_ult_t = -ULTIMATE_COOLDOWN
        self.esc_hold_t = 0.0

        self.walls = []
        self.platforms = []
        self.hanging_props = []
        self.fire_zones = []
        self.water_puddles = []
        self.ragdolls = []
        self.torii_shrine = None
        self.enemies = []
        self.projectiles = []
        self.energy_orbs = []
        self.wave_triggers = []
        self.wave_idx = 0
        self.stage_sky = "INFERNO"
        self.stage_act = "ACT 1-1"
        self.stage_title = "MÁI ĐỀN RỰC LỬA"
        self.stage_hint = ""
        self.stage_story_lines = []
        self.stage_story_elapsed = 0.0
        self.stage_story_dur = 7.6
        self.intro_banner_t = 0.0
        self.clear_timer = 0.0
        self.dojo_done = set()

        # Zero-touch cursor & toast
        self.pointer_x = SCREEN_WIDTH * 0.5
        self.pointer_y = SCREEN_HEIGHT * 0.5
        self.pointer_active = False
        self.pointer_trail = deque(maxlen=10)
        self.cursor_hover = None
        self.cursor_dwell = 0.0
        self.cursor_grace = 0.35
        self._prev_pinch = False
        self._pinch_cd = 0.0
        self.cam_surf = None
        self.raw_gesture = "NO HAND"
        self.confirmed_gesture = "IDLE"
        self.move_state = "NONE"
        self.analog_move = 0.0
        self.streak_count = 0
        self.last_skill_time = 0.0
        self.toast_txt = ""
        self.toast_t = 0.0
        self.shot_flash_t = 0.0
        self.vfx.clear()
        self.cutscene.clear()

    def _style_info(self):
        res = STYLE_RANKS[0]
        for row in STYLE_RANKS:
            if self.combo_count >= row[0]:
                res = row
            else:
                break
        return res[1], res[2], res[3], res[4]

    def _mark_dojo(self, key: str):
        if self.game_mode == "DOJO" and key not in self.dojo_done:
            self.dojo_done.add(key)
            self.sound.play("hypercharge", 0.65)
            self.toast_txt = f"DOJO HOÀN THÀNH ({len(self.dojo_done)}/{len(DOJO_CHECKLIST_ITEMS)}): {key}"
            self.toast_t = 1.8

    def capture_screenshot(self):
        try:
            os.makedirs(SCREENSHOT_DIR, exist_ok=True)
            fn = f"ragebound_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            pygame.image.save(self.screen, os.path.join(SCREENSHOT_DIR, fn))
            self.shot_flash_t = 0.18
            self.toast_txt = f"ĐÃ LƯU ẢNH: screenshots/{fn}"
            self.toast_t = 2.4
            self.sound.play("step", 1.0)
        except Exception:
            pass

    def _current_weapon(self) -> dict:
        return WEAPONS[self.weapon_idx % len(WEAPONS)]

    def _evaluate_stage_medals(self) -> list:
        """Đánh giá 3 Huy Hiệu Thử Thách Màn Chơi cuối mỗi màn."""
        max_allow_dmg = int(round(self.player_max_hp * 0.30))
        medals = [
            ("TỐC ĐỘ (< 90s)", f"{self.stage_elapsed:.1f}s", self.stage_elapsed < 90.0),
            ("PERFECT PARRY (>= 3)", f"{self.stage_perfect_parries}/3", self.stage_perfect_parries >= 3),
            ("BẤT BẠI (<= 30% HP)", f"-{self.stage_damage_taken}/{max_allow_dmg}", self.stage_damage_taken <= max_allow_dmg),
        ]
        earned = sum(1 for _t, _v, ok in medals if ok)
        if earned > 0:
            self.score += earned * 400
        return medals

    def _finalize_score(self, victory: bool):
        if self.score_saved or self.game_mode == "DOJO":
            return
        self.score_saved = True
        rank = "SSS" if self.score >= 12000 else ("S" if self.score >= 7500 else ("A" if self.score >= 4500 else "B"))
        prog = f"Wave {self.survival_wave}" if self.game_mode == "SURVIVAL" else (f"Thắng {TOTAL_STAGES}/{TOTAL_STAGES}" if victory else f"ACT 1-{self.stage}")
        self.high_scores = save_high_score(self.score, self.game_mode, prog, self.difficulty, rank)

    def start_selected_game(self):
        self.reset_campaign()
        if self.game_mode == "SURVIVAL":
            self.start_survival_wave(1)
        elif self.game_mode == "DOJO":
            self.start_dojo_mode()
        else:
            self.start_stage(1)

    def start_stage(self, stage_num: int):
        stage_num = max(1, min(TOTAL_STAGES, int(stage_num)))
        self.stage = stage_num
        cfg = STAGE_CONFIGS[stage_num]
        self.vfx.clear()
        self.cutscene.clear()
        self.projectiles.clear()
        self.energy_orbs.clear()
        self.enemies.clear()
        self.fire_zones.clear()
        self.ragdolls.clear()
        self.px, self.py, self.pvx, self.pvy = 96.0, float(GROUND_Y), 0.0, 0.0
        self.facing = 1
        self.on_ground = True
        self.wall_cling_dir = 0
        self.pstate = "IDLE"
        self.camera_x = 0.0
        self.stage_timer = STAGE_TIME_LIMIT
        self.stage_elapsed = 0.0
        self.stage_perfect_parries = 0
        self.stage_damage_taken = 0
        self.last_stage_medals = []
        self.checkpoint_active = False
        self.checkpoint_x = 96.0
        self.checkpoint_used_respawn = False
        self.stage_sky = cfg["sky_theme"]
        self.stage_act = cfg["act_code"]
        self.stage_title = cfg["title"]
        self.stage_hint = cfg["hint"]
        self.stage_story_lines = list(cfg.get("story_lines", []))
        self.stage_story_elapsed = 0.0
        self.stage_story_dur = 7.6 if self.stage_story_lines else 1.8
        self.walls = [WallPillar(w["x"], w["y"], w["w"], w["h"]) for w in cfg["walls"]]
        self.platforms = [RoofPlatform(p["x"], p["y"], p["w"]) for p in cfg["platforms"]]
        self.hanging_props = [HangingProp(px, py, pk) for px, py, pk in cfg.get("props", [])]
        self.water_puddles = [WaterPuddle(px, pw) for px, pw in cfg.get("puddles", [])]
        shrine_x = cfg.get("shrine_x")
        self.torii_shrine = ToriiShrine(shrine_x) if shrine_x else None
        self.wave_triggers = list(cfg["waves"])
        self.wave_idx = 0
        self._spawn_wave(0)
        self.game_state = "STAGE_INTRO"
        self.intro_banner_t = self.stage_story_dur

    def _jump_to_boss_room(self):
        """Phím tắt Demo [B]: Nhảy thẳng tới Phòng Boss Cuối (Giant Demon Lord) để thuyết trình!"""
        self.game_mode = "STORY"
        self.start_stage(TOTAL_STAGES)
        self.enemies.clear()
        self.wave_idx = len(self.wave_triggers) - 1
        self.px = 1860.0
        self.py = float(GROUND_Y)
        self.facing = 1
        self.camera_x = max(0.0, min(float(WORLD_WIDTH - PIXEL_W), self.px - PIXEL_W * CAMERA_LEAD_RATIO))
        self.enemies.append(DemonEnemy("DEMON_LORD", 2100.0, self.difficulty, False))
        self.game_state = "PLAYING"
        self.toast_txt = "SHOWCASE: ĐÃ NHẢY THẲNG TỚI PHÒNG BOSS CUỐI!"
        self.toast_t = 2.4
        self._add_callout("BOSS XUẤT HIỆN!", "GIANT DEMON LORD: KUROGANE", COL_CRIMSON_HP, dur=2.0)

    def start_survival_wave(self, wave_num: int):
        self.game_mode = "SURVIVAL"
        self.survival_wave = wave_num
        self.stage = ((wave_num - 1) % TOTAL_STAGES) + 1
        self.vfx.clear()
        self.cutscene.clear()
        self.projectiles.clear()
        self.energy_orbs.clear()
        self.enemies.clear()
        self.fire_zones.clear()
        self.ragdolls.clear()
        self.px, self.py, self.pvx, self.pvy = 140.0, float(GROUND_Y), 0.0, 0.0
        self.camera_x = 0.0
        self.stage_timer = 120.0
        self.stage_elapsed = 0.0
        self.stage_perfect_parries = 0
        self.stage_damage_taken = 0
        self.last_stage_medals = []
        self.stage_sky = ("BAMBOO_RAIN", "MIST_VILLAGE", "INFERNO", "ABYSS", "BLOOD_CITADEL")[(wave_num - 1) % 5]
        self.stage_act = f"WAVE {wave_num:02d}"
        self.stage_title = "VÔ TẬN MA GIỚI"
        self.stage_hint = "Diệt quái nạp Hypercharge, chuỗi Guillotine Boost & hợp thể Kumori!"
        self.stage_story_lines = [
            f"Làn sóng thứ {wave_num} từ vực sâu Ma Giới đang tràn vào huyết điện...",
            "Hãy sống sót, tích lũy Hypercharge và khẳng định bản lĩnh Master Ninja!",
        ]
        self.stage_story_elapsed = 0.0
        self.stage_story_dur = 2.8
        self.walls = [WallPillar(64, 155, 22, 149), WallPillar(556, 155, 22, 149)]
        self.platforms = [RoofPlatform(255, 226, 130)]
        self.hanging_props = [HangingProp(290, 232, "LANTERN"), HangingProp(360, 232, "BANNER")]
        self.water_puddles = [WaterPuddle(140, 140), WaterPuddle(370, 150)] if self.stage_sky in ("BAMBOO_RAIN", "MIST_VILLAGE") else []
        self.torii_shrine = None
        self.wave_triggers = []
        pool = ("SKELETON", "TENGU", "WARLOCK", "ARMORED_ONI")
        scale = 1.0 + (wave_num - 1) * 0.14
        for i in range(min(6, 2 + wave_num)):
            k = pool[(wave_num + i) % len(pool)]
            self.enemies.append(DemonEnemy(k, 380.0 + i * 58.0, self.difficulty, hypercharged=(i % 2 == 1), wave_scale=scale))
        if wave_num % 3 == 0:
            self.enemies.append(DemonEnemy("DEMON_LORD", 520.0, self.difficulty, False, scale))
        self.game_state = "STAGE_INTRO"
        self.intro_banner_t = self.stage_story_dur

    def start_dojo_mode(self):
        self.reset_campaign()
        self.game_mode = "DOJO"
        self.stage_sky = "BAMBOO_RAIN"
        self.stage_act = "DOJO"
        self.stage_title = "VÕ ĐƯỜNG RAGEBOUND (DEMO 2 TAY CV)"
        self.stage_hint = "Bất tử | Đầy đủ Tường Bám, Đèn Lồng, Vũng Nước, Cổng Torii, 3 Vũ Khí & Ma Vương!"
        self.stage_story_lines = [
            "Võ Đường Huấn Luyện — nơi rèn giũa thân pháp hai tay, Vẽ Chưởng trên không và 3 Vũ Khí.",
            "Thử nghiệm mọi tuyệt kỹ hoặc bật [F4] để xem AI Tự Chơi như hack!",
        ]
        self.stage_story_elapsed = 0.0
        self.stage_story_dur = 3.2
        self.walls = [WallPillar(140, 150, 22, 154), WallPillar(585, 150, 22, 154)]
        self.platforms = [RoofPlatform(255, 228, 120)]
        self.hanging_props = [HangingProp(295, 234, "LANTERN"), HangingProp(355, 234, "BANNER"), HangingProp(470, 212, "LANTERN")]
        self.water_puddles = [WaterPuddle(175, 145), WaterPuddle(385, 145)]
        self.torii_shrine = ToriiShrine(215)
        self.rage = 100.0
        self.chakra = 100.0
        self._spawn_dojo_pack()
        self.game_state = "STAGE_INTRO"
        self.intro_banner_t = self.stage_story_dur

    def _spawn_dojo_pack(self):
        self.enemies = [
            DemonEnemy("TENGU", 320.0, "EASY", hypercharged=True),
            DemonEnemy("WARLOCK", 435.0, "EASY", hypercharged=False),
            DemonEnemy("ARMORED_ONI", 515.0, "EASY", hypercharged=False),
        ]

    def _spawn_wave(self, idx: int):
        if idx >= len(self.wave_triggers):
            return
        w = self.wave_triggers[idx]
        bx = float(w["x"])
        dcfg = DIFFICULTY_CONFIGS.get(self.difficulty, DIFFICULTY_CONFIGS["NORMAL"])
        extra = int(dcfg.get("extra_enemies", 0))
        en_list = list(w["enemies"])
        has_boss = any(ek in BOSS_KINDS for ek, _h in en_list)
        if not has_boss:
            if extra < 0 and len(en_list) > 2:
                en_list = en_list[: max(2, len(en_list) + extra)]
            elif extra > 0:
                bonus_pool = [("ARMORED_ONI", False), ("TENGU", True), ("WARLOCK", False), ("SKELETON", True)]
                for bi in range(extra):
                    en_list.append(bonus_pool[(idx + bi) % len(bonus_pool)])
        elif extra > 0:
            # Ở chế độ ÁC MỘNG, phòng Boss có thêm cận vệ Quỷ Bay & Pháp Sư quấy rối!
            en_list.append(("TENGU", True))
            en_list.append(("WARLOCK", False))
        for i, (ekind, hyp) in enumerate(en_list):
            self.enemies.append(DemonEnemy(ekind, bx + i * 52.0, self.difficulty, hypercharged=hyp))

    def _shake(self, dur: float = 0.22, amp: float = 5.0):
        self.shake_t = max(self.shake_t, dur)
        self.shake_amp = max(self.shake_amp, amp)

    def _gain_rage(self, amt: float):
        if self.kumori_timer <= 0:
            prev = self.rage
            self.rage = min(100.0, self.rage + amt)
            if prev < 100.0 and self.rage >= 100.0:
                self.vfx.add_float("NỘ ĐẦY! NẮM 2 BÀN TAY GỒNG KI BIẾN HÌNH!", self.px, self.py - 68, COL_PURPLE, big=True)

    def _register_combo(self):
        self.combo_count += 1
        self.combo_decay = 3.8
        self.style_pulse = 1.0
        if self.combo_count > self.max_combo:
            self.max_combo = self.combo_count

    def _damage_enemy(self, e: DemonEnemy, dmg: int, hyper: bool = False, from_finisher: bool = False,
                      weapon_breaks_armor: bool = False, knock_vx: float = None, knock_vy: float = None):
        if e.hp <= 0:
            return
        # Võ Sĩ Quỷ Giáp Sắt: đòn thường bị cản giáp; Hypercharge hoặc Song Đao Nhện Đêm phá tan giáp!
        if e.kind == "ARMORED_ONI" and e.armor_intact and not hyper and not from_finisher:
            if weapon_breaks_armor:
                e.armor_intact = False
                e.state = "STUNNED"
                e.state_timer = 1.1
                self.sound.play("deflect", 1.0)
                self.vfx.add_shockwave(e.x, e.center_y(), 42, COL_PURPLE)
                self.vfx.add_curved_sparks(e.x, e.center_y(), COL_PURPLE, 14, 190.0)
                self.vfx.add_float("SONG ĐAO PHÁ GIÁP ONI!", e.x, e.y - 64, COL_PURPLE, big=True)
            elif e.state != "STUNNED":
                e.hp = max(1, e.hp - max(4, dmg // 5))
                e.hurt_timer = 0.10
                self.sound.play("guard", 0.9)
                self.vfx.add_curved_sparks(e.x, e.center_y(), COL_GRAY, 8, 130.0)
                self.vfx.add_float("GIÁP SẮT! DÙNG HYPER / SONG ĐAO!", e.x, e.y - 62, COL_GOLD)
                return

        if hyper and e.kind == "ARMORED_ONI":
            e.armor_intact = False
            dmg = e.hp + 999  # 1-Shot phá giáp chuẩn Ragebound!
            self.vfx.add_float("PHÁ GIÁP 1 NHÁT! HYPER SLASH!", e.x, e.y - 68, COL_GOLD, big=True)

        # Hạ gục Boss của từng màn (Stage 1..5) -> tự động phát Video Kết Liễu ketlieu.mp4!
        if (not from_finisher) and (not self.cutscene.finisher_active) and e.is_boss and (e.hp - dmg) <= 0:
            e.hp = 1
            self.cutscene.start_finisher(e, sound_mgr=self.sound, stage_num=self.stage)
            return

        e.hp = max(0, e.hp - dmg)
        e.hurt_timer = 0.14
        if e.hp > 0:
            return

        # Kẻ địch bị tiêu diệt -> Nổ Pixel 16-bit, Ragdoll bay văng theo đúng góc chém & Hấp thụ Hypercharge!
        self.kills += 1
        _l, _t, _c, smult = self._style_info()
        base_pts = 1500 if e.kind == "DEMON_LORD" else (1000 if e.is_boss else (450 if e.kind == "ARMORED_ONI" else 220))
        self.score += int(round(base_pts * smult * DIFFICULTY_CONFIGS[self.difficulty]["score_mult"]))
        self.sound.play("explosion", 0.95 if e.is_boss else 0.78)
        self.vfx.add_pixel_explosion(e.x, e.center_y(), (COL_DEMON_RED, COL_ORANGE, COL_GOLD, COL_WHITE), 28 if e.is_boss else 16)
        self.vfx.add_shockwave(e.x, e.center_y(), 58 if e.is_boss else 34, COL_DEMON_RED)
        self._shake(0.28 if e.is_boss else 0.14, 7.0 if e.is_boss else 3.5)

        if not e.is_boss:
            kvx = knock_vx if knock_vx is not None else ((1 if e.x >= self.px else -1) * random.uniform(180.0, 270.0))
            kvy = knock_vy if knock_vy is not None else (-260.0 if (hyper or e.y < GROUND_Y - 10) else -115.0)
            s_key = "F0_L" if e.facing > 0 else "F0"
            espr = self.sprites.enemies[e.kind].get(s_key, self.sprites.enemies[e.kind]["F0"])
            self.ragdolls.append(RagdollCorpse(espr, e.x, e.y, kvx, kvy))

        if e.hypercharged:
            self.hypercharge_ready = True
            self.sound.play("hypercharge", 0.95)
            for _ in range(5):
                self.energy_orbs.append(HomingEnergyOrb(e.x, e.center_y(), COL_PURPLE))
            self._add_callout("HYPERCHARGE!", "ĐÒN TIẾP THEO PHÁ GIÁP XUYÊN THỦNG", COL_GOLD, dur=1.45)
            self.vfx.add_float("HYPERCHARGE READY!", self.px, self.py - 64, COL_GOLD, big=True)

        if e in self.enemies:
            self.enemies.remove(e)

        # Kiểm tra hoàn thành màn / wave / Dojo respawn
        if self.enemies:
            return
        if self.game_mode == "DOJO":
            if e.kind == "DEMON_LORD":
                self._mark_dojo("FINISHER")
                self._spawn_dojo_pack()
            else:
                # Sau khi dọn nhóm quái Dojo -> triệu hồi Giant Demon Lord để thử Kết Liễu 3.5s!
                self.enemies = [DemonEnemy("DEMON_LORD", 500.0, "EASY", False)]
                self.vfx.add_float("MA VƯƠNG XUẤT HIỆN! THỬ KẾT LIỄU [C]!", 420, 140, COL_GOLD, big=True)
        elif self.game_mode == "SURVIVAL":
            self.player_hp = min(self.player_max_hp, self.player_hp + 30)
            self.last_stage_medals = self._evaluate_stage_medals()
            self.game_state = "STAGE_CLEAR"
            self.clear_timer = 2.6
            self.sound.play("victory", 0.65)
        elif self.wave_idx + 1 < len(self.wave_triggers):
            self.vfx.add_float("SẠCH QUÁI! TIẾN LÊN PHÍA TRƯỚC >>>", self.px + 70, self.py - 64, COL_CYAN, big=True)
        else:
            self.last_stage_medals = self._evaluate_stage_medals()
            if self.stage < TOTAL_STAGES:
                self.score += 1000
                self.player_hp = min(self.player_max_hp, self.player_hp + 45)
                self.game_state = "STAGE_CLEAR"
                self.clear_timer = 3.2
                self.sound.play("victory", 0.70)
            else:
                self.score += 2500
                self.sound.play("victory", 0.95)
                self._finalize_score(victory=True)
                self.game_state = "VICTORY"

    def _damage_player(self, dmg: int, reason: str):
        if self.invuln_timer > 0 or self.vortex_barrier_timer > 0:
            if self.vortex_barrier_timer > 0:
                self.sound.play("deflect", 0.85)
                self.vfx.add_shockwave(self.px, self.py - 22, 48, COL_GOLD, dur=0.24)
            return
        if self.god_mode:
            self.invuln_timer = 0.25
            self.vfx.add_shockwave(self.px, self.py - 22, 32, COL_GOLD, dur=0.22)
            self.vfx.add_float("GOD MODE (BẤT TỬ)", self.px, self.py - 56, COL_GOLD)
            return
        if self.game_mode == "DOJO":
            self.player_hp = max(40, self.player_hp - min(dmg, 10))
            self.invuln_timer = 0.45
            self.pstate = "HURT"
            self.ptimer = 0.20
            self.sound.play("hit", 0.7)
            self.vfx.add_float(f"{reason} (DOJO)", self.px, self.py - 52, COL_GOLD)
            return
        self.stage_damage_taken += int(dmg)
        self.player_hp = max(0, self.player_hp - dmg)
        self.hp_shake_t = 0.15  # Thanh máu rung ngang ±4px trong 0.15s khi trúng đòn!
        self.combo_count = 0
        self.combo_decay = 0.0
        self.pstate = "HURT"
        self.ptimer = 0.24
        self.invuln_timer = 0.55
        self.shield_active = False
        self._shake(0.22, 6.0)
        self.sound.play("hit", 0.95)
        self.vfx.add_pixel_explosion(self.px, self.py - 22, (COL_DEMON_RED, COL_WHITE), 12)
        self.vfx.add_float(f"-{dmg} {reason}", self.px, self.py - 56, COL_DEMON_RED, big=True)
        if self.player_hp <= 0:
            # Nếu đã lưu điểm hồi sinh tại Cổng Đền Torii -> Hồi sinh ngay tại cổng đền!
            if self.checkpoint_active and not self.checkpoint_used_respawn and self.game_mode == "STORY":
                self.checkpoint_used_respawn = True
                self.player_hp = int(self.player_max_hp * 0.60)
                self.chakra = min(self.max_chakra, self.chakra + self.max_chakra * 0.60)
                self.px = self.checkpoint_x
                self.py = float(GROUND_Y)
                self.pvy = 0.0
                self.invuln_timer = 1.8
                self.pstate = "IDLE"
                self.sound.play("shrine_heal", 1.0)
                self.vfx.add_shockwave(self.px, self.py - 24, 90, COL_GREEN)
                self.vfx.add_curved_sparks(self.px, self.py - 24, COL_GOLD, 20, 200.0)
                self.toast_txt = "HỒI SINH TẠI CỔNG ĐỀN TORII CHECKPOINT!"
                self.toast_t = 2.6
                return
            self.sound.play("gameover")
            self._finalize_score(victory=False)
            self.game_state = "GAME_OVER"

    def activate_skill(self, skill: str, param: float = 0.0):
        if skill == "PAUSE_TOGGLE":
            if self.game_state == "PLAYING":
                self.game_state = "PAUSE"
                self.screen_enter_t = 0.0
            elif self.game_state == "PAUSE":
                self.game_state = "PLAYING"
            return
        if self.game_state != "PLAYING" or self.cutscene.finisher_active or self.cutscene.cutin_timer > 0:
            return

        # 0. HỆ THỐNG VẼ CHƯỞNG TRÊN KHÔNG & KẾT ẤN NHẪN THUẬT (5 Ấn Chú Hình Học)
        if skill == "JUTSU_FAIL":
            self.toast_txt = "CHƯA THÀNH ẤN — HÃY VẼ RÕ NÉT THEO CẨM NANG"
            self.toast_t = 1.4
            return

        if skill == "JUTSU_STAR":
            # ☆ NGŨ TINH BỘC PHÁ (Star Burst Jutsu): 5 quả cầu ma pháp vàng kim bắn 5 hướng nổ tinh vân!
            self.hitstop_t = 0.15
            self.pstate = "SLASH_3"
            self.ptimer = 0.34
            self.sound.play("finisher_boom", 0.90)
            self.sound.play("hypercharge", 0.95)
            self.vfx.screen_flash(COL_GOLD, 0.20)
            self.vfx.add_shockwave(self.px, self.py - 24, 96, COL_GOLD, dur=0.40)
            self.vfx.add_curved_sparks(self.px, self.py - 24, COL_GOLD, 24, 240.0)
            self._shake(0.38, 7.5)
            self._add_callout("★ NGŨ TINH BỘC PHÁ ★", "STAR BURST JUTSU • 5 TINH CẦU HỦY DIỆT", COL_GOLD, dur=1.75)
            d = self.facing
            for ang_deg in (-64, -32, 0, 32, 64):
                rad = math.radians(ang_deg if d > 0 else (180 - ang_deg))
                vx_o = math.cos(rad) * 320.0
                vy_o = math.sin(rad) * 260.0
                self.projectiles.append(Projectile(self.px + d * 14, self.py - 24, vx_o, vy_o, "STAR_ORB", 110))
            return

        if skill == "JUTSU_CIRCLE":
            # ○ BÁT QUÁI THẦN KHIÊN (Vortex Barrier): Bất tử 4s, phản 100% đạn & đẩy lùi quái!
            self.hitstop_t = 0.15
            self.vortex_barrier_timer = 4.0
            self.invuln_timer = max(self.invuln_timer, 4.0)
            self.sound.play("shrine_heal", 1.0)
            self.sound.play("force_push", 0.9)
            self.vfx.screen_flash(COL_CYAN, 0.18)
            self.vfx.add_shockwave(self.px, self.py - 22, 118, COL_CYAN, dur=0.42)
            self.vfx.add_shockwave(self.px, self.py - 22, 86, COL_GOLD, dur=0.35)
            self._shake(0.24, 5.5)
            self._add_callout("○ BÁT QUÁI THẦN KHIÊN ○", "VORTEX BARRIER • BẤT TỬ & PHẢN ĐẠN 4 GIÂY", COL_CYAN, dur=1.75)
            for e in list(self.enemies):
                if e.hp > 0 and abs(e.x - self.px) <= 160.0:
                    pdir = 1 if e.x >= self.px else -1
                    e.knockback_vx = pdir * 320.0
                    e.state = "STUNNED"
                    e.state_timer = max(e.state_timer, 1.0)
            return

        if skill == "JUTSU_V_SHAPE":
            # ∨ LÔI THẦN GIÁNG THẾ (Thunderbolt Strike): Sét khổng lồ đánh từ đỉnh trời + Stun 2.5s + giật điện lan truyền!
            self.hitstop_t = 0.15
            self.pstate = "SLASH_3"
            self.ptimer = 0.32
            self.sound.play("thunder_strike", 1.0)
            self.vfx.screen_flash(COL_CYAN, 0.22)
            self._shake(0.42, 8.5)
            self._add_callout("∨ LÔI THẦN GIÁNG THẾ ∨", "THUNDERBOLT STRIKE • CHOÁNG 2.5s & SÉT LAN TRUYỀN", COL_CYAN, dur=1.75)
            near = sorted([e for e in self.enemies if e.hp > 0 and abs(e.x - self.px) <= 520.0], key=lambda e: abs(e.x - self.px))
            strike_x = near[0].x if near else max(40.0, min(WORLD_WIDTH - 40.0, self.px + self.facing * 140.0))
            self.vfx.add_lightning_pillar(strike_x, dur=0.65, color=COL_CYAN)
            self.vfx.add_lightning_pillar(strike_x - 10, dur=0.52, color=COL_GOLD)
            self.vfx.add_lightning_pillar(strike_x + 10, dur=0.52, color=COL_GOLD)
            self.vfx.add_shockwave(strike_x, GROUND_Y, 82, COL_CYAN, style="GROUND", dur=0.45)
            prev_pt = (strike_x, float(GROUND_Y - 26))
            for idx_e, e in enumerate(near[:5]):
                e.state = "STUNNED"
                e.state_timer = max(e.state_timer, 2.5)
                if idx_e > 0:
                    self.vfx.add_chain_arc(prev_pt, (e.x, e.center_y()), COL_CYAN, dur=0.50)
                prev_pt = (e.x, e.center_y())
                self.vfx.add_curved_sparks(e.x, e.center_y(), COL_GOLD, 12, 195.0)
                self._register_combo()
                self._gain_rage(12.0)
                self._damage_enemy(e, 125 if idx_e == 0 else 85, hyper=(idx_e == 0))
            return

        if skill == "JUTSU_CROSS":
            # ✕ SONG ĐAO TUYỆT SÁT (X-Slash): Hai vệt kiếm khí khổng lồ đan chéo chữ X bay dọc màn hình!
            self.hitstop_t = 0.15
            self.pstate = "SLASH_3"
            self.ptimer = 0.32
            d = self.facing
            self.sound.play("hyperslash", 1.0)
            self.vfx.screen_flash(COL_GOLD, 0.18)
            self.vfx.add_slash(self.px + d * 26, self.py - 24, d, COL_CYAN, r=52)
            self.vfx.add_slash(self.px + d * 26, self.py - 24, -d, COL_GOLD, r=52)
            self.projectiles.append(Projectile(self.px + d * 24, self.py - 26, d * 430.0, 0.0, "X_SLASH_WAVE", 135))
            self._shake(0.32, 7.0)
            self._add_callout("✕ SONG ĐAO TUYỆT SÁT ✕", "X-SLASH • KIẾM KHÍ CHỮ X XUYÊN PHÁ", COL_GOLD, dur=1.70)
            return

        if skill == "JUTSU_LINE":
            # ― THUẤN BỘ PHONG TRẢM (Sonic Dash): Hóa bóng mờ lướt xuyên bản đồ chém hàng loạt kẻ địch!
            self.hitstop_t = 0.15
            d = self.facing
            start_x = self.px
            end_x = max(28.0, min(WORLD_WIDTH - 36.0, self.px + d * 320.0))
            self.invuln_timer = max(self.invuln_timer, 0.65)
            self.pstate = "DASH"
            self.ptimer = 0.24
            self.dash_vx = d * 180.0
            self.sound.play("finisher_whoosh", 1.0)
            self.sound.play("dodge", 1.0)
            self.vfx.screen_flash(COL_CYAN, 0.16)
            self._shake(0.30, 6.5)
            self._add_callout("― THUẤN BỘ PHONG TRẢM ―", "SONIC DASH • LƯỚT XUYÊN CHÉM HÀNG LOẠT", COL_CYAN, dur=1.65)
            dspr = self.sprites.kenji["DASH" if d > 0 else "DASH_L"]
            for k in range(7):
                ax = lerp(start_x, end_x, k / 6.0)
                self.vfx.add_afterimage(dspr, ax, self.py, COL_CYAN if k % 2 == 0 else COL_GOLD, life=0.38)
                self.vfx.add_slash(ax, self.py - 22, d, COL_CYAN, r=36)
            self.px = end_x
            lo_x, hi_x = min(start_x, end_x) - 24.0, max(start_x, end_x) + 34.0
            for e in list(self.enemies):
                if e.hp > 0 and lo_x <= e.x <= hi_x:
                    self._register_combo()
                    self._gain_rage(14.0)
                    e.state = "STUNNED"
                    e.state_timer = max(e.state_timer, 1.2)
                    self.vfx.add_curved_sparks(e.x, e.center_y(), COL_GOLD, 12, 200.0)
                    self._damage_enemy(e, 98, hyper=False, weapon_breaks_armor=True, knock_vx=d * 260.0, knock_vy=-180.0)
            return

        # 0b. VẠN KIẾM QUY TÔNG (Ten Thousand Swords — 3 ngón Trỏ+Giữa+Áp út giơ lên 0.45s -> 20 kiếm giáng từ TRÊN TRỜI XUỐNG!)
        if skill == "SWORD_SUMMON":
            if self.sword_array_state in ("SUMMONING", "READY"):
                return
            self.sword_array_state = "SUMMONING"
            self.sword_summon_t = 1.0
            self.sword_ready_t = 2.2
            self.floating_swords.clear()
            # Sinh 20 thanh kiếm ánh sáng trải rộng trên BẦU TRỜI (2 lớp 3D) mũi kiếm chĩa thẳng xuống sàn đấu!
            for idx_sw in range(20):
                layer = 0 if idx_sw < 10 else 1
                sub_i = idx_sw % 10
                sky_dx = lerp(-150.0, 150.0, sub_i / 9.0) + (14.0 if layer == 1 else -14.0)
                sky_y = (32.0 + (sub_i % 3) * 14.0) if layer == 0 else (56.0 + (sub_i % 2) * 18.0)
                self.floating_swords.append({
                    "layer": layer,
                    "sky_dx": sky_dx,
                    "sky_y": sky_y,
                    "length": 22.0 if layer == 0 else 30.0,
                    "phase": idx_sw * 0.65,
                    "x": self.px + self.facing * 90.0 + sky_dx,
                    "y": sky_y,
                    "aim_ang": math.pi * 0.5,
                    "spawn_delay": idx_sw * 0.032,
                    "alpha": 0.0,
                })
            self.pstate = "GUARD"
            self.ptimer = 0.45
            self.sound.play("hypercharge", 1.0)
            self.sound.play("finisher_whoosh", 0.90)
            self.vfx.add_shockwave(self.px + self.facing * 90.0, 56.0, 96, COL_CYAN, dur=0.40)
            self.vfx.add_shockwave(self.px + self.facing * 90.0, 56.0, 68, COL_GOLD, dur=0.34)
            self._shake(0.24, 4.2)
            self._add_callout("VẠN KIẾM QUY TÔNG", "THIÊN KIẾM GIÁNG TRẦN • VUNG TAY HOẶC [K] ĐỂ PHÓNG!", COL_CYAN, dur=1.85)
            return

        if skill == "SWORD_LAUNCH":
            if self.sword_array_state not in ("SUMMONING", "READY") or not self.floating_swords:
                return
            self.sword_array_state = "NONE"
            self.sword_summon_t = 0.0
            self.sword_ready_t = 0.0
            self.sword_volley_active = True
            self.pstate = "SLASH_3"
            self.ptimer = 0.32
            self.sound.play("hyperslash", 0.95)
            self.vfx.add_shockwave(self.px + self.facing * 90.0, 56.0, 112, COL_CYAN, dur=0.34)
            self._shake(0.28, 6.0)
            living_t = [e for e in self.enemies if e.hp > 0]
            boss_t = next((e for e in living_t if e.kind == "DEMON_LORD"), None)
            for idx_sw, sw in enumerate(self.floating_swords):
                tgt = boss_t if (boss_t is not None and idx_sw % 2 == 0) else (living_t[idx_sw % len(living_t)] if living_t else None)
                spd = 520.0 if sw["layer"] == 1 else 465.0
                ground_x = max(36.0, min(WORLD_WIDTH - 36.0, sw["x"] + self.facing * 35.0))
                init_ang = sw["aim_ang"]
                self.launched_swords.append({
                    "x": sw["x"],
                    "y": sw["y"],
                    "vx": math.cos(init_ang) * spd * 0.75,
                    "vy": max(260.0, math.sin(init_ang) * spd),
                    "spd": spd,
                    "ang": init_ang,
                    "length": sw["length"],
                    "layer": sw["layer"],
                    "delay": idx_sw * 0.035,
                    "launched": False,
                    "life": 2.2,
                    "tgt": tgt,
                    "fallback_x": ground_x,
                    "hit_ids": set(),
                    "trail": deque(maxlen=8),
                })
            self.floating_swords.clear()
            self._add_callout("VẠN KIẾM TỀ PHÁT!", "20 LINH KIẾM GIÁNG TỪ TRÊN TRỜI XUỐNG • PHÁT NỔ ĐỒNG LOẠT!", COL_GOLD, dur=1.65)
            return

        # 1. Đổi 3 Vũ Khí Chiến Thuật (Thumbs Up / [Q])
        if skill == "WEAPON_SWITCH":
            self.weapon_idx = (self.weapon_idx + 1) % len(WEAPONS)
            wep = self._current_weapon()
            self.sound.play("weapon_swap", 0.95)
            self.vfx.add_shockwave(self.px, self.py - 22, 36, wep["color"], dur=0.26)
            self.vfx.add_curved_sparks(self.px, self.py - 22, wep["color"], 12, 165.0)
            self._mark_dojo("WEAPON")
            self.vfx.add_float(f"VŨ KHÍ: {wep['name'].upper()}", self.px, self.py - 64, wep["color"], big=True)
            self.toast_txt = f"{wep['name']} — {wep['desc']}"
            self.toast_t = 2.0
            return

        # 2. Cảm Biến Trục Z: Z-DEPTH FORCE PUSH (Xòe 5 ngón đẩy thẳng vào camera / [G])
        if skill == "FORCE_PUSH":
            self.shield_active = False
            self.pstate = "SLASH_3"
            self.ptimer = 0.26
            self.sound.play("force_push", 1.0)
            self.vfx.screen_flash(COL_CYAN, 0.16)
            self.vfx.add_shockwave(self.px, self.py - 22, 140, COL_CYAN, style="RING", dur=0.38)
            self.vfx.add_shockwave(self.px, self.py - 22, 98, COL_GOLD, style="RING", dur=0.30)
            self.vfx.add_curved_sparks(self.px, self.py - 22, COL_CYAN, 18, 240.0)
            self._shake(0.28, 6.5)
            self._mark_dojo("HEAVY_Z")
            self.vfx.add_float("Z-DEPTH FORCE PUSH!", self.px, self.py - 68, COL_CYAN, big=True)
            for prop in self.hanging_props:
                tx, _ty = prop.tip_pos()
                if abs(tx - self.px) <= 190.0:
                    prop.apply_wind_impulse((1.0 if tx >= self.px else -1.0) * 8.0)
            for proj in self.projectiles:
                if proj.alive and proj.kind in ("DEMON_ORB", "BOSS_METEOR", "BOSS_BLADE", "BOSS_SHOCKWAVE"):
                    if math.hypot(proj.x - self.px, proj.y - (self.py - 22)) <= 195.0:
                        proj.alive = False
                        self.vfx.add_curved_sparks(proj.x, proj.y, COL_CYAN, 5, 130.0)
            for e in list(self.enemies):
                if e.hp > 0 and abs(e.x - self.px) <= 185.0:
                    push_dir = 1 if e.x >= self.px else -1
                    e.knockback_vx = push_dir * (180.0 if e.kind == "DEMON_LORD" else 340.0)
                    if e.kind not in ("TENGU", "DEMON_LORD"):
                        e.vy = -125.0
                    e.state = "STUNNED"
                    e.state_timer = max(e.state_timer, 0.85)
                    self._register_combo()
                    self._gain_rage(10.0)
                    self._damage_enemy(e, 24, hyper=False, knock_vx=push_dir * 320.0, knock_vy=-155.0)
            return

        # 3. Kết Liễu Điện Ảnh (EXECUTION / Pinch / [C])
        if skill in ("EXECUTION", "EXECUTION_PINCH"):
            cands = [e for e in self.enemies if e.is_finisher_ready() and abs(e.x - self.px) <= (360 if e.is_boss else 280)]
            if cands:
                self.cutscene.start_finisher(min(cands, key=lambda e: abs(e.x - self.px)), sound_mgr=self.sound, stage_num=self.stage)
                return
            if skill == "EXECUTION_PINCH":
                return
            skill = "NORMAL_SLASH"

        # 2. Hợp Thể Nhẫn Thuật Super Saiyan Ki-Charge (Nắm chặt 2 bàn tay giữ 1.2s / [E]) -> Gồng biến hình 1.4s!
        if skill == "AWAKENING":
            if self.transform_timer > 0 or self.kumori_timer > 0 or self.rage < 100.0:
                if self.rage < 100.0 and self.transform_timer <= 0 and self.kumori_timer <= 0:
                    self.vfx.add_float(f"CẦN NỘ 100% ({int(self.rage)}%)", self.px, self.py - 56, COL_PURPLE)
                return
            self.transform_timer = self.transform_max
            self.invuln_timer = max(self.invuln_timer, 2.0)
            self.pvx = 0.0
            self.shield_active = False
            self.pstate = "GUARD"
            self.ptimer = self.transform_max
            self.transform_rocks.clear()
            self.transform_rock_cd = 0.0
            for _ in range(14):
                self.transform_rocks.append({
                    "x": self.px + random.uniform(-68.0, 68.0),
                    "y": float(GROUND_Y - random.uniform(2.0, 12.0)),
                    "vx": random.uniform(-14.0, 14.0),
                    "vy": -random.uniform(26.0, 68.0),
                    "size": random.choice((3, 4, 5, 6)),
                    "phase": random.uniform(0.0, math.tau),
                    "col": random.choice(((74, 62, 86), (96, 82, 110), (120, 96, 126))),
                })
            self.sound.play("finisher_riser", 0.95)
            self.sound.play("hypercharge", 0.90)
            self._shake(0.25, 2.5)
            self._add_callout("SUPER RAGE • GIẢI PHÓNG NỘ KHÍ!", "ĐANG GỒNG KI TỤ LỰC • BÙNG NỔ SAU 1.4s", COL_GOLD, dur=1.40)
            self.vfx.add_float("ĐANG GỒNG KI...", self.px, self.py - 68, COL_GOLD, big=True)
            return

        # 3. Nhảy Lộn Nhào / Nhảy Bật Tường (Somersault Flip & Wall Jump!)
        if skill == "JUMP":
            if self.wall_cling_dir != 0:
                # Nhảy bật tường (Wall Jump) văng ngược ra khỏi tường!
                self.facing = -self.wall_cling_dir
                self.pvx = self.facing * KENJI_WALL_JUMP_VX
                self.pvy = KENJI_WALL_JUMP_VY
                self.wall_cling_dir = 0
                self.wall_jump_lock = 0.16
                self.on_ground = False
                self.pstate = "JUMP"
                self.sound.play("walljump", 0.95)
                self.vfx.add_shockwave(self.px, self.py - 20, 28, COL_CYAN)
                self.vfx.add_curved_sparks(self.px, self.py - 20, COL_CYAN, 8, 140.0)
                self._mark_dojo("WALL")
                self.vfx.add_float("WALL JUMP!", self.px, self.py - 52, COL_CYAN)
            elif self.on_ground:
                self.pvy = KENJI_JUMP_VEL
                self.on_ground = False
                self.air_jumps_left = 1
                self.crouching = False
                self.pstate = "JUMP"
                self.shield_active = False
                self.sound.play("jump", 0.85)
                self.vfx.add_pixel_explosion(self.px, self.py, (COL_CYAN, COL_WHITE), 6)
                self._mark_dojo("MOVE")
            elif self.air_jumps_left > 0:
                # Nhảy 2 bước trên không (Ninja Double Jump) giúp vượt mọi cột đá & mái đền cực dễ!
                self.pvy = KENJI_JUMP_VEL * 0.94
                self.air_jumps_left -= 1
                self.pstate = "JUMP"
                self.shield_active = False
                self.sound.play("jump", 0.9)
                self.vfx.add_shockwave(self.px, self.py - 8, 22, COL_CYAN, dur=0.20)
                self.vfx.add_pixel_explosion(self.px, self.py, (COL_CYAN, COL_GOLD), 6)
            return

        # 4. Khiên Đỡ / Perfect Parry
        if skill == "GUARD":
            if not self.shield_active:
                self.guard_elapsed = 0.0
            self.pstate = "GUARD"
            self.ptimer = 0.72
            self.shield_active = True
            self.sound.play("guard", 0.8)
            return

        # 5. Lướt Bóng Tốc Độ (Shadow Dash vừa phải ~10-12 px/frame, dễ kiểm soát)
        if skill in ("SHADOW_DASH", "DODGE"):
            self.pstate = "DASH"
            self.ptimer = 0.24
            self.invuln_timer = 0.34
            self.shield_active = False
            d = (1 if param > 0 else -1) if abs(param) > 0.05 else self.facing
            self.facing = d
            self.dash_vx = d * KENJI_DASH_SPEED
            self.pvx = d * (KENJI_MAX_SPEED * 0.5)
            self.sound.play("dodge", 0.9)
            self.vfx.add_afterimage(self.sprites.kenji["DASH" if d > 0 else "DASH_L"], self.px, self.py, COL_CYAN)
            return

        # 6. Phi tiêu Shuriken / Kunai (+ Liên thanh tím khi có Kumori Assist + Hyper Wave nếu đang Hypercharge!)
        if skill == "SHURIKEN":
            self.pstate = "SHURIKEN"
            self.ptimer = 0.22
            self.shield_active = False
            d = self.facing
            if self.hypercharge_ready:
                self.hypercharge_ready = False
                self.sound.play("hyperslash", 1.0)
                self.projectiles.append(Projectile(self.px + d * 18, self.py - 22, d * 420.0, 0.0, "HYPER_WAVE", 160))
                self.vfx.add_shockwave(self.px + d * 14, self.py - 22, 54, COL_PURPLE)
                self._shake(0.24, 6.0)
                self._mark_dojo("HYPER")
                self.vfx.add_float("HYPER WAVE XUYÊN GIÁP!", self.px, self.py - 58, COL_GOLD, big=True)
            else:
                self.sound.play("shuriken", 0.85)
                self.projectiles.append(Projectile(self.px + d * 14, self.py - 24, d * 440.0, 0.0, "SHURIKEN", 24))
                if self.kumori_timer > 0:
                    for vy_off in (-42.0, 0.0, 42.0):
                        self.projectiles.append(Projectile(self.px - d * 12, self.py - 32, d * 470.0, vy_off, "KUMORI_KUNAI", 22))
            return

        # 7. Chưởng Lửa Hỏa Long (FIREBALL_JUTSU / [X])
        if skill == "FIREBALL_JUTSU":
            if self.chakra < 35.0:
                self.vfx.add_float("THIẾU CHAKRA (35)!", self.px, self.py - 54, COL_CYAN)
                return
            self.chakra -= 35.0
            self.sound.play("hyperslash", 0.9)
            d = self.facing
            self.projectiles.append(Projectile(self.px + d * 18, self.py - 24, d * 360.0, 0.0, "FIRE_DRAGON", 85))
            self.vfx.add_lava_crack(self.px + d * 80, 2.0)
            self.vfx.add_shockwave(self.px + d * 16, self.py - 22, 48, COL_ORANGE)
            self._shake(0.22, 5.0)
            self.vfx.add_float("HỎA LONG TRẢM!", self.px, self.py - 60, COL_ORANGE, big=True)
            return

        # 8. Chưởng Sét Lôi Độn (LIGHTNING_JUTSU / [V])
        if skill == "LIGHTNING_JUTSU":
            if self.chakra < 35.0:
                self.vfx.add_float("THIẾU CHAKRA (35)!", self.px, self.py - 54, COL_CYAN)
                return
            self.chakra -= 35.0
            self.sound.play("ultimate", 0.85)
            d = self.facing
            self.projectiles.append(Projectile(self.px + d * 18, self.py - 24, d * 460.0, 0.0, "LIGHTNING_BOLT", 90))
            self.vfx.add_shockwave(self.px + d * 16, self.py - 22, 52, COL_CYAN)
            self._shake(0.22, 5.0)
            self.vfx.add_float("LÔI ĐỘN THIÊN ĐIỂU!", self.px, self.py - 60, COL_CYAN, big=True)
            return

        # 9. Tuyệt kỹ 2 tay: RAGEBOUND OBLITERATION (ULTIMATE_STORM / [Q])
        if skill == "ULTIMATE_STORM":
            self.last_ult_t = time.time()
            self.invuln_timer = 1.1
            self.cutscene.trigger_cutin(
                "RAGEBOUND OBLITERATION!",
                "HỢP THỂ TỘC NHỆN • KUMORI & KENJI",
                COL_PURPLE if self.kumori_timer > 0 else COL_CYAN,
                {"kind": "OBLITERATION"},
                sound_mgr=self.sound,
            )
            self._mark_dojo("OBLITERATE")
            return

        # 10. Đòn Chém 3 Vũ Khí + Trọng Trảm theo Vận Tốc Tay (>1.8) + Guillotine Boost + Hyper Slash!
        if skill in ("NORMAL_SLASH", "SLASH"):
            wep = self._current_weapon()
            if self.slash_cd_timer > 0.0:
                return
            self.slash_cd_timer = max(0.09, NORMAL_SLASH_COOLDOWN * wep["cd_mult"])
            self.shield_active = False
            d = self.facing
            is_air = not self.on_ground
            is_heavy_flame = (param >= HEAVY_SLASH_SPEED)

            # Cắt đứt dây đèn lồng giấy đỏ & làm rung cờ phướn khi vung kiếm trúng!
            for prop in self.hanging_props:
                if prop.alive and not prop.detached:
                    tx, ty = prop.tip_pos()
                    if abs(tx - (self.px + d * 24)) <= 48.0 and abs(ty - (self.py - 26)) <= 56.0:
                        if prop.cut_rope(d):
                            self.sound.play("slash", 0.85)
                            self.vfx.add_curved_sparks(tx, ty, COL_ORANGE, 8, 150.0)
                            self.vfx.add_float("ĐỨT DÂY ĐÈN LỒNG!", tx, ty - 22, COL_ORANGE)

            # Nếu đang nạp HYPERCHARGE -> biến đòn chém thành HYPER SLASH XUYÊN GIÁP KHỔNG LỒ!
            if self.hypercharge_ready:
                self.hypercharge_ready = False
                self.pstate = "SLASH_3"
                self.ptimer = 0.30
                self.hitstop_t = 0.055
                self.sound.play("hyperslash", 1.0)
                self.vfx.screen_flash(COL_PURPLE, 0.18)
                self.vfx.add_slash(self.px + d * 28, self.py - 24, d, COL_GOLD, r=54)
                self.vfx.add_shockwave(self.px + d * 26, self.py - 24, 72, COL_PURPLE)
                self.projectiles.append(Projectile(self.px + d * 22, self.py - 24, d * 430.0, 0.0, "HYPER_WAVE", 160))
                self._shake(0.32, 7.5)
                self._mark_dojo("HYPER")
                self.vfx.add_float("HYPER SLASH! XUYÊN GIÁP!", self.px + d * 20, self.py - 64, COL_GOLD, big=True)
                for e in list(self.enemies):
                    if e.hp > 0 and abs(e.x - (self.px + d * 42)) <= 88 + e.w * 0.5:
                        self._register_combo()
                        self._gain_rage(18.0)
                        self._damage_enemy(e, 165, hyper=True, knock_vx=d * 310.0, knock_vy=-260.0)
                return

            if is_air:
                self.pstate = "AIR_SLASH"
                self.ptimer = 0.16 if wep["id"] == "TWIN_BLADES" else 0.26
                self.sound.play("heavy_flame" if is_heavy_flame else "slash", 1.0)
                self.vfx.add_slash(self.px, self.py - 22, d, COL_ORANGE if is_heavy_flame else wep["color"], r=38 if is_heavy_flame else 32, spin=True)
            else:
                self.slash_step = (self.slash_step % 3) + 1 if self.slash_chain_t > 0 else 1
                self.slash_chain_t = 0.85
                self.pstate = f"SLASH_{self.slash_step}"
                self.ptimer = max(0.12, 0.24 * wep["cd_mult"])
                if is_heavy_flame:
                    self.sound.play("heavy_flame", 1.0)
                elif wep["thunder_aoe"]:
                    self.sound.play("thunder_strike", 0.95)
                else:
                    self.sound.play("finisher_whoosh" if self.slash_step == 3 else "slash", 0.95)
                col_s = COL_ORANGE if is_heavy_flame else (COL_DEMON_RED if self.slash_step == 3 else wep["color"])
                sl_r = int((46 if is_heavy_flame else (42 if self.slash_step == 3 else 32)) + wep["range_bonus"] * 0.45)
                self.vfx.add_slash(self.px + d * 22, self.py - 22, d, col_s, r=sl_r)
                if wep["id"] == "TWIN_BLADES":
                    # Song Đao Nhện Đêm chém 2 vệt song song cực nhanh
                    self.vfx.add_slash(self.px + d * 18, self.py - 16, d, COL_CYAN, r=28)

            # Trọng Trảm (Velocity-Based Heavy Flame Slash: speed > 1.8 -> 180% DMG + Hất tung + Lửa đỏ cam!)
            if is_heavy_flame:
                self.vfx.add_slash(self.px + d * 28, self.py - 24, d, COL_DEMON_RED, r=52)
                self.vfx.add_curved_sparks(self.px + d * 28, self.py - 22, COL_ORANGE, 16, 220.0)
                self.vfx.add_lava_crack(self.px + d * 42, 1.4)
                self._shake(0.24, 6.0)
                self._mark_dojo("HEAVY_Z")
                self.vfx.add_float("TRỌNG TRẢM HỎA DIỄM! (180% DMG)", self.px + d * 16, self.py - 68, COL_ORANGE, big=True)

            # Hiệu ứng riêng từng vũ khí chiến thuật:
            if wep["id"] == "KATANA" and (not is_air) and self.slash_step in (1, 3):
                # Katana Huyết Ảnh phóng kiếm khí xa
                self.projectiles.append(Projectile(self.px + d * 22, self.py - 24, d * 390.0, 0.0, "KATANA_WAVE", 28))
            elif wep["thunder_aoe"]:
                # Trọng Kiếm Lôi Thần tạo cột sét diện rộng làm choáng quái!
                for dist_off in (58.0, 112.0):
                    lx = max(24.0, min(WORLD_WIDTH - 24.0, self.px + d * dist_off))
                    self.vfx.add_lightning_pillar(lx, dur=0.42, color=COL_CYAN)
                    self.vfx.add_shockwave(lx, GROUND_Y, 44, COL_GOLD, style="GROUND", dur=0.34)
                self._shake(0.22, 5.2)
                for e in list(self.enemies):
                    if e.hp > 0 and abs(e.x - (self.px + d * 82)) <= 76 + e.w * 0.4:
                        e.state = "STUNNED"
                        e.state_timer = max(e.state_timer, 1.45)
                        self.vfx.add_curved_sparks(e.x, e.center_y(), COL_CYAN, 8, 160.0)
                        self.vfx.add_float("LÔI ĐIỆN CHOÁNG!", e.x, e.y - 54, COL_GOLD)

            # Kumori Assist bắn liên thanh phi tiêu tím & vệt chém Vàng-Tím kèm sóng xung kích đất khi biến hình!
            if self.kumori_timer > 0:
                self.vfx.add_slash(self.px + d * 24, self.py - 24, d, COL_GOLD, r=44 if is_air else 46, spin=is_air)
                self.vfx.add_slash(self.px + d * 20, self.py - 20, d, COL_PURPLE, r=36 if is_air else 38, spin=is_air)
                self.vfx.add_shockwave(self.px + d * 22, GROUND_Y, 38, COL_GOLD, style="GROUND", dur=0.26)
                self.projectiles.append(Projectile(self.px - d * 14, self.py - 32, d * 460.0, 0.0, "KUMORI_KUNAI", 20))

            # Kiểm tra chém phản cầu năng lượng tím (DEFLECT) hoặc Guillotine Boost lên đạn địch!
            boosted = False
            for proj in self.projectiles:
                if not proj.alive:
                    continue
                if proj.kind in ("DEMON_ORB", "BOSS_METEOR", "BOSS_BLADE"):
                    reach_p = 44.0 if is_air else 54.0
                    if math.hypot(proj.x - (self.px + (0 if is_air else d * 22)), proj.y - (self.py - 22)) <= reach_p:
                        if proj.kind == "DEMON_ORB":
                            proj.kind = "DEFLECTED_ORB"
                            proj.vx = -proj.vx * 1.65
                            proj.vy = -proj.vy * 1.2
                            proj.damage = 75
                            proj.life = 2.6
                            self.deflects += 1
                            self.score += 250
                            self._register_combo()
                            self._gain_rage(18.0)
                            self.hitstop_t = 0.045
                            self.sound.play("deflect", 1.0)
                            self.vfx.add_shockwave(proj.x, proj.y, 44, COL_CYAN)
                            self._mark_dojo("DEFLECT")
                            self.vfx.add_float("DEFLECT! +250", proj.x, proj.y - 24, COL_GOLD, big=True)
                        else:
                            proj.alive = False
                            self.score += 100
                            self.sound.play("deflect", 0.85)
                        if is_air and not boosted:
                            boosted = True
                            self._trigger_guillotine_boost()

            # Kiểm tra chém trúng Quái Ma Giới / Boss
            hit_cx = self.px if is_air else (self.px + d * (28 + wep["range_bonus"] * 0.5))
            hit_rx = (44.0 if is_air else 54.0) + wep["range_bonus"]
            hit_ry = 44.0 if (is_air or is_heavy_flame) else 38.0
            base_dmg = 42 if (not is_air and self.slash_step == 3) else (32 if (not is_air and self.slash_step == 2) else 26)
            base_dmg = int(round(base_dmg * wep["dmg_mult"]))
            if is_heavy_flame:
                base_dmg = int(round(base_dmg * 1.80))
            if self.kumori_timer > 0:
                base_dmg = int(round(base_dmg * 1.50))

            for e in list(self.enemies):
                if e.hp <= 0:
                    continue
                if abs(e.x - hit_cx) <= (hit_rx + e.w * 0.45) and abs(e.center_y() - (self.py - 22)) <= (hit_ry + e.h * 0.45):
                    self._register_combo()
                    self._gain_rage(12.0 if is_heavy_flame else 11.0)
                    self.chakra = min(self.max_chakra, self.chakra + 6.0)
                    self.sound.play("hit", 0.9)
                    self.vfx.add_curved_sparks(e.x, e.center_y(), COL_ORANGE if is_heavy_flame else (COL_CYAN if is_air else wep["color"]), 12 if is_heavy_flame else 10, 195.0 if is_heavy_flame else 175.0)
                    kvx = d * (220.0 if is_heavy_flame else (190.0 if self.slash_step == 3 else 135.0))
                    kvy = -310.0 if is_heavy_flame else (-210.0 if self.slash_step == 3 else -95.0)
                    if is_heavy_flame:
                        self.hitstop_t = 0.05
                        e.knockback_vx = d * 185.0
                        if e.kind not in ("TENGU", "DEMON_LORD"):
                            e.vy = -285.0  # Hất tung kẻ địch lên không trung!
                    elif not is_air and self.slash_step == 3:
                        self.hitstop_t = 0.042
                        e.knockback_vx = d * 190.0
                    self._damage_enemy(e, base_dmg, hyper=False, weapon_breaks_armor=wep["breaks_armor"], knock_vx=kvx, knock_vy=kvy)
                    if is_air and not boosted:
                        boosted = True
                        self._trigger_guillotine_boost()

    def _trigger_guillotine_boost(self):
        """Kỹ thuật độc quyền Ragebound: Nảy bật cao trên không trung khi chém trúng đầu quái / đạn!"""
        self.pvy = KENJI_GUILLOTINE_VEL
        self.on_ground = False
        self.boosts += 1
        self.score += 150
        self._gain_rage(14.0)
        self.sound.play("boost", 0.95)
        self.vfx.add_shockwave(self.px, self.py - 12, 48, COL_BLUE, style="RING", dur=0.32)
        self.vfx.add_shockwave(self.px, self.py - 12, 34, COL_CYAN, style="RING", dur=0.25)
        self.vfx.add_curved_sparks(self.px, self.py - 12, COL_CYAN, 12, 185.0)
        self._mark_dojo("GUILLOTINE")
        self.vfx.add_float("GUILLOTINE BOOST!", self.px, self.py - 56, COL_CYAN, big=True)

    def _execute_obliteration(self):
        """Tuyệt kỹ Ragebound Obliteration quét sạch quái trên màn hình sau Cut-in 0.45s!"""
        self.sound.play("finisher_boom", 1.0)
        self.vfx.screen_flash(COL_PURPLE, 0.28)
        self._shake(0.50, 9.5)
        for i in range(10):
            sx = self.camera_x + random.uniform(40, PIXEL_W - 40)
            sy = random.uniform(50, GROUND_Y - 20)
            self.vfx.add_slash(sx, sy, 1 if i % 2 == 0 else -1, COL_PURPLE if i % 2 == 0 else COL_CYAN, r=56)
        self.vfx.add_shockwave(self.px, self.py - 22, 140, COL_PURPLE)
        for proj in self.projectiles:
            if proj.kind in ("DEMON_ORB", "BOSS_METEOR", "BOSS_SHOCKWAVE", "BOSS_BLADE"):
                proj.alive = False
        for e in list(self.enemies):
            if e.hp > 0 and abs(e.x - self.px) <= 580:
                dmg = 165 if e.kind == "DEMON_LORD" else (e.hp + 999)
                self._register_combo()
                self._damage_enemy(e, dmg, hyper=True)

    def _resolve_enemy_event(self, e: DemonEnemy, ev: str):
        if ev == "WARLOCK_ORB":
            dx, dy = self.px - e.x, (self.py - 22) - e.center_y()
            dist = max(1.0, math.hypot(dx, dy))
            self.projectiles.append(Projectile(e.x + e.facing * 12, e.center_y(), (dx / dist) * 195.0, (dy / dist) * 195.0, "DEMON_ORB", e.damage))
            return
        if ev == "BOSS_GROUND_SLAM":
            self.sound.play("boss_slam", 1.0)
            self._shake(0.45, 8.5)
            self.vfx.add_shockwave(e.x - 42, GROUND_Y, 88, COL_DEMON_RED, style="GROUND", dur=0.50)
            self.vfx.add_lava_crack(e.x - 42, 2.0)
            self.projectiles.append(Projectile(e.x - 36, GROUND_Y - 12, -235.0, 0.0, "BOSS_SHOCKWAVE", e.damage))
            self.projectiles.append(Projectile(e.x + 36, GROUND_Y - 12, 235.0, 0.0, "BOSS_SHOCKWAVE", e.damage))
            return
        if ev == "BOSS_METEOR_RAIN":
            self.sound.play("ultimate", 0.9)
            self._shake(0.32, 6.0)
            for i in range(4):
                mx = self.px + random.uniform(-160.0, 180.0)
                self.projectiles.append(Projectile(mx + 120.0, -24.0 - i * 32.0, -95.0, 215.0, "BOSS_METEOR", e.damage))
            return
        if ev == "BOSS_ORB_BARRAGE":
            self.sound.play("shuriken", 0.95)
            for vy_o in (-45.0, 0.0, 45.0):
                self.projectiles.append(Projectile(e.x - 48, e.center_y(), -210.0, vy_o, "DEMON_ORB", e.damage))
            self.projectiles.append(Projectile(e.x - 52, GROUND_Y - 26, -260.0, 0.0, "BOSS_BLADE", e.damage))
            return
        if ev == "BAMBOO_DASH":
            # Stage 1 Boss (THỢ SĂN HUYẾT TRÚC): Lao chém song đao tốc độ cao!
            d_b = 1 if self.px >= e.x else -1
            e.facing = d_b
            e.knockback_vx = d_b * 380.0
            self.sound.play("finisher_whoosh", 0.95)
            self.vfx.add_slash(e.x + d_b * 28, e.center_y(), d_b, COL_DEMON_RED, r=42)
            self.vfx.add_curved_sparks(e.x, e.center_y(), COL_DEMON_RED, 10, 180.0)
            if abs(e.x - self.px) <= 135.0 and abs(self.py - GROUND_Y) <= 44.0:
                if self.shield_active:
                    self.parries += 1
                    self.sound.play("deflect", 1.0)
                    e.state = "STUNNED"
                    e.state_timer = 1.4
                    self.vfx.add_float("PARRY HUYẾT TRÚC!", self.px, self.py - 56, COL_GOLD, big=True)
                else:
                    self._damage_player(e.damage, "TRÚNG LAO CHÉM HUYẾT TRÚC!")
            return
        if ev == "BAMBOO_FAN":
            # Stage 1 Boss: Bắn 3 phi tiêu tỏa quạt!
            d_b = 1 if self.px >= e.x else -1
            self.sound.play("shuriken", 0.95)
            for ang_d in (-18.0, 0.0, 18.0):
                rad = math.radians(ang_d if d_b > 0 else (180.0 - ang_d))
                self.projectiles.append(Projectile(e.x + d_b * 18, e.center_y(), math.cos(rad) * 265.0, math.sin(rad) * 265.0, "BOSS_BLADE", e.damage))
            return
        if ev == "MIST_ORBS":
            # Stage 2 Boss (QUỶ SƯ HUYỀN MỘNG): Bắn 3 cầu tím DEMON_ORB để người chơi Deflect!
            self.sound.play("shuriken", 0.90)
            dx, dy = self.px - e.x, (self.py - 22) - e.center_y()
            base_a = math.atan2(dy, dx)
            for off_a in (-0.20, 0.0, 0.20):
                a = base_a + off_a
                self.projectiles.append(Projectile(e.x + e.facing * 18, e.center_y(), math.cos(a) * 195.0, math.sin(a) * 195.0, "DEMON_ORB", e.damage))
            return
        if ev == "MIST_LIGHTNING":
            # Stage 2 Boss: Gọi 2 tia chớp sương từ trời!
            self.sound.play("thunder_strike", 0.95)
            self._shake(0.28, 5.5)
            for lx_m in (self.px, max(40.0, min(WORLD_WIDTH - 40.0, self.px + self.facing * 88.0))):
                self.vfx.add_lightning_pillar(lx_m, dur=0.55, color=COL_PURPLE)
                self.vfx.add_shockwave(lx_m, GROUND_Y, 48, COL_CYAN, style="GROUND", dur=0.35)
                if abs(self.px - lx_m) <= 34.0 and abs(self.py - GROUND_Y) <= 85.0:
                    if not self.shield_active:
                        self._damage_player(e.damage, "TRÚNG CHỚP SƯƠNG!")
            return
        if ev == "FLAME_WAVE":
            # Stage 3 Boss (HỎA TƯỚNG THIẾT GIÁP): Chém phóng sóng lửa sát đất (BOSS_SHOCKWAVE)!
            d_f = 1 if self.px >= e.x else -1
            self.sound.play("heavy_flame", 1.0)
            self._shake(0.30, 6.0)
            self.vfx.add_slash(e.x + d_f * 26, e.center_y(), d_f, COL_ORANGE, r=48)
            self.projectiles.append(Projectile(e.x + d_f * 24, GROUND_Y - 12, d_f * 255.0, 0.0, "BOSS_SHOCKWAVE", e.damage))
            return
        if ev == "FLAME_STOMP":
            # Stage 3 Boss: Dậm lửa tạo 2 vết nứt dung nham (add_lava_crack)!
            self.sound.play("boss_slam", 1.0)
            self._shake(0.40, 7.8)
            self.vfx.add_shockwave(e.x, GROUND_Y, 96, COL_ORANGE, style="GROUND", dur=0.45)
            self.vfx.add_lava_crack(e.x - 42, 2.2)
            self.vfx.add_lava_crack(e.x + 42, 2.2)
            self.vfx.add_curved_sparks(e.x, GROUND_Y - 6, COL_ORANGE, 16, 220.0)
            if abs(self.px - e.x) <= 92.0 and self.on_ground:
                if not self.shield_active:
                    self._damage_player(e.damage, "TRÚNG DẬM LỬA DUNG NHAM!")
            return
        if ev == "ABYSS_THUNDER":
            # Stage 4 Boss (HỘ VỆ LÔI QUỶ): Gọi 3 cột sét (add_lightning_pillar)!
            self.sound.play("thunder_strike", 1.0)
            self._shake(0.36, 7.0)
            for off_x in (-84.0, 0.0, 84.0):
                lx_a = max(36.0, min(WORLD_WIDTH - 36.0, self.px + off_x))
                self.vfx.add_lightning_pillar(lx_a, dur=0.58, color=COL_CYAN)
                self.vfx.add_shockwave(lx_a, GROUND_Y, 46, COL_PURPLE, style="GROUND", dur=0.36)
                if abs(self.px - lx_a) <= 32.0 and abs(self.py - GROUND_Y) <= 95.0:
                    if not self.shield_active:
                        self._damage_player(e.damage, "TRÚNG CỘT SÉT LÔI QUỶ!")
            return
        if ev == "ABYSS_BLADES":
            # Stage 4 Boss: Phóng 2 đạn kiếm khí đỏ (BOSS_BLADE)!
            d_a = 1 if self.px >= e.x else -1
            self.sound.play("hyperslash", 0.95)
            for by_o in (GROUND_Y - 22, GROUND_Y - 54):
                self.projectiles.append(Projectile(e.x + d_a * 28, by_o, d_a * 285.0, 0.0, "BOSS_BLADE", e.damage))
            return

        # Đòn cận chiến quái thường & Oni
        in_range = abs(e.x - self.px) <= (e.w * 0.55 + 34.0) and abs(e.center_y() - (self.py - 22)) <= 46.0
        if not in_range:
            return
        if self.shield_active:
            p_win = DIFFICULTY_CONFIGS.get(self.difficulty, DIFFICULTY_CONFIGS["NORMAL"]).get("parry_window", PERFECT_PARRY_WINDOW)
            perfect = self.guard_elapsed <= p_win
            self.parries += 1
            if perfect:
                self.stage_perfect_parries += 1
            self._register_combo()
            self._gain_rage(26.0)
            self.score += 220 if perfect else 140
            e.state = "STUNNED"
            e.state_timer = 1.6
            if perfect:
                self.hitstop_t = 0.05
                self.slowmo_t = SLOWMO_DURATION
            self.sound.play("deflect" if perfect else "guard", 1.0)
            self.vfx.add_shockwave(self.px + self.facing * 14, self.py - 22, 48, COL_GOLD if perfect else COL_CYAN)
            self.vfx.add_float("PERFECT PARRY!" if perfect else "PARRY!", self.px, self.py - 56, COL_GOLD, big=True)
        else:
            self._damage_player(e.damage, "TRÚNG ĐÒN QUỶ!")

    # --- UI Rects & Universal Zero-Touch Cursor (Asymmetric Console Layout) ---
    def _get_start_rects(self) -> dict:
        return {
            "start_btn": pygame.Rect(74, 230, 390, 50),
            "stage_select_btn": pygame.Rect(74, 288, 390, 46),
            "mode_dojo": pygame.Rect(74, 342, 390, 46),
            "mode_ai_btn": pygame.Rect(74, 396, 390, 46),
            "mode_story": pygame.Rect(74, 476, 94, 36),
            "mode_survival": pygame.Rect(174, 476, 102, 36),
            "mode_dojo_tab": pygame.Rect(282, 476, 82, 36),
            "mode_ai": pygame.Rect(370, 476, 108, 36),
            "diff_EASY": pygame.Rect(74, 544, 118, 34),
            "diff_NORMAL": pygame.Rect(202, 544, 126, 34),
            "diff_HARD": pygame.Rect(338, 544, 126, 34),
        }

    def _get_stage_select_rects(self) -> dict:
        return {
            "stage_1": pygame.Rect(72, 162, 420, 74),
            "stage_2": pygame.Rect(72, 248, 420, 74),
            "stage_3": pygame.Rect(72, 334, 420, 74),
            "stage_4": pygame.Rect(72, 420, 420, 74),
            "stage_5": pygame.Rect(72, 506, 420, 74),
            "stage_back": pygame.Rect(72, 606, 240, 48),
        }

    def _get_pause_rects(self) -> dict:
        return {
            "pause_resume": pygame.Rect(110, 270, 360, 54),
            "pause_restart": pygame.Rect(110, 338, 360, 54),
            "pause_menu": pygame.Rect(110, 406, 360, 54),
        }

    def _get_end_rects(self) -> dict:
        return {
            "end_replay": pygame.Rect(92, 520, 260, 52),
            "end_menu": pygame.Rect(374, 520, 260, 52),
        }

    def _trigger_ui(self, key: str):
        self.sound.play("step", 0.9)
        self._spawn_cursor_ripple(self.pointer_x, self.pointer_y, COL_CYAN)
        self.cursor_hover = None
        self.cursor_dwell = 0.0
        self.cursor_grace = 0.30
        self._pinch_cd = 0.40
        if key == "mode_story":
            self.game_mode = "STORY"
            self.ai_autoplay = False
        elif key == "mode_survival":
            self.game_mode = "SURVIVAL"
            self.ai_autoplay = False
        elif key == "mode_dojo_tab":
            self.game_mode = "DOJO"
            self.ai_autoplay = False
        elif key == "mode_ai":
            self.game_mode = "STORY"
            self.ai_autoplay = True
        elif key == "mode_ai_btn":
            def _go_ai():
                self.game_mode = "STORY"
                self.ai_autoplay = True
                self.start_selected_game()
                self.toast_txt = "AI TỰ CHƠI (GODLIKE BOT) ĐÃ KÍCH HOẠT! [F4] ĐỂ TẮT"
                self.toast_t = 2.6
            self._begin_transition(_go_ai, "BLADE_WIPE", 0.38)
        elif key == "mode_dojo":
            self.ai_autoplay = False
            self._begin_transition(self.start_dojo_mode, "BLADE_WIPE", 0.36)
        elif key.startswith("diff_"):
            self.difficulty = key[5:]
        elif key == "start_btn":
            self._begin_transition(self.start_selected_game, "BLADE_WIPE", 0.38)
        elif key == "stage_select_btn":
            self._begin_transition(lambda: setattr(self, "game_state", "STAGE_SELECT"), "BLADE_WIPE", 0.34)
        elif key == "stage_back":
            self._begin_transition(lambda: setattr(self, "game_state", "START"), "BLADE_WIPE", 0.34)
        elif key.startswith("stage_"):
            st = int(key.split("_")[1])
            def _go_st():
                self.reset_campaign()
                self.game_mode = "STORY"
                self.start_stage(st)
            self._begin_transition(_go_st, "BLADE_WIPE", 0.38)
        elif key == "pause_resume":
            self.game_state = "PLAYING"
        elif key == "pause_restart":
            cm, cs = self.game_mode, self.stage
            def _do_restart():
                self.reset_campaign()
                self.game_mode = cm
                if cm == "SURVIVAL":
                    self.start_survival_wave(1)
                elif cm == "DOJO":
                    self.start_dojo_mode()
                else:
                    self.start_stage(cs)
            self._begin_transition(_do_restart, "BLADE_WIPE", 0.36)
        elif key in ("pause_menu", "end_menu"):
            def _go_menu():
                self.reset_campaign()
                self.game_state = "START"
            self._begin_transition(_go_menu, "BLADE_WIPE", 0.36)
        elif key == "end_replay":
            cm = self.game_mode
            def _do_replay():
                self.reset_campaign()
                self.game_mode = cm
                self.start_survival_wave(1) if cm == "SURVIVAL" else self.start_stage(1)
            self._begin_transition(_do_replay, "BLADE_WIPE", 0.36)

    def _update_cursor(self, dt: float):
        raw_ptr, is_pinch = self.hand_ctrl.get_cursor_state()
        if raw_ptr is not None:
            tx = max(0.0, min(float(SCREEN_WIDTH), raw_ptr[0] * SCREEN_WIDTH))
            ty = max(0.0, min(float(SCREEN_HEIGHT), raw_ptr[1] * SCREEN_HEIGHT))
            self.pointer_x += (tx - self.pointer_x) * min(1.0, 15.0 * dt)
            self.pointer_y += (ty - self.pointer_y) * min(1.0, 15.0 * dt)
            self.pointer_active = True
            self.pointer_trail.append((int(self.pointer_x), int(self.pointer_y)))
        elif pygame.mouse.get_focused():
            mx, my = pygame.mouse.get_pos()
            self.pointer_x, self.pointer_y = float(mx), float(my)
            self.pointer_active = True
            self.pointer_trail.append((mx, my))
        else:
            self.pointer_active = False
            self.pointer_trail.clear()

        if self._pinch_cd > 0:
            self._pinch_cd = max(0.0, self._pinch_cd - dt)
        if self.cursor_grace > 0:
            self.cursor_grace = max(0.0, self.cursor_grace - dt)
            self._prev_pinch = is_pinch
            return

        rmap = {"START": self._get_start_rects(), "STAGE_SELECT": self._get_stage_select_rects(),
                "PAUSE": self._get_pause_rects(), "GAME_OVER": self._get_end_rects(), "VICTORY": self._get_end_rects()}.get(self.game_state, {})
        hov = None
        if self.pointer_active:
            px_i, py_i = int(self.pointer_x), int(self.pointer_y)
            # Ưu tiên trúng trực tiếp nút, sau đó nới rộng vùng nhận diện nút (Hitbox) thêm 20%
            for k, r in rmap.items():
                if r.collidepoint(px_i, py_i):
                    hov = k
                    break
            if hov is None:
                best_d = 1e9
                for k, r in rmap.items():
                    exp_r = r.inflate(int(r.w * MENU_HITBOX_EXPAND), int(r.h * MENU_HITBOX_EXPAND))
                    if exp_r.collidepoint(px_i, py_i):
                        clamped_x = max(r.left, min(r.right, px_i))
                        clamped_y = max(r.top, min(r.bottom, py_i))
                        d_edge = math.hypot(px_i - clamped_x, py_i - clamped_y)
                        if d_edge < best_d:
                            best_d = d_edge
                            hov = k
        pinch_click = is_pinch and (not self._prev_pinch) and self._pinch_cd <= 0.0
        self._prev_pinch = is_pinch
        if hov is not None:
            if pinch_click:
                self._trigger_ui(hov)
                return
            if hov == self.cursor_hover:
                self.cursor_dwell += dt
                if self.cursor_dwell >= DWELL_CLICK_SECONDS:
                    self._trigger_ui(hov)
                    return
            else:
                self.cursor_hover = hov
                self.cursor_dwell = 0.0
        else:
            self.cursor_hover = None
            self.cursor_dwell = 0.0

        # Cập nhật chuyển động trượt mượt + hiệu ứng vệt sáng lướt ngang (Light Sweep) cho Fluid Katana Tabs
        for k in rmap:
            cur = self.btn_hover_anim.get(k, 0.0)
            is_h = (k == self.cursor_hover)
            if is_h and cur < 0.08:
                self.btn_sweep_t[k] = 0.0
            tgt = 1.0 if is_h else 0.0
            self.btn_hover_anim[k] = lerp(cur, tgt, min(1.0, 12.0 * dt))
            if k in self.btn_sweep_t:
                self.btn_sweep_t[k] = min(1.3, self.btn_sweep_t[k] + dt * 2.4)

    def _toggle_ai_autoplay(self):
        self.ai_autoplay = not self.ai_autoplay
        self.ai_move_in = 0.0
        self.ai_status_txt = "KHỞI ĐỘNG BOT" if self.ai_autoplay else "TẮT"
        self.sound.play("hypercharge" if self.ai_autoplay else "step", 0.85)
        self.toast_txt = "AI TỰ CHƠI NHƯ HACK [F4]: BẬT (GODLIKE BOT)" if self.ai_autoplay else "AI TỰ CHƠI NHƯ HACK [F4]: TẮT (TRẢ LẠI QUYỀN ĐIỀU KHIỂN)"
        self.toast_t = 2.4
        if self.ai_autoplay and self.game_state == "PLAYING":
            self._add_callout("⚡ AI GODLIKE BOT ⚡", "AUTO-PLAY NHƯ HACK • PERFECT PARRY & COMBO TỐI THƯỢNG", COL_CYAN, dur=1.6)

    def _update_ai_autoplay(self, dt: float):
        """Bộ não AI Tự Chơi Như Hack (TAS / Godlike Bot): Perfect Parry, Deflect, Guillotine Chain, Auto-Jutsu & Finisher."""
        self.ai_action_cd = max(0.0, self.ai_action_cd - dt)
        self.ai_jutsu_cd = max(0.0, self.ai_jutsu_cd - dt)
        self.ai_jump_cd = max(0.0, self.ai_jump_cd - dt)
        self.ai_dash_cd = max(0.0, self.ai_dash_cd - dt)
        self.ai_move_in = 0.0

        living = [e for e in self.enemies if e.hp > 0]

        # 1. Ưu tiên tuyệt đối: Tung Cắt Cảnh Kết Liễu TFT 3.5s ngay khi Boss/Oni Vỡ Thế!
        for e in living:
            if e.is_finisher_ready() and abs(e.x - self.px) <= 230.0:
                self.facing = 1 if e.x >= self.px else -1
                self.ai_status_txt = "KẾT LIỄU TFT 3.5s!"
                self.activate_skill("EXECUTION_PINCH")
                return

        # 2. Hợp thể Kumori ngay khi đầy 100% Nộ & tung Ragebound Obliteration khi đông quái / Boss
        if self.rage >= 100.0 and self.kumori_timer <= 0.0:
            self.ai_status_txt = "HỢP THỂ KUMORI!"
            self.activate_skill("AWAKENING")
            return
        if (time.time() - self.last_ult_t) >= ULTIMATE_COOLDOWN and (
            any(e.kind == "DEMON_LORD" for e in living) or len(living) >= 3
        ):
            self.ai_status_txt = "RAGEBOUND OBLITERATION!"
            self.activate_skill("ULTIMATE_STORM")
            return

        # 3. Quét đạn địch (Frame-Perfect Deflect / Bát Quái Thần Khiên / Nhảy né sóng đất)
        enemy_projs = [
            pr for pr in self.projectiles
            if pr.alive and pr.kind in ("DEMON_ORB", "BOSS_METEOR", "BOSS_BLADE", "BOSS_SHOCKWAVE")
        ]
        near_projs = [pr for pr in enemy_projs if math.hypot(pr.x - self.px, pr.y - (self.py - 22)) <= 125.0]
        if (len(near_projs) >= 3 or (self.player_hp < self.player_max_hp * 0.62 and near_projs)) and self.vortex_barrier_timer <= 0.0 and self.ai_jutsu_cd <= 0.0:
            self.ai_status_txt = "○ BÁT QUÁI PHẢN 100% ĐẠN!"
            self.ai_jutsu_cd = 3.0
            self.activate_skill("JUTSU_CIRCLE")
            return

        for pr in sorted(near_projs, key=lambda p: math.hypot(p.x - self.px, p.y - (self.py - 22))):
            dist_p = math.hypot(pr.x - self.px, pr.y - (self.py - 22))
            if pr.kind == "DEMON_ORB" and dist_p <= 74.0 and self.slash_cd_timer <= 0.0:
                self.facing = 1 if pr.x >= self.px else -1
                self.ai_status_txt = "DEFLECT CẦU HẮC ÁM!"
                self.ai_action_cd = 0.12
                self.activate_skill("NORMAL_SLASH", 0.0)
                return
            if pr.kind == "BOSS_SHOCKWAVE" and abs(pr.x - self.px) <= 88.0 and self.on_ground and self.ai_jump_cd <= 0.0:
                self.ai_status_txt = "NHẢY NÉ SÓNG CHẤN!"
                self.ai_jump_cd = 0.36
                self.activate_skill("JUMP")
                return
            if pr.kind in ("BOSS_METEOR", "BOSS_BLADE") and dist_p <= 78.0 and self.vortex_barrier_timer <= 0.0:
                if not self.shield_active:
                    self.facing = 1 if pr.x >= self.px else -1
                    self.ai_status_txt = "PERFECT PARRY ĐẠN BOSS!"
                    self.ai_action_cd = 0.15
                    self.activate_skill("GUARD")
                    return

        # 4. Frame-Perfect Melee Parry (chặn đòn đúng khung 0.24s Perfect Parry Window!)
        for e in living:
            if e.state == "TELEGRAPH" and e.state_timer <= 0.20 and abs(e.x - self.px) <= (e.engage_dist + 48.0):
                if self.vortex_barrier_timer <= 0.0 and not self.shield_active:
                    self.facing = 1 if e.x >= self.px else -1
                    self.ai_status_txt = "PERFECT PARRY!"
                    self.ai_action_cd = 0.14
                    self.activate_skill("GUARD")
                    return

        # 5. Ghé Cổng Đền Torii hồi máu nếu HP < 78% và không bị áp sát
        if self.torii_shrine and not self.torii_shrine.activated and self.player_hp < self.player_max_hp * 0.78:
            d_shrine = self.torii_shrine.x - self.px
            safe_now = not any(abs(e.x - self.px) <= 85.0 for e in living)
            if safe_now and abs(d_shrine) <= 220.0:
                self.ai_status_txt = "HỒI PHỤC CỔNG TORII"
                if abs(d_shrine) > 14.0:
                    self.ai_move_in = 1.0 if d_shrine > 0 else -1.0
                return

        # 6. Hết quái trên màn -> Tự động tiến tới đợt quái kế tiếp (và tự bật nhảy vượt cột đá!)
        if not living:
            self.ai_move_in = 1.0
            self.ai_status_txt = "TIẾN QUÂN TỐC ĐỘ CAO"
            for w in self.walls:
                if 0 < (w.rect.left - self.px) <= 46 and self.on_ground and self.ai_jump_cd <= 0.0:
                    self.ai_jump_cd = 0.35
                    self.ai_status_txt = "NHẢY VƯỢT CỘT ĐÁ!"
                    self.activate_skill("JUMP")
                    break
            return

        # 7. Chọn mục tiêu tối ưu (ưu tiên quái Hypercharge để lấy Hyper Slash, sau đó quái gần nhất)
        hyp_near = [e for e in living if e.hypercharged and abs(e.x - self.px) <= 280.0]
        tgt = min(hyp_near, key=lambda e: abs(e.x - self.px)) if hyp_near else min(living, key=lambda e: abs(e.x - self.px))
        dx = tgt.x - self.px
        adx = abs(dx)
        self.facing = 1 if dx >= 0 else -1
        close_enemies = [e for e in living if abs(e.x - self.px) <= 130.0]
        left_near = any(e.x < self.px and (self.px - e.x) <= 74.0 for e in living)
        right_near = any(e.x > self.px and (e.x - self.px) <= 74.0 for e in living)

        # 8. Đổi vũ khí chiến thuật tự động (Song Đao phá giáp Oni / Trọng Kiếm khi đông quái / Katana linh hoạt)
        desired_wep = 1 if (tgt.kind == "ARMORED_ONI" and tgt.armor_intact and not self.hypercharge_ready) else (
            2 if (len(close_enemies) >= 2 and adx <= 95.0) else 0
        )
        if self.weapon_idx != desired_wep and self.ai_action_cd <= 0.0:
            self.ai_action_cd = 0.28
            self.ai_status_txt = f"ĐỔI {WEAPONS[desired_wep]['short']}!"
            self.activate_skill("WEAPON_SWITCH")
            return

        # 9. Phóng ngay Vạn Kiếm Quy Tông khi đã triệu hồi xong!
        if self.sword_array_state == "READY" and self.floating_swords:
            self.ai_status_txt = "VẠN KIẾM TỀ PHÁT!"
            self.activate_skill("SWORD_LAUNCH")
            return

        # 9b. Bị kẹp 2 phía -> Tung Z-Depth Force Push đẩy văng toàn bộ!
        if left_near and right_near and self.ai_action_cd <= 0.0:
            self.ai_action_cd = 0.36
            self.ai_status_txt = "Z-DEPTH FORCE PUSH!"
            self.activate_skill("FORCE_PUSH", 1.55)
            return

        # 10. SPAM LIÊN HOÀN MỌI TUYỆT KỸ & KẾT ẤN (Vạn Kiếm, 5 Ấn Chú, Hỏa Long, Lôi Độn) — mượt 60 FPS không đứng hình!
        if self.ai_jutsu_cd <= 0.0:
            self.ai_jutsu_cd = 0.78
            self.ai_jutsu_flip = (self.ai_jutsu_flip + 1) % 7
            step_j = self.ai_jutsu_flip
            if step_j == 0 and self.sword_array_state == "NONE" and not self.launched_swords:
                self.ai_status_txt = "VẠN KIẾM QUY TÔNG!"
                self.activate_skill("SWORD_SUMMON")
                return
            if step_j == 1:
                self.ai_status_txt = "★ NGŨ TINH BỘC PHÁ!"
                self.activate_skill("JUTSU_STAR")
                return
            if step_j == 2:
                self.ai_status_txt = "∨ LÔI THẦN GIÁNG THẾ!"
                self.activate_skill("JUTSU_V_SHAPE")
                return
            if step_j == 3:
                self.ai_status_txt = "✕ SONG ĐAO TUYỆT SÁT!"
                self.activate_skill("JUTSU_CROSS")
                return
            if step_j == 4 and tgt.kind != "TENGU":
                self.ai_status_txt = "― THUẤN BỘ PHONG TRẢM!"
                self.activate_skill("JUTSU_LINE")
                return
            if step_j == 5 and self.chakra >= 35.0:
                self.ai_status_txt = "HỎA LONG / LÔI ĐỘN!"
                self.activate_skill("FIREBALL_JUTSU" if (len(living) % 2 == 0) else "LIGHTNING_JUTSU")
                return
            if self.vortex_barrier_timer <= 0.0:
                self.ai_status_txt = "○ BÁT QUÁI THẦN KHIÊN!"
                self.activate_skill("JUTSU_CIRCLE")
                return
            self.ai_status_txt = "★ NGŨ TINH BỘC PHÁ!"
            self.activate_skill("JUTSU_STAR")
            return

        # 11. Săn Quỷ Bay Tengu trên không bằng chuỗi Guillotine Boost!
        if tgt.kind == "TENGU" and adx <= 120.0:
            if adx > 16.0:
                self.ai_move_in = 1.0 if dx > 0 else -1.0
            if self.on_ground and self.ai_jump_cd <= 0.0:
                self.ai_jump_cd = 0.30
                self.ai_status_txt = "NHẢY SĂN TENGU!"
                self.activate_skill("JUMP")
                return
            if (not self.on_ground) and adx <= 66.0 and self.slash_cd_timer <= 0.0:
                self.ai_action_cd = 0.10
                self.ai_status_txt = "GUILLOTINE BOOST!"
                self.activate_skill("NORMAL_SLASH", 2.35)
                return

        # 12. Cận chiến Trọng Trảm Hỏa Diễm (speed=2.35 -> 180% DMG + Hất tung) hoặc áp sát nhanh
        reach = 86.0 if tgt.kind == "DEMON_LORD" else 56.0
        if adx <= reach:
            if self.slash_cd_timer <= 0.0 and self.ai_action_cd <= 0.0:
                spd_val = 2.35 if self.weapon_idx != 1 else 0.0
                self.ai_action_cd = 0.09
                self.ai_status_txt = "TRỌNG TRẢM HỎA DIỄM!" if spd_val > 1.8 else "SONG ĐAO LIÊN TRẢM!"
                self.activate_skill("NORMAL_SLASH", spd_val)
            elif adx > reach * 0.65:
                self.ai_move_in = 1.0 if dx > 0 else -1.0
        else:
            self.ai_move_in = 1.0 if dx > 0 else -1.0
            if adx > 135.0 and self.ai_dash_cd <= 0.0:
                self.ai_dash_cd = 0.72
                self.ai_status_txt = "LƯỚT BÓNG ÁP SÁT!"
                self.activate_skill("SHADOW_DASH", self.facing * 1.5)
            elif adx > 105.0 and self.ai_action_cd <= 0.0 and self.chakra >= 25.0:
                self.ai_action_cd = 0.38
                self.ai_status_txt = "PHI TIÊU RỈA MÁU!"
                self.activate_skill("SHURIKEN")

    def _detonate_planted_swords(self):
        """Thanh kiếm cuối cùng chạm mục tiêu: lóe màn hình vàng-trắng 0.12s & nổ đồng loạt toàn bộ kiếm cắm trên sàn!"""
        self.sound.play("finisher_boom", 1.0)
        self.vfx.screen_flash(COL_GOLD, 0.12)
        self._shake(0.42, 9.5)
        blast_xs = [ps["x"] for ps in self.planted_swords] if self.planted_swords else [self.px + self.facing * 140.0]
        for idx_p, bx in enumerate(blast_xs):
            if idx_p % 2 == 0:
                self.vfx.add_shockwave(bx, GROUND_Y - 6, 78, COL_GOLD, dur=0.38)
                self.vfx.add_shockwave(bx, GROUND_Y, 64, COL_CYAN, style="GROUND", dur=0.34)
                self.vfx.add_curved_sparks(bx, GROUND_Y - 8, COL_GOLD, 8, 220.0)
        for e in list(self.enemies):
            if e.hp > 0:
                in_blast = any(abs(e.x - bx) <= 115.0 for bx in blast_xs) or abs(e.x - self.px) <= 300.0
                if in_blast:
                    pdir = 1 if e.x >= self.px else -1
                    self._register_combo()
                    self._gain_rage(10.0)
                    e.state = "STUNNED"
                    e.state_timer = max(e.state_timer, 1.4)
                    self.vfx.add_curved_sparks(e.x, e.center_y(), COL_GOLD, 12, 240.0)
                    self._damage_enemy(e, 65, hyper=True, weapon_breaks_armor=True, knock_vx=pdir * 280.0, knock_vy=-220.0)
        self.vfx.add_float("VẠN KIẾM BỘC PHÁ!", self.px + self.facing * 90, self.py - 76, COL_GOLD, big=True)
        # Giữ kiếm cắm mờ nhẹ thêm 0.35s sau vụ nổ rồi tan biến
        for ps in self.planted_swords:
            ps["life"] = min(ps["life"], 0.35)

    def _complete_awakening_transform(self):
        """Hoàn tất 1.4s gồng Ki kiểu Songoku: phát nổ trầm, lóe vàng-tím, đẩy văng quái 240px & bật Super Rage 15s!"""
        self.rage = 0.0
        self.kumori_timer = 15.0
        self.hypercharge_ready = True
        self.chakra = self.max_chakra
        self.invuln_timer = max(self.invuln_timer, 0.9)
        self.transform_rocks.clear()
        self.pstate = "IDLE" if self.on_ground else "JUMP"
        self.sound.play("finisher_boom", 1.0)
        self.sound.play("kumori", 1.0)
        self.vfx.screen_flash(COL_GOLD, 0.34)
        self.vfx.add_shockwave(self.px, self.py - 22, 175, COL_GOLD, dur=0.46)
        self.vfx.add_shockwave(self.px, self.py - 22, 138, COL_PURPLE, dur=0.42)
        self.vfx.add_shockwave(self.px, GROUND_Y, 150, COL_GOLD, style="GROUND", dur=0.42)
        self.vfx.add_curved_sparks(self.px, self.py - 22, COL_GOLD, 28, 290.0)
        self.vfx.add_curved_sparks(self.px, self.py - 22, COL_PURPLE, 22, 250.0)
        self._shake(0.45, 10.0)
        for e in list(self.enemies):
            if e.hp > 0 and abs(e.x - self.px) <= 240.0:
                pdir = 1 if e.x >= self.px else -1
                e.knockback_vx = pdir * (240.0 if e.kind == "DEMON_LORD" else 420.0)
                if e.kind not in ("TENGU", "DEMON_LORD"):
                    e.vy = -210.0
                e.state = "STUNNED"
                e.state_timer = max(e.state_timer, 1.6)
                self._register_combo()
                self._damage_enemy(e, 45, hyper=True, knock_vx=pdir * 380.0, knock_vy=-195.0)
        self._mark_dojo("KUMORI")
        self._add_callout("SUPER RAGE • GIẢI PHÓNG NỘ KHÍ!", "15 GIÂY SIÊU BIẾN HÌNH • SÁT THƯƠNG x1.5 & SÉT KI", COL_GOLD, dur=2.0)
        self.vfx.add_float("SUPER RAGE AWAKENED (15s)!", self.px, self.py - 72, COL_GOLD, big=True)

    def update(self, dt: float):
        real_dt = min(0.05, dt)
        self.anim_time += real_dt
        for attr in ("shake_t", "hitstop_t", "slowmo_t", "invuln_timer", "wall_jump_lock", "toast_t", "shot_flash_t", "slash_cd_timer"):
            val = getattr(self, attr)
            if val > 0:
                setattr(self, attr, max(0.0, val - real_dt))
        if self.slash_chain_t > 0:
            self.slash_chain_t = max(0.0, self.slash_chain_t - real_dt)
            if self.slash_chain_t <= 0:
                self.slash_step = 0
        if self.combo_decay > 0 and self.game_state == "PLAYING":
            self.combo_decay = max(0.0, self.combo_decay - real_dt)
            if self.combo_decay <= 0:
                self.combo_count = 0
        if self.style_pulse > 0:
            self.style_pulse = max(0.0, self.style_pulse - real_dt * 3.8)
        self.player_hp_trail = lerp(self.player_hp_trail, float(self.player_hp), min(1.0, 4.8 * real_dt))
        self._update_fluid_ui(real_dt)
        self.bg_world.update(real_dt)
        # Nền sống động ở Menu: mây trôi chậm, cánh hoa anh đào, lá trúc & tàn lửa bay chéo màn hình
        if self.game_state in ("START", "STAGE_SELECT"):
            for cl in self.menu_clouds:
                cl[0] -= cl[4] * real_dt
                if cl[0] + cl[2] < -40:
                    cl[0] = float(SCREEN_WIDTH + random.uniform(20, 140))
                    cl[1] = random.uniform(35, 290)
            for lf in self.menu_leaves:
                lf[0] += lf[2] * real_dt
                lf[1] += lf[3] * real_dt
                lf[4] += 2.6 * real_dt
                if lf[0] < -40 or lf[1] > SCREEN_HEIGHT + 20:
                    lf[0] = random.uniform(360, SCREEN_WIDTH + 100)
                    lf[1] = random.uniform(-45, SCREEN_HEIGHT * 0.40)

        # Nhận cử chỉ từ luồng Webcam nền (bật chế độ Vẽ Chưởng & Gồng Ki khi đang PLAYING)
        self.hand_ctrl.set_spellcasting_enabled(self.game_state == "PLAYING")
        self.hand_ctrl.set_awakening_ready(self.game_state == "PLAYING" and self.rage >= 100.0 and self.kumori_timer <= 0.0 and self.transform_timer <= 0.0)
        self.hand_ctrl.set_swords_ready(self.game_state == "PLAYING" and self.sword_array_state == "READY" and len(self.floating_swords) > 0)
        skills, self.cam_surf, self.raw_gesture, self.confirmed_gesture, self.move_state, _idx_dx, self.last_skill_time, ctrl_ult, self.streak_count = self.hand_ctrl.poll_skills()
        self.analog_move = self.hand_ctrl.get_control_status()
        self.last_ult_t = max(self.last_ult_t, ctrl_ult)

        # Trạng thái STATE_INTRO (Video Mở Đầu Điện Ảnh + Bỏ qua bằng 5 ngón tay)
        if self.game_state == STATE_INTRO:
            if self.intro_player.update(real_dt, open_palm_skip=self.hand_ctrl.get_open_palm_active(), sound_mgr=self.sound):
                self.game_state = "START"
                self.screen_enter_t = 0.0
                self.cursor_grace = 0.45
                self.sound.start_bgm()
            return

        if any(sk == "PAUSE_TOGGLE" for sk, _p, _t in skills) and self.game_state in ("PLAYING", "PAUSE"):
            self.activate_skill("PAUSE_TOGGLE")
            return

        if self.game_state in ("START", "STAGE_SELECT", "PAUSE", "GAME_OVER", "VICTORY"):
            self.sound.update_adaptive_bgm(real_dt, in_combat=False)
            self._update_cursor(real_dt)
            return
        if self.game_state == "STAGE_INTRO":
            self.stage_story_elapsed += real_dt
            self.intro_banner_t = max(0.0, self.stage_story_dur - self.stage_story_elapsed)
            if self.stage_story_elapsed >= 0.45 and self.hand_ctrl.get_open_palm_active():
                self.intro_banner_t = 0.0
            if self.intro_banner_t <= 0:
                self.game_state = "PLAYING"
            return
        if self.game_state == "STAGE_CLEAR":
            self.vfx.update(real_dt)
            self.clear_timer -= real_dt
            if self.clear_timer <= 0:
                if self.game_mode == "SURVIVAL":
                    self.start_survival_wave(self.survival_wave + 1)
                else:
                    self.start_stage(self.stage + 1)
            return
        if self.game_state != "PLAYING":
            return

        # Cắt cảnh Cut-in 0.45s & Kết Liễu Boss 3.5s
        ready_payload, fin_done = self.cutscene.update(real_dt, sound_mgr=self.sound)
        if ready_payload and ready_payload.get("kind") == "OBLITERATION":
            self._execute_obliteration()
        if fin_done:
            tgt = self.cutscene.finisher_target
            self.cutscene.finisher_target = None
            if tgt and tgt.hp > 0:
                self._damage_enemy(tgt, tgt.hp + 999, hyper=True, from_finisher=True)
            return
        if self.cutscene.finisher_active or self.cutscene.cutin_timer > 0:
            return

        is_air_casting_now, air_pts_now, _air_f_now = self.hand_ctrl.get_air_draw_state()
        focus_slow = 0.40 if (is_air_casting_now and len(air_pts_now) >= 6 and not self.ai_autoplay) else 1.0
        sim_scale = 0.0 if self.hitstop_t > 0 else (SLOWMO_SCALE if self.slowmo_t > 0 else focus_slow)
        sim_dt = real_dt * sim_scale
        self.vfx.update(sim_dt)

        # Bộ đếm ngược thời gian màn chơi (Ninja Gaiden Timer) + theo dõi Huy Hiệu Tốc Độ
        if self.game_mode != "DOJO":
            self.stage_elapsed += sim_dt
            self.stage_timer = max(0.0, self.stage_timer - sim_dt)
            if self.stage_timer <= 0:
                self._damage_player(999, "HẾT GIỜ!")
                return
        else:
            self.chakra = min(self.max_chakra, self.chakra + 28.0 * real_dt)
            if self.kumori_timer <= 0:
                self.rage = min(100.0, self.rage + 16.0 * real_dt)
            self.player_hp = min(self.player_max_hp, self.player_hp + 15.0 * real_dt)

        # Âm thanh Thích Ứng 3 tầng: Sáo trúc/mưa tĩnh lặng <-> Taiko 145 BPM <-> Boss Theme 165 BPM
        is_boss = any((e.hp > 0 and e.is_boss) for e in self.enemies)
        in_combat = is_boss or any((e.hp > 0 and abs(e.x - self.px) <= 460.0) for e in self.enemies)
        self.sound.update_adaptive_bgm(real_dt, in_combat=in_combat, is_boss=is_boss)

        dcfg_u = DIFFICULTY_CONFIGS.get(self.difficulty, DIFFICULTY_CONFIGS["NORMAL"])
        self.chakra = min(self.max_chakra, self.chakra + 5.5 * dcfg_u.get("chakra_mult", 1.0) * sim_dt)
        if dcfg_u.get("hp_regen", 0.0) > 0.0 and self.player_hp > 0:
            self.player_hp = min(self.player_max_hp, self.player_hp + dcfg_u["hp_regen"] * sim_dt)
        # Cập nhật VẠN KIẾM QUY TÔNG (20 thanh kiếm ánh sáng 2 lớp 3D & kiếm đã phóng)
        if self.sword_array_state in ("SUMMONING", "READY"):
            if self.sword_array_state == "SUMMONING":
                self.sword_summon_t = max(0.0, self.sword_summon_t - real_dt)
                if self.sword_summon_t <= 0.0:
                    self.sword_array_state = "READY"
            else:
                self.sword_ready_t = max(0.0, self.sword_ready_t - sim_dt)
                if self.sword_ready_t <= 0.0:
                    self.activate_skill("SWORD_LAUNCH")
            living_sw = [e for e in self.enemies if e.hp > 0]
            near_e = min(living_sw, key=lambda e: abs(e.x - self.px)) if living_sw else None
            sky_anchor_x = max(120.0, min(WORLD_WIDTH - 120.0, self.px + self.facing * 95.0))
            el_sum = 1.0 - self.sword_summon_t
            for sw in self.floating_swords:
                sw["alpha"] = max(0.0, min(1.0, (el_sum - sw["spawn_delay"]) / 0.22)) if self.sword_array_state == "SUMMONING" else 1.0
                vib = math.sin(self.anim_time * 20.0 + sw["phase"]) * 2.4
                sw["x"] = max(24.0, min(WORLD_WIDTH - 24.0, sky_anchor_x + sw["sky_dx"]))
                sw["y"] = sw["sky_y"] + vib
                if near_e is not None:
                    sw["aim_ang"] = math.atan2(near_e.center_y() - sw["y"], near_e.x - sw["x"])
                else:
                    sw["aim_ang"] = math.pi * 0.5 + (0.14 if self.facing >= 0 else -0.14)

        if self.launched_swords:
            alive_ls = []
            living_all = [e for e in self.enemies if e.hp > 0]
            for idx_ls, ls in enumerate(self.launched_swords):
                if ls["delay"] > 0.0:
                    ls["delay"] -= sim_dt
                    alive_ls.append(ls)
                    continue
                if not ls["launched"]:
                    ls["launched"] = True
                    if idx_ls % 2 == 0:
                        self.sound.play("finisher_whoosh", 0.52)
                ls["life"] -= sim_dt
                if ls["life"] <= 0.0:
                    continue
                # Quỹ đạo cong homing mượt: lao về phía địch gần nhất / Boss, xuyên qua rồi cắm xuống GROUND_Y!
                tgt = ls.get("tgt")
                if (tgt is None or tgt.hp <= 0) and living_all:
                    tgt = min(living_all, key=lambda e: abs(e.x - ls["x"]))
                    ls["tgt"] = tgt
                if tgt is not None and tgt.hp > 0 and id(tgt) not in ls["hit_ids"]:
                    tx_h, ty_h = tgt.x, tgt.center_y() + 8.0
                else:
                    tx_h, ty_h = ls["fallback_x"], float(GROUND_Y + 6.0)
                des_a = math.atan2(ty_h - ls["y"], tx_h - ls["x"])
                spd = ls["spd"]
                ls["vx"] = lerp(ls["vx"], math.cos(des_a) * spd, min(1.0, 10.5 * sim_dt))
                ls["vy"] = lerp(ls["vy"], math.sin(des_a) * spd, min(1.0, 10.5 * sim_dt))
                # Đảm bảo kiếm luôn chúi dần xuống mặt sàn sau khi xuyên mục tiêu
                if ls["hit_ids"]:
                    ls["vy"] = max(ls["vy"], 240.0)
                ls["ang"] = math.atan2(ls["vy"], ls["vx"])
                ls["x"] += ls["vx"] * sim_dt
                ls["y"] += ls["vy"] * sim_dt
                ls["trail"].append((ls["x"], ls["y"]))

                # Xuyên qua kẻ địch (không biến mất mà tiếp tục lao xuống cắm mặt đất!)
                for e in list(self.enemies):
                    if e.hp > 0 and id(e) not in ls["hit_ids"]:
                        if abs(e.x - ls["x"]) <= (e.w * 0.55 + 14) and abs(e.center_y() - ls["y"]) <= (e.h * 0.55 + 14):
                            ls["hit_ids"].add(id(e))
                            self._register_combo()
                            self._gain_rage(4.0)
                            self.vfx.add_curved_sparks(ls["x"], ls["y"], COL_CYAN if ls["layer"] == 0 else COL_GOLD, 6, 165.0)
                            self._damage_enemy(e, 22 if ls["layer"] == 1 else 18, hyper=False, weapon_breaks_armor=True, knock_vx=(1 if ls["vx"] >= 0 else -1) * 90.0, knock_vy=-45.0)

                # Chạm mặt đất (GROUND_Y) -> Cắm nghiêng lại trên sàn trong 1.2 giây kèm tia lửa cong!
                if ls["y"] >= GROUND_Y:
                    plant_x = max(24.0, min(WORLD_WIDTH - 24.0, ls["x"]))
                    plant_ang = max(0.35, min(math.pi - 0.35, ls["ang"]))
                    self.planted_swords.append({
                        "x": plant_x,
                        "y": float(GROUND_Y),
                        "ang": plant_ang,
                        "length": ls["length"],
                        "layer": ls["layer"],
                        "life": 1.2,
                        "phase": random.uniform(0.0, math.tau),
                    })
                    self.vfx.add_curved_sparks(plant_x, GROUND_Y - 2, COL_GOLD if ls["layer"] == 1 else COL_CYAN, 6, 155.0)
                    self.vfx.add_shockwave(plant_x, GROUND_Y, 20, COL_CYAN, style="GROUND", dur=0.18)
                elif -60 <= ls["x"] <= WORLD_WIDTH + 60 and ls["y"] >= -120:
                    alive_ls.append(ls)
            self.launched_swords = alive_ls

            # Thanh kiếm cuối cùng vừa chạm mục tiêu / cắm đất -> ĐỒNG LOẠT PHÁT NỔ TOÀN BỘ 20 KIẾM!
            if self.sword_volley_active and len(self.launched_swords) == 0:
                self.sword_volley_active = False
                self._detonate_planted_swords()

        if self.planted_swords:
            for ps in self.planted_swords:
                ps["life"] -= real_dt
            self.planted_swords = [ps for ps in self.planted_swords if ps["life"] > 0.0]

        # Cập nhật tia sét Super Saiyan giật lách tách mỗi 0.08s khi đang gồng Ki hoặc đang biến hình!
        if self.transform_timer > 0 or self.kumori_timer > 0:
            self.ssj_spark_t -= real_dt
            if self.ssj_spark_t <= 0.0:
                self.ssj_spark_t = 0.08
                self.ssj_bolts = []
                n_bolts = 3 if self.transform_timer > 0 else 2
                for bi in range(n_bolts):
                    a1 = random.uniform(0.0, math.tau)
                    a2 = a1 + random.uniform(0.8, 2.2)
                    r1 = random.uniform(12.0, 26.0)
                    r2 = random.uniform(18.0, 34.0)
                    p1 = (math.cos(a1) * r1, -22.0 + math.sin(a1) * r1 * 1.15)
                    p2 = (math.cos(a2) * r2, -22.0 + math.sin(a2) * r2 * 1.15)
                    bcol = COL_GOLD if (bi % 2 == 0) else COL_CYAN
                    self.ssj_bolts.append((_gen_lightning(p1, p2, segs=5, jitter=5.5), bcol))
        else:
            self.ssj_bolts = []
        if self.kumori_timer > 0:
            self.kumori_timer = max(0.0, self.kumori_timer - real_dt)
        if self.transform_timer > 0:
            self.transform_timer = max(0.0, self.transform_timer - real_dt)
            u_tr = 1.0 - (self.transform_timer / max(0.1, self.transform_max))
            self._shake(0.10, lerp(2.0, 9.0, u_tr))
            self.invuln_timer = max(self.invuln_timer, 0.7)
            self.pvx = 0.0
            self.transform_rock_cd -= real_dt
            if self.transform_rock_cd <= 0.0:
                self.transform_rock_cd = 0.065
                self.transform_rocks.append({
                    "x": self.px + random.uniform(-78.0, 78.0),
                    "y": float(GROUND_Y - random.uniform(1.0, 8.0)),
                    "vx": random.uniform(-16.0, 16.0),
                    "vy": -random.uniform(32.0, 82.0),
                    "size": random.choice((3, 4, 5, 6)),
                    "phase": random.uniform(0.0, math.tau),
                    "col": random.choice(((74, 62, 86), (105, 86, 118), (145, 118, 72))),
                })
                self.vfx.add_curved_sparks(self.px + random.uniform(-24, 24), self.py - random.uniform(6, 36), COL_GOLD if random.random() < 0.6 else COL_PURPLE, 4, 140.0 + 110.0 * u_tr)
                if random.random() < 0.45:
                    self.vfx.add_shockwave(self.px, GROUND_Y, int(45 + 65 * u_tr), COL_GOLD if u_tr > 0.5 else COL_PURPLE, style="GROUND", dur=0.22)
            for rk in self.transform_rocks:
                rk["x"] += (rk["vx"] + math.sin(self.anim_time * 10.0 + rk["phase"]) * 18.0) * real_dt
                rk["y"] += rk["vy"] * real_dt
                rk["vy"] -= 28.0 * real_dt
            self.transform_rocks = [rk for rk in self.transform_rocks if rk["y"] > (GROUND_Y - 190)]
            if self.transform_timer <= 0.0:
                self._complete_awakening_transform()
            return
        if self.vortex_barrier_timer > 0:
            self.vortex_barrier_timer = max(0.0, self.vortex_barrier_timer - real_dt)
            # Bát Quái Thần Khiên: Đẩy lùi quái áp sát & phản 100% đạn địch!
            for e in self.enemies:
                if e.hp > 0 and abs(e.x - self.px) < 76.0:
                    pdir = 1 if e.x >= self.px else -1
                    e.knockback_vx = pdir * 260.0
            for pr in self.projectiles:
                if pr.alive and pr.kind in ("DEMON_ORB", "BOSS_METEOR", "BOSS_BLADE", "BOSS_SHOCKWAVE"):
                    if math.hypot(pr.x - self.px, pr.y - (self.py - 22)) <= 62.0:
                        pr.kind = "DEFLECTED_ORB"
                        pr.vx = (1 if pr.x >= self.px else -1) * max(260.0, abs(pr.vx) * 1.6)
                        pr.vy = -abs(pr.vy) * 0.4
                        pr.damage = 85
                        pr.life = 2.4
                        self.deflects += 1
                        self.sound.play("deflect", 0.95)
                        self.vfx.add_shockwave(pr.x, pr.y, 34, COL_GOLD, dur=0.22)
                        self.vfx.add_float("PHẢN ĐÒN BÁT QUÁI!", pr.x, pr.y - 18, COL_GOLD)
        if self.shield_active:
            self.guard_elapsed += sim_dt
        else:
            self.guard_elapsed = 9.9

        for sk, prm, _ts in skills:
            self.activate_skill(sk, prm)
            if self.game_state != "PLAYING" or self.cutscene.finisher_active or self.cutscene.cutin_timer > 0:
                return

        # Chế độ AI Tự Chơi Như Hack (Godlike Bot [F4]): chống đứng hình hitstop & giới hạn pool đạn giữ 60 FPS tuyệt đối!
        if self.ai_autoplay:
            self.chakra = min(self.max_chakra, self.chakra + 18.0 * real_dt)
            self._update_ai_autoplay(sim_dt)
            if self.hitstop_t > 0.02:
                self.hitstop_t = 0.0
            if len(self.projectiles) > 42:
                self.projectiles = self.projectiles[-32:]
            if len(self.vfx.floats) > 10:
                self.vfx.floats = self.vfx.floats[-8:]
            if len(self.vfx.pixels) > 95:
                self.vfx.pixels = self.vfx.pixels[-65:]
            if self.game_state != "PLAYING" or self.cutscene.finisher_active or self.cutscene.cutin_timer > 0:
                return

        # Di chuyển đầm chắc (~55% tốc độ, gia tốc mượt & ma sát cao dừng gọn trong 3-4 frame)
        keys = pygame.key.get_pressed()
        if self.ai_autoplay:
            move_in = max(-1.0, min(1.0, self.ai_move_in))
        else:
            move_in = 1.0 if keys[pygame.K_RIGHT] else (-1.0 if keys[pygame.K_LEFT] else max(-1.0, min(1.0, self.analog_move)))
        prev_x, prev_y = self.px, self.py

        if self.pstate == "DASH":
            self.px += self.dash_vx * sim_dt
            self.dash_vx *= max(0.0, 1.0 - 2.6 * sim_dt)
            self.dash_trail_t += sim_dt
            if self.dash_trail_t >= 0.05:
                self.dash_trail_t = 0.0
                self.vfx.add_afterimage(self.sprites.kenji["DASH" if self.facing > 0 else "DASH_L"], self.px, self.py, COL_CYAN)
        elif self.wall_jump_lock > 0:
            self.px += self.pvx * sim_dt
        else:
            if abs(move_in) > 0.05 and self.pstate not in ("GUARD", "HURT"):
                self._mark_dojo("MOVE")
                self.facing = 1 if move_in > 0 else -1
                target_vx = move_in * KENJI_MAX_SPEED
                dv = target_vx - self.pvx
                max_step = KENJI_ACCEL * sim_dt
                if abs(dv) <= max_step:
                    self.pvx = target_vx
                else:
                    self.pvx += max_step if dv > 0 else -max_step
            else:
                # Tăng ma sát mặt đất: dừng lại gọn gàng trong 3-4 frame khi tay về vùng đứng yên!
                fric = (KENJI_GROUND_FRICTION if self.on_ground else KENJI_AIR_FRICTION) * sim_dt
                if abs(self.pvx) <= fric:
                    self.pvx = 0.0
                else:
                    self.pvx -= fric if self.pvx > 0 else -fric

            self.px += self.pvx * sim_dt
            if self.on_ground and abs(self.pvx) > 12.0 and self.pstate in ("IDLE", "SPRINT"):
                self.pstate = "SPRINT"
                self.step_t += sim_dt
                if self.step_t >= 0.22:
                    self.step_t = 0.0
                    self.sound.play("step", 0.7)
                    self.vfx.add_pixel_explosion(self.px - self.facing * 6, self.py, (COL_GRAY, COL_ORANGE), 3)
            elif self.on_ground and abs(self.pvx) <= 12.0 and self.pstate == "SPRINT":
                self.pstate = "IDLE"

        self.px = max(18.0, min(WORLD_WIDTH - 24.0, self.px))

        # Kiểm tra va chạm ngang với Cột Đền (chỉ chặn ngang khi Kage thấp hơn đỉnh cột; cho phép nhảy đậu lên đỉnh cột!)
        self.wall_cling_dir = 0
        kenji_r = pygame.Rect(int(self.px - 9), int(self.py - 38), 18, 36)
        for w in self.walls:
            if kenji_r.colliderect(w.rect) and self.py > (w.rect.top + 8):
                if prev_x <= w.rect.left:
                    self.px = float(w.rect.left - 9)
                    if not self.on_ground and self.pvy > -40:
                        self.wall_cling_dir = 1
                elif prev_x >= w.rect.right:
                    self.px = float(w.rect.right + 9)
                    if not self.on_ground and self.pvy > -40:
                        self.wall_cling_dir = -1

        # Trọng lực & trượt tường êm (Wall Cling Slide)
        if not self.on_ground or self.py < GROUND_Y:
            self.pvy += GRAVITY * sim_dt
            if self.wall_cling_dir != 0 and self.pvy > KENJI_WALL_SLIDE_MAX:
                self.pvy = KENJI_WALL_SLIDE_MAX
                if random.random() < 0.35:
                    self.vfx.add_pixel_explosion(self.px + self.wall_cling_dir * 8, self.py - 18, (COL_CYAN, COL_WHITE), 1)
            self.py += self.pvy * sim_dt

        # Đứng trên Đỉnh Cột Đền & Mái Ngói Tầng Trên (Roof Platforms)
        landed = False
        if self.pvy >= 0 and not keys[pygame.K_DOWN] and self.move_state != "CROUCH":
            for w in self.walls:
                if (w.rect.left - 8) <= self.px <= (w.rect.right + 8) and prev_y <= (w.rect.top + 10) and self.py >= w.rect.top:
                    self.py = float(w.rect.top)
                    self.pvy = 0.0
                    self.on_ground = True
                    self.air_jumps_left = 1
                    landed = True
                    break
            if not landed:
                for pl in self.platforms:
                    if (pl.x - 6) <= self.px <= (pl.x + pl.w + 6) and prev_y <= (pl.y + 8) and self.py >= pl.y:
                        self.py = float(pl.y)
                        self.pvy = 0.0
                        self.on_ground = True
                        self.air_jumps_left = 1
                        landed = True
                        break
            if landed and self.pstate in ("JUMP", "AIR_SLASH"):
                self.pstate = "IDLE"
        if not landed and self.on_ground and self.py < GROUND_Y - 2:
            on_plat = any((pl.x - 6) <= self.px <= (pl.x + pl.w + 6) and abs(self.py - pl.y) < 8 for pl in self.platforms)
            on_wall_top = any((w.rect.left - 8) <= self.px <= (w.rect.right + 8) and abs(self.py - w.rect.top) < 8 for w in self.walls)
            if not (on_plat or on_wall_top):
                self.on_ground = False
        if self.py >= GROUND_Y:
            if not self.on_ground:
                self.sound.play("step", 1.0)
                self.vfx.add_shockwave(self.px, GROUND_Y, 26, COL_CYAN, style="GROUND", dur=0.22)
            self.py = float(GROUND_Y)
            self.pvy = 0.0
            self.on_ground = True
            self.air_jumps_left = 1
            if self.pstate in ("JUMP", "AIR_SLASH"):
                self.pstate = "IDLE"

        if self.ptimer > 0:
            self.ptimer -= sim_dt
            if self.ptimer <= 0:
                self.pstate = "IDLE" if self.on_ground else "JUMP"
                self.shield_active = False

        # Cập nhật vật lý 8 đốt băng trán đỏ bay dài sau lưng Kenji
        ax, ay = self.px - self.facing * 4, self.py - 34
        self.scarf_nodes[0] = [ax, ay]
        for i in range(1, len(self.scarf_nodes)):
            px0, py0 = self.scarf_nodes[i - 1]
            cx0, cy0 = self.scarf_nodes[i]
            tx = px0 - self.facing * 5.2
            ty = py0 + math.sin(self.anim_time * 14.0 - i * 0.85) * 1.8 - (1.8 if not self.on_ground else 0.0)
            self.scarf_nodes[i] = [cx0 + (tx - cx0) * min(1.0, 22.0 * real_dt), cy0 + (ty - cy0) * min(1.0, 22.0 * real_dt)]

        # Camera cuộn mượt theo tốc độ Ninja Gaiden
        max_cam = float(WORLD_WIDTH - PIXEL_W) if self.game_mode == "STORY" else 0.0
        target_cam = max(0.0, min(max_cam, self.px - PIXEL_W * CAMERA_LEAD_RATIO))
        self.camera_x += (target_cam - self.camera_x) * min(1.0, 9.0 * real_dt)

        # Mở khóa các đợt quái vật tiếp theo trên bản đồ Story
        if self.game_mode == "STORY" and self.wave_idx + 1 < len(self.wave_triggers):
            nxt_x = float(self.wave_triggers[self.wave_idx + 1]["x"])
            if self.px >= nxt_x - 360.0:
                self.wave_idx += 1
                self._spawn_wave(self.wave_idx)
                boss_sp = next((e for e in self.enemies if e.is_boss), None)
                if boss_sp is not None:
                    self._add_callout("BOSS XUẤT HIỆN!", boss_sp.name.upper(), COL_CRIMSON_HP, dur=2.1)
                else:
                    self._add_callout(f"WAVE {self.wave_idx + 1}", self.stage_title, COL_CYAN, dur=1.45)

        # Cập nhật vật lý Lồng Đèn & Cờ Phướn (Pendulum Physics) + Vùng Lửa Cháy Lan + Ragdoll + Cổng Đền Torii
        cur_p_vx = (self.px - prev_x) / max(1e-4, sim_dt) if sim_dt > 0 else 0.0
        for prop in self.hanging_props:
            res = prop.update(sim_dt, self.anim_time, self.px, self.py, cur_p_vx)
            if res and res[0] == "SPAWN_FIRE":
                fx = res[1]
                self.fire_zones.append(FireZone(fx, width=84.0, duration=3.8))
                self.sound.play("explosion", 0.72)
                self.vfx.add_pixel_explosion(fx, GROUND_Y - 4, (COL_ORANGE, COL_DEMON_RED, COL_GOLD), 16)
                self.vfx.add_lava_crack(fx, 2.2)
                self.vfx.add_float("LỬA CHÁY LAN!", fx, GROUND_Y - 38, COL_ORANGE)
        self.hanging_props = [p for p in self.hanging_props if p.alive]

        for fz in list(self.fire_zones):
            if not fz.update(sim_dt):
                self.fire_zones.remove(fz)
                continue
            if fz.can_burn():
                for e in list(self.enemies):
                    if e.hp > 0 and abs(e.x - fz.x) <= fz.width * 0.55 and abs(e.y - GROUND_Y) <= 44.0:
                        self.vfx.add_curved_sparks(e.x, e.center_y(), COL_ORANGE, 4, 110.0)
                        self._damage_enemy(e, 14, hyper=False)

        self.ragdolls = [rg for rg in self.ragdolls if rg.update(sim_dt, self.vfx)]

        if self.torii_shrine and self.torii_shrine.update(sim_dt, self.px, self.py):
            heal_hp = int(round(self.player_max_hp * 0.50))
            self.player_hp = min(self.player_max_hp, self.player_hp + heal_hp)
            self.chakra = min(self.max_chakra, self.chakra + self.max_chakra * 0.50)
            self.checkpoint_active = True
            self.checkpoint_x = self.torii_shrine.x
            self.checkpoint_used_respawn = False
            self.sound.play("shrine_heal", 1.0)
            self.vfx.add_shockwave(self.torii_shrine.x, GROUND_Y - 26, 86, COL_GREEN)
            self.vfx.add_curved_sparks(self.torii_shrine.x, GROUND_Y - 36, COL_GOLD, 18, 185.0)
            self.vfx.add_float("+50% HP/CHAKRA • CHECKPOINT!", self.torii_shrine.x, GROUND_Y - 82, COL_GREEN, big=True)
            self.toast_txt = "CỔNG ĐỀN TORII: HỒI 50% HP/CHAKRA & LƯU ĐIỂM HỒI SINH!"
            self.toast_t = 2.6

        # Cập nhật tia năng lượng Hypercharge bay vào kiếm Kenji
        for orb in list(self.energy_orbs):
            if orb.update(real_dt, self.px + self.facing * 8, self.py - 22):
                self.vfx.add_curved_sparks(self.px + self.facing * 8, self.py - 22, COL_GOLD, 6, 120.0)
        self.energy_orbs = [o for o in self.energy_orbs if o.alive]

        # Cập nhật Quái vật Ma Giới & Boss
        for e in list(self.enemies):
            if e.hp <= 0:
                continue
            ev = e.update(sim_dt, self.px, self.py)
            if ev:
                self._resolve_enemy_event(e, ev)
                if self.game_state != "PLAYING":
                    return

        # Cập nhật Đạn & Va chạm
        for pr in self.projectiles:
            pr.update(sim_dt)
            if not pr.alive:
                if pr.kind == "STAR_ORB":
                    # Quả cầu Ngũ Tinh Bộc Phá nổ tinh vân rực rỡ diện rộng!
                    self.sound.play("explosion", 0.88)
                    self.vfx.add_pixel_explosion(pr.x, min(float(GROUND_Y), pr.y), (COL_GOLD, COL_PURPLE, COL_ORANGE, COL_WHITE), 22)
                    self.vfx.add_shockwave(pr.x, min(float(GROUND_Y), pr.y), 68, COL_GOLD, dur=0.38)
                    self.fire_zones.append(FireZone(pr.x, width=72.0, duration=2.6))
                    for e in list(self.enemies):
                        if e.hp > 0 and math.hypot(e.x - pr.x, e.center_y() - pr.y) <= 86.0:
                            self._register_combo()
                            self._damage_enemy(e, pr.damage, hyper=True)
                continue
            if pr.kind == "BOSS_METEOR" and pr.y >= GROUND_Y - 4:
                pr.alive = False
                self.sound.play("explosion", 0.7)
                self.vfx.add_pixel_explosion(pr.x, GROUND_Y, (COL_DEMON_RED, COL_ORANGE, COL_GOLD), 14)
                self.vfx.add_lava_crack(pr.x, 1.8)
                self._shake(0.18, 4.5)
                if abs(pr.x - self.px) < 28 and abs(GROUND_Y - self.py) < 24:
                    self._damage_player(pr.damage, "TRÚNG THIÊN THẠCH!")
                continue

            if pr.kind in ("SHURIKEN", "KUMORI_KUNAI", "KATANA_WAVE", "HYPER_WAVE", "FIRE_DRAGON", "LIGHTNING_BOLT", "DEFLECTED_ORB", "STAR_ORB", "X_SLASH_WAVE"):
                pierce = pr.kind in ("HYPER_WAVE", "FIRE_DRAGON", "LIGHTNING_BOLT", "KATANA_WAVE", "X_SLASH_WAVE")
                rad = 46.0 if pr.kind == "X_SLASH_WAVE" else (38.0 if pierce else 20.0)
                for e in list(self.enemies):
                    if e.hp > 0 and id(e) not in pr.hit_ids and abs(pr.x - e.x) < (rad + e.w * 0.4) and abs(pr.y - e.center_y()) < (rad + e.h * 0.4):
                        pr.hit_ids.add(id(e))
                        self._register_combo()
                        self._gain_rage(8.0)
                        self.sound.play("hit", 0.85)
                        self.vfx.add_curved_sparks(e.x, e.center_y(), COL_GOLD if pr.kind in ("STAR_ORB", "X_SLASH_WAVE") else (COL_PURPLE if pr.kind in ("KUMORI_KUNAI", "HYPER_WAVE") else COL_CYAN), 10, 170.0)
                        self._damage_enemy(e, pr.damage, hyper=(pr.kind in ("HYPER_WAVE", "X_SLASH_WAVE")), weapon_breaks_armor=(pr.kind == "X_SLASH_WAVE"))
                        if pr.kind == "STAR_ORB":
                            self.vfx.add_pixel_explosion(pr.x, pr.y, (COL_GOLD, COL_PURPLE, COL_ORANGE, COL_WHITE), 20)
                            self.vfx.add_shockwave(pr.x, pr.y, 64, COL_GOLD, dur=0.35)
                            pr.alive = False
                            break
                        if not pierce:
                            pr.alive = False
                            break
            else:  # Đạn địch (DEMON_ORB, BOSS_METEOR, BOSS_SHOCKWAVE, BOSS_BLADE)
                if abs(pr.x - self.px) < 18 and abs(pr.y - (self.py - 22)) < 24:
                    pr.alive = False
                    if self.shield_active:
                        self.parries += 1
                        self._register_combo()
                        self.sound.play("guard", 0.9)
                        self.vfx.add_shockwave(self.px, self.py - 22, 34, COL_CYAN)
                        self.vfx.add_float("BLOCKED!", self.px, self.py - 52, COL_CYAN)
                    else:
                        self._damage_player(pr.damage, "TRÚNG MA PHÁP!")

        self.projectiles = [p for p in self.projectiles if p.alive]

    # --- Vẽ Lớp Pixel 640x360 ---
    def _get_kenji_sprite(self) -> pygame.Surface:
        if self.pstate == "HURT":
            key = "HURT"
        elif self.wall_cling_dir != 0:
            key = "WALL"
        elif self.pstate == "AIR_SLASH":
            key = "AIR_SLASH"
        elif not self.on_ground:
            key = f"FLIP_{int(self.anim_time * 18.0) % 4}"
        elif self.pstate.startswith("SLASH_"):
            key = self.pstate
        elif self.pstate in ("GUARD", "DASH"):
            key = self.pstate
        elif self.pstate == "SPRINT":
            key = f"SPRINT_{int(self.anim_time * 14.0) % 4}"
        else:
            key = "IDLE"
        f_dir = -self.wall_cling_dir if self.wall_cling_dir != 0 else self.facing
        return self.sprites.kenji.get(f"{key}_L" if f_dir < 0 else key, self.sprites.kenji["IDLE"])

    def _draw_kenji_pixel(self, surf: pygame.Surface):
        sx, sy = int(self.px - self.camera_x), int(self.py)
        # Bóng đất
        if self.on_ground:
            pygame.draw.ellipse(surf, (10, 6, 16), (sx - 12, sy - 3, 24, 6))

        # Hào quang Gồng Ki Super Saiyan (trong 1.4s biến hình) & Mảnh đá bay ngược lên trời!
        if self.sword_array_state in ("SUMMONING", "READY") and self.floating_swords:
            # Giai đoạn triệu hồi 1.0s: làm tối nhẹ hậu cảnh 45% + mở vòng tròn kiếm trận cổ đại TRÊN BẦU TRỜI!
            if self.sword_array_state == "SUMMONING":
                dim_sw = pygame.Surface((PIXEL_W, PIXEL_H), pygame.SRCALPHA)
                dim_sw.fill((6, 10, 22, 115))
                surf.blit(dim_sw, (0, 0))
            sky_sx = int(max(60.0, min(PIXEL_W - 60.0, (self.px + self.facing * 95.0) - self.camera_x)))
            sky_sy = 54
            _PixelGlow.circle(surf, sky_sx, sky_sy, 64, COL_CYAN, 0.75)
            _PixelGlow.circle(surf, sky_sx, sky_sy, 42, COL_GOLD, 0.68)
            mc_r = 50
            mc_s = pygame.Surface((mc_r * 2 + 12, mc_r * 2 + 12), pygame.SRCALPHA)
            mc0 = mc_r + 6
            pygame.draw.circle(mc_s, (*COL_CYAN, 175), (mc0, mc0), mc_r, 2)
            pygame.draw.circle(mc_s, (*COL_GOLD, 200), (mc0, mc0), mc_r - 8, 1)
            for k in range(8):
                a = self.anim_time * 2.4 + k * (math.tau / 8.0)
                p1 = (mc0 + int(math.cos(a) * (mc_r - 8)), mc0 + int(math.sin(a) * (mc_r - 8)))
                p2 = (mc0 + int(math.cos(a) * (mc_r + 4)), mc0 + int(math.sin(a) * (mc_r + 4)))
                pygame.draw.line(mc_s, (*COL_GOLD, 210), p1, p2, 2)
            for sgn in (1.0, -1.0):
                t_pts = [
                    (mc0 + int(math.cos(self.anim_time * 1.8 * sgn + k * (math.tau / 3.0)) * (mc_r - 10)),
                     mc0 + int(math.sin(self.anim_time * 1.8 * sgn + k * (math.tau / 3.0)) * (mc_r - 10)))
                    for k in range(3)
                ]
                pygame.draw.polygon(mc_s, (*COL_CYAN, 145), t_pts, 1)
            surf.blit(mc_s, (sky_sx - mc0, sky_sy - mc0), special_flags=pygame.BLEND_ADD)

            # Vẽ lớp kiếm phía SAU trên bầu trời (layer 0 — nhỏ/sẫm hơn tạo chiều sâu 3D)
            for sw in self.floating_swords:
                if sw["layer"] != 0 or sw["alpha"] <= 0.05:
                    continue
                self._draw_spirit_sword_pixel(surf, sw["x"] - self.camera_x, sw["y"], sw["aim_ang"], sw["length"], False)

        if self.transform_timer > 0:
            u_tr = 1.0 - (self.transform_timer / max(0.1, self.transform_max))
            dim_s = pygame.Surface((PIXEL_W, PIXEL_H), pygame.SRCALPHA)
            dim_s.fill((10, 6, 22, int(115 * (0.35 + 0.65 * u_tr))))
            surf.blit(dim_s, (0, 0))
            aura_r = int(28 + 38 * u_tr + math.sin(self.anim_time * 28.0) * 6)
            _PixelGlow.circle(surf, sx, sy - 22, aura_r, COL_GOLD, 0.95)
            _PixelGlow.circle(surf, sx, sy - 22, int(aura_r * 0.72), COL_PURPLE, 0.85)
            # Cột năng lượng Ki bốc cháy thẳng lên trời (chặn sy <= 0 gây lỗi Surface)
            col_w = max(4, int(14 + 26 * u_tr))
            beam_h = max(4, int(sy))
            beam = pygame.Surface((col_w * 2, beam_h), pygame.SRCALPHA)
            pygame.draw.rect(beam, (*COL_GOLD, int(75 + 90 * u_tr)), (0, 0, col_w * 2, beam_h))
            pygame.draw.rect(beam, (*COL_WHITE, int(110 + 110 * u_tr)), (col_w // 2, 0, col_w, beam_h))
            surf.blit(beam, (sx - col_w, 0), special_flags=pygame.BLEND_ADD)
            # Các mảnh đá pixel dưới mặt đất bay lơ lửng ngược lên trời quanh Kage
            for rk in self.transform_rocks:
                rx_i, ry_i = int(rk["x"] - self.camera_x), int(rk["y"])
                sz = rk["size"]
                if -12 <= rx_i <= PIXEL_W + 12:
                    pygame.draw.rect(surf, rk["col"], (rx_i - sz // 2, ry_i - sz // 2, sz, sz))
                    pygame.draw.rect(surf, COL_GOLD, (rx_i - sz // 2, ry_i - sz // 2, sz, 1))

        # Vòng tụ lực "ĐANG GỒNG KI..." quanh Kage khi đang nắm chặt 2 bàn tay trên Webcam (1.2s)
        ki_chg, ki_prog = self.hand_ctrl.get_awakening_charge()
        if ki_chg and self.transform_timer <= 0:
            _PixelGlow.circle(surf, sx, sy - 22, int(20 + 18 * ki_prog), COL_GOLD, 0.75)
            ring_r = 26
            pygame.draw.arc(surf, COL_GOLD, (sx - ring_r, sy - 22 - ring_r, ring_r * 2, ring_r * 2), math.pi * 0.5, math.pi * 0.5 + math.tau * ki_prog, 3)

        # 1. Hào quang lửa Ki Super Saiyan nhiều lớp (BLEND_ADD) khi đang gồng biến hình HOẶC đang biến hình!
        if self.transform_timer > 0 or self.kumori_timer > 0:
            u_tr = (1.0 - (self.transform_timer / max(0.1, self.transform_max))) if self.transform_timer > 0 else 0.72
            pwr = 1.0 + 0.35 * u_tr if self.transform_timer > 0 else 0.92
            # Lớp hào quang nền đa lớp (_PixelGlow BLEND_ADD)
            aura_r = int((26 + 24 * u_tr) + math.sin(self.anim_time * 24.0) * 5)
            _PixelGlow.circle(surf, sx, sy - 24, aura_r, COL_GOLD, 0.85 * pwr)
            _PixelGlow.circle(surf, sx, sy - 24, int(aura_r * 0.70), COL_PURPLE if int(self.anim_time * 12) % 2 == 0 else COL_CYAN, 0.72 * pwr)

            # Các dải ngọn lửa Ki bốc thẳng từ chân Kage lên quá đầu, uốn lượn liên tục theo hàm sin & anim_time
            flame_w, flame_h = 80, 96
            fl_s = pygame.Surface((flame_w, flame_h), pygame.SRCALPHA)
            fcx, fbot = flame_w // 2, flame_h - 4
            for fi, (x_off, h_mul, spd_f, ph_f, f_col) in enumerate((
                (-16, 0.78, 16.0, 0.0, (255, 215, 0, 145)),
                (16, 0.78, 15.0, 2.1, (255, 215, 0, 145)),
                (-9, 0.94, 19.0, 1.1, (255, 215, 0, 185)),
                (9, 0.94, 18.0, 3.4, (188, 72, 255, 165)),
                (0, 1.08, 22.0, 0.5, (0, 245, 212, 155)),
                (0, 0.86, 25.0, 1.8, (255, 255, 240, 200)),
            )):
                fh_i = int((56 + 18 * u_tr) * h_mul + math.sin(self.anim_time * spd_f + ph_f) * 7.0)
                w_base = 11 if fi < 4 else 8
                sway_mid = math.sin(self.anim_time * spd_f + ph_f) * 5.0
                sway_tip = math.sin(self.anim_time * (spd_f + 4.0) + ph_f + 1.2) * 7.0
                pts_f = [
                    (fcx + x_off - w_base, fbot),
                    (fcx + x_off - w_base // 2 + sway_mid, fbot - fh_i * 0.55),
                    (fcx + x_off + sway_tip, max(2, fbot - fh_i)),
                    (fcx + x_off + w_base // 2 + sway_mid, fbot - fh_i * 0.55),
                    (fcx + x_off + w_base, fbot),
                ]
                pygame.draw.polygon(fl_s, f_col, pts_f)
            surf.blit(fl_s, (sx - fcx, sy - fbot), special_flags=pygame.BLEND_ADD)

        # Hào quang Kumori (Tộc Nhện) bay lơ lửng hỗ trợ sau lưng Kenji!
        if self.kumori_timer > 0:
            kx = sx - self.facing * 26
            ky = sy - 16 + int(math.sin(self.anim_time * 7.0) * 5)
            _PixelGlow.circle(surf, kx, ky - 18, 22, COL_PURPLE, 0.85)
            kspr = self.sprites.kumori["R" if self.facing >= 0 else "L"]
            surf.blit(kspr, kspr.get_rect(midbottom=(kx, ky)))

        # Băng trán vật lý 8 đốt: đổi sang màu VÀNG KIM RỰC LỬA (COL_GOLD) khi biến hình Super Saiyan!
        s_pts = [(int(nx - self.camera_x), int(ny)) for nx, ny in self.scarf_nodes]
        if len(s_pts) >= 2:
            if self.kumori_timer > 0 or self.transform_timer > 0:
                pygame.draw.lines(surf, (235, 160, 20), False, s_pts, 5)
                pygame.draw.lines(surf, COL_GOLD, False, s_pts, 3)
                pygame.draw.lines(surf, COL_WHITE, False, s_pts, 1)
            else:
                pygame.draw.lines(surf, (175, 22, 42), False, s_pts, 4)
                pygame.draw.lines(surf, COL_DEMON_RED, False, s_pts, 2)

        spr = self._get_kenji_sprite()
        if self.invuln_timer > 0 and int(self.anim_time * 24.0) % 2 == 0 and self.pstate == "HURT":
            return
        if self.kumori_timer > 0:
            # Phóng to sprite nhân vật lên 1.18x (nearest-neighbor giữ pixel sắc nét) + hào quang viền vàng sáng quanh cơ thể!
            nw = max(4, int(round(spr.get_width() * 1.18)))
            nh = max(4, int(round(spr.get_height() * 1.18)))
            spr_big = pygame.transform.scale(spr, (nw, nh))
            rect_big = spr_big.get_rect(midbottom=(sx, sy))
            try:
                outline_pts = pygame.mask.from_surface(spr_big).outline()
                if len(outline_pts) >= 3:
                    shifted = [(rect_big.x + ox, rect_big.y + oy) for ox, oy in outline_pts]
                    pygame.draw.polygon(surf, COL_GOLD, shifted, 2)
            except Exception:
                pass
            surf.blit(spr_big, rect_big)
        else:
            surf.blit(spr, spr.get_rect(midbottom=(sx, sy)))

        # Các tia sét Vàng/Cyan nhỏ (_gen_lightning) giật lách tách quanh cơ thể Kage mỗi 0.08 giây!
        if self.ssj_bolts:
            for b_pts, b_col in self.ssj_bolts:
                w_pts = [(sx + int(bx), sy + int(by)) for bx, by in b_pts]
                if len(w_pts) >= 2:
                    pygame.draw.lines(surf, b_col, False, w_pts, 2)
                    pygame.draw.lines(surf, COL_WHITE, False, w_pts, 1)

        # Vẽ lớp kiếm phía TRƯỚC (layer 1 — to & sáng rực hơn tạo chiều sâu 3D) + kiếm đang phóng!
        if self.sword_array_state in ("SUMMONING", "READY") and self.floating_swords:
            for sw in self.floating_swords:
                if sw["layer"] != 1 or sw["alpha"] <= 0.05:
                    continue
                self._draw_spirit_sword_pixel(surf, sw["x"] - self.camera_x, sw["y"], sw["aim_ang"], sw["length"], True)
        # Vẽ kiếm đang cắm nghiêng trên mặt sàn (1.2s phát hào quang nhấp nháy) + dải đuôi ánh sáng trắng-cyan-vàng của kiếm đang bay!
        for ps in self.planted_swords:
            psx, psy = ps["x"] - self.camera_x, ps["y"]
            blink_p = 0.55 + 0.45 * math.sin(self.anim_time * 18.0 + ps["phase"])
            _PixelGlow.circle(surf, int(psx), int(psy - 8), int(12 + 6 * blink_p), COL_GOLD if ps["layer"] == 1 else COL_CYAN, 0.72 * blink_p)
            self._draw_spirit_sword_pixel(surf, psx, psy - 6, ps["ang"], ps["length"], ps["layer"] == 1)
        for ls in self.launched_swords:
            if ls["delay"] <= 0.0:
                tr_pts = [(int(tx - self.camera_x), int(ty)) for tx, ty in ls["trail"]]
                if len(tr_pts) >= 2:
                    pygame.draw.lines(surf, COL_GOLD if ls["layer"] == 1 else COL_CYAN, False, tr_pts, 4)
                    pygame.draw.lines(surf, COL_CYAN, False, tr_pts, 2)
                    pygame.draw.lines(surf, COL_WHITE, False, tr_pts, 1)
                self._draw_spirit_sword_pixel(surf, ls["x"] - self.camera_x, ls["y"], ls["ang"], ls["length"] + 6, ls["layer"] == 1)

        # Hiệu ứng thanh kiếm bùng sáng Tím-Vàng khi HYPERCHARGE READY!
        if self.hypercharge_ready:
            pulse = 0.75 + 0.25 * math.sin(self.anim_time * 16.0)
            _PixelGlow.circle(surf, sx + self.facing * 8, sy - 24, 22, COL_PURPLE, 0.9 * pulse)
            _PixelGlow.circle(surf, sx + self.facing * 8, sy - 24, 12, COL_GOLD, 0.9 * pulse)
        if self.shield_active:
            _PixelGlow.arc(surf, sx + self.facing * 8, sy - 22, 26, 40, -1.2 if self.facing > 0 else math.pi - 1.2, 1.2 if self.facing > 0 else math.pi + 1.2, COL_CYAN, width=3, intensity=1.1)
        # Vòng xoáy Bát Quái Thần Khiên (Vortex Barrier - 4 giây bất tử & phản đạn)
        if self.vortex_barrier_timer > 0:
            vb_r = 34 + int(math.sin(self.anim_time * 12.0) * 3)
            _PixelGlow.circle(surf, sx, sy - 22, vb_r + 6, COL_CYAN, 0.55)
            pygame.draw.circle(surf, COL_GOLD, (sx, sy - 22), vb_r, 1)
            for k in range(8):
                a = self.anim_time * 4.5 + k * (math.tau / 8.0)
                rx, ry = sx + int(math.cos(a) * vb_r), (sy - 22) + int(math.sin(a) * vb_r)
                pygame.draw.rect(surf, COL_CYAN if k % 2 == 0 else COL_GOLD, (rx - 1, ry - 1, 3, 3))
        if self.god_mode:
            _PixelGlow.circle(surf, sx, sy - 22, 24, COL_GOLD, 0.35)

    def _draw_spirit_sword_pixel(self, surf: pygame.Surface, sx: float, sy: float, ang: float, length: float, is_front: bool):
        """Vẽ thanh linh kiếm sử dụng ảnh assets/kiếm.webp (xoay đúng hướng mũi kiếm, 2 lớp chiều sâu 3D)."""
        base_spr = self.sprites.spirit_sword_front if is_front else self.sprites.spirit_sword_back
        if base_spr is not None:
            if is_front:
                _PixelGlow.circle(surf, int(sx), int(sy), 12, COL_CYAN, 0.55)
            rot = pygame.transform.rotate(base_spr, -math.degrees(ang))
            surf.blit(rot, rot.get_rect(center=(int(sx), int(sy))))
            return
        # Dự phòng nếu thiếu file ảnh assets/kiếm.webp
        ca, sa = math.cos(ang), math.sin(ang)
        px_n, py_n = -sa, ca
        tip = (int(sx + ca * (length * 0.65)), int(sy + sa * (length * 0.65)))
        hilt = (int(sx - ca * (length * 0.35)), int(sy - sa * (length * 0.35)))
        guard1 = (int(sx - ca * (length * 0.16) + px_n * (5 if is_front else 3)), int(sy - sa * (length * 0.16) + py_n * (5 if is_front else 3)))
        guard2 = (int(sx - ca * (length * 0.16) - px_n * (5 if is_front else 3)), int(sy - sa * (length * 0.16) - py_n * (5 if is_front else 3)))
        if is_front:
            _PixelGlow.circle(surf, int(sx), int(sy), 10, COL_CYAN, 0.55)
            pygame.draw.line(surf, COL_CYAN, hilt, tip, 4)
            pygame.draw.line(surf, COL_GOLD, guard1, guard2, 2)
            pygame.draw.line(surf, COL_WHITE, hilt, tip, 2)
        else:
            pygame.draw.line(surf, (18, 128, 152), hilt, tip, 3)
            pygame.draw.line(surf, (150, 120, 48), guard1, guard2, 1)
            pygame.draw.line(surf, (140, 235, 245), hilt, tip, 1)

    # --- Vẽ HUD Đàn Hồi Tối Giản (Fluid In-Game HUD — 1280x720) ---
    def _draw_callouts(self):
        """Thông Báo Giữa Trận Kiểu Thư Pháp Động: phóng 1.8x -> 1.0x kèm vệt mực loang rồi tan khói mờ."""
        for co in self.callouts:
            t, dur = co["t"], co["dur"]
            if t < 0.28:
                u = t / 0.28
                scale = lerp(1.80, 1.0, ease_out_back(u, 1.1))
                alpha = ease_out_cubic(u)
                drift_y = 0
            elif t > dur - 0.45:
                u = (t - (dur - 0.45)) / 0.45
                e = ease_out_cubic(u)
                scale = 1.0 + 0.08 * e
                alpha = max(0.0, 1.0 - e)
                drift_y = int(-26 * e)
            else:
                scale = 1.0
                alpha = 1.0
                drift_y = 0

            cy = 212 + drift_y
            cx = SCREEN_WIDTH // 2
            # Vệt mực loang (Sumi-e Ink Brush Streak & Splatters) phía sau chữ thư pháp
            ink_w = int(520 * min(1.0, ease_out_cubic(min(1.0, t / 0.22))))
            ink_s = pygame.Surface((620, 110), pygame.SRCALPHA)
            if ink_w > 12:
                b_pts = [(310 - ink_w // 2, 34), (310 + ink_w // 2, 24), (310 + ink_w // 2 - 22, 82), (310 - ink_w // 2 + 16, 76)]
                pygame.draw.polygon(ink_s, (10, 9, 15, int(195 * alpha)), b_pts)
                pygame.draw.line(ink_s, (*co["color"], int(190 * alpha)), (310 - ink_w // 2 + 10, 32), (310 + ink_w // 2 - 6, 26), 2)
                for sx, sy, sr in co["splatters"]:
                    if abs(sx) <= ink_w * 0.55:
                        pygame.draw.circle(ink_s, (12, 10, 16, int(155 * alpha)), (int(310 + sx), int(55 + sy)), sr)
            # Khói mờ tỏa nhẹ khi chữ sắp tan biến
            if t > dur - 0.45:
                sm_u = (t - (dur - 0.45)) / 0.45
                for k_i in range(6):
                    sm_x = 180 + k_i * 52 + int(math.sin(t * 5.0 + k_i) * 14)
                    sm_y = int(55 - sm_u * 24)
                    pygame.draw.circle(ink_s, (180, 178, 192, int(44 * alpha)), (sm_x, sm_y), int(18 + sm_u * 18))
            self.screen.blit(ink_s, (cx - 310, cy - 55))

            fg = self.font_title.render(co["title"], True, co["color"])
            sh = self.font_title.render(co["title"], True, (6, 5, 10))
            nw, nh = max(4, int(fg.get_width() * scale)), max(4, int(fg.get_height() * scale))
            if abs(scale - 1.0) > 0.01:
                fg = pygame.transform.smoothscale(fg, (nw, nh))
                sh = pygame.transform.smoothscale(sh, (nw, nh))
            fg.set_alpha(int(255 * alpha))
            sh.set_alpha(int(210 * alpha))
            self.screen.blit(sh, (cx - nw // 2 + 3, cy - nh // 2 - 4 + 3))
            self.screen.blit(fg, (cx - nw // 2, cy - nh // 2 - 4))
            if co["subtitle"] and alpha > 0.15:
                sub_s = self.font_label.render(co["subtitle"], True, COL_IVORY)
                sub_s.set_alpha(int(235 * alpha))
                self.screen.blit(sub_s, (cx - sub_s.get_width() // 2, cy + 24))

    def draw_retro_hud(self):
        # 1. CỤM THANH MÁU & CHAKRA ĐÀN HỒI (Góc trên bên trái): Mon Crest xoay nhẹ + HP rung ±4px + Nộ chảy năng lượng
        self._draw_mon_crest(48, 48, rad=24)

        hp_shake_dx = int(round(math.sin(self.hp_shake_t * 115.0) * 4.0 * (self.hp_shake_t / 0.15))) if self.hp_shake_t > 0 else 0
        bx = 82
        hp_ratio = self.player_hp / float(max(1, self.player_max_hp))
        hp_trail = self.player_hp_trail / float(max(1, self.player_max_hp))
        self._draw_slanted_bar(bx + hp_shake_dx, 22, 238, 15, hp_ratio, COL_CRIMSON_HP, trail_ratio=hp_trail, skew=11)
        _draw_text_shadow(self.screen, f"{int(self.player_hp)}/{self.player_max_hp}", self.font_label, COL_IVORY, bx + 256 + hp_shake_dx, 21)

        chk_ratio = self.chakra_disp / float(max(1.0, self.max_chakra))
        self._draw_slanted_bar(bx - 4, 42, 206, 8, chk_ratio, COL_TEAL_CHAKRA, skew=9, border_col=(115, 165, 160))

        rage_full = (self.rage >= 100.0 or self.kumori_timer > 0)
        r_ratio = (self.kumori_timer / 12.0) if self.kumori_timer > 0 else (self.rage_disp / 100.0)
        self._draw_slanted_bar(bx - 8, 55, 174, 7, r_ratio, COL_RAGE_PURPLE, skew=8,
                               border_col=COL_GOLD if rage_full else (130, 92, 168), pulse_glow=rage_full, flowing=rage_full)
        if self.kumori_timer > 0:
            _draw_text_shadow(self.screen, f"KUMORI {self.kumori_timer:.1f}s", self.font_label, COL_RAGE_PURPLE, bx + 178, 51)
        elif self.rage >= 100.0:
            blink = (int(self.anim_time * 5.0) % 2 == 0)
            _draw_text_shadow(self.screen, "[NẮM 2 TAY: BIẾN HÌNH]", self.font_label, COL_GOLD if blink else COL_RAGE_PURPLE, bx + 178, 51)

        # Dải vũ khí hiện tại / trạng thái Hypercharge tinh gọn dưới cụm thông số
        wep = self._current_weapon()
        if self.hypercharge_ready:
            blink = int(self.anim_time * 8.0) % 2 == 0
            _draw_spaced_text(self.screen, "HYPERCHARGE READY", self.font_label, COL_GOLD if blink else COL_RAGE_PURPLE, 26, 78, spacing=2)
        else:
            _draw_text_shadow(self.screen, f"VŨ KHÍ: {wep['name'].upper()}  [Q]", self.font_label, wep["color"], 26, 78)
        extra_tags = []
        if self.checkpoint_active:
            extra_tags.append("TORII")
        if self.god_mode:
            extra_tags.append("GOD MODE")
        if self.ai_autoplay:
            extra_tags.append("AI HACK [F4]")
        if self.showcase_mode:
            extra_tags.append("DEMO")
        if extra_tags:
            _draw_text_shadow(self.screen, " • ".join(extra_tags), self.font_label, COL_CYAN if self.ai_autoplay else COL_GOLD, 26, 96)

        # Huy hiệu nổi bật khi AI Tự Chơi Như Hack đang hoạt động
        if self.ai_autoplay:
            pulse_ai = 0.72 + 0.28 * math.sin(self.anim_time * 7.5)
            ai_txt = f"⚡ AI AUTO-PLAY [F4]  •  {self.ai_status_txt}"
            tw_ai = max(290, self.font_label.size(ai_txt)[0] + 34)
            ax_ai = (SCREEN_WIDTH - tw_ai) // 2
            ay_ai = 136 if self.combo_count >= 2 else 66
            pill_ai = pygame.Surface((tw_ai, 26), pygame.SRCALPHA)
            pygame.draw.rect(pill_ai, (8, 18, 28, 212), (0, 0, tw_ai, 26), border_radius=13)
            pygame.draw.rect(pill_ai, (0, int(245 * pulse_ai), int(212 * pulse_ai), 235), (0, 0, tw_ai, 26), 1, border_radius=13)
            self.screen.blit(pill_ai, (ax_ai, ay_ai))
            _draw_text_shadow(self.screen, ai_txt, self.font_label, COL_CYAN, ax_ai + tw_ai // 2, ay_ai + 5, center=True)

        # 2. BỘ ĐẾM ĐIỂM, CHƯƠNG, ĐỘ KHÓ & COMBO (Góc trên chính giữa)
        cx = SCREEN_WIDTH // 2
        dcfg_h = DIFFICULTY_CONFIGS.get(self.difficulty, DIFFICULTY_CONFIGS["NORMAL"])
        _draw_spaced_text(self.screen, f"{self.stage_act}   •   {self.stage_title}   •   [{dcfg_h['label']}]", self.font_label, dcfg_h["color"] if self.difficulty != "NORMAL" else COL_BRASS, cx, 14, spacing=2, center=True)
        pygame.draw.line(self.screen, (145, 118, 66), (cx - 110, 33), (cx + 110, 33), 1)
        _draw_text_shadow(self.screen, f"{self.score:06d}   |   {int(math.ceil(self.stage_timer)):03d}s", self.font_ui, COL_IVORY, cx, 38, center=True)

        # Bộ đếm COMBO x12 phóng to thu nhỏ nhịp nhàng mỗi khi đánh trúng liên hoàn!
        if self.combo_count >= 2:
            rl, rt, rc, rm = self._style_info()
            scale = 1.0 + 0.24 * self.style_pulse
            base_txt = f"COMBO x{self.combo_count}"
            fg_s = self.font_combo.render(base_txt, True, rc)
            sh_s = self.font_combo.render(base_txt, True, (6, 5, 10))
            if scale > 1.01:
                nw, nh = int(fg_s.get_width() * scale), int(fg_s.get_height() * scale)
                fg_s = pygame.transform.smoothscale(fg_s, (nw, nh))
                sh_s = pygame.transform.smoothscale(sh_s, (nw, nh))
            self.screen.blit(sh_s, (cx - fg_s.get_width() // 2 + 2, 66 + 2))
            self.screen.blit(fg_s, (cx - fg_s.get_width() // 2, 66))
            _draw_spaced_text(self.screen, f"{rl} • {rt} (x{rm:.2f})", self.font_label, COL_IVORY, cx, 106, spacing=2, center=True)
            bar_w = 132
            pygame.draw.rect(self.screen, (20, 18, 28), (cx - bar_w // 2, 125, bar_w, 3))
            pygame.draw.rect(self.screen, rc, (cx - bar_w // 2, 125, int(bar_w * max(0.0, self.combo_decay / 3.8)), 3))

        # 3. THANH MÁU BOSS ĐIỆN ẢNH (Góc dưới màn hình - Cinema Boss Bar cho cả 5 Boss từng màn!)
        boss = next((e for e in self.enemies if e.is_boss), None)
        if boss:
            bw = 720
            bx_b = (SCREEN_WIDTH - bw) // 2
            by_b = SCREEN_HEIGHT - 64
            layer_hp = boss.max_hp / 3.0
            cur_layer = min(3, max(1, int(math.ceil(boss.hp / max(1.0, layer_hp)))))
            rem_in_layer = (boss.hp - (cur_layer - 1) * layer_hp) / max(1.0, layer_hp)
            layer_cols = {1: COL_RAGE_PURPLE, 2: COL_CRIMSON_HP, 3: COL_BRASS}

            # Tên Boss in hoa giãn cách chữ rộng phía trên thanh máu
            _draw_spaced_text(self.screen, boss.name.upper(), self.font_label, COL_IVORY, SCREEN_WIDTH // 2, by_b - 22, spacing=4, center=True)
            # Đèn chấm biểu thị tầng máu (3 tầng)
            for l_i in range(3):
                px_l = bx_b + bw - 34 + l_i * 12
                pygame.draw.polygon(self.screen, COL_GOLD if l_i < cur_layer else (58, 52, 64),
                                    [(px_l, by_b - 15), (px_l + 4, by_b - 11), (px_l, by_b - 7), (px_l - 4, by_b - 11)])
            # Thanh máu mảnh thanh lịch có đầu kim cương vàng đồng
            bar_s = pygame.Surface((bw + 16, 16), pygame.SRCALPHA)
            pygame.draw.rect(bar_s, (10, 9, 14, 200), (8, 3, bw, 10))
            if cur_layer > 1:
                pygame.draw.rect(bar_s, (*layer_cols[cur_layer - 1], 190), (9, 4, bw - 2, 8))
            pygame.draw.rect(bar_s, (*layer_cols[cur_layer], 245), (9, 4, max(2, int((bw - 2) * rem_in_layer)), 8))
            pygame.draw.rect(bar_s, (*COL_BRASS, 220), (8, 3, bw, 10), 1)
            pygame.draw.polygon(bar_s, COL_BRASS, [(2, 8), (8, 3), (8, 13)])
            pygame.draw.polygon(bar_s, COL_BRASS, [(bw + 14, 8), (bw + 8, 3), (bw + 8, 13)])
            self.screen.blit(bar_s, (bx_b - 8, by_b - 2))
            if boss.is_finisher_ready():
                blink = int(self.anim_time * 8.0) % 2 == 0
                _draw_spaced_text(self.screen, "VỠ THẾ — CHỤM NGÓN HOẶC NHẤN [C] KẾT LIỄU", self.font_label, COL_GOLD if blink else COL_CYAN, SCREEN_WIDTH // 2, by_b - 42, spacing=2, center=True)

        # 4. Bảng kiểm thử Võ Đường Demo (DOJO) — kính mờ tối giản viền vàng đồng
        if self.game_mode == "DOJO":
            dx, dy = 20, 120
            self.screen.blit(self.dojo_panel, (dx, dy))
            _draw_spaced_text(self.screen, f"DOJO ({len(self.dojo_done)}/{len(DOJO_CHECKLIST_ITEMS)})", self.font_label, COL_BRASS, dx + 14, dy + 10, spacing=2)
            for idx_c, (ck, cl) in enumerate(DOJO_CHECKLIST_ITEMS):
                ok = ck in self.dojo_done
                _draw_text_shadow(self.screen, f"{'✓' if ok else '·'} {cl}", self.font_sm, COL_TEAL_CHAKRA if ok else (210, 206, 200), dx + 14, dy + 34 + idx_c * 24)

        # 5. Bảng Phím Tắt Demo Thuyết Trình (Showcase Mode — bật/tắt bằng phím F1)
        if self.showcase_mode:
            sx = 20 if self.game_mode != "DOJO" else 310
            sy = 120
            self.screen.blit(self.showcase_panel, (sx, sy))
            _draw_spaced_text(self.screen, "SHOWCASE DEMO [F1]", self.font_label, COL_BRASS, sx + 16, sy + 12, spacing=2)
            demo_rows = [
                ("[1 - 5]", "Nhảy thẳng Stage 1 -> Stage 5", COL_TEAL_CHAKRA),
                ("[B]", "Nhảy thẳng Phòng Boss Cuối", COL_CRIMSON_HP),
                ("[R]", "Nạp 100% Nộ -> Nắm 2 bàn tay Gồng Ki", COL_RAGE_PURPLE),
                ("[F]", "Đưa Boss Vỡ Thế -> Demo Kết Liễu", COL_GOLD),
                ("[H]", f"Bất Tử God Mode: {'BẬT' if self.god_mode else 'TẮT'}", COL_TEAL_CHAKRA if self.god_mode else COL_GRAY),
                ("[F4]", f"AI Tự Chơi (Hack): {'BẬT' if self.ai_autoplay else 'TẮT'}", COL_CYAN if self.ai_autoplay else COL_GRAY),
                ("[Q] / Út", f"Đổi 3 Vũ Khí ({self._current_weapon()['short']})", COL_IVORY),
                ("[Shift+F]", "Thử Trọng Trảm (Vận tốc > 1.8)", COL_ORANGE),
                ("[G]", "Thử Z-Depth Force Push (+35% Z)", COL_CYAN),
            ]
            for idx_d, (dk, dd, dc) in enumerate(demo_rows):
                _draw_text_shadow(self.screen, f"{dk:<9} {dd}", self.font_sm, dc, sx + 16, sy + 40 + idx_d * 25)

        # 5b. Cẩm Nang Kết Ấn (Jutsu Spellbook) mờ tinh tế dưới Lăng Kính Webcam khi không bật Telemetry
        if not self.show_cv_telemetry:
            self._draw_jutsu_spellbook()

        # 5c. Dải vệt sáng phép thuật (Magic Ribbon Trail) & Vòng tròn ma pháp "KẾT ẤN..." trên màn hình game
        self._draw_air_drawing_overlay()

        # 6. THANH HƯỚNG DẪN NHANH SIÊU MỎNG (Micro-Legend Bar — bán trong suốt cạnh dưới)
        bar_h = 28
        leg = pygame.Surface((SCREEN_WIDTH, bar_h), pygame.SRCALPHA)
        leg.fill((10, 9, 14, 168))
        pygame.draw.line(leg, (*COL_BRASS, 115), (0, 0), (SCREEN_WIDTH, 0), 1)
        self.screen.blit(leg, (0, SCREEN_HEIGHT - bar_h))

        legend_items = [
            ("MOVE", "Trái 2 ngón: Trái/Phải/Giơ lên nhảy", COL_TEAL_CHAKRA),
            ("SLASH", "Phải 2 ngón: Chém", COL_CYAN),
            ("GUARD", "Nắm tay: Đỡ", COL_BRASS),
            ("SHURIKEN", "Ngón cái: Phi tiêu", COL_GOLD),
            ("DASH", "3 ngón: Vạn Kiếm | 5 ngón: Lướt", COL_IVORY),
        ]
        lx = 32
        ly = SCREEN_HEIGHT - bar_h // 2
        for ikind, itxt, icol in legend_items:
            self._draw_gesture_icon(self.screen, ikind, lx, ly, icol)
            _draw_text_shadow(self.screen, itxt, self.font_label, (218, 214, 206), lx + 14, ly - 8)
            lx += self.font_label.size(itxt)[0] + 42
        _draw_text_shadow(self.screen, "[F4] AI Hack  •  [L] Khóa  •  [Q] Vũ khí  •  [T] CV  •  [F1] Demo", self.font_label, COL_BRASS, SCREEN_WIDTH - 22, ly - 8, right=True)

        # Thông báo thư pháp động giữa trận (WAVE / HYPERCHARGE / BOSS)
        self._draw_callouts()

        # Toast tinh tế ở trên giữa
        if self.toast_t > 0 and self.toast_txt:
            tw = max(280, self.font_sm.size(self.toast_txt)[0] + 34)
            tr = pygame.Rect(SCREEN_WIDTH // 2 - tw // 2, 134, tw, 28)
            ts = pygame.Surface((tw, 28), pygame.SRCALPHA)
            pygame.draw.polygon(ts, (12, 11, 16, 200), [(10, 0), (tw - 10, 0), (tw, 14), (tw - 10, 28), (10, 28), (0, 14)])
            pygame.draw.polygon(ts, (*COL_BRASS, 220), [(10, 0), (tw - 10, 0), (tw, 14), (tw - 10, 28), (10, 28), (0, 14)], 1)
            self.screen.blit(ts, tr.topleft)
            _draw_text_shadow(self.screen, self.toast_txt, self.font_sm, COL_GOLD, tr.centerx, tr.y + 5, center=True)
        if self.shot_flash_t > 0:
            self.dark_overlay.fill((255, 255, 255, int(180 * (self.shot_flash_t / 0.18))))
            self.screen.blit(self.dark_overlay, (0, 0))

    def _draw_jutsu_spellbook(self):
        """Góc nhỏ 'CẨM NANG KẾT ẤN' (Jutsu Spellbook) mờ tinh tế hướng dẫn 5 nét vẽ chưởng pháp."""
        is_cast, _pts, _fade = self.hand_ctrl.get_air_draw_state()
        sx = WEBCAM_BOX_X
        sy = WEBCAM_BOX_Y + WEBCAM_BOX_H + 46
        sw, sh = WEBCAM_BOX_W, 174
        card = pygame.Surface((sw, sh), pygame.SRCALPHA)
        pygame.draw.rect(card, (11, 10, 17, 168), (0, 0, sw, sh), border_radius=12)
        bcol = COL_CYAN if is_cast else COL_BRASS
        pygame.draw.rect(card, (*bcol, 210 if is_cast else 145), (0, 0, sw, sh), 1, border_radius=12)
        self.screen.blit(card, (sx, sy))

        _draw_spaced_text(self.screen, "CẨM NANG KẾT ẤN", self.font_label, COL_GOLD if is_cast else COL_BRASS, sx + sw // 2, sy + 9, spacing=1, center=True)
        pygame.draw.line(self.screen, (125, 102, 58), (sx + 14, sy + 28), (sx + sw - 14, sy + 28), 1)

        items = [
            ("STAR", "Ngũ Tinh Bộc Phá", COL_GOLD),
            ("CIRCLE", "Bát Quái Thần Khiên", COL_CYAN),
            ("V_SHAPE", "Lôi Thần Giáng Thế", (110, 225, 255)),
            ("CROSS", "Song Đao Tuyệt Sát", COL_ORANGE),
            ("LINE", "Thuấn Bộ Phong Trảm", COL_TEAL_CHAKRA),
        ]
        for idx, (sh_k, label, col) in enumerate(items):
            iy = sy + 44 + idx * 25
            ix = sx + 24
            if sh_k == "STAR":
                pts = [(ix + math.cos(math.radians(-90 + k * 36)) * (7 if k % 2 == 0 else 3),
                        iy + math.sin(math.radians(-90 + k * 36)) * (7 if k % 2 == 0 else 3)) for k in range(10)]
                pygame.draw.polygon(self.screen, col, pts, 1)
            elif sh_k == "CIRCLE":
                pygame.draw.circle(self.screen, col, (ix, iy), 6, 2)
            elif sh_k == "V_SHAPE":
                pygame.draw.lines(self.screen, col, False, [(ix - 6, iy - 5), (ix, iy + 6), (ix + 6, iy - 5)], 2)
            elif sh_k == "CROSS":
                pygame.draw.line(self.screen, col, (ix - 6, iy - 5), (ix + 6, iy + 5), 2)
                pygame.draw.line(self.screen, col, (ix - 6, iy + 5), (ix + 6, iy - 5), 2)
            else:
                pygame.draw.line(self.screen, col, (ix - 7, iy), (ix + 7, iy), 2)
                pygame.draw.polygon(self.screen, col, [(ix + 8, iy), (ix + 4, iy - 3), (ix + 4, iy + 3)])
            _draw_text_shadow(self.screen, label, self.font_label, (226, 222, 214), sx + 42, iy - 8)

    def _draw_air_drawing_overlay(self):
        """Vẽ dải lụa năng lượng phép thuật (#00F5D4 -> #FFD700) & vòng tròn cổ tự 'KẾT ẤN...' trực tiếp trên game."""
        is_cast, pts, fade_pts = self.hand_ctrl.get_air_draw_state()
        active_pts = pts if len(pts) >= 2 else fade_pts
        is_fading = (len(pts) < 2 and len(fade_pts) >= 2)
        if len(active_pts) >= 2:
            rib = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            n_p = len(active_pts)
            a_scale = 0.55 if is_fading else 1.0
            for i in range(1, n_p):
                u = i / float(n_p - 1)
                # Gradient màu từ Cyan (#00F5D4) sang Vàng Kim (#FFD700)
                rc = int(lerp(0.0, 255.0, u))
                gc = int(lerp(245.0, 215.0, u))
                bc = int(lerp(212.0, 0.0, u))
                p0 = (int(active_pts[i - 1][0] * SCREEN_WIDTH), int(active_pts[i - 1][1] * SCREEN_HEIGHT))
                p1 = (int(active_pts[i][0] * SCREEN_WIDTH), int(active_pts[i][1] * SCREEN_HEIGHT))
                pygame.draw.line(rib, (rc, gc, bc, int(90 * u * a_scale)), p0, p1, max(4, int(18 * u)))
                pygame.draw.line(rib, (rc, gc, bc, int(215 * u * a_scale)), p0, p1, max(2, int(8 * u)))
                pygame.draw.line(rib, (255, 255, 255, int(235 * u * a_scale)), p0, p1, max(1, int(3 * u)))
            self.screen.blit(rib, (0, 0))

        if is_cast and pts:
            prev_sh, hold_p, _fsh = self.hand_ctrl.get_air_draw_meta()
            tx = int(pts[-1][0] * SCREEN_WIDTH)
            ty = int(pts[-1][1] * SCREEN_HEIGHT)
            # Vòng tròn ma pháp cổ đại xoay nhẹ quanh đầu bút phép thuật
            mc = pygame.Surface((112, 112), pygame.SRCALPHA)
            c0 = 56
            pygame.draw.circle(mc, (*COL_CYAN, 70), (c0, c0), 42, 2)
            pygame.draw.circle(mc, (*COL_GOLD, 160), (c0, c0), 32, 1)
            for k in range(8):
                a = self.anim_time * 3.6 + k * (math.tau / 8.0)
                x1, y1 = c0 + int(math.cos(a) * 32), c0 + int(math.sin(a) * 32)
                x2, y2 = c0 + int(math.cos(a) * 44), c0 + int(math.sin(a) * 44)
                pygame.draw.line(mc, (*COL_GOLD, 185), (x1, y1), (x2, y2), 2)
            if hold_p > 0.04:
                pygame.draw.arc(mc, (*COL_GOLD, 245), (c0 - 46, c0 - 46, 92, 92), math.pi * 0.5, math.pi * 0.5 + math.tau * hold_p, 4)
            pygame.draw.circle(mc, (255, 255, 255, 240), (c0, c0), 5)
            self.screen.blit(mc, (tx - c0, ty - c0))
            sh_vn = {
                "STAR": "★ NGŨ TINH — GIỮ YÊN!",
                "CIRCLE": "○ BÁT QUÁI — GIỮ YÊN!",
                "V_SHAPE": "∨ LÔI THẦN — GIỮ YÊN!",
                "CROSS": "✕ SONG TRẢM — GIỮ YÊN!",
                "LINE": "― PHONG TRẢM — GIỮ YÊN!",
            }.get(prev_sh, "VẼ HÌNH & GIỮ YÊN...")
            _draw_spaced_text(self.screen, sh_vn, self.font_label, COL_GOLD, tx, ty - 56, spacing=2, center=True)

    def _gesture_pill_info(self) -> tuple:
        """Ánh xạ cử chỉ nhận diện sang (icon_kind, tên tiếng Việt gọn, màu nhấn) cho Gesture Pill."""
        if self.hand_ctrl.is_gesture_locked():
            return "GUARD", "ĐÃ KHÓA CỬ CHỈ [L]", COL_CRIMSON_HP
        ki_chg, ki_prog = self.hand_ctrl.get_awakening_charge()
        if ki_chg or self.transform_timer > 0:
            pct = int(round((1.0 - self.transform_timer / max(0.1, self.transform_max)) * 100)) if self.transform_timer > 0 else int(round(ki_prog * 100))
            return "ULTIMATE", f"ĐANG GỒNG KI... ({pct}%)", COL_GOLD
        is_cast, _p, _f = self.hand_ctrl.get_air_draw_state()
        prev_sh, _hp, fade_sh = self.hand_ctrl.get_air_draw_meta()
        sh_lbls = {"STAR": "★ NGŨ TINH", "CIRCLE": "○ BÁT QUÁI", "V_SHAPE": "∨ LÔI THẦN", "CROSS": "✕ SONG TRẢM", "LINE": "― PHONG TRẢM"}
        if fade_sh != "NONE":
            return "JUTSU", f"XUẤT CHIÊU: {sh_lbls.get(fade_sh, fade_sh)}", COL_GOLD
        if is_cast:
            if prev_sh != "NONE":
                return "JUTSU", f"GIỮ YÊN -> {sh_lbls.get(prev_sh, prev_sh)}", COL_GOLD
            return "JUTSU", "VẼ HÌNH & GIỮ YÊN...", COL_GOLD
        g = self.confirmed_gesture
        if "ULTIMATE" in g:
            return "ULTIMATE", "HỢP NHẤT TUYỆT KỸ", COL_GOLD
        if "FORCE_PUSH" in g:
            return "JUTSU", "ĐẨY LỰC TRỤC Z", COL_CYAN
        if "FIREBALL" in g:
            return "JUTSU", "HỎA ĐỘN LONG TRẢM", COL_ORANGE
        if "LIGHTNING" in g:
            return "JUTSU", "LÔI ĐỘN THIÊN ĐIỂU", COL_CYAN
        if "NORMAL_SLASH" in g:
            tel = self.hand_ctrl.get_cv_telemetry()
            if tel.get("speed", 0.0) > HEAVY_SLASH_SPEED:
                return "SLASH", "TRỌNG TRẢM HỎA DIỄM!", COL_ORANGE
            return "SLASH", "TRẢM KIẾM (2 NGÓN)", COL_CYAN
        if "GUARD" in g:
            return "GUARD", "PHÒNG THỦ (NẮM TAY)", COL_BRASS
        if "SHURIKEN" in g:
            return "SHURIKEN", "PHI TIÊU (NGÓN CÁI)", COL_GOLD
        if "SHADOW_DASH" in g:
            return "DASH", "LƯỚT NÉ (VẨY 5 NGÓN)", COL_TEAL_CHAKRA
        if "WEAPON_SWITCH" in g:
            return "SLASH", "ĐỔI VŨ KHÍ (NGÓN ÚT)", COL_RAGE_PURPLE
        if self.move_state == "JUMP":
            return "JUMP", "BẬT NHẢY (CHỈ LÊN)", COL_CYAN
        if self.move_state == "MOVE_LEFT":
            return "MOVE", "CHẠY TRÁI (CHỈ TRÁI)", COL_TEAL_CHAKRA
        if self.move_state == "MOVE_RIGHT":
            return "MOVE", "CHẠY PHẢI (CHỈ PHẢI)", COL_TEAL_CHAKRA
        if self.move_state == "CROUCH":
            return "IDLE", "HẠ THẤP (CHỈ XUỐNG)", COL_BRASS
        if self.raw_gesture == "NO HAND":
            return "IDLE", "CHỜ TÍN HIỆU TAY", COL_GRAY
        return "IDLE", "SẴN SÀNG", COL_BRASS

    def _webcam_state_color(self) -> tuple:
        """Màu viền phát sáng linh hoạt cho Lăng Kính Nhẫn Thuật theo trạng thái bàn tay."""
        if self.hand_ctrl.is_gesture_locked():
            return COL_CRIMSON_HP
        ki_chg, _kp = self.hand_ctrl.get_awakening_charge()
        if ki_chg or self.transform_timer > 0:
            return COL_GOLD
        is_cast, _p, _f = self.hand_ctrl.get_air_draw_state()
        if is_cast:
            return COL_GOLD
        g = self.confirmed_gesture
        if any(k in g for k in ("ULTIMATE", "FIREBALL", "LIGHTNING", "FORCE_PUSH", "WEAPON_SWITCH")):
            return COL_RAGE_PURPLE
        if "NORMAL_SLASH" in g:
            return COL_CYAN
        if "GUARD" in g:
            return COL_GOLD
        if "SHURIKEN" in g or "SHADOW_DASH" in g:
            return COL_CYAN
        if self.move_state in ("MOVE_LEFT", "MOVE_RIGHT", "JUMP", "CROUCH"):
            return COL_GREEN
        return COL_BRASS

    def draw_webcam_overlay(self):
        """
        Khung Webcam "Lăng Kính Nhẫn Thuật" (Sleek Webcam Widget):
        - Bo tròn góc mềm mại (border_radius=14), viền phát sáng đổi màu theo trạng thái tay
          (Xanh lá=Di chuyển, Xanh cyan=Chém, Vàng kim=Đỡ, Tím rực=Kết ấn 2 tay),
          kèm thanh nhãn trạng thái trượt mượt bên dưới.
        """
        wx, wy, ww, wh = WEBCAM_BOX_X, WEBCAM_BOX_Y, WEBCAM_BOX_W, WEBCAM_BOX_H
        rad = 14
        glow_col = self._webcam_state_color()

        # Quầng sáng mềm bao quanh Lăng Kính đổi màu theo trạng thái tay
        glow_s = pygame.Surface((ww + 16, wh + 16), pygame.SRCALPHA)
        pygame.draw.rect(glow_s, (*glow_col, 48), (0, 0, ww + 16, wh + 16), border_radius=rad + 6)
        pygame.draw.rect(glow_s, (10, 9, 15, 218), (6, 6, ww + 4, wh + 4), border_radius=rad + 1)
        self.screen.blit(glow_s, (wx - 8, wy - 8))

        # Cắt khung hình Webcam theo mặt nạ bo tròn mềm mại border_radius=14
        if self.hand_ctrl.camera_available and self.cam_surf is not None:
            self.cam_masked_buf.fill((0, 0, 0, 0))
            self.cam_masked_buf.blit(self.cam_surf, (0, 0))
            self.cam_masked_buf.blit(self.cam_oct_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            self.screen.blit(self.cam_masked_buf, (wx, wy))
        else:
            _draw_text_shadow(self.screen, "LĂNG KÍNH NHẪN THUẬT", self.font_label, COL_BRASS, wx + ww // 2, wy + wh // 2 - 16, center=True)
            msg = self.hand_ctrl.error_message or "Đang kết nối Webcam..."
            _draw_text_shadow(self.screen, msg[:26], self.font_label, COL_GRAY, wx + ww // 2, wy + wh // 2 + 4, center=True)

        # Viền phát sáng bo góc mềm mại border_radius=14 + Thanh đèn 5 ngón tay trực quan (C T G A U)
        pygame.draw.rect(self.screen, glow_col, (wx, wy, ww, wh), 2, border_radius=rad)
        pygame.draw.rect(self.screen, (255, 250, 238), (wx + 2, wy + 2, ww - 4, wh - 4), 1, border_radius=rad - 2)
        tel_hud = self.hand_ctrl.get_cv_telemetry()
        act_f = tel_hud.get("active_fingers", (False, False, False, False, False))
        f_labels = ("C", "T", "G", "A", "U")
        for fi, flbl in enumerate(f_labels):
            is_u = bool(act_f[fi]) if fi < len(act_f) else False
            fx = wx + 8 + fi * 22
            fy = wy + 7
            fp = pygame.Surface((19, 17), pygame.SRCALPHA)
            pygame.draw.rect(fp, (16, 48, 44, 220) if is_u else (12, 12, 18, 175), (0, 0, 19, 17), border_radius=4)
            pygame.draw.rect(fp, (*COL_CYAN, 240) if is_u else (90, 92, 108, 160), (0, 0, 19, 17), 1, border_radius=4)
            self.screen.blit(fp, (fx, fy))
            _draw_text_shadow(self.screen, flbl, self.font_label, COL_CYAN if is_u else COL_GRAY, fx + 9, fy + 1, center=True)
        _draw_text_shadow(self.screen, f"{int(round(self.current_fps)):02d} FPS", self.font_label, (205, 200, 190), wx + ww - 10, wy + 6, right=True)

        # Thanh nhãn trạng thái trượt mượt bên dưới (Smooth Sliding Gesture Pill + Thanh độ ổn định)
        ikind, itext, icol = self._gesture_pill_info()
        if itext != self.pill_prev_text:
            self.pill_prev_text = itext
            self.pill_slide_t = 0.0
        slide_off = int(round((1.0 - ease_out_cubic(self.pill_slide_t)) * 10.0))

        pill_y = wy + wh + 8
        pill_h = 30
        pill_s = pygame.Surface((ww, pill_h), pygame.SRCALPHA)
        pygame.draw.rect(pill_s, (12, 11, 17, 208), (0, 0, ww, pill_h), border_radius=10)
        pygame.draw.rect(pill_s, (*glow_col, 225), (0, 0, ww, pill_h), 1, border_radius=10)
        conf_v = max(0.0, min(1.0, float(tel_hud.get("gesture_conf", 0.0))))
        if conf_v > 0.05:
            pygame.draw.rect(pill_s, (*icol, 210), (8, pill_h - 4, int((ww - 16) * conf_v), 2), border_radius=1)
        self.screen.blit(pill_s, (wx, pill_y))
        self._draw_gesture_icon(self.screen, ikind, wx + 20, pill_y + pill_h // 2 + slide_off // 2, icol)
        _draw_text_shadow(self.screen, itext, self.font_label, icol, wx + 36, pill_y + 6 + slide_off // 2)

        if self.show_cv_telemetry:
            cx, cy = wx - 2, pill_y + pill_h + 8
            self.screen.blit(self.cv_panel, (cx, cy))
            tel = self.hand_ctrl.get_cv_telemetry()
            _draw_spaced_text(self.screen, "CV TELEMETRY", self.font_label, COL_BRASS, cx + 12, cy + 8, spacing=1)
            _draw_text_shadow(self.screen, f"{tel['cv_fps']:.0f}FPS | {tel['infer_ms']:.1f}ms | {tel['hands']}/2", self.font_label, COL_TEAL_CHAKRA, cx + 12, cy + 30)
            _draw_text_shadow(self.screen, f"H1[{tel['h1_fingers']}]: {tel['h1_tag'][:10]}", self.font_label, COL_IVORY, cx + 12, cy + 52)
            _draw_text_shadow(self.screen, f"H2[{tel['h2_fingers']}]: {tel['h2_tag'][:10]}", self.font_label, COL_GOLD, cx + 12, cy + 74)
            _draw_text_shadow(self.screen, f"Spd:{tel.get('speed', 0.0):.2f} | Z:{tel.get('z_growth', 1.0):.2f}x", self.font_label, COL_ORANGE if tel.get('speed', 0.0) > HEAVY_SLASH_SPEED else COL_GRAY, cx + 12, cy + 96)

    def _draw_cursor(self):
        """
        Con Trỏ Bàn Tay Ảo Có Vệt Sáng (Fluid Ribbon Hand Cursor):
        - Đốm lửa linh hồn #00F5D4 với dải lụa 10 điểm uốn lượn mềm mại phía sau.
        - Sóng gợn tròn (Ripple Effect) + hạt sáng tỏa ra khi Dwell Click / Pinch Click.
        """
        # 1. Vẽ sóng gợn tròn & hạt sáng chạm (luôn hiển thị dù tay vừa rời khỏi)
        for rp in self.cursor_ripples:
            if rp["t"] < 0:
                continue
            u = ease_out_cubic(rp["t"] / rp["dur"])
            rad = max(3, int(6 + rp["max_r"] * u))
            a = max(0, min(255, int(230 * (1.0 - u))))
            rs = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
            pygame.draw.circle(rs, (*rp["color"], a), (rad + 4, rad + 4), rad, max(1, int(3 * (1.0 - u) + 1)))
            self.screen.blit(rs, (int(rp["x"]) - rad - 4, int(rp["y"]) - rad - 4))
        for sp in self.cursor_sparks:
            ratio = sp["life"] / max(0.01, sp["max_life"])
            r_s = max(1, int(3 * ratio + 1))
            pygame.draw.circle(self.screen, sp["color"], (int(sp["x"]), int(sp["y"])), r_s)

        if not self.pointer_active:
            return
        px, py = int(self.pointer_x), int(self.pointer_y)

        # 2. Dải lụa ánh sáng (Ribbon Trail 10 điểm) uốn lượn mềm mại theo quỹ đạo ngón trỏ
        pts = list(self.pointer_trail)
        n_pts = len(pts)
        if n_pts >= 2:
            rib = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            for i in range(1, n_pts):
                u = i / float(n_pts - 1)
                w_outer = max(2, int(11 * u))
                w_inner = max(1, int(4 * u))
                pygame.draw.line(rib, (*COL_CYAN, int(125 * (u ** 1.4))), pts[i - 1], pts[i], w_outer)
                pygame.draw.line(rib, (235, 255, 252, int(215 * (u ** 1.6))), pts[i - 1], pts[i], w_inner)
            self.screen.blit(rib, (0, 0))

        # 3. Đốm lửa linh hồn xanh ngọc (#00F5D4) phát sáng nhịp thở tại đầu ngón tay
        pulse = 0.85 + 0.15 * math.sin(self.anim_time * 10.0)
        orb = pygame.Surface((56, 56), pygame.SRCALPHA)
        pygame.draw.circle(orb, (*COL_CYAN, int(62 * pulse)), (28, 28), 22)
        pygame.draw.circle(orb, (*COL_CYAN, int(145 * pulse)), (28, 28), 11)
        pygame.draw.circle(orb, (255, 255, 255, 245), (28, 28), 5)
        self.screen.blit(orb, (px - 28, py - 28))

        # 4. Vòng tròn nạp tiến trình (Dwell Progress Ring) phát sáng rực rỡ khi giữ chọn
        if self.cursor_hover and self.cursor_dwell > 0:
            prog = min(1.0, self.cursor_dwell / DWELL_CLICK_SECONDS)
            e_prog = ease_out_cubic(prog)
            pygame.draw.circle(self.screen, (95, 78, 42), (px, py), 22, 1)
            pygame.draw.arc(self.screen, COL_GOLD, (px - 22, py - 22, 44, 44), -math.pi * 0.5, -math.pi * 0.5 + math.tau * e_prog, 4)
            pygame.draw.arc(self.screen, COL_CYAN, (px - 26, py - 26, 52, 52), -math.pi * 0.5, -math.pi * 0.5 + math.tau * e_prog, 2)

    def _draw_menu_hero_backdrop(self):
        """
        Nền Sống Động + Hiệu Ứng Gyro-Parallax theo Con Trỏ Tay (±15px):
        - Đêm Huyết Nguyệt với mây trôi chậm, quầng trăng nhịp thở (Breathing Glow),
          bóng Ninja Kage, tàn lửa đỏ và cánh hoa anh đào bay chéo màn hình.
        """
        px_p, py_p = self.parallax_x, self.parallax_y
        grad = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        grad.fill((9, 8, 14, 188))

        # Lớp 1 (Xa): Mây bão đêm trôi chậm theo thời gian + Parallax 0.35x
        for cx_c, cy_c, cw_c, ch_c, _spd in self.menu_clouds:
            rx = int(cx_c + px_p * 0.35)
            ry = int(cy_c + py_p * 0.35)
            pygame.draw.ellipse(grad, (28, 16, 36, 95), (rx, ry, int(cw_c), int(ch_c)))
            pygame.draw.ellipse(grad, (95, 24, 40, 48), (rx + 18, ry + int(ch_c * 0.45), int(cw_c * 0.8), int(ch_c * 0.45)))

        # Lớp 2 (Trung): Mặt Trăng Máu tỏa quầng sáng nhịp thở (Breathing Glow) + Parallax 0.60x
        breath = 0.82 + 0.18 * math.sin(self.anim_time * 1.9)
        mx = int(960 + px_p * 0.60)
        my = int(268 + py_p * 0.60)
        for rad, col_a in (
            (int(235 * breath), (139, 30, 36, int(34 * breath))),
            (int(172 * (0.94 + 0.06 * breath)), (185, 34, 48, int(58 * breath))),
            (116, (217, 43, 58, 200)),
            (108, (242, 78, 78, 232)),
        ):
            pygame.draw.circle(grad, col_a, (mx, my), rad)

        # Lớp 3 (Gần): Bóng mái đền cổ + Ninja Kage Parallax 1.0x (±15px)
        dx_k, dy_k = int(px_p), int(py_p)
        roof_pts = [(675 + dx_k, 622 + dy_k), (825 + dx_k, 560 + dy_k), (1135 + dx_k, 546 + dy_k), (1310 + dx_k, 590 + dy_k), (1310, 740), (620, 740)]
        pygame.draw.polygon(grad, (11, 9, 15, 246), roof_pts)
        pygame.draw.line(grad, (*COL_BRASS, 138), (675 + dx_k, 622 + dy_k), (825 + dx_k, 560 + dy_k), 2)
        pygame.draw.line(grad, (*COL_CRIMSON_HP, 165), (825 + dx_k, 560 + dy_k), (1135 + dx_k, 546 + dy_k), 2)
        self.screen.blit(grad, (0, 0))

        # Khăn choàng đỏ dài bay trong gió sau bóng Ninja Kage
        kx, ky = 948 + dx_k, 558 + dy_k
        sc_pts = []
        for i in range(9):
            sx_n = kx - 12 - i * 24
            sy_n = ky - 148 + int(math.sin(self.anim_time * 4.6 - i * 0.55) * (5 + i * 2.2)) + i * 3
            sc_pts.append((sx_n, sy_n))
        pygame.draw.lines(self.screen, COL_VERMILION_DEEP, False, sc_pts, 11)
        pygame.draw.lines(self.screen, COL_CRIMSON_HP, False, sc_pts, 5)

        hero = pygame.transform.scale(self.sprites.kenji["IDLE"], (210, 226))
        sil = hero.copy()
        sil.fill((14, 12, 20, 255), special_flags=pygame.BLEND_RGBA_MULT)
        self.screen.blit(sil, sil.get_rect(midbottom=(kx, ky + 6)))
        hero.set_alpha(96)
        self.screen.blit(hero, hero.get_rect(midbottom=(kx, ky + 6)))
        pygame.draw.line(self.screen, COL_CYAN, (kx + 18, ky - 110), (kx + 116, ky - 168), 3)
        pygame.draw.line(self.screen, COL_IVORY, (kx + 20, ky - 110), (kx + 114, ky - 167), 1)
        pygame.draw.circle(self.screen, COL_CYAN, (kx + 14, ky - 158), 3)

        # Lớp 4 (Tiền cảnh Parallax 1.35x): Cánh hoa anh đào, lá trúc & tàn lửa đỏ bay chéo màn hình
        for lx, ly, _vx, _vy, ang, kind in self.menu_leaves:
            ix = int(lx + px_p * 1.35)
            iy = int(ly + py_p * 1.35)
            if kind == "PETAL":
                dx_l, dy_l = int(math.cos(ang) * 7), int(math.sin(ang) * 4)
                pygame.draw.polygon(self.screen, COL_SAKURA, [(ix - dx_l, iy - dy_l), (ix, iy - 4), (ix + dx_l, iy + dy_l), (ix, iy + 3)])
                pygame.draw.circle(self.screen, (255, 225, 236), (ix, iy), 1)
            elif kind == "LEAF":
                dx_l, dy_l = int(math.cos(ang) * 9), int(math.sin(ang) * 4)
                pygame.draw.polygon(self.screen, (32, 46, 42), [(ix - dx_l, iy - dy_l), (ix, iy - 3), (ix + dx_l, iy + dy_l), (ix, iy + 3)])
                pygame.draw.line(self.screen, (78, 118, 102), (ix - dx_l, iy - dy_l), (ix + dx_l, iy + dy_l), 1)
            else:
                pygame.draw.circle(self.screen, COL_CRIMSON_HP, (ix, iy), 3)
                pygame.draw.circle(self.screen, COL_GOLD, (ix, iy), 1)

    def draw_start_screen(self):
        self._draw_menu_hero_backdrop()

        # CỘT TRÁI BẤT ĐỐI XỨNG (xuất hiện trượt mượt & phản hồi Parallax ngược nhẹ)
        u_title = ease_out_cubic(min(1.0, self.screen_enter_t / 0.38))
        tx = 74 - int(round((1.0 - u_title) * 45.0)) - int(self.parallax_x * 0.14)
        ty_off = -int(self.parallax_y * 0.10)

        _draw_text_shadow(self.screen, "最後の忍   •   KAGE NO DENSETSU", self.font_jp, COL_BRASS, tx, 48 + ty_off)
        pygame.draw.line(self.screen, COL_BRASS, (tx, 80 + ty_off), (tx + int(388 * u_title), 80 + ty_off), 1)
        if u_title > 0.8:
            pygame.draw.polygon(self.screen, COL_GOLD, [(tx + 394, 80 + ty_off), (tx + 398, 76 + ty_off), (tx + 402, 80 + ty_off), (tx + 398, 84 + ty_off)])

        _draw_text_shadow(self.screen, "SHADOW OF THE", self.font_hero, COL_IVORY, tx, 92 + ty_off)
        _draw_text_shadow(self.screen, "LAST CLAN", self.font_hero, COL_BRASS, tx, 144 + ty_off)
        _draw_spaced_text(self.screen, "RAGEBOUND  •  FLUID MOTION & 2-HAND CV", self.font_label, COL_TEAL_CHAKRA, tx, 204 + ty_off, spacing=3)

        # Cụm Nút Thẻ Đao Mượt Mà (Staggered 0.06s mỗi nút + Hover 1.05x + Slide 16px + Light Sweep)
        rects = self._get_start_rects()
        cur_mode_lbl = "AI TỰ CHƠI (GODLIKE BOT)" if self.ai_autoplay else self.game_mode
        self._draw_katana_button(rects["start_btn"], "start_btn", "BẮT ĐẦU CHIẾN DỊCH", f"Chế độ: {cur_mode_lbl} • SPACE hoặc giữ tay 1.5s", active=True, accent=COL_CYAN if self.ai_autoplay else COL_CRIMSON_HP, cut=18, order_idx=0)
        self._draw_katana_button(rects["stage_select_btn"], "stage_select_btn", "CHỌN CHƯƠNG (5 ACT)", "Rừng Trúc • Làng Cổ • Mái Đền • Ma Giới • Ma Vương", accent=COL_BRASS, cut=16, order_idx=1)
        self._draw_katana_button(rects["mode_dojo"], "mode_dojo", "VÕ ĐƯỜNG HUẤN LUYỆN (DOJO)", "Thử cử chỉ 2 tay, 3 vũ khí & kết liễu Boss bất tử", active=(self.game_mode == "DOJO"), accent=COL_TEAL_CHAKRA, cut=16, order_idx=2)
        self._draw_katana_button(rects["mode_ai_btn"], "mode_ai_btn", "AI TỰ CHƠI NHƯ HACK (AUTO BOT)", "Tự Perfect Parry, Deflect, Kết Ấn & Kết Liễu Boss [F4]", active=self.ai_autoplay, accent=COL_CYAN, cut=16, order_idx=3)

        _draw_spaced_text(self.screen, "CHẾ ĐỘ CHƠI", self.font_label, COL_BRASS, tx, 456 + ty_off, spacing=2)
        self._draw_katana_button(rects["mode_story"], "mode_story", "STORY", active=(self.game_mode == "STORY" and not self.ai_autoplay), accent=COL_TEAL_CHAKRA, cut=10, order_idx=4)
        self._draw_katana_button(rects["mode_survival"], "mode_survival", "SURVIVAL", active=(self.game_mode == "SURVIVAL" and not self.ai_autoplay), accent=COL_RAGE_PURPLE, cut=10, order_idx=5)
        self._draw_katana_button(rects["mode_dojo_tab"], "mode_dojo_tab", "DOJO", active=(self.game_mode == "DOJO" and not self.ai_autoplay), accent=COL_BRASS, cut=10, order_idx=6)
        self._draw_katana_button(rects["mode_ai"], "mode_ai", "AI HACK", active=self.ai_autoplay, accent=COL_CYAN, cut=10, order_idx=7)

        _draw_spaced_text(self.screen, "ĐỘ KHÓ", self.font_label, COL_BRASS, tx, 524 + ty_off, spacing=2)
        for i_d, dk in enumerate(DIFFICULTY_ORDER):
            cfg = DIFFICULTY_CONFIGS[dk]
            self._draw_katana_button(rects[f"diff_{dk}"], f"diff_{dk}", cfg["label"], active=(self.difficulty == dk), accent=cfg["color"], cut=10, order_idx=8 + i_d)

        pygame.draw.line(self.screen, (110, 88, 52), (tx, 592 + ty_off), (tx + 390, 592 + ty_off), 1)
        _draw_spaced_text(self.screen, "BẢNG VINH DANH MASTER NINJA", self.font_label, COL_BRASS, tx, 600 + ty_off, spacing=2)
        if self.high_scores:
            for i, en in enumerate(self.high_scores[:3]):
                row_s = f"#{i+1}  {en.get('score', 0):06d}  •  {en.get('progress', '')}  ({en.get('rank', 'B')})"
                _draw_text_shadow(self.screen, row_s, self.font_sm, COL_GOLD if i == 0 else (200, 196, 188), tx, 624 + ty_off + i * 22)
        else:
            _draw_text_shadow(self.screen, "Chưa có kỷ lục — Hãy viết nên huyền thoại gia tộc.", self.font_sm, COL_GRAY, tx, 628 + ty_off)

        self.draw_webcam_overlay()
        self._draw_cursor()

    def _draw_stage_story_intro(self):
        """Màn cốt truyện chạy chữ điện ảnh (Scrolling + Typewriter) khi bắt đầu vào từng màn chơi."""
        t = self.stage_story_elapsed
        dur = max(1.0, self.stage_story_dur)
        fade_in = min(1.0, t / 0.42)
        fade_out = min(1.0, max(0.0, (dur - t) / 0.45))
        alpha_k = ease_out_cubic(min(fade_in, fade_out))

        # Nền tối điện ảnh + viền letterbox trên/dưới
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((7, 6, 11, int(218 * alpha_k)))
        bar_h = 56
        pygame.draw.rect(ov, (4, 4, 7, int(245 * alpha_k)), (0, 0, SCREEN_WIDTH, bar_h))
        pygame.draw.rect(ov, (4, 4, 7, int(245 * alpha_k)), (0, SCREEN_HEIGHT - bar_h, SCREEN_WIDTH, bar_h))
        pygame.draw.line(ov, (*COL_BRASS, int(210 * alpha_k)), (0, bar_h), (SCREEN_WIDTH, bar_h), 1)
        pygame.draw.line(ov, (*COL_BRASS, int(210 * alpha_k)), (0, SCREEN_HEIGHT - bar_h), (SCREEN_WIDTH, SCREEN_HEIGHT - bar_h), 1)

        # Tàn lửa & cánh hoa anh đào trôi chậm trên nền cốt truyện
        for i in range(22):
            px_e = int((i * 73 + t * (28 + (i % 5) * 9)) % (SCREEN_WIDTH + 60)) - 30
            py_e = int((i * 47 + t * (16 + (i % 4) * 7) + math.sin(t * 1.8 + i) * 14) % (SCREEN_HEIGHT - 120)) + 60
            col_e = COL_CRIMSON_HP if (i % 3 == 0) else (COL_GOLD if i % 3 == 1 else (238, 162, 180))
            pygame.draw.circle(ov, (*col_e, int(135 * alpha_k)), (px_e, py_e), 2 if i % 2 == 0 else 3)

        self.screen.blit(ov, (0, 0))

        # Tiêu đề chương (ACT 1-X + Tên Màn)
        cx = SCREEN_WIDTH // 2
        hdr_y = 104 - int((1.0 - fade_in) * 18)
        _draw_spaced_text(self.screen, f"{self.stage_act}   •   CỐT TRUYỆN CHƯƠNG", self.font_label, COL_BRASS, cx, hdr_y, spacing=4, center=True)
        _draw_text_shadow(self.screen, self.stage_title, self.font_title, COL_IVORY, cx, hdr_y + 26, center=True)
        div_w = int(260 * ease_out_cubic(min(1.0, t / 0.55)))
        pygame.draw.line(self.screen, COL_BRASS, (cx - div_w, hdr_y + 84), (cx + div_w, hdr_y + 84), 1)
        if div_w > 20:
            pygame.draw.polygon(self.screen, COL_GOLD, [(cx, hdr_y + 80), (cx + 5, hdr_y + 84), (cx, hdr_y + 88), (cx - 5, hdr_y + 84)])

        # Khung chạy chữ cốt truyện (Cuộn nhẹ từ dưới lên + Gõ từng ký tự Typewriter mượt mà)
        lines = self.stage_story_lines or [self.stage_hint]
        box_y, box_h = 224, 290
        box_surf = pygame.Surface((SCREEN_WIDTH - 160, box_h), pygame.SRCALPHA)
        bw = box_surf.get_width()

        # Tốc độ gõ chữ & cuộn nhẹ
        chars_per_sec = 46.0 if len(lines) >= 3 else 56.0
        total_chars = sum(len(ln) for ln in lines)
        shown_budget = int(max(0.0, t - 0.30) * chars_per_sec)
        scroll_shift = max(0.0, (t - 0.30) * (10.5 if len(lines) >= 3 else 5.0))
        line_gap = 56
        base_y = 48.0 - scroll_shift

        rem = shown_budget
        for idx_l, ln in enumerate(lines):
            if rem <= 0:
                break
            take = min(len(ln), rem)
            rem -= len(ln)
            sub_txt = ln[:take]
            is_typing = (take < len(ln))
            ly = int(base_y + idx_l * line_gap)
            if -36 <= ly <= box_h + 10:
                col_txt = COL_GOLD if (idx_l == len(lines) - 1 and not is_typing) else COL_IVORY
                surf_t = self.font_ui.render(sub_txt, True, col_txt)
                surf_sh = self.font_ui.render(sub_txt, True, (6, 5, 10))
                tx = (bw - surf_t.get_width()) // 2
                box_surf.blit(surf_sh, (tx + 2, ly + 2))
                box_surf.blit(surf_t, (tx, ly))
                if is_typing and int(self.anim_time * 10.0) % 2 == 0:
                    pygame.draw.rect(box_surf, COL_GOLD, (tx + surf_t.get_width() + 4, ly + 3, 3, surf_t.get_height() - 6))
            if is_typing:
                break

        self.screen.blit(box_surf, (80, box_y))

        # Gợi ý chiến thuật của màn + Hướng dẫn bỏ qua
        _draw_text_shadow(self.screen, self.stage_hint, self.font_sm, COL_TEAL_CHAKRA, cx, SCREEN_HEIGHT - 122, center=True)
        pulse = 0.55 + 0.45 * math.sin(self.anim_time * 4.5)
        skip_col = (int(197 * pulse), int(160 * pulse), int(89 * pulse))
        _draw_spaced_text(self.screen, "NHẤN [SPACE] / CLICK / GIƠ 5 NGÓN TAY ĐỂ BỎ QUA", self.font_label, skip_col, cx, SCREEN_HEIGHT - 84, spacing=2, center=True)

        # Thanh tiến trình chạy chữ ở mép dưới
        prog = max(0.0, min(1.0, t / dur))
        pygame.draw.rect(self.screen, (28, 24, 34), (160, SCREEN_HEIGHT - 30, SCREEN_WIDTH - 320, 4))
        pygame.draw.rect(self.screen, COL_GOLD, (160, SCREEN_HEIGHT - 30, int((SCREEN_WIDTH - 320) * prog), 4))

    def draw(self):
        if self.game_state == STATE_INTRO:
            self.intro_player.draw(self.screen)
            pygame.display.flip()
            return
        if self.cutscene.finisher_active:
            self.cutscene.draw_finisher(self.screen)
            pygame.display.flip()
            return

        # ======================================================================
        # BƯỚC 1: VẼ TOÀN BỘ THẾ GIỚI GAME LÊN PIXEL CANVAS GỐC 640x360
        # ======================================================================
        p = self.pixel_canvas
        self.bg_world.draw(p, self.stage_sky, self.camera_x, self.anim_time)
        # Vũng nước mưa mặt đất phản chiếu thời gian thực (Kenji + Trăng Máu + Kiếm Khí)
        kspr_ref = self._get_kenji_sprite()
        for wp in self.water_puddles:
            wp.draw(p, self.camera_x, self.anim_time, kspr_ref, self.px, self.py, self.vfx.slashes)
        if self.torii_shrine:
            self.torii_shrine.draw(p, self.camera_x, self.anim_time)
        for w in self.walls:
            w.draw(p, self.camera_x)
        for pl in self.platforms:
            pl.draw(p, self.camera_x)
        for prop in self.hanging_props:
            prop.draw(p, self.camera_x, self.anim_time)
        for fz in self.fire_zones:
            fz.draw(p, self.camera_x, self.anim_time)
        for rg in self.ragdolls:
            rg.draw(p, self.camera_x)
        for e in self.enemies:
            e.draw(p, self.sprites, self.camera_x)
        self._draw_kenji_pixel(p)
        for orb in self.energy_orbs:
            orb.draw(p, self.camera_x)
        for pr in self.projectiles:
            pr.draw(p, self.camera_x)
        self.vfx.draw_pixel_layer(p, self.camera_x)
        # Lớp tiền cảnh mềm mại (bokeh chiều sâu 1.25x parallax + viền sáng tối điện ảnh theo từng bản đồ)
        self.bg_world.draw_foreground(p, self.stage_sky, self.camera_x, self.anim_time)

        # Rung camera trực tiếp trên pixel canvas
        if self.shake_t > 0:
            ox = int(random.uniform(-self.shake_amp, self.shake_amp))
            oy = int(random.uniform(-self.shake_amp, self.shake_amp))
            self.shake_buf.blit(p, (0, 0))
            p.fill(COL_BG_ABYSS)
            p.blit(self.shake_buf, (ox, oy))

        # ======================================================================
        # BƯỚC 2: PHÓNG TO NEAREST-NEIGHBOR 640x360 -> 1280x720 (SẮC NÉT TỪNG PIXEL!)
        # ======================================================================
        pygame.transform.scale(p, (SCREEN_WIDTH, SCREEN_HEIGHT), self.screen)

        if self.game_state == "START":
            self.draw_start_screen()
            self._draw_transition_overlay()
            pygame.display.flip()
            return

        if self.game_state == "STAGE_SELECT":
            self._draw_menu_hero_backdrop()
            _draw_text_shadow(self.screen, "物語選択   •   CHỌN CHƯƠNG CHIẾN DỊCH", self.font_jp, COL_BRASS, 72, 48)
            pygame.draw.line(self.screen, COL_BRASS, (72, 80), (492, 80), 1)
            _draw_text_shadow(self.screen, "CHIẾN DỊCH 5 CHƯƠNG", self.font_title, COL_IVORY, 72, 92)
            rects = self._get_stage_select_rects()
            stage_cols = {1: COL_TEAL_CHAKRA, 2: COL_CYAN, 3: COL_ORANGE, 4: COL_RAGE_PURPLE, 5: COL_CRIMSON_HP}
            stage_subs = {
                1: "Mưa Đêm • Phản Chiếu Mặt Nước • Cổng Đền Torii",
                2: "Sương Mù • Lồng Đèn Vật Lý • Vũng Nước",
                3: "Mái Đền Rực Lửa • Tường Bám • Quỷ Bay Tengu",
                4: "Cổng Địa Ngục • Võ Sĩ Oni Giáp Sắt",
                5: "ĐẠI CHIẾN BOSS CUỐI: GIANT DEMON LORD",
            }
            for st in range(1, TOTAL_STAGES + 1):
                rk = f"stage_{st}"
                cfg = STAGE_CONFIGS[st]
                self._draw_katana_button(rects[rk], rk, f"[{st}]  {cfg['act_code']}  —  {cfg['title']}", stage_subs[st], accent=stage_cols[st], cut=18, order_idx=st - 1)
            self._draw_katana_button(rects["stage_back"], "stage_back", "<-  QUAY LẠI MENU", accent=COL_CRIMSON_HP, cut=14, order_idx=5)

            # KHUNG XEM TRƯỚC BẢN ĐỒ SỐNG ĐỘNG (LIVE ANIMATED MAP PREVIEW CARD)
            sel_st = self.stage if 1 <= self.stage <= TOTAL_STAGES else 1
            for st_i in range(1, TOTAL_STAGES + 1):
                if self.btn_hover_anim.get(f"stage_{st_i}", 0.0) > 0.25 or rects[f"stage_{st_i}"].collidepoint(int(self.pointer_x), int(self.pointer_y)):
                    sel_st = st_i
                    break
            p_cfg = STAGE_CONFIGS[sel_st]
            p_theme = p_cfg["sky_theme"]
            p_acc = stage_cols[sel_st]
            p_boss_map = {
                1: ("BOSS_BAMBOO", "BOSS: THỢ SĂN HUYẾT TRÚC", "Mưa đêm • Đom đóm • Lá trúc • Phản chiếu mặt nước"),
                2: ("BOSS_MIST", "BOSS: QUỶ SƯ HUYỀN MỘNG", "Sương mù cuộn • Đèn trời • Hoa anh đào bay"),
                3: ("BOSS_FLAME", "BOSS: HỎA TƯỚNG THIẾT GIÁP", "Ánh lửa rực • Khói mờ • Tàn tro nóng bỏng"),
                4: ("BOSS_ABYSS", "BOSS: HỘ VỆ LÔI QUỶ", "Cực quang tím • Tinh linh Ma Giới • Sét chân trời"),
                5: ("DEMON_LORD", "BOSS CUỐI: GIANT DEMON LORD", "Trăng Máu khổng lồ • Hoa anh đào đỏ • Đại sảnh"),
            }
            b_kind, b_name, b_atmo = p_boss_map[sel_st]
            card_r = pygame.Rect(536, 266, 694, 392)
            card_s = pygame.Surface((card_r.w, card_r.h), pygame.SRCALPHA)
            pygame.draw.rect(card_s, (10, 10, 18, 220), (0, 0, card_r.w, card_r.h), border_radius=14)
            pygame.draw.rect(card_s, (*p_acc, 185), (0, 0, card_r.w, card_r.h), 2, border_radius=14)
            self.screen.blit(card_s, card_r.topleft)

            # Vẽ trực tiếp thế giới bản đồ đang xem trước lên pixel_canvas rồi thu gọn mượt
            prev_cam = (self.anim_time * 36.0) % 2400.0
            self.bg_world.draw(p, p_theme, prev_cam, self.anim_time)
            self.bg_world.draw_foreground(p, p_theme, prev_cam, self.anim_time)
            if b_kind in self.sprites.enemies:
                bspr = self.sprites.enemies[b_kind].get("F0_L", self.sprites.enemies[b_kind]["F0"])
                p.blit(bspr, bspr.get_rect(midbottom=(495, GROUND_Y)))
            kspr_p = self.sprites.kenji["IDLE"]
            p.blit(kspr_p, kspr_p.get_rect(midbottom=(155, GROUND_Y)))
            prev_img = pygame.transform.smoothscale(p, (card_r.w - 28, 262))
            self.screen.blit(prev_img, (card_r.x + 14, card_r.y + 14))
            pygame.draw.rect(self.screen, (*p_acc, 140), (card_r.x + 14, card_r.y + 14, card_r.w - 28, 262), 1)

            # Thông tin chi tiết bản đồ & Boss bên dưới khung xem trước
            _draw_spaced_text(self.screen, f"{p_cfg['act_code']}  •  {p_cfg['title'].upper()}", self.font_ui, COL_IVORY, card_r.x + 20, card_r.y + 286, spacing=1)
            _draw_text_shadow(self.screen, b_name, self.font_sm, p_acc, card_r.x + 20, card_r.y + 322)
            _draw_text_shadow(self.screen, f"Hiệu ứng map: {b_atmo}", self.font_sm, (198, 206, 220), card_r.x + 20, card_r.y + 350)

            self.draw_webcam_overlay()
            self._draw_cursor()
            self._draw_transition_overlay()
            pygame.display.flip()
            return

        # Chữ bay sắc nét + HUD Chiến Đấu Tối Giản + Gương Thần Nhẫn Thuật
        self.vfx.draw_floats_hd(self.screen, self.font_ui, self.font_h1, self.camera_x)
        self.draw_retro_hud()
        self.draw_webcam_overlay()

        if self.cutscene.cutin_timer > 0:
            self.cutscene.draw_cutin(self.screen)

        if self.game_state == "STAGE_INTRO":
            self._draw_stage_story_intro()
        elif self.game_state == "STAGE_CLEAR":
            band = pygame.Surface((SCREEN_WIDTH, 250), pygame.SRCALPHA)
            band.fill((10, 9, 14, 222))
            pygame.draw.line(band, COL_BRASS, (0, 0), (SCREEN_WIDTH, 0), 1)
            pygame.draw.line(band, COL_BRASS, (0, 249), (SCREEN_WIDTH, 249), 1)
            self.screen.blit(band, (0, 225))
            _draw_spaced_text(self.screen, f"HOÀN THÀNH {self.stage_act}", self.font_title, COL_BRASS, SCREEN_WIDTH // 2, 240, spacing=4, center=True)
            _draw_spaced_text(self.screen, f"SCORE {self.score:06d}   •   HUY HIỆU THỬ THÁCH", self.font_label, COL_IVORY, SCREEN_WIDTH // 2, 304, spacing=2, center=True)
            for idx_m, (m_title, m_val, m_ok) in enumerate(self.last_stage_medals):
                mx = 220 + idx_m * 300
                mr = pygame.Rect(mx, 338, 260, 82)
                ms = pygame.Surface((mr.w, mr.h), pygame.SRCALPHA)
                mpts = [(0, 0), (mr.w, 0), (mr.w - 14, mr.h), (0, mr.h)]
                pygame.draw.polygon(ms, (44, 18, 24, 200) if m_ok else (16, 14, 20, 185), mpts)
                pygame.draw.polygon(ms, (*(COL_GOLD if m_ok else COL_GRAY), 210), mpts, 1)
                self.screen.blit(ms, mr.topleft)
                _draw_text_shadow(self.screen, ("★ " if m_ok else "☆ ") + m_title, self.font_label, COL_GOLD if m_ok else COL_GRAY, mr.centerx - 4, mr.y + 14, center=True)
                _draw_text_shadow(self.screen, f"{m_val} • {'ĐẠT (+400)' if m_ok else 'CHƯA ĐẠT'}", self.font_ui, COL_TEAL_CHAKRA if m_ok else COL_GRAY, mr.centerx - 4, mr.y + 42, center=True)
            _draw_text_shadow(self.screen, "Đang chuyển chương tiếp theo (nhấn SPACE để tiếp ngay)...", self.font_sm, COL_BRASS, SCREEN_WIDTH // 2, 438, center=True)
        elif self.game_state == "PAUSE":
            self.dark_overlay.fill((8, 7, 12, 195))
            self.screen.blit(self.dark_overlay, (0, 0))
            _draw_text_shadow(self.screen, "一時停止   •   TẠM DỪNG", self.font_jp, COL_BRASS, 110, 178)
            pygame.draw.line(self.screen, COL_BRASS, (110, 210), (470, 210), 1)
            _draw_text_shadow(self.screen, "TẠM DỪNG CHIẾN ĐẤU", self.font_h1, COL_IVORY, 110, 220)
            for idx_p, (rk, lbl, col) in enumerate((("pause_resume", "TIẾP TỤC CHIẾN ĐẤU", COL_TEAL_CHAKRA), ("pause_restart", "CHƠI LẠI MÀN NÀY", COL_BRASS), ("pause_menu", "VỀ MENU CHÍNH", COL_CRIMSON_HP))):
                self._draw_katana_button(self._get_pause_rects()[rk], rk, lbl, accent=col, cut=16, order_idx=idx_p)
            self._draw_cursor()
        elif self.game_state in ("GAME_OVER", "VICTORY"):
            vic = (self.game_state == "VICTORY")
            self.dark_overlay.fill((8, 7, 12, 210))
            self.screen.blit(self.dark_overlay, (0, 0))
            panel_s = pygame.Surface((680, 465), pygame.SRCALPHA)
            p_pts = [(18, 0), (662, 0), (680, 18), (680, 447), (662, 465), (18, 465), (0, 447), (0, 18)]
            pygame.draw.polygon(panel_s, (12, 11, 16, 215), p_pts)
            pygame.draw.polygon(panel_s, (*(COL_BRASS if vic else COL_CRIMSON_HP), 220), p_pts, 1)
            self.screen.blit(panel_s, (72, 130))
            _draw_spaced_text(self.screen, "CHIẾN THẮNG TUYỆT ĐỐI" if vic else "CHIẾN BINH GỤC NGÃ", self.font_label, COL_BRASS if vic else COL_CRIMSON_HP, 412, 152, spacing=4, center=True)
            _draw_text_shadow(self.screen, "RAGEBOUND VICTORY" if vic else "GAME OVER", self.font_title, COL_GOLD if vic else COL_CRIMSON_HP, 412, 174, center=True)
            pygame.draw.line(self.screen, COL_BRASS, (130, 232), (694, 232), 1)
            avg_f = sum(self.fps_samples) / len(self.fps_samples) if self.fps_samples else self.current_fps
            tel = self.hand_ctrl.get_cv_telemetry()
            lines = [
                f"SCORE: {self.score:06d}   •   MAX COMBO: x{self.max_combo}   •   QUÁI HẠ: {self.kills}",
                f"GUILLOTINE: {self.boosts}   •   DEFLECT: {self.deflects}   •   PARRY: {self.parries}",
                f"HIỆU NĂNG: {avg_f:.1f} FPS   •   MEDIAPIPE: {tel['infer_ms']:.1f} ms   •   [F12] LƯU ẢNH",
            ]
            for i, ln in enumerate(lines):
                _draw_text_shadow(self.screen, ln, self.font_sm if i == 2 else self.font_ui, COL_TEAL_CHAKRA if i == 2 else COL_IVORY, 412, 250 + i * 38, center=True)
            if vic and self.last_stage_medals:
                for idx_m, (m_title, m_val, m_ok) in enumerate(self.last_stage_medals):
                    mr = pygame.Rect(98 + idx_m * 214, 384, 200, 66)
                    ms = pygame.Surface((mr.w, mr.h), pygame.SRCALPHA)
                    mpts = [(0, 0), (mr.w, 0), (mr.w - 12, mr.h), (0, mr.h)]
                    pygame.draw.polygon(ms, (44, 18, 24, 195) if m_ok else (16, 14, 20, 180), mpts)
                    pygame.draw.polygon(ms, (*(COL_GOLD if m_ok else COL_GRAY), 205), mpts, 1)
                    self.screen.blit(ms, mr.topleft)
                    _draw_text_shadow(self.screen, ("★ " if m_ok else "☆ ") + m_title, self.font_label, COL_GOLD if m_ok else COL_GRAY, mr.centerx - 4, mr.y + 12, center=True)
                    _draw_text_shadow(self.screen, f"{m_val} ({'ĐẠT' if m_ok else 'KHÓA'})", self.font_label, COL_TEAL_CHAKRA if m_ok else COL_GRAY, mr.centerx - 4, mr.y + 38, center=True)
            for idx_e, (rk, lbl, col) in enumerate((("end_replay", "CHƠI LẠI [R]", COL_TEAL_CHAKRA), ("end_menu", "MENU CHÍNH", COL_BRASS))):
                self._draw_katana_button(self._get_end_rects()[rk], rk, lbl, accent=col, cut=16, order_idx=idx_e)
            self._draw_cursor()

        self._draw_transition_overlay()
        pygame.display.flip()

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            self.record_fps_tick(dt)
            now = time.time()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.game_state == STATE_INTRO:
                        self.intro_player.request_skip(self.sound)
                        continue
                    if self.game_state == "PLAYING" and self.cutscene.finisher_active:
                        self.cutscene.skip_finisher()
                        continue
                    if self.game_state == "STAGE_INTRO":
                        self.intro_banner_t = 0.0
                        self.sound.play("step", 0.7)
                        continue
                    mx, my = event.pos
                    self.pointer_x, self.pointer_y = float(mx), float(my)
                    self._spawn_cursor_ripple(mx, my, COL_CYAN)
                    rmap = {"START": self._get_start_rects(), "STAGE_SELECT": self._get_stage_select_rects(),
                            "PAUSE": self._get_pause_rects(), "GAME_OVER": self._get_end_rects(), "VICTORY": self._get_end_rects()}.get(self.game_state, {})
                    for k, r in rmap.items():
                        if r.collidepoint(mx, my):
                            self._trigger_ui(k)
                            break
                elif event.type == pygame.KEYDOWN:
                    if self.game_state == STATE_INTRO:
                        if event.key in (pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_RETURN):
                            self.intro_player.request_skip(self.sound)
                        elif event.key == pygame.K_m:
                            self.sound.toggle_mute()
                        elif event.key == pygame.K_F12:
                            self.capture_screenshot()
                        continue
                    if self.game_state == "PLAYING" and self.cutscene.finisher_active:
                        if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                            self.cutscene.skip_finisher()
                        elif event.key == pygame.K_m:
                            self.sound.toggle_mute()
                        elif event.key == pygame.K_F12:
                            self.capture_screenshot()
                        continue
                    if event.key == pygame.K_m:
                        self.sound.toggle_mute()
                    elif event.key == pygame.K_t:
                        self.show_cv_telemetry = not self.show_cv_telemetry
                    elif event.key == pygame.K_l:
                        is_lck = self.hand_ctrl.toggle_gesture_lock()
                        self.toast_txt = "ĐÃ KHÓA CỬ CHỈ WEBCAM [L] (DÙNG PHÍM)" if is_lck else "ĐÃ MỞ KHÓA CỬ CHỈ WEBCAM [L]"
                        self.toast_t = 2.0
                    elif event.key == pygame.K_F1:
                        self.showcase_mode = not self.showcase_mode
                        self.toast_txt = f"BẢNG DEMO THUYẾT TRÌNH [F1]: {'BẬT' if self.showcase_mode else 'TẮT'}"
                        self.toast_t = 2.0
                    elif event.key == pygame.K_F2:
                        self.hand_ctrl.request_reconnect()
                        self.toast_txt = "ĐANG KẾT NỐI LẠI WEBCAM..."
                        self.toast_t = 2.0
                    elif event.key == pygame.K_F4:
                        self._toggle_ai_autoplay()
                    elif event.key == pygame.K_F12:
                        self.capture_screenshot()
                    elif event.key == pygame.K_p and self.game_state in ("PLAYING", "PAUSE"):
                        self.activate_skill("PAUSE_TOGGLE")
                    elif event.key == pygame.K_ESCAPE:
                        if self.game_state == "STAGE_INTRO":
                            self.intro_banner_t = 0.0
                            self.sound.play("step", 0.7)
                        elif self.game_state == "STAGE_CLEAR":
                            self.clear_timer = 0.0
                        elif self.game_state in ("STAGE_SELECT", "GAME_OVER", "VICTORY"):
                            self._begin_transition(lambda: setattr(self, "game_state", "START"), "BLADE_WIPE", 0.34)
                        elif self.game_state == "PAUSE":
                            self.game_state = "PLAYING"
                        elif self.game_state == "PLAYING":
                            self.game_state = "PAUSE"
                            self.screen_enter_t = 0.0
                        else:
                            running = False
                    elif self.game_state == "STAGE_INTRO" and event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_ESCAPE):
                        self.intro_banner_t = 0.0
                        self.sound.play("step", 0.7)
                    elif self.game_state == "STAGE_CLEAR" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        self.clear_timer = 0.0
                    elif self.game_state == "START":
                        if event.key == pygame.K_1:
                            self.game_mode = "STORY"
                            self.ai_autoplay = False
                        elif event.key == pygame.K_2:
                            self.game_mode = "SURVIVAL"
                            self.ai_autoplay = False
                        elif event.key == pygame.K_3:
                            self.game_mode = "SURVIVAL"
                            self.ai_autoplay = False
                        elif event.key == pygame.K_3:
                            self.ai_autoplay = False
                            self.start_dojo_mode()
                        elif event.key == pygame.K_4:
                            self._trigger_ui("mode_ai_btn")
                        elif event.key == pygame.K_TAB:
                            self.difficulty = DIFFICULTY_ORDER[(DIFFICULTY_ORDER.index(self.difficulty) + 1) % 3]
                        elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                            self.start_selected_game()
                    elif self.game_state == "STAGE_SELECT":
                        if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                            self._trigger_ui(f"stage_{event.key - pygame.K_0}")
                    elif self.game_state in ("GAME_OVER", "VICTORY") and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                        self._trigger_ui("end_replay")
                    elif self.game_state == "PLAYING":
                        # Bộ phím tắt Demo Thuyết Trình (luôn sẵn sàng khi đang chơi hoặc bật [F1])
                        if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                            st = event.key - pygame.K_0
                            self.game_mode = "STORY"
                            self.start_stage(st)
                            self.toast_txt = f"SHOWCASE: NHẢY TỚI STAGE {st} ({STAGE_CONFIGS[st]['title']})"
                            self.toast_t = 2.0
                        elif event.key == pygame.K_b:
                            self._jump_to_boss_room()
                        elif event.key == pygame.K_r:
                            self.rage = 100.0
                            self.sound.play("hypercharge", 0.95)
                            self.vfx.add_shockwave(self.px, self.py - 22, 56, COL_GOLD)
                            self.vfx.add_float("FULL 100% NỘ! NẮM 2 BÀN TAY GỒNG KI HOẶC NHẤN [E]!", self.px, self.py - 68, COL_GOLD, big=True)
                            self.toast_txt = "FULL 100% NỘ [R] — NẮM 2 BÀN TAY TRƯỚC WEBCAM 1.2s ĐỂ BIẾN HÌNH!"
                            self.toast_t = 2.6
                        elif event.key == pygame.K_h:
                            self.god_mode = not self.god_mode
                            self.toast_txt = f"CHẾ ĐỘ BẤT TỬ (GOD MODE): {'BẬT' if self.god_mode else 'TẮT'}"
                            self.toast_t = 2.0
                        elif event.key in (pygame.K_UP, pygame.K_SPACE):
                            self.activate_skill("JUMP")
                        elif event.key == pygame.K_q:
                            self.activate_skill("WEAPON_SWITCH")
                        elif event.key == pygame.K_g:
                            self.activate_skill("FORCE_PUSH", 1.50)
                        elif event.key == pygame.K_f:
                            boss = next((e for e in self.enemies if e.is_boss), None)
                            if self.showcase_mode and boss is not None:
                                boss.state = "STUNNED"
                                boss.state_timer = 5.0
                                boss.hp = min(boss.hp, max(1, int(boss.max_hp * 0.16)))
                                self.sound.play("deflect", 1.0)
                                self.vfx.add_shockwave(boss.x, boss.center_y(), 74, COL_GOLD)
                                self.vfx.add_float("BOSS VỠ THẾ! NHẤN [C] HOẶC CHỤM NGÓN KẾT LIỄU!", boss.x, boss.y - 110, COL_GOLD, big=True)
                                self.toast_txt = "SHOWCASE [F]: BOSS ĐÃ VỠ THẾ — BẤM [C] TRÌNH DIỄN KẾT LIỄU TFT!"
                                self.toast_t = 2.8
                            else:
                                mods = pygame.key.get_mods()
                                spd = 2.40 if (mods & pygame.KMOD_SHIFT) else 0.0
                                self.activate_skill("NORMAL_SLASH", spd)
                                self.last_manual_t = now
                        elif event.key == pygame.K_a and (now - self.last_manual_t) >= SKILL_COOLDOWN:
                            self.activate_skill("GUARD")
                            self.last_manual_t = now
                        elif event.key == pygame.K_s and (now - self.last_manual_t) >= SKILL_COOLDOWN:
                            self.activate_skill("SHURIKEN")
                            self.last_manual_t = now
                        elif event.key == pygame.K_d and (now - self.last_manual_t) >= SKILL_COOLDOWN:
                            self.activate_skill("SHADOW_DASH", self.facing * 1.5)
                            self.last_manual_t = now
                        elif event.key == pygame.K_x:
                            self.activate_skill("FIREBALL_JUTSU")
                        elif event.key == pygame.K_v:
                            self.activate_skill("LIGHTNING_JUTSU")
                        elif event.key == pygame.K_e:
                            self.activate_skill("AWAKENING")
                        elif event.key == pygame.K_k:
                            if self.sword_array_state in ("SUMMONING", "READY") and self.floating_swords:
                                self.activate_skill("SWORD_LAUNCH")
                            else:
                                self.activate_skill("SWORD_SUMMON")
                        elif event.key == pygame.K_u and (now - self.last_ult_t) >= ULTIMATE_COOLDOWN:
                            self.activate_skill("ULTIMATE_STORM")
                        elif event.key == pygame.K_c:
                            self.activate_skill("EXECUTION_PINCH")
                        elif event.key == pygame.K_F5:
                            self.activate_skill("JUTSU_STAR")
                        elif event.key == pygame.K_F6:
                            self.activate_skill("JUTSU_CIRCLE")
                        elif event.key == pygame.K_F7:
                            self.activate_skill("JUTSU_V_SHAPE")
                        elif event.key == pygame.K_F8:
                            self.activate_skill("JUTSU_CROSS")
                        elif event.key == pygame.K_F9:
                            self.activate_skill("JUTSU_LINE")

            try:
                self.update(dt)
                self.draw()
            except Exception as exc:
                import traceback
                err_txt = traceback.format_exc()
                try:
                    with open(os.path.join(BASE_DIR, "crash_log.txt"), "a", encoding="utf-8") as cf:
                        cf.write(f"\n[{datetime.now().isoformat()}] FRAME ERROR:\n{err_txt}\n")
                except Exception:
                    pass
                print(err_txt)
                self.toast_txt = f"ĐÃ BẮT LỖI KHUNG HÌNH (xem crash_log.txt): {type(exc).__name__}"
                self.toast_t = 3.0

        self.print_fps_stats("Thoát game")
        self.intro_player.stop()
        self.cutscene.clear()
        self.hand_ctrl.stop()
        pygame.quit()


if __name__ == "__main__":
    try:
        game = ShadowOfTheLastClanGame()
        game.run()
    except Exception:
        import traceback
        err_txt = traceback.format_exc()
        try:
            with open(os.path.join(BASE_DIR, "crash_log.txt"), "a", encoding="utf-8") as cf:
                cf.write(f"\n[{datetime.now().isoformat()}] FATAL ERROR:\n{err_txt}\n")
        except Exception:
            pass
        print(err_txt)
        raise
