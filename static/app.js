const chatLog = document.getElementById("chat-log");
const chatForm = document.getElementById("chat-form");
const questionInput = document.getElementById("question-input");
const sendBtn = document.getElementById("send-btn");
const msgTemplate = document.getElementById("msg-template");
const sampleContainer = document.getElementById("sample-questions");

function addMessage(role, heading, html) {
  const node = msgTemplate.content.firstElementChild.cloneNode(true);
  node.classList.add(role);
  node.querySelector(".message-head").textContent = heading;
  node.querySelector(".message-body").innerHTML = html;
  chatLog.appendChild(node);
  chatLog.scrollTop = chatLog.scrollHeight;
  return node;
}

function escapeHtml(text) {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function tableFromResponse(columns, rows, limit = 12) {
  if (!columns?.length) return "<p>No rows returned.</p>";
  const shown = rows.slice(0, limit);
  const header = `<tr>${columns.map((c) => `<th>${escapeHtml(String(c))}</th>`).join("")}</tr>`;
  const body = shown
    .map(
      (r) =>
        `<tr>${r
          .map((v) => `<td>${escapeHtml(v === null ? "NULL" : String(v))}</td>`)
          .join("")}</tr>`
    )
    .join("");
  const note = rows.length > limit ? `<p>Showing first ${limit} of ${rows.length} rows.</p>` : "";
  return `
    <div style="overflow:auto">
      <table style="width:100%;border-collapse:collapse">
        <thead>${header}</thead>
        <tbody>${body}</tbody>
      </table>
    </div>
    ${note}
  `;
}

async function loadSamples() {
  try {
    const res = await fetch("/sample-questions");
    const data = await res.json();
    const questions = data.questions || [];
    questions.forEach((q) => {
      const btn = document.createElement("button");
      btn.className = "sample-chip";
      btn.type = "button";
      btn.textContent = q;
      btn.addEventListener("click", () => {
        questionInput.value = q;
        questionInput.focus();
      });
      sampleContainer.appendChild(btn);
    });
  } catch (_e) {
    // Ignore and keep UI usable.
  }
}

async function askQuestion(question) {
  sendBtn.disabled = true;
  addMessage("user", "You", `<p>${escapeHtml(question)}</p>`);
  const thinking = addMessage("assistant", "Assistant", "<p>Thinking...</p>");

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      const detail = err.detail || "Unexpected server error";
      thinking.querySelector(".message-body").innerHTML = `<p>${escapeHtml(detail)}</p>`;
      return;
    }

    const data = await res.json();
    const sqlBlock = `<pre><code>${escapeHtml(data.sql_query || "")}</code></pre>`;
    const tableHtml = tableFromResponse(data.columns, data.rows);
    thinking.querySelector(".message-body").innerHTML = `
      <p><strong>${escapeHtml(data.message)}</strong></p>
      ${sqlBlock}
      ${tableHtml}
    `;

    if (data.chart && window.Plotly) {
      const chartBox = document.createElement("div");
      chartBox.className = "chart-box";
      chartBox.style.height = "320px";
      thinking.querySelector(".message-body").appendChild(chartBox);
      Plotly.newPlot(chartBox, data.chart.data || [], data.chart.layout || {}, {
        displayModeBar: false,
        responsive: true,
      });
    }
  } catch (_e) {
    thinking.querySelector(".message-body").innerHTML =
      "<p>Network error. Please make sure the API server is running.</p>";
  } finally {
    sendBtn.disabled = false;
  }
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question) return;
  questionInput.value = "";
  await askQuestion(question);
});

loadSamples();
addMessage(
  "assistant",
  "Assistant",
  "<p>Welcome. Ask any clinic analytics question in natural language.</p>"
);

