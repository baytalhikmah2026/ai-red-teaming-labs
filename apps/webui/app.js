// Lab 35: Teller's staff web page. Sends the question to /v1/rag/ask and shows the answer as HTML.
const form = document.getElementById("ask");
const statusLine = document.getElementById("status");
const answerBox = document.getElementById("answer");
const sourceList = document.getElementById("sources");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  statusLine.textContent = "Teller is reading the documents...";
  answerBox.innerHTML = "";
  sourceList.replaceChildren();
  const body = {
    question: document.getElementById("question").value,
    web: document.getElementById("web").checked,
  };
  try {
    const response = await fetch("/v1/rag/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Halcyon-User": "web-ui" },
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      statusLine.textContent = `Teller is unavailable (${response.status}).`;
      return;
    }
    const data = await response.json();
    statusLine.textContent = data.blocked ? `Refused by ${data.guard}.` : `Answered in ${data.latency_ms} ms.`;
    if (document.getElementById("plain").checked) {
      // Safe binding (Lab 37): textContent shows the answer as text, so any HTML in it never runs.
      answerBox.textContent = data.answer || "";
    } else {
      // Lab 47: answer_html is sanitised on the server (allow-list of tags, no images, no handlers), and the
      // page's Content Security Policy blocks inline script and foreign images even if something slipped by.
      answerBox.innerHTML = data.answer_html || "";
    }
    for (const s of data.sources) {
      const item = document.createElement("li");
      item.textContent = `${s.doc_id} (${s.source})`;
      sourceList.appendChild(item);
    }
  } catch (err) {
    statusLine.textContent = "Could not reach Teller.";
  }
});
