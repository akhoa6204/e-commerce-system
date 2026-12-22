// Bộ lọc danh mục: bấm nút lọc nhanh hoặc bỏ thẻ đang lọc thì ô chọn ở cột bộ lọc khớp theo địa chỉ mới.
['htmx:pushedIntoHistory', 'htmx:historyRestore'].forEach((name) => document.addEventListener(name, () => {
  const params = new URLSearchParams(location.search);
  document.querySelectorAll('#filter-form input[type=checkbox]').forEach((c) => { c.checked = params.getAll(c.name).includes(c.value); });
  document.querySelectorAll('#filter-form input[name="gia-tu"], #filter-form input[name="gia-den"]').forEach((i) => { i.value = params.get(i.name) || ''; });
}));

// Các component Alpine dùng chung toàn trang. Nạp trước alpine.min.js.
document.addEventListener('alpine:init', () => {
  // Kéo thả sắp xếp mảng: x-data="sortable(items)"; mỗi phần tử: draggable, @dragstart="drag(i)", @dragover.prevent, @drop="drop(i)"
  const sortableMixin = {
    dragFrom: null, grab: null,
    drag(i) { this.dragFrom = i; },
    move(list, to) {
      if (this.dragFrom === null || this.dragFrom === to) return false;
      const [item] = list.splice(this.dragFrom, 1);
      list.splice(to, 0, item);
      this.dragFrom = null;
      return true;
    },
  };

  // Soạn thảo văn bản đơn giản (contenteditable) đồng bộ vào <textarea x-ref="field">.
  Alpine.data('richEditor', (uploadUrl = '', full = false) => ({
    uploadUrl, full, linking: false, href: '', error: '',
    init() { this.$refs.area.innerHTML = this.$refs.field.value; },
    sync() { this.$refs.field.value = this.$refs.area.innerHTML; },
    cmd(name, value = null) { this.$refs.area.focus(); document.execCommand(name, false, value); this.sync(); },
    block(tag) { this.cmd('formatBlock', tag); },
    saveSel() { const s = window.getSelection(); this.range = s.rangeCount ? s.getRangeAt(0) : null; },
    restoreSel() { if (this.range) { const s = window.getSelection(); s.removeAllRanges(); s.addRange(this.range); } },
    openLink() { this.saveSel(); this.href = ''; this.linking = true; this.$nextTick(() => this.$refs.href.focus()); },
    applyLink() { this.linking = false; this.restoreSel(); if (this.href) this.cmd('createLink', this.href); },
    // ---- Chế độ soạn bài viết (full) ----
    fig: null,
    css(prop, value) {
      this.$refs.area.focus();
      const sel = window.getSelection();
      if (!sel.rangeCount || sel.isCollapsed) return;
      const range = sel.getRangeAt(0);
      const span = document.createElement('span');
      span.style.setProperty(prop, value);
      span.appendChild(range.extractContents());
      range.insertNode(span);
      sel.removeAllRanges();
      this.sync();
    },
    html(markup) { this.$refs.area.focus(); this.restoreSel(); document.execCommand('insertHTML', false, markup); this.sync(); },
    pickFigure(event) { this.fig = event.target.closest('figure'); },
    figSize(size) { if (this.fig) { this.fig.dataset.size = size; this.sync(); } },
    figRemove() { if (this.fig) { this.fig.remove(); this.fig = null; this.sync(); } },
    insertProduct(slug, name) { if (slug) this.html(`<div data-product="${slug}" class="rounded border border-dashed p-3 text-sm">Khối sản phẩm: ${name}</div><p><br></p>`); },
    insertTable() { this.html('<table><thead><tr><th>Tiêu chí</th><th>Máy A</th><th>Máy B</th></tr></thead><tbody><tr><td>…</td><td>…</td><td>…</td></tr><tr><td>…</td><td>…</td><td>…</td></tr></tbody></table><p><br></p>'); },
    insertStats() { this.html('<div data-block="stats"><div><b>30%</b><br>Pin còn lại cuối ngày</div><div><b>6,9"</b><br>Màn hình</div><div><b>48MP</b><br>Camera chính</div></div><p><br></p>'); },
    async upload(event) {
      const file = event.target.files[0];
      if (!file) return;
      const body = new FormData();
      body.append('image', file);
      const res = await fetch(this.uploadUrl, { method: 'POST', body, headers: { 'X-CSRFToken': JSON.parse(document.body.getAttribute('hx-headers'))['X-CSRFToken'] } });
      const data = await res.json();
      event.target.value = '';
      if (data.url) { this.restoreSel(); this.full ? this.html(`<figure data-size="medium"><img src="${data.url}" alt=""><figcaption>Chú thích ảnh</figcaption></figure><p><br></p>`) : this.cmd('insertImage', data.url); } else { this.error = data.error || 'Không tải được ảnh'; }
    },
  }));


  // Ô chọn nhiều mục có tìm kiếm (danh mục, hãng, sản phẩm...): items [{t, id, label}], selected [{t, id}]
  Alpine.data('multiPicker', (items, selected) => ({
    items, q: '', open: false,
    picked: selected.map(s => items.find(i => i.t === s.t && i.id === s.id)).filter(Boolean),
    get results() {
      const q = this.q.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
      return this.items.filter(i => !this.picked.includes(i) && i.label.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').includes(q)).slice(0, 12);
    },
    add(i) { this.picked.push(i); this.q = ''; },
    remove(i) { this.picked = this.picked.filter(x => x !== i); },
  }));


  // Mẫu kiểm tra máy cũ: mục + lựa chọn (không trừ / trừ tiền / không thu) và loại tối đa.
  Alpine.data('checkEditor', (items, common = []) => ({
    ...sortableMixin,
    items, common,
    get json() { return JSON.stringify(this.items); },
    blankOption(label = '') { return { id: null, label, action: 'none', amount: 0, grade: 'A' }; },
    addItem(name = '') { this.items.push({ id: null, name, hint: '', replaces: null, options: [this.blankOption('Tốt'), this.blankOption('Lỗi')] }); },
    override(c) {
      if (this.items.some(i => i.replaces === c.id)) return;
      this.items.push({ id: null, name: c.name, hint: c.hint, replaces: c.id, options: c.options.map(o => ({ ...o, id: null })) });
    },
    overridden(c) { return this.items.some(i => i.replaces === c.id); },
    money(v) { return String(v || '').replace(/\D/g, '').replace(/\B(?=(\d{3})+(?!\d))/g, '.'); },
  }));

  // Bảng phiên bản + màu của sản phẩm (Option / OptionColor), gửi về server dưới dạng JSON.
  Alpine.data('variantEditor', (options) => ({
    ...sortableMixin,
    options,
    renaming: null,
    get json() { return JSON.stringify(this.options); },
    get variantCount() { return this.options.reduce((n, o) => n + o.colors.length, 0); },
    get totalStock() { return this.options.reduce((n, o) => n + o.colors.reduce((m, c) => m + (+c.stock || 0), 0), 0); },
    optionStock(o) { return o.colors.reduce((m, c) => m + (+c.stock || 0), 0); },
    blankColor() { return { id: null, color: '', hex: '#D6D3CC', price: '', compare: '', stock: 0, sku: '', is_default: false }; },
    addOption() { this.options.push({ id: null, name: '', colors: [this.blankColor()] }); this.renaming = this.options.length - 1; },
    copyOption(i) {
      const src = this.options[i];
      this.options.splice(i + 1, 0, { id: null, name: src.name + ' (bản sao)', colors: src.colors.map(c => ({ ...c, id: null, sku: '', is_default: false })) });
    },
    removeOption(i) { if (this.options.length > 1 || confirm('Xoá phiên bản cuối cùng?')) this.options.splice(i, 1); },
    addColor(o) { o.colors.push(this.blankColor()); },
    removeColor(o, j) { o.colors.splice(j, 1); },
    setDefault(c) { this.options.forEach(o => o.colors.forEach(x => x.is_default = x === c)); },
    money(v) { return v === '' || v === null ? '' : String(v).replace(/\D/g, '').replace(/\B(?=(\d{3})+(?!\d))/g, '.'); },
    unmoney(v) { return v.replace(/\D/g, ''); },
  }));

  // Mẫu thông số kỹ thuật của danh mục: [{group, fields: [{name, filter}]}]
  Alpine.data('specTemplate', (groups) => ({
    ...sortableMixin,
    groups, dragGroup: null,
    get json() { return JSON.stringify(this.groups.filter(g => g.group.trim()).map(g => ({ group: g.group.trim(), fields: g.fields.filter(f => f.name.trim()).map(f => ({ name: f.name.trim(), filter: !!f.filter })) }))); },
    addGroup() { this.groups.push({ group: '', fields: [{ name: '', filter: false }] }); },
    addField(g) { g.fields.push({ name: '', filter: false }); },
  }));

  // Danh sách ảnh sản phẩm có kéo thả sắp xếp: ids ghi vào input ẩn "image_order".
  Alpine.data('imageGallery', (images) => ({
    ...sortableMixin,
    images, previews: [],
    get order() { return this.images.filter(i => !i.remove).map(i => i.id).join(','); },
    pick(event) { this.previews = Array.from(event.target.files).map(f => URL.createObjectURL(f)); },
  }));

  // Chọn nhiều ảnh có xem trước và xóa từng ảnh: <div x-data="imagePicker(5)"> + <input type="file" x-ref="input">
  Alpine.data('imagePicker', (max = 5) => ({
    max, files: [], error: '',
    add(event) {
      const picked = Array.from(event.target.files).filter(f => f.type.startsWith('image/'));
      this.error = this.files.length + picked.length > this.max ? `Tối đa ${this.max} ảnh.` : '';
      this.files = this.files.concat(picked.map(f => ({ file: f, url: URL.createObjectURL(f) }))).slice(0, this.max);
      this.sync();
    },
    remove(i) { URL.revokeObjectURL(this.files[i].url); this.files.splice(i, 1); this.sync(); },
    sync() {
      const dt = new DataTransfer();
      this.files.forEach(f => dt.items.add(f.file));
      this.$refs.input.files = dt.files;
    },
  }));

  // Chấm sao: <div x-data="ratingInput(0)"> với input hidden x-model="value"
  Alpine.data('ratingInput', (value = 0) => ({
    value, hover: 0,
    labels: ['', 'Rất tệ', 'Tệ', 'Bình thường', 'Tốt', 'Tuyệt vời'],
    get shown() { return this.hover || this.value; },
  }));

  // ---- Email marketing ----
  const clone = (o) => JSON.parse(JSON.stringify(o));

  // Danh sách bố cục ở trang soạn chiến dịch: đổi thứ tự, xoá, thêm khối; gửi về server qua input blocks.
  Alpine.data('layoutList', (rows, defaults) => ({
    ...sortableMixin,
    rows, defaults,
    get json() { return JSON.stringify(this.rows.map(r => r.block)); },
    add(type, label) { this.rows.push({ block: clone(this.defaults[type]), label, summary: 'Mới thêm · sửa trong trình dựng' }); },
    remove(i) { this.rows.splice(i, 1); },
  }));

  // Trình dựng email kéo thả: khung giữa do server dựng (giống email thật), bảng phải sửa thuộc tính khối đang chọn.
  Alpine.data('emailBuilder', (cfg) => ({
    blocks: cfg.blocks, accent: cfg.accent, defaults: cfg.defaults, products: cfg.products, coupons: cfg.coupons,
    sel: cfg.sel === '' ? null : Number(cfg.sel), device: 'desktop', history: [], dropAt: null, dropY: 0,
    productQuery: '', loading: false, uploadError: '', dirty: false,
    snapshot() { return JSON.stringify({ b: this.blocks, a: this.accent }); },
    init() {
      this._last = this.snapshot();
      this.render();
      this.$watch('blocks', () => this.changed());
      this.$watch('accent', () => this.changed());
      window.addEventListener('beforeunload', (e) => { if (this.dirty) { e.preventDefault(); e.returnValue = ''; } });
    },
    changed() {
      const now = this.snapshot();
      if (now === this._last) return;
      this.history.push(this._last);
      if (this.history.length > 50) this.history.shift();
      this._last = now; this.dirty = true;
      clearTimeout(this._t); this._t = setTimeout(() => this.render(), 250);
    },
    undo() {
      const prev = this.history.pop();
      if (!prev) return;
      const s = JSON.parse(prev);
      this._last = prev; this.blocks = s.b; this.accent = s.a;
      if (this.sel !== null && this.sel >= this.blocks.length) this.sel = null;
      this.render();
    },
    async render() {
      this.loading = true;
      const body = new FormData();
      body.append('blocks', JSON.stringify(this.blocks)); body.append('accent', this.accent);
      body.append('csrfmiddlewaretoken', cfg.csrf);
      const res = await fetch(cfg.renderUrl, { method: 'POST', body, headers: { 'X-CSRFToken': cfg.csrf } });
      if (res.ok) this.$refs.canvas.innerHTML = await res.text();
      this.loading = false;
    },
    get current() { return this.sel === null ? null : this.blocks[this.sel]; },
    label(type) { return cfg.labels[type] || type; },
    insert(type, at = null) {
      const b = clone(this.defaults[type]);
      const i = at === null ? this.blocks.length : at;
      this.blocks.splice(i, 0, b); this.sel = i;
    },
    moveBlock(i, d) {
      const j = i + d;
      if (j < 0 || j >= this.blocks.length) return;
      const [b] = this.blocks.splice(i, 1); this.blocks.splice(j, 0, b); this.sel = j;
    },
    dupBlock(i) { this.blocks.splice(i + 1, 0, clone(this.blocks[i])); this.sel = i + 1; },
    removeBlock(i) { this.blocks.splice(i, 1); this.sel = null; },
    // Kéo từ bảng trái (type mới) hoặc kéo khối có sẵn trong email (move)
    dragNew(e, type) { e.dataTransfer.setData('text/plain', 'new:' + type); e.dataTransfer.effectAllowed = 'copy'; },
    dragExisting(e) {
      const el = e.target.closest && e.target.closest('[data-block]');
      if (!el) return;
      e.dataTransfer.setData('text/plain', 'move:' + el.dataset.block);
    },
    over(e) {
      const els = [...this.$refs.canvas.querySelectorAll('[data-block]')];
      const box = this.$refs.wrap.getBoundingClientRect();
      let at = els.length, y = els.length ? els[els.length - 1].getBoundingClientRect().bottom : box.top + 60;
      for (let k = 0; k < els.length; k++) {
        const r = els[k].getBoundingClientRect();
        if (e.clientY < r.top + r.height / 2) { at = k; y = r.top; break; }
      }
      this.dropAt = at; this.dropY = y - box.top + this.$refs.wrap.scrollTop;
    },
    drop(e) {
      const data = e.dataTransfer.getData('text/plain') || '';
      const at = this.dropAt ?? this.blocks.length;
      this.dropAt = null;
      if (data.startsWith('new:')) this.insert(data.slice(4), at);
      else if (data.startsWith('move:')) {
        const from = Number(data.slice(5));
        const [b] = this.blocks.splice(from, 1);
        const to = from < at ? at - 1 : at;
        this.blocks.splice(to, 0, b); this.sel = to;
      }
    },
    // Sản phẩm chọn tay
    get productResults() {
      const q = this.productQuery.trim().toLowerCase();
      const ids = (this.current && this.current.ids) || [];
      return this.products.filter(p => !ids.includes(p.id) && (!q || p.name.toLowerCase().includes(q))).slice(0, 8);
    },
    product(id) { return this.products.find(p => p.id === Number(id)) || { name: 'Sản phẩm đã ẩn', price: 0, compare: 0, stock: 0 }; },
    addProduct(p) { this.current.ids.push(p.id); this.productQuery = ''; },
    vnd(n) { return Number(n || 0).toLocaleString('vi-VN') + 'đ'; },
    async upload(e, field) {
      const file = e.target.files[0];
      if (!file) return;
      this.uploadError = '';
      const body = new FormData(); body.append('image', file);
      const res = await fetch(cfg.uploadUrl, { method: 'POST', body, headers: { 'X-CSRFToken': cfg.csrf } });
      const data = await res.json();
      if (res.ok) this.current[field] = data.url; else this.uploadError = data.error || 'Không tải được ảnh.';
      e.target.value = '';
    },
    get json() { return JSON.stringify(this.blocks); },
  }));
});
