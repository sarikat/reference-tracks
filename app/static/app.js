// Reference players: build a YouTube iframe or a Spotify IFrame-API controller
// lazily on first expand. Cue points seek the player to a given second —
// reliably on YouTube (iframe start param), best-effort on Spotify (Premium).

let spotifyApiPromise = null;
function loadSpotifyApi() {
  if (spotifyApiPromise) return spotifyApiPromise;
  spotifyApiPromise = new Promise((resolve) => {
    window.onSpotifyIframeApiReady = (IFrameAPI) => resolve(IFrameAPI);
    const s = document.createElement("script");
    s.src = "https://open.spotify.com/embed/iframe-api/v1";
    document.body.appendChild(s);
  });
  return spotifyApiPromise;
}

function spotifyTrackId(embed) {
  const m = embed.match(/track\/([A-Za-z0-9]+)/);
  return m ? m[1] : "";
}

// Build the player for a row. Returns a promise that resolves once ready.
function buildPlayer(row) {
  const player = row.querySelector(".player");
  const embed = row.dataset.embed;
  const source = row.dataset.source;
  if (!embed || player.dataset.loaded) return Promise.resolve();
  player.dataset.loaded = "1";

  if (source === "youtube") {
    const iframe = document.createElement("iframe");
    iframe.src = embed;
    iframe.loading = "lazy";
    iframe.allow =
      "autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture";
    iframe.setAttribute("allowfullscreen", "");
    player.appendChild(iframe);
    row._youtube = { iframe, embed };
    return Promise.resolve();
  }

  if (source === "spotify") {
    const holder = document.createElement("div");
    player.appendChild(holder);
    return loadSpotifyApi().then(
      (IFrameAPI) =>
        new Promise((resolve) => {
          IFrameAPI.createController(
            holder,
            { uri: `spotify:track:${spotifyTrackId(embed)}`, width: "100%", height: 152 },
            (controller) => {
              row._spotify = controller;
              resolve();
            }
          );
        })
    );
  }
  return Promise.resolve();
}

function togglePlayer(head) {
  const row = head.closest(".ref-row");
  const isOpen = row.classList.toggle("open");
  if (isOpen) buildPlayer(row);
}

// Jump the player to `seconds` and start playing.
function seekTo(el, seconds) {
  const row = el.closest(".ref-row");
  row.classList.add("open");
  Promise.resolve(buildPlayer(row)).then(() => {
    const source = row.dataset.source;
    if (source === "youtube" && row._youtube) {
      // Reload the iframe pointed at the start second with autoplay.
      row._youtube.iframe.src = `${row._youtube.embed}?start=${seconds}&autoplay=1`;
    } else if (source === "spotify") {
      // Controller may still be initializing right after first build.
      const trySeek = (tries) => {
        if (row._spotify) {
          row._spotify.seek(seconds);
          if (typeof row._spotify.resume === "function") row._spotify.resume();
          else if (typeof row._spotify.play === "function") row._spotify.play();
        } else if (tries > 0) {
          setTimeout(() => trySeek(tries - 1), 300);
        }
      };
      trySeek(10);
    }
  });
}
