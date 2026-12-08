import { getJSON } from "https://cdn.jsdelivr.net/gh/crootjs/lib@0.0.40/api.min.js";
import { setInner, setInnerText } from "https://cdn.jsdelivr.net/gh/crootjs/lib@0.0.40/element.min.js";

const REPO = "VMT-Project/vector-map-tile-android";
const KUNINGAN_CENTER = [108.4765, -6.9827]; // [lon, lat]
const KUNINGAN_BOUNDS = [
  [108.455, -7.000],
  [108.500, -6.965],
];

// 1. Integrasi Croot.js untuk mengambil informasi release APK terbaru dari GitHub Releases
const sizeOf = (assets, ext) => assets?.find(a => a.name.endsWith("." + ext))?.size;
const apkUrlOf = (assets) => assets?.find(a => a.name.endsWith(".apk"))?.browser_download_url;
const megabytes = bytes => (bytes / 1048576).toFixed(2) + " MB";

const { status, data } = await getJSON(`https://api.github.com/repos/${REPO}/releases/latest`, null, {
  cache: {
    key: "vmtLatestRelease",
    ttl: 3600,
    staleIfError: true,
    select: release => ({
      tag: release.tag_name,
      publishedAt: release.published_at,
      apkSize: sizeOf(release.assets, "apk"),
      apkUrl: apkUrlOf(release.assets),
    }),
  },
});

if (status === 200 && data) {
  const date = new Date(data.publishedAt).toLocaleDateString("id-ID", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
  setInnerText("dl-version", `${data.tag} · ${date}`);
  setInnerText("hero-release-meta", `Rilis terbaru: ${data.tag} (${date})`);

  if (data.apkSize) {
    setInnerText("dl-apk-info", `Android APK (Debug-signed) · ${megabytes(data.apkSize)}`);
  }
  if (data.apkUrl) {
    const dlBtn = document.getElementById("dl-apk-btn");
    const heroBtn = document.getElementById("btn-hero-download");
    if (dlBtn) dlBtn.href = data.apkUrl;
    if (heroBtn) heroBtn.href = data.apkUrl;
  }
} else {
  setInner(
    "dl-version",
    `<a href="https://github.com/${REPO}/releases" target="_blank" rel="noopener">Lihat halaman GitHub Releases</a>`
  );
  setInnerText("hero-release-meta", "APK tersedia melalui halaman GitHub Releases.");
}

// 2. Preview Peta Interaktif menggunakan MapLibre GL JS + Raster Tiles lokal (tiles/{z}/{x}/{y}.png)
const tileBaseUrl = new URL("./tiles/", window.location.href).href + "{z}/{x}/{y}.png";

if (window.maplibregl) {
  const map = new window.maplibregl.Map({
    container: "map-preview",
    style: {
      version: 8,
      sources: {
        "vmt-kuningan": {
          type: "raster",
          tiles: [tileBaseUrl],
          tileSize: 256,
          minzoom: 13,
          maxzoom: 16,
          bounds: [108.455, -7.000, 108.500, -6.965],
          attribution: "© OpenStreetMap contributors (ODbL)",
        },
      },
      layers: [
        {
          id: "vmt-kuningan-layer",
          type: "raster",
          source: "vmt-kuningan",
        },
      ],
    },
    center: KUNINGAN_CENTER,
    zoom: 14.5,
    minZoom: 13,
    maxZoom: 16.5,
    maxBounds: KUNINGAN_BOUNDS,
  });

  map.addControl(new window.maplibregl.NavigationControl(), "top-right");

  new window.maplibregl.Marker({ color: "#1b5e20" })
    .setLngLat(KUNINGAN_CENTER)
    .setPopup(
      new window.maplibregl.Popup({ offset: 20 }).setHTML(
        "<strong>Alun-Alun &amp; Taman Kota Kuningan</strong><br>Masjid Agung Syiarul Islam"
      )
    )
    .addTo(map);

  map.on("zoomend", () => {
    setInnerText(
      "map-zoom-label",
      `Zoom: ${map.getZoom().toFixed(1)} · Pusat: -6.9827, 108.4765`
    );
  });

  const recenterBtn = document.getElementById("btn-recenter-web");
  if (recenterBtn) {
    recenterBtn.addEventListener("click", () => {
      map.flyTo({ center: KUNINGAN_CENTER, zoom: 14.5 });
    });
  }
}
