(() => {
  const SIZE = 8;
  const SCALE = 32;
  const composeBuffer = Array.from({ length: SIZE }, () => Array.from({ length: SIZE }, () => "rgba(0,0,0,0)"));
  const avatarBuffer = Array.from({ length: SIZE }, () => Array.from({ length: SIZE }, () => "rgba(0,0,0,0)"));
  let targetMode = "compose";
  let isDrawing = false;
  let currentColor = "#000000";

  const modal = document.createElement("section");
  modal.hidden = true;
  modal.className = "modal";
  modal.innerHTML = `
    <div class="modal-backdrop" data-close-pixel></div>
    <div class="modal-dialog">
      <button type="button" data-close-pixel class="close-btn">×</button>
      <h3>Pixel editor 8x8</h3>
      <input type="color" id="pixel-color" value="#000000">
      <button type="button" id="pixel-eraser">Ластик</button>
      <button type="button" id="pixel-clear">Очистить</button>
      <button type="button" id="pixel-save">Save PNG</button>
      <canvas id="pixel-canvas" width="${SIZE * SCALE}" height="${SIZE * SCALE}" style="border:1px solid #aaa;image-rendering:pixelated;"></canvas>
    </div>
  `;
  document.body.appendChild(modal);
  const canvas = modal.querySelector("#pixel-canvas");
  const ctx = canvas.getContext("2d");
  const colorInput = modal.querySelector("#pixel-color");
  const eraserBtn = modal.querySelector("#pixel-eraser");
  const clearBtn = modal.querySelector("#pixel-clear");
  const saveBtn = modal.querySelector("#pixel-save");
  const avatarFileInput = document.querySelector("#avatar-upload-form input[name='avatar']");
  const avatarForm = document.getElementById("avatar-upload-form");

  function currentBuffer() {
    return targetMode === "avatar" ? avatarBuffer : composeBuffer;
  }

  function render() {
    const buffer = currentBuffer();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < SIZE; y += 1) {
      for (let x = 0; x < SIZE; x += 1) {
        const color = buffer[y][x];
        if (color !== "rgba(0,0,0,0)") {
          ctx.fillStyle = color;
          ctx.fillRect(x * SCALE, y * SCALE, SCALE, SCALE);
        }
        ctx.strokeStyle = "#d1d5db";
        ctx.strokeRect(x * SCALE, y * SCALE, SCALE, SCALE);
      }
    }
  }

  function paintFromEvent(e) {
    const rect = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - rect.left) / SCALE);
    const y = Math.floor((e.clientY - rect.top) / SCALE);
    if (x < 0 || y < 0 || x >= SIZE || y >= SIZE) return;
    currentBuffer()[y][x] = currentColor;
    render();
  }

  function close() {
    modal.hidden = true;
    document.body.classList.remove("pixel-editor-open");
  }

  modal.querySelectorAll("[data-close-pixel]").forEach((el) => el.addEventListener("click", close));
  colorInput.addEventListener("change", () => {
    currentColor = colorInput.value;
  });
  eraserBtn.addEventListener("click", () => {
    currentColor = "rgba(0,0,0,0)";
  });
  clearBtn.addEventListener("click", () => {
    const buffer = currentBuffer();
    for (let y = 0; y < SIZE; y += 1) {
      for (let x = 0; x < SIZE; x += 1) buffer[y][x] = "rgba(0,0,0,0)";
    }
    render();
  });

  canvas.addEventListener("pointerdown", (e) => {
    isDrawing = true;
    paintFromEvent(e);
  });
  canvas.addEventListener("pointermove", (e) => {
    if (isDrawing) paintFromEvent(e);
  });
  window.addEventListener("pointerup", () => {
    isDrawing = false;
  });

  saveBtn.addEventListener("click", () => {
    const out = document.createElement("canvas");
    out.width = SIZE;
    out.height = SIZE;
    const outCtx = out.getContext("2d");
    const buffer = currentBuffer();
    for (let y = 0; y < SIZE; y += 1) {
      for (let x = 0; x < SIZE; x += 1) {
        outCtx.fillStyle = buffer[y][x];
        outCtx.fillRect(x, y, 1, 1);
      }
    }
    out.toBlob((blob) => {
      if (!blob) return;
      const file = new File([blob], "pixel-8x8.png", { type: "image/png" });
      if (targetMode === "avatar" && avatarFileInput && avatarForm) {
        const dt = new DataTransfer();
        dt.items.add(file);
        avatarFileInput.files = dt.files;
        avatarForm.submit();
      } else if (window.addComposeGalleryItem) {
        window.addComposeGalleryItem(file);
      }
      close();
    }, "image/png");
  });

  window.openPixelEditor = function openPixelEditor({ target = "compose" } = {}) {
    targetMode = target;
    modal.hidden = false;
    document.body.classList.add("pixel-editor-open");
    render();
  };

  const openAvatarEditor = document.getElementById("open-avatar-editor");
  if (openAvatarEditor) {
    openAvatarEditor.addEventListener("click", () => window.openPixelEditor({ target: "avatar" }));
  }
})();
