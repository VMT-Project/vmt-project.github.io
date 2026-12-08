#!/usr/bin/env python3
"""
Vector/Raster Map Tile Generator for VMT-Project (Kabupaten Kuningan).

Fetches OpenStreetMap vector data once via Overpass API (ODbL v1.0) and
self-renders 256x256 PNG tiles in Web Mercator (EPSG:3857) XYZ pyramid
structure: tiles/{z}/{x}/{y}.png for zoom levels 13-16.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

# Bounding box Kabupaten Kuningan (Alun-Alun Kuningan, Taman Kota, Masjid Agung Syiarul Islam)
BBOX = {
    "min_lon": 108.455,
    "min_lat": -7.000,
    "max_lon": 108.500,
    "max_lat": -6.965,
}
CENTER = {"lat": -6.9827, "lon": 108.4765}
ZOOM_LEVELS = [13, 14, 15, 16]
TILE_SIZE = 256

# Slightly padded bbox for Overpass fetch so boundary ways/polygons are complete
FETCH_BUFFER = 0.006
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "VMT-Project-TileGenerator/1.0 (+https://vmt-project.github.io)"


def deg2num(lat_deg: float, lon_deg: float, zoom: int) -> Tuple[int, int]:
    """Convert geographic coordinates (lat, lon) to XYZ tile indices."""
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return xtile, ytile


def latlon_to_world_px(lat_deg: float, lon_deg: float, zoom: int) -> Tuple[float, float]:
    """Project (lat, lon) to global Web Mercator pixel coordinates at given zoom."""
    lat_clamped = max(-85.05112878, min(85.05112878, lat_deg))
    siny = math.sin(math.radians(lat_clamped))
    siny = min(max(siny, -0.9999), 0.9999)
    scale = TILE_SIZE * (2.0 ** zoom)
    x = (lon_deg + 180.0) / 360.0 * scale
    y = (0.5 - math.log((1.0 + siny) / (1.0 - siny)) / (4.0 * math.pi)) * scale
    return x, y


def fetch_overpass_data(output_path: Path) -> dict:
    """Fetch OSM data once from Overpass API and save locally."""
    s = BBOX["min_lat"] - FETCH_BUFFER
    w = BBOX["min_lon"] - FETCH_BUFFER
    n = BBOX["max_lat"] + FETCH_BUFFER
    e = BBOX["max_lon"] + FETCH_BUFFER

    query = f"""[out:json][timeout:90];
(
  node({s},{w},{n},{e});
  way({s},{w},{n},{e});
  relation({s},{w},{n},{e});
);
out body;
>;
out skel qt;"""

    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(
        OVERPASS_URL,
        data=data,
        headers={"User-Agent": USER_AGENT},
        method="POST",
    )
    print(f"Fetching OSM extract from Overpass API for bbox ({s:.3f},{w:.3f},{n:.3f},{e:.3f})...")
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read().decode("utf-8")
    parsed = json.loads(raw)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(parsed, ensure_ascii=False), encoding="utf-8")
    print(f"Saved OSM extract to {output_path} ({output_path.stat().st_size / 1024:.1f} KB)")
    return parsed


def load_osm_data(data_path: Path, force_fetch: bool = False) -> dict:
    """Load cached OSM JSON or fetch if missing/forced."""
    if data_path.exists() and not force_fetch:
        print(f"Using cached OSM extract: {data_path}")
        return json.loads(data_path.read_text(encoding="utf-8"))
    return fetch_overpass_data(data_path)


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a clean sans-serif font with cross-platform fallback."""
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def load_bold_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a bold sans-serif font with cross-platform fallback."""
    candidates = [
        "C:/Windows/Fonts/seguisb.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return load_font(size)


class OsmFeatures:
    """Parsed OSM geometries organized into cartographic layers."""

    def __init__(self, osm_json: dict) -> None:
        self.nodes: Dict[int, Tuple[float, float]] = {}
        self.landuse_polys: List[Tuple[str, List[Tuple[float, float]]]] = []
        self.water_polys: List[List[Tuple[float, float]]] = []
        self.waterways: List[Tuple[int, List[Tuple[float, float]]]] = []
        self.buildings: List[Tuple[bool, List[Tuple[float, float]]]] = []
        self.roads: List[Tuple[str, List[Tuple[float, float]], str]] = []
        self.labels: List[Tuple[float, float, str, str]] = []  # (lat, lon, text, kind)

        ways_by_id: Dict[int, dict] = {}
        raw_nodes: List[dict] = []
        raw_ways: List[dict] = []
        raw_relations: List[dict] = []

        for el in osm_json.get("elements", []):
            etype = el.get("type")
            if etype == "node":
                self.nodes[el["id"]] = (el["lat"], el["lon"])
                raw_nodes.append(el)
            elif etype == "way":
                ways_by_id[el["id"]] = el
                raw_ways.append(el)
            elif etype == "relation":
                raw_relations.append(el)

        self._extract_ways(raw_ways)
        self._extract_relations(raw_relations, ways_by_id)
        self._extract_node_labels(raw_nodes)

        # Sort roads so minor roads draw first and major roads draw on top
        road_priority = {
            "path": 1,
            "footway": 1,
            "cycleway": 1,
            "steps": 1,
            "track": 2,
            "service": 3,
            "unclassified": 4,
            "residential": 5,
            "living_street": 5,
            "tertiary": 6,
            "tertiary_link": 6,
            "secondary": 7,
            "secondary_link": 7,
            "primary": 8,
            "primary_link": 8,
            "trunk": 9,
            "trunk_link": 9,
        }
        self.roads.sort(key=lambda r: road_priority.get(r[0], 4))

    def _way_coords(self, way: dict) -> List[Tuple[float, float]]:
        coords = []
        for nid in way.get("nodes", []):
            if nid in self.nodes:
                coords.append(self.nodes[nid])
        return coords

    def _centroid(self, coords: List[Tuple[float, float]]) -> Tuple[float, float]:
        lat = sum(c[0] for c in coords) / len(coords)
        lon = sum(c[1] for c in coords) / len(coords)
        return lat, lon

    def _classify_polygon(self, tags: dict, coords: List[Tuple[float, float]]) -> None:
        if len(coords) < 3:
            return
        if "building" in tags:
            is_landmark = tags.get("amenity") in ("place_of_worship", "townhall", "public_building") or "Syiarul" in tags.get("name", "")
            self.buildings.append((is_landmark, coords))
            if tags.get("name") and is_landmark:
                lat, lon = self._centroid(coords)
                self.labels.append((lat, lon, tags["name"], "landmark"))
            return

        natural = tags.get("natural", "")
        waterway = tags.get("waterway", "")
        landuse = tags.get("landuse", "")
        leisure = tags.get("leisure", "")

        if natural == "water" or waterway in ("riverbank", "dock", "reservoir") or landuse == "reservoir":
            self.water_polys.append(coords)
            return

        if leisure in ("park", "garden", "pitch", "recreation_ground", "playground"):
            self.landuse_polys.append(("park", coords))
            if tags.get("name"):
                lat, lon = self._centroid(coords)
                self.labels.append((lat, lon, tags["name"], "park"))
        elif natural in ("wood", "scrub", "grassland") or landuse in ("forest", "meadow", "grass", "orchard", "farmland", "village_green"):
            kind = "forest" if (natural == "wood" or landuse == "forest") else "green"
            self.landuse_polys.append((kind, coords))
        elif landuse in ("residential", "commercial", "retail", "industrial", "cemetery", "education", "religious"):
            self.landuse_polys.append((landuse, coords))

    def _extract_ways(self, ways: List[dict]) -> None:
        for way in ways:
            tags = way.get("tags", {})
            if not tags:
                continue
            coords = self._way_coords(way)
            if len(coords) < 2:
                continue

            highway = tags.get("highway")
            waterway = tags.get("waterway")

            if highway:
                name = tags.get("name", "")
                self.roads.append((highway, coords, name))
                if name and highway in ("primary", "secondary", "tertiary", "trunk") and len(coords) >= 2:
                    mid = coords[len(coords) // 2]
                    self.labels.append((mid[0], mid[1], name, "road"))
            elif waterway in ("river", "stream", "canal", "drain", "ditch"):
                width = 4 if waterway == "river" else 2
                self.waterways.append((width, coords))
            elif coords[0] == coords[-1] or tags.get("area") == "yes":
                self._classify_polygon(tags, coords)

    def _extract_relations(self, relations: List[dict], ways_by_id: Dict[int, dict]) -> None:
        for rel in relations:
            tags = rel.get("tags", {})
            if tags.get("type") != "multipolygon":
                continue
            for member in rel.get("members", []):
                if member.get("type") == "way" and member.get("role", "outer") == "outer":
                    way = ways_by_id.get(member.get("ref"))
                    if way:
                        coords = self._way_coords(way)
                        self._classify_polygon(tags, coords)

    def _extract_node_labels(self, nodes: List[dict]) -> None:
        for node in nodes:
            tags = node.get("tags", {})
            name = tags.get("name")
            if not name:
                continue
            place = tags.get("place")
            amenity = tags.get("amenity")
            leisure = tags.get("leisure")
            tourism = tags.get("tourism")
            if place in ("town", "village", "suburb", "neighbourhood") or amenity in ("place_of_worship", "townhall", "hospital", "school") or leisure in ("park", "garden") or tourism:
                kind = "place" if place else "poi"
                self.labels.append((node["lat"], node["lon"], name, kind))


LANDUSE_COLORS = {
    "park": "#c5e5aa",
    "green": "#dcecc4",
    "forest": "#bad9a2",
    "residential": "#ebe7de",
    "commercial": "#f2e1dc",
    "retail": "#f3dfd9",
    "industrial": "#e6e0e6",
    "cemetery": "#d5dfd1",
    "education": "#f4ecd6",
    "religious": "#e8dfd2",
}

ROAD_STYLES = {
    "trunk": ("#d97736", "#f7b267", 6.5, 4.5),
    "trunk_link": ("#d97736", "#f7b267", 5.0, 3.2),
    "primary": ("#d4843e", "#fcd08a", 6.0, 4.2),
    "primary_link": ("#d4843e", "#fcd08a", 4.8, 3.0),
    "secondary": ("#c9a64b", "#f9eab0", 5.2, 3.5),
    "secondary_link": ("#c9a64b", "#f9eab0", 4.2, 2.6),
    "tertiary": ("#b8b5ad", "#ffffff", 4.4, 2.8),
    "tertiary_link": ("#b8b5ad", "#ffffff", 3.6, 2.2),
    "residential": ("#c7c3ba", "#ffffff", 3.2, 1.9),
    "unclassified": ("#c7c3ba", "#ffffff", 3.2, 1.9),
    "living_street": ("#c7c3ba", "#f7f7f7", 2.8, 1.7),
    "service": ("#d1cdc4", "#ffffff", 2.2, 1.2),
    "track": ("#cbbba0", "#efe5d5", 1.8, 1.0),
    "footway": ("#d6a89a", "#f5e9e5", 1.3, 0.8),
    "path": ("#d6a89a", "#f5e9e5", 1.3, 0.8),
    "steps": ("#d6a89a", "#f5e9e5", 1.3, 0.8),
}


def render_tile(features: OsmFeatures, zoom: int, tx: int, ty: int, fonts: dict) -> Image.Image:
    """Render a single 256x256 PNG tile at (zoom, tx, ty)."""
    img = Image.new("RGB", (TILE_SIZE, TILE_SIZE), "#f3efe6")
    draw = ImageDraw.Draw(img)

    ox = tx * TILE_SIZE
    oy = ty * TILE_SIZE
    zoom_scale = {13: 0.55, 14: 0.78, 15: 1.05, 16: 1.35}.get(zoom, 1.0)
    margin = 40.0

    def to_tile_pts(coords: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        pts = []
        for lat, lon in coords:
            wx, wy = latlon_to_world_px(lat, lon, zoom)
            pts.append((wx - ox, wy - oy))
        return pts

    def intersects_tile(pts: List[Tuple[float, float]], pad: float = margin) -> bool:
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return not (max(xs) < -pad or min(xs) > TILE_SIZE + pad or max(ys) < -pad or min(ys) > TILE_SIZE + pad)

    # 1. Landuse polygons
    for kind, coords in features.landuse_polys:
        pts = to_tile_pts(coords)
        if intersects_tile(pts):
            draw.polygon(pts, fill=LANDUSE_COLORS.get(kind, "#e6e2d8"))

    # 2. Water polygons & waterways
    for coords in features.water_polys:
        pts = to_tile_pts(coords)
        if intersects_tile(pts):
            draw.polygon(pts, fill="#9fd3f0", outline="#7ebce0")

    for width, coords in features.waterways:
        pts = to_tile_pts(coords)
        if intersects_tile(pts):
            w = max(1, int(round(width * zoom_scale)))
            draw.line(pts, fill="#9fd3f0", width=w, joint="curve")

    # 3. Buildings (show clearly at Z14-Z16)
    if zoom >= 14:
        for is_landmark, coords in features.buildings:
            pts = to_tile_pts(coords)
            if intersects_tile(pts):
                fill = "#d9c6b0" if is_landmark else "#ded7cc"
                outline = "#b59d82" if is_landmark else "#c7bfb2"
                draw.polygon(pts, fill=fill, outline=outline)

    # 4. Roads: draw casings first, then fills
    visible_roads = []
    for highway, coords, _ in features.roads:
        if zoom == 13 and highway in ("footway", "path", "steps", "service", "track"):
            continue
        pts = to_tile_pts(coords)
        if intersects_tile(pts):
            style = ROAD_STYLES.get(highway, ("#c7c3ba", "#ffffff", 2.8, 1.6))
            visible_roads.append((pts, style))

    for pts, (casing_col, _, casing_w, _) in visible_roads:
        cw = max(1, int(round(casing_w * zoom_scale)))
        draw.line(pts, fill=casing_col, width=cw, joint="curve")

    for pts, (_, fill_col, _, fill_w) in visible_roads:
        fw = max(1, int(round(fill_w * zoom_scale)))
        draw.line(pts, fill=fill_col, width=fw, joint="curve")

    # 5. Labels (rendered at global coordinates so cross-tile labels stay aligned)
    placed_boxes: List[Tuple[float, float, float, float]] = []
    seen_texts = set()

    # Prioritize landmarks, parks, places, then roads
    prio = {"landmark": 0, "park": 1, "place": 2, "poi": 3, "road": 4}
    sorted_labels = sorted(features.labels, key=lambda l: prio.get(l[3], 5))

    for lat, lon, text, kind in sorted_labels:
        if zoom == 13 and kind in ("poi", "road"):
            continue
        if zoom == 14 and kind == "poi":
            continue
        if text in seen_texts and kind == "road":
            continue

        wx, wy = latlon_to_world_px(lat, lon, zoom)
        lx, ly = wx - ox, wy - oy
        if lx < -80 or lx > TILE_SIZE + 80 or ly < -30 or ly > TILE_SIZE + 30:
            continue

        font = fonts["bold"] if kind in ("landmark", "park", "place") else fonts["regular"]
        bbox = draw.textbbox((lx, ly), text, font=font, anchor="mm")
        pad = 4
        padded = (bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad)

        # Skip overlapping labels
        overlaps = any(
            not (padded[2] < b[0] or padded[0] > b[2] or padded[3] < b[1] or padded[1] > b[3])
            for b in placed_boxes
        )
        if overlaps:
            continue

        placed_boxes.append(padded)
        seen_texts.add(text)

        text_color = "#2f5d34" if kind == "park" else ("#5c3d2e" if kind == "landmark" else "#363636")
        # Halo for legibility
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            draw.text((lx + dx, ly + dy), text, font=font, fill="#f8f6f0", anchor="mm")
        draw.text((lx, ly), text, font=font, fill=text_color, anchor="mm")

    return img


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate XYZ raster PNG tiles for Kuningan.")
    parser.add_argument("--fetch", action="store_true", help="Force re-fetch OSM data from Overpass API.")
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent), help="Path to vmt-project.github.io root.")
    args = parser.parse_args()

    repo_root = Path(args.repo_root)
    data_path = repo_root / "data" / "kuningan_osm.json"
    tiles_dir = repo_root / "tiles"

    osm_json = load_osm_data(data_path, force_fetch=args.fetch)
    features = OsmFeatures(osm_json)
    print(
        f"Loaded features: {len(features.landuse_polys)} landuse, "
        f"{len(features.water_polys)} water polys, {len(features.waterways)} waterways, "
        f"{len(features.buildings)} buildings, {len(features.roads)} roads, {len(features.labels)} labels."
    )

    fonts = {
        "regular": load_font(10),
        "bold": load_bold_font(11),
    }

    total_tiles = 0
    total_bytes = 0
    per_zoom_counts: Dict[int, int] = {}

    for z in ZOOM_LEVELS:
        x1, y1 = deg2num(BBOX["max_lat"], BBOX["min_lon"], z)
        x2, y2 = deg2num(BBOX["min_lat"], BBOX["max_lon"], z)
        z_count = 0
        for tx in range(x1, x2 + 1):
            for ty in range(y1, y2 + 1):
                tile_img = render_tile(features, z, tx, ty, fonts)
                out_file = tiles_dir / str(z) / str(tx) / f"{ty}.png"
                out_file.parent.mkdir(parents=True, exist_ok=True)
                tile_img.save(out_file, format="PNG", optimize=True)
                total_bytes += out_file.stat().st_size
                z_count += 1
                total_tiles += 1
        per_zoom_counts[z] = z_count
        print(f"Z{z}: generated {z_count} tiles (X={x1}..{x2}, Y={y1}..{y2})")

    print(f"Done! Total tiles: {total_tiles}, Total size: {total_bytes / 1024:.2f} KB ({total_bytes / (1024 * 1024):.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
