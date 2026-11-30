const API = "";
const tg = window.Telegram?.WebApp;
tg?.ready();
tg?.expand();
const headers = () => {
  const value = { "Content-Type": "application/json" };
  if (tg?.initData) value["X-Telegram-Init-Data"] = tg.initData;
  return value;
};

const categories = [
  ["web","⌕","Web"],["telegram","✈","Telegram"],["youtube","▶","YouTube"],["images","◫","Images"],
  ["videos","□","Videos"],["music","♫","Music"],["movies","▣","Movies"],["series","≡","Series"],["anime","◇","Anime"],["ai","✦","AI Search"]
];
const popular = ["Artificial intelligence","Uzbekistan news","Lo-fi music","Dune","Tokyo travel"];
let activeCategory = "auto";
let activeMovieCategory = "movies";
let activeChatId = null;

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[char]));
}

function showView(name) {
  document.querySelectorAll(".view").forEach(view => view.classList.remove("active"));
  document.querySelector(`#${name}-view`)?.classList.add("active");
  document.querySelectorAll(".bottom-nav button").forEach(button => button.classList.toggle("active", button.dataset.view === name));
  window.scrollTo({top:0,behavior:"smooth"});
  if (name === "history") loadHistory();
  if (name === "profile") loadProfile();
  if (name === "chat") loadChatHistory();
}

document.querySelectorAll("[data-view]").forEach(button => button.addEventListener("click", () => showView(button.dataset.view)));

document.getElementById("category-grid").innerHTML = categories.map(([key,icon,label]) =>
  `<button class="category-card" data-category="${key}"><span>${icon}</span><b>${label}</b></button>`).join("");
document.querySelectorAll(".category-card").forEach(button => button.addEventListener("click", () => {
  activeCategory = button.dataset.category;
  buildFilters();
  showView("search");
  const input = document.querySelector("#search-form input");
  input.focus();
}));
document.getElementById("popular-searches").innerHTML = popular.map(item => `<button class="chip">${esc(item)}</button>`).join("");
document.querySelectorAll(".chip").forEach(button => button.addEventListener("click", () => runSearch(button.textContent)));

function buildFilters() {
  document.getElementById("category-filters").innerHTML = ["auto",...categories.map(c=>c[0])].map(category =>
    `<button class="filter ${category === activeCategory ? "active" : ""}" data-category="${category}">${category === "ai" ? "AI" : category[0].toUpperCase()+category.slice(1)}</button>`).join("");
  document.querySelectorAll("#category-filters .filter").forEach(button => button.addEventListener("click", () => {
    activeCategory = button.dataset.category;
    buildFilters();
  }));
}
buildFilters();

async function runSearch(query) {
  if (!query?.trim()) return;
  showView("search");
  document.querySelector("#search-form input").value = query;
  const container = document.getElementById("results");
  container.innerHTML = '<div class="loading"></div>';
  document.getElementById("provider-status").textContent = "Searching real providers...";
  try {
    const response = await fetch(`${API}/api/search`, {method:"POST",headers:headers(),body:JSON.stringify({query,category:activeCategory,limit:20})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Search failed");
    document.getElementById("provider-status").textContent = data.statuses.map(item => `${item.category}: ${item.status}`).join(" · ");
    container.innerHTML = data.results.length ? data.results.map(renderResult).join("") : '<div class="result-card error-card">No live results. Check provider status or API configuration.</div>';
  } catch (error) {
    container.innerHTML = `<div class="result-card error-card">${esc(error.message)}</div>`;
  }
}

function renderResult(item) {
  const image = item.preview || item.thumbnail || item.poster || item.cover || item.profile_image;
  return `<article class="result-card"><a href="${esc(item.url || "#")}" target="_blank" rel="noopener noreferrer">
    ${image ? `<img src="${esc(image)}" alt="" loading="lazy">` : ""}
    <div class="result-content"><div class="result-meta">${esc(item.provider || item.category || "Source")}${item.year ? ` · ${esc(item.year)}` : ""}${item.rating ? ` · ★ ${esc(item.rating)}` : ""}</div>
    <h3>${esc(item.title || "Untitled")}</h3><p>${esc(item.description || item.artist || item.album || "")}</p></div>
  </a></article>`;
}

document.getElementById("hero-search").addEventListener("submit", event => {event.preventDefault();runSearch(new FormData(event.currentTarget).get("q"));});
document.getElementById("search-form").addEventListener("submit", event => {event.preventDefault();runSearch(new FormData(event.currentTarget).get("q"));});

async function loadHistory() {
  const container = document.getElementById("history-list");
  const response = await fetch(`${API}/api/history`, {headers:headers()});
  const data = await response.json();
  container.innerHTML = data.history?.length ? data.history.map(item =>
    `<button class="history-item" data-query="${esc(item.query)}"><b>${esc(item.query)}</b><span>${esc(item.category)} · ${item.result_count} results</span></button>`).join("") : '<div class="empty-state">No search history yet.</div>';
  container.querySelectorAll("[data-query]").forEach(item => item.addEventListener("click", () => runSearch(item.dataset.query)));
}

async function loadProfile() {
  const response = await fetch(`${API}/api/profile`, {headers:headers()});
  const data = await response.json();
  document.getElementById("profile-name").textContent = data.user?.display_name || data.user?.username || "Guest";
  document.getElementById("profile-stats").textContent = `${data.search_count || 0} searches`;
}

async function sendChat(message) {
  if (!message.trim()) return;
  const messages = document.getElementById("messages");
  messages.insertAdjacentHTML("beforeend", `<div class="message user">${esc(message)}</div><div class="message assistant">Thinking…</div>`);
  messages.scrollTop = messages.scrollHeight;
  const response = await fetch(`${API}/api/chat`, {method:"POST",headers:headers(),body:JSON.stringify({message,chat_id:activeChatId,language:"uz"})});
  const data = await response.json();
  const typing = messages.querySelector(".message.assistant:last-child");
  typing.textContent = response.ok ? data.response : (data.detail || "Chat failed");
  if (response.ok) {activeChatId = data.chat_id;loadChatHistory();}
  messages.scrollTop = messages.scrollHeight;
}

document.getElementById("chat-form").addEventListener("submit", event => {
  event.preventDefault();
  const textarea = event.currentTarget.message;
  sendChat(textarea.value);
  textarea.value = "";
});

let voiceRecorder = null;
let voiceChunks = [];

document.getElementById("mic-button").addEventListener("click", async () => {
  if (voiceRecorder && voiceRecorder.state === "recording") {
    voiceRecorder.stop();
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    alert("Voice recording is not supported by this browser.");
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    voiceChunks = [];
    voiceRecorder = new MediaRecorder(stream);
    voiceRecorder.ondataavailable = event => {
      if (event.data.size) voiceChunks.push(event.data);
    };
    voiceRecorder.onstop = async () => {
      stream.getTracks().forEach(track => track.stop());
      const blob = new Blob(voiceChunks, { type: "audio/webm" });
      const form = new FormData();
      form.append("file", blob, "voice.webm");
      try {
        const response = await fetch(`${API}/api/voice/transcribe`, {
          method: "POST",
          headers: tg?.initData ? {"X-Telegram-Init-Data": tg.initData} : {},
          body: form,
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Voice transcription failed");
        sendChat(data.text);
      } catch (error) {
        alert(error.message);
      }
    };
    voiceRecorder.start();
  } catch (error) {
    alert(error.message);
  }
});

document.getElementById("speak-button").addEventListener("click", async () => {
  const assistantMessages = document.querySelectorAll(".message.assistant");
  const text = assistantMessages.length ? assistantMessages[assistantMessages.length - 1].textContent : "";
  if (!text || text === "Thinking…") return;
  try {
    const response = await fetch(`${API}/api/voice/synthesize`, {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({ text }),
    });
    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.detail || "Speech synthesis failed");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    audio.onended = () => URL.revokeObjectURL(url);
    await audio.play();
  } catch (error) {
    alert(error.message);
  }
});

document.getElementById("new-chat").addEventListener("click", () => {
  activeChatId = null;
  document.getElementById("messages").innerHTML = '<div class="empty-state">Start a new conversation.</div>';
});

async function loadChatHistory() {
  const response = await fetch(`${API}/api/chat/history`, {headers:headers()});
  const data = await response.json();
  document.getElementById("chat-list").innerHTML = data.chats?.map(chat =>
    `<button class="chat-item ${chat.id === activeChatId ? "active" : ""}" data-chat-id="${chat.id}">${esc(chat.title)}</button>`).join("") || "";
  document.querySelectorAll(".chat-item").forEach(button => button.addEventListener("click", () => openChat(Number(button.dataset.chatId), data.chats)));
}

function openChat(id, chats) {
  activeChatId = id;
  const chat = chats.find(item => item.id === id);
  document.getElementById("messages").innerHTML = chat.messages.map(message =>
    `<div class="message ${message.role}">${esc(message.content)}</div>`).join("");
  loadChatHistory();
}

async function loadMedia(type, query) {
  const map = {music:"music",movies:"movies"};
  const categoryParam = type === "movies" ? `&category=${activeMovieCategory}` : "";
  const container = document.getElementById(type === "music" ? "music-results" : "movie-results");
  container.innerHTML = '<div class="loading"></div>';
  const response = await fetch(`${API}/api/${map[type]}?q=${encodeURIComponent(query)}${categoryParam}`, {headers:headers()});
  const data = await response.json();
  container.innerHTML = data.results?.length ? data.results.map(renderResult).join("") : '<div class="result-card error-card">No live results or provider disabled.</div>';
}
document.getElementById("music-form").addEventListener("submit", event => {event.preventDefault();loadMedia("music",new FormData(event.currentTarget).get("q"));});
document.getElementById("movies-form").addEventListener("submit", event => {event.preventDefault();loadMedia("movies",new FormData(event.currentTarget).get("q"));});
document.querySelectorAll("#movie-filters .filter").forEach(button => button.addEventListener("click", () => {
  document.querySelectorAll("#movie-filters .filter").forEach(item => item.classList.remove("active"));
  button.classList.add("active");activeMovieCategory = button.dataset.category;
  const q = document.querySelector("#movies-form input").value;
  if (q) loadMedia("movies",q);
}));
