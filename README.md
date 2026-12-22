# Shadow of the Last Clan

Đồ án môn **Thị giác Máy tính (Computer Vision)** — game hành động đi cảnh 2D phong cách Hi-Bit Pixel Art điều khiển bằng cử chỉ 2 bàn tay qua Webcam theo thời gian thực.

- **Tác giả:** Đinh Trọng Mạnh Quân
- **Ngôn ngữ & Thư viện:** Python 3.11, OpenCV, MediaPipe Tasks (`HandLandmarker`), Pygame, NumPy
- **Repository:** [https://github.com/dinhtrongmanhquan/Thi_Giac_May_Tinh.git](https://github.com/dinhtrongmanhquan/Thi_Giac_May_Tinh.git)

---

## 1. Giới thiệu chung

`Shadow of the Last Clan` được xây dựng nhằm ứng dụng các kỹ thuật xử lý ảnh và nhận diện bàn tay thời gian thực vào một tựa game hành động hoàn chỉnh chạy ở 60 FPS. Thay vì chỉ nhận diện một vài tư thế tĩnh đơn giản, hệ thống kết hợp theo dõi đồng thời 2 bàn tay trên toàn khung hình Webcam, đo vận tốc chuyển động cổ tay, ước lượng khoảng cách trục Z và nhận diện quỹ đạo vẽ hình trên không (Air-Drawing) để tung chiêu.

Toàn bộ luồng đọc Webcam và suy luận MediaPipe chạy ở luồng nền (background thread) tách biệt với vòng lặp game Pygame để tránh hiện tượng tụt khung hình khi xử lý thị giác.

---

## 2. Các kỹ thuật Thị giác Máy tính sử dụng

1. **Nhận diện và bám vết 2 bàn tay song song (`HandLandmarker`):**
   - Sử dụng mô hình `hand_landmarker.task` với `num_hands=2` ở chế độ `VIDEO`.
   - Không chia đôi màn hình Webcam thành hai nửa cố định; hai bàn tay được gán ID (`H1`, `H2`) bằng thuật toán ghép cặp lân cận gần nhất (Nearest-Neighbor tracking) và phân vai tự nhiên theo tay trái / tay phải.
   - Áp dụng bộ lọc trung bình động hàm mũ **EMA** (`smooth = 0.7 * prev + 0.3 * raw`) cho tọa độ cổ tay, đầu ngón trỏ và vector hướng chỉ để giảm rung nhiễu tự nhiên.

2. **Điều hướng theo hướng ngón trỏ & cơ chế Khóa cử chỉ:**
   - Di chuyển bằng vector hướng chỉ của ngón trỏ (trái / phải / lên / xuống) tại bất kỳ vị trí nào trên khung hình.
   - Tích hợp khóa cạnh lên (**Jump Edge-Lock**) giúp mỗi lần chỉ thẳng lên chỉ nhảy đúng 1 lần, tránh nhảy liên tục ngoài ý muốn; kèm khóa chuyển dáng (`0.24s`) sau khi tung chiêu và phím `[L]` để khóa/mở toàn bộ cử chỉ khi cần.

3. **Ước lượng vận tốc cổ tay & chiều sâu trục Z:**
   - **Trọng Trảm theo vận tốc (Velocity-Based Slash):** Tính vận tốc 2D tức thời của điểm cổ tay (`lm[0]`) trong 5 frame gần nhất khi chém 2 ngón. Nếu `speed > 1.8`, kích hoạt đòn Trọng Trảm Hỏa Diễm (180% sát thương và hất tung kẻ địch).
   - **Đẩy lực trục Z (Z-Depth Force Push):** Theo dõi diện tích khung bao (bounding box) của bàn tay mở 5 ngón trong cửa sổ `0.25s`. Khi đẩy tay thẳng về phía camera khiến diện tích tăng trên 35%, nhân vật tung sóng xung kích đẩy văng kẻ địch và xóa đạn xung quanh.

4. **Hệ thống vẽ chưởng trên không (Air-Drawing Jutsu):**
   - Khi giơ duy nhất ngón trỏ tay phải trong lúc chiến đấu, hệ thống ghi lại tối đa 40 điểm quỹ đạo đầu ngón tay và vẽ vệt sáng trực tiếp lên cả khung Webcam lẫn màn hình game.
   - Khi hạ tay hoặc dừng vẽ quá `0.4s`, quỹ đạo được chuẩn hóa theo Bounding Box, lấy mẫu đều 28 điểm (Resampling), đơn giản hóa đường gấp khúc bằng **Ramer-Douglas-Peucker (RDP)**, sau đó phân tích số góc nhọn, số giao điểm tự cắt, tổng góc quay và độ đồng đều bán kính để nhận diện 5 ấn chú:
     - **Ngôi sao (`☆`)** -> *Ngũ Tinh Bộc Phá* (bắn 5 tinh cầu nổ diện rộng)
     - **Vòng tròn (`○`)** -> *Bát Quái Thần Khiên* (bất tử & phản 100% đạn trong 4 giây)
     - **Chữ V (`∨`)** -> *Lôi Thần Giáng Thế* (sét đánh làm choáng 2.5s và lan truyền giữa nhiều mục tiêu)
     - **Dấu X (`X`)** -> *Song Đao Tuyệt Sát* (kiếm khí chữ X xuyên phá giáp)
     - **Đường ngang (`―`)** -> *Thuấn Bộ Phong Trảm* (lướt xuyên bản đồ chém hàng loạt)

---

## 3. Tính năng chính trong game

- **Đồ họa & Giao diện:** Render ở độ phân giải gốc `640x360` rồi phóng to Nearest-Neighbor lên `1280x720` cho chất ảnh Pixel Art sắc nét; giao diện dùng chuyển động mượt (`lerp`, `ease_out_cubic`, `ease_out_back`), chuyển cảnh cắt màn hình, Parallax theo vị trí con trỏ tay, chọn nút Menu không cần chuột (Dwell-click `0.75s` hoặc Pinch).
- **5 màn chơi & Boss cuối:** Rừng Trúc Mưa Đêm, Làng Cổ Sương Mù, Mái Đền Rực Lửa, Cổng Địa Ngục Ma Giới, và Đại Sảnh Ma Vương (Boss 3 tầng máu kèm cắt cảnh kết liễu 3.5 giây).
- **3 vũ khí chiến thuật:** *Katana Huyết Ảnh* (phóng kiếm khí), *Song Đao Nhện Đêm* (tốc độ chém x2, phá giáp Võ Sĩ Oni), *Trọng Kiếm Lôi Thần* (tạo cột sét làm choáng diện rộng).
- **Tương tác môi trường:** Đèn lồng & cờ phướn lắc theo vật lý con lắc (chém đứt dây đèn lồng rơi xuống tạo vùng lửa đốt quái), vũng nước mưa phản chiếu nhân vật & ánh trăng theo thời gian thực, xác văng Ragdoll theo góc chém, Cổng Đền Torii hồi phục 50% HP/Chakra và lưu điểm hồi sinh giữa màn.
- **Âm thanh tổng hợp bằng NumPy/Wave:** Tự động tạo toàn bộ hiệu ứng âm thanh và 2 lớp nhạc nền thích ứng (sáo trúc/mưa đêm chuyển mượt sang trống trận khi vào giao tranh).

---

## 4. Hướng dẫn điều khiển

### Điều khiển bằng Webcam (2 tay song song)

| Thao tác / Cử chỉ | Tác dụng |
|---|---|
| Tay trái chỉ 1 ngón trỏ (Trái / Phải / Lên / Xuống) | Di chuyển, nhảy (có khóa chống nhảy nhầm), hạ thấp người |
| Tay phải giơ 1 ngón trỏ vẽ trên không | Vẽ 5 ấn chú (`☆`, `○`, `∨`, `X`, `―`) theo Cẩm Nang Kết Ấn |
| Giơ 2 ngón (Trỏ + Giữa) | Chém kiếm (vung nhanh kích hoạt Trọng Trảm; chém trên không trúng quái/đạn để Guillotine Boost) |
| Nắm tay (gập từ 3/4 ngón trở lên) | Phòng thủ / Perfect Parry |
| Giơ ngón cái (Thumbs Up) hoặc Trỏ + Út | Phóng phi tiêu Shuriken |
| Giơ riêng ngón út | Chuyển đổi 3 loại vũ khí |
| Xòe 5 ngón vẩy ngang nhanh | Lướt bóng né đòn (Shadow Dash) |
| Xòe 5 ngón đẩy thẳng vào camera | Đẩy lực trục Z (Force Push) |
| Nắm tay rồi mở chậm / Giơ 3 ngón | Hỏa Độn / Lôi Độn |
| Chắp 2 tay thẳng đứng | Hợp thể Kumori (khi đầy 100% Nộ) |
| Đưa 2 nắm tay (hoặc 2 dấu V) lại gần nhau | Tuyệt kỹ Ragebound Obliteration |
| Chụm ngón cái + ngón trỏ (Pinch) | Chọn nút Menu hoặc tung Kết Liễu khi Boss vỡ thế |
| Xòe 5 ngón khi đang chạy Intro | Bỏ qua đoạn mở đầu |

### Phím tắt bàn phím (hỗ trợ chơi & demo thuyết trình)

- **Di chuyển & Chiến đấu:** `Mũi tên` (di chuyển/nhảy), `F` (chém), `Shift + F` (Trọng Trảm), `A` (đỡ), `S` (phi tiêu), `D` (lướt), `Q` (đổi 3 vũ khí), `G` (Force Push), `X` / `V` (Hỏa Độn / Lôi Độn), `E` (Kumori), `U` (Obliteration), `C` (Kết liễu).
- **Test nhanh 5 chiêu Vẽ Chưởng:** `F5` (Ngôi sao), `F6` (Vòng tròn), `F7` (Chữ V), `F8` (Dấu X), `F9` (Đường ngang).
- **Tiện ích & Thuyết trình:**
  - `F1`: Bật/tắt bảng Demo Thuyết Trình (`1`–`5` nhảy màn, `B` nhảy thẳng phòng Boss, `R` đầy 100% Nộ, `F` làm vỡ thế Boss, `H` bật/tắt bất tử God Mode).
  - `L`: Khóa / Mở nhanh nhận diện cử chỉ Webcam.
  - `T`: Bật / Tắt bảng thông số CV Telemetry (FPS camera, thời gian suy luận MediaPipe, vận tốc tay, hệ số trục Z).
  - `F2`: Kết nối lại Webcam | `M`: Tắt/mở âm thanh | `F12`: Chụp ảnh màn hình | `P` / `ESC`: Tạm dừng.

---

## 5. Cấu trúc thư mục

```text
Thi_GIAC_MAY_TINH/
├── shadow_of_the_last_clan.py   # Mã nguồn chính của game & hệ thống CV
├── hand_tracking.py             # Script kiểm thử nhận diện tay cơ bản
├── hand_landmarker.task         # Model MediaPipe HandLandmarker
├── high_scores.json             # Lưu bảng điểm cao cục bộ
├── requirements.txt             # Danh sách thư viện Python cần cài
├── assets/
│   ├── sounds/                  # Nhạc nền & hiệu ứng âm thanh (.wav)
│   ├── videos/                  # Thư mục đặt video intro.mp4 / finisher_boss.mp4 (tùy chọn)
│   └── *.jpg                    # Ảnh nền & tài nguyên đồ họa
└── README.md
```

---

## 6. Cài đặt và chạy chương trình

Yêu cầu **Python 3.10 hoặc 3.11** (khuyến nghị trên Windows có Webcam tích hợp hoặc Webcam USB).

1. Clone repository về máy:
   ```bash
   git clone (https://github.com/dinhtrongmanhquan/Thi_Giac_May_Tinh.git)
   cd THI_GIAC_MAY_TINH
   ```

2. Cài đặt các thư viện cần thiết:
   ```bash
   pip install -r requirements.txt
   ```
   *(Lưu ý: trên Windows cần dùng bản `opencv-python` đầy đủ thay vì `opencv-python-headless` để hỗ trợ backend DirectShow mở Webcam.)*

3. Chạy game:
   ```bash
   python shadow_of_the_last_clan.py
   ```

---

## 7. Tác giả

- **Đinh Trọng Mạnh Quân **
- GitHub:[dinhtrongmanhquan](https://github.com/dinhtrongmanhquan/Thi_Giac_May_Tinh.git)
