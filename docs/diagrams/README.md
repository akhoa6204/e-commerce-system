# Sơ đồ nghiệp vụ Pixel House

Mỗi sơ đồ được viết bằng code (PlantUML, Mermaid, BPMN IR), sau đó render ra PNG và SVG. Toàn bộ sơ đồ cũng được gộp vào một file draw.io để chỉnh sửa trực quan.

| Loại | Nội dung | Nguồn | Ảnh |
|---|---|---|---|
| Use case | Tổng quan tác nhân và chức năng | [usecase/pixelhouse-usecase.puml](usecase/pixelhouse-usecase.puml) | [PNG](usecase/pixelhouse-usecase.png) |
| ERD | Tổng quan (chỉ quan hệ) | [erd/00-tong-quan.mmd](erd/00-tong-quan.mmd) | [PNG](erd/00-tong-quan.png) |
| ERD | Tài khoản, giỏ hàng, sản phẩm | [erd/01-tai-khoan-san-pham.mmd](erd/01-tai-khoan-san-pham.mmd) | [PNG](erd/01-tai-khoan-san-pham.png) |
| ERD | Đơn hàng, thanh toán | [erd/02-don-hang-thanh-toan.mmd](erd/02-don-hang-thanh-toan.mmd) | [PNG](erd/02-don-hang-thanh-toan.png) |
| ERD | Khuyến mãi, email marketing | [erd/03-khuyen-mai-marketing.mmd](erd/03-khuyen-mai-marketing.mmd) | [PNG](erd/03-khuyen-mai-marketing.png) |
| ERD | Thu cũ đổi mới, đánh giá, tin tức | [erd/04-thu-cu-danh-gia-tin-tuc.mmd](erd/04-thu-cu-danh-gia-tin-tuc.mmd) | [PNG](erd/04-thu-cu-danh-gia-tin-tuc.png) |
| Activity | Đặt hàng online | [activity/dat-hang-online.puml](activity/dat-hang-online.puml) | [PNG](activity/dat-hang-online.png) |
| Activity | Thu cũ đổi mới | [activity/thu-cu-doi-moi.puml](activity/thu-cu-doi-moi.puml) | [PNG](activity/thu-cu-doi-moi.png) |
| Sequence | Thanh toán chuyển khoản SePay | [sequence/thanh-toan-sepay.mmd](sequence/thanh-toan-sepay.mmd) | [PNG](sequence/thanh-toan-sepay.png) |
| Sequence | Bán tại quầy có phiếu thu cũ | [sequence/tao-don-tai-quay.mmd](sequence/tao-don-tai-quay.mmd) | [PNG](sequence/tao-don-tai-quay.png) |
| BPMN | Xử lý đơn hàng online (4 làn) | [bpmn/xu-ly-don-hang.ir.json](bpmn/xu-ly-don-hang.ir.json) → [.bpmn](bpmn/xu-ly-don-hang.bpmn) | [PNG](bpmn/xu-ly-don-hang.png) |

**draw.io:** mở file [pixelhouse-so-do.drawio](pixelhouse-so-do.drawio) bằng app.diagrams.net, draw.io desktop hoặc extension Draw.io Integration trong VS Code. File có 11 trang, mỗi trang là một sơ đồ.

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

File `.bpmn` mở được bằng `bpmn/xu-ly-don-hang-bpmn-editor.html`, demo.bpmn.io hoặc Camunda Modeler.

Các nhánh trong sơ đồ lấy từ code: `apps/orders/services.py`, `apps/orders/views.py`, `apps/orders/pos.py`, `apps/payments/sepay.py` và `apps/tradein/`.
