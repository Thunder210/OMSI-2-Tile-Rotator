from __future__ import annotations
import sys as _rotator_internal_sys
core = _rotator_internal_sys.modules[__name__]

import codecs
import datetime as _dt
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import traceback
from io import BytesIO
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
DEPENDENCY_INSTALL_LOG: List[str] = []

def _try_import_pillow():
    try:
        from PIL import Image as pillow_image
        return pillow_image
    except Exception:
        return None

def ensure_pillow_available():
    image_module = _try_import_pillow()
    if image_module is not None:
        DEPENDENCY_INSTALL_LOG.append('Pillow: dostępne.')
        return image_module
    DEPENDENCY_INSTALL_LOG.append('Pillow: brak — próbuję automatycznie zainstalować pakiet pillow.')
    try:
        result = subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', 'pillow'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=180)
        output_tail = (result.stdout or '').strip().splitlines()[-8:]
        if result.returncode == 0:
            image_module = _try_import_pillow()
            if image_module is not None:
                DEPENDENCY_INSTALL_LOG.append('Pillow: instalacja zakończona powodzeniem.')
                return image_module
            DEPENDENCY_INSTALL_LOG.append('Pillow: pip zakończył bez błędu, ale import nadal się nie udał.')
        else:
            DEPENDENCY_INSTALL_LOG.append(f'Pillow: pip zwrócił błąd {result.returncode}.')
        if output_tail:
            DEPENDENCY_INSTALL_LOG.append('Ostatnie linie instalacji Pillow:')
            DEPENDENCY_INSTALL_LOG.extend((f'  {line}' for line in output_tail))
    except Exception as exc:
        DEPENDENCY_INSTALL_LOG.append(f'Pillow: pierwsza próba instalacji nie powiodła się ({exc}).')
    try:
        DEPENDENCY_INSTALL_LOG.append('Pillow: próbuję aktywować pip przez ensurepip i ponowić instalację.')
        subprocess.run([sys.executable, '-m', 'ensurepip', '--upgrade'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=180)
        result = subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', 'pillow'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=180)
        output_tail = (result.stdout or '').strip().splitlines()[-8:]
        if result.returncode == 0:
            image_module = _try_import_pillow()
            if image_module is not None:
                DEPENDENCY_INSTALL_LOG.append('Pillow: instalacja po ensurepip zakończona powodzeniem.')
                return image_module
        DEPENDENCY_INSTALL_LOG.append(f'Pillow: instalacja po ensurepip nie powiodła się, kod {result.returncode}.')
        if output_tail:
            DEPENDENCY_INSTALL_LOG.append('Ostatnie linie instalacji Pillow po ensurepip:')
            DEPENDENCY_INSTALL_LOG.extend((f'  {line}' for line in output_tail))
    except Exception as exc:
        DEPENDENCY_INSTALL_LOG.append(f'Pillow: ensurepip/pip nie powiodło się ({exc}).')
    DEPENDENCY_INSTALL_LOG.append('Pillow: niedostępne — program nadal obróci .map i .terrain, ale pominie obrazy tekstur/lightmap.')
    return None
Image = ensure_pillow_available()
APP_NAME = 'Rotator Kafli'
APP_VERSION = '1.0'
DEFAULT_TILE_SIZE = 300.0
DEFAULT_ANGLE = 40.0
DEFAULT_PRECISION = 6
DEFAULT_TERRAIN_INTERVALS = 60
DEFAULT_TERRAIN_DEFAULT_HEIGHT = 0.0
DEFAULT_TERRAIN_HEIGHT_BIAS = -0.015
TERRAIN_IMAGE_EXTENSIONS = {'.bmp', '.png', '.tga', '.jpg', '.jpeg', '.dds'}
TERRAIN_PAINT_DDS_RE = re.compile('^tile_(-?\\d+)_(-?\\d+)\\.map\\.(\\d+)\\.dds$', re.IGNORECASE)
EPSILON = 1e-08
TILE_RE = re.compile('^tile_(-?\\d+)_(-?\\d+)\\.map$', re.IGNORECASE)
TERRAIN_RE = re.compile('^tile_(-?\\d+)_(-?\\d+)\\.map\\.terrain$', re.IGNORECASE)
LABEL_RE = re.compile('^(Object|Spline)\\s+Nr\\.\\s*\\d+\\s*$', re.IGNORECASE)
SPLINE_HEADERS = {'[spline]', '[spline_h]'}
ATTACHMENT_HEADERS = {'[splineAttachement]', '[splineAttachement_repeater]'}
MOVABLE_HEADERS = {'[object]', '[attachObj]', '[spline]', '[splineAttachement]', '[splineAttachement_repeater]'}
TEMPLATE_CLEAN_HEADERS = {'[object]', '[attachObj]', '[spline]', '[spline_h]', '[splineAttachement]', '[splineAttachement_repeater]'}
CHILD_SECTION_HEADERS = {'[rule]', '[kill_rule]', '[varparent]', '[spline_terrain_align]', '[spline_terrain_align_2]'}

@dataclass
class EncodingInfo:
    encoding: str
    bom: bytes
    label: str

@dataclass
class RotateSettings:
    angle_deg: float = DEFAULT_ANGLE
    tile_size: float = DEFAULT_TILE_SIZE
    pivot_x: float = DEFAULT_TILE_SIZE / 2.0
    pivot_y: float = DEFAULT_TILE_SIZE / 2.0
    precision: int = DEFAULT_PRECISION
    rotate_objects: bool = True
    rotate_splines: bool = True
    move_spline_attachments: bool = True
    move_spline_attachment_repeaters: bool = True
    move_attached_objects: bool = True
    positive_angle_is_omsi_clockwise: bool = True
    use_source_neighbor_templates: bool = False
    use_blank_template: bool = True
    use_minimal_blank_when_needed: bool = True
    clean_template_movable_blocks: bool = True
    create_footprint_tiles: bool = True
    rotate_terrain: bool = True
    terrain_use_all_source_tiles: bool = True
    terrain_source_path: Optional[Path] = None
    terrain_default_height: float = DEFAULT_TERRAIN_DEFAULT_HEIGHT
    terrain_height_bias: float = DEFAULT_TERRAIN_HEIGHT_BIAS
    allow_flat_terrain_fallback: bool = False
    generate_terrain_rdy: bool = True
    rotate_companion_bitmaps: bool = True
    terrain_paint_dds_flip_y: bool = True
    terrain_paint_dds_fast_scatter: bool = False
    terrain_paint_dds_strict_mosaic: bool = True
    terrain_paint_dds_close_gaps: bool = True
    terrain_paint_dds_conservative_sampling: bool = True
    terrain_paint_dds_close_tiny_gaps: bool = True
    terrain_paint_dds_forward_splat: bool = False
    terrain_paint_dds_binary_output: bool = True
    terrain_anti_spike_filter: bool = True

@dataclass(frozen=True)
class TileCoord:
    x: int
    y: int

    def filename(self) -> str:
        return f'tile_{self.x}_{self.y}.map'

@dataclass
class TerrainGrid:
    intervals: int
    heights: List[float]

    @property
    def points_per_axis(self) -> int:
        return self.intervals + 1

@dataclass
class SectionBlock:
    header: str
    header_index: int
    start_index: int
    end_index: int

    @property
    def line_number(self) -> int:
        return self.header_index + 1

@dataclass
class RotatedBlock:
    block_type: str
    original_line_number: int
    source_range: Tuple[int, int]
    target_coord: TileCoord
    tile_offset: Tuple[int, int]
    local_x: float
    local_y: float
    global_like_x: float
    global_like_y: float
    rotation: float
    lines: List[str]
    original_spline_index: Optional[int] = None
    parent_spline_index: Optional[int] = None

    @property
    def moved_to_other_tile(self) -> bool:
        return self.tile_offset != (0, 0)

@dataclass
class RotationStats:
    input_encoding_label: str = ''
    lines_total: int = 0
    objects_found: int = 0
    splines_found: int = 0
    spline_attachments_found: int = 0
    spline_attachment_repeaters_found: int = 0
    attach_objects_found: int = 0
    objects_changed: int = 0
    splines_changed: int = 0
    spline_attachments_moved: int = 0
    spline_attachments_updated: int = 0
    spline_attachments_unresolved: int = 0
    spline_attachment_repeaters_moved: int = 0
    spline_attachment_repeaters_updated: int = 0
    spline_attachment_repeaters_unresolved: int = 0
    spline_attachment_repeaters_split: int = 0
    attach_objects_moved: int = 0
    attach_objects_updated: int = 0
    attach_objects_unresolved: int = 0
    moved_to_other_tiles: int = 0
    terrain_input_found: bool = False
    terrain_source_path: str = ''
    terrain_sources_loaded: int = 0
    terrain_source_tiles_preview: str = ''
    terrain_resolution: Optional[int] = None
    terrain_files_written: int = 0
    terrain_used_blank_source: bool = False
    terrain_source_min: Optional[float] = None
    terrain_source_max: Optional[float] = None
    terrain_source_nonzero: int = 0
    terrain_output_nonflat_files: int = 0
    terrain_output_total_nonzero: int = 0
    terrain_rdy_source_path: str = ''
    terrain_rdy_files_written: int = 0
    terrain_rdy_deleted: int = 0
    bitmap_inputs_found: int = 0
    bitmap_files_written: int = 0
    bitmap_files_skipped: int = 0
    terrain_paint_dds_inputs_found: int = 0
    terrain_paint_dds_files_written: int = 0
    terrain_paint_dds_files_skipped: int = 0
    terrain_paint_dds_layers_preview: str = ''
    parse_errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    tile_block_counts: Dict[TileCoord, int] = field(default_factory=dict)
    tile_sources: Dict[TileCoord, str] = field(default_factory=dict)

    @property
    def changed_total(self) -> int:
        return self.objects_changed + self.splines_changed + self.spline_attachments_updated + self.spline_attachment_repeaters_updated + self.attach_objects_updated

    @property
    def target_tiles_count(self) -> int:
        return len(self.tile_block_counts)

@dataclass
class RotationPlan:
    base_coord: TileCoord
    input_path: Path
    output_folder: Path
    output_files: Dict[TileCoord, List[str]]
    encodings: Dict[TileCoord, EncodingInfo]
    stats: RotationStats
    terrain_outputs: Dict[TileCoord, bytes] = field(default_factory=dict)
    terrain_rdy_outputs: Dict[TileCoord, bytes] = field(default_factory=dict)
    bitmap_outputs: Dict[Path, bytes] = field(default_factory=dict)

def detect_text_encoding(data: bytes) -> EncodingInfo:
    if data.startswith(codecs.BOM_UTF16_LE):
        return EncodingInfo('utf-16-le', codecs.BOM_UTF16_LE, 'UTF-16 LE z BOM')
    if data.startswith(codecs.BOM_UTF16_BE):
        return EncodingInfo('utf-16-be', codecs.BOM_UTF16_BE, 'UTF-16 BE z BOM')
    if data.startswith(codecs.BOM_UTF8):
        return EncodingInfo('utf-8', codecs.BOM_UTF8, 'UTF-8 z BOM')
    sample = data[:4096]
    even_nulls = sample[0::2].count(0)
    odd_nulls = sample[1::2].count(0)
    if odd_nulls > max(10, len(sample) // 8):
        return EncodingInfo('utf-16-le', b'', 'UTF-16 LE bez BOM')
    if even_nulls > max(10, len(sample) // 8):
        return EncodingInfo('utf-16-be', b'', 'UTF-16 BE bez BOM')
    for encoding, label in (('utf-8', 'UTF-8 bez BOM'), ('cp1250', 'CP1250 / Windows-1250')):
        try:
            data.decode(encoding)
            return EncodingInfo(encoding, b'', label)
        except UnicodeDecodeError:
            pass
    return EncodingInfo('latin-1', b'', 'Latin-1 fallback')

def read_map_lines(path: Path) -> Tuple[List[str], EncodingInfo]:
    data = path.read_bytes()
    info = detect_text_encoding(data)
    payload = data[len(info.bom):] if info.bom else data
    text = payload.decode(info.encoding)
    return (text.splitlines(keepends=True), info)

def write_map_lines(path: Path, lines: Sequence[str], info: EncodingInfo) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = ''.join(lines)
    data = info.bom + text.encode(info.encoding)
    path.write_bytes(data)

def make_backup(path: Path) -> Path:
    stamp = _dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup_path = path.with_name(f'{path.name}.bak-{stamp}')
    shutil.copy2(path, backup_path)
    return backup_path

def parse_tile_coord_from_name(path: Path) -> TileCoord:
    match = TILE_RE.match(path.name)
    if not match:
        raise ValueError(f'Nazwa pliku wejściowego musi mieć format tile_X_Y.map, np. tile_0_-2.map.\nWybrano: {path.name}')
    return TileCoord(int(match.group(1)), int(match.group(2)))

def normalize_angle(angle: float) -> float:
    return angle % 360.0

def position_math_angle_deg(settings: RotateSettings) -> float:
    return -settings.angle_deg if settings.positive_angle_is_omsi_clockwise else settings.angle_deg

def rotation_delta_for_map(settings: RotateSettings) -> float:
    return settings.angle_deg if settings.positive_angle_is_omsi_clockwise else -settings.angle_deg

def angle_mode_label(settings: RotateSettings) -> str:
    if settings.positive_angle_is_omsi_clockwise:
        return 'OMSI / edytor: dodatni kąt zwiększa rotation, punkty x/y obracane są zgodnie z konwencją OMSI'
    return 'matematyczny: dodatni kąt obraca x/y przeciwnie do wskazówek zegara, rotation jest korygowane przeciwnym znakiem'

def is_non_right_angle(angle_deg: float) -> bool:
    normalized = abs(angle_deg) % 90.0
    return min(normalized, 90.0 - normalized) > 1e-07

def rotate_point(x: float, y: float, settings: RotateSettings) -> Tuple[float, float]:
    angle = math.radians(position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = x - settings.pivot_x
    dy = y - settings.pivot_y
    new_x = settings.pivot_x + dx * cos_a - dy * sin_a
    new_y = settings.pivot_y + dx * sin_a + dy * cos_a
    return (new_x, new_y)

def parse_float_from_map_line(line: str) -> float:
    text = line.strip().replace(',', '.')
    if not text:
        raise ValueError('pusta linia zamiast liczby')
    return float(text)

def parse_int_from_map_line(line: str) -> int:
    text = line.strip().replace(',', '.')
    if not text:
        raise ValueError('pusta linia zamiast liczby całkowitej')
    try:
        return int(text)
    except ValueError:
        value = float(text)
        if not value.is_integer():
            raise ValueError(f'oczekiwano liczby całkowitej, otrzymano {text!r}')
        return int(value)

def parse_float_from_gui(text: str, field_name: str) -> float:
    value = text.strip().replace(',', '.')
    if not value:
        raise ValueError(f"Pole '{field_name}' jest puste.")
    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(f"Pole '{field_name}' nie jest poprawną liczbą: {text!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Pole '{field_name}' musi być zwykłą skończoną liczbą.")
    return number

def parse_int_from_gui(text: str, field_name: str, min_value: int, max_value: int) -> int:
    value = text.strip()
    if not value:
        raise ValueError(f"Pole '{field_name}' jest puste.")
    try:
        number = int(value)
    except ValueError as exc:
        raise ValueError(f"Pole '{field_name}' nie jest poprawną liczbą całkowitą: {text!r}") from exc
    if number < min_value or number > max_value:
        raise ValueError(f"Pole '{field_name}' musi być w zakresie {min_value}–{max_value}.")
    return number

def fmt_number(number: float, precision: int) -> str:
    if abs(number) < 0.5 * 10 ** (-precision):
        number = 0.0
    return f'{number:.{precision}f}'

def split_line_ending(line: str) -> Tuple[str, str]:
    if line.endswith('\r\n'):
        return (line[:-2], '\r\n')
    if line.endswith('\n'):
        return (line[:-1], '\n')
    if line.endswith('\r'):
        return (line[:-1], '\r')
    return (line, '')

def dominant_line_ending(lines: Sequence[str]) -> str:
    counts = {'\r\n': 0, '\n': 0, '\r': 0}
    for line in lines:
        _, ending = split_line_ending(line)
        if ending in counts:
            counts[ending] += 1
    if any(counts.values()):
        return max(counts, key=counts.get)
    return '\r\n'

def replace_numeric_line(lines: List[str], index: int, number: float, precision: int) -> None:
    _, ending = split_line_ending(lines[index])
    if not ending:
        ending = '\n'
    lines[index] = fmt_number(number, precision) + ending

def replace_text_line(lines: List[str], index: int, text: str) -> None:
    _, ending = split_line_ending(lines[index])
    if not ending:
        ending = '\n'
    lines[index] = str(text) + ending

def replace_numeric_line_in_block(block_lines: List[str], absolute_index: int, block_start: int, number: float, precision: int) -> None:
    local_index = absolute_index - block_start
    replace_numeric_line(block_lines, local_index, number, precision)

def replace_text_line_in_block(block_lines: List[str], absolute_index: int, block_start: int, text: str) -> None:
    local_index = absolute_index - block_start
    replace_text_line(block_lines, local_index, text)

def clamp_near_boundary(value: float, tile_size: float) -> float:
    if abs(value) < EPSILON:
        return 0.0
    if abs(value - tile_size) < EPSILON:
        return tile_size
    return value

def split_to_tile_offset(value: float, tile_size: float) -> Tuple[int, float]:
    value = clamp_near_boundary(value, tile_size)
    offset = math.floor(value / tile_size)
    local = value - offset * tile_size
    if abs(local) < EPSILON:
        local = 0.0
    if abs(local - tile_size) < EPSILON:
        local = 0.0
        offset += 1
    return (int(offset), local)

def offset_to_coord(base: TileCoord, offset_x: int, offset_y: int) -> TileCoord:
    return TileCoord(base.x + offset_x, base.y + offset_y)

def point_on_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> bool:
    cross = (px - ax) * (by - ay) - (py - ay) * (bx - ax)
    if abs(cross) > EPSILON:
        return False
    return min(ax, bx) - EPSILON <= px <= max(ax, bx) + EPSILON and min(ay, by) - EPSILON <= py <= max(ay, by) + EPSILON

def point_in_polygon(point: Tuple[float, float], polygon: Sequence[Tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        if point_on_segment(x, y, x1, y1, x2, y2):
            return True
        intersects = (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 or 1e-300) + x1
        if intersects:
            inside = not inside
    return inside

def orientation(ax: float, ay: float, bx: float, by: float, cx: float, cy: float) -> float:
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

def segments_intersect(a: Tuple[float, float], b: Tuple[float, float], c: Tuple[float, float], d: Tuple[float, float]) -> bool:
    ax, ay = a
    bx, by = b
    cx, cy = c
    dx, dy = d
    o1 = orientation(ax, ay, bx, by, cx, cy)
    o2 = orientation(ax, ay, bx, by, dx, dy)
    o3 = orientation(cx, cy, dx, dy, ax, ay)
    o4 = orientation(cx, cy, dx, dy, bx, by)
    if abs(o1) <= EPSILON and point_on_segment(cx, cy, ax, ay, bx, by):
        return True
    if abs(o2) <= EPSILON and point_on_segment(dx, dy, ax, ay, bx, by):
        return True
    if abs(o3) <= EPSILON and point_on_segment(ax, ay, cx, cy, dx, dy):
        return True
    if abs(o4) <= EPSILON and point_on_segment(bx, by, cx, cy, dx, dy):
        return True
    return (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0)

def polygon_intersects_rect(polygon: Sequence[Tuple[float, float]], left: float, bottom: float, right: float, top: float) -> bool:
    rect = [(left, bottom), (right, bottom), (right, top), (left, top)]
    for x, y in polygon:
        if left - EPSILON <= x <= right + EPSILON and bottom - EPSILON <= y <= top + EPSILON:
            return True
    for corner in rect:
        if point_in_polygon(corner, polygon):
            return True
    for i in range(len(polygon)):
        a = polygon[i]
        b = polygon[(i + 1) % len(polygon)]
        for j in range(4):
            c = rect[j]
            d = rect[(j + 1) % 4]
            if segments_intersect(a, b, c, d):
                return True
    return False

def rotated_footprint_tile_coords(base_coord: TileCoord, settings: RotateSettings) -> List[TileCoord]:
    size = settings.tile_size
    corners = [(0.0, 0.0), (size, 0.0), (size, size), (0.0, size)]
    polygon = [rotate_point(x, y, settings) for x, y in corners]
    min_x = min((x for x, _ in polygon))
    max_x = max((x for x, _ in polygon))
    min_y = min((y for _, y in polygon))
    max_y = max((y for _, y in polygon))
    if abs(min_x) < EPSILON:
        min_x = 0.0
    if abs(min_y) < EPSILON:
        min_y = 0.0
    if abs(max_x - size) < EPSILON:
        max_x = size
    if abs(max_y - size) < EPSILON:
        max_y = size
    min_ox = math.floor(min_x / size)
    max_ox = math.floor((max_x - EPSILON) / size)
    min_oy = math.floor(min_y / size)
    max_oy = math.floor((max_y - EPSILON) / size)
    coords: List[TileCoord] = []
    for ox in range(int(min_ox), int(max_ox) + 1):
        for oy in range(int(min_oy), int(max_oy) + 1):
            left = ox * size
            right = (ox + 1) * size
            bottom = oy * size
            top = (oy + 1) * size
            if polygon_intersects_rect(polygon, left, bottom, right, top):
                coords.append(offset_to_coord(base_coord, ox, oy))
    return sorted(set(coords), key=lambda c: (c.x, c.y))

def terrain_path_for_map_path(map_path: Path) -> Path:
    return map_path.with_name(map_path.name + '.terrain')

def resolve_terrain_source_path(input_path: Path, settings: RotateSettings, stats: RotationStats) -> Optional[Path]:
    exact = terrain_path_for_map_path(input_path)
    if settings.terrain_source_path is not None:
        chosen = settings.terrain_source_path
        if not chosen.exists() or not chosen.is_file():
            raise ValueError(f'Wskazany plik .terrain nie istnieje albo nie jest plikiem:\n{chosen}')
        if chosen.suffix.lower() != '.terrain':
            raise ValueError(f'Wskazany plik terenu powinien mieć rozszerzenie .terrain:\n{chosen}')
        if chosen.resolve(strict=False) != exact.resolve(strict=False):
            stats.warnings.append(f'Użyto ręcznie wskazanego pliku .terrain: {chosen.name}. Standardowo dla tego kafla oczekiwano: {exact.name}.')
        return chosen
    if exact.exists() and exact.is_file():
        return exact
    all_terrain = sorted((p for p in input_path.parent.glob('*.map.terrain') if p.is_file()))
    if len(all_terrain) == 1:
        only = all_terrain[0]
        stats.warnings.append(f'Nie znaleziono standardowego pliku {exact.name}, ale w folderze jest tylko jeden .terrain: {only.name}. Program użyje go automatycznie. Jeżeli to nie jest właściwy teren, wskaż plik .terrain ręcznie.')
        return only
    if all_terrain:
        preview = ', '.join((p.name for p in all_terrain[:8]))
        more = '' if len(all_terrain) <= 8 else f', ... oraz {len(all_terrain) - 8} kolejnych'
        stats.warnings.append(f'Nie znaleziono standardowego pliku {exact.name}. W folderze jest kilka plików .terrain: {preview}{more}. Program nie zgaduje, który jest właściwy.')
    return None

def terrain_height_stats(grid: TerrainGrid) -> Tuple[float, float, int]:
    if not grid.heights:
        return (0.0, 0.0, 0)
    return (min(grid.heights), max(grid.heights), sum((1 for value in grid.heights if abs(value) > 1e-06)))

def terrain_path_for_coord(output_folder: Path, coord: TileCoord) -> Path:
    return output_folder / f'{coord.filename()}.terrain'

def terrain_rdy_path_for_coord(output_folder: Path, coord: TileCoord) -> Path:
    return output_folder / f'{coord.filename()}.terrain_0.rdy'

def terrain_rdy_path_for_terrain_path(terrain_path: Path) -> Path:
    return terrain_path.with_name(terrain_path.name + '_0.rdy')

def read_terrain_grid(path: Path) -> TerrainGrid:
    data = path.read_bytes()
    if len(data) < 4:
        raise ValueError(f'Plik .terrain jest za krótki: {path}')
    intervals = struct.unpack('<I', data[:4])[0]
    expected = 4 + (intervals + 1) * (intervals + 1) * 4
    if len(data) != expected:
        raise ValueError(f'Nieznany rozmiar .terrain: {path.name}. Odczytano N={intervals}, oczekiwano {expected} bajtów, plik ma {len(data)} bajtów.')
    heights = list(struct.unpack('<' + 'f' * ((len(data) - 4) // 4), data[4:]))
    return TerrainGrid(intervals=intervals, heights=heights)

def terrain_grid_from_bytes(data: bytes, source_label: str='<bytes>') -> TerrainGrid:
    if len(data) < 4:
        raise ValueError(f'Dane .terrain są za krótkie: {source_label}')
    intervals = struct.unpack('<I', data[:4])[0]
    expected = 4 + (intervals + 1) * (intervals + 1) * 4
    if len(data) != expected:
        raise ValueError(f'Nieznany rozmiar danych .terrain: {source_label}. Odczytano N={intervals}, oczekiwano {expected} bajtów, dane mają {len(data)} bajtów.')
    heights = list(struct.unpack('<' + 'f' * ((len(data) - 4) // 4), data[4:]))
    return TerrainGrid(intervals=intervals, heights=heights)

def make_flat_terrain_grid(intervals: int, height: float) -> TerrainGrid:
    return TerrainGrid(intervals=intervals, heights=[float(height)] * ((intervals + 1) * (intervals + 1)))

def terrain_grid_to_bytes(grid: TerrainGrid) -> bytes:
    return struct.pack('<I', grid.intervals) + struct.pack('<' + 'f' * len(grid.heights), *grid.heights)

def inverse_rotate_point(global_like_x: float, global_like_y: float, settings: RotateSettings) -> Tuple[float, float]:
    angle = math.radians(-position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = global_like_x - settings.pivot_x
    dy = global_like_y - settings.pivot_y
    src_x = settings.pivot_x + dx * cos_a - dy * sin_a
    src_y = settings.pivot_y + dx * sin_a + dy * cos_a
    return (src_x, src_y)

def sample_terrain_height(grid: TerrainGrid, x: float, y: float, tile_size: float, default_height: float) -> float:
    if x < -EPSILON or y < -EPSILON or x > tile_size + EPSILON or (y > tile_size + EPSILON):
        return float(default_height)
    x = min(max(x, 0.0), tile_size)
    y = min(max(y, 0.0), tile_size)
    step = tile_size / grid.intervals
    gx = x / step
    gy = y / step
    n = grid.intervals
    x0 = int(math.floor(gx))
    y0 = int(math.floor(gy))
    if x0 >= n:
        x0 = n - 1
        gx = float(n)
    if y0 >= n:
        y0 = n - 1
        gy = float(n)
    x1 = x0 + 1
    y1 = y0 + 1
    tx = gx - x0
    ty = gy - y0
    width = n + 1
    h00 = grid.heights[y0 * width + x0]
    h10 = grid.heights[y0 * width + x1]
    h01 = grid.heights[y1 * width + x0]
    h11 = grid.heights[y1 * width + x1]
    h0 = h00 * (1.0 - tx) + h10 * tx
    h1 = h01 * (1.0 - tx) + h11 * tx
    return float(h0 * (1.0 - ty) + h1 * ty)

def parse_tile_coord_from_terrain_name(path: Path) -> Optional[TileCoord]:
    match = TERRAIN_RE.match(path.name)
    if not match:
        return None
    return TileCoord(int(match.group(1)), int(match.group(2)))

def terrain_file_path_for_coord(source_folder: Path, coord: TileCoord) -> Path:
    return source_folder / f'{coord.filename()}.terrain'

def source_terrain_coords_needed_for_target_tiles(base_coord: TileCoord, target_coords: Iterable[TileCoord], settings: RotateSettings) -> set[TileCoord]:
    needed: set[TileCoord] = {base_coord}
    size = settings.tile_size
    for target in target_coords:
        off_x = target.x - base_coord.x
        off_y = target.y - base_coord.y
        corners = [(off_x * size, off_y * size), ((off_x + 1) * size, off_y * size), ((off_x + 1) * size, (off_y + 1) * size), (off_x * size, (off_y + 1) * size)]
        source_corners = [inverse_rotate_point(x, y, settings) for x, y in corners]
        min_x = min((x for x, _ in source_corners))
        max_x = max((x for x, _ in source_corners))
        min_y = min((y for _, y in source_corners))
        max_y = max((y for _, y in source_corners))
        min_ox = math.floor((min_x - EPSILON) / size)
        max_ox = math.floor((max_x + EPSILON) / size)
        min_oy = math.floor((min_y - EPSILON) / size)
        max_oy = math.floor((max_y + EPSILON) / size)
        for ox in range(int(min_ox), int(max_ox) + 1):
            for oy in range(int(min_oy), int(max_oy) + 1):
                needed.add(offset_to_coord(base_coord, ox, oy))
    return needed

def discover_terrain_source_paths(input_path: Path, base_coord: TileCoord, settings: RotateSettings, stats: RotationStats, needed_source_coords: Optional[set[TileCoord]]=None) -> Dict[TileCoord, Path]:
    sources: Dict[TileCoord, Path] = {}
    exact = terrain_path_for_map_path(input_path)
    if settings.terrain_source_path is not None:
        chosen = settings.terrain_source_path
        if not chosen.exists() or not chosen.is_file():
            raise ValueError(f'Wskazany plik .terrain nie istnieje albo nie jest plikiem:\n{chosen}')
        if chosen.suffix.lower() != '.terrain':
            raise ValueError(f'Wskazany plik terenu powinien mieć rozszerzenie .terrain:\n{chosen}')
        sources[base_coord] = chosen
        if chosen.resolve(strict=False) != exact.resolve(strict=False):
            stats.warnings.append(f'Użyto ręcznie wskazanego pliku .terrain: {chosen.name}. Standardowo dla tego kafla oczekiwano: {exact.name}.')
    if settings.terrain_use_all_source_tiles:
        manual_resolved = None
        if settings.terrain_source_path is not None:
            try:
                manual_resolved = settings.terrain_source_path.resolve(strict=False)
            except Exception:
                manual_resolved = settings.terrain_source_path
        for candidate in sorted(input_path.parent.glob('*.map.terrain'), key=lambda p: p.name.lower()):
            coord = parse_tile_coord_from_terrain_name(candidate)
            if coord is None:
                continue
            if needed_source_coords is not None and coord not in needed_source_coords:
                continue
            try:
                candidate_resolved = candidate.resolve(strict=False)
            except Exception:
                candidate_resolved = candidate
            if manual_resolved is not None and candidate_resolved == manual_resolved:
                continue
            sources.setdefault(coord, candidate)
        if settings.terrain_source_path is None and base_coord not in sources and (len(sources) == 1):
            only_coord, only_path = next(iter(sources.items()))
            sources = {base_coord: only_path}
            stats.warnings.append(f'Nie znaleziono standardowego pliku {exact.name}, ale w folderze jest tylko jeden .terrain: {only_path.name}. Program traktuje go jako teren wybranego kafla bazowego. Jeżeli to nie jest właściwy teren, wskaż plik .terrain ręcznie.')
        elif settings.terrain_source_path is None and (not sources):
            all_candidates = sorted((p for p in input_path.parent.glob('*.map.terrain') if p.is_file()))
            if len(all_candidates) == 1:
                only_path = all_candidates[0]
                sources = {base_coord: only_path}
                stats.warnings.append(f'Nie znaleziono standardowego pliku {exact.name} w potrzebnym zakresie mozaiki, ale w folderze jest tylko jeden .terrain: {only_path.name}. Program traktuje go jako teren wybranego kafla bazowego. Jeżeli to nie jest właściwy teren, wskaż plik .terrain ręcznie.')
    elif not sources:
        terrain_path = resolve_terrain_source_path(input_path, settings, stats)
        if terrain_path is not None:
            coord = parse_tile_coord_from_terrain_name(terrain_path) or base_coord
            sources[coord] = terrain_path
    if not sources and exact.exists() and exact.is_file():
        sources[base_coord] = exact
    return sources

def rotated_footprint_tile_coords_for_source_tile(base_coord: TileCoord, source_coord: TileCoord, settings: RotateSettings) -> List[TileCoord]:
    size = settings.tile_size
    source_off_x = source_coord.x - base_coord.x
    source_off_y = source_coord.y - base_coord.y
    left0 = source_off_x * size
    bottom0 = source_off_y * size
    corners = [(left0, bottom0), (left0 + size, bottom0), (left0 + size, bottom0 + size), (left0, bottom0 + size)]
    polygon = [rotate_point(x, y, settings) for x, y in corners]
    min_x = min((x for x, _ in polygon))
    max_x = max((x for x, _ in polygon))
    min_y = min((y for _, y in polygon))
    max_y = max((y for _, y in polygon))
    if abs(min_x) < EPSILON:
        min_x = 0.0
    if abs(min_y) < EPSILON:
        min_y = 0.0
    if abs(max_x - size) < EPSILON:
        max_x = size
    if abs(max_y - size) < EPSILON:
        max_y = size
    min_ox = math.floor(min_x / size)
    max_ox = math.floor((max_x - EPSILON) / size)
    min_oy = math.floor(min_y / size)
    max_oy = math.floor((max_y - EPSILON) / size)
    coords: List[TileCoord] = []
    for ox in range(int(min_ox), int(max_ox) + 1):
        for oy in range(int(min_oy), int(max_oy) + 1):
            left = ox * size
            right = (ox + 1) * size
            bottom = oy * size
            top = (oy + 1) * size
            if polygon_intersects_rect(polygon, left, bottom, right, top):
                coords.append(offset_to_coord(base_coord, ox, oy))
    return sorted(set(coords), key=lambda c: (c.x, c.y))

def source_candidates_for_axis(value: float, tile_size: float) -> List[Tuple[int, float]]:
    if abs(value) < EPSILON:
        return [(0, 0.0), (-1, float(tile_size))]
    nearest = round(value / tile_size)
    boundary = nearest * tile_size
    if abs(value - boundary) < EPSILON:
        if nearest > 0:
            return [(int(nearest - 1), float(tile_size)), (int(nearest), 0.0)]
        return [(int(nearest), 0.0), (int(nearest - 1), float(tile_size))]
    offset = math.floor(value / tile_size)
    local = value - offset * tile_size
    if abs(local) < EPSILON:
        local = 0.0
    if abs(local - tile_size) < EPSILON:
        local = tile_size
    return [(int(offset), float(local))]

def sample_terrain_mosaic_height(source_grids: Dict[TileCoord, TerrainGrid], base_coord: TileCoord, src_global_x: float, src_global_y: float, settings: RotateSettings) -> float:
    x_candidates = source_candidates_for_axis(src_global_x, settings.tile_size)
    y_candidates = source_candidates_for_axis(src_global_y, settings.tile_size)
    for off_x, local_x in x_candidates:
        for off_y, local_y in y_candidates:
            source_coord = offset_to_coord(base_coord, off_x, off_y)
            grid = source_grids.get(source_coord)
            if grid is not None:
                return sample_terrain_height(grid, local_x, local_y, settings.tile_size, settings.terrain_default_height)
    return float(settings.terrain_default_height)

def load_terrain_source_mosaic(input_path: Path, base_coord: TileCoord, settings: RotateSettings, stats: RotationStats, needed_source_coords: Optional[set[TileCoord]]=None) -> Tuple[Dict[TileCoord, TerrainGrid], Dict[TileCoord, Path], Optional[Path]]:
    expected_terrain_path = terrain_path_for_map_path(input_path)
    source_paths = discover_terrain_source_paths(input_path, base_coord, settings, stats, needed_source_coords)
    if not source_paths:
        if not settings.allow_flat_terrain_fallback:
            raise ValueError(f'Nie znaleziono źródłowego pliku .terrain dla wybranego kafla ani mozaiki terrainów w folderze mapy.\n\nProgram szukał przede wszystkim:\n{expected_terrain_path}\n\nW tej wersji brak źródła blokuje zapis, żeby nie tworzyć płaskiego terenu.\nRozwiązanie: połóż poprawne pliki tile_X_Y.map.terrain obok .map albo wskaż plik .terrain ręcznie w zakładce Teren i tekstury.')
        source_grid = make_flat_terrain_grid(DEFAULT_TERRAIN_INTERVALS, settings.terrain_default_height)
        stats.terrain_input_found = False
        stats.terrain_source_path = str(expected_terrain_path)
        stats.terrain_resolution = source_grid.intervals
        stats.terrain_used_blank_source = True
        mn, mx, nonzero = terrain_height_stats(source_grid)
        stats.terrain_source_min = mn
        stats.terrain_source_max = mx
        stats.terrain_source_nonzero = nonzero
        stats.warnings.append(f"Nie znaleziono pliku {expected_terrain_path.name}. Użytkownik zezwolił na awaryjny płaski .terrain o wysokości {settings.terrain_default_height:g} m dla wynikowych tile'i.")
        return ({base_coord: source_grid}, {base_coord: expected_terrain_path}, None)
    source_grids: Dict[TileCoord, TerrainGrid] = {}
    template_source_path: Optional[Path] = None
    expected_coord = base_coord
    expected_path = source_paths.get(expected_coord)
    if expected_path is not None:
        template_source_path = expected_path
    else:
        template_source_path = next(iter(source_paths.values()))
    expected_intervals: Optional[int] = None
    all_heights: List[float] = []
    skipped: List[str] = []
    for coord, path in sorted(source_paths.items(), key=lambda item: (item[0].x, item[0].y)):
        grid = read_terrain_grid(path)
        if expected_intervals is None:
            expected_intervals = grid.intervals
        elif grid.intervals != expected_intervals:
            skipped.append(f'{path.name} (N={grid.intervals})')
            continue
        source_grids[coord] = grid
        all_heights.extend(grid.heights)
    if not source_grids:
        raise ValueError('Znaleziono pliki .terrain, ale żaden nie miał zgodnej rozdzielczości siatki.')
    if skipped:
        stats.warnings.append('Pominięto pliki .terrain o innej rozdzielczości niż reszta mozaiki: ' + ', '.join(skipped[:10]) + ('...' if len(skipped) > 10 else ''))
    stats.terrain_input_found = True
    stats.terrain_sources_loaded = len(source_grids)
    stats.terrain_source_path = str(template_source_path) if template_source_path is not None else ''
    stats.terrain_resolution = expected_intervals
    mn = min(all_heights) if all_heights else 0.0
    mx = max(all_heights) if all_heights else 0.0
    nonzero = sum((1 for value in all_heights if abs(value) > 1e-06))
    stats.terrain_source_min = mn
    stats.terrain_source_max = mx
    stats.terrain_source_nonzero = nonzero
    preview = ', '.join((coord.filename() for coord in sorted(source_grids, key=lambda c: (c.x, c.y))[:8]))
    if len(source_grids) > 8:
        preview += f', ... oraz {len(source_grids) - 8} kolejnych'
    stats.terrain_source_tiles_preview = preview
    if settings.terrain_use_all_source_tiles and len(source_grids) > 1:
        stats.warnings.append(f'Teren i tekstury jest próbkowany z mozaiki {len(source_grids)} plików .terrain. To naprawia płaskie braki powstające wtedy, gdy punkt po odwrotnym obrocie wypada w sąsiedni źródłowy tile.')
    elif settings.terrain_use_all_source_tiles and len(source_grids) == 1:
        stats.warnings.append('Włączono tryb mozaiki terenu, ale znaleziono tylko jeden plik .terrain. Fragmenty, które po odwrotnym obrocie wypadają poza ten jeden źródłowy tile, nadal będą miały wysokość domyślną.')
    if abs(mx - mn) <= 1e-06:
        stats.warnings.append(f'Źródłowa mozaika .terrain wygląda na płaską: min={mn:.6f}, max={mx:.6f}. Jeżeli teren w OMSI nie powinien być płaski, wybrano zły folder albo zły plik .terrain.')
    return (source_grids, source_paths, template_source_path)

def build_rotated_terrain_outputs(input_path: Path, base_coord: TileCoord, coords: Iterable[TileCoord], settings: RotateSettings, stats: RotationStats) -> Dict[TileCoord, bytes]:
    target_coords = set(coords)
    needed_source_coords = source_terrain_coords_needed_for_target_tiles(base_coord, target_coords, settings)
    source_grids, _source_paths, _template_path = load_terrain_source_mosaic(input_path, base_coord, settings, stats, needed_source_coords)
    outputs: Dict[TileCoord, bytes] = {}
    sample_grid = next(iter(source_grids.values()))
    n = sample_grid.intervals
    width = n + 1
    step = settings.tile_size / n
    for coord in sorted(target_coords, key=lambda c: (c.x, c.y)):
        off_x = coord.x - base_coord.x
        off_y = coord.y - base_coord.y
        out_heights: List[float] = []
        for row in range(width):
            local_y = row * step
            global_like_y = off_y * settings.tile_size + local_y
            for col in range(width):
                local_x = col * step
                global_like_x = off_x * settings.tile_size + local_x
                src_x, src_y = inverse_rotate_point(global_like_x, global_like_y, settings)
                height = sample_terrain_mosaic_height(source_grids, base_coord, src_x, src_y, settings) + float(getattr(settings, 'terrain_height_bias', 0.0))
                out_heights.append(height)
        if getattr(settings, 'terrain_anti_spike_filter', True):
            out_heights = soften_isolated_terrain_spikes(out_heights, n)
        out_grid = TerrainGrid(intervals=n, heights=out_heights)
        out_min, out_max, out_nonzero = terrain_height_stats(out_grid)
        if abs(out_max - out_min) > 1e-06:
            stats.terrain_output_nonflat_files += 1
        stats.terrain_output_total_nonzero += out_nonzero
        outputs[coord] = terrain_grid_to_bytes(out_grid)
    stats.terrain_files_written = len(outputs)
    if stats.terrain_files_written and stats.terrain_output_nonflat_files == 0 and (not stats.terrain_used_blank_source):
        stats.warnings.append('Wszystkie wygenerowane pliki .terrain wyszły płaskie mimo znalezionego źródła. To zwykle oznacza zły folder/plik .terrain, zły punkt obrotu albo brak niezerowych wysokości w obracanym fragmencie.')
    return outputs

def build_terrain_rdy_bytes_from_template(grid: TerrainGrid, template_data: bytes, tile_size: float) -> bytes:
    vertex_count = (grid.intervals + 1) * (grid.intervals + 1)
    vertices_start = 13
    vertices_end = vertices_start + vertex_count * 8 * 4
    if len(template_data) < vertices_end:
        raise ValueError('Źródłowy .terrain_0.rdy jest za krótki względem rozdzielczości .terrain.')
    stored_vertex_count = struct.unpack('<I', template_data[9:13])[0]
    if stored_vertex_count != vertex_count:
        raise ValueError(f'Źródłowy .terrain_0.rdy ma {stored_vertex_count} wierzchołków, a .terrain wymaga {vertex_count}.')
    width = grid.intervals + 1
    step = tile_size / grid.intervals
    vertex_bytes = bytearray()
    for row in range(width):
        local_y = row * step
        for col in range(width):
            local_x = col * step
            height = grid.heights[row * width + col]
            vertex_bytes.extend(struct.pack('<8f', float(height), float(local_x), float(local_y), -0.0, -0.0, -1.0, float(local_x), float(local_y)))
    return template_data[:vertices_start] + bytes(vertex_bytes) + template_data[vertices_end:]

def build_rotated_terrain_rdy_outputs(terrain_outputs: Dict[TileCoord, bytes], terrain_source_path: Optional[Path], settings: RotateSettings, stats: RotationStats) -> Dict[TileCoord, bytes]:
    if not settings.generate_terrain_rdy:
        stats.warnings.append('Generowanie .terrain_0.rdy jest wyłączone — OMSI/edytor będzie musiał sam odbudować cache terenu.')
        return {}
    if not terrain_outputs or terrain_source_path is None or stats.terrain_used_blank_source:
        return {}
    source_rdy = terrain_rdy_path_for_terrain_path(terrain_source_path)
    if not source_rdy.exists() or not source_rdy.is_file():
        stats.warnings.append(f'Nie znaleziono źródłowego {source_rdy.name}. Program zapisze .terrain, ale nie utworzy .terrain_0.rdy. Jeżeli OMSI pokaże płaski teren, otwórz wynik w edytorze i zapisz mapę, żeby odbudować cache.')
        return {}
    template_data = source_rdy.read_bytes()
    outputs: Dict[TileCoord, bytes] = {}
    try:
        for coord, terrain_data in terrain_outputs.items():
            grid = terrain_grid_from_bytes(terrain_data, coord.filename() + '.terrain')
            outputs[coord] = build_terrain_rdy_bytes_from_template(grid, template_data, settings.tile_size)
    except Exception as exc:
        stats.warnings.append(f'Nie udało się zbudować .terrain_0.rdy ze źródłowego {source_rdy.name}: {exc}. Pliki i tryb .terrain zostaną zapisane, ale OMSI może wymagać odbudowy cache w edytorze.')
        return {}
    stats.terrain_rdy_source_path = str(source_rdy)
    stats.terrain_rdy_files_written = len(outputs)
    return outputs

def companion_bitmap_paths_for_input(input_path: Path) -> List[Path]:
    result: List[Path] = []
    seen = set()

    def add_if_image(candidate: Path) -> None:
        if not candidate.is_file():
            return
        if candidate.suffix.lower() not in TERRAIN_IMAGE_EXTENSIONS:
            return
        key = str(candidate.resolve(strict=False)).lower()
        if key not in seen:
            seen.add(key)
            result.append(candidate)
    adjacent_prefix = input_path.name + '.'
    for candidate in input_path.parent.iterdir():
        if candidate.name.startswith(adjacent_prefix):
            add_if_image(candidate)
    texture_map_dir = input_path.parent / 'texture' / 'map'
    if texture_map_dir.exists() and texture_map_dir.is_dir():
        prefixes = (input_path.name + '.', input_path.name + '_', input_path.stem + '.', input_path.stem + '_', input_path.stem + '-')
        for candidate in texture_map_dir.iterdir():
            if candidate.name.startswith(prefixes):
                add_if_image(candidate)
    return sorted(result, key=lambda p: str(p).lower())

def output_bitmap_path_for_source(input_path: Path, source_bitmap: Path, output_folder: Path, coord: TileCoord) -> Path:
    texture_map_dir = input_path.parent / 'texture' / 'map'
    try:
        in_texture_map = source_bitmap.parent.resolve(strict=False) == texture_map_dir.resolve(strict=False)
    except RuntimeError:
        in_texture_map = False
    source_name = source_bitmap.name
    if source_name.startswith(input_path.name):
        suffix = source_name[len(input_path.name):]
        target_name = f'{coord.filename()}{suffix}'
    elif source_name.startswith(input_path.stem):
        suffix = source_name[len(input_path.stem):]
        target_name = f'tile_{coord.x}_{coord.y}{suffix}'
    else:
        target_name = f'{coord.filename()}{source_bitmap.suffix}'
    if in_texture_map:
        return output_folder / 'texture' / 'map' / target_name
    return output_folder / target_name

def sample_image_bilinear(image, x: float, y: float):
    width, height = image.size
    if x < 0.0 or y < 0.0 or x > width - 1 or (y > height - 1):
        return (0, 0, 0, 0)
    x0 = int(math.floor(x))
    y0 = int(math.floor(y))
    x1 = min(x0 + 1, width - 1)
    y1 = min(y0 + 1, height - 1)
    tx = x - x0
    ty = y - y0
    p00 = image.getpixel((x0, y0))
    p10 = image.getpixel((x1, y0))
    p01 = image.getpixel((x0, y1))
    p11 = image.getpixel((x1, y1))
    out = []
    for k in range(4):
        v0 = p00[k] * (1.0 - tx) + p10[k] * tx
        v1 = p01[k] * (1.0 - tx) + p11[k] * tx
        out.append(int(round(v0 * (1.0 - ty) + v1 * ty)))
    return tuple(out)

@dataclass
class DDSA8Image:
    width: int
    height: int
    header: bytes
    pixels: bytes
    source_path: Optional[Path] = None

def terrain_paint_dds_layer_for_path(path: Path) -> Optional[int]:
    match = TERRAIN_PAINT_DDS_RE.match(path.name)
    if not match:
        return None
    return int(match.group(3))

def is_terrain_paint_dds(path: Path) -> bool:
    return path.suffix.lower() == '.dds' and terrain_paint_dds_layer_for_path(path) is not None

def read_dds_a8(path: Path) -> DDSA8Image:
    data = path.read_bytes()
    if len(data) < 128 or data[:4] != b'DDS ':
        raise ValueError('to nie jest poprawny plik DDS')
    header_size = struct.unpack_from('<I', data, 4)[0]
    if header_size != 124:
        raise ValueError(f'nieoczekiwany rozmiar nagłówka DDS: {header_size}')
    height = struct.unpack_from('<I', data, 12)[0]
    width = struct.unpack_from('<I', data, 16)[0]
    pf_off = 4 + 72
    pf_size, pf_flags, _fourcc, rgb_bit_count, _r_mask, _g_mask, _b_mask, a_mask = struct.unpack_from('<8I', data, pf_off)
    if pf_size != 32:
        raise ValueError(f'nieoczekiwany rozmiar DDS_PIXELFORMAT: {pf_size}')
    if not pf_flags & 2 or rgb_bit_count != 8 or a_mask != 255:
        raise ValueError(f'obsługiwane są tylko nieskompresowane maski DDS A8/alpha-only (flags={pf_flags}, bpp={rgb_bit_count}, amask={a_mask:#x})')
    payload_len = int(width) * int(height)
    if len(data) < 128 + payload_len:
        raise ValueError(f'DDS jest za krótki: potrzeba {payload_len} bajtów maski')
    return DDSA8Image(int(width), int(height), data[:128], data[128:128 + payload_len], path)

def dds_a8_to_bytes(mask: DDSA8Image, pixels: bytes) -> bytes:
    if len(pixels) != mask.width * mask.height:
        raise ValueError('liczba pikseli nie pasuje do rozmiaru DDS')
    return mask.header + bytes(pixels)

def dds_a8_to_bytes_with_size(template: DDSA8Image, width: int, height: int, pixels: bytes) -> bytes:
    width = int(width)
    height = int(height)
    if width <= 0 or height <= 0:
        raise ValueError(f'niepoprawny rozmiar DDS: {width}x{height}')
    if len(pixels) != width * height:
        raise ValueError(f'liczba pikseli nie pasuje do rozmiaru DDS {width}x{height}')
    if width == template.width and height == template.height:
        return template.header + bytes(pixels)
    header = bytearray(template.header)
    if len(header) < 128 or header[:4] != b'DDS ':
        header = bytearray(128)
        header[:4] = b'DDS '
        struct.pack_into('<I', header, 4, 124)
        struct.pack_into('<I', header, 8, 4111)
        struct.pack_into('<I', header, 76, 32)
        struct.pack_into('<I', header, 80, 2)
        struct.pack_into('<I', header, 88, 8)
        struct.pack_into('<I', header, 104, 255)
        struct.pack_into('<I', header, 108, 4096)
    struct.pack_into('<I', header, 12, height)
    struct.pack_into('<I', header, 16, width)
    struct.pack_into('<I', header, 20, width)
    struct.pack_into('<I', header, 24, 0)
    struct.pack_into('<I', header, 28, 0)
    struct.pack_into('<I', header, 76, 32)
    struct.pack_into('<I', header, 80, 2)
    struct.pack_into('<I', header, 84, 0)
    struct.pack_into('<I', header, 88, 8)
    struct.pack_into('<I', header, 92, 0)
    struct.pack_into('<I', header, 96, 0)
    struct.pack_into('<I', header, 100, 0)
    struct.pack_into('<I', header, 104, 255)
    return bytes(header) + bytes(pixels)

def texture_pixel_y_to_local_y(pixel_y: float, height: int, tile_size: float) -> float:
    return tile_size - (pixel_y + 0.5) / height * tile_size

def local_y_to_texture_pixel_y(local_y: float, height: int, tile_size: float) -> float:
    return (tile_size - local_y) / tile_size * height - 0.5

def sample_dds_a8_bilinear(pixels: bytes, width: int, height: int, x: float, y: float) -> int:
    if width <= 0 or height <= 0:
        return 0
    if x < -0.5 or y < -0.5 or x > width - 0.5 or (y > height - 0.5):
        return 0
    x = min(max(x, 0.0), width - 1.0)
    y = min(max(y, 0.0), height - 1.0)
    x0 = int(math.floor(x))
    y0 = int(math.floor(y))
    x1 = min(x0 + 1, width - 1)
    y1 = min(y0 + 1, height - 1)
    tx = x - x0
    ty = y - y0
    p00 = pixels[y0 * width + x0]
    p10 = pixels[y0 * width + x1]
    p01 = pixels[y1 * width + x0]
    p11 = pixels[y1 * width + x1]
    v0 = p00 * (1.0 - tx) + p10 * tx
    v1 = p01 * (1.0 - tx) + p11 * tx
    return max(0, min(255, int(round(v0 * (1.0 - ty) + v1 * ty))))

def sample_dds_a8_conservative(pixels: bytes, width: int, height: int, x: float, y: float, settings: RotateSettings) -> int:
    if not getattr(settings, 'terrain_paint_dds_conservative_sampling', True) or not is_non_right_angle(settings.angle_deg):
        return sample_dds_a8_bilinear(pixels, width, height, x, y)
    best = sample_dds_a8_bilinear(pixels, width, height, x, y)
    for ox, oy in ((-0.32, 0.0), (0.32, 0.0), (0.0, -0.32), (0.0, 0.32)):
        value = sample_dds_a8_bilinear(pixels, width, height, x + ox, y + oy)
        if value > best:
            best = value
            if best >= 255:
                return 255
    return best

def close_tiny_dds_mask_gaps(pixels: bytes, width: int, height: int) -> bytes:
    src = pixels if isinstance(pixels, (bytes, bytearray)) else bytes(pixels)
    out = bytearray(src)
    if width < 3 or height < 3:
        return bytes(out)
    for y in range(1, height - 1):
        row = y * width
        for x in range(1, width - 1):
            idx = row + x
            if src[idx] != 0:
                continue
            l = src[idx - 1]
            r = src[idx + 1]
            u = src[idx - width]
            d = src[idx + width]
            ul = src[idx - width - 1]
            ur = src[idx - width + 1]
            dl = src[idx + width - 1]
            dr = src[idx + width + 1]
            candidates = []
            if l and r:
                candidates.append(min(l, r))
            if u and d:
                candidates.append(min(u, d))
            if ul and dr:
                candidates.append(min(ul, dr))
            if ur and dl:
                candidates.append(min(ur, dl))
            nonzero = [v for v in (l, r, u, d, ul, ur, dl, dr) if v]
            if len(nonzero) >= 5:
                candidates.append(max(nonzero))
            if candidates:
                out[idx] = max(candidates)
    return bytes(out)

def splat_dds_value_to_output(outputs: Dict[TileCoord, bytearray], coord: TileCoord, local_x: float, local_y: float, value: int, width: int, height: int, tile_size: float, settings: RotateSettings, allowed_targets: Optional[set[TileCoord]]=None) -> None:
    if value <= 0:
        return
    px_f = local_x / tile_size * width - 0.5
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        py_f = (tile_size - local_y) / tile_size * height - 0.5
    else:
        py_f = local_y / tile_size * height - 0.5
    cx = int(round(px_f))
    cy = int(round(py_f))
    candidates = [(cx, cy)]
    frac_x = abs(px_f - cx)
    frac_y = abs(py_f - cy)
    if frac_x > 0.46:
        candidates.append((cx + (1 if px_f > cx else -1), cy))
    if frac_y > 0.46:
        candidates.append((cx, cy + (1 if py_f > cy else -1)))
    if frac_x > 0.46 and frac_y > 0.46:
        candidates.append((cx + (1 if px_f > cx else -1), cy + (1 if py_f > cy else -1)))
    for xx, yy in candidates:
        extra_y = 0
        local_yy = yy
        if local_yy < 0:
            extra_y = 1 if getattr(settings, 'terrain_paint_dds_flip_y', False) else -1
            local_yy += height
        elif local_yy >= height:
            extra_y = -1 if getattr(settings, 'terrain_paint_dds_flip_y', False) else 1
            local_yy -= height
        if local_yy < 0 or local_yy >= height:
            continue
        extra_x = 0
        local_xx = xx
        if local_xx < 0:
            extra_x = -1
            local_xx += width
        elif local_xx >= width:
            extra_x = 1
            local_xx -= width
        if local_xx < 0 or local_xx >= width:
            continue
        target_coord = TileCoord(coord.x + extra_x, coord.y + extra_y)
        if allowed_targets is not None and target_coord not in allowed_targets:
            continue
        arr = outputs.get(target_coord)
        if arr is None:
            continue
        idx = local_yy * width + local_xx
        if value > arr[idx]:
            arr[idx] = value

def bleed_dds_edges_between_tiles(outputs: Dict[TileCoord, bytearray], width: int, height: int) -> None:
    coords = list(outputs.keys())
    for coord in coords:
        arr = outputs.get(coord)
        if arr is None:
            continue
        right = outputs.get(TileCoord(coord.x + 1, coord.y))
        if right is not None:
            for y in range(height):
                v = arr[y * width + (width - 1)]
                if v > right[y * width]:
                    right[y * width] = v
        left = outputs.get(TileCoord(coord.x - 1, coord.y))
        if left is not None:
            for y in range(height):
                v = arr[y * width]
                idx = y * width + (width - 1)
                if v > left[idx]:
                    left[idx] = v
        up = outputs.get(TileCoord(coord.x, coord.y + 1))
        if up is not None:
            for x in range(width):
                v = arr[x]
                idx = (height - 1) * width + x
                if v > up[idx]:
                    up[idx] = v
        down = outputs.get(TileCoord(coord.x, coord.y - 1))
        if down is not None:
            base = (height - 1) * width
            for x in range(width):
                v = arr[base + x]
                if v > down[x]:
                    down[x] = v

def apply_forward_splat_single_dds(outputs: Dict[TileCoord, bytearray], mask: DDSA8Image, base_coord: TileCoord, settings: RotateSettings, allowed_targets: Optional[set[TileCoord]]=None) -> None:
    width, height = (mask.width, mask.height)
    if not any(mask.pixels):
        return
    step_x = settings.tile_size / width
    step_y = settings.tile_size / height
    for py in range(height):
        for px in range(width):
            value = mask.pixels[py * width + px]
            if value <= 0:
                continue
            local_x = (px + 0.5) * step_x
            local_y = texture_pixel_y_to_local_y(py, height, settings.tile_size) if getattr(settings, 'terrain_paint_dds_flip_y', False) else (py + 0.5) * step_y
            new_x, new_y = rotate_point(local_x, local_y, settings)
            off_x, out_local_x = split_to_tile_offset(new_x, settings.tile_size)
            off_y, out_local_y = split_to_tile_offset(new_y, settings.tile_size)
            target_coord = offset_to_coord(base_coord, off_x, off_y)
            splat_dds_value_to_output(outputs, target_coord, out_local_x, out_local_y, value, width, height, settings.tile_size, settings, allowed_targets)

def soften_isolated_terrain_spikes(heights: Sequence[float], intervals: int, threshold: float=0.08) -> List[float]:
    width = intervals + 1
    if width < 3:
        return list(heights)
    out = list(heights)
    src = list(heights)
    for row in range(1, width - 1):
        for col in range(1, width - 1):
            idx = row * width + col
            h = src[idx]
            neigh = [src[(row - 1) * width + col - 1], src[(row - 1) * width + col], src[(row - 1) * width + col + 1], src[row * width + col - 1], src[row * width + col + 1], src[(row + 1) * width + col - 1], src[(row + 1) * width + col], src[(row + 1) * width + col + 1]]
            max_neigh = max(neigh)
            if h > max_neigh + threshold:
                out[idx] = max_neigh + threshold
    return out

def sample_dds_a8_coverage(pixels: bytes, width: int, height: int, x: float, y: float) -> int:
    offsets = ((0.0, 0.0), (-0.22, 0.0), (0.22, 0.0), (0.0, -0.22), (0.0, 0.22))
    best = 0
    for dx, dy in offsets:
        v = sample_dds_a8_bilinear(pixels, width, height, x + dx, y + dy)
        if v > best:
            best = v
            if best >= 255:
                return 255
    return best

def dds_needs_resampling_safety(settings: RotateSettings) -> bool:
    angle = abs(float(getattr(settings, 'angle_deg', 0.0))) % 360.0
    return min(angle, 360.0 - angle) > 1e-07

def sample_dds_a8_for_rotation(pixels: bytes, width: int, height: int, x: float, y: float, settings: RotateSettings) -> int:
    if not getattr(settings, 'terrain_paint_dds_conservative_sampling', True) or not is_non_right_angle(settings.angle_deg):
        return sample_dds_a8_bilinear(pixels, width, height, x, y)
    return sample_dds_a8_coverage(pixels, width, height, x, y)

def binarize_dds_a8_mask(pixels: bytes, threshold: int=128) -> bytes:
    return bytes((255 if value >= threshold else 0 for value in pixels))

def _dds_max_filter_3x3(pixels: bytes, width: int, height: int) -> bytes:
    src = pixels
    out = bytearray(len(src))
    for y in range(height):
        row_base = y * width
        y0 = max(0, y - 1)
        y1 = min(height - 1, y + 1)
        for x in range(width):
            x0 = max(0, x - 1)
            x1 = min(width - 1, x + 1)
            best = 0
            for yy in range(y0, y1 + 1):
                base = yy * width
                for xx in range(x0, x1 + 1):
                    v = src[base + xx]
                    if v > best:
                        best = v
            out[row_base + x] = best
    return bytes(out)

def _dds_min_filter_3x3(pixels: bytes, width: int, height: int) -> bytes:
    src = pixels
    out = bytearray(len(src))
    for y in range(height):
        row_base = y * width
        y0 = max(0, y - 1)
        y1 = min(height - 1, y + 1)
        for x in range(width):
            x0 = max(0, x - 1)
            x1 = min(width - 1, x + 1)
            best = 255
            for yy in range(y0, y1 + 1):
                base = yy * width
                for xx in range(x0, x1 + 1):
                    v = src[base + xx]
                    if v < best:
                        best = v
            out[row_base + x] = best
    return bytes(out)

def close_dds_a8_small_gaps(pixels: bytes, width: int, height: int, settings: RotateSettings) -> bytes:
    if not getattr(settings, 'terrain_paint_dds_close_gaps', True):
        return pixels
    if not is_non_right_angle(getattr(settings, 'angle_deg', 0.0)):
        return pixels
    if not any(pixels):
        return pixels
    return _dds_min_filter_3x3(_dds_max_filter_3x3(pixels, width, height), width, height)

def repair_dds_alpha_gaps(pixels: bytes, width: int, height: int, enabled: bool=True) -> bytes:
    if not enabled:
        return bytes(pixels)
    return close_tiny_dds_mask_gaps(bytes(pixels), width, height)

def repair_dds_alpha_gaps(pixels: bytes, width: int, height: int, enabled: bool=True) -> bytes:
    if not enabled or width < 3 or height < 3 or (not pixels):
        return bytes(pixels)
    src = bytes(pixels)
    out = bytearray(src)
    for y in range(1, height - 1):
        row = y * width
        for x in range(1, width - 1):
            i = row + x
            if src[i] != 0:
                continue
            left = src[i - 1] > 0
            right = src[i + 1] > 0
            up = src[i - width] > 0
            down = src[i + width] > 0
            ul = src[i - width - 1] > 0
            ur = src[i - width + 1] > 0
            dl = src[i + width - 1] > 0
            dr = src[i + width + 1] > 0
            count = int(left) + int(right) + int(up) + int(down) + int(ul) + int(ur) + int(dl) + int(dr)
            if count >= 5 or (left and right) or (up and down) or (ul and dr) or (ur and dl):
                out[i] = 255
    return bytes(out)

def dds_output_pixel_to_local(px: int, py: int, width: int, height: int, tile_size: float, settings: RotateSettings) -> Tuple[float, float]:
    local_x = (px + 0.5) / width * tile_size
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        local_y = tile_size - (py + 0.5) / height * tile_size
    else:
        local_y = (py + 0.5) / height * tile_size
    return (local_x, local_y)

def local_to_dds_source_pixel(local_x: float, local_y: float, width: int, height: int, tile_size: float, settings: RotateSettings) -> Tuple[float, float]:
    src_px = local_x / tile_size * width - 0.5
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        src_py = (tile_size - local_y) / tile_size * height - 0.5
    else:
        src_py = local_y / tile_size * height - 0.5
    return (src_px, src_py)

def rotate_dds_a8_for_coord(mask: DDSA8Image, coord: TileCoord, base_coord: TileCoord, settings: RotateSettings) -> bytes:
    width, height = (mask.width, mask.height)
    needs_safety = dds_needs_resampling_safety(settings)
    if not needs_safety and coord == base_coord and (abs(settings.angle_deg % 360.0) < 1e-07):
        return bytes(mask.pixels)
    out = bytearray(width * height)
    off_x = coord.x - base_coord.x
    off_y = coord.y - base_coord.y
    for py in range(height):
        row_base = py * width
        for px in range(width):
            local_x, local_y = dds_output_pixel_to_local(px, py, width, height, settings.tile_size, settings)
            global_like_x = off_x * settings.tile_size + local_x
            global_like_y = off_y * settings.tile_size + local_y
            src_x_m, src_y_m = inverse_rotate_point(global_like_x, global_like_y, settings)
            if src_x_m < -EPSILON or src_y_m < -EPSILON or src_x_m > settings.tile_size + EPSILON or (src_y_m > settings.tile_size + EPSILON):
                continue
            src_x_m = min(max(src_x_m, 0.0), settings.tile_size)
            src_y_m = min(max(src_y_m, 0.0), settings.tile_size)
            src_px, src_py = local_to_dds_source_pixel(src_x_m, src_y_m, width, height, settings.tile_size, settings)
            out[row_base + px] = sample_dds_a8_for_rotation(mask.pixels, width, height, src_px, src_py, settings)
    pixels = bytes(out)
    if getattr(settings, 'terrain_paint_dds_binary_output', True):
        pixels = binarize_dds_a8_mask(pixels)
    if needs_safety and getattr(settings, 'terrain_paint_dds_repair_gaps', True):
        pixels = repair_dds_alpha_gaps(pixels, width, height, enabled=True)
    if needs_safety and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
        pixels = close_tiny_dds_mask_gaps(pixels, width, height)
    return pixels

def build_rotated_terrain_paint_dds_outputs(input_path: Path, output_folder: Path, base_coord: TileCoord, coords: Iterable[TileCoord], settings: RotateSettings, stats: RotationStats, dds_paths: Optional[Sequence[Path]]=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if dds_paths is None:
        dds_paths = [p for p in companion_bitmap_paths_for_input(input_path) if is_terrain_paint_dds(p)]
    dds_paths = list(dds_paths)
    stats.terrain_paint_dds_inputs_found = len(dds_paths)
    layers = sorted({terrain_paint_dds_layer_for_path(path) for path in dds_paths if terrain_paint_dds_layer_for_path(path) is not None})
    stats.terrain_paint_dds_layers_preview = ', '.join((str(layer) for layer in layers[:20])) + ('...' if len(layers) > 20 else '')
    if not dds_paths:
        return outputs
    target_coords = sorted(set(coords), key=lambda c: (c.x, c.y))
    target_lookup = set(target_coords)
    for dds_path in dds_paths:
        try:
            mask = read_dds_a8(dds_path)
            per_tile: Dict[TileCoord, bytearray] = {}
            for coord in target_coords:
                rotated_pixels = rotate_dds_a8_for_coord(mask, coord, base_coord, settings)
                per_tile[coord] = bytearray(rotated_pixels)
            if getattr(settings, 'terrain_paint_dds_forward_splat', False) and is_non_right_angle(settings.angle_deg):
                apply_forward_splat_single_dds(per_tile, mask, base_coord, settings, target_lookup)
            for coord in target_coords:
                pixels = bytes(per_tile[coord])
                if getattr(settings, 'terrain_paint_dds_binary_output', True):
                    pixels = binarize_dds_a8_mask(pixels)
                if getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True) and is_non_right_angle(settings.angle_deg):
                    pixels = close_tiny_dds_mask_gaps(pixels, mask.width, mask.height)
                if not any(pixels):
                    continue
                out_path = output_bitmap_path_for_source(input_path, dds_path, output_folder, coord)
                outputs[out_path] = dds_a8_to_bytes(mask, pixels)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić maski malowania terenu {dds_path.name}: {exc}')
    stats.terrain_paint_dds_files_written = len(outputs)
    return outputs

def rotate_bitmap_for_coord(image, coord: TileCoord, base_coord: TileCoord, settings: RotateSettings):
    src = image.convert('RGBA')
    width, height = src.size
    out = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    off_x = coord.x - base_coord.x
    off_y = coord.y - base_coord.y
    for py in range(height):
        local_y = texture_pixel_y_to_local_y(py, height, settings.tile_size)
        global_like_y = off_y * settings.tile_size + local_y
        for px in range(width):
            local_x = (px + 0.5) / width * settings.tile_size
            global_like_x = off_x * settings.tile_size + local_x
            src_x_m, src_y_m = inverse_rotate_point(global_like_x, global_like_y, settings)
            if src_x_m < 0.0 or src_y_m < 0.0 or src_x_m > settings.tile_size or (src_y_m > settings.tile_size):
                continue
            src_px = src_x_m / settings.tile_size * width - 0.5
            src_py = local_y_to_texture_pixel_y(src_y_m, height, settings.tile_size)
            out.putpixel((px, py), sample_image_bilinear(src, src_px, src_py))
    return out

def build_rotated_bitmap_outputs(input_path: Path, output_folder: Path, base_coord: TileCoord, coords: Iterable[TileCoord], settings: RotateSettings, stats: RotationStats) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    all_paths = companion_bitmap_paths_for_input(input_path)
    dds_paths = [path for path in all_paths if is_terrain_paint_dds(path)]
    bitmap_paths = [path for path in all_paths if path not in dds_paths]
    if dds_paths:
        outputs.update(build_rotated_terrain_paint_dds_outputs(input_path, output_folder, base_coord, coords, settings, stats, dds_paths=dds_paths))
    stats.bitmap_inputs_found = len(bitmap_paths)
    if not bitmap_paths:
        stats.bitmap_files_written = 0
        return outputs
    if Image is None:
        stats.bitmap_files_skipped += len(bitmap_paths)
        stats.warnings.append("Znaleziono obrazy tekstur/lightmap powiązane z tile'em, ale biblioteka Pillow/PIL nie jest dostępna. Program próbował automatycznie doinstalować Pillow po starcie, ale instalacja się nie udała. Program obrócił .map, .terrain i maski DDS A8, lecz pominął zwykłe obrazy terenu.")
        return outputs
    written_bitmap_outputs = 0
    for bitmap_path in bitmap_paths:
        try:
            image = Image.open(bitmap_path)
            original_mode = image.mode
            for coord in sorted(set(coords), key=lambda c: (c.x, c.y)):
                rotated = rotate_bitmap_for_coord(image, coord, base_coord, settings)
                ext = bitmap_path.suffix.lower()
                save_format = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}.get(ext, 'PNG')
                if save_format in {'BMP', 'JPEG'} or original_mode in {'RGB', 'P'}:
                    rotated_to_save = rotated.convert('RGB')
                else:
                    rotated_to_save = rotated
                buffer = BytesIO()
                rotated_to_save.save(buffer, format=save_format)
                outputs[output_bitmap_path_for_source(input_path, bitmap_path, output_folder, coord)] = buffer.getvalue()
                written_bitmap_outputs += 1
        except Exception as exc:
            stats.bitmap_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić obrazu {bitmap_path.name}: {exc}')
    stats.bitmap_files_written = written_bitmap_outputs
    return outputs

def is_section_header(text: str) -> bool:
    return text.startswith('[') and text.endswith(']')

def starts_new_block(header: str) -> bool:
    return is_section_header(header) and header not in CHILD_SECTION_HEADERS

def block_start_for_header(lines: Sequence[str], header_index: int) -> int:
    if header_index > 0 and LABEL_RE.match(lines[header_index - 1].strip()):
        return header_index - 1
    return header_index

def all_section_blocks(lines: Sequence[str]) -> List[SectionBlock]:
    raw_headers: List[Tuple[int, str, int]] = []
    for i, line in enumerate(lines):
        header = line.strip()
        if header.startswith('[') and header.endswith(']') and (header not in CHILD_SECTION_HEADERS):
            start = i
            if i > 0 and LABEL_RE.match(lines[i - 1].strip()):
                start = i - 1
            raw_headers.append((i, header, start))
    blocks: List[SectionBlock] = []
    for n, (header_index, header, start) in enumerate(raw_headers):
        end = raw_headers[n + 1][2] if n + 1 < len(raw_headers) else len(lines)
        blocks.append(SectionBlock(header=header, header_index=header_index, start_index=start, end_index=end))
    return blocks

def movable_section_blocks(lines: Sequence[str], settings: RotateSettings) -> List[SectionBlock]:
    selected = []
    for block in all_section_blocks(lines):
        if block.header == '[object]' and settings.rotate_objects:
            selected.append(block)
        elif block.header in SPLINE_HEADERS and settings.rotate_splines:
            selected.append(block)
    return selected

def remove_ranges(lines: Sequence[str], ranges: Iterable[Tuple[int, int]]) -> List[str]:
    remove_mask = [False] * len(lines)
    for start, end in ranges:
        start = max(0, start)
        end = min(len(lines), end)
        for i in range(start, end):
            remove_mask[i] = True
    return [line for i, line in enumerate(lines) if not remove_mask[i]]

def strip_movable_blocks_from_template(lines: Sequence[str]) -> List[str]:
    ranges = []
    for block in all_section_blocks(lines):
        if block.header in TEMPLATE_CLEAN_HEADERS:
            ranges.append((block.start_index, block.end_index))
    return remove_ranges(lines, ranges)

def rotate_block(lines: Sequence[str], block: SectionBlock, settings: RotateSettings, base_coord: TileCoord, stats: RotationStats, original_spline_index: Optional[int]=None) -> Optional[RotatedBlock]:
    if block.header == '[object]':
        x_offset, y_offset, rot_offset = (4, 5, 7)
    elif block.header in SPLINE_HEADERS:
        x_offset, y_offset, rot_offset = (6, 8, 9)
    else:
        return None
    x_index = block.header_index + x_offset
    y_index = block.header_index + y_offset
    rot_index = block.header_index + rot_offset
    max_index = max(x_index, y_index, rot_index)
    if max_index >= len(lines) or max_index >= block.end_index:
        stats.parse_errors.append(f'{block.header}, linia {block.line_number}: blok jest krótszy niż oczekiwano. Pominięto.')
        return None
    try:
        x = parse_float_from_map_line(lines[x_index])
        y = parse_float_from_map_line(lines[y_index])
        rotation = parse_float_from_map_line(lines[rot_index])
    except Exception as exc:
        stats.parse_errors.append(f'{block.header}, linia {block.line_number}: nie udało się odczytać x/y/rotation ({exc}). Pominięto.')
        return None
    new_x, new_y = rotate_point(x, y, settings)
    new_rotation = normalize_angle(rotation + rotation_delta_for_map(settings))
    offset_x, local_x = split_to_tile_offset(new_x, settings.tile_size)
    offset_y, local_y = split_to_tile_offset(new_y, settings.tile_size)
    target_coord = offset_to_coord(base_coord, offset_x, offset_y)
    block_lines = list(lines[block.start_index:block.end_index])
    replace_numeric_line_in_block(block_lines, x_index, block.start_index, local_x, settings.precision)
    replace_numeric_line_in_block(block_lines, y_index, block.start_index, local_y, settings.precision)
    replace_numeric_line_in_block(block_lines, rot_index, block.start_index, new_rotation, settings.precision)
    if block.header == '[object]':
        stats.objects_changed += 1
    elif block.header in SPLINE_HEADERS:
        stats.splines_changed += 1
    if (offset_x, offset_y) != (0, 0):
        stats.moved_to_other_tiles += 1
    stats.tile_block_counts[target_coord] = stats.tile_block_counts.get(target_coord, 0) + 1
    return RotatedBlock(block_type=block.header, original_line_number=block.line_number, source_range=(block.start_index, block.end_index), target_coord=target_coord, tile_offset=(offset_x, offset_y), local_x=local_x, local_y=local_y, global_like_x=new_x, global_like_y=new_y, rotation=new_rotation, lines=block_lines, original_spline_index=original_spline_index)

def count_spline_blocks(lines: Sequence[str]) -> int:
    return sum((1 for block in all_section_blocks(lines) if block.header in SPLINE_HEADERS))

def parse_spline_attachment_parent_index(lines: Sequence[str], block: SectionBlock) -> Optional[int]:
    parent_index = block.header_index + 4
    if parent_index >= len(lines) or parent_index >= block.end_index:
        return None
    raw = lines[parent_index].strip()
    try:
        return int(raw)
    except ValueError:
        try:
            value = float(raw.replace(',', '.'))
        except ValueError:
            return None
        if value.is_integer():
            return int(value)
        return None

def replace_spline_attachment_parent_index(block_lines: List[str], block: SectionBlock, new_parent_index: int) -> None:
    parent_abs_index = block.header_index + 4
    local_index = parent_abs_index - block.start_index
    _, ending = split_line_ending(block_lines[local_index])
    if not ending:
        ending = '\n'
    block_lines[local_index] = f'{new_parent_index}{ending}'

def make_moved_spline_attachment_block(original_lines: Sequence[str], block: SectionBlock, target_coord: TileCoord, tile_offset: Tuple[int, int], old_parent_index: int, new_parent_index: int, base_coord: TileCoord, stats: RotationStats) -> RotatedBlock:
    block_lines = list(original_lines[block.start_index:block.end_index])
    replace_spline_attachment_parent_index(block_lines, block, new_parent_index)
    if tile_offset != (0, 0):
        stats.spline_attachments_moved += 1
    stats.spline_attachments_updated += 1
    stats.tile_block_counts[target_coord] = stats.tile_block_counts.get(target_coord, 0) + 1
    return RotatedBlock(block_type='[splineAttachement]', original_line_number=block.line_number, source_range=(block.start_index, block.end_index), target_coord=target_coord, tile_offset=tile_offset, local_x=0.0, local_y=0.0, global_like_x=0.0, global_like_y=0.0, rotation=0.0, lines=block_lines, parent_spline_index=old_parent_index)

def parse_block_int_at_offset(lines: Sequence[str], block: SectionBlock, offset: int) -> Optional[int]:
    index = block.header_index + offset
    if index >= len(lines) or index >= block.end_index:
        return None
    try:
        return parse_int_from_map_line(lines[index])
    except Exception:
        return None

def parse_attach_object_ids(lines: Sequence[str], block: SectionBlock) -> Tuple[Optional[int], Optional[int]]:
    if block.header != '[attachObj]':
        return (None, None)
    object_id = parse_block_int_at_offset(lines, block, 3)
    parent_object_id = parse_block_int_at_offset(lines, block, 4)
    return (object_id, parent_object_id)

def parse_spline_repeater_reference_indices(lines: Sequence[str], block: SectionBlock, original_spline_count: int) -> List[Tuple[int, int]]:
    if block.header != '[splineAttachement_repeater]':
        return []
    value = parse_block_int_at_offset(lines, block, 6)
    if value is None:
        return []
    if 0 <= value < original_spline_count:
        return [(6, value)]
    return []

def replace_spline_repeater_reference_indices(block_lines: List[str], block: SectionBlock, replacements: Sequence[Tuple[int, int]]) -> None:
    for offset, new_index in replacements:
        replace_text_line_in_block(block_lines, block.header_index + offset, block.start_index, str(new_index))

def make_moved_spline_repeater_block(original_lines: Sequence[str], block: SectionBlock, target_coord: TileCoord, tile_offset: Tuple[int, int], old_references: Sequence[Tuple[int, int]], new_references: Sequence[Tuple[int, int]], stats: RotationStats) -> RotatedBlock:
    block_lines = list(original_lines[block.start_index:block.end_index])
    replace_spline_repeater_reference_indices(block_lines, block, new_references)
    if tile_offset != (0, 0):
        stats.spline_attachment_repeaters_moved += 1
    stats.spline_attachment_repeaters_updated += 1
    stats.tile_block_counts[target_coord] = stats.tile_block_counts.get(target_coord, 0) + 1
    first_old_reference = old_references[0][1] if old_references else None
    return RotatedBlock(block_type='[splineAttachement_repeater]', original_line_number=block.line_number, source_range=(block.start_index, block.end_index), target_coord=target_coord, tile_offset=tile_offset, local_x=0.0, local_y=0.0, global_like_x=0.0, global_like_y=0.0, rotation=0.0, lines=block_lines, parent_spline_index=first_old_reference)

def make_moved_attach_object_block(original_lines: Sequence[str], block: SectionBlock, target_coord: TileCoord, tile_offset: Tuple[int, int], object_id: int, parent_object_id: int, stats: RotationStats) -> RotatedBlock:
    block_lines = list(original_lines[block.start_index:block.end_index])
    if tile_offset != (0, 0):
        stats.attach_objects_moved += 1
    stats.attach_objects_updated += 1
    stats.tile_block_counts[target_coord] = stats.tile_block_counts.get(target_coord, 0) + 1
    return RotatedBlock(block_type='[attachObj]', original_line_number=block.line_number, source_range=(block.start_index, block.end_index), target_coord=target_coord, tile_offset=tile_offset, local_x=0.0, local_y=0.0, global_like_x=0.0, global_like_y=0.0, rotation=0.0, lines=block_lines, parent_spline_index=parent_object_id)

def target_for_spline_index(spline_index: int, base_coord: TileCoord, rotated_splines_by_original_index: Dict[int, RotatedBlock]) -> Tuple[TileCoord, Tuple[int, int]]:
    rotated = rotated_splines_by_original_index.get(spline_index)
    if rotated is None:
        return (base_coord, (0, 0))
    return (rotated.target_coord, rotated.tile_offset)

def assign_spline_indices_for_rotated_blocks(original_spline_count: int, rotated_splines_by_original_index: Dict[int, RotatedBlock], base_coord: TileCoord, noncentral_base_lines: Dict[TileCoord, List[str]]) -> Dict[int, int]:
    new_index_by_original: Dict[int, int] = {}
    central_index = 0
    for original_index in range(original_spline_count):
        rotated = rotated_splines_by_original_index.get(original_index)
        if rotated is not None:
            if rotated.target_coord == base_coord:
                new_index_by_original[original_index] = central_index
                central_index += 1
            else:
                continue
        else:
            new_index_by_original[original_index] = central_index
            central_index += 1
    by_target: Dict[TileCoord, List[Tuple[int, RotatedBlock]]] = {}
    for original_index, rotated in rotated_splines_by_original_index.items():
        if rotated.target_coord != base_coord:
            by_target.setdefault(rotated.target_coord, []).append((original_index, rotated))
    for coord, items in by_target.items():
        base_count = count_spline_blocks(noncentral_base_lines.get(coord, []))
        next_index = base_count
        for original_index, _rotated in sorted(items, key=lambda item: item[0]):
            new_index_by_original[original_index] = next_index
            next_index += 1
    return new_index_by_original

def append_blocks_to_lines(base_lines: List[str], blocks: Sequence[RotatedBlock], line_ending: str) -> List[str]:
    output = list(base_lines)
    if not blocks:
        return output

    def ensure_blank_line() -> None:
        if not output:
            return
        if output[-1].strip() != '':
            output.append(line_ending)
    ensure_blank_line()
    for block in blocks:
        ensure_blank_line()
        output.extend(block.lines)
        if output and (not split_line_ending(output[-1])[1]):
            output[-1] = output[-1] + line_ending
        if output and output[-1].strip() != '':
            output.append(line_ending)
    return output

def build_minimal_blank_tile_lines(line_ending: str) -> List[str]:
    created = _dt.datetime.now().strftime('%d.%m.%Y %H:%M:%S')
    return [f'File created by OMSI 2 smart tile rotator on {created}{line_ending}', line_ending, f'[version]{line_ending}', f'14{line_ending}', line_ending, f'[terrain]{line_ending}', line_ending, line_ending, f'[variable_terrainlightmap]{line_ending}', line_ending, f'[variable_terrain]{line_ending}', line_ending]

def choose_base_for_new_tile(coord: TileCoord, input_path: Path, output_folder: Path, template_path: Optional[Path], input_encoding: EncodingInfo, settings: RotateSettings, stats: RotationStats, fallback_line_ending: str) -> Tuple[List[str], EncodingInfo, str]:
    source_dir = input_path.parent
    neighbor_path = source_dir / coord.filename()
    if settings.use_source_neighbor_templates and neighbor_path.exists() and neighbor_path.is_file():
        lines, info = read_map_lines(neighbor_path)
        if settings.clean_template_movable_blocks:
            lines = strip_movable_blocks_from_template(lines)
        stats.warnings.append(f"{coord.filename()}: użyto istniejącego sąsiedniego tile'a jako bazy. Ten plik może zawierać nieobrócony teren albo inne sekcje nieruchome, więc efekt może nie wyglądać jak pusty tile.")
        return (lines, info, f'szablon z istniejącego sąsiada: {neighbor_path}')
    if settings.use_blank_template and template_path is not None:
        lines, info = read_map_lines(template_path)
        if settings.clean_template_movable_blocks:
            lines = strip_movable_blocks_from_template(lines)
        return (lines, info, f'wybrany szablon pustego kafla: {template_path}')
    if settings.use_minimal_blank_when_needed:
        stats.warnings.append(f"Dla {coord.filename()} użyto minimalnego pustego tile'a wygenerowanego przez program. Najpewniejszy efekt w OMSI daje własny pusty tile z edytora jako szablon.")
        return (build_minimal_blank_tile_lines(fallback_line_ending), input_encoding, 'minimalny pusty tile wygenerowany przez program')
    raise ValueError(f'Brak bazy dla nowego kafla {coord.filename()}.\nWłącz minimalny pusty tile albo wskaż szablon pustego pliku .map.')

def build_rotation_plan(input_path: Path, output_folder: Path, settings: RotateSettings, template_path: Optional[Path]=None) -> RotationPlan:
    base_coord = parse_tile_coord_from_name(input_path)
    original_lines, input_encoding = read_map_lines(input_path)
    stats = RotationStats(input_encoding_label=input_encoding.label, lines_total=len(original_lines))
    if is_non_right_angle(settings.angle_deg) and (not settings.rotate_terrain):
        stats.warnings.append('Kąt nie jest 0/90/180/270, a obrót .map.terrain jest wyłączony. Obiekty i spliny zostaną obrócone, ale teren pozostanie nieprzemapowany.')
    if settings.use_source_neighbor_templates:
        stats.warnings.append("Włączono używanie istniejących sąsiednich tile'i jako bazy. To może mieszać nieobrócony teren sąsiadów z obróconymi obiektami/splinami. Dla pustych niebieskich tile'i bezpieczniej zostawić tę opcję wyłączoną i użyć pustego szablonu albo minimalnego pustego tile'a.")
    line_ending = dominant_line_ending(original_lines)
    section_blocks = all_section_blocks(original_lines)
    spline_index_by_block_start: Dict[int, int] = {}
    spline_blocks_by_original_index: Dict[int, SectionBlock] = {}
    original_spline_count = 0
    for block in section_blocks:
        if block.header == '[object]':
            stats.objects_found += 1
        elif block.header in SPLINE_HEADERS:
            stats.splines_found += 1
            spline_index_by_block_start[block.start_index] = original_spline_count
            spline_blocks_by_original_index[original_spline_count] = block
            original_spline_count += 1
        elif block.header == '[splineAttachement]':
            stats.spline_attachments_found += 1
        elif block.header == '[splineAttachement_repeater]':
            stats.spline_attachment_repeaters_found += 1
        elif block.header == '[attachObj]':
            stats.attach_objects_found += 1
    object_blocks_by_id: Dict[int, SectionBlock] = {}
    attach_obj_blocks_by_id: Dict[int, SectionBlock] = {}
    seen_object_ids: Dict[int, str] = {}
    for block in section_blocks:
        if block.header == '[object]':
            object_id = parse_block_int_at_offset(original_lines, block, 3)
            if object_id is None:
                stats.warnings.append(f'[object], linia {block.line_number}: nie udało się odczytać ID obiektu; [attachObj] nie będzie mógł się do niego przypiąć.')
                continue
            if object_id in seen_object_ids:
                stats.warnings.append(f'ID obiektu {object_id} występuje więcej niż raz ({seen_object_ids[object_id]} oraz [object] linia {block.line_number}). [attachObj] z takim rodzicem może być niejednoznaczny.')
            seen_object_ids[object_id] = f'[object] linia {block.line_number}'
            object_blocks_by_id[object_id] = block
        elif block.header == '[attachObj]':
            object_id, parent_id = parse_attach_object_ids(original_lines, block)
            if object_id is None:
                stats.warnings.append(f'[attachObj], linia {block.line_number}: nie udało się odczytać ID obiektu przypiętego.')
                continue
            if object_id in seen_object_ids:
                stats.warnings.append(f'ID obiektu {object_id} występuje więcej niż raz ({seen_object_ids[object_id]} oraz [attachObj] linia {block.line_number}).')
            seen_object_ids[object_id] = f'[attachObj] linia {block.line_number}'
            attach_obj_blocks_by_id[object_id] = block
    movable_blocks: List[SectionBlock] = []
    for block in section_blocks:
        if block.header == '[object]' and settings.rotate_objects:
            movable_blocks.append(block)
        elif block.header in SPLINE_HEADERS and settings.rotate_splines:
            movable_blocks.append(block)
    rotated_blocks: List[RotatedBlock] = []
    rotated_splines_by_original_index: Dict[int, RotatedBlock] = {}
    rotated_objects_by_id: Dict[int, RotatedBlock] = {}
    for block in movable_blocks:
        rotated = rotate_block(original_lines, block, settings, base_coord, stats)
        if rotated is not None:
            if block.header in SPLINE_HEADERS:
                original_index = spline_index_by_block_start.get(block.start_index)
                if original_index is not None:
                    rotated.original_spline_index = original_index
                    rotated_splines_by_original_index[original_index] = rotated
            elif block.header == '[object]':
                object_id = parse_block_int_at_offset(original_lines, block, 3)
                if object_id is not None:
                    rotated_objects_by_id[object_id] = rotated
            rotated_blocks.append(rotated)
    by_target: Dict[TileCoord, List[RotatedBlock]] = {}
    for block in rotated_blocks:
        by_target.setdefault(block.target_coord, []).append(block)
    desired_coords = set(by_target.keys())
    desired_coords.add(base_coord)
    if settings.create_footprint_tiles:
        desired_coords.update(rotated_footprint_tile_coords(base_coord, settings))
    noncentral_base_lines: Dict[TileCoord, List[str]] = {}
    noncentral_encodings: Dict[TileCoord, EncodingInfo] = {}
    noncentral_sources: Dict[TileCoord, str] = {}
    for coord in sorted(desired_coords, key=lambda c: (c.x, c.y)):
        if coord == base_coord:
            continue
        if settings.rotate_terrain:
            base_lines = strip_movable_blocks_from_template(original_lines)
            enc = input_encoding
            source_desc = 'szablon terenu z kafla wejściowego, po usunięciu obiektów/splinów/attachmentów'
        else:
            base_lines, enc, source_desc = choose_base_for_new_tile(coord, input_path, output_folder, template_path, input_encoding, settings, stats, line_ending)
        noncentral_base_lines[coord] = base_lines
        noncentral_encodings[coord] = enc
        noncentral_sources[coord] = source_desc
    new_spline_index_by_original = assign_spline_indices_for_rotated_blocks(original_spline_count, rotated_splines_by_original_index, base_coord, noncentral_base_lines)
    object_target_cache: Dict[int, Tuple[TileCoord, Tuple[int, int]]] = {}
    resolving_attach_objects: set[int] = set()

    def resolve_object_target(object_id: int) -> Optional[Tuple[TileCoord, Tuple[int, int]]]:
        if object_id in object_target_cache:
            return object_target_cache[object_id]
        rotated_object = rotated_objects_by_id.get(object_id)
        if rotated_object is not None:
            target = (rotated_object.target_coord, rotated_object.tile_offset)
            object_target_cache[object_id] = target
            return target
        if object_id in object_blocks_by_id:
            target = (base_coord, (0, 0))
            object_target_cache[object_id] = target
            return target
        attach_block = attach_obj_blocks_by_id.get(object_id)
        if attach_block is None:
            return None
        if object_id in resolving_attach_objects:
            stats.warnings.append(f'[attachObj] tworzy zapętlony łańcuch przypięć przy ID {object_id}. Ten łańcuch zostaje bez automatycznego przenoszenia.')
            return None
        _attached_id, parent_id = parse_attach_object_ids(original_lines, attach_block)
        if parent_id is None:
            return None
        resolving_attach_objects.add(object_id)
        try:
            target = resolve_object_target(parent_id)
        finally:
            resolving_attach_objects.discard(object_id)
        if target is not None:
            object_target_cache[object_id] = target
        return target
    attachment_blocks: List[RotatedBlock] = []
    if stats.spline_attachments_found and (not settings.rotate_splines):
        stats.warnings.append(f'W pliku są [splineAttachement]: {stats.spline_attachments_found}, ale obrót [spline] jest wyłączony. Attachmenty pozostają bez zmian.')
    elif stats.spline_attachments_found and (not settings.move_spline_attachments):
        stats.warnings.append(f'W pliku są [splineAttachement]: {stats.spline_attachments_found}, ale ich bezpieczne przenoszenie jest wyłączone. Attachmenty pozostają bez zmian.')
    elif stats.spline_attachments_found:
        for block in section_blocks:
            if block.header != '[splineAttachement]':
                continue
            parent_index = parse_spline_attachment_parent_index(original_lines, block)
            if parent_index is None:
                stats.spline_attachments_unresolved += 1
                stats.warnings.append(f"[splineAttachement], linia {block.line_number}: nie udało się odczytać indeksu splina nadrzędnego. Blok zostaje w centralnym tile'u bez zmian.")
                continue
            if parent_index < 0 or parent_index >= original_spline_count:
                stats.spline_attachments_unresolved += 1
                stats.warnings.append(f"[splineAttachement], linia {block.line_number}: wskazuje spline #{parent_index}, ale w tile'u znaleziono {original_spline_count} splinów. Blok zostaje bez zmian.")
                continue
            parent_rotated = rotated_splines_by_original_index.get(parent_index)
            parent_target = parent_rotated.target_coord if parent_rotated is not None else base_coord
            parent_tile_offset = parent_rotated.tile_offset if parent_rotated is not None else (0, 0)
            new_parent_index = new_spline_index_by_original.get(parent_index)
            if new_parent_index is None:
                stats.spline_attachments_unresolved += 1
                stats.warnings.append(f"[splineAttachement], linia {block.line_number}: nie udało się wyliczyć nowego indeksu splina #{parent_index}. Blok zostaje w centralnym tile'u bez zmian.")
                continue
            attachment = make_moved_spline_attachment_block(original_lines, block, parent_target, parent_tile_offset, parent_index, new_parent_index, base_coord, stats)
            attachment_blocks.append(attachment)
            by_target.setdefault(attachment.target_coord, []).append(attachment)
            desired_coords.add(attachment.target_coord)
    repeater_blocks: List[RotatedBlock] = []
    if stats.spline_attachment_repeaters_found and (not settings.rotate_splines):
        stats.warnings.append(f'W pliku są [splineAttachement_repeater]: {stats.spline_attachment_repeaters_found}, ale obrót [spline] jest wyłączony. Repeatery pozostają bez zmian.')
    elif stats.spline_attachment_repeaters_found and (not settings.move_spline_attachment_repeaters):
        stats.warnings.append(f'W pliku są [splineAttachement_repeater]: {stats.spline_attachment_repeaters_found}, ale ich bezpieczne przenoszenie jest wyłączone. Repeatery pozostają bez zmian.')
    elif stats.spline_attachment_repeaters_found:
        for block in section_blocks:
            if block.header != '[splineAttachement_repeater]':
                continue
            old_references = parse_spline_repeater_reference_indices(original_lines, block, original_spline_count)
            if not old_references:
                stats.spline_attachment_repeaters_unresolved += 1
                stats.warnings.append(f'[splineAttachement_repeater], linia {block.line_number}: nie znaleziono żadnego pola wyglądającego jak indeks splina. Blok zostaje bez zmian do ręcznej kontroli.')
                continue
            target_pairs: List[Tuple[TileCoord, Tuple[int, int]]] = []
            for _offset, old_index in old_references:
                target_pairs.append(target_for_spline_index(old_index, base_coord, rotated_splines_by_original_index))
            target_coords = {coord for coord, _tile_offset in target_pairs}
            if len(target_coords) != 1:
                stats.spline_attachment_repeaters_split += 1
                stats.spline_attachment_repeaters_unresolved += 1
                refs_text = ', '.join((f'offset+{offset}=#{old_index}' for offset, old_index in old_references))
                tiles_text = ', '.join(sorted((coord.filename() for coord in target_coords)))
                stats.warnings.append(f"[splineAttachement_repeater], linia {block.line_number}: rozpoznane indeksy splinów ({refs_text}) po obrocie trafiają do różnych tile'i ({tiles_text}). Program nie dzieli repeatera na kilka bloków, więc ten blok zostaje bez zmian do ręcznej kontroli.")
                continue
            new_references: List[Tuple[int, int]] = []
            failed_refs: List[str] = []
            for offset, old_index in old_references:
                new_index = new_spline_index_by_original.get(old_index)
                if new_index is None:
                    failed_refs.append(f'offset+{offset}=#{old_index}')
                else:
                    new_references.append((offset, new_index))
            if failed_refs:
                stats.spline_attachment_repeaters_unresolved += 1
                stats.warnings.append(f"[splineAttachement_repeater], linia {block.line_number}: nie udało się przeliczyć nowych indeksów splinów dla pól: {', '.join(failed_refs)}. Blok zostaje bez zmian.")
                continue
            target_coord, tile_offset = target_pairs[0]
            repeater = make_moved_spline_repeater_block(original_lines, block, target_coord, tile_offset, old_references, new_references, stats)
            repeater_blocks.append(repeater)
            by_target.setdefault(repeater.target_coord, []).append(repeater)
            desired_coords.add(repeater.target_coord)
    attached_object_blocks: List[RotatedBlock] = []
    if stats.attach_objects_found and (not settings.rotate_objects):
        stats.warnings.append(f'W pliku są [attachObj]: {stats.attach_objects_found}, ale obrót [object] jest wyłączony. Obiekty przypięte pozostają bez zmian.')
    elif stats.attach_objects_found and (not settings.move_attached_objects):
        stats.warnings.append(f'W pliku są [attachObj]: {stats.attach_objects_found}, ale ich bezpieczne przenoszenie jest wyłączone. Obiekty przypięte pozostają bez zmian.')
    elif stats.attach_objects_found:
        for block in section_blocks:
            if block.header != '[attachObj]':
                continue
            object_id, parent_object_id = parse_attach_object_ids(original_lines, block)
            if object_id is None or parent_object_id is None:
                stats.attach_objects_unresolved += 1
                stats.warnings.append(f'[attachObj], linia {block.line_number}: nie udało się odczytać ID obiektu albo ID rodzica. Blok zostaje bez zmian.')
                continue
            parent_target = resolve_object_target(parent_object_id)
            if parent_target is None:
                stats.attach_objects_unresolved += 1
                stats.warnings.append(f"[attachObj], linia {block.line_number}: rodzic o ID {parent_object_id} nie został znaleziony w tym tile'u. Blok zostaje bez zmian.")
                continue
            target_coord, tile_offset = parent_target
            attached = make_moved_attach_object_block(original_lines, block, target_coord, tile_offset, object_id, parent_object_id, stats)
            attached_object_blocks.append(attached)
            object_target_cache[object_id] = (target_coord, tile_offset)
            by_target.setdefault(attached.target_coord, []).append(attached)
            desired_coords.add(attached.target_coord)
    for coord in sorted(desired_coords, key=lambda c: (c.x, c.y)):
        if coord == base_coord or coord in noncentral_base_lines:
            continue
        if settings.rotate_terrain:
            base_lines = strip_movable_blocks_from_template(original_lines)
            enc = input_encoding
            source_desc = 'szablon terenu z kafla wejściowego, po usunięciu obiektów/splinów/attachmentów'
        else:
            base_lines, enc, source_desc = choose_base_for_new_tile(coord, input_path, output_folder, template_path, input_encoding, settings, stats, line_ending)
        noncentral_base_lines[coord] = base_lines
        noncentral_encodings[coord] = enc
        noncentral_sources[coord] = source_desc
    central_lines = list(original_lines)
    moved_out_ranges: List[Tuple[int, int]] = []
    for block in rotated_blocks + attachment_blocks + repeater_blocks + attached_object_blocks:
        if block.target_coord == base_coord:
            start, _end = block.source_range
            central_lines[start:start + len(block.lines)] = block.lines
        else:
            moved_out_ranges.append(block.source_range)
    if moved_out_ranges:
        central_lines = remove_ranges(central_lines, moved_out_ranges)
    output_files: Dict[TileCoord, List[str]] = {base_coord: central_lines}
    encodings: Dict[TileCoord, EncodingInfo] = {base_coord: input_encoding}
    stats.tile_sources[base_coord] = 'oryginalny kafel wejściowy z zachowaniem sekcji nieruchomych .map; .terrain jest generowany osobno'
    for coord in sorted(desired_coords, key=lambda c: (c.x, c.y)):
        if coord == base_coord:
            continue
        blocks = by_target.get(coord, [])
        base_lines = noncentral_base_lines[coord]
        enc = noncentral_encodings[coord]
        source_desc = noncentral_sources[coord]
        output_files[coord] = append_blocks_to_lines(base_lines, blocks, dominant_line_ending(base_lines) or line_ending)
        encodings[coord] = enc
        reason = source_desc
        if coord not in by_target and settings.create_footprint_tiles:
            reason += '; utworzony jako pusty tile dla obrysu obróconego kafla'
        stats.tile_sources[coord] = reason
        stats.tile_block_counts.setdefault(coord, 0)
    stats.tile_block_counts.setdefault(base_coord, 0)
    terrain_outputs: Dict[TileCoord, bytes] = {}
    terrain_rdy_outputs: Dict[TileCoord, bytes] = {}
    terrain_source_path: Optional[Path] = None
    if settings.rotate_terrain:
        terrain_outputs = build_rotated_terrain_outputs(input_path, base_coord, desired_coords, settings, stats)
        extra_terrain_coords = set(terrain_outputs) - set(output_files)
        for coord in sorted(extra_terrain_coords, key=lambda c: (c.x, c.y)):
            if coord == base_coord:
                continue
            if settings.rotate_terrain:
                base_lines = strip_movable_blocks_from_template(original_lines)
                enc = input_encoding
                source_desc = 'szablon terenu z kafla wejściowego, po usunięciu obiektów/splinów/attachmentów'
            else:
                base_lines, enc, source_desc = choose_base_for_new_tile(coord, input_path, output_folder, template_path, input_encoding, settings, stats, line_ending)
            output_files[coord] = append_blocks_to_lines(base_lines, [], dominant_line_ending(base_lines) or line_ending)
            encodings[coord] = enc
            desired_coords.add(coord)
            stats.tile_block_counts.setdefault(coord, 0)
            stats.tile_sources[coord] = source_desc + '; utworzony jako pusty tile dla przemapowanego terenu z mozaiki .terrain'
        terrain_source_path = Path(stats.terrain_source_path) if stats.terrain_input_found and stats.terrain_source_path else None
        terrain_rdy_outputs = build_rotated_terrain_rdy_outputs(terrain_outputs, terrain_source_path, settings, stats)
    else:
        stats.warnings.append('Obrót plików .map.terrain jest wyłączony — teren nie zostanie przemapowany.')
    bitmap_outputs: Dict[Path, bytes] = {}
    if settings.rotate_companion_bitmaps:
        bitmap_outputs = build_rotated_bitmap_outputs(input_path, output_folder, base_coord, desired_coords, settings, stats)
    return RotationPlan(base_coord=base_coord, input_path=input_path, output_folder=output_folder, output_files=output_files, encodings=encodings, stats=stats, terrain_outputs=terrain_outputs, terrain_rdy_outputs=terrain_rdy_outputs, bitmap_outputs=bitmap_outputs)

def output_path_for_coord(output_folder: Path, coord: TileCoord) -> Path:
    return output_folder / coord.filename()

def planned_write_paths(plan: RotationPlan) -> List[Path]:
    paths: List[Path] = []
    for coord in plan.output_files:
        paths.append(output_path_for_coord(plan.output_folder, coord))
    for coord in plan.terrain_outputs:
        paths.append(terrain_path_for_coord(plan.output_folder, coord))
    for coord in plan.terrain_rdy_outputs:
        paths.append(terrain_rdy_path_for_coord(plan.output_folder, coord))
    paths.extend(plan.bitmap_outputs.keys())
    unique: List[Path] = []
    seen = set()
    for path in paths:
        key = str(path.resolve(strict=False)).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique

def planned_stale_rdy_paths(plan: RotationPlan) -> List[Path]:
    paths: List[Path] = []
    planned_rdy = {str(terrain_rdy_path_for_coord(plan.output_folder, coord).resolve(strict=False)).lower() for coord in plan.terrain_rdy_outputs}
    for coord in plan.terrain_outputs:
        terrain_path = terrain_path_for_coord(plan.output_folder, coord)
        exact_rdy = terrain_rdy_path_for_coord(plan.output_folder, coord)
        if str(exact_rdy.resolve(strict=False)).lower() not in planned_rdy:
            paths.append(exact_rdy)
        if terrain_path.parent.exists():
            for candidate in sorted(terrain_path.parent.glob(terrain_path.name + '_*.rdy')):
                if str(candidate.resolve(strict=False)).lower() not in planned_rdy:
                    paths.append(candidate)
    unique: List[Path] = []
    seen = set()
    for path in paths:
        key = str(path.resolve(strict=False)).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique

def save_rotation_plan(plan: RotationPlan, overwrite_existing: bool, backup_existing: bool) -> List[Path]:
    write_paths = planned_write_paths(plan)
    stale_rdy_paths = [path for path in planned_stale_rdy_paths(plan) if path.exists()]
    existing = [path for path in write_paths if path.exists()] + stale_rdy_paths
    if existing and (not overwrite_existing):
        first = '\n'.join((str(path) for path in existing[:10]))
        more = '' if len(existing) <= 10 else f'\n... oraz {len(existing) - 10} kolejnych'
        raise ValueError(f'W folderze wynikowym istnieją już pliki, które program musiałby nadpisać albo usunąć jako nieaktualny cache terrainu:\n{first}{more}\n\nWybierz pusty folder wynikowy albo zaznacz zgodę na nadpisywanie z kopią .bak.')
    backups: List[Path] = []
    plan.output_folder.mkdir(parents=True, exist_ok=True)
    if backup_existing:
        backed_up = set()
        for path in existing:
            key = str(path.resolve(strict=False)).lower()
            if path.exists() and key not in backed_up:
                backups.append(make_backup(path))
                backed_up.add(key)
    for path in stale_rdy_paths:
        if path.exists():
            path.unlink()
            plan.stats.terrain_rdy_deleted += 1
    for coord, lines in plan.output_files.items():
        path = output_path_for_coord(plan.output_folder, coord)
        write_map_lines(path, lines, plan.encodings[coord])
    for coord, data in plan.terrain_outputs.items():
        path = terrain_path_for_coord(plan.output_folder, coord)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for coord, data in plan.terrain_rdy_outputs.items():
        path = terrain_rdy_path_for_coord(plan.output_folder, coord)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for path, data in plan.bitmap_outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return backups

def build_report(plan: RotationPlan, settings: RotateSettings, saved: bool=False, backups: Optional[Sequence[Path]]=None) -> str:
    stats = plan.stats
    title = 'ZAPISANO' if saved else 'ANALIZA / PLAN BEZ ZAPISU'
    report: List[str] = [f'=== {title} ===']
    report.append(f'Plik wejściowy: {plan.input_path}')
    report.append(f'Kafel wejściowy: {plan.base_coord.filename()}  ({plan.base_coord.x}, {plan.base_coord.y})')
    report.append(f'Nowy folder wyniku: {plan.output_folder}')
    report.append('')
    report.append(f'Kodowanie wejścia: {stats.input_encoding_label}')
    report.append(f'Liczba linii wejścia: {stats.lines_total}')
    report.append(f'Kąt obrotu: {settings.angle_deg:g}°')
    report.append(f'Tryb kierunku kąta: {angle_mode_label(settings)}')
    report.append(f'Rozmiar kafla: {settings.tile_size:g} m')
    report.append(f'Środek obrotu w kaflu wejściowym: x={settings.pivot_x:g}, y={settings.pivot_y:g}')
    report.append(f'Cyfry po przecinku zapisu: {settings.precision} miejsc po przecinku')
    report.append('')
    report.append(f"Obrót .map.terrain: {('tak' if settings.rotate_terrain else 'nie')}")
    if settings.rotate_terrain:
        report.append(f"Źródłowy .terrain / szablon bazowy: {stats.terrain_source_path or 'brak informacji'}")
        report.append(f".terrain wejściowy znaleziony: {('tak' if stats.terrain_input_found else 'nie')}")
        report.append(f"Tryb mozaiki terrainów z folderu: {('tak' if settings.terrain_use_all_source_tiles else 'nie')}")
        if stats.terrain_sources_loaded:
            report.append(f'Wczytane źródłowe tile .terrain: {stats.terrain_sources_loaded}')
            if stats.terrain_source_tiles_preview:
                report.append(f'Źródła terenu: {stats.terrain_source_tiles_preview}')
        report.append(f"Rozdzielczość .terrain: {(stats.terrain_resolution if stats.terrain_resolution is not None else 'nieznana')} segmentów")
        if stats.terrain_source_min is not None and stats.terrain_source_max is not None:
            report.append(f'Co obracać wysokości źródła: {stats.terrain_source_min:.6f} .. {stats.terrain_source_max:.6f} m')
            report.append(f'Niezerowe punkty wysokości źródła: {stats.terrain_source_nonzero}')
        report.append(f'Pliki i tryb .terrain do zapisu: {stats.terrain_files_written}')
        report.append(f'Wynikowe .terrain niepłaskie: {stats.terrain_output_nonflat_files}/{stats.terrain_files_written}')
        report.append(f'Niezerowe punkty wysokości w wynikach: {stats.terrain_output_total_nonzero}')
        report.append(f"Awaryjny płaski fallback: {('dozwolony' if settings.allow_flat_terrain_fallback else 'zablokowany')}")
        report.append(f'Wysokość domyślna poza obróconym kaflem: {settings.terrain_default_height:g} m')
        report.append(f"Generowanie .terrain_0.rdy: {('tak' if settings.generate_terrain_rdy else 'nie')}")
        if stats.terrain_rdy_source_path:
            report.append(f'Źródłowy .terrain_0.rdy: {stats.terrain_rdy_source_path}')
        report.append(f'Pliki i tryb .terrain_0.rdy do zapisu: {stats.terrain_rdy_files_written}')
        report.append(f'Nieaktualne .terrain_0.rdy usunięte przy zapisie: {stats.terrain_rdy_deleted}')
    report.append(f"Obrót obrazów tekstur/lightmap i masek malowania DDS: {('tak' if settings.rotate_companion_bitmaps else 'nie')}")
    if settings.rotate_companion_bitmaps:
        report.append(f'Znalezione obrazy do obrotu: {stats.bitmap_inputs_found}')
        report.append(f'Pliki i tryb obrazów do zapisu: {stats.bitmap_files_written}')
        report.append(f'Obrazy pominięte: {stats.bitmap_files_skipped}')
        report.append(f'Maski malowania terenu DDS znalezione: {stats.terrain_paint_dds_inputs_found}')
        report.append(f'Maski malowania terenu DDS zapisane: {stats.terrain_paint_dds_files_written}')
        if stats.terrain_paint_dds_layers_preview:
            report.append(f'Warstwy DDS: {stats.terrain_paint_dds_layers_preview}')
        if stats.terrain_paint_dds_files_skipped:
            report.append(f'Maski DDS pominięte: {stats.terrain_paint_dds_files_skipped}')
    report.append('')
    report.append(f'Znalezione [object]: {stats.objects_found}')
    report.append(f'Zmienione [object]: {stats.objects_changed}')
    report.append(f'Znalezione [spline]: {stats.splines_found}')
    report.append(f'Zmienione [spline]: {stats.splines_changed}')
    report.append(f'Znalezione [splineAttachement]: {stats.spline_attachments_found}')
    report.append(f'Przeniesione / zaktualizowane [splineAttachement]: {stats.spline_attachments_updated}')
    report.append(f"[splineAttachement] przeniesione do innych tile'i: {stats.spline_attachments_moved}")
    report.append(f'[splineAttachement] pozostawione bez zmian przez brak rodzica/błąd: {stats.spline_attachments_unresolved}')
    report.append(f'Znalezione [splineAttachement_repeater]: {stats.spline_attachment_repeaters_found}')
    report.append(f'Przeniesione / zaktualizowane [splineAttachement_repeater]: {stats.spline_attachment_repeaters_updated}')
    report.append(f"[splineAttachement_repeater] przeniesione do innych tile'i: {stats.spline_attachment_repeaters_moved}")
    report.append(f'[splineAttachement_repeater] pozostawione bez zmian / ręczna kontrola: {stats.spline_attachment_repeaters_unresolved}')
    if stats.spline_attachment_repeaters_split:
        report.append(f"[splineAttachement_repeater] obejmujące spliny rozbite na różne tile'e: {stats.spline_attachment_repeaters_split}")
    report.append(f'Znalezione [attachObj]: {stats.attach_objects_found}')
    report.append(f'Przeniesione / zaktualizowane [attachObj]: {stats.attach_objects_updated}')
    report.append(f"[attachObj] przeniesione do innych tile'i: {stats.attach_objects_moved}")
    report.append(f'[attachObj] pozostawione bez zmian przez brak rodzica/błąd: {stats.attach_objects_unresolved}')
    report.append(f'Razem zmienione bloki: {stats.changed_total}')
    report.append(f"Przeniesione do innych tile'i [object]/[spline]: {stats.moved_to_other_tiles}")
    report.append(f"Puste tile'e dla obrysu kafla: {('tak' if settings.create_footprint_tiles else 'nie')}")
    report.append('')
    report.append(f'Pliki i tryb tile do utworzenia/zapisania: {len(plan.output_files)}')
    for coord in sorted(plan.output_files, key=lambda c: (c.x, c.y)):
        path = output_path_for_coord(plan.output_folder, coord)
        count = stats.tile_block_counts.get(coord, 0)
        source = stats.tile_sources.get(coord, '')
        marker = 'centralny' if coord == plan.base_coord else 'sąsiedni / dodatkowy'
        report.append(f'- {coord.filename()} [{marker}]: {count} bloków ruchomych -> {path}')
        if source:
            report.append(f'  baza pliku: {source}')
        if coord in plan.terrain_outputs:
            report.append(f'  terrain: {terrain_path_for_coord(plan.output_folder, coord)}')
        if coord in plan.terrain_rdy_outputs:
            report.append(f'  terrain_0.rdy: {terrain_rdy_path_for_coord(plan.output_folder, coord)}')
    if backups:
        report.append('')
        report.append('Kopie bezpieczeństwa:')
        for backup in backups:
            report.append(f'- {backup}')
    if stats.warnings:
        report.append('')
        report.append(f'OSTRZEŻENIA: {len(stats.warnings)}')
        for warning in stats.warnings:
            report.append(f'- {warning}')
    if stats.parse_errors:
        report.append('')
        report.append(f'BŁĘDY / POMINIĘTE BLOKI: {len(stats.parse_errors)}')
        for error in stats.parse_errors[:30]:
            report.append(f'- {error}')
        if len(stats.parse_errors) > 30:
            report.append(f'... oraz {len(stats.parse_errors) - 30} kolejnych.')
    if stats.changed_total == 0:
        report.append('')
        report.append('Nie zmieniono żadnego bloku. Sprawdź, czy plik zawiera [object] albo [spline] i czy zaznaczono ich obracanie.')
    report.append('')
    report.append("Zasada składania tile'i:")
    report.append("new_x/new_y po obrocie są dzielone przez rozmiar kafla. Wynik floor() wybiera offset tile'a,")
    report.append("a reszta z dzielenia zostaje wpisana jako lokalne x/y w nowym tile'u.")
    report.append('Przykład: x=320 przy kaflu 300 m -> tile po prawej, lokalne x=20.')
    report.append('')
    report.append('Uwaga: program przenosi całe bloki [object], [spline], [splineAttachement], [splineAttachement_repeater] oraz [attachObj] razem z rozpoznanym rodzicem.')
    report.append("Teren i tekstury .map.terrain jest resamplowany bilinearnie na siatkę wynikowych tile'i; .terrain_0.rdy jest generowane z nowymi wysokościami, gdy istnieje źródłowy plik .rdy.")
    report.append('Nie dzieli długich splinów na fragmenty.')
    return '\n'.join(report)

def prepare_windows_app_identity() -> None:
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('RotatorKafli.1.0')
    except Exception:
        pass

def _icon_candidates() -> List[Path]:
    candidates: List[Path] = []
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', None)
        if base:
            candidates.append(Path(base) / 'icon.ico')
        candidates.append(Path(sys.executable).with_name('icon.ico'))
    candidates.append(Path.cwd() / 'icon.ico')
    try:
        candidates.append(Path(__file__).with_name('icon.ico'))
    except Exception:
        pass
    unique: List[Path] = []
    seen = set()
    for item in candidates:
        key = str(item).lower()
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique

def apply_window_icon(window) -> None:
    prepare_windows_app_identity()
    for candidate in _icon_candidates():
        try:
            if candidate.exists():
                icon_path = str(candidate)
                try:
                    window.iconbitmap(icon_path)
                except Exception:
                    pass
                try:
                    window.iconbitmap(default=icon_path)
                except Exception:
                    pass
                return
        except Exception:
            pass

class SmartTileRotatorApp(tk.Tk):

    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        apply_window_icon(self)
        self.geometry('1180x760')
        self.minsize(980, 640)
        self.input_var = tk.StringVar()
        self.output_folder_var = tk.StringVar()
        self.template_var = tk.StringVar()
        self.angle_var = tk.StringVar(value=f'{DEFAULT_ANGLE:g}')
        self.tile_size_var = tk.StringVar(value=f'{DEFAULT_TILE_SIZE:g}')
        self.pivot_x_var = tk.StringVar(value=f'{DEFAULT_TILE_SIZE / 2:g}')
        self.pivot_y_var = tk.StringVar(value=f'{DEFAULT_TILE_SIZE / 2:g}')
        self.precision_var = tk.StringVar(value=str(DEFAULT_PRECISION))
        self.use_center_var = tk.BooleanVar(value=True)
        self.rotate_objects_var = tk.BooleanVar(value=True)
        self.rotate_splines_var = tk.BooleanVar(value=True)
        self.move_spline_attachments_var = tk.BooleanVar(value=True)
        self.move_spline_attachment_repeaters_var = tk.BooleanVar(value=True)
        self.move_attached_objects_var = tk.BooleanVar(value=True)
        self.omsi_clockwise_var = tk.BooleanVar(value=True)
        self.use_neighbor_templates_var = tk.BooleanVar(value=False)
        self.use_blank_template_var = tk.BooleanVar(value=True)
        self.use_minimal_blank_var = tk.BooleanVar(value=True)
        self.clean_template_var = tk.BooleanVar(value=True)
        self.create_footprint_tiles_var = tk.BooleanVar(value=True)
        self.rotate_terrain_var = tk.BooleanVar(value=True)
        self.terrain_use_all_sources_var = tk.BooleanVar(value=True)
        self.terrain_source_var = tk.StringVar()
        self.allow_flat_terrain_fallback_var = tk.BooleanVar(value=False)
        self.generate_terrain_rdy_var = tk.BooleanVar(value=True)
        self.terrain_default_height_var = tk.StringVar(value=f'{DEFAULT_TERRAIN_DEFAULT_HEIGHT:g}')
        self.terrain_height_bias_var = tk.StringVar(value=f'{DEFAULT_TERRAIN_HEIGHT_BIAS:g}')
        self.rotate_bitmaps_var = tk.BooleanVar(value=True)
        self.terrain_paint_dds_flip_y_var = tk.BooleanVar(value=False)
        self.terrain_paint_dds_fast_scatter_var = tk.BooleanVar(value=False)
        self.terrain_paint_dds_close_gaps_var = tk.BooleanVar(value=True)
        self.terrain_paint_dds_conservative_var = tk.BooleanVar(value=True)
        self.terrain_paint_dds_close_gaps_var = tk.BooleanVar(value=True)
        self.terrain_anti_spike_var = tk.BooleanVar(value=True)
        self.overwrite_existing_var = tk.BooleanVar(value=False)
        self.backup_existing_var = tk.BooleanVar(value=True)
        self._build_ui()
        self._wire_events()
        self._log_start_message()

    def _apply_dark_theme(self) -> None:
        self.colors = {'bg': '#0f1117', 'panel': '#151923', 'card': '#1b2130', 'card_2': '#20283a', 'field': '#0b0e14', 'field_border': '#313a52', 'fg': '#eef2ff', 'muted': '#98a2b3', 'muted_2': '#c7d0e3', 'accent': '#4f8cff', 'accent_hover': '#6aa0ff', 'accent_down': '#326fd9', 'green': '#34d399', 'warning': '#f59e0b', 'danger': '#ef4444', 'log_bg': '#080a0f', 'selection': '#31456f'}
        c = self.colors
        self.configure(bg=c['bg'])
        style = ttk.Style(self)
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass
        style.configure('Root.TFrame', background=c['bg'])
        style.configure('Panel.TFrame', background=c['panel'])
        style.configure('Card.TFrame', background=c['card'])
        style.configure('TFrame', background=c['panel'])
        style.configure('TLabel', background=c['panel'], foreground=c['fg'], font=('Segoe UI', 9))
        style.configure('Title.TLabel', background=c['bg'], foreground=c['fg'], font=('Segoe UI', 22, 'bold'))
        style.configure('Subtitle.TLabel', background=c['bg'], foreground=c['muted_2'], font=('Segoe UI', 9))
        style.configure('Muted.TLabel', background=c['panel'], foreground=c['muted'], font=('Segoe UI', 8))
        style.configure('CardMuted.TLabel', background=c['card'], foreground=c['muted'], font=('Segoe UI', 8))
        style.configure('Card.TLabel', background=c['card'], foreground=c['fg'], font=('Segoe UI', 9))
        style.configure('Tiny.TLabel', background=c['bg'], foreground=c['muted'], font=('Segoe UI', 8))
        style.configure('Pill.TLabel', background=c['card_2'], foreground=c['muted_2'], font=('Segoe UI', 8), padding=(10, 3))
        style.configure('StatusGood.TLabel', background=c['card'], foreground=c['green'], font=('Segoe UI', 9, 'bold'))
        style.configure('StatusWarn.TLabel', background=c['card'], foreground=c['warning'], font=('Segoe UI', 9, 'bold'))
        style.configure('Card.TLabelframe', background=c['card'], foreground=c['fg'], borderwidth=1, relief='solid', bordercolor=c['field_border'], padding=(10, 8))
        style.configure('Card.TLabelframe.Label', background=c['card'], foreground=c['fg'], font=('Segoe UI', 9, 'bold'))
        style.configure('Dark.TEntry', fieldbackground=c['field'], background=c['field'], foreground=c['fg'], insertcolor=c['fg'], bordercolor=c['field_border'], lightcolor=c['field_border'], darkcolor=c['field_border'], padding=(7, 5))
        style.map('Dark.TEntry', fieldbackground=[('disabled', '#131722'), ('readonly', c['field'])], foreground=[('disabled', c['muted'])], bordercolor=[('focus', c['accent'])])
        style.configure('TButton', background=c['card_2'], foreground=c['fg'], borderwidth=0, focusthickness=0, padding=(10, 7), font=('Segoe UI', 9))
        style.map('TButton', background=[('pressed', '#273147'), ('active', '#2b3650')], foreground=[('disabled', c['muted'])])
        style.configure('Accent.TButton', background=c['accent'], foreground='#ffffff', borderwidth=0, focusthickness=0, padding=(12, 8), font=('Segoe UI', 9, 'bold'))
        style.map('Accent.TButton', background=[('pressed', c['accent_down']), ('active', c['accent_hover'])])
        style.configure('Ghost.TButton', background=c['panel'], foreground=c['muted_2'], borderwidth=0, focusthickness=0, padding=(10, 7))
        style.map('Ghost.TButton', background=[('pressed', c['card']), ('active', c['card_2'])])
        style.configure('Danger.TButton', background='#3a1f2a', foreground='#fecaca', borderwidth=0, focusthickness=0, padding=(10, 7))
        style.map('Danger.TButton', background=[('pressed', '#4a202d'), ('active', '#5a2633')])
        style.configure('TCheckbutton', background=c['panel'], foreground=c['fg'], focuscolor=c['panel'], font=('Segoe UI', 9))
        style.map('TCheckbutton', background=[('active', c['panel'])], foreground=[('disabled', c['muted'])])
        style.configure('Card.TCheckbutton', background=c['card'], foreground=c['fg'], focuscolor=c['card'], font=('Segoe UI', 9))
        style.map('Card.TCheckbutton', background=[('active', c['card'])], foreground=[('disabled', c['muted'])])
        style.configure('Dark.TNotebook', background=c['panel'], borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure('Dark.TNotebook.Tab', background=c['panel'], foreground=c['muted_2'], padding=(13, 8), font=('Segoe UI', 9, 'bold'))
        style.map('Dark.TNotebook.Tab', background=[('selected', c['card']), ('active', c['card_2'])], foreground=[('selected', c['fg']), ('active', c['fg'])])

    def _ensure_terrain_paint_option_vars(self) -> None:
        defaults = {'terrain_paint_dds_flip_y_var': False, 'terrain_paint_dds_fast_scatter_var': False, 'terrain_paint_dds_conservative_var': True, 'terrain_paint_dds_close_gaps_var': True}
        for name, value in defaults.items():
            if not hasattr(self, name):
                setattr(self, name, tk.BooleanVar(value=value))

    def _build_ui(self) -> None:
        self._ensure_terrain_paint_option_vars()
        self._apply_dark_theme()
        c = self.colors
        root = ttk.Frame(self, style='Root.TFrame', padding=(14, 12, 14, 12))
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        header = ttk.Frame(root, style='Root.TFrame')
        header.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        header.columnconfigure(0, weight=1)
        title_box = ttk.Frame(header, style='Root.TFrame')
        title_box.grid(row=0, column=0, sticky='w')
        ttk.Label(title_box, text=APP_NAME, style='Title.TLabel').pack(side=tk.LEFT)
        ttk.Label(title_box, text=APP_VERSION, style='Pill.TLabel').pack(side=tk.LEFT, padx=(12, 0), pady=(6, 0))
        ttk.Label(header, text='Obraca mapę OMSI 2 razem z obiektami, splinami, terenem, malowaniem terenu, entry pointami i station linkami.', style='Subtitle.TLabel').grid(row=1, column=0, sticky='w', pady=(2, 0))
        main = ttk.Frame(root, style='Root.TFrame')
        main.grid(row=1, column=0, sticky='nsew')
        main.columnconfigure(0, weight=0, minsize=500)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)
        controls = ttk.Frame(main, style='Panel.TFrame', padding=(10, 10))
        controls.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
        controls.rowconfigure(0, weight=1)
        controls.columnconfigure(0, weight=1)
        notebook = ttk.Notebook(controls, style='Dark.TNotebook')
        notebook.grid(row=0, column=0, sticky='nsew')
        files_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        rotate_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        terrain_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        advanced_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        for tab in (files_tab, rotate_tab, terrain_tab, advanced_tab):
            tab.columnconfigure(0, weight=1)
        notebook.add(files_tab, text='Pliki i tryb')
        notebook.add(rotate_tab, text='Obrót')
        notebook.add(terrain_tab, text='Teren i tekstury')
        notebook.add(advanced_tab, text='Zapis')
        self._build_files_tab(files_tab)
        self._build_rotate_tab(rotate_tab)
        self._build_terrain_tab(terrain_tab)
        self._build_advanced_tab(advanced_tab)
        report_panel = ttk.Frame(main, style='Panel.TFrame', padding=(10, 10))
        report_panel.grid(row=0, column=1, sticky='nsew')
        report_panel.columnconfigure(0, weight=1)
        report_panel.rowconfigure(0, weight=1)
        log_frame = ttk.LabelFrame(report_panel, text='Komunikaty', style='Card.TLabelframe', padding=(8, 8))
        log_frame.grid(row=0, column=0, sticky='nsew')
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=20, font=('Consolas', 10), bg=c['log_bg'], fg=c['fg'], insertbackground=c['fg'], selectbackground=c['selection'], selectforeground=c['fg'], relief=tk.FLAT, borderwidth=0, padx=10, pady=10)
        self.log.grid(row=0, column=0, sticky='nsew')
        action_bar = ttk.Frame(report_panel, style='Panel.TFrame')
        action_bar.grid(row=1, column=0, sticky='ew', pady=(10, 0))
        for i in range(5):
            action_bar.columnconfigure(i, weight=1 if i in (0, 1) else 0)
        ttk.Button(action_bar, text='Sprawdź przed zapisem', command=self.preview, style='TButton').grid(row=0, column=0, sticky='ew', padx=(0, 8))
        ttk.Button(action_bar, text='Start', command=self.save, style='Accent.TButton').grid(row=0, column=1, sticky='ew', padx=(0, 8))
        ttk.Button(action_bar, text='Wyczyść', command=self.clear_log, style='Ghost.TButton').grid(row=0, column=2, sticky='ew', padx=(0, 8))
        ttk.Button(action_bar, text='Zamknij', command=self.destroy, style='Danger.TButton').grid(row=0, column=3, sticky='ew')
        self.on_use_center_changed()

    def _card(self, parent: ttk.Frame, title: str) -> ttk.LabelFrame:
        frame = ttk.LabelFrame(parent, text=title, style='Card.TLabelframe', padding=(10, 8))
        frame.columnconfigure(1, weight=1)
        return frame

    def _path_row(self, parent: ttk.Frame, row: int, label: str, variable: tk.StringVar, button_text: str, command) -> None:
        ttk.Label(parent, text=label, style='Card.TLabel').grid(row=row, column=0, sticky='w', padx=(0, 8), pady=5)
        ttk.Entry(parent, textvariable=variable, style='Dark.TEntry').grid(row=row, column=1, sticky='ew', pady=5)
        ttk.Button(parent, text=button_text, command=command).grid(row=row, column=2, sticky='ew', padx=(8, 0), pady=5)

    def _number_field(self, parent: ttk.Frame, row: int, col: int, label: str, variable: tk.StringVar, width: int=9, suffix: str='') -> None:
        container = ttk.Frame(parent, style='Card.TFrame')
        container.grid(row=row, column=col, sticky='ew', padx=(0, 10), pady=5)
        ttk.Label(container, text=label, style='CardMuted.TLabel').pack(anchor='w')
        line = ttk.Frame(container, style='Card.TFrame')
        line.pack(fill=tk.X, pady=(3, 0))
        ttk.Entry(line, textvariable=variable, width=width, style='Dark.TEntry').pack(side=tk.LEFT)
        if suffix:
            ttk.Label(line, text=suffix, style='Card.TLabel').pack(side=tk.LEFT, padx=(6, 0))

    def _check(self, parent: ttk.Frame, text: str, variable: tk.BooleanVar, row: int, column: int=0, columnspan: int=1, command=None) -> None:
        ttk.Checkbutton(parent, text=text, variable=variable, command=command, style='Card.TCheckbutton').grid(row=row, column=column, columnspan=columnspan, sticky='w', pady=4)

    def _build_files_tab(self, parent: ttk.Frame) -> None:
        files = self._card(parent, 'Pliki')
        files.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        self._path_row(files, 0, 'Pojedynczy kafel .map', self.input_var, 'Wybierz', self.choose_input)
        self._path_row(files, 1, 'Nowy folder wyniku', self.output_folder_var, 'Folder', self.choose_output_folder)
        ttk.Button(files, text='Zaproponuj folder', command=self.auto_output_folder, style='Accent.TButton').grid(row=2, column=1, sticky='w', pady=(7, 2))
        template = self._card(parent, 'Puste kafle pomocnicze')
        template.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        self._path_row(template, 0, 'Pusty kafel .map', self.template_var, 'Wybierz', self.choose_template)
        self._check(template, 'Użyj własnego pustego kafla jako wzoru', self.use_blank_template_var, row=1, column=0, columnspan=3)
        self._check(template, 'Gdy nie ma wzoru, utwórz prosty pusty kafel', self.use_minimal_blank_var, row=2, column=0, columnspan=3)
        ttk.Label(template, text='Najlepiej wskazać pusty kafel z edytora OMSI. Bez niego program utworzy prosty pusty plik.', style='CardMuted.TLabel', wraplength=430).grid(row=3, column=0, columnspan=3, sticky='w', pady=(6, 0))

    def _build_rotate_tab(self, parent: ttk.Frame) -> None:
        base = self._card(parent, 'Podstawowe ustawienia')
        base.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        for col in range(3):
            base.columnconfigure(col, weight=1)
        self._number_field(base, 0, 0, 'Kąt obrotu', self.angle_var, suffix='°')
        self._number_field(base, 0, 1, 'Rozmiar kafla', self.tile_size_var, suffix='m')
        self._number_field(base, 0, 2, 'Cyfry po przecinku', self.precision_var)
        pivot = self._card(parent, 'Środek obrotu')
        pivot.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        for col in range(3):
            pivot.columnconfigure(col, weight=1)
        self._check(pivot, 'Użyj środka kafla lub środka wybranej mapy', self.use_center_var, row=0, column=0, columnspan=3, command=self.on_use_center_changed)
        ttk.Label(pivot, text='Własny środek X', style='CardMuted.TLabel').grid(row=1, column=0, sticky='w', pady=(7, 2))
        self.pivot_x_entry = ttk.Entry(pivot, textvariable=self.pivot_x_var, width=10, style='Dark.TEntry')
        self.pivot_x_entry.grid(row=2, column=0, sticky='w', padx=(0, 10))
        ttk.Label(pivot, text='Własny środek Y', style='CardMuted.TLabel').grid(row=1, column=1, sticky='w', pady=(7, 2))
        self.pivot_y_entry = ttk.Entry(pivot, textvariable=self.pivot_y_var, width=10, style='Dark.TEntry')
        self.pivot_y_entry.grid(row=2, column=1, sticky='w', padx=(0, 10))
        content = self._card(parent, 'Co obracać')
        content.grid(row=2, column=0, sticky='ew', pady=(0, 10))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        self._check(content, '[object]', self.rotate_objects_var, row=0, column=0)
        self._check(content, '[spline] / [spline_h]', self.rotate_splines_var, row=0, column=1)
        self._check(content, '[splineAttachement] razem ze splinem rodzicem', self.move_spline_attachments_var, row=1, column=0, columnspan=2)
        self._check(content, '[splineAttachement_repeater] z przeliczeniem indeksów splinów', self.move_spline_attachment_repeaters_var, row=2, column=0, columnspan=2)
        self._check(content, '[attachObj] razem z obiektem rodzicem', self.move_attached_objects_var, row=3, column=0, columnspan=2)
        self._check(content, 'Kąt wpisany tak jak w edytorze OMSI', self.omsi_clockwise_var, row=4, column=0, columnspan=2)
        self._check(content, "Utwórz puste tile'e, które przecina obrócony obrys kafla", self.create_footprint_tiles_var, row=5, column=0, columnspan=2)

    def _build_terrain_tab(self, parent: ttk.Frame) -> None:
        terrain = self._card(parent, 'Teren i tekstury')
        terrain.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        terrain.columnconfigure(0, weight=1)
        terrain.columnconfigure(1, weight=0)
        self._check(terrain, 'Obróć wysokość terenu — wysokość terenu', self.rotate_terrain_var, row=0, column=0, columnspan=2)
        self._check(terrain, 'Bierz wysokości z sąsiednich kafli, żeby nie robić płaskich dziur', self.terrain_use_all_sources_var, row=1, column=0, columnspan=2)
        ttk.Label(terrain, text='Plik wysokości terenu', style='CardMuted.TLabel').grid(row=2, column=0, sticky='w', pady=(8, 2))
        terrain_path_line = ttk.Frame(terrain, style='Card.TFrame')
        terrain_path_line.grid(row=3, column=0, columnspan=2, sticky='ew')
        terrain_path_line.columnconfigure(0, weight=1)
        ttk.Entry(terrain_path_line, textvariable=self.terrain_source_var, style='Dark.TEntry').grid(row=0, column=0, sticky='ew', padx=(0, 8))
        ttk.Button(terrain_path_line, text='Wybierz', style='Dark.TButton', command=self.choose_terrain_source).grid(row=0, column=1, sticky='e')
        ttk.Label(terrain, text='Zostaw puste. Program sam znajdzie pliki wysokości terenu w folderze mapy.', style='CardMuted.TLabel', wraplength=430).grid(row=4, column=0, columnspan=2, sticky='w', pady=(5, 0))
        self._check(terrain, 'Awaryjnie pozwól utworzyć płaski teren, gdy brakuje .terrain', self.allow_flat_terrain_fallback_var, row=5, column=0, columnspan=2)
        self._check(terrain, 'Utwórz pliki cache terenu .rdy', self.generate_terrain_rdy_var, row=6, column=0, columnspan=2)
        ttk.Label(terrain, text='Wysokość awaryjna', style='CardMuted.TLabel').grid(row=7, column=0, sticky='w', pady=(7, 2))
        height_line = ttk.Frame(terrain, style='Card.TFrame')
        height_line.grid(row=8, column=0, sticky='w')
        ttk.Entry(height_line, textvariable=self.terrain_default_height_var, width=10, style='Dark.TEntry').pack(side=tk.LEFT)
        ttk.Label(height_line, text='m', style='Card.TLabel').pack(side=tk.LEFT, padx=(6, 0))
        ttk.Label(terrain, text='Delikatne obniżenie terenu, gdyby przechodził przez drogi lub obiekty', style='CardMuted.TLabel').grid(row=9, column=0, sticky='w', pady=(7, 2))
        bias_line = ttk.Frame(terrain, style='Card.TFrame')
        bias_line.grid(row=10, column=0, sticky='w')
        ttk.Entry(bias_line, textvariable=self.terrain_height_bias_var, width=10, style='Dark.TEntry').pack(side=tk.LEFT)
        ttk.Label(bias_line, text='m', style='Card.TLabel').pack(side=tk.LEFT, padx=(6, 0))
        bitmaps = self._card(parent, 'Tekstury / lightmapy')
        bitmaps.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        self._check(bitmaps, 'Obróć malowanie terenu z texture/map oraz obrazki kafli', self.rotate_bitmaps_var, row=0, column=0, columnspan=2)
        self._check(bitmaps, 'OMSI DDS: odwróć oś Y masek malowania terenu — zwykle WYŁĄCZONE dla texture/map', self.terrain_paint_dds_flip_y_var, row=1, column=0, columnspan=2)
        if not hasattr(self, 'terrain_paint_dds_fast_scatter_var'):
            self.terrain_paint_dds_fast_scatter_var = tk.BooleanVar(value=False)
        self._check(bitmaps, 'DDS: tryb szybki; używaj tylko gdy dokładny tryb trwa za długo', self.terrain_paint_dds_fast_scatter_var, row=2, column=0, columnspan=2)
        self._check(bitmaps, 'DDS: napraw cienkie linie między kaflami', self.terrain_paint_dds_close_gaps_var, row=3, column=0, columnspan=2)
        status_style = 'StatusGood.TLabel' if Image is not None else 'StatusWarn.TLabel'
        status_text = 'Pillow: dostępne — obrazy mogą być obracane' if Image is not None else 'Pillow: niedostępne — program pominie obrazy'
        ttk.Label(bitmaps, text=status_text, style=status_style).grid(row=4, column=0, sticky='w', pady=(8, 2))
        ttk.Label(bitmaps, text='Program obraca pliki malowania terenu DDS z folderu texture/map. Opcję odwracania osi Y zmieniaj tylko wtedy, gdy farba jest odbita.', style='CardMuted.TLabel', wraplength=430).grid(row=5, column=0, sticky='w', pady=(4, 0))

    def _build_advanced_tab(self, parent: ttk.Frame) -> None:
        templates = self._card(parent, 'Zaawansowane czyszczenie')
        templates.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        self._check(templates, 'Użyj istniejącego sąsiada jako wzoru tylko świadomie', self.use_neighbor_templates_var, row=0, column=0, columnspan=2)
        self._check(templates, 'Usuń stare obiekty i spliny z pustych wzorów', self.clean_template_var, row=1, column=0, columnspan=2)
        ttk.Label(templates, text='Ta opcja zwykle ma zostać wyłączona. Włącz ją tylko do własnych testów.', style='CardMuted.TLabel', wraplength=430).grid(row=2, column=0, sticky='w', pady=(6, 0))
        save = self._card(parent, 'Zapis')
        save.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        self._check(save, 'Pozwól nadpisać pliki w folderze wyniku', self.overwrite_existing_var, row=0, column=0, columnspan=2)
        self._check(save, 'Zrób kopię .bak przed nadpisaniem', self.backup_existing_var, row=1, column=0, columnspan=2)
        ttk.Label(save, text='Najlepiej zapisuj do nowego pustego folderu i najpierw kliknij sprawdzenie przed zapisem.', style='CardMuted.TLabel', wraplength=430).grid(row=2, column=0, sticky='w', pady=(6, 0))

    def _wire_events(self) -> None:
        self.tile_size_var.trace_add('write', lambda *_: self.update_center_from_tile_size())
        self.angle_var.trace_add('write', lambda *_: self.auto_output_folder(only_if_possible=True, only_if_autogenerated=True))

    def _log_start_message(self) -> None:
        self.write_log('Gotowe. Wybierz mapę, sprawdź plan i kliknij Start.\n')

    def write_log(self, text: str) -> None:
        self.log.insert(tk.END, text)
        if not text.endswith('\n'):
            self.log.insert(tk.END, '\n')
        self.log.see(tk.END)

    def clear_log(self) -> None:
        self.log.delete('1.0', tk.END)

    def choose_input(self) -> None:
        path = filedialog.askopenfilename(title='Wybierz plik tile_X_Y.map', filetypes=(('OMSI map tile', '*.map'), ('Wszystkie pliki', '*.*')))
        if not path:
            return
        self.input_var.set(path)
        self.auto_output_folder(only_if_possible=True)
        self.auto_terrain_source(only_if_empty=True)

    def auto_terrain_source(self, only_if_empty: bool=False) -> None:
        if only_if_empty and self.terrain_source_var.get().strip():
            return
        input_text = self.input_var.get().strip()
        if not input_text:
            return
        input_path = Path(input_text)
        exact = terrain_path_for_map_path(input_path)
        if exact.exists() and exact.is_file():
            self.terrain_source_var.set(str(exact))
            return
        candidates = [p for p in input_path.parent.glob('*.map.terrain') if p.is_file()]
        if len(candidates) == 1:
            self.terrain_source_var.set(str(candidates[0]))
        else:
            self.terrain_source_var.set('')

    def choose_terrain_source(self) -> None:
        initial_dir = None
        input_text = self.input_var.get().strip()
        if input_text:
            initial_dir = str(Path(input_text).parent)
        path = filedialog.askopenfilename(title='Wybierz źródłowy plik .terrain', initialdir=initial_dir, filetypes=(('OMSI terrain', '*.terrain'), ('Wszystkie pliki', '*.*')))
        if path:
            self.terrain_source_var.set(path)

    def choose_output_folder(self) -> None:
        initial_dir = None
        input_text = self.input_var.get().strip()
        if input_text:
            initial_dir = str(Path(input_text).parent)
        path = filedialog.askdirectory(title='Wybierz folder wynikowy', initialdir=initial_dir)
        if path:
            self.output_folder_var.set(path)

    def choose_template(self) -> None:
        path = filedialog.askopenfilename(title='Wybierz pusty tile .map jako szablon', filetypes=(('OMSI map tile', '*.map'), ('Wszystkie pliki', '*.*')))
        if path:
            self.template_var.set(path)

    def current_angle_tag(self) -> str:
        raw = self.angle_var.get().strip().replace(',', '.')
        try:
            angle = float(raw)
            text = str(int(angle)) if angle.is_integer() else f'{angle:g}'
        except ValueError:
            text = raw or 'angle'
        return text.replace('-', 'minus').replace('.', 'p').replace('+', 'plus')

    def suggest_output_folder(self, input_path: Path) -> Path:
        return input_path.parent / f'rotated_split_{input_path.stem}_{self.current_angle_tag()}deg'

    def auto_output_folder(self, only_if_possible: bool=False, only_if_autogenerated: bool=False) -> None:
        input_text = self.input_var.get().strip()
        if not input_text:
            if not only_if_possible:
                messagebox.showinfo('Brak pliku', 'Najpierw wybierz plik wejściowy.')
            return
        input_path = Path(input_text)
        suggested = self.suggest_output_folder(input_path)
        if only_if_autogenerated:
            current = self.output_folder_var.get().strip()
            if current:
                cur = Path(current)
                if cur.parent != input_path.parent:
                    return
                if not cur.name.startswith(f'rotated_split_{input_path.stem}_'):
                    return
        self.output_folder_var.set(str(suggested))

    def on_use_center_changed(self) -> None:
        state = 'disabled' if self.use_center_var.get() else 'normal'
        self.pivot_x_entry.configure(state=state)
        self.pivot_y_entry.configure(state=state)
        self.update_center_from_tile_size()

    def update_center_from_tile_size(self) -> None:
        if not self.use_center_var.get():
            return
        try:
            tile_size = parse_float_from_gui(self.tile_size_var.get(), 'Rozmiar kafla')
            center = tile_size / 2.0
            self.pivot_x_var.set(f'{center:g}')
            self.pivot_y_var.set(f'{center:g}')
        except Exception:
            pass

    def build_settings_from_gui(self) -> RotateSettings:
        self._ensure_terrain_paint_option_vars()
        angle = parse_float_from_gui(self.angle_var.get(), 'Kąt obrotu')
        tile_size = parse_float_from_gui(self.tile_size_var.get(), 'Rozmiar kafla')
        if tile_size <= 0:
            raise ValueError('Rozmiar kafla musi być dodatni.')
        if self.use_center_var.get():
            pivot_x = tile_size / 2.0
            pivot_y = tile_size / 2.0
            self.pivot_x_var.set(f'{pivot_x:g}')
            self.pivot_y_var.set(f'{pivot_y:g}')
        else:
            pivot_x = parse_float_from_gui(self.pivot_x_var.get(), 'Środek obrotu X')
            pivot_y = parse_float_from_gui(self.pivot_y_var.get(), 'Środek obrotu Y')
        precision = parse_int_from_gui(self.precision_var.get(), 'Cyfry po przecinku', 0, 12)
        terrain_default_height = parse_float_from_gui(self.terrain_default_height_var.get(), 'Wysokość domyślna terenu')
        terrain_height_bias = parse_float_from_gui(self.terrain_height_bias_var.get(), 'Korekta wysokości terenu')
        terrain_source_path: Optional[Path] = None
        terrain_source_text = self.terrain_source_var.get().strip()
        if terrain_source_text:
            terrain_source_path = Path(terrain_source_text)
            if not terrain_source_path.exists() or not terrain_source_path.is_file():
                raise ValueError(f'Wskazany plik .terrain nie istnieje albo nie jest plikiem:\n{terrain_source_path}')
        if not self.rotate_objects_var.get() and (not self.rotate_splines_var.get()) and (not self.rotate_terrain_var.get()):
            raise ValueError('Zaznacz przynajmniej jedną kategorię: [object], [spline] albo .map.terrain.')
        return RotateSettings(angle_deg=angle, tile_size=tile_size, pivot_x=pivot_x, pivot_y=pivot_y, precision=precision, rotate_objects=self.rotate_objects_var.get(), rotate_splines=self.rotate_splines_var.get(), move_spline_attachments=self.move_spline_attachments_var.get(), move_spline_attachment_repeaters=self.move_spline_attachment_repeaters_var.get(), move_attached_objects=self.move_attached_objects_var.get(), positive_angle_is_omsi_clockwise=self.omsi_clockwise_var.get(), use_source_neighbor_templates=self.use_neighbor_templates_var.get(), use_blank_template=self.use_blank_template_var.get(), use_minimal_blank_when_needed=self.use_minimal_blank_var.get(), clean_template_movable_blocks=self.clean_template_var.get(), create_footprint_tiles=self.create_footprint_tiles_var.get(), rotate_terrain=self.rotate_terrain_var.get(), terrain_use_all_source_tiles=self.terrain_use_all_sources_var.get(), terrain_source_path=terrain_source_path, terrain_default_height=terrain_default_height, terrain_height_bias=terrain_height_bias, allow_flat_terrain_fallback=self.allow_flat_terrain_fallback_var.get(), generate_terrain_rdy=self.generate_terrain_rdy_var.get(), rotate_companion_bitmaps=self.rotate_bitmaps_var.get(), terrain_paint_dds_flip_y=self.terrain_paint_dds_flip_y_var.get(), terrain_paint_dds_fast_scatter=getattr(self, 'terrain_paint_dds_fast_scatter_var', tk.BooleanVar(value=False)).get(), terrain_paint_dds_close_gaps=self.terrain_paint_dds_close_gaps_var.get(), terrain_paint_dds_conservative_sampling=self.terrain_paint_dds_conservative_var.get(), terrain_paint_dds_close_tiny_gaps=self.terrain_paint_dds_close_gaps_var.get(), terrain_anti_spike_filter=self.terrain_anti_spike_var.get())

    def get_paths(self) -> Tuple[Path, Path, Optional[Path]]:
        input_text = self.input_var.get().strip()
        if not input_text:
            raise ValueError('Nie wybrano pliku wejściowego tile_X_Y.map.')
        input_path = Path(input_text)
        if not input_path.exists() or not input_path.is_file():
            raise ValueError(f'Plik wejściowy nie istnieje albo nie jest plikiem:\n{input_path}')
        parse_tile_coord_from_name(input_path)
        output_text = self.output_folder_var.get().strip()
        if not output_text:
            raise ValueError('Nie wybrano folderu wynikowego.')
        output_folder = Path(output_text)
        try:
            if output_folder.resolve(strict=False) == input_path.parent.resolve(strict=False):
                raise ValueError('Dla bezpieczeństwa folder wynikowy nie może być tym samym folderem, w którym leży oryginalny plik mapy.\nWybierz osobny folder wynikowy, np. podfolder rotated_split_...')
        except RuntimeError:
            pass
        if output_folder.exists() and (not output_folder.is_dir()):
            raise ValueError(f'Nowy folder wyniku wskazuje na plik, a nie folder:\n{output_folder}')
        template_path: Optional[Path] = None
        template_text = self.template_var.get().strip()
        if template_text:
            template_path = Path(template_text)
            if not template_path.exists() or not template_path.is_file():
                raise ValueError(f"Szablon pustego tile'a nie istnieje albo nie jest plikiem:\n{template_path}")
        return (input_path, output_folder, template_path)

    def build_plan_from_gui(self) -> Tuple[RotationPlan, RotateSettings]:
        settings = self.build_settings_from_gui()
        input_path, output_folder, template_path = self.get_paths()
        plan = build_rotation_plan(input_path, output_folder, settings, template_path)
        return (plan, settings)

    def preview(self) -> None:
        try:
            plan, settings = self.build_plan_from_gui()
            self.write_log(build_report(plan, settings, saved=False) + '\n')
        except Exception as exc:
            self.show_error('Nie udało się wykonać analizy', exc)

    def save(self) -> None:
        try:
            plan, settings = self.build_plan_from_gui()
            existing = [output_path_for_coord(plan.output_folder, coord) for coord in plan.output_files if output_path_for_coord(plan.output_folder, coord).exists()]
            if existing and self.overwrite_existing_var.get():
                ok = messagebox.askyesno('Nadpisywanie plików', f'Program nadpisze {len(existing)} istniejących plików w folderze wynikowym.\nJeżeli kopie .bak są włączone, zostaną utworzone przed zapisem.\n\nKontynuować?')
                if not ok:
                    self.write_log('Zapis anulowany przez użytkownika.\n')
                    return
            backups = save_rotation_plan(plan, overwrite_existing=self.overwrite_existing_var.get(), backup_existing=self.backup_existing_var.get())
            self.write_log(build_report(plan, settings, saved=True, backups=backups) + '\n')
            messagebox.showinfo('Gotowe', f'Zapisano {len(plan.output_files)} plików tile w folderze:\n{plan.output_folder}\n\nJeżeli obracałeś całą mapę, nie mieszaj starego folderu mapy z nowym wynikiem. Usuń albo odłóż starą mapę z OMSI 2\\maps i przenieś cały folder wynikowy jako nową mapę.')
        except Exception as exc:
            self.show_error('Nie udało się zapisać', exc)

    def show_error(self, title: str, exc: Exception) -> None:
        message = str(exc) or exc.__class__.__name__
        self.write_log(f'BŁĄD: {title}: {message}\n')
        self.write_log(traceback.format_exc() + '\n')
        messagebox.showerror(title, message)

def main() -> int:
    prepare_windows_app_identity()
    app = SmartTileRotatorApp()
    app.mainloop()
    return 0

import math
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
core.APP_NAME = 'Rotator Kafli'
core.APP_VERSION = '1.0'

@dataclass
class MultiSourceTile:
    coord: core.TileCoord
    path: Path
    lines: List[str]
    encoding: core.EncodingInfo
    blocks: List[core.SectionBlock]
    line_ending: str
    stripped_lines: List[str]
    spline_count: int = 0
ProgressCallback = Optional[Callable[[str, Optional[int], Optional[int]], None]]

def emit_progress(callback: ProgressCallback, message: str, current: Optional[int]=None, total: Optional[int]=None) -> None:
    if callback is None:
        return
    try:
        callback(message, current, total)
    except Exception:
        pass

def progress_tick(callback: ProgressCallback, message: str, current: int, total: int, every: int=1) -> None:
    if callback is None:
        return
    if current == 1 or current == total or every <= 1 or (current % every == 0):
        emit_progress(callback, message, current, total)
NUMPY_INSTALL_LOG: List[str] = []

def _try_import_numpy():
    try:
        import numpy as numpy_module
        return numpy_module
    except Exception:
        return None

def ensure_numpy_available():
    numpy_module = _try_import_numpy()
    if numpy_module is not None:
        NUMPY_INSTALL_LOG.append(f"NumPy: dostępne ({getattr(numpy_module, '__version__', 'unknown')}) — szybki silnik DDS aktywny.")
        return numpy_module
    NUMPY_INSTALL_LOG.append('NumPy: brak — próbuję automatycznie zainstalować pakiet numpy dla szybszego DDS.')
    try:
        result = subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', 'numpy'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=240)
        tail = (result.stdout or '').strip().splitlines()[-8:]
        if result.returncode == 0:
            numpy_module = _try_import_numpy()
            if numpy_module is not None:
                NUMPY_INSTALL_LOG.append(f"NumPy: instalacja zakończona powodzeniem ({getattr(numpy_module, '__version__', 'unknown')}).")
                return numpy_module
        NUMPY_INSTALL_LOG.append(f'NumPy: pip zwrócił kod {result.returncode}; program użyje wolniejszego fallbacku.')
        if tail:
            NUMPY_INSTALL_LOG.append('Ostatnie linie instalacji NumPy:')
            NUMPY_INSTALL_LOG.extend((f'  {line}' for line in tail))
    except Exception as exc:
        NUMPY_INSTALL_LOG.append(f'NumPy: instalacja nie powiodła się ({exc}); program użyje wolniejszego fallbacku.')
    return None


NP = ensure_numpy_available()
np = NP
core.DEPENDENCY_INSTALL_LOG.extend(NUMPY_INSTALL_LOG)

def _np_bilinear_u8(pix, px, py):
    np = NP
    height, width = pix.shape
    out = np.zeros(px.shape, dtype=np.float32)
    if width <= 0 or height <= 0:
        return out
    valid = (px >= -0.5) & (py >= -0.5) & (px <= width - 0.5) & (py <= height - 0.5)
    if not bool(valid.any()):
        return out
    x = np.clip(px, 0.0, width - 1.0)
    y = np.clip(py, 0.0, height - 1.0)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, width - 1)
    y1 = np.minimum(y0 + 1, height - 1)
    tx = x - x0
    ty = y - y0
    p00 = pix[y0, x0].astype(np.float32)
    p10 = pix[y0, x1].astype(np.float32)
    p01 = pix[y1, x0].astype(np.float32)
    p11 = pix[y1, x1].astype(np.float32)
    vals = (p00 * (1.0 - tx) + p10 * tx) * (1.0 - ty) + (p01 * (1.0 - tx) + p11 * tx) * ty
    out[valid] = vals[valid]
    return out

def _np_sample_mask_for_rotation(mask_array, src_px, src_py, settings: core.RotateSettings):
    np = NP
    if not getattr(settings, 'terrain_paint_dds_conservative_sampling', True) or not core.is_non_right_angle(settings.angle_deg):
        return _np_bilinear_u8(mask_array, src_px, src_py)
    best = _np_bilinear_u8(mask_array, src_px, src_py)
    for ox, oy in ((-0.22, 0.0), (0.22, 0.0), (0.0, -0.22), (0.0, 0.22)):
        value = _np_bilinear_u8(mask_array, src_px + ox, src_py + oy)
        best = np.maximum(best, value)
    return best

def _np_close_tiny_gaps(mask_bytes: bytes, width: int, height: int) -> bytes:
    np = NP
    if np is None or width < 3 or height < 3 or (not mask_bytes):
        return bytes(mask_bytes)
    arr = np.frombuffer(mask_bytes, dtype=np.uint8).reshape((height, width))
    src = arr > 0
    inner = src[1:-1, 1:-1]
    left = src[1:-1, :-2]
    right = src[1:-1, 2:]
    up = src[:-2, 1:-1]
    down = src[2:, 1:-1]
    ul = src[:-2, :-2]
    ur = src[:-2, 2:]
    dl = src[2:, :-2]
    dr = src[2:, 2:]
    count = left.astype(np.uint8) + right.astype(np.uint8) + up.astype(np.uint8) + down.astype(np.uint8) + ul.astype(np.uint8) + ur.astype(np.uint8) + dl.astype(np.uint8) + dr.astype(np.uint8)
    fill = ~inner & (left & right | up & down | ul & dr | ur & dl | (count >= 5))
    out = arr.copy()
    sub = out[1:-1, 1:-1]
    sub[fill] = 255
    return out.tobytes()

def _seal_paint_seams(outputs: Dict[core.TileCoord, bytearray], width: int, height: int, radius: int=2) -> None:
    if width < 2 or height < 2 or (not outputs):
        return
    radius = max(1, min(radius, width // 8 if width >= 16 else 1, height // 8 if height >= 16 else 1))

    def row_max(arr: bytearray, y: int, x0: int, x1: int) -> int:
        yy0 = max(0, y - radius)
        yy1 = min(height - 1, y + radius)
        best = 0
        for yy in range(yy0, yy1 + 1):
            base = yy * width
            for xx in range(max(0, x0), min(width - 1, x1) + 1):
                v = arr[base + xx]
                if v > best:
                    best = v
        return best

    def col_max(arr: bytearray, x: int, y0: int, y1: int) -> int:
        xx0 = max(0, x - radius)
        xx1 = min(width - 1, x + radius)
        best = 0
        for yy in range(max(0, y0), min(height - 1, y1) + 1):
            base = yy * width
            for xx in range(xx0, xx1 + 1):
                v = arr[base + xx]
                if v > best:
                    best = v
        return best
    for coord, arr in list(outputs.items()):
        right = outputs.get(core.TileCoord(coord.x + 1, coord.y))
        if right is not None:
            for y in range(height):
                best = max(row_max(arr, y, width - radius, width - 1), row_max(right, y, 0, radius - 1))
                if best:
                    yy0 = max(0, y - radius // 2)
                    yy1 = min(height - 1, y + radius // 2)
                    for yy in range(yy0, yy1 + 1):
                        base = yy * width
                        for xx in range(width - radius, width):
                            if best > arr[base + xx]:
                                arr[base + xx] = best
                        for xx in range(0, radius):
                            if best > right[base + xx]:
                                right[base + xx] = best
        up = outputs.get(core.TileCoord(coord.x, coord.y + 1))
        if up is not None:
            for x in range(width):
                best = max(col_max(arr, x, 0, radius - 1), col_max(up, x, height - radius, height - 1))
                if best:
                    xx0 = max(0, x - radius // 2)
                    xx1 = min(width - 1, x + radius // 2)
                    for xx in range(xx0, xx1 + 1):
                        for yy in range(0, radius):
                            idx = yy * width + xx
                            if best > arr[idx]:
                                arr[idx] = best
                        for yy in range(height - radius, height):
                            idx = yy * width + xx
                            if best > up[idx]:
                                up[idx] = best

def numpy_dds_engine_available() -> bool:
    return NP is not None

def list_tile_map_files(folder: Path) -> List[Path]:
    return sorted((path for path in folder.glob('tile_*_*.map') if path.is_file() and core.TILE_RE.match(path.name)), key=lambda p: (core.parse_tile_coord_from_name(p).x, core.parse_tile_coord_from_name(p).y))

def read_active_tile_coords_from_global_cfg(folder: Path) -> List[core.TileCoord]:
    path = folder / 'global.cfg'
    if not path.exists() or not path.is_file():
        return []
    try:
        lines, _info = core.read_map_lines(path)
    except Exception:
        return []
    coords: List[core.TileCoord] = []
    seen = set()
    i = 0
    while i < len(lines):
        if lines[i].strip().lower() == '[map]' and i + 2 < len(lines):
            x_val = _parse_global_int_line(lines[i + 1])
            y_val = _parse_global_int_line(lines[i + 2])
            if x_val is not None and y_val is not None:
                coord = core.TileCoord(x_val, y_val)
                if coord not in seen:
                    seen.add(coord)
                    coords.append(coord)
            i += 4
            continue
        i += 1
    return sorted(coords, key=lambda c: (c.x, c.y))

def choose_multi_available_and_selected(input_folder: Path, selection_text: str) -> Tuple[Dict[core.TileCoord, Path], List[core.TileCoord], List[str], bool]:
    all_files = {core.parse_tile_coord_from_name(path): path for path in list_tile_map_files(input_folder)}
    warnings: List[str] = []
    text = selection_text.strip()
    if text and text.lower() not in {'*', 'all', 'wszystkie', 'całość', 'calosc', 'cała mapa', 'cala mapa'}:
        return (all_files, parse_tile_selection_text(selection_text, all_files), warnings, False)
    active_from_global = read_active_tile_coords_from_global_cfg(input_folder)
    if active_from_global:
        missing = [coord for coord in active_from_global if coord not in all_files]
        selected = [coord for coord in active_from_global if coord in all_files]
        extra_files = sorted(set(all_files) - set(active_from_global), key=lambda c: (c.x, c.y))
        if missing:
            preview = ', '.join((coord.filename() for coord in missing[:10]))
            if len(missing) > 10:
                preview += f', ... oraz {len(missing) - 10} kolejnych'
            warnings.append(f'global.cfg ma {len(missing)} wpisów [map] bez odpowiadającego pliku tile_X_Y.map; pominięto: {preview}.')
        if extra_files:
            preview = ', '.join((coord.filename() for coord in extra_files[:10]))
            if len(extra_files) > 10:
                preview += f', ... oraz {len(extra_files) - 10} kolejnych'
            warnings.append(f'Puste pole kafli: używam aktywnych kafli z global.cfg ({len(selected)}). Ignoruję {len(extra_files)} dodatkowych plików tile_*.map nieobecnych w global.cfg, np. {preview}. To chroni przed losowymi starymi/testowymi maskami DDS.')
        else:
            warnings.append(f'Puste pole kafli: używam aktywnych kafli z global.cfg ({len(selected)} wpisów [map]).')
        if selected:
            return (all_files, selected, warnings, True)
    selected = parse_tile_selection_text(selection_text, all_files)
    warnings.append('Nie użyto global.cfg jako listy aktywnych kafli — fallback do wszystkich plików tile_X_Y.map w folderze.')
    return (all_files, selected, warnings, False)

def parse_tile_selection_text(selection_text: str, available: Dict[core.TileCoord, Path]) -> List[core.TileCoord]:
    text = selection_text.strip()
    if not text or text.lower() in {'*', 'all', 'wszystkie', 'całość', 'calosc', 'cała mapa', 'cala mapa'}:
        return sorted(available, key=lambda c: (c.x, c.y))
    found: List[core.TileCoord] = []
    seen = set()
    pattern = re.compile('tile_(-?\\d+)_(-?\\d+)(?:\\.map)?|(?<!\\d)(-?\\d+)\\s*[_,:/]\\s*(-?\\d+)', re.IGNORECASE)
    for match in pattern.finditer(text):
        if match.group(1) is not None:
            x, y = (int(match.group(1)), int(match.group(2)))
        else:
            x, y = (int(match.group(3)), int(match.group(4)))
        coord = core.TileCoord(x, y)
        if coord not in available:
            raise ValueError(f'Wybrano kafel {coord.filename()}, ale takiego pliku nie ma w folderze źródłowym.')
        if coord not in seen:
            seen.add(coord)
            found.append(coord)
    if not found:
        raise ValueError('Nie udało się odczytać listy kafli. Zostaw pole puste dla wszystkich kafli albo wpisz np.:\ntile_0_0.map; tile_1_0.map; 0_-1')
    return sorted(found, key=lambda c: (c.x, c.y))

def compute_selection_center(coords: Sequence[core.TileCoord], tile_size: float) -> Tuple[float, float]:
    if not coords:
        raise ValueError('Nie wybrano żadnych kafli do obrotu.')
    min_x = min((c.x * tile_size for c in coords))
    max_x = max(((c.x + 1) * tile_size for c in coords))
    min_y = min((c.y * tile_size for c in coords))
    max_y = max(((c.y + 1) * tile_size for c in coords))
    return ((min_x + max_x) / 2.0, (min_y + max_y) / 2.0)

def rotate_global_point(x: float, y: float, settings: core.RotateSettings) -> Tuple[float, float]:
    angle = math.radians(core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = x - settings.pivot_x
    dy = y - settings.pivot_y
    return (settings.pivot_x + dx * cos_a - dy * sin_a, settings.pivot_y + dx * sin_a + dy * cos_a)

def inverse_rotate_global_point(x: float, y: float, settings: core.RotateSettings) -> Tuple[float, float]:
    inv = core.RotateSettings(**settings.__dict__)
    inv.angle_deg = -settings.angle_deg
    return rotate_global_point(x, y, inv)

def local_to_global_abs(coord: core.TileCoord, local_x: float, local_y: float, settings: core.RotateSettings) -> Tuple[float, float]:
    return (coord.x * settings.tile_size + local_x, coord.y * settings.tile_size + local_y)

def global_to_tile_local(global_x: float, global_y: float, settings: core.RotateSettings) -> Tuple[core.TileCoord, float, float]:
    tile_x, local_x = core.split_to_tile_offset(global_x, settings.tile_size)
    tile_y, local_y = core.split_to_tile_offset(global_y, settings.tile_size)
    return (core.TileCoord(tile_x, tile_y), local_x, local_y)

def rotated_footprint_tile_coords_global(source_coord: core.TileCoord, settings: core.RotateSettings) -> List[core.TileCoord]:
    size = settings.tile_size
    left = source_coord.x * size
    bottom = source_coord.y * size
    corners = [(left, bottom), (left + size, bottom), (left + size, bottom + size), (left, bottom + size)]
    polygon = [rotate_global_point(x, y, settings) for x, y in corners]
    min_x = min((x for x, _ in polygon))
    max_x = max((x for x, _ in polygon))
    min_y = min((y for _, y in polygon))
    max_y = max((y for _, y in polygon))
    min_tx = math.floor(min_x / size)
    max_tx = math.floor((max_x - core.EPSILON) / size)
    min_ty = math.floor(min_y / size)
    max_ty = math.floor((max_y - core.EPSILON) / size)
    coords: List[core.TileCoord] = []
    for tx in range(int(min_tx), int(max_tx) + 1):
        for ty in range(int(min_ty), int(max_ty) + 1):
            rect_left = tx * size
            rect_right = (tx + 1) * size
            rect_bottom = ty * size
            rect_top = (ty + 1) * size
            if core.polygon_intersects_rect(polygon, rect_left, rect_bottom, rect_right, rect_top):
                coords.append(core.TileCoord(tx, ty))
    return sorted(set(coords), key=lambda c: (c.x, c.y))

def source_candidates_for_absolute_axis(value: float, tile_size: float) -> List[Tuple[int, float]]:
    return core.source_candidates_for_axis(value, tile_size)

def sample_selected_terrain_mosaic_height(source_grids: Dict[core.TileCoord, core.TerrainGrid], selected_coords: set[core.TileCoord], src_global_x: float, src_global_y: float, settings: core.RotateSettings) -> float:
    x_candidates = source_candidates_for_absolute_axis(src_global_x, settings.tile_size)
    y_candidates = source_candidates_for_absolute_axis(src_global_y, settings.tile_size)
    for tile_x, local_x in x_candidates:
        for tile_y, local_y in y_candidates:
            coord = core.TileCoord(tile_x, tile_y)
            if coord not in selected_coords:
                continue
            grid = source_grids.get(coord)
            if grid is not None:
                return core.sample_terrain_height(grid, local_x, local_y, settings.tile_size, settings.terrain_default_height)
    return float(settings.terrain_default_height)

def rotate_block_global(source: MultiSourceTile, block: core.SectionBlock, settings: core.RotateSettings, stats: core.RotationStats, original_spline_index: Optional[int]=None) -> Optional[core.RotatedBlock]:
    if block.header == '[object]':
        x_offset, y_offset, rot_offset = (4, 5, 7)
    elif block.header in core.SPLINE_HEADERS:
        x_offset, y_offset, rot_offset = (6, 8, 9)
    else:
        return None
    x_index = block.header_index + x_offset
    y_index = block.header_index + y_offset
    rot_index = block.header_index + rot_offset
    max_index = max(x_index, y_index, rot_index)
    if max_index >= len(source.lines) or max_index >= block.end_index:
        stats.parse_errors.append(f'{source.coord.filename()}, {block.header}, linia {block.line_number}: blok jest krótszy niż oczekiwano. Pominięto.')
        return None
    try:
        x = core.parse_float_from_map_line(source.lines[x_index])
        y = core.parse_float_from_map_line(source.lines[y_index])
        rotation = core.parse_float_from_map_line(source.lines[rot_index])
    except Exception as exc:
        stats.parse_errors.append(f'{source.coord.filename()}, {block.header}, linia {block.line_number}: nie udało się odczytać x/y/rotation ({exc}). Pominięto.')
        return None
    global_x, global_y = local_to_global_abs(source.coord, x, y, settings)
    new_global_x, new_global_y = rotate_global_point(global_x, global_y, settings)
    target_coord, local_x, local_y = global_to_tile_local(new_global_x, new_global_y, settings)
    new_rotation = core.normalize_angle(rotation + core.rotation_delta_for_map(settings))
    block_lines = list(source.lines[block.start_index:block.end_index])
    core.replace_numeric_line_in_block(block_lines, x_index, block.start_index, local_x, settings.precision)
    core.replace_numeric_line_in_block(block_lines, y_index, block.start_index, local_y, settings.precision)
    core.replace_numeric_line_in_block(block_lines, rot_index, block.start_index, new_rotation, settings.precision)
    if block.header == '[object]':
        stats.objects_changed += 1
    elif block.header in core.SPLINE_HEADERS:
        stats.splines_changed += 1
    tile_offset = (target_coord.x - source.coord.x, target_coord.y - source.coord.y)
    if tile_offset != (0, 0):
        stats.moved_to_other_tiles += 1
    stats.tile_block_counts[target_coord] = stats.tile_block_counts.get(target_coord, 0) + 1
    return core.RotatedBlock(block_type=block.header, original_line_number=block.line_number, source_range=(block.start_index, block.end_index), target_coord=target_coord, tile_offset=tile_offset, local_x=local_x, local_y=local_y, global_like_x=new_global_x, global_like_y=new_global_y, rotation=new_rotation, lines=block_lines, original_spline_index=original_spline_index)

def assign_multi_spline_indices(sources: Dict[core.TileCoord, MultiSourceTile], rotated_splines_by_source_index: Dict[Tuple[core.TileCoord, int], core.RotatedBlock], output_bases: Dict[core.TileCoord, List[str]]) -> Dict[Tuple[core.TileCoord, int], int]:
    new_index_by_key: Dict[Tuple[core.TileCoord, int], int] = {}
    next_index_by_target: Dict[core.TileCoord, int] = {coord: core.count_spline_blocks(lines) for coord, lines in output_bases.items()}
    for source_coord in sorted(sources, key=lambda c: (c.x, c.y)):
        source = sources[source_coord]
        for original_index in range(source.spline_count):
            rotated = rotated_splines_by_source_index.get((source_coord, original_index))
            if rotated is None:
                continue
            target = rotated.target_coord
            if target not in next_index_by_target:
                next_index_by_target[target] = 0
            new_index_by_key[source_coord, original_index] = next_index_by_target[target]
            next_index_by_target[target] += 1
    return new_index_by_key

def inverse_source_coord_for_output_tile_center(target_coord: core.TileCoord, sources: Dict[core.TileCoord, MultiSourceTile], settings: core.RotateSettings) -> Optional[core.TileCoord]:
    if not sources:
        return None

    def probe(px: float, py: float) -> Optional[core.TileCoord]:
        sx, sy = inverse_rotate_global_point(px, py, settings)
        try:
            sc, _lx, _ly = global_to_tile_local(sx, sy, settings)
        except Exception:
            return None
        return sc if sc in sources else None
    size = settings.tile_size
    probes = [(0.5, 0.5), (0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75), (0.5, 0.25), (0.5, 0.75), (0.25, 0.5), (0.75, 0.5)]
    votes: Dict[core.TileCoord, int] = {}
    for fx, fy in probes:
        candidate = probe(target_coord.x * size + fx * size, target_coord.y * size + fy * size)
        if candidate is not None:
            votes[candidate] = votes.get(candidate, 0) + 1
    if votes:
        return max(votes, key=votes.get)
    return None

def choose_multi_base_for_target(coord: core.TileCoord, sources: Dict[core.TileCoord, MultiSourceTile], any_input_path: Path, output_folder: Path, template_path: Optional[Path], input_encoding: core.EncodingInfo, settings: core.RotateSettings, stats: core.RotationStats, fallback_line_ending: str) -> Tuple[List[str], core.EncodingInfo, str]:
    source_coord_for_base = inverse_source_coord_for_output_tile_center(coord, sources, settings)
    if source_coord_for_base is not None:
        source = sources[source_coord_for_base]
        return (list(source.stripped_lines), source.encoding, f'baza terenowa/warstw DDS z {source_coord_for_base.filename()} po odwrotnym obrocie')
    if coord in sources:
        source = sources[coord]
        stats.warnings.append(f'{coord.filename()}: awaryjnie użyto bazy o tym samym numerze, bo nie udało się dopasować źródła przez odwrotny obrót.')
        return (list(source.stripped_lines), source.encoding, f'awaryjnie oryginalny {coord.filename()} po usunięciu ruchomych bloków')
    if settings.rotate_terrain and sources:
        first = sources[sorted(sources, key=lambda c: (c.x, c.y))[0]]
        stats.warnings.append(f'{coord.filename()}: nie znaleziono dopasowanej bazy terenowej; użyto pierwszego źródłowego kafla jako szablonu.')
        return (list(first.stripped_lines), first.encoding, 'awaryjny szablon tekstowy z pierwszego wybranego kafla')
    return core.choose_base_for_new_tile(coord, any_input_path, output_folder, template_path, input_encoding, settings, stats, fallback_line_ending)

def load_multi_source_terrain_grids(input_folder: Path, selected_coords: Sequence[core.TileCoord], settings: core.RotateSettings, stats: core.RotationStats) -> Tuple[Dict[core.TileCoord, core.TerrainGrid], Optional[Path]]:
    source_grids: Dict[core.TileCoord, core.TerrainGrid] = {}
    all_heights: List[float] = []
    first_path: Optional[Path] = None
    skipped: List[str] = []
    expected_intervals: Optional[int] = None
    manual = settings.terrain_source_path
    if manual is not None and len(selected_coords) == 1:
        path_by_coord = {selected_coords[0]: manual}
    else:
        if manual is not None and len(selected_coords) > 1:
            stats.warnings.append('W trybie wielu kafli ręcznie wskazany pojedynczy .terrain jest ignorowany. Program używa plików tile_X_Y.map.terrain odpowiadających wybranym kaflom.')
        path_by_coord = {coord: input_folder / f'{coord.filename()}.terrain' for coord in selected_coords}
    missing: List[str] = []
    for coord in sorted(selected_coords, key=lambda c: (c.x, c.y)):
        path = path_by_coord[coord]
        if not path.exists() or not path.is_file():
            missing.append(path.name)
            continue
        try:
            grid = core.read_terrain_grid(path)
        except Exception as exc:
            skipped.append(f'{path.name} ({exc})')
            continue
        if expected_intervals is None:
            expected_intervals = grid.intervals
        elif grid.intervals != expected_intervals:
            skipped.append(f'{path.name} (N={grid.intervals}, oczekiwano N={expected_intervals})')
            continue
        source_grids[coord] = grid
        all_heights.extend(grid.heights)
        if first_path is None:
            first_path = path
    if missing:
        stats.warnings.append('Brak plików .terrain dla części wybranych kafli: ' + ', '.join(missing[:12]) + ('...' if len(missing) > 12 else ''))
    if skipped:
        stats.warnings.append('Pominięto część plików .terrain: ' + ', '.join(skipped[:8]) + ('...' if len(skipped) > 8 else ''))
    if not source_grids:
        if not settings.allow_flat_terrain_fallback:
            raise ValueError('Nie znaleziono żadnego poprawnego pliku .terrain dla wybranych kafli.\nW trybie multi program wymaga plików tile_X_Y.map.terrain dla obracanego zestawu, żeby nie tworzyć płaskich dziur.')
        flat = core.make_flat_terrain_grid(core.DEFAULT_TERRAIN_INTERVALS, settings.terrain_default_height)
        for coord in selected_coords:
            source_grids[coord] = flat
        stats.terrain_used_blank_source = True
        stats.warnings.append('Użyto awaryjnego płaskiego terenu dla wszystkich wybranych kafli.')
        first_path = None
        all_heights = flat.heights
        expected_intervals = flat.intervals
    stats.terrain_input_found = bool(source_grids) and (not stats.terrain_used_blank_source)
    stats.terrain_sources_loaded = len(source_grids)
    stats.terrain_source_path = str(first_path) if first_path else str(input_folder)
    stats.terrain_resolution = expected_intervals
    stats.terrain_source_min = min(all_heights) if all_heights else 0.0
    stats.terrain_source_max = max(all_heights) if all_heights else 0.0
    stats.terrain_source_nonzero = sum((1 for value in all_heights if abs(value) > 1e-06))
    preview = ', '.join((coord.filename() for coord in sorted(source_grids, key=lambda c: (c.x, c.y))[:10]))
    if len(source_grids) > 10:
        preview += f', ... oraz {len(source_grids) - 10} kolejnych'
    stats.terrain_source_tiles_preview = preview
    return (source_grids, first_path)

def build_multi_rotated_terrain_outputs(input_folder: Path, selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Tuple[Dict[core.TileCoord, bytes], Optional[Path]]:
    selected_set = set(selected_coords)
    source_grids, first_source_path = load_multi_source_terrain_grids(input_folder, selected_coords, settings, stats)
    sample_grid = next(iter(source_grids.values()))
    n = sample_grid.intervals
    width = n + 1
    step = settings.tile_size / n
    outputs: Dict[core.TileCoord, bytes] = {}
    target_list = sorted(set(target_coords), key=lambda c: (c.x, c.y))
    emit_progress(progress_callback, f"Teren: generowanie .terrain dla {len(target_list)} wynikowych tile'i...", 0, len(target_list))
    for terrain_i, coord in enumerate(target_list, start=1):
        progress_tick(progress_callback, f'Teren: {coord.filename()}', terrain_i, len(target_list), every=1)
        out_heights: List[float] = []
        for row in range(width):
            local_y = row * step
            global_y = coord.y * settings.tile_size + local_y
            for col in range(width):
                local_x = col * step
                global_x = coord.x * settings.tile_size + local_x
                src_x, src_y = inverse_rotate_global_point(global_x, global_y, settings)
                height = sample_selected_terrain_mosaic_height(source_grids, selected_set, src_x, src_y, settings) + float(getattr(settings, 'terrain_height_bias', 0.0))
                out_heights.append(height)
        out_grid = core.TerrainGrid(intervals=n, heights=out_heights)
        out_min, out_max, out_nonzero = core.terrain_height_stats(out_grid)
        if abs(out_max - out_min) > 1e-06:
            stats.terrain_output_nonflat_files += 1
        stats.terrain_output_total_nonzero += out_nonzero
        outputs[coord] = core.terrain_grid_to_bytes(out_grid)
    stats.terrain_files_written = len(outputs)
    if outputs and stats.terrain_output_nonflat_files == 0 and (not stats.terrain_used_blank_source):
        stats.warnings.append('W trybie multi wszystkie wygenerowane .terrain wyszły płaskie mimo znalezionych źródeł. Sprawdź, czy wybrane kafle faktycznie mają niepłaski teren oraz czy punkt obrotu jest poprawny.')
    return (outputs, first_source_path)

def bitmap_multi_key(source_map: Path, bitmap_path: Path, input_folder: Path) -> Optional[Tuple[Path, str, str, str]]:
    try:
        rel_parent = bitmap_path.parent.relative_to(input_folder)
    except ValueError:
        rel_parent = Path('.')
    name = bitmap_path.name
    if name.startswith(source_map.name):
        return (rel_parent, 'mapname', name[len(source_map.name):], bitmap_path.suffix.lower())
    if name.startswith(source_map.stem):
        return (rel_parent, 'tilestem', name[len(source_map.stem):], bitmap_path.suffix.lower())
    return None

def output_bitmap_path_for_multi_key(output_folder: Path, key: Tuple[Path, str, str, str], coord: core.TileCoord) -> Path:
    rel_parent, prefix_kind, suffix, _ext = key
    if prefix_kind == 'mapname':
        name = coord.filename() + suffix
    else:
        name = f'tile_{coord.x}_{coord.y}' + suffix
    if str(rel_parent) == '.':
        return output_folder / name
    return output_folder / rel_parent / name

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    selected_set = set(selected_coords)
    target_set = sorted(set(target_coords), key=lambda c: (c.x, c.y))
    target_set_lookup = set(target_set)

    def target_tiles_for_source_bitmap_group(source_coords: Iterable[core.TileCoord]) -> List[core.TileCoord]:
        coords: set[core.TileCoord] = set()
        for source_coord in source_coords:
            coords.update(rotated_footprint_tile_coords_global(source_coord, settings))
        expanded = set(coords)
        for c in list(coords):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    expanded.add(core.TileCoord(c.x + dx, c.y + dy))
        coords = expanded & target_set_lookup
        if not coords:
            return []
        return sorted(coords, key=lambda c: (c.x, c.y))

    def dds_axis_candidates(value: float, tile_size: float, pixel_step: float) -> List[Tuple[int, float]]:
        base = math.floor(value / tile_size)
        candidates: List[Tuple[int, float]] = []
        margin = max(core.EPSILON, pixel_step * 0.75)
        for tile in (base - 1, base, base + 1):
            local = value - tile * tile_size
            if -margin <= local <= tile_size + margin:
                local = min(max(local, 0.0), tile_size)
                item = (int(tile), float(local))
                if item not in candidates:
                    candidates.append(item)
        return candidates or [(int(base), float(value - base * tile_size))]

    def sample_multi_dds_value(mask_by_coord: Dict[Tuple[int, int], core.DDSA8Image], src_x: float, src_y: float, candidate_margin: float) -> int:
        best = 0
        x_candidates = dds_axis_candidates(src_x, settings.tile_size, candidate_margin)
        y_candidates = dds_axis_candidates(src_y, settings.tile_size, candidate_margin)
        for tile_x, local_src_x in x_candidates:
            for tile_y, local_src_y in y_candidates:
                mask = mask_by_coord.get((tile_x, tile_y))
                if mask is None:
                    continue
                src_px = local_src_x / settings.tile_size * mask.width - 0.5
                src_py = core.local_y_to_texture_pixel_y(local_src_y, mask.height, settings.tile_size)
                v = core.sample_dds_a8_for_rotation(mask.pixels, mask.width, mask.height, src_px, src_py, settings)
                if v > best:
                    best = v
                    if best >= 255:
                        return 255
        return best
    for key, per_coord_paths in grouped_dds.items():
        try:
            masks: Dict[core.TileCoord, core.DDSA8Image] = {}
            templates_by_size: Dict[Tuple[int, int], core.DDSA8Image] = {}
            for coord, path in per_coord_paths.items():
                mask = core.read_dds_a8(path)
                if not any(mask.pixels):
                    continue
                masks[coord] = mask
                templates_by_size.setdefault((mask.width, mask.height), mask)
            if not masks:
                continue
            source_targets: Dict[core.TileCoord, set[core.TileCoord]] = {}
            sources_for_target: Dict[core.TileCoord, set[core.TileCoord]] = {}
            strict_sources_for_target: Dict[core.TileCoord, set[core.TileCoord]] = {}
            for source_coord in masks:
                targets_for_source = set(target_tiles_for_source_bitmap_group([source_coord]))
                source_targets[source_coord] = targets_for_source
                for target in targets_for_source:
                    sources_for_target.setdefault(target, set()).add(source_coord)
                for target in rotated_footprint_tile_coords_global(source_coord, settings):
                    if target in target_set_lookup:
                        strict_sources_for_target.setdefault(target, set()).add(source_coord)
            strict_dds = getattr(settings, 'terrain_paint_dds_strict_mosaic', True)
            target_source_map = strict_sources_for_target if strict_dds else sources_for_target
            group_targets = sorted(target_source_map, key=lambda c: (c.x, c.y))
            if not group_targets:
                continue
            layer_name = key[2].strip('.') or 'DDS'
            sizes_preview = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes_preview) > 1:
                stats.warnings.append(f'Warstwa DDS {layer_name}: wykryto różne rozmiary masek: ' + ', '.join((f'{w}x{h}' for w, h in sizes_preview[:8])) + ('...' if len(sizes_preview) > 8 else '') + '. Program przelicza je razem bez pomijania.')
            emit_progress(progress_callback, f"DDS {layer_name}: {len(masks)} źródłowych masek -> {len(group_targets)} tile'i wynikowych", 0, len(group_targets))
            mask_by_coord = {(coord.x, coord.y): mask for coord, mask in masks.items()}
            inv_angle = math.radians(-core.position_math_angle_deg(settings))
            cos_inv = math.cos(inv_angle)
            sin_inv = math.sin(inv_angle)
            max_source_step = max((settings.tile_size / max(1, mask.width) for mask in masks.values()))
            max_source_step = max(max_source_step, max((settings.tile_size / max(1, mask.height) for mask in masks.values())))
            output_size_by_target: Dict[core.TileCoord, Tuple[int, int]] = {}
            template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
            for target in group_targets:
                contributing = target_source_map.get(target) or strict_sources_for_target.get(target) or set()
                if not contributing:
                    continue
                out_w = max((masks[src].width for src in contributing if src in masks))
                out_h = max((masks[src].height for src in contributing if src in masks))
                output_size_by_target[target] = (out_w, out_h)
                template_by_target[target] = templates_by_size.get((out_w, out_h)) or max((masks[src] for src in contributing if src in masks), key=lambda m: (m.width * m.height, m.width, m.height))
            out_by_target: Dict[core.TileCoord, bytearray] = {target: bytearray(output_size_by_target[target][0] * output_size_by_target[target][1]) for target in group_targets}
            mask_arrays_by_coord = None
            if numpy_dds_engine_available():
                np = NP
                mask_arrays_by_coord = {coord: np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width)) for coord, mask in masks.items()}
                emit_progress(progress_callback, f'DDS {layer_name}: szybki silnik NumPy aktywny', None, None)
            for target_i, target in enumerate(group_targets, start=1):
                progress_tick(progress_callback, f'DDS {layer_name}: {target.filename()}', target_i, len(group_targets), every=1)
                width, height = output_size_by_target[target]
                out = out_by_target[target]
                pixel_step_x = settings.tile_size / width
                pixel_step_y = settings.tile_size / height
                candidate_margin = max(core.EPSILON, min(max_source_step * 0.55, max(pixel_step_x, pixel_step_y) * 0.75))
                if mask_arrays_by_coord is not None:
                    np = NP
                    x_values = target.x * settings.tile_size + (np.arange(width, dtype=np.float64) + 0.5) * pixel_step_x
                    y_values = target.y * settings.tile_size + settings.tile_size - (np.arange(height, dtype=np.float64) + 0.5) * pixel_step_y
                    dx = x_values[None, :] - settings.pivot_x
                    dy = y_values[:, None] - settings.pivot_y
                    src_x_grid = settings.pivot_x + dx * cos_inv - dy * sin_inv
                    src_y_grid = settings.pivot_y + dx * sin_inv + dy * cos_inv
                    out_float = np.zeros((height, width), dtype=np.float32)
                    active_sources = target_source_map.get(target) or strict_sources_for_target.get(target) or set()
                    for source_coord in active_sources:
                        mask = masks.get(source_coord)
                        if mask is None:
                            continue
                        mask_arr = mask_arrays_by_coord[source_coord]
                        local_x = src_x_grid - source_coord.x * settings.tile_size
                        local_y = src_y_grid - source_coord.y * settings.tile_size
                        valid = (local_x >= -candidate_margin) & (local_y >= -candidate_margin) & (local_x <= settings.tile_size + candidate_margin) & (local_y <= settings.tile_size + candidate_margin)
                        if not bool(valid.any()):
                            continue
                        local_xc = np.clip(local_x, 0.0, settings.tile_size)
                        local_yc = np.clip(local_y, 0.0, settings.tile_size)
                        src_px_arr = local_xc / settings.tile_size * mask.width - 0.5
                        if getattr(settings, 'terrain_paint_dds_flip_y', False):
                            src_py_arr = (settings.tile_size - local_yc) / settings.tile_size * mask.height - 0.5
                        else:
                            src_py_arr = local_yc / settings.tile_size * mask.height - 0.5
                        values = _np_sample_mask_for_rotation(mask_arr, src_px_arr, src_py_arr, settings)
                        values = np.where(valid, values, 0.0)
                        out_float = np.maximum(out_float, values)
                    out[:] = np.rint(np.clip(out_float, 0, 255)).astype(np.uint8).ravel().tobytes()
                    continue
                for py in range(height):
                    global_y = target.y * settings.tile_size + (settings.tile_size - (py + 0.5) * pixel_step_y)
                    global_x0 = target.x * settings.tile_size + 0.5 * pixel_step_x
                    dx0 = global_x0 - settings.pivot_x
                    dy0 = global_y - settings.pivot_y
                    src_x = settings.pivot_x + dx0 * cos_inv - dy0 * sin_inv
                    src_y = settings.pivot_y + dx0 * sin_inv + dy0 * cos_inv
                    row_base = py * width
                    for px in range(width):
                        out[row_base + px] = sample_multi_dds_value(mask_by_coord, src_x, src_y, candidate_margin)
                        src_x += pixel_step_x * cos_inv
                        src_y += pixel_step_x * sin_inv
            if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_forward_splat', False):
                emit_progress(progress_callback, f'DDS {layer_name}: awaryjne domykanie cienkich przerw', None, None)
                group_target_lookup = set(group_targets)
                for source_coord, mask in masks.items():
                    step_x = settings.tile_size / mask.width
                    step_y = settings.tile_size / mask.height
                    for py in range(mask.height):
                        local_src_y = core.texture_pixel_y_to_local_y(py, mask.height, settings.tile_size) if getattr(settings, 'terrain_paint_dds_flip_y', False) else (py + 0.5) * step_y
                        global_src_y = source_coord.y * settings.tile_size + local_src_y
                        row_base = py * mask.width
                        for px in range(mask.width):
                            value = mask.pixels[row_base + px]
                            if value <= 0:
                                continue
                            local_src_x = (px + 0.5) * step_x
                            global_src_x = source_coord.x * settings.tile_size + local_src_x
                            new_global_x, new_global_y = rotate_global_point(global_src_x, global_src_y, settings)
                            target_coord, out_local_x, out_local_y = global_to_tile_local(new_global_x, new_global_y, settings)
                            if target_coord not in group_target_lookup:
                                continue
                            arr = out_by_target.get(target_coord)
                            if arr is None:
                                continue
                            out_w, out_h = output_size_by_target[target_coord]
                            px_f = out_local_x / settings.tile_size * out_w - 0.5
                            py_f = (settings.tile_size - out_local_y) / settings.tile_size * out_h - 0.5 if getattr(settings, 'terrain_paint_dds_flip_y', False) else out_local_y / settings.tile_size * out_h - 0.5
                            cx = int(round(px_f))
                            cy = int(round(py_f))
                            for xx, yy in ((cx, cy),):
                                if 0 <= xx < out_w and 0 <= yy < out_h:
                                    idx = yy * out_w + xx
                                    if value > arr[idx]:
                                        arr[idx] = value
            if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_conservative_sampling', True):
                by_size: Dict[Tuple[int, int], Dict[core.TileCoord, bytearray]] = {}
                for target, arr in out_by_target.items():
                    by_size.setdefault(output_size_by_target[target], {})[target] = arr
                for (w, h), subset in by_size.items():
                    core.bleed_dds_edges_between_tiles(subset, w, h)
                    _seal_paint_seams(subset, w, h, radius=2)
            for target in group_targets:
                width, height = output_size_by_target[target]
                pixels = bytes(out_by_target[target])
                if getattr(settings, 'terrain_paint_dds_binary_output', True):
                    pixels = core.binarize_dds_a8_mask(pixels)
                if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                    if numpy_dds_engine_available():
                        pixels = _np_close_tiny_gaps(pixels, width, height)
                    else:
                        pixels = core.close_tiny_dds_mask_gaps(pixels, width, height)
                if not any(pixels):
                    continue
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template_by_target[target], width, height, pixels)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy masek DDS {key}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if not grouped_images:
        stats.bitmap_files_written = 0
        return outputs
    if core.Image is None:
        stats.bitmap_files_skipped += image_input_count
        stats.warnings.append('Znaleziono obrazy tekstur/lightmap, ale Pillow/PIL nie jest dostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 są obsługiwane niezależnie od Pillow.')
        return outputs
    save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
    written_image_outputs = 0
    for key, per_coord_paths in grouped_images.items():
        try:
            images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
            if not images:
                continue
            first_image = next(iter(images.values()))
            width, height = first_image.size
            ext = key[3]
            save_format = save_format_by_ext.get(ext, 'PNG')
            group_targets = target_tiles_for_source_bitmap_group(images.keys())
            if not group_targets:
                continue
            emit_progress(progress_callback, f"Bitmapa {key[2] or key[3]}: {len(images)} źródłowych obrazów -> {len(group_targets)} tile'i wynikowych", 0, len(group_targets))
            for image_i, target in enumerate(group_targets, start=1):
                progress_tick(progress_callback, f'Bitmapa {key[2] or key[3]}: {target.filename()}', image_i, len(group_targets), every=1)
                out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                for py in range(height):
                    local_y = core.texture_pixel_y_to_local_y(py, height, settings.tile_size)
                    global_y = target.y * settings.tile_size + local_y
                    for px in range(width):
                        local_x = (px + 0.5) / width * settings.tile_size
                        global_x = target.x * settings.tile_size + local_x
                        src_x, src_y = inverse_rotate_global_point(global_x, global_y, settings)
                        x_candidates = source_candidates_for_absolute_axis(src_x, settings.tile_size)
                        y_candidates = source_candidates_for_absolute_axis(src_y, settings.tile_size)
                        pixel = (0, 0, 0, 0)
                        found = False
                        for sx, local_src_x in x_candidates:
                            if found:
                                break
                            for sy, local_src_y in y_candidates:
                                source_coord = core.TileCoord(sx, sy)
                                if source_coord not in selected_set:
                                    continue
                                image = images.get(source_coord)
                                if image is None:
                                    continue
                                src_px = local_src_x / settings.tile_size * width - 0.5
                                src_py = core.local_y_to_texture_pixel_y(local_src_y, height, settings.tile_size)
                                pixel = core.sample_image_bilinear(image, src_px, src_py)
                                found = True
                                break
                        out.putpixel((px, py), pixel)
                if save_format in {'BMP', 'JPEG'}:
                    to_save = out.convert('RGB')
                else:
                    to_save = out
                buffer = BytesIO()
                to_save.save(buffer, format=save_format)
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                written_image_outputs += 1
        except Exception as exc:
            stats.bitmap_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy bitmap {key}: {exc}')
    stats.bitmap_files_written = written_image_outputs
    return outputs

def build_multi_rotation_plan(input_folder: Path, selected_coords: Sequence[core.TileCoord], output_folder: Path, settings: core.RotateSettings, template_path: Optional[Path]=None, progress_callback: ProgressCallback=None) -> core.RotationPlan:
    if not selected_coords:
        raise ValueError('Nie wybrano żadnych kafli do obrotu.')
    emit_progress(progress_callback, f"Wykryto/wybrano {len(selected_coords)} tile'i do obrotu.", 0, len(selected_coords))
    source_paths = {coord: input_folder / coord.filename() for coord in selected_coords}
    for coord, path in source_paths.items():
        if not path.exists() or not path.is_file():
            raise ValueError(f'Brakuje pliku źródłowego: {path}')
    first_path = source_paths[sorted(selected_coords, key=lambda c: (c.x, c.y))[0]]
    first_lines, first_encoding = core.read_map_lines(first_path)
    fallback_line_ending = core.dominant_line_ending(first_lines)
    stats = core.RotationStats(input_encoding_label=first_encoding.label, lines_total=0)
    stats.multi_tile_mode = True
    stats.multi_tiles_selected = len(selected_coords)
    stats.multi_source_preview = ', '.join((coord.filename() for coord in sorted(selected_coords, key=lambda c: (c.x, c.y))[:10]))
    if len(selected_coords) > 10:
        stats.multi_source_preview += f', ... oraz {len(selected_coords) - 10} kolejnych'
    stats.multi_pivot_x = settings.pivot_x
    stats.multi_pivot_y = settings.pivot_y
    stats.multi_pivot_label = 'wspólny globalny punkt obrotu'
    stats.warnings.append(f"Tryb wielu kafli: {len(selected_coords)} źródłowych tile'i obracanych jest jednocześnie wokół jednego globalnego punktu.")
    if core.is_non_right_angle(settings.angle_deg) and (not settings.rotate_terrain):
        stats.warnings.append('Kąt nie jest 0/90/180/270, a obrót .map.terrain jest wyłączony. Teren nie zostanie przemapowany.')
    sources: Dict[core.TileCoord, MultiSourceTile] = {}
    selected_sorted = sorted(selected_coords, key=lambda c: (c.x, c.y))
    emit_progress(progress_callback, f'Czytam pliki .map: 0/{len(selected_sorted)}', 0, len(selected_sorted))
    for src_i, coord in enumerate(selected_sorted, start=1):
        progress_tick(progress_callback, f'Czytam .map: {coord.filename()}', src_i, len(selected_sorted), every=max(1, len(selected_sorted) // 100))
        path = source_paths[coord]
        lines, enc = core.read_map_lines(path)
        blocks = core.all_section_blocks(lines)
        stripped = core.strip_movable_blocks_from_template(lines)
        source = MultiSourceTile(coord=coord, path=path, lines=lines, encoding=enc, blocks=blocks, line_ending=core.dominant_line_ending(lines), stripped_lines=stripped, spline_count=sum((1 for block in blocks if block.header in core.SPLINE_HEADERS)))
        sources[coord] = source
        stats.lines_total += len(lines)
        for block in blocks:
            if block.header == '[object]':
                stats.objects_found += 1
            elif block.header in core.SPLINE_HEADERS:
                stats.splines_found += 1
            elif block.header == '[splineAttachement]':
                stats.spline_attachments_found += 1
            elif block.header == '[splineAttachement_repeater]':
                stats.spline_attachment_repeaters_found += 1
            elif block.header == '[attachObj]':
                stats.attach_objects_found += 1
    movable_blocks_by_source: Dict[core.TileCoord, List[core.SectionBlock]] = {}
    spline_index_by_source_block_start: Dict[Tuple[core.TileCoord, int], int] = {}
    for coord, source in sources.items():
        movable: List[core.SectionBlock] = []
        spline_index = 0
        for block in source.blocks:
            if block.header in core.SPLINE_HEADERS:
                spline_index_by_source_block_start[coord, block.start_index] = spline_index
                spline_index += 1
                if settings.rotate_splines:
                    movable.append(block)
            elif block.header == '[object]' and settings.rotate_objects:
                movable.append(block)
        movable_blocks_by_source[coord] = movable
    rotated_blocks: List[core.RotatedBlock] = []
    rotated_splines_by_source_index: Dict[Tuple[core.TileCoord, int], core.RotatedBlock] = {}
    rotated_objects_by_source_id: Dict[Tuple[core.TileCoord, int], core.RotatedBlock] = {}
    object_blocks_by_source_id: Dict[Tuple[core.TileCoord, int], core.SectionBlock] = {}
    attach_obj_blocks_by_source_id: Dict[Tuple[core.TileCoord, int], core.SectionBlock] = {}
    for coord, source in sources.items():
        for block in source.blocks:
            if block.header == '[object]':
                obj_id = core.parse_block_int_at_offset(source.lines, block, 3)
                if obj_id is not None:
                    object_blocks_by_source_id[coord, obj_id] = block
            elif block.header == '[attachObj]':
                obj_id, _parent = core.parse_attach_object_ids(source.lines, block)
                if obj_id is not None:
                    attach_obj_blocks_by_source_id[coord, obj_id] = block
    total_movable_blocks = sum((len(blocks) for blocks in movable_blocks_by_source.values()))
    rotated_counter = 0
    emit_progress(progress_callback, f'Obracam bloki [object]/[spline]: 0/{total_movable_blocks}', 0, total_movable_blocks)
    for coord in sorted(sources, key=lambda c: (c.x, c.y)):
        source = sources[coord]
        for block in movable_blocks_by_source[coord]:
            rotated_counter += 1
            progress_tick(progress_callback, f'Obracam bloki: {coord.filename()}', rotated_counter, total_movable_blocks, every=max(1, total_movable_blocks // 100))
            original_spline_index = None
            if block.header in core.SPLINE_HEADERS:
                original_spline_index = spline_index_by_source_block_start.get((coord, block.start_index))
            rotated = rotate_block_global(source, block, settings, stats, original_spline_index)
            if rotated is None:
                continue
            if block.header in core.SPLINE_HEADERS and original_spline_index is not None:
                rotated_splines_by_source_index[coord, original_spline_index] = rotated
            elif block.header == '[object]':
                obj_id = core.parse_block_int_at_offset(source.lines, block, 3)
                if obj_id is not None:
                    rotated_objects_by_source_id[coord, obj_id] = rotated
            rotated_blocks.append(rotated)
    by_target: Dict[core.TileCoord, List[core.RotatedBlock]] = {}
    for block in rotated_blocks:
        by_target.setdefault(block.target_coord, []).append(block)
    desired_coords = set(by_target.keys())
    if settings.create_footprint_tiles:
        emit_progress(progress_callback, f"Liczenie obrysu obróconych tile'i: 0/{len(selected_coords)}", 0, len(selected_coords))
        for fp_i, coord in enumerate(selected_coords, start=1):
            progress_tick(progress_callback, f"Obrys tile'a: {coord.filename()}", fp_i, len(selected_coords), every=max(1, len(selected_coords) // 100))
            desired_coords.update(rotated_footprint_tile_coords_global(coord, settings))
    if not desired_coords:
        desired_coords.update(selected_coords)
    output_base_lines: Dict[core.TileCoord, List[str]] = {}
    output_encodings: Dict[core.TileCoord, core.EncodingInfo] = {}
    output_sources: Dict[core.TileCoord, str] = {}
    for coord in sorted(desired_coords, key=lambda c: (c.x, c.y)):
        base_lines, enc, source_desc = choose_multi_base_for_target(coord, sources, first_path, output_folder, template_path, first_encoding, settings, stats, fallback_line_ending)
        output_base_lines[coord] = base_lines
        output_encodings[coord] = enc
        output_sources[coord] = source_desc
    new_spline_index_by_source_index = assign_multi_spline_indices(sources, rotated_splines_by_source_index, output_base_lines)
    attachment_blocks: List[core.RotatedBlock] = []
    if stats.spline_attachments_found and settings.move_spline_attachments and settings.rotate_splines:
        for coord in sorted(sources, key=lambda c: (c.x, c.y)):
            source = sources[coord]
            for block in source.blocks:
                if block.header != '[splineAttachement]':
                    continue
                old_parent = core.parse_spline_attachment_parent_index(source.lines, block)
                if old_parent is None:
                    stats.spline_attachments_unresolved += 1
                    stats.warnings.append(f'{coord.filename()}, [splineAttachement] linia {block.line_number}: brak poprawnego indeksu splina rodzica.')
                    continue
                rotated_parent = rotated_splines_by_source_index.get((coord, old_parent))
                new_index = new_spline_index_by_source_index.get((coord, old_parent))
                if rotated_parent is None or new_index is None:
                    stats.spline_attachments_unresolved += 1
                    stats.warnings.append(f'{coord.filename()}, [splineAttachement] linia {block.line_number}: nie znaleziono obróconego splina rodzica #{old_parent}.')
                    continue
                target = rotated_parent.target_coord
                tile_offset = (target.x - coord.x, target.y - coord.y)
                moved = core.make_moved_spline_attachment_block(source.lines, block, target, tile_offset, old_parent, new_index, coord, stats)
                attachment_blocks.append(moved)
                by_target.setdefault(target, []).append(moved)
                desired_coords.add(target)
    elif stats.spline_attachments_found:
        stats.warnings.append('W plikach są [splineAttachement], ale obsługa attachmentów lub obrót splinów jest wyłączony.')
    repeater_blocks: List[core.RotatedBlock] = []
    if stats.spline_attachment_repeaters_found and settings.move_spline_attachment_repeaters and settings.rotate_splines:
        for coord in sorted(sources, key=lambda c: (c.x, c.y)):
            source = sources[coord]
            for block in source.blocks:
                if block.header != '[splineAttachement_repeater]':
                    continue
                refs = core.parse_spline_repeater_reference_indices(source.lines, block, source.spline_count)
                if not refs:
                    stats.spline_attachment_repeaters_unresolved += 1
                    stats.warnings.append(f'{coord.filename()}, [splineAttachement_repeater] linia {block.line_number}: brak rozpoznanego indeksu splina rodzica.')
                    continue
                target_pairs: List[Tuple[core.TileCoord, Tuple[int, int]]] = []
                new_refs: List[Tuple[int, int]] = []
                failed: List[str] = []
                for offset, old_index in refs:
                    rotated_parent = rotated_splines_by_source_index.get((coord, old_index))
                    new_index = new_spline_index_by_source_index.get((coord, old_index))
                    if rotated_parent is None or new_index is None:
                        failed.append(f'offset+{offset}=#{old_index}')
                        continue
                    target_pairs.append((rotated_parent.target_coord, (rotated_parent.target_coord.x - coord.x, rotated_parent.target_coord.y - coord.y)))
                    new_refs.append((offset, new_index))
                if failed:
                    stats.spline_attachment_repeaters_unresolved += 1
                    stats.warnings.append(f"{coord.filename()}, [splineAttachement_repeater] linia {block.line_number}: nie przeliczono {', '.join(failed)}.")
                    continue
                target_coords_for_refs = {item[0] for item in target_pairs}
                if len(target_coords_for_refs) > 1:
                    stats.spline_attachment_repeaters_split += 1
                    stats.spline_attachment_repeaters_unresolved += 1
                    stats.warnings.append(f"{coord.filename()}, [splineAttachement_repeater] linia {block.line_number}: referencje po obrocie trafiły do różnych tile'i; blok do ręcznej kontroli.")
                    continue
                target, tile_offset = target_pairs[0]
                moved = core.make_moved_spline_repeater_block(source.lines, block, target, tile_offset, refs, new_refs, stats)
                repeater_blocks.append(moved)
                by_target.setdefault(target, []).append(moved)
                desired_coords.add(target)
    elif stats.spline_attachment_repeaters_found:
        stats.warnings.append('W plikach są [splineAttachement_repeater], ale ich obsługa lub obrót splinów jest wyłączony.')
    attached_object_blocks: List[core.RotatedBlock] = []
    object_target_cache: Dict[Tuple[core.TileCoord, int], Optional[Tuple[core.TileCoord, Tuple[int, int]]]] = {}

    def resolve_object_target(source_coord: core.TileCoord, object_id: int, depth: int=0) -> Optional[Tuple[core.TileCoord, Tuple[int, int]]]:
        key = (source_coord, object_id)
        if key in object_target_cache:
            return object_target_cache[key]
        if depth > 20:
            object_target_cache[key] = None
            return None
        rotated_object = rotated_objects_by_source_id.get(key)
        if rotated_object is not None:
            result = (rotated_object.target_coord, (rotated_object.target_coord.x - source_coord.x, rotated_object.target_coord.y - source_coord.y))
            object_target_cache[key] = result
            return result
        attach_block = attach_obj_blocks_by_source_id.get(key)
        if attach_block is not None:
            obj_id, parent_id = core.parse_attach_object_ids(sources[source_coord].lines, attach_block)
            if parent_id is None:
                object_target_cache[key] = None
                return None
            result = resolve_object_target(source_coord, parent_id, depth + 1)
            object_target_cache[key] = result
            return result
        if key in object_blocks_by_source_id:
            result = (source_coord, (0, 0))
            object_target_cache[key] = result
            return result
        object_target_cache[key] = None
        return None
    if stats.attach_objects_found and settings.move_attached_objects and settings.rotate_objects:
        for coord in sorted(sources, key=lambda c: (c.x, c.y)):
            source = sources[coord]
            for block in source.blocks:
                if block.header != '[attachObj]':
                    continue
                obj_id, parent_id = core.parse_attach_object_ids(source.lines, block)
                if obj_id is None or parent_id is None:
                    stats.attach_objects_unresolved += 1
                    stats.warnings.append(f'{coord.filename()}, [attachObj] linia {block.line_number}: brak ID obiektu lub rodzica.')
                    continue
                parent_target = resolve_object_target(coord, parent_id)
                if parent_target is None:
                    stats.attach_objects_unresolved += 1
                    stats.warnings.append(f'{coord.filename()}, [attachObj] linia {block.line_number}: nie znaleziono rodzica ID {parent_id}.')
                    continue
                target, tile_offset = parent_target
                moved = core.make_moved_attach_object_block(source.lines, block, target, tile_offset, obj_id, parent_id, stats)
                attached_object_blocks.append(moved)
                object_target_cache[coord, obj_id] = parent_target
                by_target.setdefault(target, []).append(moved)
                desired_coords.add(target)
    elif stats.attach_objects_found:
        stats.warnings.append('W plikach są [attachObj], ale ich obsługa lub obrót [object] jest wyłączony.')
    for coord in sorted(desired_coords, key=lambda c: (c.x, c.y)):
        if coord not in output_base_lines:
            base_lines, enc, source_desc = choose_multi_base_for_target(coord, sources, first_path, output_folder, template_path, first_encoding, settings, stats, fallback_line_ending)
            output_base_lines[coord] = base_lines
            output_encodings[coord] = enc
            output_sources[coord] = source_desc
    output_files: Dict[core.TileCoord, List[str]] = {}
    encodings: Dict[core.TileCoord, core.EncodingInfo] = {}
    for coord in sorted(desired_coords, key=lambda c: (c.x, c.y)):
        blocks = by_target.get(coord, [])
        base_lines = output_base_lines[coord]
        output_files[coord] = core.append_blocks_to_lines(base_lines, blocks, core.dominant_line_ending(base_lines) or fallback_line_ending)
        encodings[coord] = output_encodings[coord]
        stats.tile_sources[coord] = output_sources.get(coord, 'baza wygenerowana')
        stats.tile_block_counts.setdefault(coord, 0)
    terrain_outputs: Dict[core.TileCoord, bytes] = {}
    terrain_rdy_outputs: Dict[core.TileCoord, bytes] = {}
    if settings.rotate_terrain:
        terrain_outputs, first_terrain_path = build_multi_rotated_terrain_outputs(input_folder, selected_coords, desired_coords, settings, stats, progress_callback=progress_callback)
        extra_terrain_coords = set(terrain_outputs) - set(output_files)
        for coord in sorted(extra_terrain_coords, key=lambda c: (c.x, c.y)):
            base_lines, enc, source_desc = choose_multi_base_for_target(coord, sources, first_path, output_folder, template_path, first_encoding, settings, stats, fallback_line_ending)
            output_files[coord] = core.append_blocks_to_lines(base_lines, [], core.dominant_line_ending(base_lines) or fallback_line_ending)
            encodings[coord] = enc
            stats.tile_sources[coord] = source_desc + '; utworzony jako pusty tile dla przemapowanego terenu multi'
            stats.tile_block_counts.setdefault(coord, 0)
            desired_coords.add(coord)
        terrain_rdy_outputs = core.build_rotated_terrain_rdy_outputs(terrain_outputs, first_terrain_path, settings, stats)
    else:
        stats.warnings.append('Obrót plików .map.terrain jest wyłączony — teren nie zostanie przemapowany.')
    bitmap_outputs: Dict[Path, bytes] = {}
    if settings.rotate_companion_bitmaps:
        bitmap_outputs = build_multi_rotated_bitmap_outputs(input_folder, source_paths, selected_coords, desired_coords, output_folder, settings, stats, progress_callback=progress_callback)
    plan = core.RotationPlan(base_coord=selected_coords[0], input_path=input_folder, output_folder=output_folder, output_files=output_files, encodings=encodings, stats=stats, terrain_outputs=terrain_outputs, terrain_rdy_outputs=terrain_rdy_outputs, bitmap_outputs=bitmap_outputs)
    plan.is_multi_tile_plan = True
    plan.multi_source_coords = list(selected_coords)
    return plan

def _is_path_inside(child: Path, parent: Path) -> bool:
    try:
        child_resolved = child.resolve(strict=False)
        parent_resolved = parent.resolve(strict=False)
        return child_resolved == parent_resolved or parent_resolved in child_resolved.parents
    except Exception:
        try:
            return os.path.commonpath([str(child), str(parent)]) == str(parent)
        except Exception:
            return False

def _is_root_tile_runtime_file(path: Path, source_root: Path) -> bool:
    try:
        rel = path.relative_to(source_root)
    except ValueError:
        return False
    if len(rel.parts) != 1:
        return False
    name = path.name.lower()
    if re.match('^tile_-?\\d+_-?\\d+\\.map(?:$|\\..*)', name):
        return True
    if re.match('^tile_-?\\d+_-?\\d+\\.map\\.prt$', name):
        return True
    return False

def _clear_output_folder_for_full_copy(folder: Path) -> None:
    if not folder.exists():
        return
    for child in folder.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()

def _delete_if_exists(path: Path) -> int:
    try:
        if path.exists() and path.is_file():
            path.unlink()
            return 1
    except Exception:
        pass
    return 0

def _coord_from_tile_named_path(path: Path) -> Optional[core.TileCoord]:
    name = path.name
    m = core.TILE_RE.match(name)
    if m:
        return core.TileCoord(int(m.group(1)), int(m.group(2)))
    m = core.TERRAIN_RE.match(name)
    if m:
        return core.TileCoord(int(m.group(1)), int(m.group(2)))
    m = core.TERRAIN_PAINT_DDS_RE.match(name)
    if m:
        return core.TileCoord(int(m.group(1)), int(m.group(2)))
    m = re.match('^tile_(-?\\d+)_(-?\\d+)\\.map\\.prt$', name, re.IGNORECASE)
    if m:
        return core.TileCoord(int(m.group(1)), int(m.group(2)))
    return None

def _delete_tile_paint_dds_files(root: Path, coord: core.TileCoord) -> int:
    deleted = 0
    patterns = [f'{coord.filename()}.*.dds']
    for pattern in patterns:
        if root.exists():
            for candidate in root.glob(pattern):
                deleted += _delete_if_exists(candidate)
        texture_map = root / 'texture' / 'map'
        if texture_map.exists():
            for candidate in texture_map.glob(pattern):
                deleted += _delete_if_exists(candidate)
    return deleted

def _is_terrain_paint_dds_path(path: Path) -> bool:
    return core.TERRAIN_PAINT_DDS_RE.match(path.name) is not None

def _purge_terrain_paint_dds_recursive(root: Path, keep: Optional[set[str]]=None) -> int:
    if keep is None:
        keep = set()
    if not root.exists():
        return 0
    deleted = 0
    for candidate in list(root.rglob('*.dds')):
        if not candidate.is_file():
            continue
        if not _is_terrain_paint_dds_path(candidate):
            continue
        key = str(candidate.resolve(strict=False)).lower()
        if key in keep:
            continue
        deleted += _delete_if_exists(candidate)
    return deleted

def _delete_tile_family(root: Path, coord: core.TileCoord) -> int:
    base = root / coord.filename()
    deleted = 0
    deleted += _delete_if_exists(base)
    deleted += _delete_if_exists(Path(str(base) + '.prt'))
    terrain = Path(str(base) + '.terrain')
    deleted += _delete_if_exists(terrain)
    deleted += _delete_if_exists(Path(str(base) + '.terrain_0.rdy'))
    if root.exists():
        for candidate in root.glob(terrain.name + '_*.rdy'):
            deleted += _delete_if_exists(candidate)
    deleted += _delete_tile_paint_dds_files(root, coord)
    return deleted

def _clear_changed_tile_cache(root: Path, coord: core.TileCoord, plan: core.RotationPlan) -> int:
    base = root / coord.filename()
    deleted = 0
    deleted += _delete_if_exists(Path(str(base) + '.prt'))
    terrain = Path(str(base) + '.terrain')
    deleted += _delete_if_exists(Path(str(base) + '.terrain_0.rdy'))
    if root.exists():
        for candidate in root.glob(terrain.name + '_*.rdy'):
            deleted += _delete_if_exists(candidate)
    deleted += _delete_tile_paint_dds_files(root, coord)
    return deleted

def copy_map_support_files_for_multi_plan(plan: core.RotationPlan, overwrite_existing: bool, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> tuple[int, int, list[Path]]:
    if not getattr(plan, 'is_multi_tile_plan', False):
        return (0, 0, [])
    source_root = Path(plan.input_path).resolve(strict=False)
    output_root = Path(plan.output_folder).resolve(strict=False)
    if not source_root.exists() or not source_root.is_dir():
        return (0, 0, [])
    if source_root == output_root:
        raise ValueError('Nowy folder wyniku nie może być tym samym folderem co folder źródłowy mapy.')
    if plan.output_folder.exists() and any(plan.output_folder.iterdir()):
        if not overwrite_existing:
            raise ValueError("Nowy folder wyniku nie jest pusty.\n\nW trybie wielu kafli program tworzy pełną kopię mapy, a potem nadpisuje obrócone tile'e.\nWybierz świeży pusty folder wynikowy albo zaznacz zgodę na nadpisywanie istniejących plików.")
        _clear_output_folder_for_full_copy(plan.output_folder)
    plan.output_folder.mkdir(parents=True, exist_ok=True)
    copied = 0
    skipped_existing = 0
    backups: list[Path] = []
    skipped_output_inside_source = False
    total_files_to_copy = 0
    for root, dirs, files in os.walk(source_root):
        root_path = Path(root)
        dirs[:] = [dirname for dirname in dirs if not _is_path_inside(root_path / dirname, output_root)]
        for filename in files:
            if not _is_path_inside(root_path / filename, output_root):
                total_files_to_copy += 1
    emit_progress(progress_callback, f'Kopiuję pełny folder mapy: 0/{total_files_to_copy} plików', 0, total_files_to_copy)
    for root, dirs, files in os.walk(source_root):
        root_path = Path(root)
        kept_dirs = []
        for dirname in dirs:
            src_dir = root_path / dirname
            if _is_path_inside(src_dir, output_root):
                skipped_output_inside_source = True
                continue
            kept_dirs.append(dirname)
        dirs[:] = kept_dirs
        try:
            rel = root_path.relative_to(source_root)
        except ValueError:
            continue
        dst_root = plan.output_folder / rel
        dst_root.mkdir(parents=True, exist_ok=True)
        for filename in files:
            src = root_path / filename
            if _is_path_inside(src, output_root):
                skipped_output_inside_source = True
                continue
            dst = dst_root / filename
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
            progress_tick(progress_callback, 'Kopiuję pełny folder mapy', copied, total_files_to_copy, every=max(1, total_files_to_copy // 200))
    selected_coords = set(getattr(plan, 'multi_source_coords', []))
    output_coords = set(plan.output_files) | set(plan.terrain_outputs) | set(plan.terrain_rdy_outputs)
    try:
        all_source_coords = {core.parse_tile_coord_from_name(p) for p in list_tile_map_files(source_root)}
    except Exception:
        all_source_coords = set()
    full_map_selection = bool(all_source_coords) and selected_coords == all_source_coords
    if full_map_selection:
        deleted_global_paint = _purge_terrain_paint_dds_recursive(plan.output_folder)
        if deleted_global_paint:
            stats.warnings.append(f'Tryb pełnej mapy: rekurencyjnie usunięto {deleted_global_paint} starych masek DDS paint z kopii przed zapisaniem nowych masek.')
    for bitmap_path in getattr(plan, 'bitmap_outputs', {}):
        coord = _coord_from_tile_named_path(Path(bitmap_path))
        if coord is not None:
            output_coords.add(coord)
    available_coords = set(getattr(plan, 'multi_available_coords', []))
    rotates_all = bool(getattr(plan, 'multi_rotates_all_available_tiles', False))
    deleted_old = 0
    if rotates_all and available_coords:
        for coord in available_coords:
            deleted_old += _delete_tile_paint_dds_files(plan.output_folder, coord)
    for coord in selected_coords:
        if coord not in output_coords:
            deleted_old += _delete_tile_family(plan.output_folder, coord)
    deleted_cache = 0
    for coord in output_coords:
        deleted_cache += _clear_changed_tile_cache(plan.output_folder, coord, plan)
    stats.map_support_files_copied = copied
    stats.map_support_files_skipped_existing = skipped_existing
    stats.multi_old_source_tile_files_deleted = deleted_old
    stats.multi_stale_cache_files_deleted = deleted_cache
    stats.warnings.append(f"Tryb wielu kafli: skopiowano pełny folder mapy do wyniku ({copied} plików), a potem nadpisano obrócone tile'e. To naprawia przypadek, w którym edytor OMSI pokazywał samo niebo, bo folder wynikowy zawierał tylko kilka wygenerowanych kafli.")
    if skipped_output_inside_source:
        stats.warnings.append('Pominięto folder wynikowy znajdujący się wewnątrz folderu źródłowego, żeby uniknąć zapętlenia kopii.')
    if not (source_root / 'global.cfg').exists():
        stats.warnings.append('W folderze źródłowym nie znaleziono global.cfg. Wybierz pełny folder mapy OMSI, nie sam folder z kilkoma kaflami testowymi.')
    return (copied, skipped_existing, backups)

def _asset_paths_for_prt(lines: Sequence[str]) -> List[str]:
    result: List[str] = []
    seen = set()
    offsets = {'[object]': 2, '[attachObj]': 2, '[spline]': 2, '[spline_h]': 2, '[splineAttachement]': 2, '[splineAttachement_repeater]': 4}
    for i, line in enumerate(lines):
        header = line.strip()
        offset = offsets.get(header)
        if offset is None:
            continue
        idx = i + offset
        if idx >= len(lines):
            continue
        asset = lines[idx].strip()
        lower = asset.lower()
        if not (lower.startswith('sceneryobjects\\') or lower.startswith('splines\\')):
            continue
        if lower not in seen:
            seen.add(lower)
            result.append(asset)
    return sorted(result, key=lambda value: value.lower())

def write_prt_files_for_output_maps(plan: core.RotationPlan) -> int:
    written = 0
    for coord, lines in plan.output_files.items():
        prt_path = core.output_path_for_coord(plan.output_folder, coord).with_suffix('.map.prt')
        assets = _asset_paths_for_prt(lines)
        prt_path.parent.mkdir(parents=True, exist_ok=True)
        with prt_path.open('w', encoding='cp1250', errors='replace', newline='') as handle:
            for asset in assets:
                handle.write(asset + '\r\n')
                handle.write('0\r\n')
                handle.write('0\r\n')
                handle.write('-1\r\n')
        written += 1
    plan.prt_files_written = written
    plan.stats.warnings.append(f'Odświeżono pliki .map.prt dla wynikowych kafli: {written}.')
    return written

def prepare_plan_for_editor_loading(plan: core.RotationPlan, settings: core.RotateSettings, source_folder: Path, create_prt: bool=True) -> None:
    plan.create_prt_files = bool(create_prt)
    plan.prt_files_written = len(plan.output_files) if create_prt else 0

def _parse_global_int_line(line: str) -> Optional[int]:
    try:
        value = line.strip().replace(',', '.')
        if not value:
            return None
        number = float(value)
        if not number.is_integer():
            return None
        return int(number)
    except Exception:
        return None

def _minimal_global_cfg_lines(coords: Sequence[core.TileCoord]) -> List[str]:
    ending = '\r\n'
    lines = ['[map]' + ending, '0' + ending, '0' + ending, 'tile_0_0.map' + ending, ending]
    lines = ['[version]' + ending, '1' + ending, ending]
    for coord in coords:
        lines.extend(['[map]' + ending, f'{coord.x}{ending}', f'{coord.y}{ending}', f'{coord.filename()}{ending}', ending])
    return lines

def update_global_cfg_for_multi_plan(plan: core.RotationPlan) -> None:
    if not getattr(plan, 'is_multi_tile_plan', False):
        return
    output_coords = set(plan.output_files) | set(plan.terrain_outputs)
    if not output_coords:
        return
    source_coords = set(getattr(plan, 'multi_source_coords', []))
    stale_source_coords = source_coords - output_coords
    global_path = Path(plan.output_folder) / 'global.cfg'
    if not global_path.exists():
        info = core.EncodingInfo('utf-16-le', b'\xff\xfe', 'UTF-16 LE z BOM')
        core.write_map_lines(global_path, _minimal_global_cfg_lines(sorted(output_coords, key=lambda c: (c.x, c.y))), info)
        plan.stats.global_cfg_created_minimal = True
        plan.stats.global_cfg_entries_added = len(output_coords)
        plan.stats.global_cfg_entries_removed = 0
        plan.stats.global_cfg_entries_updated = 0
        return
    lines, info = core.read_map_lines(global_path)
    ending = core.dominant_line_ending(lines) if lines else '\r\n'
    new_lines: List[str] = []
    seen = set()
    removed = 0
    updated = 0
    i = 0
    while i < len(lines):
        if lines[i].strip().lower() == '[map]' and i + 3 < len(lines):
            x_val = _parse_global_int_line(lines[i + 1])
            y_val = _parse_global_int_line(lines[i + 2])
            file_text = lines[i + 3].strip()
            if x_val is not None and y_val is not None and file_text.lower().endswith('.map'):
                coord = core.TileCoord(x_val, y_val)
                if coord in stale_source_coords:
                    removed += 1
                    i += 4
                    if i < len(lines) and (not lines[i].strip()):
                        i += 1
                    continue
                block = list(lines[i:i + 4])
                if coord in output_coords:
                    seen.add(coord)
                    _old, old_ending = core.split_line_ending(block[3])
                    correct = coord.filename()
                    if block[3].strip() != correct:
                        block[3] = correct + (old_ending or ending)
                        updated += 1
                new_lines.extend(block)
                i += 4
                continue
        new_lines.append(lines[i])
        i += 1
    missing = sorted(output_coords - seen, key=lambda c: (c.x, c.y))
    if missing and new_lines and new_lines[-1].strip():
        new_lines.append(ending)
    for coord in missing:
        new_lines.extend(['[map]' + ending, f'{coord.x}{ending}', f'{coord.y}{ending}', f'{coord.filename()}{ending}', ending])
    core.write_map_lines(global_path, new_lines, info)
    plan.stats.global_cfg_created_minimal = False
    plan.stats.global_cfg_entries_added = len(missing)
    plan.stats.global_cfg_entries_removed = removed
    plan.stats.global_cfg_entries_updated = updated

def build_multi_report(plan: core.RotationPlan, settings: core.RotateSettings, saved: bool=False, backups: Optional[Sequence[Path]]=None) -> str:
    stats = plan.stats
    selected_coords: List[core.TileCoord] = getattr(plan, 'multi_source_coords', [])
    title = 'ZAPISANO' if saved else 'ANALIZA / PLAN BEZ ZAPISU'
    report: List[str] = [f'=== {title} — TRYB WIELU KAFLI ===']
    report.append(f'Folder źródłowy: {plan.input_path}')
    report.append(f'Nowy folder wyniku: {plan.output_folder}')
    if getattr(plan, 'copy_map_resources', False):
        report.append('Eksport jako kompletny folder mapy OMSI: tak — pełna kopia mapy + nadpisanie obróconych tile')
    if getattr(plan, 'prt_files_written', 0):
        report.append(f"Pliki .map.prt do zapisu: {getattr(plan, 'prt_files_written', 0)}")
    copied_support = getattr(stats, 'map_support_files_copied', None)
    skipped_support = getattr(stats, 'map_support_files_skipped_existing', None)
    if copied_support is not None:
        report.append(f'Pliki wspierające mapę skopiowane: {copied_support}')
        if skipped_support:
            report.append(f'Pliki wspierające mapę pominięte jako istniejące: {skipped_support}')
    if getattr(stats, 'global_cfg_entries_added', None) is not None:
        report.append(f"global.cfg: dodane [map]={getattr(stats, 'global_cfg_entries_added', 0)}, usunięte={getattr(stats, 'global_cfg_entries_removed', 0)}, poprawione={getattr(stats, 'global_cfg_entries_updated', 0)}, minimalny={('tak' if getattr(stats, 'global_cfg_created_minimal', False) else 'nie')}")
    if getattr(stats, 'prt_cache_deleted', 0):
        report.append(f"Usunięte stare .map.prt: {getattr(stats, 'prt_cache_deleted', 0)}")
    report.append(f'Wybrane kafle źródłowe: {len(selected_coords)}')
    if selected_coords:
        preview = ', '.join((coord.filename() for coord in sorted(selected_coords, key=lambda c: (c.x, c.y))[:12]))
        if len(selected_coords) > 12:
            preview += f', ... oraz {len(selected_coords) - 12} kolejnych'
        report.append(f'Lista źródeł: {preview}')
    report.append('')
    report.append(f'Kąt obrotu: {settings.angle_deg:g}°')
    report.append(f'Rozmiar kafla: {settings.tile_size:g} m')
    report.append(f'Globalny punkt obrotu: x={settings.pivot_x:g}, y={settings.pivot_y:g}')
    report.append(f'Tryb kąta: {core.angle_mode_label(settings)}')
    report.append(f'Precyzja zapisu: {settings.precision} miejsc po przecinku')
    report.append('')
    report.append(f'Znalezione [object]: {stats.objects_found}')
    report.append(f'Zmienione [object]: {stats.objects_changed}')
    report.append(f'Znalezione [spline]/[spline_h]: {stats.splines_found}')
    report.append(f'Zmienione [spline]/[spline_h]: {stats.splines_changed}')
    report.append(f'Znalezione [splineAttachement]: {stats.spline_attachments_found}')
    report.append(f'Zaktualizowane [splineAttachement]: {stats.spline_attachments_updated}')
    report.append(f'Znalezione [splineAttachement_repeater]: {stats.spline_attachment_repeaters_found}')
    report.append(f'Zaktualizowane [splineAttachement_repeater]: {stats.spline_attachment_repeaters_updated}')
    report.append(f'Znalezione [attachObj]: {stats.attach_objects_found}')
    report.append(f'Zaktualizowane [attachObj]: {stats.attach_objects_updated}')
    report.append(f"Przeniesione do innych tile'i: {stats.moved_to_other_tiles}")
    report.append('')
    report.append(f'Pliki .map do utworzenia/zapisania: {len(plan.output_files)}')
    for coord in sorted(plan.output_files, key=lambda c: (c.x, c.y)):
        path = core.output_path_for_coord(plan.output_folder, coord)
        count = stats.tile_block_counts.get(coord, 0)
        source = stats.tile_sources.get(coord, '')
        marker = 'źródłowy' if coord in selected_coords else 'wynikowy / dodatkowy'
        report.append(f'- {coord.filename()} [{marker}]: {count} ruchomych bloków -> {path}')
        if source:
            report.append(f'  baza pliku: {source}')
    report.append('')
    report.append(f"Obrót .terrain: {('tak' if settings.rotate_terrain else 'nie')}")
    if settings.rotate_terrain:
        report.append(f'Źródłowe .terrain wczytane: {stats.terrain_sources_loaded}')
        if stats.terrain_source_tiles_preview:
            report.append(f'Źródła terenu: {stats.terrain_source_tiles_preview}')
        if stats.terrain_source_min is not None and stats.terrain_source_max is not None:
            report.append(f'Zakres wysokości źródła: {stats.terrain_source_min:.6f} .. {stats.terrain_source_max:.6f}')
            report.append(f'Niezerowe punkty wysokości źródła: {stats.terrain_source_nonzero}')
        report.append(f'Pliki .terrain do zapisu: {stats.terrain_files_written}')
        report.append(f'Wynikowe .terrain niepłaskie: {stats.terrain_output_nonflat_files}')
        report.append(f'Niezerowe punkty wysokości w wynikach: {stats.terrain_output_total_nonzero}')
        report.append(f'Pliki .terrain_0.rdy do zapisu: {stats.terrain_rdy_files_written}')
    report.append('')
    report.append(f'Bitmapy tekstur/lightmap znalezione: {stats.bitmap_inputs_found}')
    report.append(f'Bitmapy tekstur/lightmap zapisane: {stats.bitmap_files_written}')
    if stats.bitmap_files_skipped:
        report.append(f'Bitmapy pominięte: {stats.bitmap_files_skipped}')
    report.append(f'Maski malowania terenu DDS znalezione: {stats.terrain_paint_dds_inputs_found}')
    report.append(f'Maski malowania terenu DDS zapisane: {stats.terrain_paint_dds_files_written}')
    if stats.terrain_paint_dds_layers_preview:
        report.append(f'Warstwy DDS: {stats.terrain_paint_dds_layers_preview}')
    if stats.terrain_paint_dds_files_skipped:
        report.append(f'Maski DDS pominięte: {stats.terrain_paint_dds_files_skipped}')
    if backups:
        report.append('')
        report.append('Kopie bezpieczeństwa:')
        for backup in backups:
            report.append(f'- {backup}')
    if stats.warnings:
        report.append('')
        report.append(f'OSTRZEŻENIA: {len(stats.warnings)}')
        for warning in stats.warnings:
            report.append(f'- {warning}')
    if stats.parse_errors:
        report.append('')
        report.append(f'BŁĘDY / POMINIĘTE BLOKI: {len(stats.parse_errors)}')
        for error in stats.parse_errors[:40]:
            report.append(f'- {error}')
        if len(stats.parse_errors) > 40:
            report.append(f'... oraz {len(stats.parse_errors) - 40} kolejnych.')
    report.append('')
    report.append('Zasada trybu wielu kafli:')
    report.append("lokalne x/y każdego źródłowego tile'a są najpierw zamieniane na globalne współrzędne mapy,")
    report.append('potem cały wybrany zestaw jest obracany wokół jednego globalnego środka, a dopiero na końcu program wylicza nowe tile_X_Y i lokalne x/y.')
    report.append('Dzięki temu sąsiednie kafle składają się razem, zamiast obracać się osobno wokół własnych środków.')
    return '\n'.join(report)

class RotatorKafliV5App(core.SmartTileRotatorApp):

    def __init__(self) -> None:
        tk.Tk.__init__(self)
        self.title(core.APP_NAME)
        core.apply_window_icon(self)
        self.geometry('1220x780')
        self.minsize(1020, 660)
        self.input_var = tk.StringVar()
        self.input_folder_var = tk.StringVar()
        self.tile_selection_var = tk.StringVar(value='')
        self.multi_mode_var = tk.BooleanVar(value=False)
        self.output_folder_var = tk.StringVar()
        self.template_var = tk.StringVar()
        self.angle_var = tk.StringVar(value=f'{core.DEFAULT_ANGLE:g}')
        self.tile_size_var = tk.StringVar(value=f'{core.DEFAULT_TILE_SIZE:g}')
        self.pivot_x_var = tk.StringVar(value=f'{core.DEFAULT_TILE_SIZE / 2:g}')
        self.pivot_y_var = tk.StringVar(value=f'{core.DEFAULT_TILE_SIZE / 2:g}')
        self.precision_var = tk.StringVar(value=str(core.DEFAULT_PRECISION))
        self.use_center_var = tk.BooleanVar(value=True)
        self.rotate_objects_var = tk.BooleanVar(value=True)
        self.rotate_splines_var = tk.BooleanVar(value=True)
        self.move_spline_attachments_var = tk.BooleanVar(value=True)
        self.move_spline_attachment_repeaters_var = tk.BooleanVar(value=True)
        self.move_attached_objects_var = tk.BooleanVar(value=True)
        self.omsi_clockwise_var = tk.BooleanVar(value=True)
        self.use_neighbor_templates_var = tk.BooleanVar(value=False)
        self.use_blank_template_var = tk.BooleanVar(value=True)
        self.use_minimal_blank_var = tk.BooleanVar(value=True)
        self.clean_template_var = tk.BooleanVar(value=True)
        self.create_footprint_tiles_var = tk.BooleanVar(value=True)
        self.rotate_terrain_var = tk.BooleanVar(value=True)
        self.terrain_use_all_sources_var = tk.BooleanVar(value=True)
        self.terrain_source_var = tk.StringVar()
        self.allow_flat_terrain_fallback_var = tk.BooleanVar(value=False)
        self.generate_terrain_rdy_var = tk.BooleanVar(value=True)
        self.terrain_default_height_var = tk.StringVar(value=f'{core.DEFAULT_TERRAIN_DEFAULT_HEIGHT:g}')
        self.terrain_height_bias_var = tk.StringVar(value=f'{core.DEFAULT_TERRAIN_HEIGHT_BIAS:g}')
        self.rotate_bitmaps_var = tk.BooleanVar(value=True)
        self.terrain_paint_dds_flip_y_var = tk.BooleanVar(value=True)
        self.terrain_paint_dds_fast_scatter_var = tk.BooleanVar(value=False)
        self.terrain_paint_dds_conservative_var = tk.BooleanVar(value=True)
        self.terrain_paint_dds_close_gaps_var = tk.BooleanVar(value=True)
        self.terrain_anti_spike_var = tk.BooleanVar(value=True)
        self.overwrite_existing_var = tk.BooleanVar(value=False)
        self.backup_existing_var = tk.BooleanVar(value=True)
        self.copy_map_resources_var = tk.BooleanVar(value=True)
        self.generate_prt_var = tk.BooleanVar(value=True)
        self._build_ui()
        self._wire_events()
        self._log_start_message()

    def _build_files_tab(self, parent: ttk.Frame) -> None:
        mode = self._card(parent, 'Tryb mapy')
        mode.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        mode.columnconfigure(1, weight=1)
        self._check(mode, 'Obróć całą mapę lub wiele kafli naraz', self.multi_mode_var, row=0, column=0, columnspan=3)
        ttk.Label(mode, text="Włącz tę opcję dla całej mapy. Program obróci wszystkie wybrane kafle razem, jednym wspólnym środkiem.", style='CardMuted.TLabel', wraplength=440).grid(row=1, column=0, columnspan=3, sticky='w', pady=(4, 6))
        self._path_row(mode, 2, 'Folder mapy OMSI', self.input_folder_var, 'Folder', self.choose_input_folder)
        ttk.Label(mode, text='Lista kafli', style='Card.TLabel').grid(row=3, column=0, sticky='w', padx=(0, 8), pady=5)
        ttk.Entry(mode, textvariable=self.tile_selection_var, style='Dark.TEntry').grid(row=3, column=1, sticky='ew', pady=5)
        ttk.Label(mode, text='Zostaw puste, żeby obrócić całą mapę z global.cfg. Wpisz kafle tylko wtedy, gdy chcesz obrócić fragment.', style='CardMuted.TLabel', wraplength=440).grid(row=4, column=0, columnspan=3, sticky='w', pady=(0, 4))
        files = self._card(parent, 'Pliki i folder wyniku')
        files.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        self._path_row(files, 0, 'Pojedynczy kafel .map', self.input_var, 'Wybierz', self.choose_input)
        self._path_row(files, 1, 'Nowy folder wyniku', self.output_folder_var, 'Folder', self.choose_output_folder)
        ttk.Button(files, text='Zaproponuj folder', command=self.auto_output_folder, style='Accent.TButton').grid(row=2, column=1, sticky='w', pady=(7, 2))
        self._check(files, 'Skopiuj całą mapę do folderu wyniku', self.copy_map_resources_var, row=3, column=0, columnspan=3)
        self._check(files, 'Utwórz pliki .prt dla edytora OMSI', self.generate_prt_var, row=4, column=0, columnspan=3)
        ttk.Label(files, text='Zostaw te opcje włączone. Dzięki nim wynikowy folder otwiera się w edytorze jak normalna mapa.', style='CardMuted.TLabel', wraplength=430).grid(row=5, column=0, columnspan=3, sticky='w', pady=(4, 0))
        template = self._card(parent, 'Puste kafle pomocnicze')
        template.grid(row=2, column=0, sticky='ew', pady=(0, 10))
        self._path_row(template, 0, 'Pusty kafel .map', self.template_var, 'Wybierz', self.choose_template)
        self._check(template, 'Użyj własnego pustego kafla jako wzoru', self.use_blank_template_var, row=1, column=0, columnspan=3)
        self._check(template, 'Gdy nie ma wzoru, utwórz prosty pusty kafel', self.use_minimal_blank_var, row=2, column=0, columnspan=3)
        ttk.Label(template, text='Najlepiej wskazać pusty kafel z edytora OMSI. Program użyje go tylko tam, gdzie musi stworzyć nowy kafel.', style='CardMuted.TLabel', wraplength=430).grid(row=3, column=0, columnspan=3, sticky='w', pady=(6, 0))

    def _build_rotate_tab(self, parent: ttk.Frame) -> None:
        super()._build_rotate_tab(parent)
        note = self._card(parent, 'Środek obrotu w trybie całej mapy')
        note.grid(row=3, column=0, sticky='ew', pady=(0, 10))
        ttk.Label(note, text="Przy całej mapie opcja środka oznacza środek całego wybranego obszaru. Własny punkt X/Y ustawiaj tylko, gdy dokładnie wiesz, gdzie ma być oś obrotu.", style='CardMuted.TLabel', wraplength=430).grid(row=0, column=0, sticky='w')

    def _log_start_message(self) -> None:
        self.write_log('Gotowe. Wybierz mapę, sprawdź plan i kliknij Start.\n')

    def choose_input_folder(self) -> None:
        path = filedialog.askdirectory(title='Wybierz folder mapy z plikami tile_X_Y.map')
        if path:
            self.input_folder_var.set(path)
            try:
                tile_count = len(list_tile_map_files(Path(path)))
                self.write_log(f'Folder mapy OMSI: wykryto {tile_count} plików tile_X_Y.map.\n')
            except Exception:
                pass
            self.auto_output_folder(only_if_possible=True)

    def choose_input(self) -> None:
        path = filedialog.askopenfilename(title='Wybierz plik tile_X_Y.map', filetypes=(('OMSI map tile', '*.map'), ('Wszystkie pliki', '*.*')))
        if not path:
            return
        self.input_var.set(path)
        if not self.input_folder_var.get().strip():
            self.input_folder_var.set(str(Path(path).parent))
        self.auto_output_folder(only_if_possible=True)

    def choose_output_folder(self) -> None:
        initial_dir = None
        if self.multi_mode_var.get() and self.input_folder_var.get().strip():
            initial_dir = self.input_folder_var.get().strip()
        elif self.input_var.get().strip():
            initial_dir = str(Path(self.input_var.get().strip()).parent)
        path = filedialog.askdirectory(title='Wybierz folder wynikowy', initialdir=initial_dir)
        if path:
            self.output_folder_var.set(path)

    def suggest_output_folder_for_multi(self, input_folder: Path) -> Path:
        return input_folder.with_name(f'{input_folder.name}_rotated_multi_{self.current_angle_tag()}deg')

    def auto_output_folder(self, only_if_possible: bool=False, only_if_autogenerated: bool=False) -> None:
        if self.multi_mode_var.get():
            folder_text = self.input_folder_var.get().strip()
            if not folder_text:
                if not only_if_possible:
                    messagebox.showinfo('Brak folderu', 'Najpierw wybierz folder mapy.')
                return
            input_folder = Path(folder_text)
            suggested = self.suggest_output_folder_for_multi(input_folder)
            if only_if_autogenerated:
                current = self.output_folder_var.get().strip()
                if current:
                    cur = Path(current)
                    if cur.parent != input_folder.parent:
                        return
                    if not cur.name.startswith(f'{input_folder.name}_rotated_multi_'):
                        return
            self.output_folder_var.set(str(suggested))
            return
        super().auto_output_folder(only_if_possible=only_if_possible, only_if_autogenerated=only_if_autogenerated)

    def get_paths_single(self) -> Tuple[Path, Path, Optional[Path]]:
        return super().get_paths()

    def get_paths_multi(self) -> Tuple[Path, Path, Optional[Path]]:
        folder_text = self.input_folder_var.get().strip()
        if not folder_text:
            raise ValueError('Nie wybrano folderu mapy dla trybu wielu kafli.')
        input_folder = Path(folder_text)
        if not input_folder.exists() or not input_folder.is_dir():
            raise ValueError(f'Folder mapy OMSI nie istnieje albo nie jest folderem:\n{input_folder}')
        if not list_tile_map_files(input_folder):
            raise ValueError(f'W folderze nie znaleziono plików tile_X_Y.map:\n{input_folder}')
        output_text = self.output_folder_var.get().strip()
        if not output_text:
            raise ValueError('Nie wybrano folderu wynikowego.')
        output_folder = Path(output_text)
        try:
            if output_folder.resolve(strict=False) == input_folder.resolve(strict=False) or _is_path_inside(output_folder, input_folder):
                raise ValueError('Dla bezpieczeństwa folder wynikowy nie może być tym samym folderem co folder źródłowy mapy ani jego podfolderem. Wybierz świeży folder obok mapy, np. NazwaMapy_rotated_multi_40deg.')
        except RuntimeError:
            pass
        if output_folder.exists() and (not output_folder.is_dir()):
            raise ValueError(f'Nowy folder wyniku wskazuje na plik, a nie folder:\n{output_folder}')
        template_path: Optional[Path] = None
        template_text = self.template_var.get().strip()
        if template_text:
            template_path = Path(template_text)
            if not template_path.exists() or not template_path.is_file():
                raise ValueError(f"Szablon pustego tile'a nie istnieje albo nie jest plikiem:\n{template_path}")
        return (input_folder, output_folder, template_path)

    def build_plan_from_gui(self, progress_callback: ProgressCallback=None) -> Tuple[core.RotationPlan, core.RotateSettings]:
        settings = self.build_settings_from_gui()
        if self.multi_mode_var.get():
            input_folder, output_folder, template_path = self.get_paths_multi()
            available, selected, selection_warnings, used_global_default = choose_multi_available_and_selected(input_folder, self.tile_selection_var.get())
            if self.use_center_var.get():
                pivot_x, pivot_y = compute_selection_center(selected, settings.tile_size)
                settings.pivot_x = pivot_x
                settings.pivot_y = pivot_y
                self.pivot_x_var.set(f'{pivot_x:g}')
                self.pivot_y_var.set(f'{pivot_y:g}')
            plan = build_multi_rotation_plan(input_folder, selected, output_folder, settings, template_path, progress_callback=progress_callback)
            plan.source_map_folder = input_folder
            plan.copy_map_resources = self.copy_map_resources_var.get()
            plan.multi_available_coords = list(sorted(selected if used_global_default else available, key=lambda c: (c.x, c.y)))
            plan.multi_rotates_all_available_tiles = used_global_default or set(selected) == set(available)
            plan.multi_used_global_cfg_default = used_global_default
            for warning in selection_warnings:
                plan.stats.warnings.append(warning)
            prepare_plan_for_editor_loading(plan, settings, input_folder, create_prt=self.generate_prt_var.get())
            return (plan, settings)
        input_path, output_folder, template_path = self.get_paths_single()
        plan = core.build_rotation_plan(input_path, output_folder, settings, template_path)
        plan.source_map_folder = input_path.parent
        plan.copy_map_resources = self.copy_map_resources_var.get()
        prepare_plan_for_editor_loading(plan, settings, input_path.parent, create_prt=self.generate_prt_var.get())
        return (plan, settings)

    def _show_progress_window(self, title: str) -> None:
        if getattr(self, '_progress_window', None) is not None:
            try:
                self._progress_window.destroy()
            except Exception:
                pass
        self._progress_window = tk.Toplevel(self)
        try:
            core.apply_window_icon(self._progress_window)
        except Exception:
            pass
        self._progress_window.title(title)
        self._progress_window.geometry('560x170')
        self._progress_window.configure(bg=self.colors['bg'])
        self._progress_window.transient(self)
        self._progress_window.protocol('WM_DELETE_WINDOW', lambda: None)
        box = ttk.Frame(self._progress_window, style='Panel.TFrame', padding=(16, 14))
        box.pack(fill=tk.BOTH, expand=True)
        self._progress_title_var = tk.StringVar(value=title)
        self._progress_status_var = tk.StringVar(value='Przygotowanie...')
        self._progress_counter_var = tk.StringVar(value='')
        ttk.Label(box, textvariable=self._progress_title_var, style='Card.TLabel').pack(anchor='w')
        ttk.Label(box, textvariable=self._progress_status_var, style='TLabel', wraplength=520).pack(anchor='w', pady=(8, 4))
        ttk.Label(box, textvariable=self._progress_counter_var, style='Muted.TLabel').pack(anchor='w')
        self._progress_bar = ttk.Progressbar(box, mode='indeterminate', maximum=100)
        self._progress_bar.pack(fill=tk.X, pady=(12, 0))
        self._progress_bar.start(10)

    def _hide_progress_window(self) -> None:
        win = getattr(self, '_progress_window', None)
        if win is not None:
            try:
                self._progress_bar.stop()
                win.destroy()
            except Exception:
                pass
        self._progress_window = None

    def _set_progress(self, message: str, current: Optional[int], total: Optional[int]) -> None:
        if getattr(self, '_progress_window', None) is None:
            return
        self._progress_status_var.set(message)
        if total and total > 0 and (current is not None):
            self._progress_bar.stop()
            self._progress_bar.configure(mode='determinate', maximum=total, value=max(0, min(current, total)))
            percent = current / total * 100.0
            self._progress_counter_var.set(f'{current}/{total}  ({percent:.1f}%)')
        else:
            self._progress_bar.configure(mode='indeterminate')
            try:
                self._progress_bar.start(10)
            except Exception:
                pass
            self._progress_counter_var.set('')

    def _progress_callback_to_queue(self, message: str, current: Optional[int]=None, total: Optional[int]=None) -> None:
        self._worker_queue.put(('progress', message, current, total))

    def _run_in_worker(self, title: str, worker_func) -> None:
        if getattr(self, '_worker_running', False):
            messagebox.showwarning('Operacja w toku', 'Poczekaj, aż aktualna operacja się zakończy.')
            return
        self._worker_running = True
        self._worker_queue = queue.Queue()
        self._show_progress_window(title)
        self.write_log(f'\n=== {title} ===\n')

        def runner() -> None:
            started = time.time()
            try:
                result = worker_func(self._progress_callback_to_queue)
                self._worker_queue.put(('done', result, time.time() - started))
            except Exception as exc:
                self._worker_queue.put(('error', exc, traceback.format_exc(), time.time() - started))
        threading.Thread(target=runner, daemon=True).start()
        self.after(100, self._poll_worker_queue)

    def _poll_worker_queue(self) -> None:
        try:
            while True:
                item = self._worker_queue.get_nowait()
                kind = item[0]
                if kind == 'progress':
                    _kind, message, current, total = item
                    self._set_progress(message, current, total)
                    if total and current is not None and (current == 0 or current == total or current % max(1, total // 10) == 0):
                        self.write_log(f'{message} — {current}/{total}\n')
                    elif total is None:
                        self.write_log(message + '\n')
                elif kind == 'done':
                    _kind, result, elapsed = item
                    self._worker_running = False
                    self._hide_progress_window()
                    self._handle_worker_done(result, elapsed)
                    return
                elif kind == 'error':
                    _kind, exc, tb, elapsed = item
                    self._worker_running = False
                    self._hide_progress_window()
                    self.write_log(f'BŁĄD po {elapsed:.1f}s: {exc}\n{tb}\n')
                    messagebox.showerror('Operacja przerwana', str(exc) or exc.__class__.__name__)
                    return
        except queue.Empty:
            pass
        if getattr(self, '_worker_running', False):
            self.after(100, self._poll_worker_queue)

    def _handle_worker_done(self, result, elapsed: float) -> None:
        kind = result[0]
        if kind == 'preview':
            _kind, report = result
            self.write_log(report + '\n')
            self.write_log(f'Analiza zakończona w {elapsed:.1f}s.\n')
        elif kind == 'save':
            _kind, report, output_folder, file_count = result
            self.write_log(report + '\n')
            self.write_log(f'Zapis zakończony w {elapsed:.1f}s.\n')
            messagebox.showinfo('Gotowe', f'Zapisano {file_count} plików tile w folderze:\n{output_folder}\n\nJeżeli obracałeś całą mapę, zamknij OMSI i edytor, usuń starą wersję tej mapy z folderu OMSI 2\\maps albo przenieś ją jako kopię zapasową, a dopiero potem wstaw tam cały folder wynikowy. Nie mieszaj starego folderu z nowym, bo stare maski malowania terenu mogą zostać w losowych miejscach.')

    def _save_rotation_plan_with_progress(self, plan: core.RotationPlan, overwrite_existing: bool, backup_existing: bool, progress_callback: ProgressCallback) -> List[Path]:
        write_paths = core.planned_write_paths(plan)
        stale_rdy_paths = [path for path in core.planned_stale_rdy_paths(plan) if path.exists()]
        existing = [path for path in write_paths if path.exists()] + stale_rdy_paths
        if existing and (not overwrite_existing):
            first = '\n'.join((str(path) for path in existing[:10]))
            more = '' if len(existing) <= 10 else f'\n... oraz {len(existing) - 10} kolejnych'
            raise ValueError(f'W folderze wynikowym istnieją już pliki, które program musiałby nadpisać albo usunąć jako cache terrainu:\n{first}{more}\n\nWybierz pusty folder albo zaznacz zgodę na nadpisywanie.')
        backups: List[Path] = []
        plan.output_folder.mkdir(parents=True, exist_ok=True)
        if getattr(plan, 'is_multi_tile_plan', False) and getattr(plan, 'multi_rotates_all_available_tiles', False):
            keep_dds = {str(Path(path).resolve(strict=False)).lower() for path in getattr(plan, 'bitmap_outputs', {}) if Path(path).suffix.lower() == '.dds'}
            purged = _purge_terrain_paint_dds_recursive(plan.output_folder, keep=keep_dds)
            if purged:
                plan.stats.warnings.append(f'Przed zapisem usunięto jeszcze {purged} starych masek DDS paint, których nie ma w nowym wyniku.')
        if backup_existing:
            backed_up = set()
            for path in existing:
                key = str(path.resolve(strict=False)).lower()
                if path.exists() and key not in backed_up:
                    backups.append(core.make_backup(path))
                    backed_up.add(key)
        for path in stale_rdy_paths:
            if path.exists():
                path.unlink()
                plan.stats.terrain_rdy_deleted += 1
        total = len(plan.output_files) + len(plan.terrain_outputs) + len(plan.terrain_rdy_outputs) + len(plan.bitmap_outputs)
        done = 0
        emit_progress(progress_callback, f'Zapisuję pliki wynikowe: 0/{total}', 0, total)
        for coord, lines in plan.output_files.items():
            path = core.output_path_for_coord(plan.output_folder, coord)
            core.write_map_lines(path, lines, plan.encodings[coord])
            done += 1
            progress_tick(progress_callback, f'Zapis .map: {coord.filename()}', done, total, every=max(1, total // 100))
        for coord, data in plan.terrain_outputs.items():
            path = core.terrain_path_for_coord(plan.output_folder, coord)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            done += 1
            progress_tick(progress_callback, f'Zapis .terrain: {coord.filename()}', done, total, every=max(1, total // 100))
        for coord, data in plan.terrain_rdy_outputs.items():
            path = core.terrain_rdy_path_for_coord(plan.output_folder, coord)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            done += 1
            progress_tick(progress_callback, f'Zapis .rdy: {coord.filename()}', done, total, every=max(1, total // 100))
        for path, data in plan.bitmap_outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            done += 1
            progress_tick(progress_callback, f'Zapis bitmap/DDS: {path.name}', done, total, every=max(1, total // 100))
        return backups

    def _collect_job_snapshot(self) -> dict:
        settings = self.build_settings_from_gui()
        snapshot = {'settings': settings, 'copy_map_resources': self.copy_map_resources_var.get(), 'generate_prt': self.generate_prt_var.get()}
        if self.multi_mode_var.get():
            input_folder, output_folder, template_path = self.get_paths_multi()
            available, selected, selection_warnings, used_global_default = choose_multi_available_and_selected(input_folder, self.tile_selection_var.get())
            if self.use_center_var.get():
                pivot_x, pivot_y = compute_selection_center(selected, settings.tile_size)
                settings.pivot_x = pivot_x
                settings.pivot_y = pivot_y
                self.pivot_x_var.set(f'{pivot_x:g}')
                self.pivot_y_var.set(f'{pivot_y:g}')
            snapshot.update({'mode': 'multi', 'input_folder': input_folder, 'selected': selected, 'available': list(available), 'used_global_default': used_global_default, 'selection_warnings': selection_warnings, 'output_folder': output_folder, 'template_path': template_path})
        else:
            input_path, output_folder, template_path = self.get_paths_single()
            snapshot.update({'mode': 'single', 'input_path': input_path, 'output_folder': output_folder, 'template_path': template_path})
        return snapshot

    def _build_plan_from_snapshot(self, snapshot: dict, progress_callback: ProgressCallback) -> Tuple[core.RotationPlan, core.RotateSettings]:
        settings: core.RotateSettings = snapshot['settings']
        emit_progress(progress_callback, 'Buduję plan obrotu...', None, None)
        if snapshot['mode'] == 'multi':
            plan = build_multi_rotation_plan(snapshot['input_folder'], snapshot['selected'], snapshot['output_folder'], settings, snapshot['template_path'], progress_callback=progress_callback)
            plan.source_map_folder = snapshot['input_folder']
            plan.copy_map_resources = snapshot['copy_map_resources']
            if 'available' in snapshot:
                used_global_default = bool(snapshot.get('used_global_default', False))
                plan.multi_available_coords = list(sorted(snapshot['selected'] if used_global_default else snapshot['available'], key=lambda c: (c.x, c.y)))
                plan.multi_rotates_all_available_tiles = used_global_default or set(snapshot['selected']) == set(snapshot['available'])
                plan.multi_used_global_cfg_default = used_global_default
                for warning in snapshot.get('selection_warnings', []):
                    plan.stats.warnings.append(warning)
            prepare_plan_for_editor_loading(plan, settings, snapshot['input_folder'], create_prt=snapshot['generate_prt'])
        else:
            plan = core.build_rotation_plan(snapshot['input_path'], snapshot['output_folder'], settings, snapshot['template_path'])
            plan.source_map_folder = snapshot['input_path'].parent
            plan.copy_map_resources = snapshot['copy_map_resources']
            prepare_plan_for_editor_loading(plan, settings, snapshot['input_path'].parent, create_prt=snapshot['generate_prt'])
        emit_progress(progress_callback, 'Plan gotowy.', None, None)
        return (plan, settings)

    def preview(self) -> None:
        try:
            snapshot = self._collect_job_snapshot()
        except Exception as exc:
            self.show_error('Nie udało się przygotować analizy', exc)
            return

        def worker(progress_callback: ProgressCallback):
            plan, settings = self._build_plan_from_snapshot(snapshot, progress_callback)
            report = build_multi_report(plan, settings, saved=False) if getattr(plan, 'is_multi_tile_plan', False) else core.build_report(plan, settings, saved=False)
            return ('preview', report)
        self._run_in_worker('Analiza planu', worker)

    def save(self) -> None:
        try:
            snapshot = self._collect_job_snapshot()
        except Exception as exc:
            self.show_error('Nie udało się przygotować zapisu', exc)
            return
        overwrite = self.overwrite_existing_var.get()
        backup_existing = self.backup_existing_var.get()

        def worker(progress_callback: ProgressCallback):
            plan, settings = self._build_plan_from_snapshot(snapshot, progress_callback)
            support_backups: List[Path] = []
            if getattr(plan, 'is_multi_tile_plan', False) and getattr(plan, 'copy_map_resources', False):
                emit_progress(progress_callback, 'Kopiuję pełny folder mapy do folderu wynikowego...', None, None)
                _copied, _skipped, support_backups = copy_map_support_files_for_multi_plan(plan, overwrite_existing=overwrite, stats=plan.stats, progress_callback=progress_callback)
                backups = self._save_rotation_plan_with_progress(plan, overwrite_existing=True, backup_existing=False, progress_callback=progress_callback)
            else:
                backups = self._save_rotation_plan_with_progress(plan, overwrite_existing=overwrite, backup_existing=backup_existing, progress_callback=progress_callback)
            if getattr(plan, 'is_multi_tile_plan', False):
                emit_progress(progress_callback, 'Aktualizuję global.cfg i pliki .prt...', None, None)
                update_global_cfg_for_multi_plan(plan)
                if getattr(plan, 'create_prt_files', False):
                    write_prt_files_for_output_maps(plan)
            backups = list(support_backups) + list(backups)
            report = build_multi_report(plan, settings, saved=True, backups=backups) if getattr(plan, 'is_multi_tile_plan', False) else core.build_report(plan, settings, saved=True, backups=backups)
            return ('save', report, plan.output_folder, len(plan.output_files))
        self._run_in_worker('Obrót i zapis', worker)

    def show_error(self, title: str, exc: Exception) -> None:
        message = str(exc) or exc.__class__.__name__
        self.write_log(f'BŁĄD: {title}: {message}\n')
        self.write_log(traceback.format_exc() + '\n')
        messagebox.showerror(title, message)
build_multi_rotated_bitmap_outputs_python_fallback = build_multi_rotated_bitmap_outputs

def _np_bilinear_sample_u8(pix_arr, width: int, height: int, x, y):
    if width <= 0 or height <= 0:
        return np.zeros_like(x, dtype=np.uint8)
    valid = (x >= -0.5) & (y >= -0.5) & (x <= width - 0.5) & (y <= height - 0.5)
    xc = np.clip(x, 0.0, width - 1.0)
    yc = np.clip(y, 0.0, height - 1.0)
    x0 = np.floor(xc).astype(np.int32)
    y0 = np.floor(yc).astype(np.int32)
    x1 = np.minimum(x0 + 1, width - 1)
    y1 = np.minimum(y0 + 1, height - 1)
    tx = xc - x0
    ty = yc - y0
    p00 = pix_arr[y0, x0].astype(np.float32)
    p10 = pix_arr[y0, x1].astype(np.float32)
    p01 = pix_arr[y1, x0].astype(np.float32)
    p11 = pix_arr[y1, x1].astype(np.float32)
    v0 = p00 * (1.0 - tx) + p10 * tx
    v1 = p01 * (1.0 - tx) + p11 * tx
    out = np.rint(v0 * (1.0 - ty) + v1 * ty).astype(np.uint8)
    out = np.where(valid, out, np.uint8(0))
    return out

def _np_sample_dds_for_rotation(mask: core.DDSA8Image, src_px, src_py, settings: core.RotateSettings):
    pix = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    if not getattr(settings, 'terrain_paint_dds_conservative_sampling', True) or not core.is_non_right_angle(settings.angle_deg):
        return _np_bilinear_sample_u8(pix, mask.width, mask.height, src_px, src_py)
    best = _np_bilinear_sample_u8(pix, mask.width, mask.height, src_px, src_py)
    for ox, oy in ((-0.22, 0.0), (0.22, 0.0), (0.0, -0.22), (0.0, 0.22)):
        val = _np_bilinear_sample_u8(pix, mask.width, mask.height, src_px + ox, src_py + oy)
        best = np.maximum(best, val)
    return best

def _np_close_tiny_dds_mask_gaps(pixels: bytes, width: int, height: int) -> bytes:
    if width < 3 or height < 3:
        return pixels
    a = np.frombuffer(pixels, dtype=np.uint8).reshape((height, width))
    filled = a.copy()
    m = a > 0
    c = m[1:-1, 1:-1]
    l = m[1:-1, :-2]
    r = m[1:-1, 2:]
    u = m[:-2, 1:-1]
    d = m[2:, 1:-1]
    ul = m[:-2, :-2]
    ur = m[:-2, 2:]
    dl = m[2:, :-2]
    dr = m[2:, 2:]
    neighbor_count = l.astype(np.uint8) + r.astype(np.uint8) + u.astype(np.uint8) + d.astype(np.uint8) + ul.astype(np.uint8) + ur.astype(np.uint8) + dl.astype(np.uint8) + dr.astype(np.uint8)
    fill = ~c & (l & r | u & d | ul & dr | ur & dl | (neighbor_count >= 5))
    inner = filled[1:-1, 1:-1]
    inner[fill] = 255
    return filled.tobytes()

def _fast_dds_target_pixels_numpy(target: core.TileCoord, masks: Dict[core.TileCoord, core.DDSA8Image], contributing_sources: set[core.TileCoord], out_w: int, out_h: int, settings: core.RotateSettings, cos_inv: float, sin_inv: float, candidate_margin: float) -> bytes:
    pixel_step_x = settings.tile_size / out_w
    pixel_step_y = settings.tile_size / out_h
    xs = target.x * settings.tile_size + (np.arange(out_w, dtype=np.float64) + 0.5) * pixel_step_x
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        ys = target.y * settings.tile_size + settings.tile_size - (np.arange(out_h, dtype=np.float64) + 0.5) * pixel_step_y
    else:
        ys = target.y * settings.tile_size + (np.arange(out_h, dtype=np.float64) + 0.5) * pixel_step_y
    dx = xs[None, :] - settings.pivot_x
    dy = ys[:, None] - settings.pivot_y
    src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
    src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
    out = np.zeros((out_h, out_w), dtype=np.uint8)
    for source_coord in sorted(contributing_sources, key=lambda c: (c.x, c.y)):
        mask = masks.get(source_coord)
        if mask is None:
            continue
        local_x = src_x - source_coord.x * settings.tile_size
        local_y = src_y - source_coord.y * settings.tile_size
        valid = (local_x >= -candidate_margin) & (local_x <= settings.tile_size + candidate_margin) & (local_y >= -candidate_margin) & (local_y <= settings.tile_size + candidate_margin)
        if not bool(valid.any()):
            continue
        lx = np.clip(local_x, 0.0, settings.tile_size)
        ly = np.clip(local_y, 0.0, settings.tile_size)
        src_px = lx / settings.tile_size * mask.width - 0.5
        if getattr(settings, 'terrain_paint_dds_flip_y', False):
            src_py = (settings.tile_size - ly) / settings.tile_size * mask.height - 0.5
        else:
            src_py = ly / settings.tile_size * mask.height - 0.5
        sampled = _np_sample_dds_for_rotation(mask, src_px, src_py, settings)
        sampled = np.where(valid, sampled, np.uint8(0))
        out = np.maximum(out, sampled)
    return out.tobytes()

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    if np is None or getattr(settings, 'terrain_paint_dds_forward_splat', False):
        if np is None:
            stats.warnings.append('NumPy niedostępne — DDS-y liczone wolniejszym trybem zgodności. Instalacja NumPy mocno przyspiesza pełne mapy.')
        return build_multi_rotated_bitmap_outputs_python_fallback(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    selected_set = set(selected_coords)
    target_set = sorted(set(target_coords), key=lambda c: (c.x, c.y))
    target_set_lookup = set(target_set)

    def target_tiles_for_source_bitmap_group(source_coords: Iterable[core.TileCoord], expand: bool=True) -> List[core.TileCoord]:
        coords: set[core.TileCoord] = set()
        for source_coord in source_coords:
            coords.update(rotated_footprint_tile_coords_global(source_coord, settings))
        if expand:
            expanded = set(coords)
            for c in list(coords):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        expanded.add(core.TileCoord(c.x + dx, c.y + dy))
            coords = expanded
        coords &= target_set_lookup
        return sorted(coords, key=lambda c: (c.x, c.y))
    for key, per_coord_paths in grouped_dds.items():
        try:
            masks: Dict[core.TileCoord, core.DDSA8Image] = {}
            templates_by_size: Dict[Tuple[int, int], core.DDSA8Image] = {}
            for coord, path in per_coord_paths.items():
                mask = core.read_dds_a8(path)
                if not any(mask.pixels):
                    continue
                masks[coord] = mask
                templates_by_size.setdefault((mask.width, mask.height), mask)
            if not masks:
                continue
            source_targets: Dict[core.TileCoord, set[core.TileCoord]] = {}
            sources_for_target: Dict[core.TileCoord, set[core.TileCoord]] = {}
            strict_sources_for_target: Dict[core.TileCoord, set[core.TileCoord]] = {}
            for source_coord in masks:
                expanded_targets = set(target_tiles_for_source_bitmap_group([source_coord], expand=True))
                source_targets[source_coord] = expanded_targets
                for target in expanded_targets:
                    sources_for_target.setdefault(target, set()).add(source_coord)
                for target in target_tiles_for_source_bitmap_group([source_coord], expand=False):
                    strict_sources_for_target.setdefault(target, set()).add(source_coord)
            strict_dds = getattr(settings, 'terrain_paint_dds_strict_mosaic', True)
            target_source_map = strict_sources_for_target if strict_dds else sources_for_target
            group_targets = sorted(target_source_map, key=lambda c: (c.x, c.y))
            if not group_targets:
                continue
            layer_name = key[2].strip('.') or 'DDS'
            sizes_preview = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes_preview) > 1:
                stats.warnings.append(f'Warstwa DDS {layer_name}: różne rozmiary masek: ' + ', '.join((f'{w}x{h}' for w, h in sizes_preview[:8])) + ('...' if len(sizes_preview) > 8 else '') + '. Tryb TURBO liczy je razem bez pomijania.')
            emit_progress(progress_callback, f"DDS TURBO {layer_name}: {len(masks)} źródeł -> {len(group_targets)} tile'i", 0, len(group_targets))
            inv_angle = math.radians(-core.position_math_angle_deg(settings))
            cos_inv = math.cos(inv_angle)
            sin_inv = math.sin(inv_angle)
            max_source_step = max((settings.tile_size / max(1, mask.width) for mask in masks.values()))
            max_source_step = max(max_source_step, max((settings.tile_size / max(1, mask.height) for mask in masks.values())))
            output_size_by_target: Dict[core.TileCoord, Tuple[int, int]] = {}
            template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
            for target in group_targets:
                contributing = target_source_map.get(target) or strict_sources_for_target.get(target) or set()
                if not contributing:
                    continue
                out_w = max((masks[src].width for src in contributing if src in masks))
                out_h = max((masks[src].height for src in contributing if src in masks))
                output_size_by_target[target] = (out_w, out_h)
                template_by_target[target] = templates_by_size.get((out_w, out_h)) or max((masks[src] for src in contributing if src in masks), key=lambda m: (m.width * m.height, m.width, m.height))
            out_pixels_by_target: Dict[core.TileCoord, bytes] = {}
            for target_i, target in enumerate(group_targets, start=1):
                progress_tick(progress_callback, f'DDS TURBO {layer_name}: {target.filename()}', target_i, len(group_targets), every=max(1, len(group_targets) // 100))
                out_w, out_h = output_size_by_target[target]
                contributing = target_source_map.get(target) or strict_sources_for_target.get(target) or set()
                pixel_step_x = settings.tile_size / out_w
                pixel_step_y = settings.tile_size / out_h
                candidate_margin = max(core.EPSILON, min(max_source_step * 0.55, max(pixel_step_x, pixel_step_y) * 0.75))
                pixels = _fast_dds_target_pixels_numpy(target, masks, contributing, out_w, out_h, settings, cos_inv, sin_inv, candidate_margin)
                if getattr(settings, 'terrain_paint_dds_binary_output', True):
                    pixels = core.binarize_dds_a8_mask(pixels)
                if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                    pixels = _np_close_tiny_dds_mask_gaps(pixels, out_w, out_h)
                out_pixels_by_target[target] = pixels
            if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_conservative_sampling', True):
                by_size: Dict[Tuple[int, int], Dict[core.TileCoord, bytearray]] = {}
                for target, pixels in out_pixels_by_target.items():
                    by_size.setdefault(output_size_by_target[target], {})[target] = bytearray(pixels)
                for (w, h), subset in by_size.items():
                    core.bleed_dds_edges_between_tiles(subset, w, h)
                    _seal_paint_seams(subset, w, h, radius=2)
                for target, pixels in list(out_pixels_by_target.items()):
                    subset = by_size.get(output_size_by_target[target])
                    if subset and target in subset:
                        out_pixels_by_target[target] = bytes(subset[target])
            for target in group_targets:
                width, height = output_size_by_target[target]
                pixels = out_pixels_by_target[target]
                if not any(pixels):
                    continue
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template_by_target[target], width, height, pixels)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy masek DDS {key}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if not grouped_images:
        stats.bitmap_files_written = 0
        return outputs
    if core.Image is None:
        stats.bitmap_files_skipped += image_input_count
        stats.warnings.append('Znaleziono obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 są obsługiwane niezależnie.')
        return outputs
    save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
    written_image_outputs = 0
    for key, per_coord_paths in grouped_images.items():
        try:
            images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
            if not images:
                continue
            first_image = next(iter(images.values()))
            width, height = first_image.size
            ext = key[3]
            save_format = save_format_by_ext.get(ext, 'PNG')
            group_targets = target_tiles_for_source_bitmap_group(images.keys(), expand=True)
            if not group_targets:
                continue
            emit_progress(progress_callback, f"Bitmapa {key[2] or key[3]}: {len(images)} źródeł -> {len(group_targets)} tile'i", 0, len(group_targets))
            inv_angle = math.radians(-core.position_math_angle_deg(settings))
            cos_inv = math.cos(inv_angle)
            sin_inv = math.sin(inv_angle)
            for image_i, target in enumerate(group_targets, start=1):
                progress_tick(progress_callback, f'Bitmapa {key[2] or key[3]}: {target.filename()}', image_i, len(group_targets), every=max(1, len(group_targets) // 50))
                out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                pix_out = out.load()
                for py in range(height):
                    local_y = core.texture_pixel_y_to_local_y(py, height, settings.tile_size)
                    global_y = target.y * settings.tile_size + local_y
                    for px in range(width):
                        local_x = (px + 0.5) / width * settings.tile_size
                        global_x = target.x * settings.tile_size + local_x
                        dx = global_x - settings.pivot_x
                        dy = global_y - settings.pivot_y
                        src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
                        src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
                        x_candidates = source_candidates_for_absolute_axis(src_x, settings.tile_size)
                        y_candidates = source_candidates_for_absolute_axis(src_y, settings.tile_size)
                        pixel = (0, 0, 0, 0)
                        found = False
                        for sx, local_src_x in x_candidates:
                            if found:
                                break
                            for sy, local_src_y in y_candidates:
                                source_coord = core.TileCoord(sx, sy)
                                if source_coord not in selected_set:
                                    continue
                                img = images.get(source_coord)
                                if img is None:
                                    continue
                                ix = int(local_src_x / settings.tile_size * width)
                                iy = int((settings.tile_size - local_src_y) / settings.tile_size * height)
                                if 0 <= ix < width and 0 <= iy < height:
                                    pixel = img.getpixel((ix, iy))
                                    found = True
                                    break
                        pix_out[px, py] = pixel
                buffer = BytesIO()
                out.save(buffer, format=save_format)
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                written_image_outputs += 1
        except Exception as exc:
            stats.bitmap_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się obrócić grupy obrazów {key}: {exc}')
    stats.bitmap_files_written = written_image_outputs
    return outputs

def _v62_scatter_values_to_output(out_arr, px_float, py_float, values, non_right_angle: bool):
    if np is None or values.size == 0:
        return
    height, width = out_arr.shape
    if not non_right_angle:
        xi = np.rint(px_float).astype(np.int32)
        yi = np.rint(py_float).astype(np.int32)
        valid = (xi >= 0) & (xi < width) & (yi >= 0) & (yi < height)
        if bool(valid.any()):
            np.maximum.at(out_arr.ravel(), yi[valid] * width + xi[valid], values[valid])
        return
    x0 = np.floor(px_float).astype(np.int32)
    y0 = np.floor(py_float).astype(np.int32)
    indices_list = []
    values_list = []
    for dx in (0, 1):
        for dy in (0, 1):
            xi = x0 + dx
            yi = y0 + dy
            valid = (xi >= 0) & (xi < width) & (yi >= 0) & (yi < height)
            if bool(valid.any()):
                indices_list.append(yi[valid] * width + xi[valid])
                values_list.append(values[valid])
    if indices_list:
        np.maximum.at(out_arr.ravel(), np.concatenate(indices_list), np.concatenate(values_list))

def _v62_binarize_if_needed(pixels: bytes, settings: core.RotateSettings) -> bytes:
    if getattr(settings, 'terrain_paint_dds_binary_output', True):
        return core.binarize_dds_a8_mask(pixels)
    return pixels

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    selected_set = set(selected_coords)
    target_set = sorted(set(target_coords), key=lambda c: (c.x, c.y))
    target_set_lookup = set(target_set)

    def target_tiles_for_source_bitmap_group(source_coords: Iterable[core.TileCoord], expand: bool=True) -> List[core.TileCoord]:
        coords: set[core.TileCoord] = set()
        for source_coord in source_coords:
            coords.update(rotated_footprint_tile_coords_global(source_coord, settings))
        if expand and core.is_non_right_angle(settings.angle_deg):
            expanded = set(coords)
            for c in list(coords):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        expanded.add(core.TileCoord(c.x + dx, c.y + dy))
            coords = expanded
        coords &= target_set_lookup
        return sorted(coords, key=lambda c: (c.x, c.y))
    if grouped_dds and np is None:
        stats.warnings.append('NumPy niedostępne — maski DDS zostaną policzone wolniejszym trybem zgodności. Dla pełnych map zalecana jest automatyczna instalacja NumPy.')
        return build_multi_rotated_bitmap_outputs_python_fallback(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    for key, per_coord_paths in grouped_dds.items():
        try:
            masks: Dict[core.TileCoord, core.DDSA8Image] = {}
            templates_by_size: Dict[Tuple[int, int], core.DDSA8Image] = {}
            for coord, path in per_coord_paths.items():
                mask = core.read_dds_a8(path)
                if not any(mask.pixels):
                    continue
                masks[coord] = mask
                templates_by_size.setdefault((mask.width, mask.height), mask)
            if not masks:
                continue
            layer_name = key[2].strip('.') or 'DDS'
            sizes_preview = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes_preview) > 1:
                stats.warnings.append(f'Warstwa DDS {layer_name}: różne rozdzielczości masek: ' + ', '.join((f'{w}x{h}' for w, h in sizes_preview[:8])) + ('...' if len(sizes_preview) > 8 else '') + '. przenosi piksele z każdej maski w jej własnej skali.')
            output_size_by_target: Dict[core.TileCoord, Tuple[int, int]] = {}
            template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
            possible_targets_by_source: Dict[core.TileCoord, List[core.TileCoord]] = {}
            for source_coord, mask in masks.items():
                possible_targets = target_tiles_for_source_bitmap_group([source_coord], expand=True)
                possible_targets_by_source[source_coord] = possible_targets
                for target in possible_targets:
                    current = output_size_by_target.get(target)
                    if current is None or mask.width * mask.height > current[0] * current[1]:
                        output_size_by_target[target] = (mask.width, mask.height)
                        template_by_target[target] = mask
            if not output_size_by_target:
                continue
            out_arrays: Dict[core.TileCoord, object] = {target: np.zeros((size[1], size[0]), dtype=np.uint8) for target, size in output_size_by_target.items()}
            emit_progress(progress_callback, f"DDS {layer_name}: {len(masks)} źródeł -> {len(out_arrays)} możliwych tile'i", 0, len(masks))
            non_right = core.is_non_right_angle(settings.angle_deg)
            for source_i, (source_coord, mask) in enumerate(sorted(masks.items(), key=lambda item: (item[0].x, item[0].y)), start=1):
                progress_tick(progress_callback, f'DDS {layer_name}: źródło {source_coord.filename()}', source_i, len(masks), every=max(1, len(masks) // 100))
                arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
                yy, xx = np.nonzero(arr > 0)
                if xx.size == 0:
                    continue
                values = arr[yy, xx]
                if getattr(settings, 'terrain_paint_dds_binary_output', True):
                    values = np.full(values.shape, 255, dtype=np.uint8)
                else:
                    values = values.astype(np.uint8, copy=False)
                local_x = (xx.astype(np.float64) + 0.5) / mask.width * settings.tile_size
                if getattr(settings, 'terrain_paint_dds_flip_y', False):
                    local_y = settings.tile_size - (yy.astype(np.float64) + 0.5) / mask.height * settings.tile_size
                else:
                    local_y = (yy.astype(np.float64) + 0.5) / mask.height * settings.tile_size
                global_x = source_coord.x * settings.tile_size + local_x
                global_y = source_coord.y * settings.tile_size + local_y
                new_global_x, new_global_y = rotate_global_point(global_x, global_y, settings)
                target_x = np.floor(new_global_x / settings.tile_size).astype(np.int64)
                target_y = np.floor(new_global_y / settings.tile_size).astype(np.int64)
                local_out_x = new_global_x - target_x * settings.tile_size
                local_out_y = new_global_y - target_y * settings.tile_size
                eps = 1e-07
                right_edge = local_out_x >= settings.tile_size - eps
                if bool(right_edge.any()):
                    target_x[right_edge] += 1
                    local_out_x[right_edge] = 0.0
                top_edge = local_out_y >= settings.tile_size - eps
                if bool(top_edge.any()):
                    target_y[top_edge] += 1
                    local_out_y[top_edge] = 0.0
                local_out_x = np.clip(local_out_x, 0.0, settings.tile_size)
                local_out_y = np.clip(local_out_y, 0.0, settings.tile_size)
                target_pairs = np.stack((target_x, target_y), axis=1)
                unique_pairs = np.unique(target_pairs, axis=0)
                for tx, ty in unique_pairs:
                    target = core.TileCoord(int(tx), int(ty))
                    out_arr = out_arrays.get(target)
                    if out_arr is None:
                        output_size_by_target[target] = (mask.width, mask.height)
                        template_by_target[target] = mask
                        out_arr = np.zeros((mask.height, mask.width), dtype=np.uint8)
                        out_arrays[target] = out_arr
                    sel = (target_x == tx) & (target_y == ty)
                    if not bool(sel.any()):
                        continue
                    out_h, out_w = out_arr.shape
                    px_float = local_out_x[sel] / settings.tile_size * out_w - 0.5
                    if getattr(settings, 'terrain_paint_dds_flip_y', False):
                        py_float = (settings.tile_size - local_out_y[sel]) / settings.tile_size * out_h - 0.5
                    else:
                        py_float = local_out_y[sel] / settings.tile_size * out_h - 0.5
                    _v62_scatter_values_to_output(out_arr, px_float, py_float, values[sel], non_right)
            if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_conservative_sampling', True):
                by_size: Dict[Tuple[int, int], Dict[core.TileCoord, bytearray]] = {}
                for target, arr in out_arrays.items():
                    out_h, out_w = arr.shape
                    by_size.setdefault((out_w, out_h), {})[target] = bytearray(arr.tobytes())
                for (w, h), subset in by_size.items():
                    core.bleed_dds_edges_between_tiles(subset, w, h)
                    _seal_paint_seams(subset, w, h, radius=2)
                for target, subset_size in output_size_by_target.items():
                    subset = by_size.get(subset_size)
                    if subset and target in subset:
                        w, h = subset_size
                        out_arrays[target] = np.frombuffer(bytes(subset[target]), dtype=np.uint8).reshape((h, w)).copy()
            for target, arr in sorted(out_arrays.items(), key=lambda item: (item[0].x, item[0].y)):
                width, height = output_size_by_target[target]
                pixels = arr.tobytes()
                pixels = _v62_binarize_if_needed(pixels, settings)
                if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                    pixels = _np_close_tiny_dds_mask_gaps(pixels, width, height)
                if not any(pixels):
                    continue
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template_by_target[target], width, height, pixels)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy masek DDS {key}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if not grouped_images:
        stats.bitmap_files_written = 0
        return outputs
    if core.Image is None:
        stats.bitmap_files_skipped += image_input_count
        stats.warnings.append('Znaleziono zwykłe obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 są obsługiwane niezależnie.')
        return outputs
    save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
    written_image_outputs = 0
    for key, per_coord_paths in grouped_images.items():
        try:
            images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
            if not images:
                continue
            first_image = next(iter(images.values()))
            width, height = first_image.size
            ext = key[3]
            save_format = save_format_by_ext.get(ext, 'PNG')
            group_targets = target_tiles_for_source_bitmap_group(images.keys(), expand=True)
            if not group_targets:
                continue
            emit_progress(progress_callback, f"Bitmapa {key[2] or key[3]}: {len(images)} źródeł -> {len(group_targets)} tile'i", 0, len(group_targets))
            inv_angle = math.radians(-core.position_math_angle_deg(settings))
            cos_inv = math.cos(inv_angle)
            sin_inv = math.sin(inv_angle)
            for image_i, target in enumerate(group_targets, start=1):
                progress_tick(progress_callback, f'Bitmapa {key[2] or key[3]}: {target.filename()}', image_i, len(group_targets), every=max(1, len(group_targets) // 50))
                out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                pix_out = out.load()
                for py in range(height):
                    local_y = core.texture_pixel_y_to_local_y(py, height, settings.tile_size)
                    global_y = target.y * settings.tile_size + local_y
                    for px in range(width):
                        local_x = (px + 0.5) / width * settings.tile_size
                        global_x = target.x * settings.tile_size + local_x
                        dx = global_x - settings.pivot_x
                        dy = global_y - settings.pivot_y
                        src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
                        src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
                        x_candidates = source_candidates_for_absolute_axis(src_x, settings.tile_size)
                        y_candidates = source_candidates_for_absolute_axis(src_y, settings.tile_size)
                        pixel = (0, 0, 0, 0)
                        found = False
                        for sx, local_src_x in x_candidates:
                            if found:
                                break
                            for sy, local_src_y in y_candidates:
                                source_coord = core.TileCoord(sx, sy)
                                if source_coord not in selected_set:
                                    continue
                                img = images.get(source_coord)
                                if img is None:
                                    continue
                                ix = int(local_src_x / settings.tile_size * width)
                                iy = int((settings.tile_size - local_src_y) / settings.tile_size * height)
                                if 0 <= ix < width and 0 <= iy < height:
                                    pixel = img.getpixel((ix, iy))
                                    found = True
                                    break
                        pix_out[px, py] = pixel
                buffer = BytesIO()
                out.save(buffer, format=save_format)
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                written_image_outputs += 1
        except Exception as exc:
            stats.bitmap_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się obrócić grupy obrazów {key}: {exc}')
    stats.bitmap_files_written = written_image_outputs
    return outputs

def _v62_rotation_terms(settings: core.RotateSettings):
    angle = math.radians(core.position_math_angle_deg(settings))
    return (math.cos(angle), math.sin(angle))

def _v62_scatter_offsets(scale: float) -> range:
    k = max(1, int(round(float(scale))))
    k = min(k, 8)
    start = -(k // 2)
    return range(start, start + k)

def _v62_parse_dds_sources(per_coord_paths: Dict[core.TileCoord, Path], stats: core.RotationStats, layer_name: str) -> Dict[core.TileCoord, core.DDSA8Image]:
    masks: Dict[core.TileCoord, core.DDSA8Image] = {}
    for coord, p in per_coord_paths.items():
        try:
            mask = core.read_dds_a8(p)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'DDS warstwa {layer_name}: pominięto {p.name}, błąd odczytu: {exc}')
            continue
        if not any(mask.pixels):
            continue
        masks[coord] = mask
    return masks

def _v62_source_mask_to_target_points_numpy(source_coord: core.TileCoord, mask: core.DDSA8Image, settings: core.RotateSettings, cos_a: float, sin_a: float):
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    py, px = np.nonzero(arr > 0)
    if px.size == 0:
        return None
    values = arr[py, px]
    local_x = (px.astype(np.float64) + 0.5) * (settings.tile_size / mask.width)
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        local_y = settings.tile_size - (py.astype(np.float64) + 0.5) * (settings.tile_size / mask.height)
    else:
        local_y = (py.astype(np.float64) + 0.5) * (settings.tile_size / mask.height)
    gx = source_coord.x * settings.tile_size + local_x
    gy = source_coord.y * settings.tile_size + local_y
    dx = gx - settings.pivot_x
    dy = gy - settings.pivot_y
    rgx = settings.pivot_x + dx * cos_a - dy * sin_a
    rgy = settings.pivot_y + dx * sin_a + dy * cos_a
    tx = np.floor(rgx / settings.tile_size).astype(np.int64)
    ty = np.floor(rgy / settings.tile_size).astype(np.int64)
    lx = rgx - tx * settings.tile_size
    ly = rgy - ty * settings.tile_size
    eps = 1e-07
    lx = np.where(np.abs(lx) < eps, 0.0, lx)
    ly = np.where(np.abs(ly) < eps, 0.0, ly)
    return (tx, ty, lx, ly, values)

def _v62_scatter_to_output_numpy(out, local_x, local_y, values, source_w: int, source_h: int, out_w: int, out_h: int, settings: core.RotateSettings) -> None:
    px_f = local_x / settings.tile_size * out_w - 0.5
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        py_f = (settings.tile_size - local_y) / settings.tile_size * out_h - 0.5
    else:
        py_f = local_y / settings.tile_size * out_h - 0.5
    cx = np.rint(px_f).astype(np.int64)
    cy = np.rint(py_f).astype(np.int64)
    oxs = list(_v62_scatter_offsets(out_w / max(1, source_w)))
    oys = list(_v62_scatter_offsets(out_h / max(1, source_h)))
    for oy in oys:
        yy = cy + oy
        vy = (yy >= 0) & (yy < out_h)
        if not bool(vy.any()):
            continue
        for ox in oxs:
            xx = cx + ox
            valid = vy & (xx >= 0) & (xx < out_w)
            if bool(valid.any()):
                np.maximum.at(out, (yy[valid], xx[valid]), values[valid])

def _v62_build_dds_outputs_scatter_numpy(output_folder: Path, key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings, stats: core.RotationStats, layer_name: str, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    cos_a, sin_a = _v62_rotation_terms(settings)
    contributions: Dict[core.TileCoord, list] = {}
    size_by_target: Dict[core.TileCoord, Tuple[int, int]] = {}
    template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
    emit_progress(progress_callback, f'DDS {layer_name}: analizuję namalowane piksele źródłowe', 0, len(masks))
    for i, (source_coord, mask) in enumerate(sorted(masks.items(), key=lambda it: (it[0].x, it[0].y)), start=1):
        progress_tick(progress_callback, f'DDS {layer_name}: źródło {source_coord.filename()}', i, len(masks), every=max(1, len(masks) // 100))
        data = _v62_source_mask_to_target_points_numpy(source_coord, mask, settings, cos_a, sin_a)
        if data is None:
            continue
        tx, ty, lx, ly, vals = data
        pairs = np.stack((tx, ty), axis=1)
        unique_pairs = np.unique(pairs, axis=0)
        for ux, uy in unique_pairs:
            target = core.TileCoord(int(ux), int(uy))
            if target not in target_lookup:
                continue
            sel = (tx == ux) & (ty == uy)
            if not bool(sel.any()):
                continue
            contributions.setdefault(target, []).append((mask.width, mask.height, lx[sel], ly[sel], vals[sel], mask))
            old = size_by_target.get(target)
            if old is None or mask.width * mask.height > old[0] * old[1]:
                size_by_target[target] = (mask.width, mask.height)
                template_by_target[target] = mask
    if not contributions:
        return outputs
    targets = sorted(contributions, key=lambda c: (c.x, c.y))
    emit_progress(progress_callback, f"DDS {layer_name}: składam wyniki {len(targets)} tile'i", 0, len(targets))
    for ti, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS {layer_name}: zapis maski {target.filename()}', ti, len(targets), every=max(1, len(targets) // 100))
        out_w, out_h = size_by_target[target]
        out = np.zeros((out_h, out_w), dtype=np.uint8)
        for source_w, source_h, lx, ly, vals, _mask in contributions[target]:
            _v62_scatter_to_output_numpy(out, lx, ly, vals, source_w, source_h, out_w, out_h, settings)
        pixels = out.tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.is_non_right_angle(settings.angle_deg) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = _np_close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template_by_target[target], out_w, out_h, pixels)
    return outputs

def _v62_build_dds_outputs_scatter_python(output_folder: Path, key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings, stats: core.RotationStats, layer_name: str, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    cos_a, sin_a = _v62_rotation_terms(settings)
    contributions: Dict[core.TileCoord, list] = {}
    size_by_target: Dict[core.TileCoord, Tuple[int, int]] = {}
    template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
    for i, (source_coord, mask) in enumerate(sorted(masks.items(), key=lambda it: (it[0].x, it[0].y)), start=1):
        progress_tick(progress_callback, f'DDS {layer_name}: źródło {source_coord.filename()}', i, len(masks), every=max(1, len(masks) // 100))
        step_x = settings.tile_size / mask.width
        step_y = settings.tile_size / mask.height
        for py in range(mask.height):
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                local_y = settings.tile_size - (py + 0.5) * step_y
            else:
                local_y = (py + 0.5) * step_y
            gy = source_coord.y * settings.tile_size + local_y
            row_base = py * mask.width
            for px in range(mask.width):
                value = mask.pixels[row_base + px]
                if value <= 0:
                    continue
                local_x = (px + 0.5) * step_x
                gx = source_coord.x * settings.tile_size + local_x
                dx = gx - settings.pivot_x
                dy = gy - settings.pivot_y
                rgx = settings.pivot_x + dx * cos_a - dy * sin_a
                rgy = settings.pivot_y + dx * sin_a + dy * cos_a
                target, lx, ly = global_to_tile_local(rgx, rgy, settings)
                if target not in target_lookup:
                    continue
                contributions.setdefault(target, []).append((mask.width, mask.height, lx, ly, value, mask))
                old = size_by_target.get(target)
                if old is None or mask.width * mask.height > old[0] * old[1]:
                    size_by_target[target] = (mask.width, mask.height)
                    template_by_target[target] = mask
    for target, items in contributions.items():
        out_w, out_h = size_by_target[target]
        out = bytearray(out_w * out_h)
        for source_w, source_h, lx, ly, value, _mask in items:
            px_f = lx / settings.tile_size * out_w - 0.5
            py_f = (settings.tile_size - ly) / settings.tile_size * out_h - 0.5 if getattr(settings, 'terrain_paint_dds_flip_y', False) else ly / settings.tile_size * out_h - 0.5
            cx = int(round(px_f))
            cy = int(round(py_f))
            for oy in _v62_scatter_offsets(out_h / max(1, source_h)):
                yy = cy + oy
                if yy < 0 or yy >= out_h:
                    continue
                for ox in _v62_scatter_offsets(out_w / max(1, source_w)):
                    xx = cx + ox
                    if 0 <= xx < out_w:
                        idx = yy * out_w + xx
                        if value > out[idx]:
                            out[idx] = value
        pixels = bytes(out)
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.is_non_right_angle(settings.angle_deg) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = core.close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if any(pixels):
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template_by_target[target], out_w, out_h, pixels)
    return outputs

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    target_lookup = set(target_coords)
    for key, per_coord_paths in grouped_dds.items():
        layer_name = key[2].strip('.') or 'DDS'
        masks = _v62_parse_dds_sources(per_coord_paths, stats, layer_name)
        if not masks:
            continue
        try:
            sizes = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes) > 1:
                stats.warnings.append(f'Warstwa DDS {layer_name}: różne rozmiary źródłowe ' + ', '.join((f'{w}x{h}' for w, h in sizes[:8])) + ('...' if len(sizes) > 8 else '') + '. przenosi realne piksele i dobiera rozmiar wyniku per tile.')
            if np is not None:
                layer_outputs = _v62_build_dds_outputs_scatter_numpy(output_folder, key, masks, target_lookup, settings, stats, layer_name, progress_callback)
            else:
                stats.warnings.append('NumPy niedostępne — DDS liczone wolniejszym, ale stabilnym trybem Python scatter.')
                layer_outputs = _v62_build_dds_outputs_scatter_python(output_folder, key, masks, target_lookup, settings, stats, layer_name, progress_callback)
            outputs.update(layer_outputs)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić warstwy DDS {layer_name}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if grouped_images:
        if core.Image is None:
            stats.bitmap_files_skipped += image_input_count
            stats.warnings.append('Znaleziono zwykłe obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — pominięto je. Maski DDS A8 zostały obsłużone niezależnie.')
        else:
            save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
            selected_set = set(selected_coords)
            written = 0
            for key, per_coord_paths in grouped_images.items():
                try:
                    images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
                    if not images:
                        continue
                    first_image = next(iter(images.values()))
                    width, height = first_image.size
                    ext = key[3]
                    save_format = save_format_by_ext.get(ext, 'PNG')
                    coords = set()
                    for source_coord in images:
                        coords.update(rotated_footprint_tile_coords_global(source_coord, settings))
                    group_targets = sorted(coords & target_lookup, key=lambda c: (c.x, c.y))
                    inv_angle = math.radians(-core.position_math_angle_deg(settings))
                    cos_inv = math.cos(inv_angle)
                    sin_inv = math.sin(inv_angle)
                    for target in group_targets:
                        out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                        pix_out = out.load()
                        for py in range(height):
                            local_y = core.texture_pixel_y_to_local_y(py, height, settings.tile_size)
                            global_y = target.y * settings.tile_size + local_y
                            for px in range(width):
                                local_x = (px + 0.5) / width * settings.tile_size
                                global_x = target.x * settings.tile_size + local_x
                                dx = global_x - settings.pivot_x
                                dy = global_y - settings.pivot_y
                                src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
                                src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
                                x_candidates = source_candidates_for_absolute_axis(src_x, settings.tile_size)
                                y_candidates = source_candidates_for_absolute_axis(src_y, settings.tile_size)
                                pixel = (0, 0, 0, 0)
                                found = False
                                for sx, local_src_x in x_candidates:
                                    if found:
                                        break
                                    for sy, local_src_y in y_candidates:
                                        source_coord = core.TileCoord(sx, sy)
                                        if source_coord not in selected_set:
                                            continue
                                        img = images.get(source_coord)
                                        if img is None:
                                            continue
                                        ix = int(local_src_x / settings.tile_size * width)
                                        iy = int((settings.tile_size - local_src_y) / settings.tile_size * height)
                                        if 0 <= ix < width and 0 <= iy < height:
                                            pixel = img.getpixel((ix, iy))
                                            found = True
                                            break
                                pix_out[px, py] = pixel
                        buffer = BytesIO()
                        if save_format == 'JPEG':
                            out.convert('RGB').save(buffer, format=save_format)
                        else:
                            out.save(buffer, format=save_format)
                        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                        written += 1
                except Exception as exc:
                    stats.bitmap_files_skipped += len(per_coord_paths)
                    stats.warnings.append(f'Nie udało się obrócić grupy zwykłych bitmap {key}: {exc}')
            stats.bitmap_files_written = written
    return outputs

def _v62_expand_target_set(coords: set[core.TileCoord], enabled: bool) -> set[core.TileCoord]:
    if not enabled:
        return set(coords)
    expanded = set(coords)
    for c in list(coords):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                expanded.add(core.TileCoord(c.x + dx, c.y + dy))
    return expanded

def _v62_target_size_map_for_dds(masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings) -> tuple[Dict[core.TileCoord, tuple[int, int]], Dict[core.TileCoord, core.DDSA8Image], Dict[core.TileCoord, set[core.TileCoord]]]:
    size_by_target: Dict[core.TileCoord, tuple[int, int]] = {}
    template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
    sources_by_target: Dict[core.TileCoord, set[core.TileCoord]] = {}
    expand = core.is_non_right_angle(settings.angle_deg)
    for src_coord, mask in masks.items():
        footprint = set(rotated_footprint_tile_coords_global(src_coord, settings))
        footprint = _v62_expand_target_set(footprint, expand)
        footprint &= target_lookup
        for target in footprint:
            sources_by_target.setdefault(target, set()).add(src_coord)
            old_size = size_by_target.get(target)
            new_size = (mask.width, mask.height)
            if old_size is None or (new_size[0] * new_size[1], new_size[0], new_size[1]) > (old_size[0] * old_size[1], old_size[0], old_size[1]):
                size_by_target[target] = new_size
                template_by_target[target] = mask
    return (size_by_target, template_by_target, sources_by_target)

def _v62_project_one_dds_mask_numpy(src_coord: core.TileCoord, mask: core.DDSA8Image, out_arrays: Dict[core.TileCoord, object], size_by_target: Dict[core.TileCoord, tuple[int, int]], template_by_target: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings, cos_a: float, sin_a: float) -> None:
    if np is None:
        _v62_project_one_dds_mask_python(src_coord, mask, out_arrays, size_by_target, template_by_target, target_lookup, settings, cos_a, sin_a)
        return
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    ys, xs = np.nonzero(arr > 0)
    if xs.size == 0:
        return
    values = arr[ys, xs]
    local_x = (xs.astype(np.float64) + 0.5) / float(mask.width) * settings.tile_size
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        local_y = settings.tile_size - (ys.astype(np.float64) + 0.5) / float(mask.height) * settings.tile_size
    else:
        local_y = (ys.astype(np.float64) + 0.5) / float(mask.height) * settings.tile_size
    global_x = src_coord.x * settings.tile_size + local_x
    global_y = src_coord.y * settings.tile_size + local_y
    dx = global_x - settings.pivot_x
    dy = global_y - settings.pivot_y
    rot_x = settings.pivot_x + dx * cos_a - dy * sin_a
    rot_y = settings.pivot_y + dx * sin_a + dy * cos_a
    tx = np.floor(rot_x / settings.tile_size).astype(np.int64)
    ty = np.floor(rot_y / settings.tile_size).astype(np.int64)
    keys = list(zip(tx.tolist(), ty.tolist()))
    unique_keys = sorted(set(keys))
    non_right = core.is_non_right_angle(settings.angle_deg)
    for kx, ky in unique_keys:
        target = core.TileCoord(int(kx), int(ky))
        if target not in target_lookup:
            continue
        if target not in size_by_target:
            size_by_target[target] = (mask.width, mask.height)
            template_by_target[target] = mask
        out_w, out_h = size_by_target[target]
        if target not in out_arrays:
            out_arrays[target] = np.zeros((out_h, out_w), dtype=np.uint8)
        idx = np.fromiter((i for i, key in enumerate(keys) if key == (kx, ky)), dtype=np.int64)
        if idx.size == 0:
            continue
        loc_x = rot_x[idx] - target.x * settings.tile_size
        loc_y = rot_y[idx] - target.y * settings.tile_size
        px = np.rint(loc_x / settings.tile_size * out_w - 0.5).astype(np.int64)
        if getattr(settings, 'terrain_paint_dds_flip_y', False):
            py = np.rint((settings.tile_size - loc_y) / settings.tile_size * out_h - 0.5).astype(np.int64)
        else:
            py = np.rint(loc_y / settings.tile_size * out_h - 0.5).astype(np.int64)
        valid = (px >= 0) & (py >= 0) & (px < out_w) & (py < out_h)
        if not bool(valid.any()):
            continue
        px = px[valid]
        py = py[valid]
        vals = values[idx][valid]
        scale_x = out_w / max(1, mask.width)
        scale_y = out_h / max(1, mask.height)
        rx = max(0, int(round(scale_x / 2.0)))
        ry = max(0, int(round(scale_y / 2.0)))
        if non_right and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            rx = max(rx, 1)
            ry = max(ry, 1)
        rx = min(rx, 2)
        ry = min(ry, 2)
        out = out_arrays[target]
        for oy in range(-ry, ry + 1):
            yy = py + oy
            vyy = (yy >= 0) & (yy < out_h)
            if not bool(vyy.any()):
                continue
            for ox in range(-rx, rx + 1):
                xx = px + ox
                ok = vyy & (xx >= 0) & (xx < out_w)
                if not bool(ok.any()):
                    continue
                np.maximum.at(out, (yy[ok], xx[ok]), vals[ok])

def _v62_project_one_dds_mask_python(src_coord: core.TileCoord, mask: core.DDSA8Image, out_arrays: Dict[core.TileCoord, bytearray], size_by_target: Dict[core.TileCoord, tuple[int, int]], template_by_target: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings, cos_a: float, sin_a: float) -> None:
    non_right = core.is_non_right_angle(settings.angle_deg)
    for py_src in range(mask.height):
        base = py_src * mask.width
        for px_src in range(mask.width):
            value = mask.pixels[base + px_src]
            if value <= 0:
                continue
            local_x = (px_src + 0.5) / mask.width * settings.tile_size
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                local_y = settings.tile_size - (py_src + 0.5) / mask.height * settings.tile_size
            else:
                local_y = (py_src + 0.5) / mask.height * settings.tile_size
            gx = src_coord.x * settings.tile_size + local_x
            gy = src_coord.y * settings.tile_size + local_y
            dx = gx - settings.pivot_x
            dy = gy - settings.pivot_y
            rx_m = settings.pivot_x + dx * cos_a - dy * sin_a
            ry_m = settings.pivot_y + dx * sin_a + dy * cos_a
            tx = math.floor(rx_m / settings.tile_size)
            ty = math.floor(ry_m / settings.tile_size)
            target = core.TileCoord(int(tx), int(ty))
            if target not in target_lookup:
                continue
            if target not in size_by_target:
                size_by_target[target] = (mask.width, mask.height)
                template_by_target[target] = mask
            out_w, out_h = size_by_target[target]
            if target not in out_arrays:
                out_arrays[target] = bytearray(out_w * out_h)
            out = out_arrays[target]
            loc_x = rx_m - target.x * settings.tile_size
            loc_y = ry_m - target.y * settings.tile_size
            out_px = int(round(loc_x / settings.tile_size * out_w - 0.5))
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                out_py = int(round((settings.tile_size - loc_y) / settings.tile_size * out_h - 0.5))
            else:
                out_py = int(round(loc_y / settings.tile_size * out_h - 0.5))
            scale_x = out_w / max(1, mask.width)
            scale_y = out_h / max(1, mask.height)
            rad_x = max(0, int(round(scale_x / 2.0)))
            rad_y = max(0, int(round(scale_y / 2.0)))
            if non_right and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                rad_x = max(rad_x, 1)
                rad_y = max(rad_y, 1)
            rad_x = min(rad_x, 2)
            rad_y = min(rad_y, 2)
            for oy in range(-rad_y, rad_y + 1):
                yy = out_py + oy
                if yy < 0 or yy >= out_h:
                    continue
                for ox in range(-rad_x, rad_x + 1):
                    xx = out_px + ox
                    if 0 <= xx < out_w:
                        idx = yy * out_w + xx
                        if value > out[idx]:
                            out[idx] = value

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    selected_set = set(selected_coords)
    target_lookup = set(target_coords)
    target_sorted = sorted(target_lookup, key=lambda c: (c.x, c.y))
    angle = math.radians(core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    for key, per_coord_paths in grouped_dds.items():
        try:
            masks: Dict[core.TileCoord, core.DDSA8Image] = {}
            for coord, path in per_coord_paths.items():
                mask = core.read_dds_a8(path)
                if any(mask.pixels):
                    masks[coord] = mask
            if not masks:
                continue
            layer_name = key[2].strip('.') or 'DDS'
            sizes_preview = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes_preview) > 1:
                stats.warnings.append(f'Warstwa DDS {layer_name}: różne rozmiary masek: ' + ', '.join((f'{w}x{h}' for w, h in sizes_preview[:8])) + ('...' if len(sizes_preview) > 8 else '') + '. przenosi realnie namalowane piksele bez pomijania rozmiarów.')
            size_by_target, template_by_target, _sources_by_target = _v62_target_size_map_for_dds(masks, target_lookup, settings)
            out_arrays: Dict[core.TileCoord, object] = {}
            emit_progress(progress_callback, f'DDS STRICT {layer_name}: {len(masks)} źródeł', 0, len(masks))
            for idx, (src_coord, mask) in enumerate(sorted(masks.items(), key=lambda item: (item[0].x, item[0].y)), start=1):
                progress_tick(progress_callback, f'DDS STRICT {layer_name}: źródło {src_coord.filename()}', idx, len(masks), every=max(1, len(masks) // 100))
                _v62_project_one_dds_mask_numpy(src_coord, mask, out_arrays, size_by_target, template_by_target, target_lookup, settings, cos_a, sin_a)
            for target in sorted(out_arrays, key=lambda c: (c.x, c.y)):
                out_w, out_h = size_by_target[target]
                arr = out_arrays[target]
                if np is not None and hasattr(arr, 'tobytes'):
                    pixels = arr.tobytes()
                else:
                    pixels = bytes(arr)
                if getattr(settings, 'terrain_paint_dds_binary_output', True):
                    pixels = core.binarize_dds_a8_mask(pixels)
                if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                    if np is not None:
                        pixels = _np_close_tiny_dds_mask_gaps(pixels, out_w, out_h)
                    else:
                        pixels = core.close_tiny_dds_mask_gaps(pixels, out_w, out_h)
                if not any(pixels):
                    continue
                template = template_by_target.get(target) or next(iter(masks.values()))
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy masek DDS {key}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if not grouped_images:
        stats.bitmap_files_written = 0
        return outputs
    if core.Image is None:
        stats.bitmap_files_skipped += image_input_count
        stats.warnings.append('Znaleziono obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 zostały obsłużone osobno.')
        return outputs

    def target_tiles_for_images(source_coords: Iterable[core.TileCoord]) -> List[core.TileCoord]:
        coords: set[core.TileCoord] = set()
        for source_coord in source_coords:
            coords.update(rotated_footprint_tile_coords_global(source_coord, settings))
        if core.is_non_right_angle(settings.angle_deg):
            coords = _v62_expand_target_set(coords, True)
        coords &= target_lookup
        return sorted(coords, key=lambda c: (c.x, c.y))
    save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
    written_image_outputs = 0
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    for key, per_coord_paths in grouped_images.items():
        try:
            images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
            if not images:
                continue
            first_image = next(iter(images.values()))
            width, height = first_image.size
            ext = key[3]
            save_format = save_format_by_ext.get(ext, 'PNG')
            group_targets = target_tiles_for_images(images.keys())
            if not group_targets:
                continue
            emit_progress(progress_callback, f"Bitmapa {key[2] or key[3]}: {len(images)} źródeł -> {len(group_targets)} tile'i", 0, len(group_targets))
            for image_i, target in enumerate(group_targets, start=1):
                progress_tick(progress_callback, f'Bitmapa {key[2] or key[3]}: {target.filename()}', image_i, len(group_targets), every=max(1, len(group_targets) // 50))
                out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                pix_out = out.load()
                for py in range(height):
                    local_y = core.texture_pixel_y_to_local_y(py, height, settings.tile_size)
                    global_y = target.y * settings.tile_size + local_y
                    for px in range(width):
                        local_x = (px + 0.5) / width * settings.tile_size
                        global_x = target.x * settings.tile_size + local_x
                        dx = global_x - settings.pivot_x
                        dy = global_y - settings.pivot_y
                        src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
                        src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
                        x_candidates = source_candidates_for_absolute_axis(src_x, settings.tile_size)
                        y_candidates = source_candidates_for_absolute_axis(src_y, settings.tile_size)
                        pixel = (0, 0, 0, 0)
                        found = False
                        for sx, local_src_x in x_candidates:
                            if found:
                                break
                            for sy, local_src_y in y_candidates:
                                source_coord = core.TileCoord(sx, sy)
                                if source_coord not in selected_set:
                                    continue
                                img = images.get(source_coord)
                                if img is None:
                                    continue
                                ix = int(local_src_x / settings.tile_size * width)
                                iy = int((settings.tile_size - local_src_y) / settings.tile_size * height)
                                if 0 <= ix < width and 0 <= iy < height:
                                    pixel = img.getpixel((ix, iy))
                                    found = True
                                    break
                        pix_out[px, py] = pixel
                buffer = BytesIO()
                out.save(buffer, format=save_format)
                outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                written_image_outputs += 1
        except Exception as exc:
            stats.bitmap_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się obrócić grupy obrazów {key}: {exc}')
    stats.bitmap_files_written = written_image_outputs
    return outputs

def main() -> int:
    prepare_windows_app_identity()
    app = RotatorKafliV5App()
    app.mainloop()
    return 0
build_multi_rotated_bitmap_outputs_v61_inverse = build_multi_rotated_bitmap_outputs

def _np_source_mask_points(mask: core.DDSA8Image):
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    ys, xs = np.nonzero(arr > 0)
    if xs.size == 0:
        return (None, None, None)
    values = arr[ys, xs]
    return (xs.astype(np.float64), ys.astype(np.float64), values.astype(np.uint8))

def _source_locked_plan_dds_targets(masks: Dict[core.TileCoord, core.DDSA8Image], settings: core.RotateSettings, cos_a: float, sin_a: float, allowed_targets: set[core.TileCoord]):
    sources_for_target: Dict[core.TileCoord, set[core.TileCoord]] = {}
    transformed_cache = {}
    for source_coord, mask in masks.items():
        px, py, values = _np_source_mask_points(mask)
        if px is None:
            continue
        local_x = (px + 0.5) / mask.width * settings.tile_size
        if getattr(settings, 'terrain_paint_dds_flip_y', False):
            local_y = settings.tile_size - (py + 0.5) / mask.height * settings.tile_size
        else:
            local_y = (py + 0.5) / mask.height * settings.tile_size
        global_x = source_coord.x * settings.tile_size + local_x
        global_y = source_coord.y * settings.tile_size + local_y
        dx = global_x - settings.pivot_x
        dy = global_y - settings.pivot_y
        new_x = settings.pivot_x + dx * cos_a - dy * sin_a
        new_y = settings.pivot_y + dx * sin_a + dy * cos_a
        tile_x = np.floor(new_x / settings.tile_size).astype(np.int64)
        tile_y = np.floor(new_y / settings.tile_size).astype(np.int64)
        local_out_x = new_x - tile_x * settings.tile_size
        local_out_y = new_y - tile_y * settings.tile_size
        eps = 1e-07
        hit_right = local_out_x >= settings.tile_size - eps
        if bool(hit_right.any()):
            tile_x[hit_right] += 1
            local_out_x[hit_right] = 0.0
        hit_top = local_out_y >= settings.tile_size - eps
        if bool(hit_top.any()):
            tile_y[hit_top] += 1
            local_out_y[hit_top] = 0.0
        local_out_x = np.clip(local_out_x, 0.0, settings.tile_size)
        local_out_y = np.clip(local_out_y, 0.0, settings.tile_size)
        transformed_cache[source_coord] = (tile_x, tile_y, local_out_x, local_out_y, values)
        for tx, ty in set(zip(tile_x.tolist(), tile_y.tolist())):
            coord = core.TileCoord(int(tx), int(ty))
            if coord in allowed_targets:
                sources_for_target.setdefault(coord, set()).add(source_coord)
    return (sources_for_target, transformed_cache)

def _source_locked_scatter_one_layer(key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_set_lookup: set[core.TileCoord], output_folder: Path, settings: core.RotateSettings, progress_callback: ProgressCallback, stats: core.RotationStats) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not masks:
        return outputs
    angle = math.radians(core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    sources_for_target, transformed_cache = _source_locked_plan_dds_targets(masks, settings, cos_a, sin_a, target_set_lookup)
    if not sources_for_target:
        return outputs
    output_size_by_target: Dict[core.TileCoord, Tuple[int, int]] = {}
    template_by_target: Dict[core.TileCoord, core.DDSA8Image] = {}
    for target, source_set in sources_for_target.items():
        best = max((masks[s] for s in source_set if s in masks), key=lambda m: (m.width * m.height, m.width, m.height))
        output_size_by_target[target] = (best.width, best.height)
        template_by_target[target] = best
    out_by_target: Dict[core.TileCoord, np.ndarray] = {target: np.zeros((h, w), dtype=np.uint8) for target, (w, h) in output_size_by_target.items()}
    layer_name = key[2].strip('.') or 'DDS'
    emit_progress(progress_callback, f"DDS {layer_name}: {len(masks)} źródeł -> {len(out_by_target)} tile'i", 0, len(out_by_target))
    for idx, (source_coord, cached) in enumerate(transformed_cache.items(), start=1):
        progress_tick(progress_callback, f'DDS {layer_name}: źródło {source_coord.filename()}', idx, len(transformed_cache), every=max(1, len(transformed_cache) // 100))
        tile_x, tile_y, local_x, local_y, values = cached
        unique_targets = set(zip(tile_x.tolist(), tile_y.tolist()))
        for tx, ty in unique_targets:
            target = core.TileCoord(int(tx), int(ty))
            arr = out_by_target.get(target)
            if arr is None:
                continue
            out_h, out_w = arr.shape
            sel = (tile_x == tx) & (tile_y == ty)
            if not bool(sel.any()):
                continue
            lx = local_x[sel]
            ly = local_y[sel]
            vals = values[sel]
            px_f = lx / settings.tile_size * out_w - 0.5
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                py_f = (settings.tile_size - ly) / settings.tile_size * out_h - 0.5
            else:
                py_f = ly / settings.tile_size * out_h - 0.5
            px_i = np.rint(px_f).astype(np.int64)
            py_i = np.rint(py_f).astype(np.int64)
            valid = (px_i >= 0) & (px_i < out_w) & (py_i >= 0) & (py_i < out_h)
            if not bool(valid.any()):
                continue
            px_i = px_i[valid]
            py_i = py_i[valid]
            vals = vals[valid]
            np.maximum.at(arr, (py_i, px_i), vals)
            if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_conservative_sampling', True):
                frac_x = np.abs(px_f[valid] - px_i)
                frac_y = np.abs(py_f[valid] - py_i)
                for dxn, dyn, cond in ((-1, 0, frac_x > 0.43), (1, 0, frac_x > 0.43), (0, -1, frac_y > 0.43), (0, 1, frac_y > 0.43)):
                    if not bool(cond.any()):
                        continue
                    xx = px_i[cond] + dxn
                    yy = py_i[cond] + dyn
                    ok = (xx >= 0) & (xx < out_w) & (yy >= 0) & (yy < out_h)
                    if bool(ok.any()):
                        np.maximum.at(arr, (yy[ok], xx[ok]), vals[cond][ok])
    if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_conservative_sampling', True):
        by_size: Dict[Tuple[int, int], Dict[core.TileCoord, bytearray]] = {}
        for target, arr in out_by_target.items():
            h, w = arr.shape
            by_size.setdefault((w, h), {})[target] = bytearray(arr.tobytes())
        for (w, h), subset in by_size.items():
            core.bleed_dds_edges_between_tiles(subset, w, h)
            _seal_paint_seams(subset, w, h, radius=2)
        for target, arr in list(out_by_target.items()):
            h, w = arr.shape
            subset = by_size.get((w, h))
            if subset and target in subset:
                out_by_target[target] = np.frombuffer(bytes(subset[target]), dtype=np.uint8).reshape((h, w)).copy()
    for target, arr in out_by_target.items():
        h, w = arr.shape
        pixels = arr.tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = _np_close_tiny_dds_mask_gaps(pixels, w, h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template_by_target[target], w, h, pixels)
    return outputs

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    if np is None:
        stats.warnings.append('NumPy niedostępne — DDS-y liczone wolniejszym trybem zgodności. Instalacja NumPy mocno przyspiesza pełne mapy.')
        return build_multi_rotated_bitmap_outputs_v61_inverse(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    if not getattr(settings, 'terrain_paint_dds_fast_scatter', True):
        return build_multi_rotated_bitmap_outputs_v61_inverse(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    target_set_lookup = set(target_coords)
    for key, per_coord_paths in grouped_dds.items():
        try:
            masks: Dict[core.TileCoord, core.DDSA8Image] = {}
            for coord, path in per_coord_paths.items():
                mask = core.read_dds_a8(path)
                if any(mask.pixels):
                    masks[coord] = mask
            if not masks:
                continue
            sizes_preview = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes_preview) > 1:
                layer_name = key[2].strip('.') or 'DDS'
                stats.warnings.append(f'Warstwa DDS {layer_name}: różne rozmiary masek: ' + ', '.join((f'{w}x{h}' for w, h in sizes_preview[:8])) + ('...' if len(sizes_preview) > 8 else '') + '. program obraca tylko realnie namalowane piksele.')
            outputs.update(_source_locked_scatter_one_layer(key, masks, target_set_lookup, output_folder, settings, progress_callback, stats))
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy masek DDS {key}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if grouped_images:
        old_dds = dict(grouped_dds)
        if core.Image is None:
            stats.bitmap_files_skipped += image_input_count
            stats.warnings.append('Znaleziono zwykłe obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 są obsługiwane niezależnie.')
        else:
            save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
            written_image_outputs = 0
            for key, per_coord_paths in grouped_images.items():
                try:
                    images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
                    if not images:
                        continue
                    first_image = next(iter(images.values()))
                    width, height = first_image.size
                    source_targets = set()
                    for source_coord in images:
                        source_targets.update(rotated_footprint_tile_coords_global(source_coord, settings))
                    group_targets = sorted(source_targets & target_set_lookup, key=lambda c: (c.x, c.y))
                    if not group_targets:
                        continue
                    inv_angle = math.radians(-core.position_math_angle_deg(settings))
                    cos_inv = math.cos(inv_angle)
                    sin_inv = math.sin(inv_angle)
                    for target in group_targets:
                        out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                        px_step = settings.tile_size / width
                        py_step = settings.tile_size / height
                        for py in range(height):
                            global_y = target.y * settings.tile_size + (settings.tile_size - (py + 0.5) * py_step)
                            global_x0 = target.x * settings.tile_size + 0.5 * px_step
                            dx0 = global_x0 - settings.pivot_x
                            dy0 = global_y - settings.pivot_y
                            src_x = settings.pivot_x + dx0 * cos_inv - dy0 * sin_inv
                            src_y = settings.pivot_y + dx0 * sin_inv + dy0 * cos_inv
                            for px in range(width):
                                src_tile_x = math.floor(src_x / settings.tile_size)
                                src_tile_y = math.floor(src_y / settings.tile_size)
                                img = images.get(core.TileCoord(int(src_tile_x), int(src_tile_y)))
                                if img is not None:
                                    local_x = src_x - src_tile_x * settings.tile_size
                                    local_y = src_y - src_tile_y * settings.tile_size
                                    if -core.EPSILON <= local_x <= settings.tile_size + core.EPSILON and -core.EPSILON <= local_y <= settings.tile_size + core.EPSILON:
                                        src_px = min(max(local_x, 0.0), settings.tile_size) / settings.tile_size * width - 0.5
                                        src_py = (settings.tile_size - min(max(local_y, 0.0), settings.tile_size)) / settings.tile_size * height - 0.5
                                        out.putpixel((px, py), core.sample_image_bilinear(img, src_px, src_py))
                                src_x += px_step * cos_inv
                                src_y += px_step * sin_inv
                        if out.getbbox():
                            ext = key[3]
                            fmt = save_format_by_ext.get(ext, 'PNG')
                            buffer = BytesIO()
                            out.save(buffer, format=fmt)
                            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                            written_image_outputs += 1
                except Exception as exc:
                    stats.bitmap_files_skipped += len(per_coord_paths)
                    stats.warnings.append(f'Nie udało się obrócić grupy bitmap {key}: {exc}')
            stats.bitmap_files_written = written_image_outputs
    else:
        stats.bitmap_files_written = 0
    return outputs
build_multi_rotated_bitmap_outputs_v64_source_lock = build_multi_rotated_bitmap_outputs

def _v65_np_bilinear_mask(mask_array, px, py):
    np = NP
    h, w = mask_array.shape
    out = np.zeros(px.shape, dtype=np.float32)
    if w <= 0 or h <= 0:
        return out
    valid = (px >= -0.5) & (py >= -0.5) & (px <= w - 0.5) & (py <= h - 0.5)
    if not bool(valid.any()):
        return out
    x = np.clip(px, 0.0, w - 1.0)
    y = np.clip(py, 0.0, h - 1.0)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, w - 1)
    y1 = np.minimum(y0 + 1, h - 1)
    tx = x - x0
    ty = y - y0
    p00 = mask_array[y0, x0].astype(np.float32)
    p10 = mask_array[y0, x1].astype(np.float32)
    p01 = mask_array[y1, x0].astype(np.float32)
    p11 = mask_array[y1, x1].astype(np.float32)
    vals = (p00 * (1.0 - tx) + p10 * tx) * (1.0 - ty) + (p01 * (1.0 - tx) + p11 * tx) * ty
    out[valid] = vals[valid]
    return out

def _v65_sample_mask_conservative(mask_array, px, py, settings: core.RotateSettings):
    np = NP
    value = _v65_np_bilinear_mask(mask_array, px, py)
    if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_conservative_sampling', True):
        for ox, oy in ((-0.28, 0.0), (0.28, 0.0), (0.0, -0.28), (0.0, 0.28)):
            value = np.maximum(value, _v65_np_bilinear_mask(mask_array, px + ox, py + oy))
    return value

def _v65_candidates_for_layer(masks: Dict[core.TileCoord, core.DDSA8Image], settings: core.RotateSettings, allowed_targets: set[core.TileCoord]):
    result: Dict[core.TileCoord, set[core.TileCoord]] = {}
    for source_coord in masks:
        try:
            footprint = rotated_footprint_tile_coords_global(source_coord, settings)
        except Exception:
            footprint = []
        for target in footprint:
            if target in allowed_targets:
                result.setdefault(target, set()).add(source_coord)
    return result

def _v65_build_dds_layer_inverse_mosaic(key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_set_lookup: set[core.TileCoord], output_folder: Path, settings: core.RotateSettings, progress_callback: ProgressCallback, stats: core.RotationStats) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    np = NP
    if not masks or np is None:
        return outputs
    target_sources = _v65_candidates_for_layer(masks, settings, target_set_lookup)
    if not target_sources:
        return outputs
    layer_name = key[2].strip('.') or 'DDS'
    target_items = sorted(target_sources.items(), key=lambda item: (item[0].x, item[0].y))
    emit_progress(progress_callback, f"DDS {layer_name}: {len(masks)} źródeł -> {len(target_items)} tile'i", 0, len(target_items))
    arr_cache = {coord: np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width)) for coord, mask in masks.items()}
    angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(angle)
    sin_inv = math.sin(angle)
    for target_i, (target, source_set) in enumerate(target_items, start=1):
        progress_tick(progress_callback, f'DDS {layer_name}: {target.filename()}', target_i, len(target_items), every=max(1, len(target_items) // 120))
        valid_sources = [coord for coord in source_set if coord in masks]
        if not valid_sources:
            continue
        template = max((masks[coord] for coord in valid_sources), key=lambda m: (m.width * m.height, m.width, m.height))
        out_w, out_h = (template.width, template.height)
        yy, xx = np.indices((out_h, out_w), dtype=np.float64)
        local_x = (xx + 0.5) / out_w * settings.tile_size
        if getattr(settings, 'terrain_paint_dds_flip_y', False):
            local_y = settings.tile_size - (yy + 0.5) / out_h * settings.tile_size
        else:
            local_y = (yy + 0.5) / out_h * settings.tile_size
        global_x = target.x * settings.tile_size + local_x
        global_y = target.y * settings.tile_size + local_y
        dx = global_x - settings.pivot_x
        dy = global_y - settings.pivot_y
        src_global_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
        src_global_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
        src_tile_x = np.floor(src_global_x / settings.tile_size).astype(np.int64)
        src_tile_y = np.floor(src_global_y / settings.tile_size).astype(np.int64)
        src_local_x = src_global_x - src_tile_x * settings.tile_size
        src_local_y = src_global_y - src_tile_y * settings.tile_size
        out = np.zeros((out_h, out_w), dtype=np.float32)
        for source_coord in valid_sources:
            sel = (src_tile_x == source_coord.x) & (src_tile_y == source_coord.y)
            if not bool(sel.any()):
                continue
            mask = masks[source_coord]
            arr = arr_cache[source_coord]
            px = src_local_x[sel] / settings.tile_size * mask.width - 0.5
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                py = (settings.tile_size - src_local_y[sel]) / settings.tile_size * mask.height - 0.5
            else:
                py = src_local_y[sel] / settings.tile_size * mask.height - 0.5
            sampled = _v65_sample_mask_conservative(arr, px, py, settings)
            current = out[sel]
            out[sel] = np.maximum(current, sampled)
        pixels = np.clip(np.rint(out), 0, 255).astype(np.uint8).tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            if np is not None:
                pixels = _np_close_tiny_dds_mask_gaps(pixels, out_w, out_h)
            else:
                pixels = core.close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    return outputs

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    if NP is None:
        stats.warnings.append('NumPy niedostępne — DDS-y liczone poprzednim trybem zgodności. Instalacja NumPy jest zalecana dla pełnych map.')
        return build_multi_rotated_bitmap_outputs_v64_source_lock(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    if not settings.rotate_companion_bitmaps:
        return {}
    outputs: Dict[Path, bytes] = {}
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    target_set_lookup = set(target_coords)
    for key, per_coord_paths in grouped_dds.items():
        try:
            masks: Dict[core.TileCoord, core.DDSA8Image] = {}
            for coord, path in per_coord_paths.items():
                mask = core.read_dds_a8(path)
                if any(mask.pixels):
                    masks[coord] = mask
            if not masks:
                continue
            sizes = sorted({(m.width, m.height) for m in masks.values()})
            if len(sizes) > 1:
                layer_name = key[2].strip('.') or 'DDS'
                stats.warnings.append(f'Warstwa DDS {layer_name}: różne rozmiary źródłowe ' + ', '.join((f'{w}x{h}' for w, h in sizes[:8])) + ('...' if len(sizes) > 8 else '') + '. Program próbuje złożyć je bez mieszania odległych kafli.')
            outputs.update(_v65_build_dds_layer_inverse_mosaic(key, masks, target_set_lookup, output_folder, settings, progress_callback, stats))
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić grupy masek DDS {key}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if grouped_images:
        if core.Image is None:
            stats.bitmap_files_skipped += image_input_count
            stats.warnings.append('Znaleziono zwykłe obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 są obsługiwane niezależnie.')
        else:
            save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
            written_image_outputs = 0
            for key, per_coord_paths in grouped_images.items():
                try:
                    images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
                    if not images:
                        continue
                    first_image = next(iter(images.values()))
                    width, height = first_image.size
                    source_targets = set()
                    for source_coord in images:
                        source_targets.update(rotated_footprint_tile_coords_global(source_coord, settings))
                    group_targets = sorted(source_targets & target_set_lookup, key=lambda c: (c.x, c.y))
                    if not group_targets:
                        continue
                    inv_angle = math.radians(-core.position_math_angle_deg(settings))
                    cos_inv = math.cos(inv_angle)
                    sin_inv = math.sin(inv_angle)
                    for target in group_targets:
                        out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                        px_step = settings.tile_size / width
                        py_step = settings.tile_size / height
                        for py in range(height):
                            global_y = target.y * settings.tile_size + (settings.tile_size - (py + 0.5) * py_step)
                            global_x0 = target.x * settings.tile_size + 0.5 * px_step
                            dx0 = global_x0 - settings.pivot_x
                            dy0 = global_y - settings.pivot_y
                            src_x = settings.pivot_x + dx0 * cos_inv - dy0 * sin_inv
                            src_y = settings.pivot_y + dx0 * sin_inv + dy0 * cos_inv
                            for px in range(width):
                                src_tile_x = math.floor(src_x / settings.tile_size)
                                src_tile_y = math.floor(src_y / settings.tile_size)
                                img = images.get(core.TileCoord(int(src_tile_x), int(src_tile_y)))
                                if img is not None:
                                    local_x = src_x - src_tile_x * settings.tile_size
                                    local_y = src_y - src_tile_y * settings.tile_size
                                    if -core.EPSILON <= local_x <= settings.tile_size + core.EPSILON and -core.EPSILON <= local_y <= settings.tile_size + core.EPSILON:
                                        src_px = min(max(local_x, 0.0), settings.tile_size) / settings.tile_size * width - 0.5
                                        src_py = (settings.tile_size - min(max(local_y, 0.0), settings.tile_size)) / settings.tile_size * height - 0.5
                                        out.putpixel((px, py), core.sample_image_bilinear(img, src_px, src_py))
                                src_x += px_step * cos_inv
                                src_y += px_step * sin_inv
                        if out.getbbox():
                            ext = key[3]
                            fmt = save_format_by_ext.get(ext, 'PNG')
                            buffer = BytesIO()
                            out.save(buffer, format=fmt)
                            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                            written_image_outputs += 1
                except Exception as exc:
                    stats.bitmap_files_skipped += len(per_coord_paths)
                    stats.warnings.append(f'Nie udało się obrócić grupy bitmap {key}: {exc}')
            stats.bitmap_files_written = written_image_outputs
    else:
        stats.bitmap_files_written = 0
    stats.warnings.append('Malowanie terenu DDS zostało przeliczone razem z terenem.')
    return outputs

def choose_multi_base_for_target(coord: core.TileCoord, sources: Dict[core.TileCoord, MultiSourceTile], any_input_path: Path, output_folder: Path, template_path: Optional[Path], input_encoding: core.EncodingInfo, settings: core.RotateSettings, stats: core.RotationStats, fallback_line_ending: str) -> Tuple[List[str], core.EncodingInfo, str]:
    if coord in sources:
        source = sources[coord]
        return (list(source.stripped_lines), source.encoding, f'oryginalna baza {coord.filename()} z zachowaniem globalnych warstw groundtex')
    source_coord_for_base = inverse_source_coord_for_output_tile_center(coord, sources, settings)
    if source_coord_for_base is not None:
        source = sources[source_coord_for_base]
        return (list(source.stripped_lines), source.encoding, f'szablon struktury z {source_coord_for_base.filename()} po odwrotnym obrocie; warstwy DDS pozostają globalne')
    if settings.rotate_terrain and sources:
        first = sources[sorted(sources, key=lambda c: (c.x, c.y))[0]]
        stats.warnings.append(f'{coord.filename()}: nie znaleziono dopasowanego szablonu .map; użyto pierwszego źródłowego kafla jako pustej struktury.')
        return (list(first.stripped_lines), first.encoding, 'awaryjny szablon tekstowy z pierwszego wybranego kafla')
    return core.choose_base_for_new_tile(coord, any_input_path, output_folder, template_path, input_encoding, settings, stats, fallback_line_ending)

def _count_global_groundtex_layers(map_folder: Path) -> Optional[int]:
    cfg = map_folder / 'global.cfg'
    if not cfg.exists():
        return None
    try:
        lines, _enc = core.read_map_lines(cfg)
    except Exception:
        try:
            lines = cfg.read_text(encoding='utf-16', errors='ignore').splitlines(True)
        except Exception:
            return None
    return sum((1 for line in lines if line.strip() == '[groundtex]'))
_original_build_multi_report_v65 = build_multi_report

def build_multi_report(plan: core.RotationPlan, settings: core.RotateSettings, saved: bool=False, backups: Optional[Sequence[Path]]=None) -> str:
    report = _original_build_multi_report_v65(plan, settings, saved=saved, backups=backups)
    try:
        layer_count = _count_global_groundtex_layers(Path(plan.input_path))
        if layer_count is not None:
            report += '\n' + f'Globalne warstwy [groundtex] z global.cfg: {layer_count} — numery DDS tile_X_Y.map.N.dds są traktowane jako globalne warstwy mapy.'
    except Exception:
        pass
    return report

def _v65_layer_target_sources(masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings) -> Dict[core.TileCoord, List[core.TileCoord]]:
    by_target: Dict[core.TileCoord, List[core.TileCoord]] = {}
    for source_coord in masks:
        for target in rotated_footprint_tile_coords_global(source_coord, settings):
            if target in target_lookup:
                by_target.setdefault(target, []).append(source_coord)
    return by_target

def _v65_choose_output_dds_size_and_template(source_coords: Sequence[core.TileCoord], masks: Dict[core.TileCoord, core.DDSA8Image]) -> Tuple[int, int, core.DDSA8Image]:
    best_mask: Optional[core.DDSA8Image] = None
    best_area = -1
    for coord in source_coords:
        mask = masks[coord]
        area = mask.width * mask.height
        if area > best_area:
            best_area = area
            best_mask = mask
    if best_mask is None:
        best_mask = next(iter(masks.values()))
    return (best_mask.width, best_mask.height, best_mask)

def _v65_build_dds_outputs_inverse_numpy(output_folder: Path, key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings, stats: core.RotationStats, layer_name: str, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if np is None:
        return outputs
    target_sources = _v65_layer_target_sources(masks, target_lookup, settings)
    if not target_sources:
        return outputs
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = settings.tile_size
    flip_y = getattr(settings, 'terrain_paint_dds_flip_y', False)
    mask_arrays = {coord: np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width)) for coord, mask in masks.items()}
    targets = sorted(target_sources, key=lambda c: (c.x, c.y))
    emit_progress(progress_callback, f"DDS EXACT {layer_name}: inverse sampling {len(targets)} tile'i", 0, len(targets))
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS EXACT {layer_name}: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        sources_for_target = target_sources[target]
        out_w, out_h, template = _v65_choose_output_dds_size_and_template(sources_for_target, masks)
        xs = (np.arange(out_w, dtype=np.float64) + 0.5) * (tile_size / out_w)
        if flip_y:
            ys = tile_size - (np.arange(out_h, dtype=np.float64) + 0.5) * (tile_size / out_h)
        else:
            ys = (np.arange(out_h, dtype=np.float64) + 0.5) * (tile_size / out_h)
        local_x, local_y = np.meshgrid(xs, ys)
        global_x = target.x * tile_size + local_x
        global_y = target.y * tile_size + local_y
        dx = global_x - settings.pivot_x
        dy = global_y - settings.pivot_y
        src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
        src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
        src_tx = np.floor(src_x / tile_size).astype(np.int64)
        src_ty = np.floor(src_y / tile_size).astype(np.int64)
        out = np.zeros((out_h, out_w), dtype=np.float32)
        for source_coord in sources_for_target:
            source_mask = masks[source_coord]
            arr = mask_arrays[source_coord]
            sel = (src_tx == source_coord.x) & (src_ty == source_coord.y)
            if not bool(sel.any()):
                continue
            local_src_x = src_x[sel] - source_coord.x * tile_size
            local_src_y = src_y[sel] - source_coord.y * tile_size
            valid = (local_src_x >= -core.EPSILON) & (local_src_x <= tile_size + core.EPSILON) & (local_src_y >= -core.EPSILON) & (local_src_y <= tile_size + core.EPSILON)
            if not bool(valid.any()):
                continue
            px = np.clip(local_src_x[valid], 0.0, tile_size) / tile_size * source_mask.width - 0.5
            if flip_y:
                py = (tile_size - np.clip(local_src_y[valid], 0.0, tile_size)) / tile_size * source_mask.height - 0.5
            else:
                py = np.clip(local_src_y[valid], 0.0, tile_size) / tile_size * source_mask.height - 0.5
            sampled = _np_sample_mask_for_rotation(arr, px, py, settings)
            current = out[sel]
            current_valid = current[valid]
            current_valid[:] = np.maximum(current_valid, sampled)
            current[valid] = current_valid
            out[sel] = current
        pixels = np.clip(np.rint(out), 0, 255).astype(np.uint8).tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = _np_close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    return outputs

def _v65_build_dds_outputs_inverse_python(output_folder: Path, key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], settings: core.RotateSettings, stats: core.RotationStats, layer_name: str, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    target_sources = _v65_layer_target_sources(masks, target_lookup, settings)
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = settings.tile_size
    flip_y = getattr(settings, 'terrain_paint_dds_flip_y', False)
    targets = sorted(target_sources, key=lambda c: (c.x, c.y))
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS EXACT {layer_name}: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        sources_for_target = target_sources[target]
        out_w, out_h, template = _v65_choose_output_dds_size_and_template(sources_for_target, masks)
        out = bytearray(out_w * out_h)
        for py_out in range(out_h):
            local_y = tile_size - (py_out + 0.5) * (tile_size / out_h) if flip_y else (py_out + 0.5) * (tile_size / out_h)
            for px_out in range(out_w):
                local_x = (px_out + 0.5) * (tile_size / out_w)
                gx = target.x * tile_size + local_x
                gy = target.y * tile_size + local_y
                dx = gx - settings.pivot_x
                dy = gy - settings.pivot_y
                sx = settings.pivot_x + dx * cos_inv - dy * sin_inv
                sy = settings.pivot_y + dx * sin_inv + dy * cos_inv
                sc = core.TileCoord(int(math.floor(sx / tile_size)), int(math.floor(sy / tile_size)))
                mask = masks.get(sc)
                if mask is None:
                    continue
                lsx = sx - sc.x * tile_size
                lsy = sy - sc.y * tile_size
                if lsx < -core.EPSILON or lsy < -core.EPSILON or lsx > tile_size + core.EPSILON or (lsy > tile_size + core.EPSILON):
                    continue
                src_px = min(max(lsx, 0.0), tile_size) / tile_size * mask.width - 0.5
                if flip_y:
                    src_py = (tile_size - min(max(lsy, 0.0), tile_size)) / tile_size * mask.height - 0.5
                else:
                    src_py = min(max(lsy, 0.0), tile_size) / tile_size * mask.height - 0.5
                out[py_out * out_w + px_out] = core.sample_dds_a8_for_rotation(mask.pixels, mask.width, mask.height, src_px, src_py, settings)
        pixels = bytes(out)
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = core.close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if any(pixels):
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    return outputs

def build_multi_rotated_bitmap_outputs_v65_exact(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_input_count = 0
    dds_input_count = 0
    dds_layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_input_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    dds_layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_input_count += 1
    stats.bitmap_inputs_found = image_input_count
    stats.terrain_paint_dds_inputs_found = dds_input_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    target_lookup = set(target_coords)
    for key, per_coord_paths in grouped_dds.items():
        layer_name = key[2].strip('.') or 'DDS'
        masks: Dict[core.TileCoord, core.DDSA8Image] = {}
        for coord, path in per_coord_paths.items():
            try:
                mask = core.read_dds_a8(path)
            except Exception as exc:
                stats.terrain_paint_dds_files_skipped += 1
                stats.warnings.append(f'DDS EXACT {layer_name}: pominięto {path.name}, błąd odczytu: {exc}')
                continue
            if any(mask.pixels):
                masks[coord] = mask
        if not masks:
            continue
        sizes = sorted({(m.width, m.height) for m in masks.values()})
        if len(sizes) > 1:
            stats.warnings.append(f'DDS EXACT {layer_name}: różne rozmiary źródłowe ' + ', '.join((f'{w}x{h}' for w, h in sizes[:8])) + ('...' if len(sizes) > 8 else '') + '. Wynik dobiera rozmiar per tile z faktycznie przecinających źródeł.')
        try:
            if np is not None:
                outputs.update(_v65_build_dds_outputs_inverse_numpy(output_folder, key, masks, target_lookup, settings, stats, layer_name, progress_callback))
            else:
                stats.warnings.append('NumPy niedostępne — DDS EXACT liczone wolniej w Pythonie. Zainstalowany NumPy mocno przyspiesza ten tryb.')
                outputs.update(_v65_build_dds_outputs_inverse_python(output_folder, key, masks, target_lookup, settings, stats, layer_name, progress_callback))
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'Nie udało się obrócić warstwy DDS EXACT {layer_name}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    if grouped_images:
        if core.Image is None:
            stats.bitmap_files_skipped += image_input_count
            stats.warnings.append('Znaleziono zwykłe obrazy tekstur/lightmap, ale Pillow/PIL jest niedostępne — zwykłe bitmapy pominięto. Maski malowania DDS A8 zostały obsłużone trybem EXACT.')
        else:
            save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
            written_image_outputs = 0
            inv_angle = math.radians(-core.position_math_angle_deg(settings))
            cos_inv = math.cos(inv_angle)
            sin_inv = math.sin(inv_angle)
            selected_set = set(selected_coords)
            for key, per_coord_paths in grouped_images.items():
                try:
                    images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
                    if not images:
                        continue
                    first_image = next(iter(images.values()))
                    width, height = first_image.size
                    coords = set()
                    for source_coord in images:
                        coords.update(rotated_footprint_tile_coords_global(source_coord, settings))
                    group_targets = sorted(coords & target_lookup, key=lambda c: (c.x, c.y))
                    for target in group_targets:
                        out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                        pix_out = out.load()
                        for py in range(height):
                            local_y = core.texture_pixel_y_to_local_y(py, height, settings.tile_size)
                            global_y = target.y * settings.tile_size + local_y
                            for px in range(width):
                                local_x = (px + 0.5) / width * settings.tile_size
                                global_x = target.x * settings.tile_size + local_x
                                dx = global_x - settings.pivot_x
                                dy = global_y - settings.pivot_y
                                src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
                                src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
                                src_coord = core.TileCoord(int(math.floor(src_x / settings.tile_size)), int(math.floor(src_y / settings.tile_size)))
                                img = images.get(src_coord)
                                if img is None or src_coord not in selected_set:
                                    continue
                                local_src_x = src_x - src_coord.x * settings.tile_size
                                local_src_y = src_y - src_coord.y * settings.tile_size
                                ix = min(max(local_src_x, 0.0), settings.tile_size) / settings.tile_size * width - 0.5
                                iy = (settings.tile_size - min(max(local_src_y, 0.0), settings.tile_size)) / settings.tile_size * height - 0.5
                                pix_out[px, py] = core.sample_image_bilinear(img, ix, iy)
                        if out.getbbox():
                            buffer = BytesIO()
                            out.save(buffer, format=save_format_by_ext.get(key[3], 'PNG'))
                            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                            written_image_outputs += 1
                except Exception as exc:
                    stats.bitmap_files_skipped += len(per_coord_paths)
                    stats.warnings.append(f'Nie udało się obrócić grupy bitmap {key}: {exc}')
            stats.bitmap_files_written = written_image_outputs
    else:
        stats.bitmap_files_written = 0
    if dds_input_count:
        stats.warnings.append('DDS: użyto dokładnego trybu próbkowania malowania terenu.')
    return outputs
build_multi_rotated_bitmap_outputs_v61_inverse = build_multi_rotated_bitmap_outputs_v65_exact

def parse_global_groundtex_count(map_folder: Path) -> int:
    cfg = Path(map_folder) / 'global.cfg'
    if not cfg.exists():
        return 0
    try:
        lines, _info = core.read_map_lines(cfg)
    except Exception:
        try:
            data = cfg.read_bytes()
            text = data.decode('utf-16', errors='ignore')
            lines = text.splitlines()
        except Exception:
            return 0
    return sum((1 for line in lines if line.strip().lower() == '[groundtex]'))

def choose_multi_base_for_target(coord: core.TileCoord, sources: Dict[core.TileCoord, MultiSourceTile], any_input_path: Path, output_folder: Path, template_path: Optional[Path], input_encoding: core.EncodingInfo, settings: core.RotateSettings, stats: core.RotationStats, fallback_line_ending: str) -> Tuple[List[str], core.EncodingInfo, str]:
    if coord in sources:
        source = sources[coord]
        return (list(source.stripped_lines), source.encoding, f'oryginalny {coord.filename()} po usunięciu ruchomych bloków — globalne [groundtex] bez zmiany bazy')
    return core.choose_base_for_new_tile(coord, any_input_path, output_folder, template_path, input_encoding, settings, stats, fallback_line_ending)
_v65_original_copy_map_support_files_for_multi_plan = copy_map_support_files_for_multi_plan

def _delete_all_terrain_paint_dds_under(root: Path) -> int:
    deleted = 0
    for paint_root in (Path(root), Path(root) / 'texture' / 'map'):
        if not paint_root.exists() or not paint_root.is_dir():
            continue
        for candidate in list(paint_root.glob('tile_*_*.map.*.dds')):
            if core.is_terrain_paint_dds(candidate):
                deleted += _delete_if_exists(candidate)
    return deleted

def copy_map_support_files_for_multi_plan(plan: core.RotationPlan, overwrite_existing: bool, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> tuple[int, int, list[Path]]:
    copied, skipped, backups = _v65_original_copy_map_support_files_for_multi_plan(plan, overwrite_existing=overwrite_existing, stats=stats, progress_callback=progress_callback)
    if getattr(plan, 'is_multi_tile_plan', False) and getattr(plan, 'copy_map_resources', False):
        if getattr(stats, 'terrain_paint_dds_inputs_found', 0) or getattr(plan, 'bitmap_outputs', None):
            emit_progress(progress_callback, 'DDS paint: czyszczę stare maski z kopii mapy...', None, None)
            deleted = _delete_all_terrain_paint_dds_under(plan.output_folder)
            prev = getattr(stats, 'multi_old_source_tile_files_deleted', 0) or 0
            stats.multi_old_source_tile_files_deleted = prev + deleted
            stats.warnings.append(f'Usunięto {deleted} starych masek terrain paint DDS z kopii mapy przed zapisem nowych. To eliminuje pozostałości nieobróconego malowania z texture/map.')
        groundtex_count = parse_global_groundtex_count(Path(plan.input_path))
        if groundtex_count:
            stats.warnings.append(f'global.cfg zawiera {groundtex_count} globalnych warstw [groundtex]; numery tile_X_Y.map.N.dds są traktowane jako globalne indeksy warstw, nie lokalna baza pojedynczego kafla.')
    return (copied, skipped, backups)
build_multi_rotated_bitmap_outputs_v64_source_locked = build_multi_rotated_bitmap_outputs

def _v65_group_companion_bitmaps(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord]):
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_count = 0
    dds_count = 0
    layers = set()
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_count += 1
    return (grouped_images, grouped_dds, image_count, dds_count, layers)

def _v65_read_nonempty_dds_masks(per_coord_paths: Dict[core.TileCoord, Path], stats: core.RotationStats, layer_label: str) -> Dict[core.TileCoord, core.DDSA8Image]:
    masks: Dict[core.TileCoord, core.DDSA8Image] = {}
    for coord, path in per_coord_paths.items():
        try:
            mask = core.read_dds_a8(path)
            if any(mask.pixels):
                masks[coord] = mask
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += 1
            stats.warnings.append(f'DDS {layer_label}: pominięto {path.name}: {exc}')
    return masks

def _v65_targets_for_dds_masks(masks: Dict[core.TileCoord, core.DDSA8Image], settings: core.RotateSettings, allowed_targets: set[core.TileCoord]) -> Dict[core.TileCoord, set[core.TileCoord]]:
    result: Dict[core.TileCoord, set[core.TileCoord]] = {}
    for source_coord in masks:
        for target in rotated_footprint_tile_coords_global(source_coord, settings):
            if target in allowed_targets:
                result.setdefault(target, set()).add(source_coord)
    return result

def _v65_output_size_for_target(target: core.TileCoord, sources_for_target: Dict[core.TileCoord, set[core.TileCoord]], masks: Dict[core.TileCoord, core.DDSA8Image]) -> Tuple[int, int, core.DDSA8Image]:
    source_set = sources_for_target.get(target) or set(masks)
    candidates = [masks[s] for s in source_set if s in masks]
    if not candidates:
        candidates = list(masks.values())
    template = max(candidates, key=lambda m: (m.width * m.height, m.width, m.height))
    return (template.width, template.height, template)

def _v65_inverse_sample_one_dds_layer_numpy(key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if np is None or not masks:
        return outputs
    sources_for_target = _v65_targets_for_dds_masks(masks, settings, target_lookup)
    targets = sorted(sources_for_target, key=lambda c: (c.x, c.y))
    if not targets:
        return outputs
    layer_name = key[2].strip('.') or 'DDS'
    emit_progress(progress_callback, f"DDS EXACT {layer_name}: 0/{len(targets)} tile'i", 0, len(targets))
    source_arrays = {coord: np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width)) for coord, mask in masks.items()}
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = float(settings.tile_size)
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS EXACT {layer_name}: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        out_w, out_h, template = _v65_output_size_for_target(target, sources_for_target, masks)
        xs = (np.arange(out_w, dtype=np.float64) + 0.5) / out_w * tile_size
        if getattr(settings, 'terrain_paint_dds_flip_y', False):
            ys = tile_size - (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
        else:
            ys = (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
        local_x_grid, local_y_grid = np.meshgrid(xs, ys)
        global_x = target.x * tile_size + local_x_grid
        global_y = target.y * tile_size + local_y_grid
        dx = global_x - settings.pivot_x
        dy = global_y - settings.pivot_y
        src_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
        src_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
        src_tile_x = np.floor(src_x / tile_size).astype(np.int64)
        src_tile_y = np.floor(src_y / tile_size).astype(np.int64)
        src_local_x = src_x - src_tile_x * tile_size
        src_local_y = src_y - src_tile_y * tile_size
        out = np.zeros((out_h, out_w), dtype=np.uint8)
        candidate_sources = sources_for_target.get(target, set(masks))
        for source_coord in candidate_sources:
            arr = source_arrays.get(source_coord)
            mask = masks.get(source_coord)
            if arr is None or mask is None:
                continue
            selector = (src_tile_x == source_coord.x) & (src_tile_y == source_coord.y)
            if not bool(selector.any()):
                continue
            lx = np.clip(src_local_x[selector], 0.0, tile_size)
            ly = np.clip(src_local_y[selector], 0.0, tile_size)
            src_px = lx / tile_size * mask.width - 0.5
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                src_py = (tile_size - ly) / tile_size * mask.height - 0.5
            else:
                src_py = ly / tile_size * mask.height - 0.5
            values = _np_sample_mask_for_rotation(arr, src_px, src_py, settings)
            if getattr(settings, 'terrain_paint_dds_binary_output', True):
                values = (values >= 128).astype(np.uint8) * 255
            else:
                values = np.clip(np.rint(values), 0, 255).astype(np.uint8)
            out[selector] = np.maximum(out[selector], values)
        pixels = out.tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = _np_close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    return outputs

def _v65_sample_dds_layer_python(key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    sources_for_target = _v65_targets_for_dds_masks(masks, settings, target_lookup)
    targets = sorted(sources_for_target, key=lambda c: (c.x, c.y))
    if not targets:
        return outputs
    layer_name = key[2].strip('.') or 'DDS'
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = float(settings.tile_size)
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS EXACT fallback {layer_name}: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        out_w, out_h, template = _v65_output_size_for_target(target, sources_for_target, masks)
        out = bytearray(out_w * out_h)
        for py in range(out_h):
            local_y = tile_size - (py + 0.5) / out_h * tile_size if getattr(settings, 'terrain_paint_dds_flip_y', False) else (py + 0.5) / out_h * tile_size
            for px in range(out_w):
                local_x = (px + 0.5) / out_w * tile_size
                gx = target.x * tile_size + local_x
                gy = target.y * tile_size + local_y
                dx = gx - settings.pivot_x
                dy = gy - settings.pivot_y
                sx = settings.pivot_x + dx * cos_inv - dy * sin_inv
                sy = settings.pivot_y + dx * sin_inv + dy * cos_inv
                stx = math.floor(sx / tile_size)
                sty = math.floor(sy / tile_size)
                source_coord = core.TileCoord(int(stx), int(sty))
                mask = masks.get(source_coord)
                if mask is None or source_coord not in sources_for_target.get(target, set(masks)):
                    continue
                lx = min(max(sx - stx * tile_size, 0.0), tile_size)
                ly = min(max(sy - sty * tile_size, 0.0), tile_size)
                spx = lx / tile_size * mask.width - 0.5
                spy = (tile_size - ly) / tile_size * mask.height - 0.5 if getattr(settings, 'terrain_paint_dds_flip_y', False) else ly / tile_size * mask.height - 0.5
                val = core.sample_dds_a8_for_rotation(mask.pixels, mask.width, mask.height, spx, spy, settings)
                out[py * out_w + px] = max(out[py * out_w + px], val)
        pixels = bytes(out)
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = core.close_tiny_dds_mask_gaps(pixels, out_w, out_h)
        if any(pixels):
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    return outputs

def _v65_rotate_regular_images(grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, target_lookup: set[core.TileCoord]) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    image_input_count = sum((len(v) for v in grouped_images.values()))
    if not grouped_images:
        stats.bitmap_files_written = 0
        return outputs
    if core.Image is None:
        stats.bitmap_files_skipped += image_input_count
        stats.warnings.append('Znaleziono zwykłe bitmapy/lightmapy, ale Pillow/PIL jest niedostępne — pominięto je. DDS paint działa niezależnie.')
        return outputs
    save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
    written = 0
    for key, per_coord_paths in grouped_images.items():
        try:
            images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
            if not images:
                continue
            first = next(iter(images.values()))
            width, height = first.size
            source_targets = set()
            for source_coord in images:
                source_targets.update(rotated_footprint_tile_coords_global(source_coord, settings))
            group_targets = sorted(source_targets & target_lookup, key=lambda c: (c.x, c.y))
            if not group_targets:
                continue
            inv_angle = math.radians(-core.position_math_angle_deg(settings))
            cos_inv = math.cos(inv_angle)
            sin_inv = math.sin(inv_angle)
            for target in group_targets:
                out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                px_step = settings.tile_size / width
                py_step = settings.tile_size / height
                for py in range(height):
                    global_y = target.y * settings.tile_size + (settings.tile_size - (py + 0.5) * py_step)
                    global_x0 = target.x * settings.tile_size + 0.5 * px_step
                    dx0 = global_x0 - settings.pivot_x
                    dy0 = global_y - settings.pivot_y
                    src_x = settings.pivot_x + dx0 * cos_inv - dy0 * sin_inv
                    src_y = settings.pivot_y + dx0 * sin_inv + dy0 * cos_inv
                    for px in range(width):
                        src_tile_x = math.floor(src_x / settings.tile_size)
                        src_tile_y = math.floor(src_y / settings.tile_size)
                        img = images.get(core.TileCoord(int(src_tile_x), int(src_tile_y)))
                        if img is not None:
                            local_x = src_x - src_tile_x * settings.tile_size
                            local_y = src_y - src_tile_y * settings.tile_size
                            if -core.EPSILON <= local_x <= settings.tile_size + core.EPSILON and -core.EPSILON <= local_y <= settings.tile_size + core.EPSILON:
                                src_px = min(max(local_x, 0.0), settings.tile_size) / settings.tile_size * width - 0.5
                                src_py = (settings.tile_size - min(max(local_y, 0.0), settings.tile_size)) / settings.tile_size * height - 0.5
                                out.putpixel((px, py), core.sample_image_bilinear(img, src_px, src_py))
                        src_x += px_step * cos_inv
                        src_y += px_step * sin_inv
                if out.getbbox():
                    ext = key[3]
                    fmt = save_format_by_ext.get(ext, 'PNG')
                    buffer = BytesIO()
                    out.save(buffer, format=fmt)
                    outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                    written += 1
        except Exception as exc:
            stats.bitmap_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się obrócić grupy bitmap {key}: {exc}')
    stats.bitmap_files_written = written
    return outputs

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images, grouped_dds, image_count, dds_count, dds_layers = _v65_group_companion_bitmaps(input_folder, source_paths, selected_coords)
    stats.bitmap_inputs_found = image_count
    stats.terrain_paint_dds_inputs_found = dds_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    target_lookup = set(target_coords)
    stats.warnings.append("Malowanie terenu DDS zostało przeliczone razem z mapą.")
    for key, per_coord_paths in grouped_dds.items():
        layer_label = key[2].strip('.') or 'DDS'
        masks = _v65_read_nonempty_dds_masks(per_coord_paths, stats, layer_label)
        if not masks:
            continue
        sizes = sorted({(m.width, m.height) for m in masks.values()})
        if len(sizes) > 1:
            stats.warnings.append('DDS: warstwa ' + layer_label + ' ma różne rozmiary źródeł: ' + ', '.join((f'{w}x{h}' for w, h in sizes[:8])) + ('...' if len(sizes) > 8 else '') + '; wynik dobiera rozmiar per target.')
        try:
            if np is not None:
                layer_outputs = _v65_inverse_sample_one_dds_layer_numpy(key, masks, target_lookup, output_folder, settings, stats, progress_callback)
            else:
                stats.warnings.append('NumPy niedostępne — DDS działa wolniej.')
                layer_outputs = _v65_sample_dds_layer_python(key, masks, target_lookup, output_folder, settings, stats, progress_callback)
            outputs.update(layer_outputs)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się obrócić warstwy DDS {layer_label}: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, target_lookup))
    return outputs

def _v66_resize_mask_nearest(mask: core.DDSA8Image, out_w: int, out_h: int):
    if np is None:
        return None
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    if mask.width == out_w and mask.height == out_h:
        return arr.copy()
    ys = (np.arange(out_h, dtype=np.float64) + 0.5) * (mask.height / out_h) - 0.5
    xs = (np.arange(out_w, dtype=np.float64) + 0.5) * (mask.width / out_w) - 0.5
    yi = np.clip(np.rint(ys).astype(np.int64), 0, mask.height - 1)
    xi = np.clip(np.rint(xs).astype(np.int64), 0, mask.width - 1)
    return arr[yi[:, None], xi[None, :]].astype(np.uint8, copy=True)

def _v66_layer_canvas_bounds(masks: Dict[core.TileCoord, core.DDSA8Image], settings: core.RotateSettings):
    xs = [coord.x for coord in masks]
    ys = [coord.y for coord in masks]
    min_x, max_x = (min(xs), max(xs))
    min_y, max_y = (min(ys), max(ys))
    base_w = max((mask.width for mask in masks.values()))
    base_h = max((mask.height for mask in masks.values()))
    return (min_x, max_x, min_y, max_y, base_w, base_h)

def _v66_build_layer_canvas(masks: Dict[core.TileCoord, core.DDSA8Image], settings: core.RotateSettings):
    if np is None or not masks:
        return None
    min_x, max_x, min_y, max_y, base_w, base_h = _v66_layer_canvas_bounds(masks, settings)
    canvas_w = (max_x - min_x + 1) * base_w
    canvas_h = (max_y - min_y + 1) * base_h
    canvas = np.zeros((canvas_h, canvas_w), dtype=np.uint8)
    template = max(masks.values(), key=lambda m: (m.width * m.height, m.width, m.height))
    for coord, mask in masks.items():
        arr = _v66_resize_mask_nearest(mask, base_w, base_h)
        if arr is None:
            continue
        col0 = (coord.x - min_x) * base_w
        row0 = (max_y - coord.y) * base_h
        canvas[row0:row0 + base_h, col0:col0 + base_w] = np.maximum(canvas[row0:row0 + base_h, col0:col0 + base_w], arr)
    return (canvas, min_x, max_x, min_y, max_y, base_w, base_h, template)

def _v66_sample_global_canvas(canvas, src_global_x, src_global_y, min_x: int, max_y: int, base_w: int, base_h: int, settings: core.RotateSettings):
    tile_size = float(settings.tile_size)
    src_px = (src_global_x - min_x * tile_size) / tile_size * base_w - 0.5
    top_global_y = (max_y + 1) * tile_size
    src_py = (top_global_y - src_global_y) / tile_size * base_h - 0.5
    if getattr(settings, 'terrain_paint_dds_conservative_sampling', True) and core.is_non_right_angle(settings.angle_deg):
        best = _np_bilinear_u8(canvas, src_px, src_py)
        for ox, oy in ((-0.22, 0.0), (0.22, 0.0), (0.0, -0.22), (0.0, 0.22)):
            best = np.maximum(best, _np_bilinear_u8(canvas, src_px + ox, src_py + oy))
        return best
    return _np_bilinear_u8(canvas, src_px, src_py)

def _v66_global_canvas_one_dds_layer(key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if np is None or not masks:
        return outputs
    built = _v66_build_layer_canvas(masks, settings)
    if built is None:
        return outputs
    canvas, min_x, max_x, min_y, max_y, base_w, base_h, template = built
    possible_targets: set[core.TileCoord] = set()
    for source_coord in masks:
        possible_targets.update(rotated_footprint_tile_coords_global(source_coord, settings))
    targets = sorted(possible_targets & target_lookup, key=lambda c: (c.x, c.y))
    if not targets:
        return outputs
    layer_name = key[2].strip('.') or 'DDS'
    emit_progress(progress_callback, f"DDS GLOBAL {layer_name}: 0/{len(targets)} tile'i", 0, len(targets))
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = float(settings.tile_size)
    xs = (np.arange(base_w, dtype=np.float64) + 0.5) / base_w * tile_size
    if getattr(settings, 'terrain_paint_dds_flip_y', False):
        ys = tile_size - (np.arange(base_h, dtype=np.float64) + 0.5) / base_h * tile_size
    else:
        ys = (np.arange(base_h, dtype=np.float64) + 0.5) / base_h * tile_size
    local_x_grid, local_y_grid = np.meshgrid(xs, ys)
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS GLOBAL {layer_name}: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        global_x = target.x * tile_size + local_x_grid
        global_y = target.y * tile_size + local_y_grid
        dx = global_x - settings.pivot_x
        dy = global_y - settings.pivot_y
        src_global_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
        src_global_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
        values = _v66_sample_global_canvas(canvas, src_global_x, src_global_y, min_x, max_y, base_w, base_h, settings)
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            out = (values >= 128).astype(np.uint8) * 255
        else:
            out = np.clip(np.rint(values), 0, 255).astype(np.uint8)
        pixels = out.tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = _np_close_tiny_gaps(pixels, base_w, base_h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, base_w, base_h, pixels)
    return outputs
build_multi_rotated_bitmap_outputs_v65_exact_inverse = build_multi_rotated_bitmap_outputs

def build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images, grouped_dds, image_count, dds_count, dds_layers = _v65_group_companion_bitmaps(input_folder, source_paths, selected_coords)
    stats.bitmap_inputs_found = image_count
    stats.terrain_paint_dds_inputs_found = dds_count
    if dds_layers:
        layers_preview = ', '.join((str(layer) for layer in sorted(dds_layers)[:20]))
        if len(dds_layers) > 20:
            layers_preview += f', ... oraz {len(dds_layers) - 20} kolejnych'
        stats.terrain_paint_dds_layers_preview = layers_preview
    target_lookup = set(target_coords)
    stats.warnings.append('Malowanie terenu DDS zostało złożone i obrócone jako spójna mapa warstw.')
    for key, per_coord_paths in grouped_dds.items():
        layer_label = key[2].strip('.') or 'DDS'
        masks = _v65_read_nonempty_dds_masks(per_coord_paths, stats, layer_label)
        if not masks:
            continue
        sizes = sorted({(m.width, m.height) for m in masks.values()})
        if len(sizes) > 1:
            stats.warnings.append('DDS: warstwa ' + layer_label + ' ma różne rozmiary źródeł: ' + ', '.join((f'{w}x{h}' for w, h in sizes[:8])) + ('...' if len(sizes) > 8 else '') + '; warstwa jest normalizowana do największej rozdzielczości w globalnym canvasie.')
        try:
            if np is not None:
                layer_outputs = _v66_global_canvas_one_dds_layer(key, masks, target_lookup, output_folder, settings, stats, progress_callback)
            else:
                stats.warnings.append('NumPy niedostępne — DDS działa wolniej.')
                layer_outputs = _v65_sample_dds_layer_python(key, masks, target_lookup, output_folder, settings, stats, progress_callback)
            outputs.update(layer_outputs)
        except Exception as exc:
            stats.terrain_paint_dds_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się obrócić warstwy DDS {layer_label} w trybie DDS: {exc}')
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, target_lookup))
    return outputs

def _v67_is_tile_lightmap_cache(path: Path) -> bool:
    name = path.name.lower()
    return bool(re.match('^tile_-?\\d+_-?\\d+\\.map\\.lm\\.(bmp|png|tga|jpg|jpeg)$', name, re.IGNORECASE))

def _v67_purge_terrain_lightmap_cache(root: Path) -> int:
    deleted = 0
    root = Path(root)
    if not root.exists():
        return 0
    for candidate in list(root.rglob('tile_*_*.map.LM.*')):
        if _v67_is_tile_lightmap_cache(candidate):
            try:
                candidate.unlink()
                deleted += 1
            except Exception:
                pass
    return deleted
_v67_original_group_companion_bitmaps = _v65_group_companion_bitmaps

def _v65_group_companion_bitmaps(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord]):
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    grouped_dds: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_count = 0
    dds_count = 0
    layers = set()
    skipped_lm = 0
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            if _v67_is_tile_lightmap_cache(bitmap):
                skipped_lm += 1
                continue
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            if core.is_terrain_paint_dds(bitmap):
                grouped_dds.setdefault(key, {})[coord] = bitmap
                dds_count += 1
                layer = core.terrain_paint_dds_layer_for_path(bitmap)
                if layer is not None:
                    layers.add(layer)
            else:
                grouped_images.setdefault(key, {})[coord] = bitmap
                image_count += 1
    if skipped_lm:
        core.DEPENDENCY_INSTALL_LOG.append(f'Pominięto obracanie {skipped_lm} plików tile_X_Y.map.LM.* — to cache lightmap terenu.')
    return (grouped_images, grouped_dds, image_count, dds_count, layers)
_v67_original_copy_map_support_files_for_multi_plan = copy_map_support_files_for_multi_plan

def copy_map_support_files_for_multi_plan(plan: core.RotationPlan, overwrite_existing: bool, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> tuple[int, int, list[Path]]:
    copied, skipped, backups = _v67_original_copy_map_support_files_for_multi_plan(plan, overwrite_existing=overwrite_existing, stats=stats, progress_callback=progress_callback)
    if getattr(plan, 'is_multi_tile_plan', False) and getattr(plan, 'copy_map_resources', False):
        emit_progress(progress_callback, 'Lightmap: usuwam stare tile_X_Y.map.LM.* z kopii mapy...', None, None)
        deleted_lm = _v67_purge_terrain_lightmap_cache(plan.output_folder)
        if deleted_lm:
            stats.warnings.append(f'Usunięto {deleted_lm} starych plików tile_X_Y.map.LM.*. To cache lightmap terenu; po obrocie pełnej mapy potrafi wyglądać jak losowe szare/białe malowanie. Otwórz wynik w edytorze OMSI i zapisz mapę, żeby odbudować lightmapy.')
            prev = getattr(stats, 'multi_stale_cache_files_deleted', 0) or 0
            stats.multi_stale_cache_files_deleted = prev + deleted_lm
    return (copied, skipped, backups)
_v68_previous_global_canvas_one_dds_layer = _v66_global_canvas_one_dds_layer

def _v68_target_output_size_for_layer(target: core.TileCoord, sources_for_target: Dict[core.TileCoord, set[core.TileCoord]], masks: Dict[core.TileCoord, core.DDSA8Image]) -> Tuple[int, int, core.DDSA8Image]:
    contributing = [masks[source] for source in sources_for_target.get(target, set()) if source in masks]
    if not contributing:
        contributing = list(masks.values())
    template = max(contributing, key=lambda m: (m.width * m.height, m.width, m.height))
    return (template.width, template.height, template)

def _v66_global_canvas_one_dds_layer(key: Tuple[Path, str, str, str], masks: Dict[core.TileCoord, core.DDSA8Image], target_lookup: set[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if np is None or not masks:
        return outputs
    built = _v66_build_layer_canvas(masks, settings)
    if built is None:
        return outputs
    canvas, min_x, max_x, min_y, max_y, canvas_w_per_tile, canvas_h_per_tile, _global_template = built
    sources_for_target = _v65_targets_for_dds_masks(masks, settings, target_lookup)
    targets = sorted(sources_for_target, key=lambda c: (c.x, c.y))
    if not targets:
        return outputs
    layer_name = key[2].strip('.') or 'DDS'
    emit_progress(progress_callback, f"DDS {layer_name}: 0/{len(targets)} tile'i", 0, len(targets))
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = float(settings.tile_size)
    local_grid_cache: Dict[Tuple[int, int], Tuple[object, object]] = {}
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS {layer_name}: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        out_w, out_h, template = _v68_target_output_size_for_layer(target, sources_for_target, masks)
        grid_key = (out_w, out_h)
        if grid_key not in local_grid_cache:
            xs = (np.arange(out_w, dtype=np.float64) + 0.5) / out_w * tile_size
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                ys = tile_size - (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
            else:
                ys = (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
            local_grid_cache[grid_key] = np.meshgrid(xs, ys)
        local_x_grid, local_y_grid = local_grid_cache[grid_key]
        global_x = target.x * tile_size + local_x_grid
        global_y = target.y * tile_size + local_y_grid
        dx = global_x - settings.pivot_x
        dy = global_y - settings.pivot_y
        src_global_x = settings.pivot_x + dx * cos_inv - dy * sin_inv
        src_global_y = settings.pivot_y + dx * sin_inv + dy * cos_inv
        values = _v66_sample_global_canvas(canvas, src_global_x, src_global_y, min_x, max_y, canvas_w_per_tile, canvas_h_per_tile, settings)
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            out = (values >= 128).astype(np.uint8) * 255
        else:
            out = np.clip(np.rint(values), 0, 255).astype(np.uint8)
        pixels = out.tobytes()
        if getattr(settings, 'terrain_paint_dds_binary_output', True):
            pixels = core.binarize_dds_a8_mask(pixels)
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            pixels = _np_close_tiny_gaps(pixels, out_w, out_h)
        if not any(pixels):
            continue
        outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    return outputs
import struct as _v70_struct

def _v70_layer_from_paint_path(path: Path) -> Optional[int]:
    layer = core.terrain_paint_dds_layer_for_path(path)
    return int(layer) if layer is not None else None

def _v70_collect_paint_dds(input_folder: Path, selected_coords: Sequence[core.TileCoord]) -> Dict[core.TileCoord, Dict[int, Path]]:
    selected = set(selected_coords)
    result: Dict[core.TileCoord, Dict[int, Path]] = {coord: {} for coord in selected_coords}
    roots = [Path(input_folder) / 'texture' / 'map', Path(input_folder)]
    for root in roots:
        if not root.exists() or not root.is_dir():
            continue
        for path in root.glob('tile_*_*.map.*.dds'):
            if not core.is_terrain_paint_dds(path):
                continue
            try:
                coord = core.TileCoord(*map(int, core.TERRAIN_PAINT_DDS_RE.match(path.name).groups()[:2]))
                layer = _v70_layer_from_paint_path(path)
            except Exception:
                continue
            if layer is None or coord not in selected:
                continue
            if layer not in result.setdefault(coord, {}) or 'texture' in str(path.parent).lower().replace('\\', '/'):
                result[coord][layer] = path
    return {coord: layers for coord, layers in result.items() if layers}

def _v70_read_source_label_maps(paint_paths: Dict[core.TileCoord, Dict[int, Path]], stats: core.RotationStats) -> Tuple[Dict[core.TileCoord, Tuple[object, int, int]], Dict[int, core.DDSA8Image]]:
    if np is None:
        raise RuntimeError('Do szybkiego przeliczania DDS potrzebny jest NumPy. Program spróbuje go zainstalować przy starcie.')
    source_labels: Dict[core.TileCoord, Tuple[object, int, int]] = {}
    templates: Dict[int, core.DDSA8Image] = {}
    for coord, per_layer in sorted(paint_paths.items(), key=lambda item: (item[0].x, item[0].y)):
        loaded: List[Tuple[int, core.DDSA8Image]] = []
        for layer, path in sorted(per_layer.items()):
            try:
                img = core.read_dds_a8(path)
                if not any(img.pixels):
                    continue
                loaded.append((layer, img))
                templates.setdefault(layer, img)
            except Exception as exc:
                stats.terrain_paint_dds_files_skipped += 1
                stats.warnings.append(f'DDS v7: pominięto {path.name}, błąd odczytu: {exc}')
        if not loaded:
            continue
        width = max((img.width for _layer, img in loaded))
        height = max((img.height for _layer, img in loaded))
        label = np.zeros((height, width), dtype=np.uint16)
        for layer, img in sorted(loaded, key=lambda item: item[0]):
            arr = np.frombuffer(img.pixels, dtype=np.uint8).reshape((img.height, img.width))
            if img.width != width or img.height != height:
                ys = (np.arange(height) * img.height // height).astype(np.int64)
                xs = (np.arange(width) * img.width // width).astype(np.int64)
                arr = arr[ys[:, None], xs[None, :]]
            label[arr > 0] = int(layer)
        if bool((label > 0).any()):
            source_labels[coord] = (label, width, height)
    return (source_labels, templates)

def _v70_targets_for_source_labels(source_labels: Dict[core.TileCoord, Tuple[object, int, int]], settings: core.RotateSettings, target_lookup: set[core.TileCoord]) -> Dict[core.TileCoord, set[core.TileCoord]]:
    targets: Dict[core.TileCoord, set[core.TileCoord]] = {}
    for source_coord in source_labels:
        for target in rotated_footprint_tile_coords_global(source_coord, settings):
            if target in target_lookup:
                targets.setdefault(target, set()).add(source_coord)
    return targets

def _v70_output_size_for_target(target: core.TileCoord, target_sources: Dict[core.TileCoord, set[core.TileCoord]], source_labels: Dict[core.TileCoord, Tuple[object, int, int]]) -> Tuple[int, int]:
    sources = target_sources.get(target) or set(source_labels)
    sizes = [(source_labels[s][1], source_labels[s][2]) for s in sources if s in source_labels]
    if not sizes:
        sizes = [(512, 512)]
    return max(sizes, key=lambda wh: (wh[0] * wh[1], wh[0], wh[1]))

def _v70_close_label_holes(labels, passes: int=1):
    if np is None or labels.size == 0 or labels.shape[0] < 3 or (labels.shape[1] < 3):
        return labels
    out = labels.copy()
    for _ in range(max(1, passes)):
        src = out
        center = src[1:-1, 1:-1]
        zero = center == 0
        if not bool(zero.any()):
            break
        neigh = [src[1:-1, :-2], src[1:-1, 2:], src[:-2, 1:-1], src[2:, 1:-1], src[:-2, :-2], src[:-2, 2:], src[2:, :-2], src[2:, 2:]]
        fill = np.zeros_like(center)
        pairs = [(neigh[0], neigh[1]), (neigh[2], neigh[3]), (neigh[4], neigh[7]), (neigh[5], neigh[6])]
        for a, b in pairs:
            same = zero & (a == b) & (a > 0) & (fill == 0)
            fill[same] = a[same]
        sub = out[1:-1, 1:-1]
        sub[fill > 0] = fill[fill > 0]
    return out

def _v70_build_categorical_dds_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    if np is None:
        stats.warnings.append('DDS v7: NumPy niedostępne — wracam do poprzedniego silnika DDS. Zainstaluj NumPy dla trybu categorical.')
        return build_multi_rotated_bitmap_outputs_v64_source_locked(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_count = 0
    paint_paths = _v70_collect_paint_dds(input_folder, selected_coords)
    dds_count = sum((len(v) for v in paint_paths.values()))
    dds_layers = sorted({layer for layers in paint_paths.values() for layer in layers})
    stats.terrain_paint_dds_inputs_found = dds_count
    if dds_layers:
        preview = ', '.join((str(x) for x in dds_layers[:30]))
        if len(dds_layers) > 30:
            preview += f', ... oraz {len(dds_layers) - 30} kolejnych'
        stats.terrain_paint_dds_layers_preview = preview
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            if core.is_terrain_paint_dds(bitmap):
                continue
            try:
                if '_v67_is_tile_lightmap_cache' in globals() and _v67_is_tile_lightmap_cache(bitmap):
                    continue
            except Exception:
                pass
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            grouped_images.setdefault(key, {})[coord] = bitmap
            image_count += 1
    stats.bitmap_inputs_found = image_count
    if not paint_paths:
        stats.warnings.append('DDS v7: nie znaleziono masek terrain paint tile_X_Y.map.N.dds w texture/map dla wybranych kafli.')
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if abs(float(settings.angle_deg)) % 360.0 < 1e-09:
        for coord, per_layer in paint_paths.items():
            for layer, path in per_layer.items():
                rel_parent = Path('texture') / 'map'
                key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
                outputs[output_bitmap_path_for_multi_key(output_folder, key, coord)] = path.read_bytes()
        stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
        stats.warnings.append('DDS v7: kąt 0° — maski terrain paint skopiowane bajtowo bez resamplingu.')
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    emit_progress(progress_callback, f'DDS v7 categorical: czytam {dds_count} masek i składam etykiety warstw...', 0, dds_count)
    source_labels, templates = _v70_read_source_label_maps(paint_paths, stats)
    if not source_labels:
        stats.warnings.append('DDS v7: wszystkie maski terrain paint są puste albo nieczytelne.')
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    target_lookup = set(target_coords)
    target_sources = _v70_targets_for_source_labels(source_labels, settings, target_lookup)
    targets = sorted(target_sources, key=lambda c: (c.x, c.y))
    stats.warnings.append(f"DDS v7: użyto categorical paint engine — {len(source_labels)} źródłowych tile'i z farbą, {len(dds_layers)} warstw, {len(targets)} wynikowych tile'i. Każdy piksel wynikowy ma maksymalnie jedną warstwę.")
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    tile_size = float(settings.tile_size)
    grid_cache: Dict[Tuple[int, int], Tuple[object, object]] = {}
    for idx, target in enumerate(targets, start=1):
        progress_tick(progress_callback, f'DDS v7 categorical: {target.filename()}', idx, len(targets), every=max(1, len(targets) // 100))
        out_w, out_h = _v70_output_size_for_target(target, target_sources, source_labels)
        key_size = (out_w, out_h)
        if key_size not in grid_cache:
            xs = (np.arange(out_w, dtype=np.float64) + 0.5) / out_w * tile_size
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                ys = tile_size - (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
            else:
                ys = (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
            grid_cache[key_size] = np.meshgrid(xs, ys)
        local_x_grid, local_y_grid = grid_cache[key_size]
        gx = target.x * tile_size + local_x_grid
        gy = target.y * tile_size + local_y_grid
        dx = gx - settings.pivot_x
        dy = gy - settings.pivot_y
        sx = settings.pivot_x + dx * cos_inv - dy * sin_inv
        sy = settings.pivot_y + dx * sin_inv + dy * cos_inv
        stx = np.floor(sx / tile_size).astype(np.int64)
        sty = np.floor(sy / tile_size).astype(np.int64)
        lx = sx - stx * tile_size
        ly = sy - sty * tile_size
        out_labels = np.zeros((out_h, out_w), dtype=np.uint16)
        for source_coord in target_sources.get(target, set()):
            data = source_labels.get(source_coord)
            if data is None:
                continue
            label_map, src_w, src_h = data
            sel = (stx == source_coord.x) & (sty == source_coord.y)
            if not bool(sel.any()):
                continue
            px = np.floor(np.clip(lx[sel], 0.0, tile_size - 1e-09) / tile_size * src_w).astype(np.int64)
            if getattr(settings, 'terrain_paint_dds_flip_y', False):
                py = np.floor((tile_size - np.clip(ly[sel], 1e-09, tile_size)) / tile_size * src_h).astype(np.int64)
            else:
                py = np.floor(np.clip(ly[sel], 0.0, tile_size - 1e-09) / tile_size * src_h).astype(np.int64)
            px = np.clip(px, 0, src_w - 1)
            py = np.clip(py, 0, src_h - 1)
            vals = label_map[py, px]
            tmp = out_labels[sel]
            tmp[vals > 0] = vals[vals > 0]
            out_labels[sel] = tmp
        if core.dds_needs_resampling_safety(settings) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
            out_labels = _v70_close_label_holes(out_labels, passes=1)
        present_layers = sorted((int(x) for x in np.unique(out_labels) if int(x) > 0))
        if not present_layers:
            continue
        fallback_template = next(iter(templates.values()))
        for layer in present_layers:
            template = templates.get(layer, fallback_template)
            pixels = np.where(out_labels == layer, 255, 0).astype(np.uint8).tobytes()
            rel_parent = Path('texture') / 'map'
            key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, pixels)
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
    outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
    return outputs
build_multi_rotated_bitmap_outputs = _v70_build_categorical_dds_outputs
_v70_previous_update_global_cfg_for_multi_plan = update_global_cfg_for_multi_plan

def _v70_parse_map_entries_from_lines(lines: Sequence[str]) -> Dict[core.TileCoord, int]:
    result: Dict[core.TileCoord, int] = {}
    index = 0
    i = 0
    while i < len(lines):
        if lines[i].strip().lower() == '[map]' and i + 3 < len(lines):
            x = _parse_global_int_line(lines[i + 1])
            y = _parse_global_int_line(lines[i + 2])
            if x is not None and y is not None:
                result[core.TileCoord(x, y)] = index
                index += 1
            i += 4
            continue
        i += 1
    return result

def _v70_collect_output_objects(output_folder: Path) -> Dict[int, Dict[str, object]]:
    objects: Dict[int, Dict[str, object]] = {}
    for path in Path(output_folder).glob('tile_*_*.map'):
        if not core.TILE_RE.match(path.name):
            continue
        try:
            coord = core.parse_tile_coord_from_name(path)
            lines, _info = core.read_map_lines(path)
        except Exception:
            continue
        object_counter = 0
        for i, line in enumerate(lines):
            if line.strip() != '[object]':
                continue
            label_nr: Optional[int] = None
            if i > 0:
                m = re.match('Object\\s+Nr\\.\\s*(\\d+)', lines[i - 1].strip(), re.IGNORECASE)
                if m:
                    try:
                        label_nr = int(m.group(1))
                    except Exception:
                        pass
            object_nr = label_nr if label_nr is not None else object_counter
            object_counter += 1
            try:
                obj_id = core.parse_int_from_map_line(lines[i + 3])
                x = core.parse_float_from_map_line(lines[i + 4])
                y = core.parse_float_from_map_line(lines[i + 5])
                z = core.parse_float_from_map_line(lines[i + 6])
                rot = core.parse_float_from_map_line(lines[i + 7])
            except Exception:
                continue
            objects[obj_id] = {'coord': coord, 'object_nr': object_nr, 'x': x, 'y': y, 'z': z, 'rotation': rot}
    return objects

def _v70_quaternion_y_from_rotation(rotation_deg: float) -> Tuple[float, float, float, float]:
    half = math.radians(rotation_deg) / 2.0
    return (0.0, math.sin(half), 0.0, math.cos(half))

def _v70_update_entrypoints_in_global_cfg(global_path: Path, stats: core.RotationStats) -> int:
    if not global_path.exists():
        return 0
    try:
        lines, info = core.read_map_lines(global_path)
    except Exception as exc:
        stats.warnings.append(f'EntryPoints v7: nie udało się odczytać global.cfg: {exc}')
        return 0
    map_index_by_coord = _v70_parse_map_entries_from_lines(lines)
    objects = _v70_collect_output_objects(global_path.parent)
    ending = core.dominant_line_ending(lines) if lines else '\r\n'
    changed = 0
    for i, line in enumerate(lines):
        if line.strip().lower() != '[entrypoints]' or i + 1 >= len(lines):
            continue
        try:
            count = int(lines[i + 1].strip())
        except Exception:
            continue
        idx = i + 2
        for _ in range(count):
            if idx + 11 >= len(lines):
                break
            try:
                obj_id = int(lines[idx + 1].strip())
            except Exception:
                idx += 12
                continue
            data = objects.get(obj_id)
            if data is not None:
                coord = data['coord']
                map_index = map_index_by_coord.get(coord)
                if map_index is not None:
                    qx, qy, qz, qw = _v70_quaternion_y_from_rotation(float(data['rotation']))
                    replacements = {idx + 0: str(int(data['object_nr'])), idx + 3: f"{float(data['x']):.3f}", idx + 4: f"{float(data['z']):.3f}", idx + 5: f"{float(data['y']):.3f}", idx + 6: f'{qx:.3f}', idx + 7: f'{qy:.3f}', idx + 8: f'{qz:.3f}', idx + 9: f'{qw:.3f}', idx + 10: str(map_index)}
                    for line_index, new_text in replacements.items():
                        _old, old_end = core.split_line_ending(lines[line_index])
                        if lines[line_index].strip() != new_text:
                            lines[line_index] = new_text + (old_end or ending)
                            changed += 1
            idx += 12
        break
    if changed:
        core.write_map_lines(global_path, lines, info)
    return changed

def _v70_update_station_links(output_folder: Path, stats: core.RotationStats) -> int:
    stn_path = Path(output_folder) / 'TTData' / 'StnLinks.cfg'
    if not stn_path.exists():
        return 0
    try:
        raw = stn_path.read_text(encoding='utf-8')
        encoding = 'utf-8'
    except UnicodeDecodeError:
        raw = stn_path.read_text(encoding='cp1250')
        encoding = 'cp1250'
    lines = raw.splitlines(keepends=True)
    try:
        g_lines, _ = core.read_map_lines(Path(output_folder) / 'global.cfg')
        map_index_by_coord = _v70_parse_map_entries_from_lines(g_lines)
    except Exception:
        return 0
    objects = _v70_collect_output_objects(output_folder)
    ending = '\r\n' if any((line.endswith('\r\n') for line in lines)) else '\n'
    changed = 0
    i = 0
    while i < len(lines):
        if lines[i].strip() == '[StnLink_entry]' and i + 3 < len(lines):
            try:
                obj_id = int(lines[i + 1].strip())
            except Exception:
                i += 1
                continue
            data = objects.get(obj_id)
            if data is not None:
                coord = data['coord']
                map_index = map_index_by_coord.get(coord)
                if map_index is not None and lines[i + 3].strip() != str(map_index):
                    _old, old_end = core.split_line_ending(lines[i + 3])
                    lines[i + 3] = str(map_index) + (old_end or ending)
                    changed += 1
            i += 4
            continue
        i += 1
    if changed:
        stn_path.write_text(''.join(lines), encoding=encoding)
    return changed

def update_global_cfg_for_multi_plan(plan: core.RotationPlan) -> None:
    _v70_previous_update_global_cfg_for_multi_plan(plan)
    if not getattr(plan, 'is_multi_tile_plan', False):
        return
    global_path = Path(plan.output_folder) / 'global.cfg'
    ep_changed = _v70_update_entrypoints_in_global_cfg(global_path, plan.stats)
    stn_changed = _v70_update_station_links(Path(plan.output_folder), plan.stats)
    plan.stats.warnings.append(f'v7: zaktualizowano entrypoints/global.cfg: {ep_changed} pól; TTData/StnLinks.cfg: {stn_changed} wpisów map-index.')
try:
    core.APP_VERSION = '1.0'
except Exception:
    pass

def _v72_collect_output_entities(output_folder: Path) -> Dict[int, Dict[str, object]]:
    entities: Dict[int, Dict[str, object]] = {}
    for path in Path(output_folder).glob('tile_*_*.map'):
        if not core.TILE_RE.match(path.name):
            continue
        try:
            coord = core.parse_tile_coord_from_name(path)
            lines, _info = core.read_map_lines(path)
        except Exception:
            continue
        object_counter = 0
        spline_counter = 0
        for i, line in enumerate(lines):
            header = line.strip()
            if header == '[object]':
                label_nr: Optional[int] = None
                if i > 0:
                    m = re.match('Object\\s+Nr\\.\\s*(\\d+)', lines[i - 1].strip(), re.IGNORECASE)
                    if m:
                        try:
                            label_nr = int(m.group(1))
                        except Exception:
                            pass
                object_nr = label_nr if label_nr is not None else object_counter
                object_counter += 1
                try:
                    obj_id = core.parse_int_from_map_line(lines[i + 3])
                    x = core.parse_float_from_map_line(lines[i + 4])
                    y = core.parse_float_from_map_line(lines[i + 5])
                    z = core.parse_float_from_map_line(lines[i + 6])
                    rot = core.parse_float_from_map_line(lines[i + 7])
                except Exception:
                    continue
                entities[obj_id] = {'kind': 'object', 'coord': coord, 'object_nr': object_nr, 'x': x, 'y': y, 'z': z, 'rotation': rot}
            elif header in core.SPLINE_HEADERS:
                spline_index = spline_counter
                spline_counter += 1
                try:
                    spline_id = core.parse_int_from_map_line(lines[i + 3])
                    x = core.parse_float_from_map_line(lines[i + 6])
                    y = core.parse_float_from_map_line(lines[i + 8])
                    z = core.parse_float_from_map_line(lines[i + 7])
                    rot = core.parse_float_from_map_line(lines[i + 9])
                except Exception:
                    continue
                entities[spline_id] = {'kind': 'spline', 'coord': coord, 'spline_index': spline_index, 'x': x, 'y': y, 'z': z, 'rotation': rot}
    return entities

def _v72_update_station_links(output_folder: Path, stats: core.RotationStats) -> int:
    stn_path = Path(output_folder) / 'TTData' / 'StnLinks.cfg'
    if not stn_path.exists():
        return 0
    try:
        raw = stn_path.read_text(encoding='utf-8')
        encoding = 'utf-8'
    except UnicodeDecodeError:
        raw = stn_path.read_text(encoding='cp1250')
        encoding = 'cp1250'
    except Exception as exc:
        stats.warnings.append(f'Nie udało się odczytać TTData/StnLinks.cfg: {exc}')
        return 0
    lines = raw.splitlines(keepends=True)
    try:
        g_lines, _ = core.read_map_lines(Path(output_folder) / 'global.cfg')
        map_index_by_coord = _v70_parse_map_entries_from_lines(g_lines)
    except Exception as exc:
        stats.warnings.append(f'Nie udało się odczytać global.cfg: {exc}')
        return 0
    entities = _v72_collect_output_entities(output_folder)
    ending = '\r\n' if any((line.endswith('\r\n') for line in lines)) else '\n'
    changed = 0
    matched = 0
    unmatched = 0
    i = 0
    while i < len(lines):
        if lines[i].strip() == '[StnLink_entry]' and i + 3 < len(lines):
            try:
                element_id = int(lines[i + 1].strip())
            except Exception:
                i += 1
                continue
            data = entities.get(element_id)
            if data is None:
                unmatched += 1
                i += 4
                continue
            coord = data.get('coord')
            map_index = map_index_by_coord.get(coord)
            if map_index is None:
                unmatched += 1
                i += 4
                continue
            matched += 1
            if lines[i + 3].strip() != str(map_index):
                _old, old_end = core.split_line_ending(lines[i + 3])
                lines[i + 3] = str(map_index) + (old_end or ending)
                changed += 1
            i += 4
            continue
        i += 1
    if changed:
        stn_path.write_text(''.join(lines), encoding=encoding)
    stats.warnings.append(f'Station linki sprawdzone po ID obiektów i splinów: dopasowano={matched}, zmienione map-index={changed}, bez dopasowania={unmatched}.')
    return changed
_v72_previous_update_global_cfg_for_multi_plan = update_global_cfg_for_multi_plan

def update_global_cfg_for_multi_plan(plan: core.RotationPlan) -> None:
    _v72_previous_update_global_cfg_for_multi_plan(plan)
    if not getattr(plan, 'is_multi_tile_plan', False):
        return
    changed = _v72_update_station_links(Path(plan.output_folder), plan.stats)
    try:
        global_path = Path(plan.output_folder) / 'global.cfg'
        lines, _ = core.read_map_lines(global_path)
        objects = _v70_collect_output_objects(Path(plan.output_folder))
        ep_total = 0
        ep_matched = 0
        for i, line in enumerate(lines):
            if line.strip().lower() == '[entrypoints]' and i + 1 < len(lines):
                try:
                    count = int(lines[i + 1].strip())
                except Exception:
                    break
                idx = i + 2
                for _n in range(count):
                    if idx + 11 >= len(lines):
                        break
                    ep_total += 1
                    try:
                        obj_id = int(lines[idx + 1].strip())
                        if obj_id in objects:
                            ep_matched += 1
                    except Exception:
                        pass
                    idx += 12
                break
        plan.stats.warnings.append(f'Entry pointy po zapisie: dopasowano {ep_matched}/{ep_total} ID obiektów.')
    except Exception as exc:
        plan.stats.warnings.append(f'Nie udało się sprawdzić entry pointów: {exc}')

def _v73_collect_regular_images_excluding_paint_and_lm(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord]):
    grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]] = {}
    image_count = 0
    skipped_lm = 0
    for coord in selected_coords:
        source_map = source_paths[coord]
        for bitmap in core.companion_bitmap_paths_for_input(source_map):
            if core.is_terrain_paint_dds(bitmap):
                continue
            try:
                if '_v67_is_tile_lightmap_cache' in globals() and _v67_is_tile_lightmap_cache(bitmap):
                    skipped_lm += 1
                    continue
            except Exception:
                pass
            key = bitmap_multi_key(source_map, bitmap, input_folder)
            if key is None:
                continue
            grouped_images.setdefault(key, {})[coord] = bitmap
            image_count += 1
    if skipped_lm:
        core.DEPENDENCY_INSTALL_LOG.append(f'Pominięto obracanie {skipped_lm} plików tile_X_Y.map.LM.* — to cache lightmap terenu.')
    return (grouped_images, image_count)

def _v73_collect_paint_layers(input_folder: Path, selected_coords: Sequence[core.TileCoord]):
    selected = set(selected_coords)
    by_layer: Dict[int, Dict[core.TileCoord, Path]] = {}
    roots = [Path(input_folder) / 'texture' / 'map', Path(input_folder)]
    for root in roots:
        if not root.exists() or not root.is_dir():
            continue
        is_texture_map = root.name.lower() == 'map' and root.parent.name.lower() == 'texture'
        for path in root.glob('tile_*_*.map.*.dds'):
            if not core.is_terrain_paint_dds(path):
                continue
            m = core.TERRAIN_PAINT_DDS_RE.match(path.name)
            if not m:
                continue
            try:
                coord = core.TileCoord(int(m.group(1)), int(m.group(2)))
                layer = int(m.group(3))
            except Exception:
                continue
            if coord not in selected:
                continue
            layer_map = by_layer.setdefault(layer, {})
            if coord not in layer_map:
                layer_map[coord] = path
            elif is_texture_map:
                layer_map[coord] = path
    return by_layer

def _v73_targets_for_layer_sources(source_coords: Iterable[core.TileCoord], settings: core.RotateSettings, target_lookup: set[core.TileCoord]) -> Dict[core.TileCoord, set[core.TileCoord]]:
    result: Dict[core.TileCoord, set[core.TileCoord]] = {}
    for source_coord in source_coords:
        for target in rotated_footprint_tile_coords_global(source_coord, settings):
            if target in target_lookup:
                result.setdefault(target, set()).add(source_coord)
    return result

def _v73_output_size_for_target(target: core.TileCoord, target_sources: Dict[core.TileCoord, set[core.TileCoord]], masks: Dict[core.TileCoord, core.DDSA8Image]) -> Tuple[int, int, core.DDSA8Image]:
    sources = [src for src in target_sources.get(target, set()) if src in masks]
    if not sources:
        any_mask = next(iter(masks.values()))
        return (any_mask.width, any_mask.height, any_mask)
    best = max((masks[src] for src in sources), key=lambda img: (img.width * img.height, img.width, img.height))
    return (best.width, best.height, best)

def _v73_build_strict_per_layer_dds_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images, image_count = _v73_collect_regular_images_excluding_paint_and_lm(input_folder, source_paths, selected_coords)
    stats.bitmap_inputs_found = image_count
    paint_by_layer = _v73_collect_paint_layers(input_folder, selected_coords)
    dds_count = sum((len(v) for v in paint_by_layer.values()))
    stats.terrain_paint_dds_inputs_found = dds_count
    if paint_by_layer:
        layers = sorted(paint_by_layer)
        preview = ', '.join((str(x) for x in layers[:30]))
        if len(layers) > 30:
            preview += f', ... oraz {len(layers) - 30} kolejnych'
        stats.terrain_paint_dds_layers_preview = preview
    if abs(float(settings.angle_deg)) % 360.0 < 1e-09:
        for layer, per_coord in paint_by_layer.items():
            for coord, path in per_coord.items():
                rel_parent = Path('texture') / 'map'
                key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
                outputs[output_bitmap_path_for_multi_key(output_folder, key, coord)] = path.read_bytes()
        stats.terrain_paint_dds_files_written = sum((1 for path in outputs if path.suffix.lower() == '.dds'))
        stats.warnings.append('Kąt 0°: maski DDS zostały skopiowane bez zmian.')
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if not paint_by_layer:
        stats.warnings.append('Nie znaleziono masek malowania terenu DDS dla wybranych kafli.')
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if np is None:
        stats.warnings.append('NumPy niedostępne — program użyje wolniejszego trybu DDS.')
        return build_multi_rotated_bitmap_outputs_v64_source_locked(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    target_lookup = set(target_coords)
    tile_size = float(settings.tile_size)
    inv_angle = math.radians(-core.position_math_angle_deg(settings))
    cos_inv = math.cos(inv_angle)
    sin_inv = math.sin(inv_angle)
    flip_y = bool(getattr(settings, 'terrain_paint_dds_flip_y', True))
    grid_cache: Dict[Tuple[int, int, bool], Tuple[object, object]] = {}
    total_layers = len(paint_by_layer)
    stats.warnings.append(f"DDS: użyto dokładnego trybu warstw — {dds_count} masek, {total_layers} warstw. Warstwy nie są już składane do jednej kategorii, więc nie tracą overlapów/blendów OMSI. flip_y={('TAK' if flip_y else 'NIE')}.")
    for layer_i, (layer, per_coord_paths) in enumerate(sorted(paint_by_layer.items()), start=1):
        progress_tick(progress_callback, f'DDS: warstwa {layer}: odczyt źródeł', layer_i, total_layers, every=1)
        masks: Dict[core.TileCoord, core.DDSA8Image] = {}
        templates_by_size: Dict[Tuple[int, int], core.DDSA8Image] = {}
        for coord, path in sorted(per_coord_paths.items(), key=lambda item: (item[0].x, item[0].y)):
            try:
                img = core.read_dds_a8(path)
                if not any(img.pixels):
                    continue
                masks[coord] = img
                templates_by_size.setdefault((img.width, img.height), img)
            except Exception as exc:
                stats.terrain_paint_dds_files_skipped += 1
                stats.warnings.append(f'DDS: pominięto {path.name}, błąd odczytu: {exc}')
        if not masks:
            continue
        target_sources = _v73_targets_for_layer_sources(masks.keys(), settings, target_lookup)
        targets = sorted(target_sources, key=lambda c: (c.x, c.y))
        if not targets:
            continue
        mask_arrays = {coord: np.frombuffer(img.pixels, dtype=np.uint8).reshape((img.height, img.width)) for coord, img in masks.items()}
        emit_progress(progress_callback, f'DDS: warstwa {layer}: {len(masks)} źródeł -> {len(targets)} tile-i wynikowych', 0, len(targets))
        for ti, target in enumerate(targets, start=1):
            progress_tick(progress_callback, f'DDS: warstwa {layer}: {target.filename()}', ti, len(targets), every=max(1, len(targets) // 100))
            out_w, out_h, template = _v73_output_size_for_target(target, target_sources, masks)
            cache_key = (out_w, out_h, flip_y)
            if cache_key not in grid_cache:
                xs = (np.arange(out_w, dtype=np.float64) + 0.5) / out_w * tile_size
                if flip_y:
                    ys = tile_size - (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
                else:
                    ys = (np.arange(out_h, dtype=np.float64) + 0.5) / out_h * tile_size
                grid_cache[cache_key] = np.meshgrid(xs, ys)
            local_x_grid, local_y_grid = grid_cache[cache_key]
            gx = target.x * tile_size + local_x_grid
            gy = target.y * tile_size + local_y_grid
            dx = gx - settings.pivot_x
            dy = gy - settings.pivot_y
            sx = settings.pivot_x + dx * cos_inv - dy * sin_inv
            sy = settings.pivot_y + dx * sin_inv + dy * cos_inv
            stx = np.floor(sx / tile_size).astype(np.int64)
            sty = np.floor(sy / tile_size).astype(np.int64)
            lx = sx - stx * tile_size
            ly = sy - sty * tile_size
            out = np.zeros((out_h, out_w), dtype=np.uint8)
            for source_coord in target_sources.get(target, set()):
                img = masks.get(source_coord)
                if img is None:
                    continue
                arr = mask_arrays[source_coord]
                sel = (stx == source_coord.x) & (sty == source_coord.y) & (lx >= 0.0) & (ly >= 0.0) & (lx < tile_size) & (ly < tile_size)
                if not bool(sel.any()):
                    continue
                px = np.floor(lx[sel] / tile_size * img.width).astype(np.int64)
                if flip_y:
                    py = np.floor((tile_size - ly[sel]) / tile_size * img.height).astype(np.int64)
                else:
                    py = np.floor(ly[sel] / tile_size * img.height).astype(np.int64)
                px = np.clip(px, 0, img.width - 1)
                py = np.clip(py, 0, img.height - 1)
                vals = arr[py, px]
                tmp = out[sel]
                tmp[vals > tmp] = vals[vals > tmp]
                out[sel] = tmp
            if not bool(out.any()):
                continue
            rel_parent = Path('texture') / 'map'
            key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(template, out_w, out_h, out.tobytes())
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if Path(path).suffix.lower() == '.dds'))
    outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
    return outputs
build_multi_rotated_bitmap_outputs = _v73_build_strict_per_layer_dds_outputs

def _v74_scatter_points_for_mask(source_coord: core.TileCoord, mask: core.DDSA8Image, settings: core.RotateSettings, flip_y: bool):
    if np is None:
        return None
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    py, px = np.nonzero(arr)
    if py.size == 0:
        return None
    vals = arr[py, px]
    tile_size = float(settings.tile_size)
    local_x = (px.astype(np.float64) + 0.5) / float(mask.width) * tile_size
    if flip_y:
        local_y = tile_size - (py.astype(np.float64) + 0.5) / float(mask.height) * tile_size
    else:
        local_y = (py.astype(np.float64) + 0.5) / float(mask.height) * tile_size
    gx = source_coord.x * tile_size + local_x
    gy = source_coord.y * tile_size + local_y
    angle = math.radians(core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = gx - settings.pivot_x
    dy = gy - settings.pivot_y
    nx = settings.pivot_x + dx * cos_a - dy * sin_a
    ny = settings.pivot_y + dx * sin_a + dy * cos_a
    tx = np.floor(nx / tile_size).astype(np.int64)
    ty = np.floor(ny / tile_size).astype(np.int64)
    lx = nx - tx * tile_size
    ly = ny - ty * tile_size
    return (tx, ty, lx, ly, vals)

def _final_resize_profile(profile, length: int):
    if np is None:
        return profile
    if len(profile) == length:
        return profile
    if len(profile) <= 1:
        return np.full((length,), int(profile[0]) if len(profile) else 0, dtype=np.uint8)
    idx = np.linspace(0, len(profile) - 1, length).round().astype(np.int64)
    return profile[idx]

def _final_strengthen_dds_seams(arrays: Dict[core.TileCoord, object], flip_y: bool) -> None:
    if np is None or not arrays:
        return
    for arr in arrays.values():
        h, w = arr.shape
        if h >= 3:
            arr[0, :] = np.maximum.reduce([arr[0, :], arr[1, :], arr[2, :]])
            arr[1, :] = np.maximum(arr[1, :], arr[2, :])
            arr[-1, :] = np.maximum.reduce([arr[-1, :], arr[-2, :], arr[-3, :]])
            arr[-2, :] = np.maximum(arr[-2, :], arr[-3, :])
        if w >= 3:
            arr[:, 0] = np.maximum.reduce([arr[:, 0], arr[:, 1], arr[:, 2]])
            arr[:, 1] = np.maximum(arr[:, 1], arr[:, 2])
            arr[:, -1] = np.maximum.reduce([arr[:, -1], arr[:, -2], arr[:, -3]])
            arr[:, -2] = np.maximum(arr[:, -2], arr[:, -3])
    coord_set = set(arrays)
    for coord in list(coord_set):
        arr = arrays[coord]
        h, w = arr.shape
        right_coord = core.TileCoord(coord.x + 1, coord.y)
        if right_coord in arrays and coord.x <= right_coord.x:
            other = arrays[right_coord]
            oh, ow = other.shape
            left_profile = np.maximum.reduce([arr[:, max(0, w - 1)], arr[:, max(0, w - 2)]])
            right_profile = np.maximum.reduce([other[:, 0], other[:, min(ow - 1, 1)]])
            arr[:, -1] = np.maximum(arr[:, -1], _final_resize_profile(right_profile, h))
            if w > 1:
                arr[:, -2] = np.maximum(arr[:, -2], _final_resize_profile(right_profile, h))
            other[:, 0] = np.maximum(other[:, 0], _final_resize_profile(left_profile, oh))
            if ow > 1:
                other[:, 1] = np.maximum(other[:, 1], _final_resize_profile(left_profile, oh))
        up_coord = core.TileCoord(coord.x, coord.y + 1)
        if up_coord in arrays:
            other = arrays[up_coord]
            oh, ow = other.shape
            if flip_y:
                a_edge = 0
                a_inner = 1 if h > 1 else 0
                b_edge = oh - 1
                b_inner = oh - 2 if oh > 1 else oh - 1
            else:
                a_edge = h - 1
                a_inner = h - 2 if h > 1 else h - 1
                b_edge = 0
                b_inner = 1 if oh > 1 else 0
            a_profile = np.maximum(arr[a_edge, :], arr[a_inner, :])
            b_profile = np.maximum(other[b_edge, :], other[b_inner, :])
            arr[a_edge, :] = np.maximum(arr[a_edge, :], _final_resize_profile(b_profile, w))
            arr[a_inner, :] = np.maximum(arr[a_inner, :], _final_resize_profile(b_profile, w))
            other[b_edge, :] = np.maximum(other[b_edge, :], _final_resize_profile(a_profile, ow))
            other[b_inner, :] = np.maximum(other[b_inner, :], _final_resize_profile(a_profile, ow))

def _v74_build_source_scatter_dds_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images, image_count = _v73_collect_regular_images_excluding_paint_and_lm(input_folder, source_paths, selected_coords)
    stats.bitmap_inputs_found = image_count
    paint_by_layer = _v73_collect_paint_layers(input_folder, selected_coords)
    stats.terrain_paint_dds_inputs_found = sum((len(v) for v in paint_by_layer.values()))
    if paint_by_layer:
        layers = sorted(paint_by_layer)
        preview = ', '.join((str(x) for x in layers[:30]))
        if len(layers) > 30:
            preview += f', ... oraz {len(layers) - 30} kolejnych'
        stats.terrain_paint_dds_layers_preview = preview
    if abs(float(settings.angle_deg)) % 360.0 < 1e-09:
        for layer, per_coord in paint_by_layer.items():
            for coord, path in per_coord.items():
                rel_parent = Path('texture') / 'map'
                key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
                outputs[output_bitmap_path_for_multi_key(output_folder, key, coord)] = path.read_bytes()
        stats.terrain_paint_dds_files_written = sum((1 for path in outputs if Path(path).suffix.lower() == '.dds'))
        pass
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if not paint_by_layer:
        stats.warnings.append('Nie znaleziono masek malowania terenu DDS dla wybranych kafli.')
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if np is None:
        stats.warnings.append('NumPy niedostępne — program użyje wolniejszego trybu DDS.')
        return _v73_build_strict_per_layer_dds_outputs(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    target_lookup = {(c.x, c.y) for c in target_coords}
    flip_y = bool(getattr(settings, 'terrain_paint_dds_flip_y', True))
    tile_size = float(settings.tile_size)
    dds_written = 0
    pass
    for layer_i, (layer, per_coord_paths) in enumerate(sorted(paint_by_layer.items()), start=1):
        progress_tick(progress_callback, f'DDS: warstwa {layer}: odczyt źródeł', layer_i, len(paint_by_layer), every=1)
        masks: Dict[core.TileCoord, core.DDSA8Image] = {}
        templates_by_size: Dict[Tuple[int, int], core.DDSA8Image] = {}
        for coord, path in sorted(per_coord_paths.items(), key=lambda item: (item[0].x, item[0].y)):
            try:
                img = core.read_dds_a8(path)
                if not any(img.pixels):
                    continue
                masks[coord] = img
                templates_by_size.setdefault((img.width, img.height), img)
            except Exception as exc:
                stats.terrain_paint_dds_files_skipped += 1
                stats.warnings.append(f'DDS: pominięto {path.name}, błąd odczytu: {exc}')
        if not masks:
            continue
        target_sizes: Dict[core.TileCoord, Tuple[int, int]] = {}
        target_template: Dict[core.TileCoord, core.DDSA8Image] = {}
        scattered_cache = {}
        for source_coord, mask in masks.items():
            scatter = _v74_scatter_points_for_mask(source_coord, mask, settings, flip_y)
            if scatter is None:
                continue
            tx, ty, lx, ly, vals = scatter
            valid = np.array([(int(x), int(y)) in target_lookup for x, y in zip(tx, ty)], dtype=bool)
            if not bool(valid.any()):
                continue
            txv = tx[valid]
            tyv = ty[valid]
            scattered_cache[source_coord] = (txv, tyv, lx[valid], ly[valid], vals[valid])
            for pair in set(zip(txv.tolist(), tyv.tolist())):
                target = core.TileCoord(int(pair[0]), int(pair[1]))
                old = target_sizes.get(target)
                if old is None or mask.width * mask.height > old[0] * old[1]:
                    target_sizes[target] = (mask.width, mask.height)
                    target_template[target] = mask
        if not target_sizes:
            continue
        arrays = {target: np.zeros((h, w), dtype=np.uint8) for target, (w, h) in target_sizes.items()}
        emit_progress(progress_callback, f'DDS: warstwa {layer}: składam {len(target_sizes)} wynikowych tile-i', 0, len(scattered_cache))
        for si, (source_coord, data) in enumerate(scattered_cache.items(), start=1):
            progress_tick(progress_callback, f'DDS: warstwa {layer}: źródło {source_coord.filename()}', si, len(scattered_cache), every=max(1, len(scattered_cache) // 100))
            tx, ty, lx, ly, vals = data
            for pair in set(zip(tx.tolist(), ty.tolist())):
                target = core.TileCoord(int(pair[0]), int(pair[1]))
                arr = arrays.get(target)
                if arr is None:
                    continue
                h, w = arr.shape
                sel = (tx == target.x) & (ty == target.y)
                if not bool(sel.any()):
                    continue
                px = np.floor(np.clip(lx[sel], 0.0, tile_size - 1e-09) / tile_size * w).astype(np.int64)
                if flip_y:
                    py = np.floor((tile_size - np.clip(ly[sel], 1e-09, tile_size)) / tile_size * h).astype(np.int64)
                else:
                    py = np.floor(np.clip(ly[sel], 0.0, tile_size - 1e-09) / tile_size * h).astype(np.int64)
                px = np.clip(px, 0, w - 1)
                py = np.clip(py, 0, h - 1)
                np.maximum.at(arr, (py, px), vals[sel])
        non_right_angle = core.is_non_right_angle(settings.angle_deg)
        if non_right_angle:
            _final_strengthen_dds_seams(arrays, flip_y)
        if non_right_angle and getattr(settings, 'terrain_paint_dds_close_gaps', True):
            grouped_edges = {}
            for edge_target, edge_arr in arrays.items():
                if not bool(edge_arr.any()):
                    continue
                eh, ew = edge_arr.shape
                grouped_edges.setdefault((ew, eh), {})[edge_target] = bytearray(edge_arr.tobytes())
            for (ew, eh), subset in grouped_edges.items():
                core.bleed_dds_edges_between_tiles(subset, ew, eh)
                for edge_target, buf in subset.items():
                    arrays[edge_target][:] = np.frombuffer(bytes(buf), dtype=np.uint8).reshape((eh, ew))
        for target, arr in arrays.items():
            if not bool(arr.any()):
                continue
            pixels = arr.tobytes()
            if non_right_angle and getattr(settings, 'terrain_paint_dds_close_gaps', True):
                pixels = core.close_dds_a8_small_gaps(pixels, arr.shape[1], arr.shape[0], settings)
            if non_right_angle and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                pixels = _np_close_tiny_gaps(pixels, arr.shape[1], arr.shape[0])
            if not any(pixels):
                continue
            rel_parent = Path('texture') / 'map'
            key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(target_template[target], arr.shape[1], arr.shape[0], pixels)
            dds_written += 1
    stats.terrain_paint_dds_files_written = dds_written
    outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
    return outputs
build_multi_rotated_bitmap_outputs = _v74_build_source_scatter_dds_outputs
core.APP_NAME = 'Rotator Kafli'
core.APP_VERSION = '1.0'

def _v10_edge_extend(arr):
    if np is None or arr is None or arr.size == 0:
        return
    h, w = arr.shape
    if w >= 2:
        arr[:, 0] = np.maximum(arr[:, 0], arr[:, 1])
        arr[:, w - 1] = np.maximum(arr[:, w - 1], arr[:, w - 2])
    if h >= 2:
        arr[0, :] = np.maximum(arr[0, :], arr[1, :])
        arr[h - 1, :] = np.maximum(arr[h - 1, :], arr[h - 2, :])

def _v10_resample_index(src_len: int, dst_index: int, dst_len: int) -> int:
    if src_len <= 1 or dst_len <= 1:
        return 0
    return max(0, min(src_len - 1, int(round((dst_index + 0.5) / dst_len * src_len - 0.5))))

def _v10_heal_pair_horizontal(left_arr, right_arr):
    if np is None or left_arr is None or right_arr is None:
        return
    hl, wl = left_arr.shape
    hr, wr = right_arr.shape
    if hl <= 0 or hr <= 0 or wl <= 0 or (wr <= 0):
        return
    for yl in range(hl):
        yr = _v10_resample_index(hr, yl, hl)
        v = max(int(left_arr[yl, wl - 1]), int(right_arr[yr, 0]))
        if wl >= 2:
            v = max(v, int(left_arr[yl, wl - 2]))
        if wr >= 2:
            v = max(v, int(right_arr[yr, 1]))
        if v:
            left_arr[yl, wl - 1] = max(left_arr[yl, wl - 1], v)
            right_arr[yr, 0] = max(right_arr[yr, 0], v)
    for yr in range(hr):
        yl = _v10_resample_index(hl, yr, hr)
        v = max(int(left_arr[yl, wl - 1]), int(right_arr[yr, 0]))
        if wl >= 2:
            v = max(v, int(left_arr[yl, wl - 2]))
        if wr >= 2:
            v = max(v, int(right_arr[yr, 1]))
        if v:
            left_arr[yl, wl - 1] = max(left_arr[yl, wl - 1], v)
            right_arr[yr, 0] = max(right_arr[yr, 0], v)

def _v10_heal_pair_vertical(lower_arr, upper_arr, flip_y: bool):
    if np is None or lower_arr is None or upper_arr is None:
        return
    hl, wl = lower_arr.shape
    hu, wu = upper_arr.shape
    if hl <= 0 or hu <= 0 or wl <= 0 or (wu <= 0):
        return
    if flip_y:
        lower_edge, lower_inner = (0, 1 if hl >= 2 else 0)
        upper_edge, upper_inner = (hu - 1, hu - 2 if hu >= 2 else hu - 1)
    else:
        lower_edge, lower_inner = (hl - 1, hl - 2 if hl >= 2 else hl - 1)
        upper_edge, upper_inner = (0, 1 if hu >= 2 else 0)
    for xl in range(wl):
        xu = _v10_resample_index(wu, xl, wl)
        v = max(int(lower_arr[lower_edge, xl]), int(upper_arr[upper_edge, xu]))
        if hl >= 2:
            v = max(v, int(lower_arr[lower_inner, xl]))
        if hu >= 2:
            v = max(v, int(upper_arr[upper_inner, xu]))
        if v:
            lower_arr[lower_edge, xl] = max(lower_arr[lower_edge, xl], v)
            upper_arr[upper_edge, xu] = max(upper_arr[upper_edge, xu], v)
    for xu in range(wu):
        xl = _v10_resample_index(wl, xu, wu)
        v = max(int(lower_arr[lower_edge, xl]), int(upper_arr[upper_edge, xu]))
        if hl >= 2:
            v = max(v, int(lower_arr[lower_inner, xl]))
        if hu >= 2:
            v = max(v, int(upper_arr[upper_inner, xu]))
        if v:
            lower_arr[lower_edge, xl] = max(lower_arr[lower_edge, xl], v)
            upper_arr[upper_edge, xu] = max(upper_arr[upper_edge, xu], v)

def _v10_heal_dds_tile_seams(arrays: Dict[core.TileCoord, object], flip_y: bool) -> None:
    if np is None:
        return
    for arr in arrays.values():
        _v10_edge_extend(arr)
    coords = sorted(arrays, key=lambda c: (c.x, c.y))
    for coord in coords:
        arr = arrays.get(coord)
        if arr is None:
            continue
        right = arrays.get(core.TileCoord(coord.x + 1, coord.y))
        if right is not None:
            _v10_heal_pair_horizontal(arr, right)
        up = arrays.get(core.TileCoord(coord.x, coord.y + 1))
        if up is not None:
            _v10_heal_pair_vertical(arr, up, flip_y)
    for arr in arrays.values():
        _v10_edge_extend(arr)

def _v10_build_source_scatter_dds_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images, image_count = _v73_collect_regular_images_excluding_paint_and_lm(input_folder, source_paths, selected_coords)
    stats.bitmap_inputs_found = image_count
    paint_by_layer = _v73_collect_paint_layers(input_folder, selected_coords)
    stats.terrain_paint_dds_inputs_found = sum((len(v) for v in paint_by_layer.values()))
    if paint_by_layer:
        layers = sorted(paint_by_layer)
        preview = ', '.join((str(x) for x in layers[:30]))
        if len(layers) > 30:
            preview += f', ... oraz {len(layers) - 30} kolejnych'
        stats.terrain_paint_dds_layers_preview = preview
    if abs(float(settings.angle_deg)) % 360.0 < 1e-09:
        for layer, per_coord in paint_by_layer.items():
            for coord, path in per_coord.items():
                rel_parent = Path('texture') / 'map'
                key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
                outputs[output_bitmap_path_for_multi_key(output_folder, key, coord)] = path.read_bytes()
        stats.terrain_paint_dds_files_written = sum((1 for path in outputs if Path(path).suffix.lower() == '.dds'))
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if not paint_by_layer:
        outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if np is None:
        return _v73_build_strict_per_layer_dds_outputs(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    target_lookup = {(c.x, c.y) for c in target_coords}
    flip_y = bool(getattr(settings, 'terrain_paint_dds_flip_y', True))
    tile_size = float(settings.tile_size)
    dds_written = 0
    for layer_i, (layer, per_coord_paths) in enumerate(sorted(paint_by_layer.items()), start=1):
        progress_tick(progress_callback, f'DDS warstwa {layer}', layer_i, len(paint_by_layer), every=1)
        masks: Dict[core.TileCoord, core.DDSA8Image] = {}
        for coord, path in sorted(per_coord_paths.items(), key=lambda item: (item[0].x, item[0].y)):
            try:
                img = core.read_dds_a8(path)
                if not any(img.pixels):
                    continue
                masks[coord] = img
            except Exception as exc:
                stats.terrain_paint_dds_files_skipped += 1
                stats.warnings.append(f'DDS: pominięto {path.name}, błąd odczytu: {exc}')
        if not masks:
            continue
        target_sizes: Dict[core.TileCoord, Tuple[int, int]] = {}
        target_template: Dict[core.TileCoord, core.DDSA8Image] = {}
        scattered_cache = {}
        for source_coord, mask in masks.items():
            scatter = _v74_scatter_points_for_mask(source_coord, mask, settings, flip_y)
            if scatter is None:
                continue
            tx, ty, lx, ly, vals = scatter
            valid = np.array([(int(x), int(y)) in target_lookup for x, y in zip(tx, ty)], dtype=bool)
            if not bool(valid.any()):
                continue
            txv = tx[valid]
            tyv = ty[valid]
            scattered_cache[source_coord] = (txv, tyv, lx[valid], ly[valid], vals[valid])
            for pair in set(zip(txv.tolist(), tyv.tolist())):
                target = core.TileCoord(int(pair[0]), int(pair[1]))
                old = target_sizes.get(target)
                if old is None or mask.width * mask.height > old[0] * old[1]:
                    target_sizes[target] = (mask.width, mask.height)
                    target_template[target] = mask
        if not target_sizes:
            continue
        arrays = {target: np.zeros((h, w), dtype=np.uint8) for target, (w, h) in target_sizes.items()}
        for source_coord, data in scattered_cache.items():
            tx, ty, lx, ly, vals = data
            for pair in set(zip(tx.tolist(), ty.tolist())):
                target = core.TileCoord(int(pair[0]), int(pair[1]))
                arr = arrays.get(target)
                if arr is None:
                    continue
                h, w = arr.shape
                sel = (tx == target.x) & (ty == target.y)
                if not bool(sel.any()):
                    continue
                px = np.floor(np.clip(lx[sel], 0.0, tile_size - 1e-09) / tile_size * w).astype(np.int64)
                if flip_y:
                    py = np.floor((tile_size - np.clip(ly[sel], 1e-09, tile_size)) / tile_size * h).astype(np.int64)
                else:
                    py = np.floor(np.clip(ly[sel], 0.0, tile_size - 1e-09) / tile_size * h).astype(np.int64)
                px = np.clip(px, 0, w - 1)
                py = np.clip(py, 0, h - 1)
                np.maximum.at(arr, (py, px), vals[sel])
        _v10_heal_dds_tile_seams(arrays, flip_y)
        for target, arr in arrays.items():
            if not bool(arr.any()):
                continue
            pixels = arr.tobytes()
            if core.is_non_right_angle(settings.angle_deg) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                pixels = _np_close_tiny_gaps(pixels, arr.shape[1], arr.shape[0])
            if not any(pixels):
                continue
            rel_parent = Path('texture') / 'map'
            key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(target_template[target], arr.shape[1], arr.shape[0], pixels)
            dds_written += 1
    stats.terrain_paint_dds_files_written = dds_written
    outputs.update(_v65_rotate_regular_images(grouped_images, output_folder, settings, stats, set(target_coords)))
    return outputs
build_multi_rotated_bitmap_outputs = _v10_build_source_scatter_dds_outputs

def _v10_log_start_message(self) -> None:
    self.write_log('Rotator Kafli 1.0 — gotowy.\n')
try:
    RotatorKafliV5App._log_start_message = _v10_log_start_message
except Exception:
    pass
core.APP_NAME = 'Rotator Kafli'
core.APP_VERSION = '1.0'
APP_VERSION = '1.0'

def _v10_scatter_points_for_mask(source_coord: core.TileCoord, mask: core.DDSA8Image, settings: core.RotateSettings, flip_y: bool):
    if np is None:
        return None
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    py, px = np.nonzero(arr)
    if py.size == 0:
        return None
    base_vals = arr[py, px]
    if core.is_non_right_angle(settings.angle_deg):
        offsets = ((0.5, 0.5), (0.2, 0.5), (0.8, 0.5), (0.5, 0.2), (0.5, 0.8))
    else:
        offsets = ((0.5, 0.5),)
    px_parts = []
    py_parts = []
    val_parts = []
    for ox, oy in offsets:
        px_parts.append(px.astype(np.float64) + ox)
        py_parts.append(py.astype(np.float64) + oy)
        val_parts.append(base_vals)
    px_all = np.concatenate(px_parts)
    py_all = np.concatenate(py_parts)
    vals = np.concatenate(val_parts)
    tile_size = float(settings.tile_size)
    local_x = px_all / float(mask.width) * tile_size
    if flip_y:
        local_y = tile_size - py_all / float(mask.height) * tile_size
    else:
        local_y = py_all / float(mask.height) * tile_size
    gx = source_coord.x * tile_size + local_x
    gy = source_coord.y * tile_size + local_y
    angle = math.radians(core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = gx - settings.pivot_x
    dy = gy - settings.pivot_y
    nx = settings.pivot_x + dx * cos_a - dy * sin_a
    ny = settings.pivot_y + dx * sin_a + dy * cos_a
    tx = np.floor(nx / tile_size).astype(np.int64)
    ty = np.floor(ny / tile_size).astype(np.int64)
    lx = nx - tx * tile_size
    ly = ny - ty * tile_size
    return (tx, ty, lx, ly, vals)

def _v10_close_tiny_gaps(mask_bytes: bytes, width: int, height: int) -> bytes:
    if np is None or width < 3 or height < 3 or (not mask_bytes):
        return bytes(mask_bytes)
    arr = np.frombuffer(mask_bytes, dtype=np.uint8).reshape((height, width))
    src = arr > 0
    if not bool(src.any()):
        return bytes(mask_bytes)
    pad = np.pad(src, 1, mode='constant', constant_values=False)
    dil = np.zeros_like(src, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            dil |= pad[dy:dy + height, dx:dx + width]
    pad2 = np.pad(dil, 1, mode='edge')
    closed = np.ones_like(src, dtype=bool)
    for dy in range(3):
        for dx in range(3):
            closed &= pad2[dy:dy + height, dx:dx + width]
    out = np.where(closed, 255, 0).astype(np.uint8)
    return out.tobytes()
_v74_scatter_points_for_mask = _v10_scatter_points_for_mask
_np_close_tiny_gaps = _v10_close_tiny_gaps

def _v10_clean_log_start(self) -> None:
    self.write_log('Gotowe. Wybierz mapę, sprawdź plan i kliknij Start.\n')
try:
    RotatorKafliV5App._log_start_message = _v10_clean_log_start
except Exception:
    pass
core.APP_VERSION = '1.0'

def _v10_parse_dds_a8_bytes(data: bytes, source_path: Optional[Path]=None) -> core.DDSA8Image:
    if len(data) < 128 or data[:4] != b'DDS ':
        raise ValueError('invalid DDS')
    height = int.from_bytes(data[12:16], 'little')
    width = int.from_bytes(data[16:20], 'little')
    payload_len = width * height
    if width <= 0 or height <= 0 or len(data) < 128 + payload_len:
        raise ValueError('invalid DDS size')
    return core.DDSA8Image(width, height, data[:128], data[128:128 + payload_len], source_path)

def _v10_resample_profile(profile, out_len: int):
    if not profile or out_len <= 0:
        return [0] * max(0, out_len)
    if len(profile) == out_len:
        return list(profile)
    if out_len == 1:
        return [max(profile)]
    src_len = len(profile)
    return [profile[min(src_len - 1, max(0, int(round(i * (src_len - 1) / (out_len - 1)))))] for i in range(out_len)]

def _v10_edge_depth(length: int) -> int:
    if length >= 512:
        return 3
    return 2

def _v10_vertical_profile(pixels: bytearray, width: int, height: int, side: str) -> list[int]:
    depth = min(_v10_edge_depth(width), width)
    out = []
    if side == 'left':
        cols = range(depth)
    else:
        cols = range(width - depth, width)
    for y in range(height):
        m = 0
        base = y * width
        for x in cols:
            v = pixels[base + x]
            if v > m:
                m = v
        out.append(m)
    return out

def _v10_horizontal_profile(pixels: bytearray, width: int, height: int, edge: str, flip_y: bool) -> list[int]:
    depth = min(_v10_edge_depth(height), height)
    if edge == 'top':
        rows = range(depth) if flip_y else range(height - depth, height)
    else:
        rows = range(height - depth, height) if flip_y else range(depth)
    out = []
    for x in range(width):
        m = 0
        for y in rows:
            v = pixels[y * width + x]
            if v > m:
                m = v
        out.append(m)
    return out

def _v10_fill_vertical(pixels: bytearray, width: int, height: int, side: str, profile: list[int]) -> None:
    depth = min(_v10_edge_depth(width), width)
    prof = _v10_resample_profile(profile, height)
    if side == 'left':
        cols = range(depth)
    else:
        cols = range(width - depth, width)
    for y, val in enumerate(prof):
        if val <= 0:
            continue
        base = y * width
        for x in cols:
            idx = base + x
            if val > pixels[idx]:
                pixels[idx] = val

def _v10_fill_horizontal(pixels: bytearray, width: int, height: int, edge: str, profile: list[int], flip_y: bool) -> None:
    depth = min(_v10_edge_depth(height), height)
    prof = _v10_resample_profile(profile, width)
    if edge == 'top':
        rows = range(depth) if flip_y else range(height - depth, height)
    else:
        rows = range(height - depth, height) if flip_y else range(depth)
    for x, val in enumerate(prof):
        if val <= 0:
            continue
        for y in rows:
            idx = y * width + x
            if val > pixels[idx]:
                pixels[idx] = val

def _v10_repair_dds_seams(outputs: Dict[Path, bytes], output_folder: Path, target_coords: Iterable[core.TileCoord], settings: core.RotateSettings) -> Dict[Path, bytes]:
    if not core.is_non_right_angle(float(settings.angle_deg)):
        return outputs
    target_set = {(c.x, c.y) for c in target_coords}
    if not target_set:
        return outputs
    groups: Dict[int, Dict[core.TileCoord, dict]] = {}
    for path, data in list(outputs.items()):
        if path.suffix.lower() != '.dds' or core.terrain_paint_dds_layer_for_path(path) is None:
            continue
        m = core.TERRAIN_PAINT_DDS_RE.match(path.name)
        if not m:
            continue
        coord = core.TileCoord(int(m.group(1)), int(m.group(2)))
        layer = int(m.group(3))
        try:
            img = _v10_parse_dds_a8_bytes(data, path)
        except Exception:
            continue
        groups.setdefault(layer, {})[coord] = {'path': path, 'img': img, 'pixels': bytearray(img.pixels), 'created': False}
    if not groups:
        return outputs
    flip_y = bool(getattr(settings, 'terrain_paint_dds_flip_y', True))
    rel_parent = Path('texture') / 'map'
    for layer, entries in groups.items():
        original_coords = list(entries.keys())

        def ensure_entry(coord: core.TileCoord, template_entry: dict):
            if coord in entries:
                return entries[coord]
            if (coord.x, coord.y) not in target_set:
                return None
            img = template_entry['img']
            key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
            path = output_bitmap_path_for_multi_key(output_folder, key, coord)
            entry = {'path': path, 'img': img, 'pixels': bytearray(img.width * img.height), 'created': True}
            entries[coord] = entry
            return entry
        for coord in original_coords:
            entry = entries.get(coord)
            if entry is None:
                continue
            pix = entry['pixels']
            img = entry['img']
            if not any(pix):
                continue
            prof = _v10_vertical_profile(pix, img.width, img.height, 'right')
            if any(prof):
                neigh = core.TileCoord(coord.x + 1, coord.y)
                nentry = ensure_entry(neigh, entry)
                if nentry is not None:
                    _v10_fill_vertical(nentry['pixels'], nentry['img'].width, nentry['img'].height, 'left', prof)
            prof = _v10_vertical_profile(pix, img.width, img.height, 'left')
            if any(prof):
                neigh = core.TileCoord(coord.x - 1, coord.y)
                nentry = ensure_entry(neigh, entry)
                if nentry is not None:
                    _v10_fill_vertical(nentry['pixels'], nentry['img'].width, nentry['img'].height, 'right', prof)
            prof = _v10_horizontal_profile(pix, img.width, img.height, 'top', flip_y)
            if any(prof):
                neigh = core.TileCoord(coord.x, coord.y + 1)
                nentry = ensure_entry(neigh, entry)
                if nentry is not None:
                    _v10_fill_horizontal(nentry['pixels'], nentry['img'].width, nentry['img'].height, 'bottom', prof, flip_y)
            prof = _v10_horizontal_profile(pix, img.width, img.height, 'bottom', flip_y)
            if any(prof):
                neigh = core.TileCoord(coord.x, coord.y - 1)
                nentry = ensure_entry(neigh, entry)
                if nentry is not None:
                    _v10_fill_horizontal(nentry['pixels'], nentry['img'].width, nentry['img'].height, 'top', prof, flip_y)
        for coord, entry in entries.items():
            pixels = bytes(entry['pixels'])
            if not any(pixels):
                outputs.pop(entry['path'], None)
                continue
            img = entry['img']
            if core.is_non_right_angle(settings.angle_deg) and getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                if np is not None:
                    pixels = _np_close_tiny_gaps(pixels, img.width, img.height)
                else:
                    pixels = core.close_tiny_dds_mask_gaps(pixels, img.width, img.height)
            outputs[entry['path']] = core.dds_a8_to_bytes_with_size(img, img.width, img.height, pixels)
    return outputs
_v10_previous_bitmap_builder = build_multi_rotated_bitmap_outputs

def _v10_build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs = _v10_previous_bitmap_builder(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
    outputs = _v10_repair_dds_seams(outputs, output_folder, target_coords, settings)
    stats.warnings = [w for w in stats.warnings if not str(w).startswith('DDS v') and 'NumPy' not in str(w)]
    stats.terrain_paint_dds_files_written = sum((1 for path in outputs if Path(path).suffix.lower() == '.dds'))
    return outputs
build_multi_rotated_bitmap_outputs = _v10_build_multi_rotated_bitmap_outputs

def _v10_quiet_start_message(self) -> None:
    self.write_log('Rotator Kafli 1.0 — gotowy.\n')
try:
    RotatorKafliV5App._log_start_message = _v10_quiet_start_message
except Exception:
    pass


# ===== Rotator Kafli 1.1: przesuwanie kafli / mapy =====
APP_VERSION = '1.1'
core.APP_VERSION = '1.1'

_v11_old_rotate_point = rotate_point
_v11_old_inverse_rotate_point = inverse_rotate_point
_v11_old_rotate_global_point = rotate_global_point
_v11_previous_bitmap_builder = build_multi_rotated_bitmap_outputs
_v11_previous_handle_worker_done = getattr(RotatorKafliV5App, '_handle_worker_done', None)


def _v11_shift_values(settings) -> Tuple[float, float]:
    return (float(getattr(settings, 'translate_x', 0.0) or 0.0), float(getattr(settings, 'translate_y', 0.0) or 0.0))


def _v11_has_shift(settings) -> bool:
    dx, dy = _v11_shift_values(settings)
    return abs(dx) > 1e-9 or abs(dy) > 1e-9


def rotate_point(x: float, y: float, settings: RotateSettings) -> Tuple[float, float]:
    nx, ny = _v11_old_rotate_point(x, y, settings)
    dx, dy = _v11_shift_values(settings)
    return (nx + dx, ny + dy)


def inverse_rotate_point(global_like_x: float, global_like_y: float, settings: RotateSettings) -> Tuple[float, float]:
    dx, dy = _v11_shift_values(settings)
    return _v11_old_inverse_rotate_point(global_like_x - dx, global_like_y - dy, settings)


def rotate_global_point(x: float, y: float, settings: core.RotateSettings) -> Tuple[float, float]:
    nx, ny = _v11_old_rotate_global_point(x, y, settings)
    dx, dy = _v11_shift_values(settings)
    return (nx + dx, ny + dy)


def inverse_rotate_global_point(x: float, y: float, settings: core.RotateSettings) -> Tuple[float, float]:
    tx, ty = _v11_shift_values(settings)
    x -= tx
    y -= ty
    angle = math.radians(-core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = x - settings.pivot_x
    dy = y - settings.pivot_y
    return (settings.pivot_x + dx * cos_a - dy * sin_a, settings.pivot_y + dx * sin_a + dy * cos_a)


def _v11_dds_needs_safety(settings: core.RotateSettings) -> bool:
    return _v11_has_shift(settings) or (abs(float(getattr(settings, 'angle_deg', 0.0))) % 360.0 > 1e-7 and abs(float(getattr(settings, 'angle_deg', 0.0))) % 90.0 > 1e-7)

core.rotate_point = rotate_point
core.inverse_rotate_point = inverse_rotate_point
core.dds_needs_resampling_safety = _v11_dds_needs_safety


def _v11_scatter_points_for_mask(source_coord: core.TileCoord, mask: core.DDSA8Image, settings: core.RotateSettings, flip_y: bool):
    if np is None:
        return None
    arr = np.frombuffer(mask.pixels, dtype=np.uint8).reshape((mask.height, mask.width))
    py, px = np.nonzero(arr)
    if py.size == 0:
        return None
    base_vals = arr[py, px]
    if core.is_non_right_angle(settings.angle_deg) or _v11_has_shift(settings):
        offsets = ((0.5, 0.5), (0.2, 0.5), (0.8, 0.5), (0.5, 0.2), (0.5, 0.8))
    else:
        offsets = ((0.5, 0.5),)
    px_parts = []
    py_parts = []
    val_parts = []
    for ox, oy in offsets:
        px_parts.append(px.astype(np.float64) + ox)
        py_parts.append(py.astype(np.float64) + oy)
        val_parts.append(base_vals)
    px_all = np.concatenate(px_parts)
    py_all = np.concatenate(py_parts)
    vals = np.concatenate(val_parts)
    tile_size = float(settings.tile_size)
    local_x = px_all / float(mask.width) * tile_size
    if flip_y:
        local_y = tile_size - py_all / float(mask.height) * tile_size
    else:
        local_y = py_all / float(mask.height) * tile_size
    gx = source_coord.x * tile_size + local_x
    gy = source_coord.y * tile_size + local_y
    angle = math.radians(core.position_math_angle_deg(settings))
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    dx = gx - settings.pivot_x
    dy = gy - settings.pivot_y
    sx, sy = _v11_shift_values(settings)
    nx = settings.pivot_x + dx * cos_a - dy * sin_a + sx
    ny = settings.pivot_y + dx * sin_a + dy * cos_a + sy
    tx = np.floor(nx / tile_size).astype(np.int64)
    ty = np.floor(ny / tile_size).astype(np.int64)
    lx = nx - tx * tile_size
    ly = ny - ty * tile_size
    return (tx, ty, lx, ly, vals)

try:
    _v10_scatter_points_for_mask = _v11_scatter_points_for_mask
    _v74_scatter_points_for_mask = _v11_scatter_points_for_mask
except Exception:
    pass


def _v11_rotate_regular_images_shift(grouped_images: Dict[Tuple[Path, str, str, str], Dict[core.TileCoord, Path]], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, target_lookup: set[core.TileCoord]) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    image_input_count = sum((len(v) for v in grouped_images.values()))
    if not grouped_images:
        stats.bitmap_files_written = 0
        return outputs
    if core.Image is None:
        stats.bitmap_files_skipped += image_input_count
        return outputs
    save_format_by_ext = {'.bmp': 'BMP', '.png': 'PNG', '.tga': 'TGA', '.jpg': 'JPEG', '.jpeg': 'JPEG'}
    written = 0
    for key, per_coord_paths in grouped_images.items():
        try:
            images = {coord: core.Image.open(path).convert('RGBA') for coord, path in per_coord_paths.items()}
            if not images:
                continue
            first = next(iter(images.values()))
            width, height = first.size
            source_targets = set()
            for source_coord in images:
                source_targets.update(rotated_footprint_tile_coords_global(source_coord, settings))
            group_targets = sorted(source_targets & target_lookup, key=lambda c: (c.x, c.y))
            for target in group_targets:
                out = core.Image.new('RGBA', (width, height), (0, 0, 0, 0))
                px_step = settings.tile_size / width
                py_step = settings.tile_size / height
                for py in range(height):
                    global_y = target.y * settings.tile_size + (settings.tile_size - (py + 0.5) * py_step)
                    for px in range(width):
                        global_x = target.x * settings.tile_size + (px + 0.5) * px_step
                        src_x, src_y = inverse_rotate_global_point(global_x, global_y, settings)
                        src_tile_x = math.floor(src_x / settings.tile_size)
                        src_tile_y = math.floor(src_y / settings.tile_size)
                        img = images.get(core.TileCoord(int(src_tile_x), int(src_tile_y)))
                        if img is None:
                            continue
                        local_x = src_x - src_tile_x * settings.tile_size
                        local_y = src_y - src_tile_y * settings.tile_size
                        if -core.EPSILON <= local_x <= settings.tile_size + core.EPSILON and -core.EPSILON <= local_y <= settings.tile_size + core.EPSILON:
                            src_px = min(max(local_x, 0.0), settings.tile_size) / settings.tile_size * width - 0.5
                            src_py = (settings.tile_size - min(max(local_y, 0.0), settings.tile_size)) / settings.tile_size * height - 0.5
                            out.putpixel((px, py), core.sample_image_bilinear(img, src_px, src_py))
                if out.getbbox():
                    ext = key[3]
                    fmt = save_format_by_ext.get(ext, 'PNG')
                    buffer = BytesIO()
                    out.save(buffer, format=fmt)
                    outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = buffer.getvalue()
                    written += 1
        except Exception as exc:
            stats.bitmap_files_skipped += len(per_coord_paths)
            stats.warnings.append(f'Nie udało się przesunąć grupy bitmap {key}: {exc}')
    stats.bitmap_files_written = written
    return outputs


def _v11_build_shift_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    outputs: Dict[Path, bytes] = {}
    if not settings.rotate_companion_bitmaps:
        return outputs
    grouped_images, image_count = _v73_collect_regular_images_excluding_paint_and_lm(input_folder, source_paths, selected_coords)
    stats.bitmap_inputs_found = image_count
    paint_by_layer = _v73_collect_paint_layers(input_folder, selected_coords)
    stats.terrain_paint_dds_inputs_found = sum((len(v) for v in paint_by_layer.values()))
    if paint_by_layer:
        layers = sorted(paint_by_layer)
        preview = ', '.join((str(x) for x in layers[:30]))
        if len(layers) > 30:
            preview += f', ... oraz {len(layers) - 30} kolejnych'
        stats.terrain_paint_dds_layers_preview = preview
    if not paint_by_layer:
        outputs.update(_v11_rotate_regular_images_shift(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    if np is None:
        stats.warnings.append('NumPy niedostępne — DDS-y zostaną pominięte w trybie przesuwania.')
        stats.terrain_paint_dds_files_skipped += stats.terrain_paint_dds_inputs_found
        outputs.update(_v11_rotate_regular_images_shift(grouped_images, output_folder, settings, stats, set(target_coords)))
        return outputs
    target_lookup = {(c.x, c.y) for c in target_coords}
    flip_y = bool(getattr(settings, 'terrain_paint_dds_flip_y', True))
    tile_size = float(settings.tile_size)
    dds_written = 0
    for layer_i, (layer, per_coord_paths) in enumerate(sorted(paint_by_layer.items()), start=1):
        progress_tick(progress_callback, f'DDS przesuwanie: warstwa {layer}: odczyt źródeł', layer_i, len(paint_by_layer), every=1)
        masks: Dict[core.TileCoord, core.DDSA8Image] = {}
        for coord, path in sorted(per_coord_paths.items(), key=lambda item: (item[0].x, item[0].y)):
            try:
                img = core.read_dds_a8(path)
                if any(img.pixels):
                    masks[coord] = img
            except Exception as exc:
                stats.terrain_paint_dds_files_skipped += 1
                stats.warnings.append(f'DDS: pominięto {path.name}, błąd odczytu: {exc}')
        if not masks:
            continue
        target_sizes: Dict[core.TileCoord, Tuple[int, int]] = {}
        target_template: Dict[core.TileCoord, core.DDSA8Image] = {}
        scattered_cache = {}
        for source_coord, mask in masks.items():
            scatter = _v11_scatter_points_for_mask(source_coord, mask, settings, flip_y)
            if scatter is None:
                continue
            tx, ty, lx, ly, vals = scatter
            valid = np.array([(int(x), int(y)) in target_lookup for x, y in zip(tx, ty)], dtype=bool)
            if not bool(valid.any()):
                continue
            txv = tx[valid]
            tyv = ty[valid]
            scattered_cache[source_coord] = (txv, tyv, lx[valid], ly[valid], vals[valid])
            for pair in set(zip(txv.tolist(), tyv.tolist())):
                target = core.TileCoord(int(pair[0]), int(pair[1]))
                old = target_sizes.get(target)
                if old is None or mask.width * mask.height > old[0] * old[1]:
                    target_sizes[target] = (mask.width, mask.height)
                    target_template[target] = mask
        if not target_sizes:
            continue
        arrays = {target: np.zeros((h, w), dtype=np.uint8) for target, (w, h) in target_sizes.items()}
        for si, (source_coord, data) in enumerate(scattered_cache.items(), start=1):
            progress_tick(progress_callback, f'DDS przesuwanie: warstwa {layer}: {source_coord.filename()}', si, len(scattered_cache), every=max(1, len(scattered_cache) // 100))
            tx, ty, lx, ly, vals = data
            for pair in set(zip(tx.tolist(), ty.tolist())):
                target = core.TileCoord(int(pair[0]), int(pair[1]))
                arr = arrays.get(target)
                if arr is None:
                    continue
                h, w = arr.shape
                sel = (tx == target.x) & (ty == target.y)
                if not bool(sel.any()):
                    continue
                px = np.floor(np.clip(lx[sel], 0.0, tile_size - 1e-09) / tile_size * w).astype(np.int64)
                if flip_y:
                    py = np.floor((tile_size - np.clip(ly[sel], 1e-09, tile_size)) / tile_size * h).astype(np.int64)
                else:
                    py = np.floor(np.clip(ly[sel], 0.0, tile_size - 1e-09) / tile_size * h).astype(np.int64)
                px = np.clip(px, 0, w - 1)
                py = np.clip(py, 0, h - 1)
                np.maximum.at(arr, (py, px), vals[sel])
        if getattr(settings, 'terrain_paint_dds_close_gaps', True):
            try:
                _final_strengthen_dds_seams(arrays, flip_y)
            except Exception:
                pass
        for target, arr in arrays.items():
            if not bool(arr.any()):
                continue
            pixels = arr.tobytes()
            if getattr(settings, 'terrain_paint_dds_binary_output', True):
                pixels = core.binarize_dds_a8_mask(pixels)
            if getattr(settings, 'terrain_paint_dds_close_tiny_gaps', True):
                pixels = _np_close_tiny_gaps(pixels, arr.shape[1], arr.shape[0]) if np is not None else core.close_tiny_dds_mask_gaps(pixels, arr.shape[1], arr.shape[0])
            if not any(pixels):
                continue
            rel_parent = Path('texture') / 'map'
            key = (rel_parent, 'mapname', f'.{layer}.dds', '.dds')
            outputs[output_bitmap_path_for_multi_key(output_folder, key, target)] = core.dds_a8_to_bytes_with_size(target_template[target], arr.shape[1], arr.shape[0], pixels)
            dds_written += 1
    stats.terrain_paint_dds_files_written = dds_written
    outputs.update(_v11_rotate_regular_images_shift(grouped_images, output_folder, settings, stats, set(target_coords)))
    return outputs


def _v11_build_multi_rotated_bitmap_outputs(input_folder: Path, source_paths: Dict[core.TileCoord, Path], selected_coords: Sequence[core.TileCoord], target_coords: Iterable[core.TileCoord], output_folder: Path, settings: core.RotateSettings, stats: core.RotationStats, progress_callback: ProgressCallback=None) -> Dict[Path, bytes]:
    if _v11_has_shift(settings):
        outputs = _v11_build_shift_bitmap_outputs(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)
        try:
            outputs = _v10_repair_dds_seams(outputs, output_folder, target_coords, settings)
        except Exception:
            pass
        stats.warnings = [w for w in stats.warnings if not str(w).startswith('DDS v')]
        stats.terrain_paint_dds_files_written = sum((1 for path in outputs if Path(path).suffix.lower() == '.dds'))
        return outputs
    return _v11_previous_bitmap_builder(input_folder, source_paths, selected_coords, target_coords, output_folder, settings, stats, progress_callback)

build_multi_rotated_bitmap_outputs = _v11_build_multi_rotated_bitmap_outputs


def _v11_tag_number(text: str) -> str:
    try:
        value = float(str(text).strip().replace(',', '.'))
        if abs(value) < 1e-9:
            return '0'
        out = f'{value:g}'
    except Exception:
        out = str(text).strip() or '0'
    return out.replace('-', 'minus').replace('+', 'plus').replace('.', 'p').replace(',', 'p')


class RotatorKafliV11App(RotatorKafliV5App):

    def _ensure_shift_vars(self) -> None:
        if hasattr(self, 'shift_dx_var'):
            return
        self.shift_multi_mode_var = tk.BooleanVar(value=True)
        self.shift_input_folder_var = tk.StringVar()
        self.shift_tile_selection_var = tk.StringVar(value='')
        self.shift_input_var = tk.StringVar()
        self.shift_output_folder_var = tk.StringVar()
        self.shift_dx_var = tk.StringVar(value='0')
        self.shift_dy_var = tk.StringVar(value='0')
        self.shift_tile_size_var = tk.StringVar(value=f'{core.DEFAULT_TILE_SIZE:g}')
        self.shift_precision_var = tk.StringVar(value=str(core.DEFAULT_PRECISION))
        self.shift_rotate_objects_var = tk.BooleanVar(value=True)
        self.shift_rotate_splines_var = tk.BooleanVar(value=True)
        self.shift_move_attachments_var = tk.BooleanVar(value=True)
        self.shift_move_repeaters_var = tk.BooleanVar(value=True)
        self.shift_move_attachobj_var = tk.BooleanVar(value=True)
        self.shift_rotate_terrain_var = tk.BooleanVar(value=True)
        self.shift_rotate_bitmaps_var = tk.BooleanVar(value=True)
        self.shift_generate_rdy_var = tk.BooleanVar(value=True)
        self.shift_copy_map_resources_var = tk.BooleanVar(value=True)
        self.shift_generate_prt_var = tk.BooleanVar(value=True)
        self.shift_overwrite_var = tk.BooleanVar(value=False)
        self.shift_backup_var = tk.BooleanVar(value=True)
        self.shift_terrain_height_bias_var = tk.StringVar(value=f'{core.DEFAULT_TERRAIN_HEIGHT_BIAS:g}')
        self.shift_flat_fallback_var = tk.BooleanVar(value=False)
        self.shift_dds_flip_y_var = tk.BooleanVar(value=True)
        self.shift_dds_close_gaps_var = tk.BooleanVar(value=True)

    def _build_ui(self) -> None:
        self._ensure_terrain_paint_option_vars()
        self._ensure_shift_vars()
        self._apply_dark_theme()
        c = self.colors
        root = ttk.Frame(self, style='Root.TFrame', padding=(14, 12, 14, 12))
        root.pack(fill=tk.BOTH, expand=True)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)
        header = ttk.Frame(root, style='Root.TFrame')
        header.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        header.columnconfigure(0, weight=1)
        title_box = ttk.Frame(header, style='Root.TFrame')
        title_box.grid(row=0, column=0, sticky='w')
        ttk.Label(title_box, text=core.APP_NAME, style='Title.TLabel').pack(side=tk.LEFT)
        ttk.Label(title_box, text='1.1', style='Pill.TLabel').pack(side=tk.LEFT, padx=(12, 0), pady=(6, 0))
        ttk.Label(header, text='Obracanie i przesuwanie map OMSI 2 z obiektami, splinami, terenem, DDS, entry pointami i station linkami.', style='Subtitle.TLabel').grid(row=1, column=0, sticky='w', pady=(2, 0))
        main = ttk.Frame(root, style='Root.TFrame')
        main.grid(row=1, column=0, sticky='nsew')
        main.columnconfigure(0, weight=0, minsize=530)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)
        controls = ttk.Frame(main, style='Panel.TFrame', padding=(10, 10))
        controls.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
        controls.rowconfigure(0, weight=1)
        controls.columnconfigure(0, weight=1)
        self.main_mode_notebook = ttk.Notebook(controls, style='Dark.TNotebook')
        self.main_mode_notebook.grid(row=0, column=0, sticky='nsew')
        rotator_page = ttk.Frame(self.main_mode_notebook, style='Panel.TFrame', padding=(0, 0))
        shift_page = ttk.Frame(self.main_mode_notebook, style='Panel.TFrame', padding=(0, 0))
        self.main_mode_notebook.add(rotator_page, text='Rotator')
        self.main_mode_notebook.add(shift_page, text='Przesuwanie')
        rotator_page.columnconfigure(0, weight=1)
        rotator_page.rowconfigure(0, weight=1)
        notebook = ttk.Notebook(rotator_page, style='Dark.TNotebook')
        notebook.grid(row=0, column=0, sticky='nsew')
        files_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        rotate_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        terrain_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        advanced_tab = ttk.Frame(notebook, style='Panel.TFrame', padding=(10, 10))
        for tab in (files_tab, rotate_tab, terrain_tab, advanced_tab):
            tab.columnconfigure(0, weight=1)
        notebook.add(files_tab, text='Pliki')
        notebook.add(rotate_tab, text='Obrót')
        notebook.add(terrain_tab, text='Teren')
        notebook.add(advanced_tab, text='Zapis')
        self._build_files_tab(files_tab)
        self._build_rotate_tab(rotate_tab)
        self._build_terrain_tab(terrain_tab)
        self._build_advanced_tab(advanced_tab)
        self._build_shift_page(shift_page)
        report_panel = ttk.Frame(main, style='Panel.TFrame', padding=(10, 10))
        report_panel.grid(row=0, column=1, sticky='nsew')
        report_panel.columnconfigure(0, weight=1)
        report_panel.rowconfigure(0, weight=1)
        log_frame = ttk.LabelFrame(report_panel, text='Komunikaty', style='Card.TLabelframe', padding=(8, 8))
        log_frame.grid(row=0, column=0, sticky='nsew')
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        self.log = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=20, font=('Consolas', 10), bg=c['log_bg'], fg=c['fg'], insertbackground=c['fg'], selectbackground=c['selection'], selectforeground=c['fg'], relief=tk.FLAT, borderwidth=0, padx=10, pady=10)
        self.log.grid(row=0, column=0, sticky='nsew')
        action_bar = ttk.Frame(report_panel, style='Panel.TFrame')
        action_bar.grid(row=1, column=0, sticky='ew', pady=(10, 0))
        for i in range(5):
            action_bar.columnconfigure(i, weight=1 if i in (0, 1) else 0)
        ttk.Button(action_bar, text='Sprawdź przed zapisem', command=self.preview_active, style='TButton').grid(row=0, column=0, sticky='ew', padx=(0, 8))
        ttk.Button(action_bar, text='Start', command=self.save_active, style='Accent.TButton').grid(row=0, column=1, sticky='ew', padx=(0, 8))
        ttk.Button(action_bar, text='Wyczyść', command=self.clear_log, style='Ghost.TButton').grid(row=0, column=2, sticky='ew', padx=(0, 8))
        ttk.Button(action_bar, text='Zamknij', command=self.destroy, style='Danger.TButton').grid(row=0, column=3, sticky='ew')
        self.on_use_center_changed()

    def _build_shift_page(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)
        shift_tabs = ttk.Notebook(parent, style='Dark.TNotebook')
        shift_tabs.grid(row=0, column=0, sticky='nsew')
        files_tab = ttk.Frame(shift_tabs, style='Panel.TFrame', padding=(10, 10))
        move_tab = ttk.Frame(shift_tabs, style='Panel.TFrame', padding=(10, 10))
        content_tab = ttk.Frame(shift_tabs, style='Panel.TFrame', padding=(10, 10))
        terrain_tab = ttk.Frame(shift_tabs, style='Panel.TFrame', padding=(10, 10))
        save_tab = ttk.Frame(shift_tabs, style='Panel.TFrame', padding=(10, 10))
        for tab in (files_tab, move_tab, content_tab, terrain_tab, save_tab):
            tab.columnconfigure(0, weight=1)
        shift_tabs.add(files_tab, text='Pliki')
        shift_tabs.add(move_tab, text='Przesunięcie')
        shift_tabs.add(content_tab, text='Zawartość')
        shift_tabs.add(terrain_tab, text='Teren / DDS')
        shift_tabs.add(save_tab, text='Zapis')
        mode = self._card(files_tab, 'Co przesuwać')
        mode.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        self._check(mode, 'Przesuń całą mapę lub wiele kafli naraz', self.shift_multi_mode_var, row=0, column=0, columnspan=3)
        ttk.Label(mode, text='Zostaw listę kafli pustą, żeby przesunąć całą aktywną mapę z global.cfg. Wpisz kafle tylko dla fragmentu.', style='CardMuted.TLabel', wraplength=470).grid(row=1, column=0, columnspan=3, sticky='w', pady=(4, 6))
        self._path_row(mode, 2, 'Folder mapy OMSI', self.shift_input_folder_var, 'Folder', self.choose_shift_input_folder)
        ttk.Label(mode, text='Lista kafli', style='Card.TLabel').grid(row=3, column=0, sticky='w', padx=(0, 8), pady=5)
        ttk.Entry(mode, textvariable=self.shift_tile_selection_var, style='Dark.TEntry').grid(row=3, column=1, sticky='ew', pady=5)
        self._path_row(mode, 4, 'Pojedynczy kafel .map', self.shift_input_var, 'Wybierz', self.choose_shift_input_file)
        ttk.Label(mode, text='Tryb folderu jest do całej mapy albo kilku kafli. Pojedynczy plik .map wybieraj tylko do szybkiego testu jednego kafla.', style='CardMuted.TLabel', wraplength=470).grid(row=5, column=0, columnspan=3, sticky='w', pady=(4, 0))
        files = self._card(files_tab, 'Wynik')
        files.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        self._path_row(files, 0, 'Nowy folder wyniku', self.shift_output_folder_var, 'Folder', self.choose_shift_output_folder)
        ttk.Button(files, text='Zaproponuj folder', command=self.auto_shift_output_folder, style='Accent.TButton').grid(row=1, column=1, sticky='w', pady=(7, 2))
        ttk.Label(files, text='Najbezpieczniej zapisuj wynik do nowego pustego folderu obok oryginalnej mapy.', style='CardMuted.TLabel', wraplength=470).grid(row=2, column=0, columnspan=3, sticky='w', pady=(6, 0))
        move = self._card(move_tab, 'Przesunięcie')
        move.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        for col in range(2):
            move.columnconfigure(col, weight=1)
        self._number_field(move, 0, 0, 'Przesuń X', self.shift_dx_var, suffix='m')
        self._number_field(move, 0, 1, 'Przesuń Y', self.shift_dy_var, suffix='m')
        self._number_field(move, 1, 0, 'Rozmiar kafla', self.shift_tile_size_var, suffix='m')
        self._number_field(move, 1, 1, 'Cyfry po przecinku', self.shift_precision_var)
        ttk.Label(move, text='X dodatni przesuwa w prawo. Y dodatni przesuwa w górę układu mapy. Możesz wpisać też wartości ujemne, np. -46 oraz -86.', style='CardMuted.TLabel', wraplength=470).grid(row=2, column=0, columnspan=2, sticky='w', pady=(6, 0))
        examples = self._card(move_tab, 'Szybka podpowiedź')
        examples.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        ttk.Label(examples, text='Program nie obraca kierunku obiektów ani splinów w tym trybie. Zmienia tylko pozycję, a gdy element wyjdzie poza kafel, przenosi go do właściwego tile_X_Y.map.', style='CardMuted.TLabel', wraplength=470).grid(row=0, column=0, sticky='w')
        content = self._card(content_tab, 'Co przenieść razem z mapą')
        content.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        self._check(content, '[object]', self.shift_rotate_objects_var, row=0, column=0)
        self._check(content, '[spline] / [spline_h]', self.shift_rotate_splines_var, row=0, column=1)
        self._check(content, '[splineAttachement] razem ze splinem rodzicem', self.shift_move_attachments_var, row=1, column=0, columnspan=2)
        self._check(content, '[splineAttachement_repeater] z przeliczeniem indeksów splinów', self.shift_move_repeaters_var, row=2, column=0, columnspan=2)
        self._check(content, '[attachObj] razem z obiektem rodzicem', self.shift_move_attachobj_var, row=3, column=0, columnspan=2)
        ttk.Label(content, text='Zostaw te opcje włączone, jeśli chcesz przesunąć mapę tak, żeby nic nie zostało w starym miejscu.', style='CardMuted.TLabel', wraplength=470).grid(row=4, column=0, columnspan=2, sticky='w', pady=(8, 0))
        terrain = self._card(terrain_tab, 'Teren')
        terrain.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        terrain.columnconfigure(0, weight=1)
        terrain.columnconfigure(1, weight=1)
        self._check(terrain, 'Przenieś wysokość terenu .terrain', self.shift_rotate_terrain_var, row=0, column=0, columnspan=2)
        self._check(terrain, 'Utwórz cache terenu .terrain_0.rdy', self.shift_generate_rdy_var, row=1, column=0, columnspan=2)
        self._check(terrain, 'Awaryjnie pozwól utworzyć płaski teren, gdy brakuje .terrain', self.shift_flat_fallback_var, row=2, column=0, columnspan=2)
        self._number_field(terrain, 3, 0, 'Korekta wysokości terenu', self.shift_terrain_height_bias_var, suffix='m')
        ttk.Label(terrain, text='Korekta wysokości zwykle może zostać bez zmian. Pomaga, gdy teren minimalnie przecina spliny albo obiekty.', style='CardMuted.TLabel', wraplength=470).grid(row=4, column=0, columnspan=2, sticky='w', pady=(6, 0))
        dds = self._card(terrain_tab, 'Malowanie terenu i obrazy')
        dds.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        dds.columnconfigure(0, weight=1)
        self._check(dds, 'Przenieś malowanie terenu DDS i obrazki texture/map', self.shift_rotate_bitmaps_var, row=0, column=0, columnspan=2)
        self._check(dds, 'Napraw cienkie przerwy DDS po przesunięciu', self.shift_dds_close_gaps_var, row=1, column=0, columnspan=2)
        self._check(dds, 'Odwróć oś Y masek DDS — zmieniaj tylko gdy farba jest odbita', self.shift_dds_flip_y_var, row=2, column=0, columnspan=2)
        ttk.Label(dds, text='Dla normalnych map OMSI zostaw DDS i naprawianie przerw włączone. Odwracanie osi Y ruszaj tylko, jeśli wynik wyraźnie jest odbity.', style='CardMuted.TLabel', wraplength=470).grid(row=3, column=0, columnspan=2, sticky='w', pady=(6, 0))
        save = self._card(save_tab, 'Zapis')
        save.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        self._check(save, 'Skopiuj całą mapę do folderu wyniku', self.shift_copy_map_resources_var, row=0, column=0, columnspan=2)
        self._check(save, 'Utwórz pliki .prt dla edytora OMSI', self.shift_generate_prt_var, row=1, column=0, columnspan=2)
        self._check(save, 'Pozwól nadpisać pliki w folderze wyniku', self.shift_overwrite_var, row=2, column=0, columnspan=2)
        self._check(save, 'Zrób kopię .bak przed nadpisaniem', self.shift_backup_var, row=3, column=0, columnspan=2)
        ttk.Label(save, text='Najbezpieczniej zapisywać do nowego pustego folderu. Przy całej mapie nie mieszaj starego folderu mapy z wynikiem.', style='CardMuted.TLabel', wraplength=470).grid(row=4, column=0, columnspan=2, sticky='w', pady=(6, 0))
        note = self._card(save_tab, 'Po przesunięciu całej mapy')
        note.grid(row=1, column=0, sticky='ew', pady=(0, 10))
        ttk.Label(note, text='Zamknij OMSI i edytor. Stary folder mapy przenieś jako kopię zapasową albo usuń, a potem wstaw cały folder wynikowy do OMSI 2/maps. Nie mieszaj starej mapy z nową, bo stare maski DDS mogą zostać w losowych miejscach.', style='CardMuted.TLabel', wraplength=470).grid(row=0, column=0, sticky='w')

    def _wire_events(self) -> None:
        super()._wire_events()
        self.shift_dx_var.trace_add('write', lambda *_: self.auto_shift_output_folder(only_if_possible=True, only_if_autogenerated=True))
        self.shift_dy_var.trace_add('write', lambda *_: self.auto_shift_output_folder(only_if_possible=True, only_if_autogenerated=True))

    def _active_page_name(self) -> str:
        try:
            return self.main_mode_notebook.tab(self.main_mode_notebook.select(), 'text')
        except Exception:
            return 'Rotator'

    def preview_active(self) -> None:
        if self._active_page_name() == 'Przesuwanie':
            self.shift_preview()
        else:
            self.preview()

    def save_active(self) -> None:
        if self._active_page_name() == 'Przesuwanie':
            self.shift_save()
        else:
            self.save()

    def choose_shift_input_folder(self) -> None:
        path = filedialog.askdirectory(title='Wybierz folder mapy z plikami tile_X_Y.map')
        if path:
            self.shift_input_folder_var.set(path)
            self.auto_shift_output_folder(only_if_possible=True)

    def choose_shift_input_file(self) -> None:
        path = filedialog.askopenfilename(title='Wybierz plik tile_X_Y.map', filetypes=(('OMSI map tile', '*.map'), ('Wszystkie pliki', '*.*')))
        if path:
            self.shift_input_var.set(path)
            if not self.shift_input_folder_var.get().strip():
                self.shift_input_folder_var.set(str(Path(path).parent))
            self.auto_shift_output_folder(only_if_possible=True)

    def choose_shift_output_folder(self) -> None:
        initial_dir = self.shift_input_folder_var.get().strip() or None
        path = filedialog.askdirectory(title='Wybierz folder wynikowy', initialdir=initial_dir)
        if path:
            self.shift_output_folder_var.set(path)

    def auto_shift_output_folder(self, only_if_possible: bool=False, only_if_autogenerated: bool=False) -> None:
        base_text = self.shift_input_folder_var.get().strip() if self.shift_multi_mode_var.get() else self.shift_input_var.get().strip()
        if not base_text:
            return
        base_path = Path(base_text)
        root = base_path if base_path.is_dir() else base_path.parent
        name = root.name if root.is_dir() else base_path.stem
        dx = _v11_tag_number(self.shift_dx_var.get())
        dy = _v11_tag_number(self.shift_dy_var.get())
        suggested = root.with_name(f'{name}_shifted_x{dx}_y{dy}')
        if only_if_autogenerated:
            current = self.shift_output_folder_var.get().strip()
            if current:
                cur = Path(current)
                if cur.parent != root.parent or not cur.name.startswith(f'{name}_shifted_'):
                    return
        self.shift_output_folder_var.set(str(suggested))

    def build_shift_settings_from_gui(self) -> core.RotateSettings:
        dx = parse_float_from_gui(self.shift_dx_var.get(), 'Przesuń X')
        dy = parse_float_from_gui(self.shift_dy_var.get(), 'Przesuń Y')
        tile_size = parse_float_from_gui(self.shift_tile_size_var.get(), 'Rozmiar kafla')
        if tile_size <= 0:
            raise ValueError('Rozmiar kafla musi być dodatni.')
        precision = parse_int_from_gui(self.shift_precision_var.get(), 'Cyfry po przecinku', 0, 12)
        height_bias = parse_float_from_gui(self.shift_terrain_height_bias_var.get(), 'Korekta wysokości terenu')
        settings = core.RotateSettings(angle_deg=0.0, tile_size=tile_size, pivot_x=0.0, pivot_y=0.0, precision=precision, rotate_objects=self.shift_rotate_objects_var.get(), rotate_splines=self.shift_rotate_splines_var.get(), move_spline_attachments=self.shift_move_attachments_var.get(), move_spline_attachment_repeaters=self.shift_move_repeaters_var.get(), move_attached_objects=self.shift_move_attachobj_var.get(), positive_angle_is_omsi_clockwise=True, use_source_neighbor_templates=False, use_blank_template=True, use_minimal_blank_when_needed=True, clean_template_movable_blocks=True, create_footprint_tiles=True, rotate_terrain=self.shift_rotate_terrain_var.get(), terrain_use_all_source_tiles=True, terrain_source_path=None, terrain_default_height=core.DEFAULT_TERRAIN_DEFAULT_HEIGHT, terrain_height_bias=height_bias, allow_flat_terrain_fallback=self.shift_flat_fallback_var.get(), generate_terrain_rdy=self.shift_generate_rdy_var.get(), rotate_companion_bitmaps=self.shift_rotate_bitmaps_var.get(), terrain_paint_dds_flip_y=self.shift_dds_flip_y_var.get(), terrain_paint_dds_fast_scatter=False, terrain_paint_dds_strict_mosaic=True, terrain_paint_dds_close_gaps=self.shift_dds_close_gaps_var.get(), terrain_paint_dds_conservative_sampling=True, terrain_paint_dds_close_tiny_gaps=self.shift_dds_close_gaps_var.get(), terrain_paint_dds_forward_splat=False, terrain_paint_dds_binary_output=True, terrain_anti_spike_filter=True)
        settings.translate_x = dx
        settings.translate_y = dy
        settings.transform_mode = 'shift'
        return settings

    def _collect_shift_job_snapshot(self) -> dict:
        settings = self.build_shift_settings_from_gui()
        output_text = self.shift_output_folder_var.get().strip()
        if not output_text:
            raise ValueError('Nie wybrano folderu wynikowego.')
        output_folder = Path(output_text)
        if self.shift_multi_mode_var.get():
            folder_text = self.shift_input_folder_var.get().strip()
            if not folder_text:
                raise ValueError('Nie wybrano folderu mapy do przesunięcia.')
            input_folder = Path(folder_text)
            if not input_folder.exists() or not input_folder.is_dir():
                raise ValueError(f'Folder mapy nie istnieje albo nie jest folderem:\n{input_folder}')
            available, selected, warnings, used_global_default = choose_multi_available_and_selected(input_folder, self.shift_tile_selection_var.get())
            return {'mode': 'multi', 'settings': settings, 'input_folder': input_folder, 'selected': selected, 'available': list(available), 'used_global_default': used_global_default, 'selection_warnings': warnings, 'output_folder': output_folder, 'template_path': None, 'copy_map_resources': self.shift_copy_map_resources_var.get(), 'generate_prt': self.shift_generate_prt_var.get()}
        input_text = self.shift_input_var.get().strip()
        if not input_text:
            raise ValueError('Nie wybrano pojedynczego pliku tile_X_Y.map.')
        input_path = Path(input_text)
        if not input_path.exists() or not input_path.is_file():
            raise ValueError(f'Plik wejściowy nie istnieje:\n{input_path}')
        coord = core.parse_tile_coord_from_name(input_path)
        input_folder = input_path.parent
        return {'mode': 'single', 'settings': settings, 'input_folder': input_folder, 'selected': [coord], 'available': [coord], 'used_global_default': False, 'selection_warnings': [], 'output_folder': output_folder, 'template_path': None, 'copy_map_resources': self.shift_copy_map_resources_var.get(), 'generate_prt': self.shift_generate_prt_var.get()}

    def _build_shift_plan_from_snapshot(self, snapshot: dict, progress_callback: ProgressCallback) -> Tuple[core.RotationPlan, core.RotateSettings]:
        settings = snapshot['settings']
        dx, dy = _v11_shift_values(settings)
        emit_progress(progress_callback, f'Buduję plan przesunięcia X={dx:g} m, Y={dy:g} m...', None, None)
        plan = build_multi_rotation_plan(snapshot['input_folder'], snapshot['selected'], snapshot['output_folder'], settings, snapshot.get('template_path'), progress_callback=progress_callback)
        plan.source_map_folder = snapshot['input_folder']
        plan.copy_map_resources = snapshot['copy_map_resources']
        used_global_default = bool(snapshot.get('used_global_default', False))
        plan.multi_available_coords = list(sorted(snapshot['selected'] if used_global_default else snapshot.get('available', snapshot['selected']), key=lambda c: (c.x, c.y)))
        plan.multi_rotates_all_available_tiles = used_global_default or set(snapshot['selected']) == set(snapshot.get('available', snapshot['selected']))
        plan.multi_used_global_cfg_default = used_global_default
        plan.transform_mode = 'shift'
        plan.shift_dx = dx
        plan.shift_dy = dy
        for warning in snapshot.get('selection_warnings', []):
            plan.stats.warnings.append(warning)
        prepare_plan_for_editor_loading(plan, settings, snapshot['input_folder'], create_prt=snapshot['generate_prt'])
        return (plan, settings)

    def _shift_report(self, plan: core.RotationPlan, settings: core.RotateSettings, saved: bool=False, backups: Optional[Sequence[Path]]=None) -> str:
        base = build_multi_report(plan, settings, saved=saved, backups=backups)
        dx, dy = _v11_shift_values(settings)
        header = ['=== PRZESUWANIE MAPY / KAFLI ===', f'Przesunięcie X: {dx:g} m', f'Przesunięcie Y: {dy:g} m', 'Rotacje obiektów i splinów pozostają bez zmian; zmieniają się tylko pozycje oraz numery tile-i.', '']
        return '\n'.join(header) + base

    def shift_preview(self) -> None:
        try:
            snapshot = self._collect_shift_job_snapshot()
        except Exception as exc:
            self.show_error('Nie udało się przygotować przesunięcia', exc)
            return
        def worker(progress_callback: ProgressCallback):
            plan, settings = self._build_shift_plan_from_snapshot(snapshot, progress_callback)
            return ('preview', self._shift_report(plan, settings, saved=False))
        self._run_in_worker('Analiza przesunięcia', worker)

    def shift_save(self) -> None:
        try:
            snapshot = self._collect_shift_job_snapshot()
        except Exception as exc:
            self.show_error('Nie udało się przygotować przesunięcia', exc)
            return
        overwrite = self.shift_overwrite_var.get()
        backup_existing = self.shift_backup_var.get()
        def worker(progress_callback: ProgressCallback):
            plan, settings = self._build_shift_plan_from_snapshot(snapshot, progress_callback)
            support_backups: List[Path] = []
            if getattr(plan, 'is_multi_tile_plan', False) and getattr(plan, 'copy_map_resources', False):
                emit_progress(progress_callback, 'Kopiuję pełny folder mapy do folderu wynikowego...', None, None)
                _copied, _skipped, support_backups = copy_map_support_files_for_multi_plan(plan, overwrite_existing=overwrite, stats=plan.stats, progress_callback=progress_callback)
                backups = self._save_rotation_plan_with_progress(plan, overwrite_existing=True, backup_existing=False, progress_callback=progress_callback)
            else:
                backups = self._save_rotation_plan_with_progress(plan, overwrite_existing=overwrite, backup_existing=backup_existing, progress_callback=progress_callback)
            emit_progress(progress_callback, 'Aktualizuję global.cfg i pliki .prt...', None, None)
            update_global_cfg_for_multi_plan(plan)
            if getattr(plan, 'create_prt_files', False):
                write_prt_files_for_output_maps(plan)
            backups = list(support_backups) + list(backups)
            return ('save', self._shift_report(plan, settings, saved=True, backups=backups), plan.output_folder, len(plan.output_files))
        self._run_in_worker('Przesunięcie i zapis', worker)

    def _handle_worker_done(self, result, elapsed: float) -> None:
        kind = result[0]
        if kind == 'preview':
            _kind, report = result
            self.write_log(report + '\n')
            self.write_log(f'Analiza zakończona w {elapsed:.1f}s.\n')
        elif kind == 'save':
            _kind, report, output_folder, file_count = result
            self.write_log(report + '\n')
            self.write_log(f'Zapis zakończony w {elapsed:.1f}s.\n')
            messagebox.showinfo('Gotowe', f'Zapisano {file_count} plików tile w folderze:\n{output_folder}\n\nJeżeli przetwarzałeś całą mapę, zamknij OMSI i edytor, usuń starą wersję tej mapy z folderu OMSI 2\\maps albo przenieś ją jako kopię zapasową, a dopiero potem wstaw tam cały folder wynikowy. Nie mieszaj starego folderu z nowym, bo stare maski malowania terenu mogą zostać w losowych miejscach.')

    def _log_start_message(self) -> None:
        self.write_log('Rotator Kafli 1.1 — gotowy. Wybierz Rotator albo Przesuwanie.\n')


def main() -> int:
    prepare_windows_app_identity()
    app = RotatorKafliV11App()
    app.mainloop()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
