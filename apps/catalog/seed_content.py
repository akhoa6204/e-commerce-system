"""Nội dung mẫu bổ sung: mô tả, mô tả SEO, thông số đầy đủ cho từng sản phẩm, mô tả danh mục và hãng.

Tách riêng khỏi seed_data.py để dễ sửa câu chữ. Thông số chỉ ghi theo tên trường (không cần nhóm):
nhóm được lấy từ mẫu thông số của danh mục. Trường thuộc phiên bản (RAM, bộ nhớ trong...) đã có ở
từng phiên bản nên không ghi lại ở đây.
"""

CATEGORY_DESC = {
    "dien-thoai": "iPhone, Samsung Galaxy, Xiaomi chính hãng, trả góp 0%, thu cũ đổi mới trợ giá đến 2 triệu.",
    "laptop": "MacBook, laptop văn phòng, gaming và đồ họa chính hãng, cấu hình rõ ràng, bảo hành tận nơi.",
    "pc-man-hinh": "Màn hình văn phòng, đồ họa và gaming từ LG, Dell: tấm nền IPS, tần số quét cao.",
    "may-tinh-bang": "iPad và Galaxy Tab cho học tập, giải trí, vẽ và ghi chú, kèm ưu đãi phụ kiện.",
    "am-thanh": "Tai nghe chống ồn, tai nghe không dây và loa di động từ Apple, Sony, JBL.",
    "phu-kien": "Chuột, sạc nhanh GaN, đồng hồ thông minh và phụ kiện chính hãng cho mọi thiết bị.",
    "may-cu": "Máy cũ đã kiểm tra 30 bước, ngoại hình đẹp, pin rõ ràng, bảo hành 6 tháng.",
}

BRAND_DESC = {
    "Apple": "iPhone, iPad, MacBook, AirPods và Apple Watch chính hãng VN/A.",
    "Samsung": "Điện thoại Galaxy, máy tính bảng Galaxy Tab và màn hình Samsung chính hãng.",
    "Xiaomi": "Điện thoại Xiaomi, Redmi cấu hình mạnh, giá tốt.",
    "OPPO": "Điện thoại OPPO thiết kế mỏng đẹp, sạc nhanh SUPERVOOC.",
    "ASUS": "Laptop Zenbook, Vivobook, ROG từ thương hiệu Đài Loan.",
    "Lenovo": "Laptop ThinkPad, IdeaPad, Legion bền bỉ cho văn phòng và gaming.",
    "Dell": "Laptop Inspiron, XPS và màn hình UltraSharp chuẩn màu.",
    "HP": "Laptop HP Pavilion, Envy, Victus cho học tập và làm việc.",
    "MSI": "Laptop gaming và linh kiện hiệu năng cao.",
    "LG": "Màn hình LG UltraGear, UltraFine tấm nền IPS chất lượng cao.",
    "Sony": "Tai nghe chống ồn WH, WF và loa không dây Sony.",
    "JBL": "Loa di động, tai nghe JBL âm bass mạnh, chống nước.",
    "Logitech": "Chuột, bàn phím, webcam Logitech cho làm việc và chơi game.",
    "Anker": "Sạc nhanh GaN, pin dự phòng và cáp sạc Anker bền bỉ.",
}

P = {}

# ---------- Điện thoại ----------

P["IP16PM"] = dict(
    meta="iPhone 16 Pro Max chính hãng VN/A: màn hình 6.9 inch, chip A18 Pro, camera 48MP, khung titan. Trả góp 0%, thu cũ trợ giá đến 2 triệu.",
)

P["IP16"] = dict(
    meta="iPhone 16 chính hãng: chip A18, camera 48MP Fusion, nút Camera Control, Dynamic Island. Trả góp 0%, giao nhanh 2 giờ.",
    description=(
        "<h2>Nút Camera Control, chụp nhanh trong một chạm</h2>"
        "<p>iPhone 16 có thêm nút Camera Control ở cạnh phải: nhấn để mở camera, vuốt nhẹ để thu phóng hay đổi chế độ, giúp bắt khoảnh khắc nhanh hơn.</p>"
        "<p>Camera Fusion 48MP chụp ảnh 24MP mặc định, zoom quang học 2x chất lượng cao. Chip A18 tiết kiệm điện, pin dùng thoải mái cả ngày.</p>"
        "<h3>Thiết kế nhôm, mặt lưng kính pha màu</h3>"
        "<p>Khung nhôm, mặt kính Ceramic Shield thế hệ mới, kháng nước IP68 và Dynamic Island hiển thị thông báo, bản đồ, nhạc ngay đầu màn hình.</p>"
    ),
    specs={"Công nghệ": "Super Retina XDR OLED", "Độ phân giải": "2556 x 1179", "CPU": "6 nhân", "GPU": "Apple 5 nhân",
           "Quay phim": "4K Dolby Vision 60 fps", "Chống rung": "OIS dịch cảm biến", "Dung lượng pin": "3561 mAh",
           "Sạc tối đa": "20W, MagSafe 25W", "Cổng sạc": "USB‑C", "Wi‑Fi": "Wi‑Fi 7", "SIM": "1 Nano SIM + eSIM",
           "Chất liệu": "Khung nhôm, mặt kính", "Kháng nước": "IP68", "Bảo mật": "Face ID", "Trọng lượng": "170 g"},
)

P["IP16E"] = dict(
    meta="iPhone 16e chính hãng: chip A18, camera 48MP, pin bền nhất dòng 6.1 inch, hỗ trợ Apple Intelligence. Giá tốt, trả góp 0%.",
    description=(
        "<h2>iPhone mới với mức giá dễ chịu</h2>"
        "<p>iPhone 16e dùng chung chip A18 với iPhone 16, đủ sức chạy Apple Intelligence, chơi game và chỉnh ảnh mượt mà.</p>"
        "<p>Camera Fusion 48MP cho ảnh chi tiết, zoom 2x chất lượng quang học. Modem C1 do Apple thiết kế giúp pin bền hơn, dùng thoải mái đến tối.</p>"
        "<h3>Nút Tác vụ tùy chỉnh</h3>"
        "<p>Nút Tác vụ thay cho cần gạt im lặng, có thể gán mở đèn pin, ghi âm, dịch thuật hay phím tắt bất kỳ.</p>"
    ),
    specs={"Công nghệ": "Super Retina XDR OLED", "Độ phân giải": "2532 x 1170", "Tần số quét": "60Hz", "CPU": "6 nhân",
           "GPU": "Apple 4 nhân", "Hệ điều hành": "iOS 18", "Camera sau": "48MP Fusion", "Camera trước": "12MP",
           "Quay phim": "4K 60 fps", "Chống rung": "OIS", "Dung lượng pin": "4005 mAh", "Sạc tối đa": "20W",
           "Cổng sạc": "USB‑C", "Mạng": "5G", "Wi‑Fi": "Wi‑Fi 6", "SIM": "1 Nano SIM + eSIM", "NFC": "Có",
           "Chất liệu": "Khung nhôm, mặt kính", "Kháng nước": "IP68", "Bảo mật": "Face ID", "Trọng lượng": "167 g"},
)

P["IP15"] = dict(
    meta="iPhone 15 chính hãng: Dynamic Island, camera 48MP, cổng USB‑C, mặt lưng kính pha màu. Đang giảm giá, trả góp 0%.",
    description=(
        "<h2>Dynamic Island và camera 48MP</h2>"
        "<p>iPhone 15 mang Dynamic Island lên dòng tiêu chuẩn, hiển thị cuộc gọi, hẹn giờ, chỉ đường ngay đầu màn hình mà không che nội dung.</p>"
        "<p>Camera chính 48MP chụp ảnh 24MP sắc nét, chế độ chân dung tự nhận diện người và thú cưng. Cổng USB‑C sạc chung với iPad, MacBook.</p>"
    ),
    specs={"Công nghệ": "Super Retina XDR OLED", "Độ phân giải": "2556 x 1179", "Tần số quét": "60Hz", "CPU": "6 nhân",
           "GPU": "Apple 5 nhân", "Hệ điều hành": "iOS 17", "Camera sau": "48MP + 12MP", "Camera trước": "12MP",
           "Quay phim": "4K Dolby Vision 60 fps", "Chống rung": "OIS dịch cảm biến", "Dung lượng pin": "3349 mAh",
           "Sạc tối đa": "20W, MagSafe 15W", "Cổng sạc": "USB‑C", "Mạng": "5G", "Wi‑Fi": "Wi‑Fi 6", "SIM": "1 Nano SIM + eSIM",
           "NFC": "Có", "Chất liệu": "Khung nhôm, mặt kính pha màu", "Kháng nước": "IP68", "Bảo mật": "Face ID", "Trọng lượng": "171 g"},
)

P["IP15P"] = dict(
    meta="iPhone 15 Plus chính hãng: màn hình 6.7 inch, pin bền cả ngày, camera 48MP, cổng USB‑C. Trả góp 0%, giao nhanh 2 giờ.",
    description=(
        "<h2>Màn hình lớn, pin bền nhất dòng iPhone 15</h2>"
        "<p>Màn hình Super Retina XDR 6.7 inch rộng rãi để xem phim, đọc tài liệu. Viên pin lớn cho thời gian xem video đến 26 giờ.</p>"
        "<p>Camera 48MP, Dynamic Island, chip A16 Bionic và cổng USB‑C: đủ mạnh cho mọi nhu cầu hằng ngày trong nhiều năm.</p>"
    ),
    specs={"Công nghệ": "Super Retina XDR OLED", "Độ phân giải": "2796 x 1290", "Tần số quét": "60Hz", "CPU": "6 nhân",
           "GPU": "Apple 5 nhân", "Hệ điều hành": "iOS 17", "Camera sau": "48MP + 12MP", "Camera trước": "12MP",
           "Quay phim": "4K Dolby Vision 60 fps", "Chống rung": "OIS dịch cảm biến", "Dung lượng pin": "4383 mAh",
           "Sạc tối đa": "20W, MagSafe 15W", "Cổng sạc": "USB‑C", "Mạng": "5G", "Wi‑Fi": "Wi‑Fi 6", "SIM": "1 Nano SIM + eSIM",
           "NFC": "Có", "Chất liệu": "Khung nhôm, mặt kính pha màu", "Kháng nước": "IP68", "Bảo mật": "Face ID", "Trọng lượng": "201 g"},
)

P["IP13"] = dict(
    meta="iPhone 13 chính hãng giá tốt: chip A15 Bionic, camera kép 12MP chế độ Điện ảnh, pin bền. Trả góp 0%, bảo hành 12 tháng.",
    description=(
        "<h2>iPhone giá tốt, vẫn mượt sau nhiều năm</h2>"
        "<p>Chip A15 Bionic vẫn xử lý tốt mạng xã hội, game và chụp ảnh, được cập nhật iOS mới nhất.</p>"
        "<p>Camera kép 12MP có chế độ Điện ảnh tự chuyển tiêu điểm khi quay. Màn hình OLED 6.1 inch sáng, màu đẹp; mặt kính Ceramic Shield bền chắc.</p>"
    ),
    specs={"Công nghệ": "Super Retina XDR OLED", "Độ phân giải": "2532 x 1170", "Tần số quét": "60Hz", "CPU": "6 nhân",
           "GPU": "Apple 4 nhân", "Hệ điều hành": "iOS 15 (nâng cấp được)", "Camera sau": "12MP + 12MP", "Camera trước": "12MP",
           "Quay phim": "4K Dolby Vision 60 fps", "Chống rung": "OIS dịch cảm biến", "Dung lượng pin": "3240 mAh",
           "Sạc tối đa": "20W, MagSafe 15W", "Cổng sạc": "Lightning", "Mạng": "5G", "Wi‑Fi": "Wi‑Fi 6", "SIM": "1 Nano SIM + eSIM",
           "NFC": "Có", "Chất liệu": "Khung nhôm, mặt kính", "Kháng nước": "IP68", "Bảo mật": "Face ID", "Trọng lượng": "174 g"},
)

P["SSZF6"] = dict(
    meta="Samsung Galaxy Z Fold6 chính hãng: màn hình gập 7.6 inch, Snapdragon 8 Gen 3, Galaxy AI. Tặng S Pen Fold Edition, trả góp 0%.",
    description=(
        "<h2>Mở ra là máy tính bảng, gập lại là điện thoại</h2>"
        "<p>Màn hình chính 7.6 inch chia đôi chạy hai ứng dụng cùng lúc, kéo thả nội dung qua lại. Màn hình ngoài 6.3 inch đủ rộng để nhắn tin, xem bản đồ một tay.</p>"
        "<p>Galaxy AI dịch trực tiếp cuộc gọi, tóm tắt ghi chú và khoanh tròn để tìm kiếm. Snapdragon 8 Gen 3 for Galaxy xử lý mượt mọi tác vụ.</p>"
        "<h3>Nhẹ hơn, bền hơn</h3>"
        "<p>Chỉ 239 g, khung Armor Aluminum, kháng nước IP48 và bản lề gập phẳng không khe hở.</p>"
    ),
    specs={"Độ phân giải": "2160 x 1856 (chính), 2376 x 968 (phụ)", "CPU": "8 nhân", "GPU": "Adreno 750",
           "Camera sau": "50MP + 12MP + 10MP tele 3x", "Camera trước": "10MP (ngoài), 4MP ẩn dưới màn hình",
           "Quay phim": "8K 30 fps", "Chống rung": "OIS", "Cổng sạc": "USB‑C", "Mạng": "5G", "Wi‑Fi": "Wi‑Fi 7",
           "SIM": "2 Nano SIM + eSIM", "NFC": "Có", "Chất liệu": "Khung Armor Aluminum, kính Gorilla Glass Victus 2",
           "Kháng nước": "IP48", "Bảo mật": "Vân tay cạnh viền, nhận diện khuôn mặt", "Trọng lượng": "239 g"},
)

P["SSS25"] = dict(
    meta="Samsung Galaxy S25 chính hãng: Snapdragon 8 Elite for Galaxy, 12GB RAM, Galaxy AI, nhỏ gọn 162 g. Trả góp 0%, thu cũ trợ giá.",
    description=(
        "<h2>Flagship nhỏ gọn, mạnh nhất nhà Galaxy</h2>"
        "<p>Snapdragon 8 Elite for Galaxy cùng 12GB RAM cho hiệu năng hàng đầu, chơi game nặng vẫn mát nhờ buồng hơi lớn hơn.</p>"
        "<p>Galaxy AI tóm tắt thông báo, viết lại tin nhắn, xóa vật thể khỏi ảnh. Camera 50MP xử lý ảnh đêm bằng ProVisual Engine.</p>"
        "<h3>7 năm cập nhật</h3>"
        "<p>Samsung cam kết 7 năm cập nhật Android và bảo mật, dùng lâu vẫn an toàn.</p>"
    ),
    specs={"Công nghệ": "Dynamic AMOLED 2X", "Độ phân giải": "2340 x 1080", "Tần số quét": "1 – 120Hz", "CPU": "8 nhân",
           "GPU": "Adreno 830", "Hệ điều hành": "Android 15, One UI 7", "Camera sau": "50MP + 12MP + 10MP tele 3x",
           "Camera trước": "12MP", "Quay phim": "8K 30 fps", "Chống rung": "OIS", "Dung lượng pin": "4000 mAh",
           "Sạc tối đa": "25W, sạc không dây 15W", "Cổng sạc": "USB‑C", "Mạng": "5G", "Wi‑Fi": "Wi‑Fi 7",
           "SIM": "2 Nano SIM + eSIM", "NFC": "Có", "Chất liệu": "Khung nhôm, kính Gorilla Glass Victus 2",
           "Kháng nước": "IP68", "Bảo mật": "Vân tay siêu âm dưới màn hình", "Trọng lượng": "162 g"},
)

P["SSA15"] = dict(
    meta="Samsung Galaxy A15 chính hãng giá rẻ: màn hình Super AMOLED 6.5 inch 90Hz, pin 5000 mAh, 8GB RAM. Trả góp 0%.",
    description=(
        "<h2>Màn hình Super AMOLED trong tầm giá phổ thông</h2>"
        "<p>Galaxy A15 có màn hình Super AMOLED 6.5 inch 90Hz, màu sắc rực rỡ, cuộn trang mượt. Pin 5000 mAh dùng thoải mái hai ngày với nhu cầu cơ bản.</p>"
        "<p>Camera 50MP chụp ngoài trời rõ nét, thêm camera góc rộng 5MP và macro 2MP. Samsung hỗ trợ 4 lần nâng cấp Android.</p>"
    ),
    specs={"Công nghệ": "Super AMOLED", "Độ phân giải": "2340 x 1080", "Tần số quét": "90Hz", "CPU": "8 nhân",
           "GPU": "Mali-G57 MC2", "Hệ điều hành": "Android 14, One UI 6", "Camera sau": "50MP + 5MP + 2MP",
           "Camera trước": "13MP", "Quay phim": "Full HD 30 fps", "Chống rung": "Điện tử (EIS)", "Sạc tối đa": "25W",
           "Cổng sạc": "USB‑C", "Mạng": "4G", "Wi‑Fi": "Wi‑Fi 5", "SIM": "2 Nano SIM", "NFC": "Có",
           "Chất liệu": "Khung và mặt lưng nhựa", "Kháng nước": "Không", "Bảo mật": "Vân tay cạnh viền", "Trọng lượng": "200 g"},
)

P["XRN14"] = dict(
    meta="Xiaomi Redmi Note 14 chính hãng: màn hình AMOLED 6.67 inch 120Hz, camera 108MP, pin 5500 mAh, 8GB RAM. Giá tốt, trả góp 0%.",
    description=(
        "<h2>Camera 108MP, màn hình AMOLED 120Hz</h2>"
        "<p>Redmi Note 14 có màn hình AMOLED 6.67 inch 120Hz, độ sáng cao dễ nhìn ngoài trời. Camera 108MP cho ảnh nhiều chi tiết, cắt cúp thoải mái.</p>"
        "<p>Pin 5500 mAh cùng sạc nhanh 33W, chip MediaTek Helio G99-Ultra mát và tiết kiệm điện, kháng bụi nước IP54.</p>"
    ),
    specs={"Công nghệ": "AMOLED", "Độ phân giải": "2400 x 1080", "Tần số quét": "120Hz", "Chip": "MediaTek Helio G99-Ultra",
           "CPU": "8 nhân", "GPU": "Mali-G57 MC2", "Hệ điều hành": "Android 14, HyperOS", "Camera sau": "108MP + 2MP + 2MP",
           "Camera trước": "20MP", "Quay phim": "Full HD 30 fps", "Chống rung": "Điện tử (EIS)", "Sạc tối đa": "33W",
           "Cổng sạc": "USB‑C", "Mạng": "4G", "Wi‑Fi": "Wi‑Fi 5", "SIM": "2 Nano SIM", "NFC": "Có",
           "Chất liệu": "Khung nhựa, mặt lưng kính", "Kháng nước": "IP54", "Bảo mật": "Vân tay dưới màn hình", "Trọng lượng": "196 g"},
)

# ---------- Laptop ----------

P["MBA13M3"] = dict(
    meta="MacBook Air 13 M3 chính hãng: chip M3, màn hình Liquid Retina 13.6 inch, pin 18 giờ, nặng 1.24 kg. Trả góp 0%, ưu đãi sinh viên.",
    description=(
        "<h2>Mỏng nhẹ, không quạt, pin 18 giờ</h2>"
        "<p>MacBook Air M3 chỉ nặng 1.24 kg, thiết kế không quạt nên luôn im lặng. Pin dùng đến 18 giờ xem video, mang đi học, đi làm cả ngày không cần sạc.</p>"
        "<p>Chip M3 với GPU 8 nhân hỗ trợ dò tia tốc độ cao bằng phần cứng, chỉnh ảnh, dựng video và chạy Apple Intelligence mượt mà.</p>"
        "<h3>Xuất được hai màn hình ngoài</h3>"
        "<p>Khi gập máy, MacBook Air M3 xuất hình ra hai màn hình rời. Có sạc MagSafe, 2 cổng Thunderbolt và Wi‑Fi 6E.</p>"
    ),
    specs={"Xung nhịp": "4.05 GHz", "Tần số quét": "60Hz", "VRAM": "Dùng chung bộ nhớ hợp nhất",
           "Dung lượng pin": "52.6Wh", "Loại RAM": "LPDDR5 hợp nhất", "Khả năng nâng cấp": "Không (RAM, SSD hàn liền)",
           "Độ sáng": "500 nits"},
)

P["ASZB14"] = dict(
    meta="ASUS Zenbook 14 OLED chính hãng: Core Ultra 5 125H, 16GB, 512GB SSD, màn OLED 3K 120Hz, nặng 1.2 kg. Trả góp 0%.",
    description=(
        "<h2>Màn hình OLED 3K trong thân máy 1.2 kg</h2>"
        "<p>Zenbook 14 OLED có màn hình 14 inch 3K 120Hz, phủ 100% DCI-P3, chuẩn màu cho chỉnh ảnh và xem phim HDR.</p>"
        "<p>Intel Core Ultra 5 với NPU tích hợp xử lý tác vụ AI như làm mờ phông video call ngay trên máy. Pin 75Wh làm việc trọn ngày.</p>"
        "<h3>Mỏng nhẹ, nhiều cổng</h3>"
        "<p>Vỏ nhôm dày 14.9 mm, vẫn có đủ 2 Thunderbolt 4, USB-A và HDMI 2.1.</p>"
    ),
    specs={"Số nhân": "14 nhân, 18 luồng", "Xung nhịp": "Tối đa 4.5 GHz", "Neural Engine": "Intel AI Boost NPU",
           "Loại RAM": "LPDDR5X 7467 MHz", "Khả năng nâng cấp": "RAM hàn, 1 khe SSD M.2", "Kích thước": '14"',
           "Độ phân giải": "2880 x 1800 (3K)", "Tần số quét": "120Hz", "Tấm nền": "OLED", "Độ sáng": "400 nits (600 nits HDR)",
           "Card đồ họa": "Intel Arc Graphics", "VRAM": "Dùng chung RAM",
           "Cổng": "2 Thunderbolt 4, 1 USB-A 3.2, HDMI 2.1", "Sạc": "USB‑C 65W", "Âm thanh": "Harman Kardon, Dolby Atmos",
           "Không dây": "Wi‑Fi 6E, Bluetooth 5.3", "Dung lượng pin": "75Wh", "Thời lượng": "Khoảng 12 giờ",
           "Chất liệu": "Vỏ nhôm", "Trọng lượng": "1.2 kg", "Độ dày": "14.9 mm", "Hệ điều hành": "Windows 11 Home"},
)

P["ASVB15"] = dict(
    meta="ASUS Vivobook 15 chính hãng: Core i5-1335U, 16GB RAM, 512GB SSD, màn hình 15.6 inch Full HD. Laptop học tập, văn phòng giá tốt.",
    description=(
        "<h2>Laptop học tập, văn phòng bền bỉ</h2>"
        "<p>Vivobook 15 dùng Intel Core i5 thế hệ 13 cùng 16GB RAM, mở nhiều tab trình duyệt, Word, Excel cùng lúc vẫn mượt.</p>"
        "<p>Màn hình 15.6 inch Full HD chống chói, bàn phím có phím số riêng, bản lề mở 180 độ tiện chia sẻ màn hình khi học nhóm.</p>"
    ),
    specs={"Neural Engine": "Không có NPU riêng", "Số nhân": "10 nhân, 12 luồng", "Xung nhịp": "Tối đa 4.6 GHz", "Loại RAM": "DDR4 3200 MHz",
           "Khả năng nâng cấp": "Thêm 1 khe RAM, 1 khe SSD", "Độ phân giải": "1920 x 1080", "Tần số quét": "60Hz",
           "Tấm nền": "IPS chống chói", "Độ sáng": "250 nits", "VRAM": "Dùng chung RAM",
           "Cổng": "1 USB‑C 3.2, 2 USB-A, HDMI 1.4, jack 3.5mm", "Sạc": "Adapter 45W", "Âm thanh": "SonicMaster",
           "Không dây": "Wi‑Fi 6E, Bluetooth 5.3", "Dung lượng pin": "42Wh", "Thời lượng": "Khoảng 6 giờ",
           "Chất liệu": "Vỏ nhựa", "Trọng lượng": "1.7 kg", "Độ dày": "17.9 mm", "Hệ điều hành": "Windows 11 Home"},
)

P["LNLG516"] = dict(
    meta="Lenovo Legion 5 16 chính hãng: Core i7-13650HX, RTX 4060 8GB, màn 16 inch 165Hz, tản nhiệt Legion Coldfront. Trả góp 0%.",
    description=(
        "<h2>Gaming 16 inch, RTX 4060 chạy hết công suất</h2>"
        "<p>Legion 5 kết hợp Core i7-13650HX 14 nhân với RTX 4060 8GB công suất cao, chơi mượt các game AAA ở độ phân giải 2.5K.</p>"
        "<p>Màn hình 16 inch WQXGA 165Hz, phủ 100% sRGB, vừa chơi game vừa làm đồ họa. Tản nhiệt Legion Coldfront 5.0 giữ máy mát và êm khi tải nặng.</p>"
        "<h3>Bàn phím TrueStrike</h3>"
        "<p>Hành trình phím 1.5 mm, đèn nền RGB 4 vùng, có phím số đầy đủ.</p>"
    ),
    specs={"Neural Engine": "Không có NPU riêng", "Số nhân": "14 nhân, 20 luồng", "Xung nhịp": "Tối đa 4.9 GHz", "Loại RAM": "DDR5 4800 MHz",
           "Khả năng nâng cấp": "2 khe RAM (tối đa 32GB), 2 khe SSD", "Kích thước": '16"', "Độ phân giải": "2560 x 1600 (WQXGA)",
           "Tần số quét": "165Hz", "Tấm nền": "IPS", "Độ sáng": "350 nits", "Card đồ họa": "NVIDIA GeForce RTX 4060",
           "VRAM": "8GB GDDR6", "Cổng": "1 USB‑C 3.2, 3 USB-A, HDMI 2.1, LAN RJ45", "Sạc": "Adapter 230W",
           "Âm thanh": "Nahimic Audio", "Không dây": "Wi‑Fi 6, Bluetooth 5.1", "Dung lượng pin": "80Wh",
           "Thời lượng": "Khoảng 5 giờ (văn phòng)", "Chất liệu": "Mặt A nhôm", "Trọng lượng": "2.4 kg", "Độ dày": "25.2 mm",
           "Hệ điều hành": "Windows 11 Home"},
)

# Bản seed cũ (trước khi đổi sang Legion 5): vẫn điền cho DB đã seed từ trước.
P["LNLOQ15"] = dict(
    meta="Lenovo LOQ 15 chính hãng: Core i5-12450HX, RTX 4050 6GB, 16GB RAM, SSD 512GB, màn 15.6 inch 144Hz. Laptop gaming giá tốt.",
    description=(
        "<h2>Laptop gaming RTX 4050 giá dễ tiếp cận</h2>"
        "<p>LOQ 15 dùng Core i5-12450HX 8 nhân và RTX 4050 6GB hỗ trợ DLSS 3, chơi mượt Valorant, LMHT, GTA V ở Full HD thiết lập cao.</p>"
        "<p>Màn hình 15.6 inch 144Hz, tản nhiệt Lenovo Hyperchamber, bàn phím có phím số và đèn nền trắng.</p>"
    ),
    specs={"Số nhân": "8 nhân, 12 luồng", "Xung nhịp": "Tối đa 4.4 GHz", "Neural Engine": "Không có NPU riêng",
           "Loại RAM": "DDR5 4800 MHz", "Khả năng nâng cấp": "2 khe RAM (tối đa 32GB), 2 khe SSD",
           "Độ phân giải": "1920 x 1080", "Tấm nền": "IPS", "Độ sáng": "300 nits",
           "Cổng": "1 USB‑C 3.2, 3 USB-A, HDMI 2.1, LAN RJ45", "Sạc": "Adapter 170W", "Âm thanh": "Nahimic Audio",
           "Không dây": "Wi‑Fi 6, Bluetooth 5.2", "Dung lượng pin": "60Wh", "Thời lượng": "Khoảng 5 giờ (văn phòng)",
           "Chất liệu": "Vỏ nhựa", "Trọng lượng": "2.4 kg", "Độ dày": "23.9 mm", "Hệ điều hành": "Windows 11 Home"},
)

P["DLI14"] = dict(
    meta="Dell Inspiron 14 chính hãng: Core i7-1355U, 16GB RAM, SSD 1TB, màn 14 inch 16:10. Laptop văn phòng bền bỉ, bảo hành tận nơi.",
    description=(
        "<h2>Laptop văn phòng 14 inch, SSD 1TB rộng rãi</h2>"
        "<p>Inspiron 14 với Core i7 thế hệ 13, 16GB RAM và SSD 1TB, chứa thoải mái tài liệu, ảnh, dự án mà không lo hết chỗ.</p>"
        "<p>Màn hình 14 inch tỉ lệ 16:10 cao hơn, xem được nhiều dòng bảng tính hơn. Webcam Full HD có màn che, bảo hành Dell tận nơi.</p>"
    ),
    specs={"Neural Engine": "Không có NPU riêng", "Số nhân": "10 nhân, 12 luồng", "Xung nhịp": "Tối đa 5.0 GHz", "Loại RAM": "DDR5 4800 MHz",
           "Khả năng nâng cấp": "2 khe RAM", "Độ phân giải": "1920 x 1200 (16:10)", "Tần số quét": "60Hz",
           "Tấm nền": "IPS", "Độ sáng": "250 nits", "Card đồ họa": "Intel Iris Xe", "VRAM": "Dùng chung RAM",
           "Cổng": "1 USB‑C 3.2, 2 USB-A, HDMI 1.4, khe thẻ SD", "Sạc": "USB‑C 65W", "Âm thanh": "Loa kép Waves MaxxAudio",
           "Không dây": "Wi‑Fi 6, Bluetooth 5.2", "Dung lượng pin": "54Wh", "Thời lượng": "Khoảng 8 giờ",
           "Chất liệu": "Vỏ nhựa, mặt A nhôm", "Trọng lượng": "1.54 kg", "Độ dày": "18.9 mm", "Hệ điều hành": "Windows 11 Home"},
)

P["MSIKT15"] = dict(
    meta="MSI Katana 15 chính hãng: Core i7-13620H, RTX 4060 8GB, 16GB DDR5, SSD 1TB, màn 15.6 inch 144Hz. Laptop gaming trả góp 0%.",
    description=(
        "<h2>Laptop gaming RTX 40 dễ tiếp cận</h2>"
        "<p>Katana 15 trang bị Core i7-13620H và RTX 4060 hỗ trợ DLSS 3, chơi mượt eSports và game AAA ở Full HD thiết lập cao.</p>"
        "<p>Màn hình 15.6 inch 144Hz, bàn phím đèn nền RGB 4 vùng, tản nhiệt Cooler Boost 5 với 2 quạt 6 ống đồng.</p>"
    ),
    specs={"Neural Engine": "Không có NPU riêng", "Số nhân": "10 nhân, 16 luồng", "Xung nhịp": "Tối đa 4.9 GHz", "Loại RAM": "DDR5 5200 MHz",
           "Khả năng nâng cấp": "2 khe RAM (tối đa 64GB), 2 khe SSD", "Kích thước": '15.6"', "Độ phân giải": "1920 x 1080",
           "Tần số quét": "144Hz", "Tấm nền": "IPS", "Độ sáng": "250 nits", "Card đồ họa": "NVIDIA GeForce RTX 4060",
           "VRAM": "8GB GDDR6", "Cổng": "1 USB‑C 3.2, 3 USB-A, HDMI 2.1, LAN RJ45", "Sạc": "Adapter 240W",
           "Âm thanh": "Nahimic 3", "Không dây": "Wi‑Fi 6, Bluetooth 5.3", "Dung lượng pin": "53.5Wh",
           "Thời lượng": "Khoảng 4 giờ (văn phòng)", "Chất liệu": "Vỏ nhựa", "Trọng lượng": "2.25 kg", "Độ dày": "24.9 mm",
           "Hệ điều hành": "Windows 11 Home"},
)

# ---------- PC, Màn hình ----------

P["LG27QN"] = dict(
    meta='Màn hình LG 27 inch 2K IPS 165Hz 1ms, HDR10, phủ 99% sRGB. Màn hình gaming và đồ họa chính hãng, bảo hành 24 tháng.',
    description=(
        "<h2>2K 165Hz cho game và công việc</h2>"
        "<p>Tấm nền IPS 27 inch độ phân giải 2560 x 1440, phủ 99% sRGB, màu sắc chuẩn từ mọi góc nhìn. Tần số quét 165Hz và phản hồi 1ms cho chuyển động mượt, không nhòe.</p>"
        "<p>Hỗ trợ HDR10 và AMD FreeSync Premium, tương thích NVIDIA G-SYNC. Chân đế chỉnh độ cao, nghiêng, xoay dọc.</p>"
    ),
    specs={"Cổng": "2 HDMI 2.0, 1 DisplayPort 1.4, jack 3.5mm", "Phụ kiện": "Cáp DisplayPort, adapter nguồn"},
)

P["DLU24"] = dict(
    meta="Màn hình Dell UltraSharp 24 inch U2424H: IPS Full HD 120Hz, chuẩn màu 100% sRGB, cổng USB‑C hub. Bảo hành 36 tháng.",
    description=(
        "<h2>Màn hình văn phòng chuẩn màu, dễ chịu cho mắt</h2>"
        "<p>U2424H dùng tấm nền IPS Black tương phản cao, phủ 100% sRGB, hiệu chỉnh màu sẵn từ nhà máy. Tần số quét 120Hz giúp cuộn trang, kéo cửa sổ mượt hơn.</p>"
        "<p>ComfortView Plus giảm ánh sáng xanh mà không làm sai màu. Cổng USB hub tiện cắm chuột, bàn phím, ổ cứng.</p>"
    ),
    specs={"Thời gian phản hồi": "5ms (nhanh 8ms thường)", "Cổng": "1 HDMI 1.4, 1 DisplayPort 1.4, 1 DP out, USB‑C dữ liệu, 4 USB-A",
           "Phụ kiện": "Cáp DisplayPort, cáp USB‑C, cáp nguồn"},
)

# ---------- Máy tính bảng ----------

P["IPADAM2"] = dict(
    meta="iPad Air M2 11 inch chính hãng: chip M2, màn Liquid Retina, hỗ trợ Apple Pencil Pro, camera trước cạnh ngang. Trả góp 0%.",
    description=(
        "<h2>Chip M2 trong thân máy mỏng nhẹ</h2>"
        "<p>iPad Air M2 mạnh gấp gần 1.5 lần thế hệ M1, chỉnh video 4K, vẽ nhiều layer và chạy Apple Intelligence mượt mà.</p>"
        "<p>Màn hình Liquid Retina 11 inch, hỗ trợ Apple Pencil Pro và Magic Keyboard. Camera trước đặt cạnh ngang, gọi video khi dựng máy nằm ngang vẫn nhìn thẳng.</p>"
    ),
    specs={"Độ phân giải": "2360 x 1640", "Tần số quét": "60Hz", "Dung lượng pin": "28.93Wh (khoảng 10 giờ)",
           "Kết nối": "Wi‑Fi 6E, Bluetooth 5.3, USB‑C", "Hệ điều hành": "iPadOS 17"},
)

P["SSTS9FE"] = dict(
    meta="Samsung Galaxy Tab S9 FE chính hãng: màn 10.9 inch 90Hz, kèm bút S Pen, kháng nước IP68, pin 8000 mAh. Trả góp 0%.",
    description=(
        "<h2>Tablet kèm bút S Pen, kháng nước IP68</h2>"
        "<p>Galaxy Tab S9 FE tặng sẵn bút S Pen trong hộp để ghi chú, vẽ và ký tài liệu. Màn hình 10.9 inch 90Hz cho thao tác bút mượt.</p>"
        "<p>Kháng nước IP68 hiếm có trên máy tính bảng, mang ra hồ bơi, nhà bếp vẫn yên tâm. Pin 8000 mAh học online cả ngày.</p>"
    ),
    specs={"Độ phân giải": "2304 x 1440", "Tần số quét": "90Hz", "RAM": "6GB", "Dung lượng pin": "8000 mAh",
           "Kết nối": "Wi‑Fi 6, Bluetooth 5.3, USB‑C", "Hệ điều hành": "Android 13, One UI 5.1"},
)

# ---------- Âm thanh ----------

P["SNXM5"] = dict(
    meta="Tai nghe Sony WH‑1000XM5 chính hãng: chống ồn hàng đầu, pin 30 giờ, LDAC Hi-Res, đàm thoại 8 micro. Đang giảm giá.",
    description=(
        "<h2>Chống ồn hàng đầu, đeo cả ngày không mỏi</h2>"
        "<p>Hai bộ xử lý và 8 micro tự điều chỉnh mức chống ồn theo môi trường, loại bỏ tiếng động cơ máy bay, tiếng xe cộ.</p>"
        "<p>Driver 30mm mới cho âm thanh chi tiết, hỗ trợ LDAC Hi-Res. Pin 30 giờ, sạc 3 phút nghe được 3 giờ. Thiết kế chỉ 250 g, đệm tai da mềm.</p>"
    ),
    specs={"Bluetooth": "5.2, kết nối 2 thiết bị", "Thời lượng pin": "30 giờ (bật chống ồn)", "Sạc": "USB‑C, sạc nhanh 3 phút nghe 3 giờ",
           "Kháng nước": "Không"},
)

P["APP2C"] = dict(
    meta="AirPods Pro 2 USB‑C chính hãng: chống ồn chủ động gấp 2 lần, Âm thanh thích ứng, hộp sạc USB‑C, MagSafe. Bán chạy.",
    description=(
        "<h2>Chống ồn gấp đôi, âm thanh thích ứng</h2>"
        "<p>Chip H2 cho khả năng chống ồn chủ động mạnh gấp 2 lần thế hệ trước. Chế độ Âm thanh thích ứng tự pha trộn chống ồn và xuyên âm theo môi trường.</p>"
        "<p>Hộp sạc USB‑C có loa tìm kiếm và dây đeo, sạc được bằng MagSafe, Apple Watch hay cáp USB‑C. Kháng bụi nước IP54 cho cả tai nghe và hộp.</p>"
    ),
    specs={"Driver": "Apple tùy chỉnh, độ méo thấp", "Codec": "AAC", "Bluetooth": "5.3"},
)

P["JBLF6"] = dict(
    meta="Loa JBL Flip 6 chính hãng: âm bass mạnh, chống nước bụi IP67, pin 12 giờ, ghép đôi PartyBoost. Loa di động bán chạy.",
    description=(
        "<h2>Loa nhỏ, âm to, không sợ nước</h2>"
        "<p>Flip 6 dùng hệ thống 2 loa: loa bass dạng racetrack và loa tweeter riêng, cho âm thanh rõ, bass chắc ở mọi mức âm lượng.</p>"
        "<p>Chống nước bụi IP67, mang đi biển, hồ bơi thoải mái. Pin 12 giờ, ghép nhiều loa JBL qua PartyBoost.</p>"
    ),
    specs={"Driver": "Woofer racetrack 45 x 80mm + tweeter 16mm", "Codec": "SBC", "Sạc": "USB‑C", "Bluetooth": "5.1"},
)

# ---------- Phụ kiện ----------

P["LGMX3S"] = dict(
    meta="Chuột Logitech MX Master 3S chính hãng: cảm biến 8000 DPI, click yên lặng, cuộn MagSpeed, dùng 3 thiết bị. Bán chạy.",
    description=(
        "<h2>Chuột cho người làm việc nhiều giờ</h2>"
        "<p>Thiết kế công thái học ôm tay, cảm biến 8000 DPI hoạt động cả trên mặt kính. Click yên lặng giảm 90% tiếng ồn so với MX Master 3.</p>"
        "<p>Bánh cuộn MagSpeed cuộn 1000 dòng mỗi giây, nút cuộn ngang bên hông tiện cho Excel, timeline video. Chuyển nhanh giữa 3 máy bằng một nút.</p>"
    ),
)

P["ANKGAN65"] = dict(
    meta="Củ sạc nhanh GaN 65W 3 cổng (2 USB‑C, 1 USB‑A): sạc laptop, iPhone, Android cùng lúc, nhỏ gọn, chuẩn PD và PPS.",
    description=(
        "<h2>Một củ sạc cho laptop, điện thoại và tai nghe</h2>"
        "<p>Công nghệ GaN giúp củ sạc 65W nhỏ bằng củ sạc điện thoại. Cổng USB‑C đơn đạt 65W, đủ sạc MacBook Air, laptop USB‑C.</p>"
        "<p>3 cổng tự chia công suất khi sạc nhiều thiết bị, hỗ trợ PD 3.0 và PPS cho sạc siêu nhanh Samsung.</p>"
    ),
    specs={"Tương thích": "Laptop USB‑C, iPhone, iPad, Android, tai nghe"},
)

P["AWSE44"] = dict(
    meta="Apple Watch SE 44mm GPS chính hãng: theo dõi nhịp tim, phát hiện té ngã, đo luyện tập, chống nước 50m. Trả góp 0%.",
    description=(
        "<h2>Apple Watch cho người mới bắt đầu</h2>"
        "<p>Theo dõi luyện tập, giấc ngủ và nhịp tim, cảnh báo khi nhịp tim bất thường. Phát hiện té ngã và va chạm xe để gọi khẩn cấp.</p>"
        "<p>Chống nước 50m, đeo bơi được. Nhận thông báo, trả lời tin nhắn, thanh toán Apple Pay ngay trên cổ tay.</p>"
    ),
    specs={"Tính năng": "Nhịp tim, giấc ngủ, phát hiện té ngã, chống nước 50m"},
)

# ---------- Máy cũ ----------

P["IP14PU"] = dict(
    meta="iPhone 14 Pro cũ đẹp 99%, pin 88%, máy zin chưa sửa chữa, đã kiểm tra 30 bước. Bảo hành 6 tháng, 1 đổi 1 trong 30 ngày.",
    description=(
        "<h2>iPhone 14 Pro cũ, ngoại hình như mới</h2>"
        "<p>Máy đẹp 99%, không trầy cấn, pin còn 88%. Máy zin, chưa qua sửa chữa, đã kiểm tra 30 bước: màn hình, Face ID, camera, loa, sóng.</p>"
        "<p>Dynamic Island, camera 48MP, màn hình ProMotion 120Hz luôn bật. Bảo hành 6 tháng, 1 đổi 1 trong 30 ngày nếu lỗi phần cứng.</p>"
    ),
)

PRODUCT_CONTENT = P
