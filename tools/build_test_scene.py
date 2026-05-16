#!/usr/bin/env -S uv run python
from scene.schema import (
    Scene, SceneNode, LayerStack,
    PrimType, Vec3, Vec3Transform, MeshData
)

# build the scene layer
scene = Scene(name="shot_001")
scene.root.add(
    SceneNode("Ground", PrimType.MESH, mesh_data=MeshData(
        points=[Vec3(-5,0,-5),Vec3(5,0,-5),Vec3(5,0,5),Vec3(-5,0,5)],
        face_vertex_counts=[4],
        face_vertex_indices=[0,1,2,3],
    ))
).add(
    SceneNode("Cube", PrimType.CUBE,
        transform=Vec3Transform(translate=Vec3(0, 1, 0)))
).add(
    SceneNode("Camera", PrimType.CAMERA,
        transform=Vec3Transform(translate=Vec3(5, 3, 8), rotate=Vec3(-15, 30, 0)))
)

scene.inspect()
scene.build("output/usd/layers/scene_base.usda")

# compose layers (just one for now, more added per phase)
stack = LayerStack(
    name="shot_001",
    layers=[
        "output/usd/layers/scene_base.usda",
        # "output/usd/layers/fx.usda",       ← Phase 2
        # "output/usd/layers/anim.usda",      ← Phase 3
        # "output/usd/layers/lighting.usda",  ← Phase 4
    ]
)

stack.compose("output/usd/final/shot_001.usda")
stack.inspect("output/usd/final/shot_001.usda")

# from scene.schema import Scene, SceneNode, PrimType, Vec3Transform, Vec3, MeshData
# from scene.stage_builder import build_stage

# scene = Scene(name="test_001")

# scene.root.add(
#     SceneNode(
#         name="Ground",
#         prim_type=PrimType.MESH,
#         mesh_data=MeshData(
#             points=[(-5,0,-5),(5,0,-5),(5,0,5),(-5,0,5)],
#             face_vertex_counts=[4],
#             face_vertex_indices=[0,1,2,3],
#         )
#     )
# ).add(
#     SceneNode(
#         name="Cube",
#         prim_type=PrimType.CUBE,
#         transform=Transform(translate=Vec3(0, 1, 0))
#     )
# ).add(
#     SceneNode(
#         name="Camera",
#         prim_type=PrimType.CAMERA,
#         transform=Transform(
#             translate=Vec3(5, 3, 8),
#             rotate=Vec3(-15, 30, 0)
#         )
#     )
# )

# build_stage(scene, "output/usd/scene_001.usda")