(function () {
  "use strict";

  var script = document.currentScript;
  var cfg = {
    api: (script && script.dataset.api) || "",
    color: (script && script.dataset.color) || "#4f46e5",
    title: (script && script.dataset.title) || "Ask a question",
  };


  if (script && script.src) {
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = script.src.replace(/widget\.js(\?.*)?$/, "widget.css");
    document.head.appendChild(link);
  }

  var els = {};

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function build() {
    var root = el("div", "faq-widget");
    root.style.setProperty("--faq-accent", cfg.color);

    var toggle = el("button", "faq-toggle");
    toggle.setAttribute("aria-label", "Open chat");
    toggle.innerHTML = "<span>💬</span>";
    toggle.addEventListener("click", togglePanel);

    var panel = el("div", "faq-panel");
    var header = el("div", "faq-header");
    header.appendChild(el("span", "faq-title", cfg.title));
    var close = el("button", "faq-close", "×");
    close.setAttribute("aria-label", "Close chat");
    close.addEventListener("click", togglePanel);
    header.appendChild(close);

    var messages = el("div", "faq-messages");
    var form = el("form", "faq-input");
    var input = el("input");
    input.type = "text";
    input.placeholder = "Type your question…";
    input.autocomplete = "off";
    var sendBtn = el("button", "faq-send", "Send");
    sendBtn.type = "submit";
    form.appendChild(input);
    form.appendChild(sendBtn);
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      ask(input.value);
    });

    panel.appendChild(header);
    panel.appendChild(messages);
    panel.appendChild(form);
    root.appendChild(panel);
    root.appendChild(toggle);
    document.body.appendChild(root);

    els = { root: root, panel: panel, messages: messages, input: input, toggle: toggle };
    addMessage("bot", "Hi! Ask me anything about the docs and I'll answer from them.");
  }

  function togglePanel() {
    var open = els.root.classList.toggle("faq-open");
    if (open) els.input.focus();
  }

  function addMessage(role, text, sources) {
    var wrap = el("div", "faq-msg faq-" + role);
    wrap.appendChild(el("div", "faq-bubble", text));
    if (sources && sources.length) {
      wrap.appendChild(el("div", "faq-sources", "Source: " + sources.join("; ")));
    }
    els.messages.appendChild(wrap);
    els.messages.scrollTop = els.messages.scrollHeight;
    return wrap;
  }

  function setTyping(on) {
    if (on) {
      els.typing = addMessage("bot", "…");
      els.typing.classList.add("faq-typing");
    } else if (els.typing) {
      els.typing.remove();
      els.typing = null;
    }
  }

  function ask(question) {
    question = (question || "").trim();
    if (!question || els.busy) return;
    if (!els.root.classList.contains("faq-open")) togglePanel();
    els.busy = true;
    els.input.value = "";
    addMessage("user", question);
    setTyping(true);

    fetch(cfg.api + "/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question }),
    })
      .then(function (r) {
        return r.json().then(function (data) {
          return { ok: r.ok, data: data };
        });
      })
      .then(function (res) {
        setTyping(false);
        if (res.ok) {
          addMessage("bot", res.data.answer, res.data.sources);
        } else {
          addMessage("bot", res.data.error || "Something went wrong. Please try again.");
        }
      })
      .catch(function () {
        setTyping(false);
        addMessage("bot", "Could not reach the server. Is the backend running?");
      })
      .finally(function () {
        els.busy = false;
        els.input.focus();
      });
  }

  function init() {
    build();

    window.FaqWidget = { ask: ask, open: function () { if (!els.root.classList.contains("faq-open")) togglePanel(); } };
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
