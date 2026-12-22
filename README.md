# Pixel House: hệ thống bán hàng điện tử (Django MVT)

Website bán điện thoại, laptop, PC và phụ kiện, viết theo mô hình **Django MVT** (Model, View, Template):
trang được render ở server, không tách REST API. JSON chỉ dùng ở nơi thật sự cần (webhook thanh toán SePay,
cập nhật nhỏ bằng htmx).

![Trang chủ Pixel House](docs/screenshots/home.png)

## Giao diện

Ảnh các màn lấy từ bản thiết kế của dự án ([mở file Figma](https://www.figma.com/design/5gWjAIqnTitZGnb9VNhIMg)).
Bản thiết kế có 58 màn: 30 màn cửa hàng (gồm 3 mẫu email) và 28 màn quản trị, đã nối prototype để bấm thử luồng.
Mỗi ảnh là phần đầu của màn ở khổ 1440px.

### Cửa hàng: mua sắm

| | |
| --- | --- |
| **Danh sách sản phẩm**<br>![Danh sách sản phẩm](docs/screenshots/listing.png) | **Tìm kiếm**<br>![Tìm kiếm](docs/screenshots/search.png) |
| **Chi tiết sản phẩm**<br>![Chi tiết sản phẩm](docs/screenshots/detail.png) | **Giỏ hàng**<br>![Giỏ hàng](docs/screenshots/cart.png) |
| **Thanh toán**<br>![Thanh toán](docs/screenshots/checkout.png) | **Đặt hàng thành công**<br>![Đặt hàng thành công](docs/screenshots/order-success.png) |

### Cửa hàng: tài khoản

| | |
| --- | --- |
| **Đăng nhập**<br>![Đăng nhập](docs/screenshots/login.png) | **Đăng ký**<br>![Đăng ký](docs/screenshots/register.png) |
| **Đơn hàng của tôi**<br>![Đơn hàng của tôi](docs/screenshots/orders.png) | **Chi tiết đơn**<br>![Chi tiết đơn](docs/screenshots/order-detail.png) |
| **Đánh giá đơn hàng**<br>![Đánh giá đơn hàng](docs/screenshots/order-review.png) | **Thông tin tài khoản**<br>![Thông tin tài khoản](docs/screenshots/profile.png) |

### Cửa hàng: khuyến mãi, tin tức, trang phụ

| | |
| --- | --- |
| **Khuyến mãi**<br>![Khuyến mãi](docs/screenshots/promotions.png) | **Chi tiết khuyến mãi**<br>![Chi tiết khuyến mãi](docs/screenshots/promo-detail.png) |
| **Thu cũ đổi mới**<br>![Thu cũ đổi mới](docs/screenshots/trade-in-client.png) | **Tin tức**<br>![Tin tức](docs/screenshots/news.png) |
| **Bài viết**<br>![Bài viết](docs/screenshots/news-article.png) | **Chính sách**<br>![Chính sách](docs/screenshots/policy.png) |
| **Trang 404**<br>![Trang 404](docs/screenshots/not-found.png) |  |

### Email gửi khách

| | |
| --- | --- |
| **Xác nhận đơn hàng**<br>![Xác nhận đơn hàng](docs/screenshots/email-order.png) | **Chào mừng**<br>![Chào mừng](docs/screenshots/email-welcome.png) |
| **Email khuyến mãi**<br>![Email khuyến mãi](docs/screenshots/email-promo.png) |  |

### Quản trị: bán hàng

| | |
| --- | --- |
| **Đăng nhập quản trị**<br>![Đăng nhập quản trị](docs/screenshots/admin-login.png) | **Tổng quan**<br>![Tổng quan](docs/screenshots/admin-dashboard.png) |
| **Đơn hàng**<br>![Đơn hàng](docs/screenshots/admin-orders.png) | **Chi tiết đơn**<br>![Chi tiết đơn](docs/screenshots/admin-order-detail.png) |
| **Tạo đơn tại quầy**<br>![Tạo đơn tại quầy](docs/screenshots/admin-pos.png) | **Khách hàng**<br>![Khách hàng](docs/screenshots/admin-customers.png) |
| **Chi tiết khách hàng**<br>![Chi tiết khách hàng](docs/screenshots/admin-customer-detail.png) | **Đánh giá**<br>![Đánh giá](docs/screenshots/admin-reviews.png) |

### Quản trị: thu cũ đổi mới

| | |
| --- | --- |
| **Danh sách phiếu thu**<br>![Danh sách phiếu thu](docs/screenshots/admin-trade-ins.png) | **Phiếu kiểm tra máy**<br>![Phiếu kiểm tra máy](docs/screenshots/admin-trade-in.png) |
| **Bảng giá thu cũ**<br>![Bảng giá thu cũ](docs/screenshots/admin-trade-prices.png) | **Mẫu kiểm tra**<br>![Mẫu kiểm tra](docs/screenshots/admin-trade-checks.png) |

### Quản trị: marketing

| | |
| --- | --- |
| **Khuyến mãi**<br>![Khuyến mãi](docs/screenshots/admin-promos.png) | **Sửa khuyến mãi**<br>![Sửa khuyến mãi](docs/screenshots/admin-promo-edit.png) |
| **Tin tức**<br>![Tin tức](docs/screenshots/admin-posts.png) | **Soạn bài viết**<br>![Soạn bài viết](docs/screenshots/admin-post-edit.png) |
| **Chiến dịch email**<br>![Chiến dịch email](docs/screenshots/admin-emails.png) | **Sửa chiến dịch**<br>![Sửa chiến dịch](docs/screenshots/admin-email-edit.png) |
| **Trình dựng email**<br>![Trình dựng email](docs/screenshots/admin-email-builder.png) |  |

### Quản trị: sản phẩm và hệ thống

| | |
| --- | --- |
| **Sản phẩm**<br>![Sản phẩm](docs/screenshots/admin-products.png) | **Sửa sản phẩm**<br>![Sửa sản phẩm](docs/screenshots/admin-product-edit.png) |
| **Danh mục**<br>![Danh mục](docs/screenshots/admin-categories.png) | **Hãng**<br>![Hãng](docs/screenshots/admin-brands.png) |
| **Cài đặt cửa hàng**<br>![Cài đặt cửa hàng](docs/screenshots/admin-settings.png) |  |

## Công nghệ

| Phần | Dùng |
| --- | --- |
| Backend | Django 5.2 LTS, PostgreSQL có tiện ích pgvector |
| Giao diện | Django Template + [django-cotton](https://django-cotton.com) (component kiểu React: `<c-button>`, `<c-card>`…) |
| CSS | Tailwind CSS v4 (build ra `static/dist/app.css`, đã commit sẵn) |
| Tương tác | Alpine.js (hộp thoại, chọn biến thể…), htmx (cập nhật một phần trang) |
| Ảnh | Cloudinary (khi có khoá trong `.env`), không có khoá thì lưu ở `media/` |
| Thanh toán | COD và chuyển khoản qua SePay (QR + webhook) |

## Cấu trúc thư mục

```
config/                 settings, urls gốc, wsgi/asgi
apps/
  core/                 tiện ích chung: filter template (vnd, stars...), mixin, form có style, trang lỗi
  accounts/             người dùng (đăng nhập bằng email), sổ địa chỉ, thông tin xuất hóa đơn
  catalog/              danh mục, hãng, sản phẩm, phiên bản (Option), biến thể màu (OptionColor, có SKU)
  recommendations/      tìm kiếm kết hợp (từ khoá, bộ lọc, vector) và gợi ý sản phẩm
  dashboard/            khung khu quản trị /quan-tri/ và trang tổng quan
templates/
  base.html             khung HTML, nạp CSS/JS
  layouts/shop.html     bố cục trang khách hàng
  layouts/staff.html    bố cục khu quản trị
  cotton/               component dùng lại (mỗi file là một thẻ <c-...>)
    button, badge, card, icon, logo, modal, pagination, stars, toggle, empty, breadcrumbs, messages
    form/field, form/errors
    shop/header, shop/footer
    staff/sidebar, staff/topbar, staff/page_header, staff/stat, staff/tabs, staff/nav_link
static/src/app.css      nguồn Tailwind (màu thương hiệu trong @theme)
static/dist/app.css     CSS đã build
static/vendor/          Alpine.js, htmx (copy từ node_modules)
seed/                   ảnh mẫu cho dữ liệu demo
```

Mỗi app tự chứa `models.py`, `views.py`, `urls.py`, `forms.py` và `templates/<app>/`.
Trang quản trị của app nằm trong `staff_views.py` + `staff_urls.py`, template ở `templates/<app>/staff/`.

## Chạy dự án

Cần Docker để chạy PostgreSQL (hoặc PostgreSQL cài sẵn có tiện ích pgvector, khai báo `POSTGRES_*` trong `.env`).

```bash
docker compose up -d --wait     # PostgreSQL + pgvector ở cổng 5432
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # điền khoá Cloudinary, SePay, email nếu có
python manage.py migrate
python manage.py seed_sample    # dữ liệu mẫu đầy đủ (xem bên dưới)
python manage.py runserver
```

`seed_sample` tạo: 27 sản phẩm kèm ảnh, khuyến mãi, bài viết, bảng giá thu cũ, 40 khách hàng có địa chỉ, khoảng 170 đơn hàng
trong 4 tháng (đủ trạng thái, web và tại quầy), đánh giá có phản hồi, giỏ hàng, phiếu thu cũ gắn với đơn, chiến dịch email
đã gửi kèm số liệu mở/bấm. Tài khoản: `admin@pixelhouse.vn / admin12345` (quản trị), `nhanvien@pixelhouse.vn / matkhau123`
(nhân viên), `an@example.com / matkhau123` (khách). Chạy lại không tạo trùng; muốn làm mới thì chạy `docker compose down -v`
(xoá toàn bộ dữ liệu) rồi làm lại từ `docker compose up`.
Có Cloudinary trong `.env` thì ảnh mẫu được tải thẳng lên Cloudinary.

Đang có dữ liệu trong `db.sqlite3` từ bản cũ thì chạy lệnh này sau `migrate`, thay cho `seed_sample`:

```bash
python manage.py import_sqlite db.sqlite3
```

Bật tìm kiếm theo ngữ nghĩa và cập nhật gợi ý (lần đầu tải model khoảng 500 MB về `.cache/`):

```bash
python manage.py build_recommendations
```

Sửa giao diện thì build lại CSS (cần Node 18+):

```bash
npm install
npm run dev      # theo dõi thay đổi
npm run build    # build bản rút gọn trước khi commit
```

## Email marketing

Quản trị › Email: tạo chiến dịch (lấy sẵn từ chương trình khuyến mãi hoặc soạn tự do), dựng nội dung bằng trình kéo thả,
chọn nhóm người nhận, gửi thử, gửi ngay hoặc hẹn giờ. Chỉ gửi cho khách đã đồng ý nhận tin; mỗi email có link huỷ nhận tin
và header `List-Unsubscribe` (Gmail/Outlook hiện nút huỷ một chạm).

Việc gửi chạy nền theo lô, cần cron mỗi phút:

```
* * * * * cd /srv/pixelhouse && .venv/bin/python manage.py send_campaigns
```

Lệnh này cũng gửi email mời đánh giá (3 ngày sau khi giao) và nhắc giỏ hàng (sau 24 giờ, chỉ khách nhận tin).

## Tìm kiếm và gợi ý sản phẩm

App `recommendations` lo cả hai phần, dùng chung bảng vector (pgvector) của sản phẩm:

- **Tìm kiếm** (`search.py`): tự tách danh mục và khoảng giá trong câu gõ ("laptop dưới 20 triệu"), tìm từ khoá không dấu và
  chấp nhận gõ sai, thêm vector khi khách mô tả nhu cầu ("tai nghe đi máy bay").
- **Gợi ý** (`services.py`): "Sản phẩm tương tự" ở trang chi tiết, "Thường được mua kèm" ở giỏ hàng, "Gợi ý cho bạn" ở trang chủ
  theo hàng khách vừa xem. Lượt xem và thêm giỏ được lưu 180 ngày.
- **Ô tìm kiếm ở đầu trang** (`search_box.html`, `/tim-kiem/goi-y/`): chưa gõ thì hiện "Xu hướng tìm kiếm" (câu có từ 3 khách
  cùng tìm trong 30 ngày, thiếu thì thêm hàng bán chạy) và gợi ý sản phẩm; đang gõ thì hiện sản phẩm khớp.

Chưa chạy `build_recommendations` thì mọi thứ vẫn hoạt động bằng từ khoá và luật. Nên chạy lệnh này mỗi đêm; nó chỉ tính lại
sản phẩm mới hoặc vừa sửa:

```
0 3 * * * cd /srv/pixelhouse && .venv/bin/python manage.py build_recommendations
```

`python manage.py evaluate_search` đo chất lượng tìm kiếm trên bộ câu hỏi mẫu, dùng khi chỉnh thuật toán hoặc đổi model.

## Component (django-cotton)

```html
<c-button href="{% url 'cart:detail' %}" variant="outline" icon="cart">Xem giỏ hàng</c-button>
<c-card title="Thông tin chung"> ... </c-card>
<c-form.field :field="form.email" />
<c-badge tone="ok">Đã giao</c-badge>
```

Xem tất cả component tại `/styleguide/` khi chạy dev.

## Màu thương hiệu

INK `#111111` · MUT `#5F5F5F` · STONE `#F3F2EF` · LINE `#E6E4DF` · RED `#B42318` · nền quản trị `#FAFAF9` · font Inter.
Trong Tailwind dùng: `text-ink`, `text-mut`, `bg-stone`, `border-line`, `text-brand`, `bg-canvas`.
