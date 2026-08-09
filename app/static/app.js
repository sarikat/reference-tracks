// Expand a reference row to reveal its embedded player.
// The iframe src is set lazily on first open so players don't all load at once.
function togglePlayer(head) {
  const row = head.closest(".ref-row");
  const player = row.querySelector(".player");
  const embed = row.dataset.embed;
  const isOpen = row.classList.toggle("open");

  if (isOpen && !player.dataset.loaded && embed) {
    const iframe = document.createElement("iframe");
    iframe.src = embed;
    iframe.loading = "lazy";
    iframe.allow =
      "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
    iframe.setAttribute("allowfullscreen", "");
    player.appendChild(iframe);
    player.dataset.loaded = "1";
  }
}
