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
  Alpine.data('richEditor', (uploadUrl = '') => ({
    uploadUrl, linking: false, href: '', error: '',
    init() { this.$refs.area.innerHTML = this.$refs.field.value; },
    sync() { this.$refs.field.value = this.$refs.area.innerHTML; },
    cmd(name, value = null) { this.$refs.area.focus(); document.execCommand(name, false, value); this.sync(); },
    block(tag) { this.cmd('formatBlock', tag); },
    saveSel() { const s = window.getSelection(); this.range = s.rangeCount ? s.getRangeAt(0) : null; },
    restoreSel() { if (this.range) { const s = window.getSelection(); s.removeAllRanges(); s.addRange(this.range); } },
    openLink() { this.saveSel(); this.href = ''; this.linking = true; this.$nextTick(() => this.$refs.href.focus()); },
    applyLink() { this.linking = false; this.restoreSel(); if (this.href) this.cmd('createLink', this.href); },
    async upload(event) {
      const file = event.target.files[0];
      if (!file) return;
      const body = new FormData();
      body.append('image', file);
      const res = await fetch(this.uploadUrl, { method: 'POST', body, headers: { 'X-CSRFToken': JSON.parse(document.body.getAttribute('hx-headers'))['X-CSRFToken'] } });
      const data = await res.json();
      event.target.value = '';
      if (data.url) { this.restoreSel(); this.cmd('insertImage', data.url); } else { this.error = data.error || 'Không tải được ảnh'; }
    },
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
});
