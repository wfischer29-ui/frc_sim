"""A small reader for GLB files (binary glTF 2.0), in plain Python.

Field CAD exported from Onshape as GLB is read here, so no extra CAD library is needed.
It returns one entry per mesh instance: the node's name, the names of its parent nodes (the
CAD assembly tree), its triangle corners in world coordinates, and its main color (the
material color covering the most triangles, used to tell red and blue parts apart).

Only what field CAD uses is supported: triangle meshes, float32 positions, 8/16/32-bit
indices, node matrices or translation/rotation/scale. Textures and materials are ignored.
Spec: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
"""

import json
import math
import struct
from array import array
from pathlib import Path

import numpy as np

GLB_MAGIC = 0x46546C67  # "glTF"
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942
COMPONENT = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_glb(path: str | Path) -> tuple[dict, bytes]:
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != 2:
        raise ValueError(f"{path} is not a GLB 2.0 file")
    offset, doc, binary = 12, None, b""
    while offset < length:
        size, kind = struct.unpack_from("<II", data, offset)
        chunk = data[offset + 8: offset + 8 + size]
        if kind == CHUNK_JSON:
            doc = json.loads(chunk)
        elif kind == CHUNK_BIN:
            binary = chunk
        offset += 8 + size
    if doc is None:
        raise ValueError(f"{path} has no JSON chunk")
    return doc, binary


def _accessor(doc: dict, binary: bytes, index: int) -> np.ndarray:
    """An accessor's numbers as a numpy array, shape (count, width)."""
    acc = doc["accessors"][index]
    code, size = COMPONENT[acc["componentType"]]
    width = COUNT[acc["type"]]
    view = doc["bufferViews"][acc["bufferView"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride", 0) or size * width
    dtype = np.dtype("<" + code)
    rows = np.ndarray((acc["count"], width), dtype=dtype, buffer=binary, offset=start, strides=(stride, size))
    return rows.astype(np.float64 if code == "f" else np.int64)


def _matrix(node: dict) -> list[float]:
    """Column-major 4x4 matrix of a node (glTF convention)."""
    if "matrix" in node:
        return list(node["matrix"])
    tx, ty, tz = node.get("translation", (0, 0, 0))
    qx, qy, qz, qw = node.get("rotation", (0, 0, 0, 1))
    sx, sy, sz = node.get("scale", (1, 1, 1))
    r = [
        1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy + qz * qw), 2 * (qx * qz - qy * qw),
        2 * (qx * qy - qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz + qx * qw),
        2 * (qx * qz + qy * qw), 2 * (qy * qz - qx * qw), 1 - 2 * (qx * qx + qy * qy),
    ]
    return [r[0] * sx, r[1] * sx, r[2] * sx, 0, r[3] * sy, r[4] * sy, r[5] * sy, 0,
            r[6] * sz, r[7] * sz, r[8] * sz, 0, tx, ty, tz, 1]


def _multiply(a: list[float], b: list[float]) -> list[float]:
    return [sum(a[k * 4 + row] * b[col * 4 + k] for k in range(4)) for col in range(4) for row in range(4)]


def mesh_instances(path: str | Path) -> list[dict]:
    """Every mesh instance in the scene: {name, path (parent names), triangles (flat xyz list, world)}."""
    doc, binary = read_glb(path)
    nodes = doc.get("nodes", [])
    scene = doc.get("scenes", [{}])[doc.get("scene", 0)]
    cache: dict[int, tuple] = {}
    out = []

    def mesh_triangles(mesh_index):
        if mesh_index in cache:
            return cache[mesh_index]
        corners, colors = [], {}
        for prim in doc["meshes"][mesh_index]["primitives"]:
            if prim.get("mode", 4) != 4 or "POSITION" not in prim["attributes"]:
                continue
            positions = _accessor(doc, binary, prim["attributes"]["POSITION"])
            if "indices" in prim:
                positions = positions[_accessor(doc, binary, prim["indices"]).ravel()]
            corners.append(positions)
            color = _color(doc, prim.get("material"))
            colors[color] = colors.get(color, 0) + len(positions)
        main = max(colors, key=colors.get) if colors else None
        cache[mesh_index] = (np.concatenate(corners) if corners else np.zeros((0, 3)), main)
        return cache[mesh_index]

    def visit(index, parent_matrix, names):
        node = nodes[index]
        matrix = _multiply(parent_matrix, _matrix(node))
        name = node.get("name", f"node{index}")
        if "mesh" in node:
            corners, color = mesh_triangles(node["mesh"])
            m = np.array(matrix).reshape(4, 4).T  # column-major -> row-major
            world = corners @ m[:3, :3].T + m[:3, 3]
            out.append({"name": name, "path": names, "triangles": world.ravel(), "color": color})
        for child in node.get("children", []):
            visit(child, matrix, names + [name])

    identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    for root in scene.get("nodes", []):
        visit(root, identity, [])
    return out


def _color(doc: dict, material_index) -> tuple | None:
    """Base color (r, g, b) of a material, rounded, or None."""
    if material_index is None:
        return None
    factor = doc.get("materials", [])[material_index].get("pbrMetallicRoughness", {}).get("baseColorFactor")
    return tuple(round(c, 2) for c in factor[:3]) if factor else None


def bounds(points) -> tuple[float, ...]:
    """(xmin, ymin, zmin, xmax, ymax, zmax) of a flat xyz list."""
    p = np.asarray(points, dtype=float).reshape(-1, 3)
    return (*p.min(axis=0), *p.max(axis=0))


def is_finite(points: array) -> bool:
    return all(math.isfinite(v) for v in points[:300])
