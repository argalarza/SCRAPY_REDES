const API_BASE = "http://localhost:8000";

function setStatus(message, type = "neutral") {
  const statusBox = document.getElementById("status-box");
  statusBox.className = "status-box status-" + type;
  statusBox.textContent = message;
}

function formatNumber(value) {
  return new Intl.NumberFormat("es-EC").format(Number(value || 0));
}

function formatDate(value) {
  if (!value) return "Fecha no disponible";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleDateString("es-EC", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

function escapeHtml(text = "") {
  return String(text)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function updateKPIs(posts) {
  const totalPosts = posts.length;
  const totalLikes = posts.reduce((acc, p) => acc + Number(p.likes || 0), 0);
  const totalComments = posts.reduce((acc, p) => acc + Number(p.comments || 0), 0);
  const profileName = posts[0]?.profile_name || "-";

  document.getElementById("kpi-posts").textContent = formatNumber(totalPosts);
  document.getElementById("kpi-likes").textContent = formatNumber(totalLikes);
  document.getElementById("kpi-comments").textContent = formatNumber(totalComments);
  document.getElementById("kpi-profile").textContent = profileName;
}

function renderPosts(posts) {
  const postsContainer = document.getElementById("posts-container");
  const emptyState = document.getElementById("empty-state");

  postsContainer.innerHTML = "";

  if (!posts.length) {
    emptyState.style.display = "block";
    return;
  }

  emptyState.style.display = "none";

  posts.forEach((post) => {
    const card = document.createElement("article");
    card.className = "post-card";

    const mediaUrl = post.media_urls?.[0] || "";
    const caption =
      post.text && post.text !== "[caption_no_disponible]"
        ? post.text
        : "Caption no disponible.";
    const type = post.content_type || "post";
    const date = formatDate(post.published_at);
    const likes = formatNumber(post.likes ?? 0);
    const comments = formatNumber(post.comments ?? 0);
    const postUrl = post.post_url || "#";

    card.innerHTML = `
      ${
        mediaUrl
          ? `<img class="post-media" src="${mediaUrl}" alt="Publicación de Instagram" loading="lazy" />`
          : `<div class="post-media"></div>`
      }
      <div class="post-body">
        <div class="post-top">
          <span class="post-type">${escapeHtml(type)}</span>
          <span class="post-date">${escapeHtml(date)}</span>
        </div>
        <p class="post-caption">${escapeHtml(caption)}</p>
        <div class="post-meta">
          <span>❤️ ${likes}</span>
          <span>💬 ${comments}</span>
        </div>
        <a class="post-link" href="${postUrl}" target="_blank" rel="noopener noreferrer">
          Ver publicación
        </a>
      </div>
    `;

    postsContainer.appendChild(card);
  });
}

async function loadPosts() {
  const response = await fetch(`${API_BASE}/posts`);
  if (!response.ok) {
    throw new Error("No se pudieron cargar las publicaciones.");
  }

  const data = await response.json();
  const posts = data.posts || [];

  updateKPIs(posts);
  renderPosts(posts);

  return posts;
}

async function runCrawl(profileUrl, limit) {
  const response = await fetch(`${API_BASE}/crawl`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      profile_url: profileUrl,
      limit: Number(limit),
      headless: true,
      use_cookies: true
    })
  });

  const data = await response.json();

  if (!response.ok) {
    const detail =
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data, null, 2);
    throw new Error(detail);
  }

  return data;
}

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("crawl-form");
  const refreshBtn = document.getElementById("btn-refresh");

  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const profileUrl = document.getElementById("profile_url").value.trim();
    const limit = document.getElementById("limit").value.trim();

    setStatus("Ejecutando scraping. Esto puede tardar unos segundos...", "loading");

    try {
      const result = await runCrawl(profileUrl, limit);
      const posts = await loadPosts();
      setStatus(
        result.message || `Scraping completado. ${posts.length} publicaciones cargadas.`,
        "success"
      );
    } catch (error) {
      console.error(error);
      setStatus(`Error: ${error.message}`, "error");
    }
  });

  refreshBtn.addEventListener("click", async () => {
    setStatus("Recargando publicaciones guardadas...", "loading");

    try {
      const posts = await loadPosts();
      setStatus(`Se cargaron ${posts.length} publicaciones guardadas.`, "success");
    } catch (error) {
      console.error(error);
      setStatus(`Error al recargar: ${error.message}`, "error");
    }
  });

  loadPosts()
    .then((posts) => {
      if (posts.length) {
        setStatus(`Hay ${posts.length} publicaciones disponibles.`, "success");
      } else {
        setStatus("No hay publicaciones cargadas todavía.", "neutral");
      }
    })
    .catch(() => {
      setStatus("Backend no disponible o aún no hay datos.", "neutral");
    });
});