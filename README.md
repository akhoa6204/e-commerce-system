# Pixel House: hệ thống bán hàng điện tử (Django MVT)

Website bán điện thoại, laptop, PC và phụ kiện, viết theo mô hình **Django MVT** (Model, View, Template):
trang được render ở server, không tách REST API. JSON chỉ dùng ở nơi thật sự cần (webhook thanh toán SePay,
cập nhật nhỏ bằng htmx).

![Trang chủ Pixel House](docs/screenshots/home.png)

## Giao diện

Ảnh chụp từ bản thiết kế Figma của dự án ([mở file Figma](https://www.figma.com/design/5gWjAIqnTitZGnb9VNhIMg)), gồm
58 màn: 30 màn cửa hàng (kể cả 3 mẫu email) và 28 màn quản trị, đã nối prototype để bấm thử luồng.

### Cửa hàng

| Danh sách sản phẩm | Giỏ hàng |
| --- | --- |
| ![Danh sách sản phẩm](docs/screenshots/listing.png) | ![Giỏ hàng](docs/screenshots/cart.png) |
| **Tin tức** | |
| ![Tin tức](docs/screenshots/news.png) | |

### Quản trị (`/quan-tri/`)

| Tổng quan | Đơn hàng |
| --- | --- |
| ![Tổng quan](docs/screenshots/admin-dashboard.png) | ![Đơn hàng](docs/screenshots/admin-orders.png) |
| **Tạo đơn tại quầy** | **Phiếu thu cũ đổi mới** |
| ![Tạo đơn tại quầy](docs/screenshots/admin-pos.png) | ![Phiếu thu cũ](docs/screenshots/admin-tradein.png) |
| **Sửa sản phẩm** | **Trình dựng email** |
| ![Sửa sản phẩm](docs/screenshots/admin-product-edit.png) | ![Trình dựng email](docs/screenshots/admin-email-builder.png) |

## Công nghệ

| Phần | Dùng |
| --- | --- |
| Backend | Django 5.2 LTS, SQLite (dev) |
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

```bash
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
(nhân viên), `an@example.com / matkhau123` (khách). Chạy lại không tạo trùng; muốn làm mới thì xoá `db.sqlite3` rồi migrate lại.
Có Cloudinary trong `.env` thì ảnh mẫu được tải thẳng lên Cloudinary.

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
