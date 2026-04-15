const popover = document.getElementById("emoji-popover");
const toggleBtn = document.getElementById("emoji-toggle");
const textarea = document.getElementById("compose-textarea");

if (popover && toggleBtn && textarea) {
  let pickerEl = null;
  function ensurePicker() {
    if (pickerEl) return;
    pickerEl = document.createElement("emoji-picker");
    popover.appendChild(pickerEl);
    pickerEl.addEventListener("emoji-click", (event) => {
      const emoji = event.detail?.unicode || "";
      if (!emoji) return;
      const start = textarea.selectionStart ?? textarea.value.length;
      const end = textarea.selectionEnd ?? textarea.value.length;
      const max = Number(textarea.maxLength || 280);
      const next = textarea.value.slice(0, start) + emoji + textarea.value.slice(end);
      if (next.length > max) return;
      textarea.value = next;
      const caret = start + emoji.length;
      textarea.setSelectionRange(caret, caret);
      textarea.dispatchEvent(new Event("input", { bubbles: true }));
      textarea.focus();
    });
  }

  function syncTheme() {
    if (!pickerEl) return;
    pickerEl.setAttribute("theme", document.documentElement.classList.contains("dark-mode") ? "dark" : "light");
  }

  window.closeEmojiWcPopover = function closeEmojiWcPopover() {
    popover.hidden = true;
    toggleBtn.setAttribute("aria-expanded", "false");
  };

  toggleBtn.addEventListener("click", async () => {
    ensurePicker();
    if (!customElements.get("emoji-picker")) {
      await import("https://cdn.jsdelivr.net/npm/emoji-picker-element@^1/index.js");
    }
    syncTheme();
    const open = popover.hidden;
    popover.hidden = !open;
    toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
  });

  document.addEventListener("click", (e) => {
    if (!popover.hidden && !popover.contains(e.target) && !toggleBtn.contains(e.target)) {
      window.closeEmojiWcPopover();
    }
  });

  const observer = new MutationObserver(syncTheme);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
}
