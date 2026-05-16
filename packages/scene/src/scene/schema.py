from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from pxr import Gf, Usd, UsdGeom, UsdLux


@dataclass(frozen=True)
class Vec3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass(frozen=True)
class Vec3Transform:
    translate: Vec3 = field(default_factory=Vec3)
    rotate: Vec3 = field(default_factory=Vec3)
    scale: Vec3 = field(default_factory=lambda: Vec3(1, 1, 1))


class PrimType(Enum):
    XFORM = "xform"  # group / empty transform
    MESH = "mesh"  # arbitrary polygon mesh
    CUBE = "cube"  # USD built-in cube
    SPHERE = "sphere"  # USD built-in sphere
    CAMERA = "camera"
    LIGHT = "light"


@dataclass(frozen=True)
class MeshData:
    points: list[Vec3]
    face_vertex_counts: list[int]
    face_vertex_indices: list[int]


@dataclass(frozen=True)
class SceneNode:
    name: str
    prim_type: PrimType = PrimType.XFORM
    transform: Vec3Transform = field(default_factory=Vec3Transform)
    mesh_data: MeshData | None = None
    children: list[SceneNode] = field(default_factory=list)

    def add(self, child: SceneNode) -> SceneNode:
        self.children.append(child)
        return self

    def _write_to_stage(self, stage: Usd.Stage, parent_path: str) -> None:
        """Recursively write this node and its children to a USD stage."""
        path = f"{parent_path}/{self.name}"

        match self.prim_type:
            case PrimType.XFORM:
                prim = UsdGeom.Xform.Define(stage, path)
            case PrimType.CUBE:
                prim = UsdGeom.Cube.Define(stage, path)
            case PrimType.SPHERE:
                prim = UsdGeom.Sphere.Define(stage, path)
            case PrimType.CAMERA:
                prim = UsdGeom.Camera.Define(stage, path)
            case PrimType.MESH:
                prim = UsdGeom.Mesh.Define(stage, path)
                if self.mesh_data:
                    prim.GetPointsAttr().Set(
                        [Gf.Vec3f(*point.as_tuple()) for point in self.mesh_data.points]
                    )
                    prim.GetFaceVertexCountsAttr().Set(
                        self.mesh_data.face_vertex_counts
                    )
                    prim.GetFaceVertexIndicesAttr().Set(
                        self.mesh_data.face_vertex_indices
                    )
            case PrimType.LIGHT:
                prim = UsdLux.DomeLight.Define(stage, path)

        t, r, s = self.transform.translate, self.transform.rotate, self.transform.scale
        api = UsdGeom.XformCommonAPI(prim)
        if t.x or t.y or t.z:
            api.SetTranslate((t.x, t.y, t.z))
        if r.x or r.y or r.z:
            api.SetRotate((r.x, r.y, r.z))
        if (s.x, s.y, s.z) != (1.0, 1.0, 1.0):
            api.SetScale((s.x, s.y, s.z))

        for child in self.children:
            child._write_to_stage(stage, path)

    def inspect(self, depth: int = 0) -> None:
        indent = "  " * depth
        print(f"{indent}/{self.name}  [{self.prim_type.value}]")
        for child in self.children:
            child.inspect(depth + 1)


@dataclass(frozen=True)
class Scene:
    name: str
    fps: float = 24.0
    start_frame: float = 1.0
    end_frame: float = 1.0
    meters_per_unit: float = 0.01
    root: SceneNode = field(default_factory=lambda: SceneNode("World"))

    def build(self, output_path: str) -> None:
        """
        Compiles the in-memory scene graph to a single USD layer file on disk.
        """
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        stage = Usd.Stage.CreateNew(str(out))
        UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
        stage.SetMetadata("metersPerUnit", self.meters_per_unit)
        stage.SetStartTimeCode(self.start_frame)
        stage.SetEndTimeCode(self.end_frame)

        self.root._write_to_stage(stage, "")
        stage.GetRootLayer().Save()
        logging.info(f"Scene '{self.name}' → {out}")

    def inspect(self) -> None:
        print(f"Scene: {self.name}")
        self.root.inspect()


@dataclass(frozen=True)
class LayerStack:
    name: str
    layers: list[str]  # paths to .usda files, strongest (last) to weakest (first)
    # TODO: make a Layer dataclass and support other compile targets e.g. .usdc, .usdz

    def compose(self, output_path: str) -> None:
        """
        Links an ordered collection of layers into a single composed USD stage on disk.
        """
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        for layer_path in self.layers:
            if not Path(layer_path).exists():
                raise FileNotFoundError(f"Layer not found: {layer_path}")

        stage = Usd.Stage.CreateNew(str(out))
        # USD sublayers are strongest-first; we reverse so callers
        # can think weakest-first (base → fx → anim → lighting)
        stage.GetRootLayer().subLayerPaths = list(reversed(self.layers))
        stage.GetRootLayer().Save()
        logging.info(f"LayerStack '{self.name}' ({len(self.layers)} layers) → {out}")

    def inspect(self, output_path: str) -> None:
        stage = Usd.Stage.Open(output_path)
        print(f"LayerStack: {self.name}")
        for prim in stage.Traverse():
            depth = len(str(prim.GetPath()).split("/")) - 2
            indent = "  " * depth
            print(f"{indent}{prim.GetPath()}  [{prim.GetTypeName()}]")
