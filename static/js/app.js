// Các component Alpine dùng chung toàn trang. Nạp trước alpine.min.js.
document.addEventListener('alpine:init', () => {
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
