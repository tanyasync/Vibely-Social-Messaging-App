/* Progressive enhancement: every form also works with JavaScript turned off. */
(() => {
  "use strict";

  document.querySelectorAll(".toast").forEach((el) => bootstrap.Toast.getOrCreateInstance(el).show());

  // Character counters
  document.querySelectorAll("[data-counter]").forEach((field) => {
    const form = field.closest("form");
    let output = form.querySelector("[data-counter-output]");
    if (!output) {
      output = document.createElement("div");
      output.className = "form-text text-end";
      field.after(output);
    }
    const update = () => { output.textContent = `${field.value.length}/${field.dataset.counter}`; };
    field.addEventListener("input", update);
    update();
  });

  // Post image preview
  document.querySelectorAll("[data-composer]").forEach((form) => {
    const input = form.querySelector('input[type="file"]');
    const preview = form.querySelector("[data-preview]");
    const image = preview.querySelector("img");
    const clear = () => {
      input.value = "";
      if (image.src) URL.revokeObjectURL(image.src);
      image.removeAttribute("src");
      preview.classList.add("d-none");
    };
    input.addEventListener("change", () => {
      const file = input.files[0];
      if (!file) return clear();
      if (file.size > 5 * 1024 * 1024) {
        alert("Image must be 5 MB or smaller.");
        return clear();
      }
      image.src = URL.createObjectURL(file);
      preview.classList.remove("d-none");
    });
    form.querySelector("[data-clear-image]").addEventListener("click", clear);
  });

  // Like / unlike without reloading
  document.querySelectorAll("form[data-like]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const button = form.querySelector("button");
      if (button.dataset.busy) return;
      button.dataset.busy = "1";
      try {
        // getAttribute: the input named "action" shadows form.action
        const response = await fetch(form.getAttribute("action"), {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        const isJson = response.headers.get("content-type")?.includes("application/json");
        if (!response.ok || !isJson) throw new Error("Like failed");
        const data = await response.json();
        form.querySelector('input[name="action"]').value = data.liked ? "unlike" : "like";
        button.classList.toggle("is-liked", data.liked);
        button.setAttribute("aria-pressed", String(data.liked));
        button.querySelector("i").className = data.liked ? "bi bi-heart-fill" : "bi bi-heart";
        button.querySelector("[data-count]").textContent = data.count;
      } catch {
        form.submit(); // fall back to a normal request (e.g. session expired)
      } finally {
        delete button.dataset.busy;
      }
    });
  });

  // Confirm before destructive actions
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  // Stop double submissions
  document.querySelectorAll('form[method="post"]:not([data-like])').forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (event.defaultPrevented) return;
      if (form.dataset.sent) event.preventDefault();
      form.dataset.sent = "1";
    });
  });
  window.addEventListener("pageshow", () => {
    document.querySelectorAll("form[data-sent]").forEach((form) => delete form.dataset.sent);
  });

  // Profile picture preview
  const avatarInput = document.querySelector('input[type="file"][name="avatar"]');
  avatarInput?.addEventListener("change", () => {
    const file = avatarInput.files[0];
    if (!file) return;
    const image = document.createElement("img");
    image.className = "avatar";
    image.alt = "";
    image.style.setProperty("--size", "76px");
    image.src = URL.createObjectURL(file);
    document.querySelector("[data-avatar-preview]").replaceChildren(image);
  });
})();
