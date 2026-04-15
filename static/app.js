const html = document.documentElement;
const themeToggle = document.getElementById("theme-toggle");
const menuToggle = document.getElementById("menu-toggle");
const sidebarBackdrop = document.getElementById("sidebar-backdrop");

function closeSidebar() {
  document.body.classList.remove("sidebar-open");
  if (menuToggle) menuToggle.setAttribute("aria-expanded", "false");
  if (sidebarBackdrop) sidebarBackdrop.hidden = true;
}

if (menuToggle) {
  menuToggle.addEventListener("click", () => {
    const willOpen = !document.body.classList.contains("sidebar-open");
    document.body.classList.toggle("sidebar-open", willOpen);
    menuToggle.setAttribute("aria-expanded", willOpen ? "true" : "false");
    if (sidebarBackdrop) sidebarBackdrop.hidden = !willOpen;
  });
}

if (sidebarBackdrop) {
  sidebarBackdrop.addEventListener("click", closeSidebar);
}
if (themeToggle) {
  themeToggle.addEventListener("click", () => {
    html.classList.toggle("dark-mode");
    localStorage.setItem("minisocial-theme", html.classList.contains("dark-mode") ? "dark" : "light");
  });
}

(function showNativeDialogsFromFlash() {
  document.querySelectorAll(".flash").forEach((el) => {
    const text = el.textContent.trim();
    const shouldAlert =
      text.includes("Пост удален")
      || text.includes("Такой пользователь уже существует");
    if (!shouldAlert) return;
    window.alert(text);
    el.remove();
    const flashes = document.querySelector(".flashes");
    if (flashes && !flashes.querySelector(".flash")) flashes.remove();
  });
})();

const composeModal = document.getElementById("compose-modal");
const openComposeBtn = document.getElementById("open-compose");
const closeComposeBtn = document.getElementById("close-compose");
const composeTextarea = document.getElementById("compose-textarea");
const composeCounter = document.getElementById("compose-counter");
const createPostForm = document.getElementById("create-post-form");
const MAX_IMAGES_PER_POST = 4;
const MAX_POST_IMAGE_BYTES = 300 * 1024;
let composeGallery = [];

function isPixelEditorOpen() {
  return document.body.classList.contains("pixel-editor-open");
}

function closeComposeModal() {
  if (!composeModal) return;
  composeModal.hidden = true;
  if (openComposeBtn) openComposeBtn.setAttribute("aria-expanded", "false");
}

function updateCounterAndHeight() {
  if (!composeTextarea || !composeCounter) return;
  const len = composeTextarea.value.length;
  const max = Number(composeTextarea.maxLength || 280);
  composeCounter.textContent = `${len} / ${max}`;
  composeCounter.classList.toggle("limit-warning", len >= max - 20 && len < max);
  composeCounter.classList.toggle("limit-hit", len >= max);
  composeTextarea.style.height = "auto";
  const maxPx = Math.floor(window.innerHeight * 0.5);
  composeTextarea.style.height = `${Math.min(composeTextarea.scrollHeight, maxPx)}px`;
  composeTextarea.style.overflowY = composeTextarea.scrollHeight > maxPx ? "auto" : "hidden";
}

function updateSourceButtonsState() {
  const disable = composeGallery.length >= MAX_IMAGES_PER_POST;
  [document.getElementById("add-file"), document.getElementById("add-url"), document.getElementById("draw-image")].forEach((btn) => {
    if (btn) btn.disabled = disable;
  });
}

function renderComposeGallery() {
  const builder = document.getElementById("gallery-builder");
  if (!builder) return;
  builder.innerHTML = "";
  composeGallery.forEach((item, idx) => {
    const row = document.createElement("div");
    row.className = "gallery-item";
    if (item.kind === "url") {
      row.innerHTML = `<span>URL: ${item.url}</span><img src="${item.url}" alt="preview" style="width:48px;height:48px;object-fit:cover;border-radius:6px;" referrerpolicy="no-referrer"><button type="button" data-remove-index="${idx}">Удалить</button>`;
    } else {
      row.innerHTML = `<span>FILE: ${item.file.name}</span><button type="button" data-remove-index="${idx}">Удалить</button>`;
    }
    builder.appendChild(row);
  });
  updateSourceButtonsState();
}

function normalizeImageUrl(value) {
  const raw = String(value || "").trim();
  if (!raw) return null;
  const withScheme = /^https?:\/\//i.test(raw) ? raw : `https://${raw}`;
  try {
    const u = new URL(withScheme);
    if (!["http:", "https:"].includes(u.protocol) || !u.hostname) return null;
    if (withScheme.length > 1024) return null;
    return withScheme;
  } catch (_) {
    return null;
  }
}

function clearComposeDraft() {
  composeGallery = [];
  renderComposeGallery();
  if (window.closeEmojiWcPopover) window.closeEmojiWcPopover();
}

if (openComposeBtn && composeModal) {
  openComposeBtn.addEventListener("click", () => {
    composeModal.hidden = false;
    openComposeBtn.setAttribute("aria-expanded", "true");
    clearComposeDraft();
    if (composeTextarea) {
      composeTextarea.focus();
      updateCounterAndHeight();
    }
  });
}

if (closeComposeBtn) closeComposeBtn.addEventListener("click", closeComposeModal);
document.querySelectorAll("[data-close-compose]").forEach((el) => el.addEventListener("click", closeComposeModal));

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (!composeModal?.hidden && !isPixelEditorOpen()) closeComposeModal();
    if (!lightbox?.hidden) closeLightbox();
  }
});

document.querySelectorAll(".confirm-form").forEach((form) => {
  form.addEventListener("submit", (e) => {
    if (!window.confirm("Подтвердите действие")) e.preventDefault();
  });
});

document.querySelectorAll(".like-form").forEach((form) => {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const postId = form.dataset.postId;
    const button = form.querySelector("button");
    const label = form.querySelector(".label");
    const count = form.querySelector(".count");
    if (!button || !label || !count) return form.submit();
    button.disabled = true;
    try {
      const response = await fetch(`/api/posts/${postId}/like`, { method: "POST" });
      if (!response.ok) {
        button.disabled = false;
        return form.submit();
      }
      const data = await response.json();
      if (data.ok) {
        count.textContent = String(data.likes);
        label.textContent = data.liked ? "Liked" : "Like";
      }
    } catch (_) {
      button.disabled = false;
      form.submit();
      return;
    }
    button.disabled = false;
  });
});

const addUrlBtn = document.getElementById("add-url");
const addFileBtn = document.getElementById("add-file");
const drawImageBtn = document.getElementById("draw-image");
const filePicker = document.getElementById("file-picker");

function addUrlField() {
  if (composeGallery.length >= MAX_IMAGES_PER_POST) return;
  const value = window.prompt("Введите URL изображения (http/https):", "https://");
  if (!value) return;
  const normalized = normalizeImageUrl(value);
  if (!normalized) {
    window.alert("Некорректный URL.");
    return;
  }
  composeGallery.push({ kind: "url", url: normalized });
  renderComposeGallery();
}

function addFileField(file) {
  if (composeGallery.length >= MAX_IMAGES_PER_POST || !file) return;
  if (file.size > MAX_POST_IMAGE_BYTES) {
    window.alert("Файл больше 300 KB.");
    return;
  }
  composeGallery.push({ kind: "file", file });
  renderComposeGallery();
}

if (addUrlBtn) addUrlBtn.addEventListener("click", addUrlField);
if (addFileBtn && filePicker) {
  addFileBtn.addEventListener("click", () => filePicker.click());
  filePicker.addEventListener("change", () => {
    addFileField(filePicker.files[0]);
    filePicker.value = "";
  });
}
if (drawImageBtn) {
  drawImageBtn.addEventListener("click", () => {
    if (window.openPixelEditor) window.openPixelEditor({ target: "compose" });
  });
}

document.addEventListener("click", (e) => {
  const removeBtn = e.target.closest("[data-remove-index]");
  if (removeBtn) {
    const idx = Number(removeBtn.getAttribute("data-remove-index"));
    composeGallery = composeGallery.filter((_, i) => i !== idx);
    renderComposeGallery();
  }
});

if (composeTextarea) {
  composeTextarea.addEventListener("input", updateCounterAndHeight);
}

if (createPostForm) {
  createPostForm.addEventListener("submit", (e) => {
    if (!composeTextarea) return;
    const text = composeTextarea.value.trim();
    const max = Number(composeTextarea.maxLength || 280);
    if (text.length > max) {
      e.preventDefault();
      window.alert("Проверьте текст поста.");
      return;
    }
    if (!text && composeGallery.length === 0) {
      e.preventDefault();
      window.alert("Добавьте текст или хотя бы одно изображение.");
      return;
    }
    createPostForm.querySelectorAll(".dyn-field").forEach((el) => el.remove());
    const countInput = document.createElement("input");
    countInput.type = "hidden";
    countInput.className = "dyn-field";
    countInput.name = "gallery_count";
    countInput.value = String(composeGallery.length);
    createPostForm.appendChild(countInput);
    composeGallery.forEach((item, i) => {
      const kind = document.createElement("input");
      kind.type = "hidden";
      kind.className = "dyn-field";
      kind.name = `gallery_slot_${i}_kind`;
      kind.value = item.kind;
      createPostForm.appendChild(kind);
      if (item.kind === "url") {
        const url = document.createElement("input");
        url.type = "hidden";
        url.className = "dyn-field";
        url.name = `gallery_url_${i}`;
        url.value = item.url;
        createPostForm.appendChild(url);
      } else {
        const dt = new DataTransfer();
        dt.items.add(item.file);
        const fileInput = document.createElement("input");
        fileInput.type = "file";
        fileInput.className = "dyn-field";
        fileInput.name = `gallery_file_${i}`;
        fileInput.files = dt.files;
        fileInput.hidden = true;
        createPostForm.appendChild(fileInput);
      }
    });
  });
}

window.addComposeGalleryItem = function addComposeGalleryItem(file) {
  addFileField(file);
};

const lightbox = document.getElementById("lightbox");
const lightboxImage = document.getElementById("lightbox-image");
const lightboxCounter = document.getElementById("lightbox-counter");
const lightboxPrev = document.getElementById("lightbox-prev");
const lightboxNext = document.getElementById("lightbox-next");
let lightboxItems = [];
let lightboxIndex = 0;

function renderLightbox() {
  if (!lightboxImage || !lightboxItems.length) return;
  const item = lightboxItems[lightboxIndex];
  lightboxImage.src = item.src;
  lightboxImage.classList.toggle("pixelated", item.pixelated);
  if (lightboxCounter) {
    lightboxCounter.textContent = lightboxItems.length > 1 ? `${lightboxIndex + 1} / ${lightboxItems.length}` : "";
  }
}

function openLightbox(items, index) {
  if (!lightbox) return;
  lightboxItems = items;
  lightboxIndex = index;
  lightbox.hidden = false;
  document.body.style.overflow = "hidden";
  renderLightbox();
}

function closeLightbox() {
  if (!lightbox) return;
  lightbox.hidden = true;
  document.body.style.overflow = "";
}

document.querySelectorAll(".gallery").forEach((gallery) => {
  const thumbs = Array.from(gallery.querySelectorAll(".gallery-thumb"));
  thumbs.forEach((thumb, idx) => {
    thumb.addEventListener("click", () => {
      const items = thumbs.map((t) => ({ src: t.src, pixelated: t.classList.contains("pixelable") }));
      openLightbox(items, idx);
    });
  });
});

if (lightboxPrev) lightboxPrev.addEventListener("click", () => {
  if (!lightboxItems.length) return;
  lightboxIndex = (lightboxIndex - 1 + lightboxItems.length) % lightboxItems.length;
  renderLightbox();
});
if (lightboxNext) lightboxNext.addEventListener("click", () => {
  if (!lightboxItems.length) return;
  lightboxIndex = (lightboxIndex + 1) % lightboxItems.length;
  renderLightbox();
});
document.querySelectorAll("[data-lightbox-close]").forEach((el) => el.addEventListener("click", closeLightbox));
document.addEventListener("keydown", (e) => {
  if (lightbox?.hidden) return;
  if (e.key === "ArrowLeft") lightboxPrev?.click();
  if (e.key === "ArrowRight") lightboxNext?.click();
});

const registrationSwitch = document.getElementById("registration-switch");
const registrationAction = document.getElementById("registration-action");
const registrationForm = document.getElementById("registration-toggle-form");
if (registrationSwitch && registrationAction && registrationForm) {
  registrationSwitch.addEventListener("click", () => {
    const enabled = registrationSwitch.dataset.enabled === "1";
    registrationAction.value = enabled ? "off" : "on";
    registrationForm.submit();
  });
}
