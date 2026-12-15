# Đặc tả use case chính — Pixel House

Mã use case khớp với các sơ đồ phân rã [uc-khach-hang](uc-khach-hang.png), [uc-nhan-vien](uc-nhan-vien.png) và [uc-quan-tri](uc-quan-tri.png). Nội dung lấy theo code hiện tại của dự án.

Ghi chú về phân quyền: mọi trang quản trị đều yêu cầu tài khoản nhân viên (`is_staff`). Riêng việc chỉnh nhân sự trên bảng điều khiển cần tài khoản quản trị (`is_superuser`). Trong các sơ đồ, "Quản trị viên" là nhân viên phụ trách cấu hình và nội dung.

---

## UC01 — Đăng ký

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách vãng lai |
| Mô tả | Khách tạo tài khoản bằng họ tên, số điện thoại, email và mật khẩu. |
| Tiền điều kiện | Chưa đăng nhập. |
| Hậu điều kiện | Có tài khoản, đã đăng nhập, đã gửi email chào mừng kèm liên kết xác thực (và mã chào mừng nếu đang có). |

**Luồng chính**
1. Khách mở trang Đăng ký, nhập họ tên, số điện thoại, email, mật khẩu hai lần, tick đồng ý điều khoản, có thể chọn nhận tin khuyến mãi.
2. Hệ thống kiểm tra dữ liệu: email chưa được dùng, số điện thoại hợp lệ, hai mật khẩu khớp.
3. Hệ thống tạo tài khoản và đăng nhập ngay. Giỏ hàng của phiên khách vãng lai được gộp vào tài khoản.
4. Hệ thống gửi email chào mừng có liên kết xác thực (hết hạn sau 24 giờ).
5. Khách bấm liên kết, hệ thống đánh dấu email đã xác thực.

**Luồng ngoại lệ**
- 2a. Email đã tồn tại: báo "Email đã được sử dụng.", giữ nguyên form.
- 2b. Chưa đồng ý điều khoản: báo lỗi, không tạo tài khoản.
- 5a. Liên kết sai hoặc quá 24 giờ: báo "Liên kết xác nhận không hợp lệ hoặc đã hết hạn.". Khách có thể bấm "Gửi lại email xác nhận" trong trang hồ sơ.

## UC02 — Quên mật khẩu (OTP)

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách vãng lai, Khách hàng |
| Mô tả | Đặt lại mật khẩu bằng mã 6 số gửi qua email, qua 3 bước. |
| Tiền điều kiện | Có email đã đăng ký. |
| Hậu điều kiện | Mật khẩu mới được lưu, các mã cũ bị vô hiệu. |

**Luồng chính**
1. Khách nhập email.
2. Nếu email thuộc một tài khoản đang hoạt động, hệ thống huỷ mã cũ, tạo mã 6 số (lưu dạng băm, hết hạn sau 5 phút) và gửi email.
3. Hệ thống luôn chuyển sang bước nhập mã và hiện email đã che bớt, để không tiết lộ email có tồn tại hay không.
4. Khách nhập mã. Hệ thống kiểm tra mã còn hạn, chưa dùng, chưa sai quá 5 lần.
5. Khách nhập mật khẩu mới hai lần, hệ thống lưu và chuyển về trang đăng nhập.

**Luồng thay thế / ngoại lệ**
- 4a. Mã sai: tăng số lần sai, báo "Mã không đúng hoặc đã hết hạn.".
- 4b. Khách bấm "Gửi lại mã": hệ thống tạo và gửi mã mới.

## UC03 — Thêm vào giỏ / Mua ngay

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách vãng lai, Khách hàng |
| Tiền điều kiện | Phiên bản và màu đang bán. |
| Hậu điều kiện | Sản phẩm nằm trong giỏ (giỏ theo phiên nếu chưa đăng nhập, theo tài khoản nếu đã đăng nhập). |

**Luồng chính**
1. Khách chọn phiên bản, màu, số lượng và bấm "Thêm vào giỏ".
2. Hệ thống kiểm tra còn hàng, hoặc sản phẩm cho đặt trước.
3. Hệ thống tạo giỏ nếu chưa có, cộng số lượng nếu món đã có. Số lượng tối đa bằng tồn kho và không quá 10.
4. Hệ thống báo đã thêm vào giỏ.

**Luồng thay thế / ngoại lệ**
- 1a. Bấm "Mua ngay": chỉ món này được chọn trong giỏ, hệ thống chuyển thẳng tới trang đặt hàng.
- 2a. Hết hàng và không cho đặt trước: báo "Sản phẩm đã tạm hết hàng.".
- Sau đó khách đăng nhập: giỏ của phiên được gộp vào giỏ tài khoản.

## UC04 — Áp mã giảm giá

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách vãng lai, Khách hàng |
| Tiền điều kiện | Giỏ hàng có sản phẩm. |
| Hậu điều kiện | Mã được lưu trong phiên, dòng giảm giá xuất hiện trong báo giá. |

**Luồng chính**
1. Khách nhập mã hoặc chọn từ "mã đã lưu".
2. Hệ thống tính báo giá: tạm tính, các ưu đãi tự động (cộng dồn hoặc chọn ưu đãi lớn nhất), rồi tối đa một mã giảm giá.
3. Hệ thống kiểm tra mã: đang chạy, đúng đối tượng, giỏ có sản phẩm áp dụng, khách còn lượt, đủ giá trị tối thiểu.
4. Hệ thống hiển thị số tiền giảm (theo % thì làm tròn nghìn và có trần tối đa).

**Luồng ngoại lệ**
- 3a. Mã không tồn tại hoặc hết hạn, hoặc không đạt điều kiện: báo lý do cụ thể (VD "Cần mua thêm … để dùng mã.") và gỡ mã khỏi phiên.
- Khi đặt hàng, mã vừa hết lượt hoặc khách đã dùng hết lượt: không tạo đơn, báo "Vui lòng tải lại giỏ hàng.".

## UC05 — Đặt hàng

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách hàng |
| Tiền điều kiện | Đã đăng nhập, giỏ có ít nhất một món được chọn. |
| Hậu điều kiện | Đơn ở trạng thái "Chờ xác nhận", tồn kho đã trừ, lượt khuyến mãi đã ghi, email xác nhận đơn đã gửi. |

**Luồng chính**
1. Khách bấm "Đặt hàng" từ giỏ.
2. Hệ thống hiện báo giá cùng sổ địa chỉ và hồ sơ hoá đơn mặc định.
3. Khách chọn giao tận nơi (tốc độ tiêu chuẩn hoặc nhanh) hoặc nhận tại cửa hàng, chọn thanh toán COD hoặc chuyển khoản, có thể yêu cầu xuất hoá đơn công ty.
4. Hệ thống khoá tồn kho các SKU và kiểm tra đủ hàng.
5. Hệ thống tạo đơn, trừ kho, cộng lượt bán, ghi lượt dùng khuyến mãi, lưu địa chỉ / hồ sơ hoá đơn nếu khách chọn.
6. Hệ thống xoá các món đã đặt khỏi giỏ, gửi email xác nhận và chuyển tới trang đặt hàng thành công.

**Luồng thay thế / ngoại lệ**
- 3a. Chọn chuyển khoản: tiếp tục UC06.
- 4a. Không đủ hàng: không tạo đơn, quay lại giỏ và báo lỗi.

## UC06 — Thanh toán chuyển khoản (QR)

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách hàng, SePay |
| Tiền điều kiện | Đơn chuyển khoản vừa tạo, chưa thanh toán. |
| Hậu điều kiện | Đơn "Đã thanh toán" và "Đang xử lý", hoặc bị hủy vì quá hạn. |

**Luồng chính**
1. Hệ thống hiện mã VietQR, số tiền, nội dung chuyển khoản `PH-…` và đồng hồ đếm ngược tới hạn thanh toán.
2. Khách quét QR và chuyển khoản.
3. SePay gọi webhook. Hệ thống kiểm tra API key, lưu giao dịch (mỗi giao dịch SePay chỉ xử lý một lần) và tìm mã đơn trong nội dung.
4. Tổng tiền đã nhận đủ: hệ thống đánh dấu đã thanh toán, chuyển đơn sang "Đang xử lý" và gửi email.
5. Trang QR tự hỏi lại trạng thái vài giây một lần và tự tải lại khi đơn đã thanh toán.

**Luồng ngoại lệ**
- 3a. Không khớp đơn nào: lưu giao dịch với ghi chú "Không tìm thấy đơn hàng khớp nội dung".
- 4a. Chuyển thiếu: ghi "Chuyển thiếu: đã nhận … / …", chờ khách chuyển thêm (các lần chuyển được cộng dồn).
- 4b. Đơn đã hủy nhưng tiền vẫn về: ghi "Đơn đã hủy, cần hoàn tiền thủ công".
- Quá hạn chưa nhận đủ tiền: tác vụ định kỳ (mỗi 5 phút) hủy đơn với lý do "Quá hạn chuyển khoản" và hoàn tồn kho.

## UC07 — Hủy đơn

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách hàng, Nhân viên |
| Tiền điều kiện | Đơn chưa bị hủy. Khách chỉ hủy được đơn "Chờ xác nhận" hoặc "Đang xử lý". |
| Hậu điều kiện | Đơn "Đã hủy", tồn kho và lượt bán được hoàn lại. |

**Luồng chính (khách hủy)**
1. Khách mở chi tiết đơn, chọn lý do và bấm "Hủy đơn".
2. Hệ thống khoá đơn và kiểm tra lại trạng thái.
3. Hệ thống chuyển đơn sang "Đã hủy", lưu lý do và người hủy, hoàn tồn kho, giảm lượt bán, ghi nhật ký đơn.

**Luồng thay thế / ngoại lệ**
- 1a. Nhân viên hủy từ trang quản trị (ở mọi trạng thái trừ đã hủy), chọn lý do và có thể chọn gửi email báo khách.
- 2a. Đơn đã "Đang giao": báo "Đơn đã được giao cho đơn vị vận chuyển nên không thể hủy.".
- 3a. Đơn đã thanh toán: trạng thái thanh toán chuyển thành "Đã hoàn tiền". Nhân viên hoàn tiền cho khách thủ công.

## UC08 — Đánh giá sản phẩm đã mua

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách hàng |
| Tiền điều kiện | Đơn "Đã giao", trong vòng 30 ngày kể từ ngày giao, chưa đánh giá. |
| Hậu điều kiện | Mỗi sản phẩm được đánh giá gắn với đúng một dòng đơn. Điểm trung bình sản phẩm được cập nhật. |

**Luồng chính**
1. Sau 3 ngày kể từ khi giao, hệ thống gửi email mời đánh giá (mỗi đơn một lần).
2. Khách mở trang đánh giá của đơn, chấm 1–5 sao, viết nội dung và tải tối đa 5 ảnh cho từng sản phẩm.
3. Hệ thống lưu đánh giá, đánh dấu đơn đã đánh giá và tính lại điểm sản phẩm.

**Luồng thay thế / ngoại lệ**
- 2a. Chưa chấm sao sản phẩm nào: báo "Hãy chấm sao ít nhất một sản phẩm.".
- 2b. Ảnh sai định dạng hoặc quá 5 MB: báo lỗi trên form.
- Khách sửa đánh giá trong 7 ngày sau khi gửi. Nhân viên có thể trả lời hoặc ẩn đánh giá.

## UC09 — Định giá máy cũ online và đặt lịch

| Mục | Nội dung |
|---|---|
| Tác nhân | Khách vãng lai, Khách hàng |
| Hậu điều kiện | Có phiếu thu cũ "Chờ định giá" kèm lịch hẹn. |

**Luồng chính**
1. Khách chọn loại máy, hãng, model và trả lời các câu hỏi tình trạng.
2. Hệ thống tính giá ước tính: hạng máy là hạng thấp nhất trong các lựa chọn, giá gốc lấy từ bảng giá theo hạng, trừ các khoản khấu trừ, cộng trợ giá nếu đổi máy mới.
3. Khách nhập họ tên, số điện thoại, cửa hàng, thời gian hẹn và gửi.
4. Hệ thống tạo phiếu và hiện trang xác nhận lịch hẹn.

**Luồng ngoại lệ**
- 2a. Có mục khiến máy không được thu: giá thu bằng 0.
- 3a. Chưa chọn dòng máy: quay lại trang định giá. Thiếu thông tin đặt lịch: hiển thị lại form và báo lỗi.

## UC10 — Bán tại quầy (POS)

| Mục | Nội dung |
|---|---|
| Tác nhân | Nhân viên |
| Tiền điều kiện | Đã đăng nhập tài khoản nhân viên. |
| Hậu điều kiện | Đơn kênh quầy ở trạng thái "Đã giao", "Đã thanh toán". Phiếu thu cũ (nếu có) chuyển "Đã thu máy". |

**Luồng chính**
1. Nhân viên tìm sản phẩm và thêm vào giỏ quầy.
2. Nhân viên tra cứu khách theo số điện thoại hoặc email, hoặc để "Khách lẻ".
3. Hệ thống tính tổng tiền, gồm khuyến mãi và mã giảm giá nếu có.
4. Nhân viên chọn tiền mặt, thẻ hoặc chuyển khoản, có thể yêu cầu xuất hoá đơn công ty, rồi bấm thanh toán.
5. Hệ thống tạo đơn, đánh dấu đã thanh toán và đã giao trong cùng một giao dịch.
6. Hệ thống xoá giỏ quầy và in hoá đơn nếu được chọn.

**Luồng thay thế / ngoại lệ**
- 3a. Có phiếu thu cũ đã báo giá: trừ giá thu (cộng trợ giá nếu mua đúng máy mới đã chọn) vào đơn, không vượt quá giá trị đơn.
- 4a. Tiền mặt: ghi số tiền khách đưa và tiền thừa vào nhật ký đơn.
- 5a. Phiếu thu cũ vừa được dùng ở quầy khác: hoàn tác toàn bộ, báo "Phiếu … vừa được dùng cho đơn khác.".
- 5b. Hết hàng hoặc hết lượt khuyến mãi: không tạo đơn, báo lỗi.

## UC11 — Xử lý đơn hàng

| Mục | Nội dung |
|---|---|
| Tác nhân | Nhân viên |
| Tiền điều kiện | Đơn online chưa bị hủy. |
| Hậu điều kiện | Đơn chuyển sang bước tiếp theo, có ghi nhật ký. |

**Luồng chính**
1. Nhân viên lọc danh sách đơn và mở chi tiết.
2. "Xác nhận đơn": Chờ xác nhận → Đang xử lý.
3. "Giao cho vận chuyển": nhập hãng vận chuyển và mã vận đơn, Đang xử lý → Đang giao.
4. "Đã giao thành công": Đang giao → Đã giao. Đơn COD được đánh dấu đã thanh toán.

**Luồng thay thế**
- Ghi nhận đã nhận tiền, xuất hoá đơn VAT, cập nhật vận đơn, ghi chú nội bộ.
- Thao tác hàng loạt, xuất file và in phiếu giao hoặc hoá đơn cho nhiều đơn.
- Hủy đơn: xem UC07.

## UC12 — Lập phiếu thu cũ

| Mục | Nội dung |
|---|---|
| Tác nhân | Nhân viên |
| Hậu điều kiện | Phiếu "Đã báo giá", "Đã thu máy", "Khách không đồng ý" hoặc "Đã huỷ". |

**Luồng chính**
1. Nhân viên mở phiếu từ lịch hẹn, hoặc lập phiếu mới tại quầy.
2. Nhân viên nhập thông tin khách và chọn dòng máy trong bảng giá.
3. Nhân viên kiểm máy theo mẫu kiểm tra của loại máy. Mẫu riêng của hãng ghi đè lên mẫu chung.
4. Hệ thống tính hạng, giá thu, khấu trừ và trợ giá.
5. Nhân viên báo giá, phiếu chuyển "Đã báo giá".
6. Khách đồng ý và chỉ bán máy: nhân viên thu máy, trả tiền, phiếu chuyển "Đã thu máy".

**Luồng thay thế / ngoại lệ**
- 4a. Chưa kiểm đủ mục: không cho báo giá.
- 6a. Khách đổi lấy máy mới: hệ thống chuyển sang bán tại quầy (UC10), máy mới đã nằm sẵn trong giỏ và giá thu được trừ vào đơn.
- 6b. Máy thuộc diện không thu: không cho thu máy.
- Khách không đồng ý giá: phiếu "Khách không đồng ý". Huỷ phiếu: "Đã huỷ".

## UC13 — Gửi chiến dịch email

| Mục | Nội dung |
|---|---|
| Tác nhân | Quản trị viên, Cron |
| Hậu điều kiện | Email được gửi dần theo lô. Lượt mở, click và hủy nhận được ghi lại. |

**Luồng chính**
1. Quản trị viên tạo chiến dịch: tiêu đề, nội dung soạn bằng trình dựng khối (có thể dựng từ một chương trình khuyến mãi), nhóm khách nhận.
2. Quản trị viên gửi bản thử tới email nội bộ.
3. Quản trị viên bấm "Gửi ngay" hoặc hẹn giờ.
4. Tác vụ định kỳ chạy mỗi phút: bắt đầu chiến dịch đến giờ, chụp danh sách người nhận, gửi một lô chia đều theo thời gian rải.
5. Người nhận nằm trong danh sách chặn, đã tắt nhận tin hoặc bị khoá được bỏ qua.
6. Khi không còn ai chờ gửi, chiến dịch chuyển "Đã gửi".

**Luồng thay thế / ngoại lệ**
- 3a. Thiếu tiêu đề, nội dung hoặc nhóm nhận, giờ hẹn đã qua, hoặc nhóm đã chọn chưa có ai: báo lỗi, giữ bản nháp.
- Quản trị viên có thể tạm dừng, tiếp tục hoặc huỷ. Khi huỷ, người còn chờ gửi được đánh dấu bỏ qua.
- Khách hủy nhận tin từ email: tắt nhận tin và thêm vào danh sách chặn.
