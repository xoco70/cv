// Contact form: send to Formspree with fetch and show the result inline.
// Without JS the form still posts normally and Formspree shows its own page.
document.querySelectorAll("form.form").forEach((form) => {
  const status = form.querySelector(".form__status");
  const button = form.querySelector("button[type=submit]");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    status.className = "form__status";
    status.textContent = form.dataset.sending;
    button.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { Accept: "application/json" },
      });
      if (!res.ok) throw new Error(String(res.status));
      form.reset();
      status.textContent = form.dataset.ok;
      status.classList.add("is-ok");
    } catch (err) {
      status.textContent = form.dataset.err;
      status.classList.add("is-err");
    } finally {
      button.disabled = false;
    }
  });
});
