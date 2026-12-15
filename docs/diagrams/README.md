# Sơ đồ nghiệp vụ Pixel House

Mỗi sơ đồ được viết bằng code (PlantUML, Mermaid, BPMN IR), sau đó render ra PNG và SVG. Toàn bộ cũng được gộp vào file [pixelhouse-so-do.drawio](pixelhouse-so-do.drawio) (33 trang) để chỉnh sửa trực quan. Mở file bằng app.diagrams.net, draw.io desktop hoặc extension Draw.io Integration trong VS Code.

## Use case

| Sơ đồ | Nguồn | Ảnh |
|---|---|---|
| Tổng quan | [pixelhouse-usecase.puml](usecase/pixelhouse-usecase.puml) | [PNG](usecase/pixelhouse-usecase.png) |
| Phân rã: Khách hàng | [uc-khach-hang.puml](usecase/uc-khach-hang.puml) | [PNG](usecase/uc-khach-hang.png) |
| Phân rã: Nhân viên | [uc-nhan-vien.puml](usecase/uc-nhan-vien.puml) | [PNG](usecase/uc-nhan-vien.png) |
| Phân rã: Quản trị viên | [uc-quan-tri.puml](usecase/uc-quan-tri.puml) | [PNG](usecase/uc-quan-tri.png) |

Đặc tả 13 use case chính (UC01–UC13): [usecase/dac-ta-use-case.md](usecase/dac-ta-use-case.md).

## ERD

| Sơ đồ | Nguồn | Ảnh |
|---|---|---|
| Tổng quan (chỉ quan hệ) | [00-tong-quan.mmd](erd/00-tong-quan.mmd) | [PNG](erd/00-tong-quan.png) |
| Tài khoản, giỏ hàng, sản phẩm | [01-tai-khoan-san-pham.mmd](erd/01-tai-khoan-san-pham.mmd) | [PNG](erd/01-tai-khoan-san-pham.png) |
| Đơn hàng, thanh toán | [02-don-hang-thanh-toan.mmd](erd/02-don-hang-thanh-toan.mmd) | [PNG](erd/02-don-hang-thanh-toan.png) |
| Khuyến mãi, email marketing | [03-khuyen-mai-marketing.mmd](erd/03-khuyen-mai-marketing.mmd) | [PNG](erd/03-khuyen-mai-marketing.png) |
| Thu cũ đổi mới, đánh giá, tin tức | [04-thu-cu-danh-gia-tin-tuc.mmd](erd/04-thu-cu-danh-gia-tin-tuc.mmd) | [PNG](erd/04-thu-cu-danh-gia-tin-tuc.png) |

## Activity và Sequence theo từng luồng

| Luồng | Use case | Activity | Sequence |
|---|---|---|---|
| Đăng ký, xác thực email | UC01 | [PNG](activity/dang-ky-xac-thuc-email.png) | [PNG](sequence/dang-ky-xac-thuc-email.png) |
| Quên mật khẩu (OTP) | UC02 | [PNG](activity/quen-mat-khau.png) | [PNG](sequence/quen-mat-khau.png) |
| Thêm vào giỏ, mua ngay | UC03 | [PNG](activity/them-vao-gio.png) | [PNG](sequence/them-vao-gio.png) |
| Áp mã giảm giá | UC04 | [PNG](activity/ap-ma-giam-gia.png) | [PNG](sequence/ap-ma-giam-gia.png) |
| Đặt hàng online, thanh toán SePay | UC05, UC06 | [PNG](activity/dat-hang-online.png) | [PNG](sequence/thanh-toan-sepay.png) |
| Hủy đơn | UC07 | [PNG](activity/huy-don.png) | [PNG](sequence/huy-don.png) |
| Đánh giá sản phẩm | UC08 | [PNG](activity/danh-gia-san-pham.png) | [PNG](sequence/danh-gia-san-pham.png) |
| Bán tại quầy (POS) | UC10 | [PNG](activity/ban-tai-quay.png) | [PNG](sequence/tao-don-tai-quay.png) |
| Thu cũ đổi mới | UC09, UC12 | [PNG](activity/thu-cu-doi-moi.png) | trong [bán tại quầy](sequence/tao-don-tai-quay.png) |
| Gửi chiến dịch email | UC13 | [PNG](activity/gui-chien-dich-email.png) | [PNG](sequence/gui-email-chien-dich.png) |
| Nhắc giỏ hàng bị bỏ quên | (tự động) | | [PNG](sequence/nhac-gio-hang.png) |

File nguồn nằm cạnh ảnh: `activity/*.puml`, `sequence/*.mmd`.

## BPMN

| Quy trình | Nguồn | Ảnh |
|---|---|---|
| Xử lý đơn hàng online (4 làn) | [xu-ly-don-hang.ir.json](bpmn/xu-ly-don-hang.ir.json) → [.bpmn](bpmn/xu-ly-don-hang.bpmn) | [PNG](bpmn/xu-ly-don-hang.png) |
| Thu cũ đổi mới | [thu-cu-doi-moi.ir.json](bpmn/thu-cu-doi-moi.ir.json) → [.bpmn](bpmn/thu-cu-doi-moi.bpmn) | [PNG](bpmn/thu-cu-doi-moi.png) |
| Hủy đơn và hoàn tiền | [huy-don-hoan-tien.ir.json](bpmn/huy-don-hoan-tien.ir.json) → [.bpmn](bpmn/huy-don-hoan-tien.bpmn) | [PNG](bpmn/huy-don-hoan-tien.png) |
| Gửi chiến dịch email | [chien-dich-email.ir.json](bpmn/chien-dich-email.ir.json) → [.bpmn](bpmn/chien-dich-email.bpmn) | [PNG](bpmn/chien-dich-email.png) |

File `.bpmn` mở được bằng [pixelhouse-bpmn-editor.html](bpmn/pixelhouse-bpmn-editor.html), demo.bpmn.io hoặc Camunda Modeler.

## Render lại

```bash
# PlantUML (use case, activity)
java -jar plantuml.jar -tpng -tsvg -charset UTF-8 usecase/*.puml activity/*.puml

# Mermaid (ERD, sequence)
npx -p @mermaid-js/mermaid-cli mmdc -i erd/02-don-hang-thanh-toan.mmd -o erd/02-don-hang-thanh-toan.png -s 2 -b white

# BPMN: engine của bộ skill /bpmn (diagram-skills-package), swimlane dọc
BPMN_LANES=1 node <engine>/bpmn-build.mjs --dir bpmn
BPMN_LANES=1 node <engine>/bpmn-build.mjs --verify --dir bpmn
```

Các nhánh trong sơ đồ lấy từ code: `apps/orders/`, `apps/payments/sepay.py`, `apps/cart/`, `apps/promotions/services.py`, `apps/reviews/`, `apps/accounts/`, `apps/marketing/` và `apps/tradein/`.
