# The Mast [3D] Renderer: A Deep Technical Reading

Primary artifact: `/Users/derek/Library/Application Support/ScratchCodex/Projects/The Mast [3D].sb3`

This paper is intentionally based on the SB3 project itself, not on adjacent local rebuild experiments or similarly named files. The evidence used here is the `project.json`, target inventory, variables, lists, procedures, costumes, sounds, and the live ScratchCodex snapshot confirming that this SB3 is the active project.

## 1. Executive Summary

The Mast [3D] is not a simple raycaster. It is a Scratch/TurboWarp 3D engine built around a real mesh pipeline:

- A large OBJ-like world is stored inside Scratch lists.
- Regions are loaded from that world by material/object markers.
- Geometry is converted into active region lists for vertices, triangles, floor triangles, boundaries, and bounding boxes.
- Camera state is held globally and used to project 3D vertices into screen space.
- The main renderer draws triangles using the Pen extension, scanline triangle filling, texture lookup, and a Scratch-list framebuffer.
- Textures are either preloaded as lists or decompressed from compact text/image encodings.
- Background, sky, sun, mast silhouette, tags, text UI, documents, overlays, and audio are separate cooperating systems.

The engine is closer to a tiny software renderer than to a normal Scratch project. Scratch is being used as the runtime, scheduler, input layer, data store, and Pen-based output device. TurboWarp makes it practical by running blocks fast enough for real-time-ish rendering.

The central renderer is split across these targets:

- `processor`: camera transforms, vertex projection, dynamic geometry, bounding boxes.
- `obj loader`: OBJ cache, region geometry loading, faces, vertex/UV/normal parsing, boundary and bounding box setup.
- `TexturedFiller`: textured triangle rasterization, z/time buffers, scanline fill, texture lookup, render resolution handling.
- `render debug 3d`: debug versions of triangle, vertex, floor, and bounding-box rendering.
- `img loader`: costume scanning and compressed texture preparation.
- `TextImage`: custom texture compression/decompression format.
- `background`: skybox, atmosphere, sun, mast, spacecraft, distant visual context.
- `main`: camera controls, global loop, reload/reset/start flow.
- `tags`, `PTE`, `documents`, `overlay`, audio targets: interaction and presentation layers around the renderer.

## 2. What Kind Of Renderer It Is

The renderer is a Pen-based software rasterizer. That means it does not ask Scratch to render a 3D scene directly. Instead, the project computes where the 3D geometry should appear on the 2D stage and then draws the result manually with pen strokes and stamps.

It is not just drawing wireframes. It maintains:

- projected vertex lists,
- triangle data,
- texture coordinate data,
- depth buffers,
- per-frame time buffers,
- loaded texture buffers,
- resolution controls,
- clipping state,
- render mode controls.

The strongest evidence is the global Stage data:

- `verts`: 657 active numeric values in the current region.
- `tris`: 4704 active triangle-record entries.
- `verts projected`: 657 projected values.
- `verts cam space`: 657 camera-space values.
- `floor tris`: 336 floor-triangle entries.
- `loaded textures`: 65536 color values, matching one 256 x 256 texture.
- `loaded textures metadata`: `region_pod`, offset `0`, width `256`, height `256`.
- `TI: 1 r`, `TI: 2 g`, `TI: 3 b`, `TI: 4 a`: four 65536-entry channels for current TextImage data.
- `DISPLAY: Resolution`: 3.
- `FOV`: 110.
- `zclip`: 0.1.
- `rendered tris`: 185 in the captured state.

The project uses the Pen extension only as a final drawing primitive. All interesting 3D work happens in Scratch variables and lists before the pen touches the stage.

## 3. High-Level Frame Pipeline

At a high level, each rendered frame follows this shape:

1. Read input and update camera state.
2. Update dynamic geometry and game states.
3. Load or keep active region geometry.
4. Project active region vertices from world space to camera space to screen space.
5. Draw background/sky/atmosphere.
6. Draw textured world triangles through the scanline filler.
7. Draw tags, document prompts, UI, and overlays.
8. Update audio/interaction systems.
9. Use timing variables such as `dt`, `FPS`, `target dt`, and `3D: This Frame` to keep simulation/render state coherent.

The stage-level broadcast names show the frame graph:

- `project verts`
- `render sky`
- `update camera data`
- `render tags`
- `render world`
- `LOAD REGION`
- `constrain camera`
- `render document text`
- `render document`
- `trigger`
- `draw overlay`
- `decompress textures for current region`

This is a proper multi-pass architecture. The passes are not GPU passes, obviously, but in Scratch terms they serve the same purpose: separate state update, projection, textured fill, background, overlays, and interaction.

## 4. Data Model: The World As Lists

The project stores world geometry in a Scratch list named `WORLD.obj` inside the `obj loader` target. It contains 40070 entries and begins like a normal OBJ export:

- `# Blender 3.6.2`
- `# www.blender.org`
- `mtllib WORLD3.mtl`
- object headers such as `o pod,VZ`
- vertex rows like `v -1.4 0 1.5`
- texture coordinates (`vt`)
- normals (`vn`)
- faces (`f`)
- material uses (`usemtl`)

The engine also keeps parsed local lists:

- `v.x`, `v.y`, `v.z`: 9290 source vertices.
- `vt.u`, `vt.v`: 15048 source UV coordinates.
- `vn.x`, `vn.y`, `vn.z`: 1931 normals.
- `f`: 134110 face/material entries.
- `obj directory`: 544 entries that index where region chunks start.

The OBJ directory is one of the most important structures. It contains labels like:

- `pod,VZ`
- `pod,FL`
- `cb,VZ`
- `start_off,VZ`
- `start_off,DY,stasis_door`
- `start_off,VZ,stasis,BB`
- `surface`, `facility`, `tunnel`, `drill`, `track`, `base`, `mast_generator`, `service1`, `service3`, `landing_pad_night`, `comms`

This means the world is not loaded as one giant model all the time. It is chunked by region and by semantic type:

- `VZ` appears to mean visible render geometry.
- `FL` appears to mean floor/collision-support triangles.
- `BB` means bounding boxes.
- `DY` marks dynamic geometry tied to game states.

That is a very Scratch-friendly design. Loading all geometry all the time would overwhelm list traversal and rendering. Instead, the project keeps a large master object database and activates only the pieces needed for the current region.

## 5. Region Loading

The current region in the captured state is `pod`. The active Stage lists reflect that:

- `loaded textures metadata`: `region_pod`, `0`, `256`, `256`
- `verts`: 657 entries
- `tris`: 4704 entries
- `floor tris`: 336 entries
- `boundaries`: 312 entries
- `bounding boxes`: 16 entries

The `obj loader` target has procedures that expose the loader design:

- `cache WORLD.obj`
- `clear local lists`
- `split line %s with delimiter %s`
- `split face %s`
- `load region geometry from obj file %s`
- `load FL start: %s end: %s`
- `load VZ start: %s end: %s dyn: %s subname: %s`
- `load BB start: %s end: %s subname: %s`
- `generate boundary line segments`
- `add bounding box %s %s | %s %s %s %s %s %s`
- `set bounding box range`

The region loader does several jobs at once:

1. It finds directory ranges for a requested region.
2. It clears the active region lists.
3. It converts source OBJ indices into active local vertex/triangle indices.
4. It collects triangle UVs and normals.
5. It creates floor triangles for player height/collision.
6. It creates line boundaries and bounding boxes for player constraints.
7. It tracks dynamic subobjects separately enough that game-state animation can move them.

The current active `tris` list starts with a marker-like sequence:

- `VZ ###`
- `region_pod`
- then triangle records containing vertex references, UV values, and normal-like values.

That says the active render list preserves both geometry and material/region identity. It is not just a cloud of points.

## 6. Geometry Record Shape

The exact list format is Scratch-specific, but from the observed values the active triangle records contain:

- a section or material marker,
- three vertex indices,
- UV coordinates,
- normal vectors or normal-derived values,
- texture/material identity through region texture metadata.

The current `tris` list has 4704 entries. The active `floor tris` list has 336 entries. The `TexturedFiller` target reports `rendered tris = 185`, so the engine does not blindly draw every stored triangle every visible frame. It is applying clipping, bounding decisions, render-mode decisions, or viewport checks before actual fill.

The important split is:

- `verts`: renderable geometry positions.
- `verts projected`: screen-space results.
- `verts cam space`: camera-relative results.
- `floor tris`: surfaces used for walking height and collision support.
- `boundaries`: line-segment collision constraints.
- `bounding boxes`: broad limits for regions and subregions.
- `verts extra data`: dynamic/static tags per vertex.

This is a grown-up engine pattern squeezed into Scratch lists.

## 7. Camera System

The Stage keeps camera variables globally:

- `cam x`, `cam y`, `cam z`
- `cam rot x`, `cam rot y`, `cam rot z`
- `cam mode`
- `cam vx`, `cam vy`
- `cam ax`, `cam ay`
- `cam scale`
- `FOV`
- `target FOV`
- `zclip`
- `f`

The captured state had:

- `cam x = -0.65`
- `cam y = 0.0734`
- `cam z = 1.65`
- `cam rot x = 70`
- `cam rot z = 287`
- `cam mode = walk`
- `FOV = 110`
- `zclip = 0.1`
- `f = 0.7002075382303581`

The `main` target owns camera input procedures:

- `move camera %s vec %s %s %s`
- `rotate camera %s elev/azi %s %s`
- `check key validity`
- `cycle key choices %s %s`

The `processor` target owns camera math procedures:

- `rotate %s %s %s around y axis %s d`
- `rotate %s %s %s around x axis %s d`
- `rotate %s %s %s around z axis %s d`
- `project vertices`
- `constrain camera`
- `handle bounding boxes`
- `📷 set cam pos %s %s %s`
- `📷 set cam rot %s %s`

The result is a first-person camera layered over a real 3D coordinate system. It does not just fake motion by sliding a background. The active vertex values are transformed into camera space and then projected.

## 8. Projection

The `processor` target writes to:

- `verts projected`
- `verts cam space`

The captured `verts projected` entries show triples of screen x, screen y, and depth-like z values. Some projected x/y values are far outside the Scratch stage, and some projected z values are negative. That is normal for a renderer before clipping: vertices can be behind the camera, off-screen, or crossing the near plane.

The `zclip = 0.1` value is important. It is the near-plane guard. Without near clipping, triangles crossing the camera plane would explode to enormous screen coordinates or divide by near-zero depth. The captured `TexturedFiller` state includes `clip coords` with z values extremely close to `0.1`, which confirms that near-plane clipping is actively happening in the triangle stage, not just in projection.

The project appears to project in two stages:

1. `processor` transforms vertices into camera space and stores projected coordinates.
2. `TexturedFiller` clips and fills triangles using those projected coordinates and per-vertex UV/depth.

That separation matters. It lets multiple renderers/debug modes reuse the same projected geometry.

## 9. The Textured Triangle Filler

The core rasterizer is the `TexturedFiller` target. Its custom procedures are:

- `INTERNAL: Internal Setup`
- `render textured scene`
- `3D: Fill Scanline Triangle ... with z ... and UVs ...`
- `Inner Fill x... y... z... u... v...`
- `Fill Tri Until target...`
- `(t) = inverse lerp ...`
- `(return) = dot product 3D ...`

The variable names tell the algorithm very clearly:

- `INTERNAL: Lower Vert`
- `INTERNAL: Middle Vert`
- `INTERNAL: Upper Vert`
- `INTERNAL: x1`, `x2`
- `INTERNAL: z1`, `z2`
- `INTERNAL: u1`, `u2`
- `INTERNAL: v1`, `v2`
- `INTERNAL: trix`, `triy`, `triz`
- `INTERNAL: triu`, `triv`
- `INTERNAL: tridu`, `INTERNAL: tridv`, `INTERNAL: tridz`
- `INTERNAL: Divisions`
- `INTERNAL: Lim`

This is scanline triangle rendering. The renderer sorts or identifies the triangle's upper/middle/lower vertices, walks down the triangle in y, computes left/right edge intersections, interpolates z and UVs across the span, then draws pen segments/pixels at the current display resolution.

The active lists confirm a framebuffer:

- `depth`: 19200 entries.
- `time`: 19200 entries.
- `fill temp`: 15 entries.
- `texture`: 256 entries.
- `clip coords`: 10 entries.

19200 is exactly 160 x 120. That is the logical framebuffer size used by the filler at the current settings. `DISPLAY: Resolution = 3` suggests this framebuffer is drawn scaled/coarsened onto the 480 x 360 Scratch stage. A 160 x 120 internal buffer maps naturally to a 3x pixel size on a 480 x 360 stage.

The `time` list stores the frame index (`3D: This Frame`, captured as 32) per touched pixel. This is a clever optimization. Instead of clearing all 19200 depth entries every frame, the renderer can treat a pixel as empty for the current frame if its corresponding `time` entry is not the current frame. When it draws a pixel/span, it writes both depth and time. This makes "clear framebuffer" much cheaper.

## 10. Depth Buffering

The `depth` list contains depth values for the current logical screen. The captured beginning of the list had values around `0.10` to `0.18`, while many untouched entries remained `0` or stale. The paired `time` list says which entries belong to the current frame.

The z-buffer is what lets this engine draw arbitrary triangle order without everything visibly breaking. In a pure painter's algorithm, the engine would need perfect back-to-front sorting. Here it can draw in a less strict order because each candidate pixel/span compares against stored depth.

The project probably still benefits from coarse ordering or culling, but the depth/time pair is the real occlusion mechanism.

Scratch-specific nuance: each "pixel" is not necessarily one physical stage pixel. At `DISPLAY: Resolution = 3`, a logical pixel corresponds to a chunk of stage area. That trades spatial accuracy for speed. It is why the engine can afford depth buffering in lists.

## 11. Texture Intake

Texture intake is unusually sophisticated for Scratch. There are at least three related systems:

1. `img loader`: scans costumes and handles texture loading UI.
2. `TextImage`: stores/decompresses compressed texture data.
3. `TexturedFiller`: samples active texture data while filling triangles.

The active Stage texture state is:

- `loaded textures metadata`: `region_pod`, offset `0`, width `256`, height `256`.
- `loaded textures`: 65536 packed color values.
- `TI: 1 r`, `TI: 2 g`, `TI: 3 b`, `TI: 4 a`: 65536 values each.

65536 equals 256 x 256. The loaded texture is a full texture atlas or region texture for the current region.

The `img loader` target includes:

- `scanner: edge case`
- `scan with bounds: %s %s , %s %s res: %s`
- `scan costume %s size %s %s`
- `save img data chunk`
- `draw progress bar %s / %s`
- `separate compressed textures from string: %s`
- `data corrupt`
- `copy low res textures`

The `img loader` target has 124 costumes. Many are `data0` through `data22`, large PNG costumes around 460 x 340. It also has a 5x5x4 color reference, 1px/2px helpers, and ASCII character costumes. This strongly suggests it can both scan image pixels through Scratch/TurboWarp behavior and carry text-like payloads through costumes.

The `TextImage` target has a custom texture container format:

- `read TextImage %s`
- `read layer from TextImage: %s purpose: %s add to list: %s`
- `[image buffer] = decompress RGB8 %s width %s`
- `[image buffer] = decompress A8 %s width %s`
- `[r] [g] [b] = unpack from [image buffer]...`
- `[a] = unpack from [image buffer]...`
- `decompress and add to loaded list %s %s`

The `SMALL TEXTURES` list in `img loader` includes compressed entries beginning with `txtimg,v:0,x:106,y:106,p:4,main,RGB8,...`. The header alone is informative:

- `txtimg`: custom text-image format.
- `v:0`: format version.
- `x:106,y:106`: dimensions.
- `p:4`: probably packing/precision parameter.
- `main`: layer or purpose.
- `RGB8`: color format.

The project is not simply sampling colors from visible costumes every frame. It converts image data into lists, then samples list values while drawing triangles. That is much faster and more deterministic than live pixel scanning during render.

## 12. Texture Sampling

The `TexturedFiller` target keeps:

- `3D: Texture Name`
- `3D: Texture Offset`
- `3D: Texture Width`
- `3D: Texture Height`
- `loaded textures index`
- `texture`

The captured values:

- `3D: Texture Name = region_pod`
- `3D: Texture Offset = 1`
- `3D: Texture Width = 256`
- `3D: Texture Height = 256`
- `loaded textures index = 1`
- `texture` list length = 256

The `texture` list length of 256 is interesting. It is probably a temporary scanline/row/cache of sampled texels, not the full texture. The full 256 x 256 texture lives in `loaded textures`. A scanline filler benefits from caching one row or one small working subset at a time, because repeatedly indexing `loaded textures` with expensive expressions is slow in Scratch.

UV coordinates in the active geometry are normalized-looking values such as `0.5145`, `0.8575`, `0.601`, `0.714`, etc. The filler interpolates UVs per scanline, maps them into texture pixel coordinates, reads packed RGB values, and sets the Pen color before drawing.

This is not perspective-perfect unless the filler does perspective-correct interpolation using reciprocal depth. From the exposed variable names, it appears to interpolate z, u, and v along triangle edges and scanlines. That is likely affine interpolation in screen space. It will look convincing enough for this style, especially at low resolution, but textures may swim or skew on large near-camera triangles.

## 13. Render Resolution And Pixel Scale

`DISPLAY: Resolution = 3` is a core performance knob. The logical depth/time buffers have 19200 entries, i.e. 160 x 120. The Scratch stage is 480 x 360. That ratio is exactly 3.

The engine appears designed to support multiple resolutions:

- `documents` has `resolution options` with 10 entries.
- `tags` include text explaining resolution controls.
- Stage tags include `- Decrease resolution from 3` and `+ Increase resolution from 3`.
- `TexturedFiller` tracks `last resolution`.
- `render mode` and `DISPLAY: Resolution` are watched by renderer/debug targets.

The renderer likely rebuilds or reinterprets the `depth` and `time` buffers when resolution changes. The important tradeoff:

- Lower resolution means fewer list cells, fewer pen operations, and faster frame rate.
- Higher resolution means sharper edges and textures but quadratic-ish cost growth.

At 3x scale, the renderer is already doing 19200 potential depth cells plus triangle scanline traversal. In Scratch, that is ambitious.

## 14. Clipping

The project uses `zclip = 0.1`. The `TexturedFiller` target has:

- `clip count`
- `clip coords`
- `tri target`
- `trix`, `triy`, `triz`
- `triu`, `triv`

The captured `clip coords` contained two points whose z values are effectively `0.1`. That is evidence of near-plane clipping: when a triangle crosses the camera plane, the renderer computes new intersection vertices at the near plane and fills the clipped polygon/triangle rather than letting projection explode.

The renderer is probably clipping only against the near z plane, not all screen edges. Screen-edge clipping is partly handled by scanline limits and stage bounds. Near clipping is the critical one for first-person cameras because geometry frequently passes close to the player's face.

## 15. Background, Sky, And Atmosphere

The `background` target is not just a backdrop holder. It has procedures:

- `set costume for sky`
- `draw sky`
- `draw sun`
- `draw mast`
- `draw guys`
- `draw spacecraft`
- `project %s %s %s`
- `go to %s %s %s`
- `custom: twr vertical...`
- `custom: twr guy...`

Its costumes include:

- `atmosphere surface 1`
- `atmosphere lobby 1`
- `atmosphere lobby 3`
- `atmosphere top`
- `black skybox`
- `night sky`
- `skybox`
- `horizon 1`
- `horizon 2`
- `stars`
- `glare 1`
- `sun2`
- `end image`

This means atmosphere is partly art-driven. The project uses real bitmap backdrops/skyboxes plus projected pen-drawn details. It can make an area feel foggy, distant, or bright without computing volumetric fog per pixel.

This is a smart Scratch technique. A fog shader would be expensive. A skybox or horizon image with low contrast, haze, glare, and carefully chosen colors is cheap.

## 16. Fog: What Exists And What Does Not

There is no clear named `fog` procedure or stable `fog` variable in the SB3 metadata. The string `fog` appears inside compressed texture/text data, but that alone is not evidence of a semantic fog system.

The project nevertheless can create fog-like perception through several mechanisms:

1. Background art: atmosphere and horizon costumes can contain baked haze.
2. Low-resolution rendering: coarse pixels naturally blend detail and reduce clarity.
3. Texture design: the loaded texture data may have low-contrast distant colors.
4. Depth clipping: geometry near the view plane is handled carefully, while far density can be controlled by what regions/triangles are loaded or drawn.
5. Transparency: background, tags, documents, overlays, and debug targets use Pen transparency parameters.
6. Sky and glare: `sun2`, `glare 1`, `horizon` costumes can wash out the scene.

So, if rebuilding it, I would not copy "fog" as a single block. I would define fog as a real render feature and decide which layer owns it:

- texture-level fog: blend sampled texture toward fog color by distance;
- span-level fog: set pen brightness/transparency per span by depth;
- background fog: use horizon/sky assets for the far plane;
- object culling fog: stop rendering distant small triangles and let haze hide the cutoff.

The original appears to lean heavily on the cheap/art-driven versions.

## 17. Lighting

The SB3 does not expose a conventional dynamic lighting pipeline. There are no obvious per-light lists like `lights`, no normal-based light accumulation pass, and no clear point-light equation in the renderer target.

Lighting appears to be mostly:

- baked into texture colors,
- baked into sky/background costumes,
- encoded through material/region art,
- optionally modified by Pen color parameters in specific background/tag/debug drawing,
- driven by game state for major scene transitions, such as day/night or region changes.

The active texture data is already RGB color. The triangle filler sets Pen color from that data. There is no strong evidence that it computes per-pixel Lambert lighting from normals. Normals exist in the OBJ data and triangle records, but in this project they may be used for geometry classification, culling/debug, or future-facing render modes rather than full lighting.

That is a reasonable design choice. In Scratch, one texture sample plus one depth test is already expensive. Per-pixel light loops would be brutal unless heavily approximated.

## 18. Render Modes And Debugging

The Stage has `render mode = normal`. Multiple targets react to render mode:

- `render debug 3d`
- `TexturedFiller`
- `PTE`
- `documents`

`render debug 3d` includes:

- `debug: render verts`
- `debug: render tris`
- `debug: render bbox`
- `debug: floor tris`
- `-Rex- Tri fill improved ...`

This target is extremely useful evidence. It shows the developer built debug visualizations into the project rather than guessing blind. Debug renderers help verify:

- projected vertices,
- triangle fill behavior,
- bounding boxes,
- floor triangles,
- improved triangle fill variants.

The existence of debug procedures suggests the main renderer went through iterative tuning. That matters if rebuilding: keep debug modes early. They are not extra polish; they are how you survive making a 3D renderer inside Scratch.

## 19. Collision And Player Movement

The `player` target is separate from the renderer. It contains:

- `get floor height %s %s %s`
- `check inside triangle ...`
- `check boundary collisions`
- `custom boundaries`
- `physics step with dt %s repeat %s`
- `controls`
- `LS intersection`
- `DTLS`
- line-segment repulsion

The project uses geometry for both rendering and physical movement, but it does not use exactly the same list for everything:

- `floor tris` support floor height.
- `boundaries` support horizontal collision.
- `bounding boxes` support broad region constraints.
- `game states values` support doors, lifts, trains, and moving world pieces.

This separation is important. If collision used all visible triangles directly, it would be too slow and too error-prone. The project instead stores simplified collision helpers beside render geometry.

## 20. Dynamic Geometry

Dynamic geometry is hinted by the OBJ directory entries:

- `DY,stasis_door`
- `DY,tm_spaceship`
- other region/dynamic subnames

The `processor` target has:

- `dynamic geometry position`
- `update dynamic geometry`
- `temporal lerp state...`
- `displace %s %s %s using game state %s`
- `change game state i %s speed: %s`

The game state lists include values like:

- `stasis door position`
- `stasis lift door position`
- `train1 position`
- `train2 position`
- `base lift position`
- `service1 lift position`
- `spaceship phase`
- `spaceship time`

This means geometry can move by rewriting or displacing active vertex positions based on state variables. The engine is not static. It supports doors, lifts, trains, and probably scripted set pieces.

The phrase `temporal lerp` is especially telling. Movement is smoothed by interpolating state toward a target rather than snapping. In Scratch, this gives dynamic geometry a more cinematic feel without a physics engine.

## 21. UI, Tags, And Diegetic Interaction

The `tags` target is a 3D-aware interaction overlay. Its key procedures:

- `add tag %s at %s %s %s dir %s %s %s range %s id %s text %s sfx %s`
- `handle tags`
- `project %s %s %s`
- `render debug tags`
- `render spacecraft marker`

The Stage `tags` list stores entries such as:

- document tags,
- function tags,
- text tags,
- positions,
- directions,
- range,
- ids,
- display text,
- sound effect names.

This is a 3D tag system: world-space interaction points get projected to screen coordinates, then rendered as icons/text prompts if in range and visible. It is a strong design pattern for a Scratch 3D adventure because it avoids expensive physical UI elements while still making the world interactive.

The `PTE` target appears to be a text and panel engine:

- `plain text | at %s %s size %s text %s`
- `display messages`
- `comms text`
- `draw rect ... click id ...`

The `documents` target handles full-screen or panel-style documents, maps, passcodes, and texture-loading UI. It has costumes like:

- `view welcome message`
- `view outpost map`
- `passcode document`
- `facility map`
- `load textures`
- `preview full res`
- `preview half res`
- `select texture`

The renderer is therefore part of a larger game system, not a standalone demo.

## 22. Overlay And Cinematic Layers

The `overlay` target has:

- `draw bars %s`
- `show black overlay`
- `draw bars overlay`
- `show end screen`

It uses huge Pen sizes and black color/transparency to cover the screen. This is likely used for fade transitions, letterbox bars, cutscenes, loading, and end states.

Because the main renderer is low-level Pen drawing, overlays are best kept as separate targets. That prevents the world renderer from carrying UI state and lets transitions sit above the rendered scene.

## 23. Audio Integration

The renderer is supported by multiple audio targets:

- `step sounds`
- `motor sfx`
- `audio loops`
- `music`

`audio loops` has 3D-ish procedures:

- `go to %s %s %s`
- `create sfx: %s pos: %s %s %s loop mode: %s range: %s vol: %s pan? %s length: %s`

This implies sound emitters are placed in world space and mixed based on distance/range, at least approximately. Audio is part of the engine architecture, not just a few sounds on keypress.

That matters for the render feel. A low-resolution renderer can feel much richer if the audio reinforces space, distance, and machinery.

## 24. Why It Works In Scratch

The project succeeds because it avoids the most expensive Scratch patterns:

- It does not render full resolution.
- It uses active region loading, not whole-world rendering.
- It uses compact numeric lists for vertices and textures.
- It separates background/sky from triangle rendering.
- It keeps collision helpers separate from visible geometry.
- It caches texture data in lists.
- It uses a `time` buffer to avoid fully clearing the depth buffer each frame.
- It uses TurboWarp-compatible speed assumptions.
- It bakes a lot of lighting/atmosphere into art assets.

It also accepts Scratch-friendly visual compromises:

- low internal resolution,
- chunky texture sampling,
- likely affine UV interpolation,
- limited dynamic lighting,
- art-driven fog,
- region-based loading,
- simple overlays instead of shader effects.

These compromises are not failures. They are why the project fits inside Scratch.

## 25. Niche Implementation Details Worth Preserving

### Time Buffer Instead Of Clear

The `time` list paired with `depth` is one of the best tricks in the project. Clearing 19200 list items every frame would be expensive. Writing a frame id to touched pixels lets stale depth values remain harmless.

Recommendation: preserve this idea in any rebuild.

### Region-Specific Texture Atlas

The engine currently loads `region_pod` as a 256 x 256 texture. Region-specific atlases reduce memory and lookup complexity. They also allow each area to have its own palette and mood.

Recommendation: keep atlases by region, but add metadata for material properties if lighting is added.

### TextImage Compression

The custom `txtimg` format is wild but practical. It lets texture data live inside Scratch text/list/costume-friendly channels and be decompressed into lists.

Recommendation: rebuild this as a cleaner asset pipeline, but keep the concept: compressed texture payloads converted to numeric RGB lists before render.

### Debug Render Modes

The `render debug 3d` target is not optional. Debug modes are how the original author could tune projection, fill, collision, and clipping.

Recommendation: build debug views from the start: vertices, triangles, z-buffer heatmap, UV checker, bounding boxes, floor triangles, current region, and texture atlas.

### Separate World And Active Region

The project keeps a huge `WORLD.obj` database but renders only active region lists.

Recommendation: preserve the master-world/active-region split, but make the active region format more compact.

## 26. Recommendations: New Features

### Real Distance Fog

Add an explicit fog model instead of relying only on background art.

Possible Scratch-friendly version:

- Compute fog factor from depth per span or per coarse pixel.
- Blend texture color toward a fog color before drawing.
- Use only 4 to 8 fog bands to avoid expensive per-pixel math.
- Let each region define fog color and fog density.

For example:

- pod: dark blue-gray fog, low density.
- surface: pale dusty fog, medium density.
- night landing pad: black-blue fog with star/glare background.
- industrial areas: greenish or orange haze.

### Colored Lights

Add cheap colored lighting by region or by material rather than per-pixel point lights.

Practical options:

- Region tint: every texture sample in a region is biased toward a color.
- Sector tint: specific bounding boxes define red/blue/green lighting zones.
- Vertex tint: dynamic geometry can carry a light multiplier.
- Per-triangle light: use normal and one directional light, then apply one brightness/tint to the whole triangle.
- Per-span light: interpolate brightness across scanlines, but only if performance allows.

Colored lights would give huge visual payoff: red alarms, blue moonlight, green computer rooms, orange industrial tunnels.

### Directional Sun / Moon Light

The OBJ data includes normals. A cheap directional light could use triangle normals:

- dot normal with light direction,
- clamp to a few brightness bands,
- apply brightness to the whole triangle.

Do not start with per-pixel lighting. Per-triangle lighting is far cheaper and still gives form.

### Emissive Materials

Add material flags for things that should ignore darkness:

- screens,
- signs,
- LEDs,
- stars,
- warning strips,
- active terminals.

This can be a simple material metadata table: material name -> emissive strength or fixed color.

### Animated Texture Frames

The texture loader already handles atlas-like data. Animated materials could be implemented by offsetting UV or selecting an alternate atlas region:

- flickering monitors,
- scrolling conveyor belts,
- flowing energy,
- rotating warning lights,
- rain streaks.

Keep it sparse. Animated textures should be special cases, not every material.

### Better Fog/Light Interaction

Once fog and lighting exist, combine them:

- fog color can be region color,
- lights can reduce fog locally,
- alarm lights can tint fog red,
- distance fog can hide low-resolution artifacts.

This is the easiest way to make the renderer look more modern without making geometry more complex.

### Sky And Far-Plane System

The original already uses sky/atmosphere costumes. Rebuild this as a formal far-plane system:

- skybox/background image,
- horizon band,
- sun/moon sprite,
- glare overlay,
- stars layer,
- weather/fog color.

The background should be treated as part of rendering, not UI.

### Materials Metadata

Add a material table:

- texture name / atlas region,
- base brightness,
- fog response,
- emissive,
- collision type,
- footstep sound,
- render priority,
- alpha/cutout flag.

This would unify render, audio, collision, and interaction behavior.

### Portal/Room Visibility

The current region system is already close to a portal renderer. A rebuild could add room-to-room visibility:

- active room,
- neighbor rooms through open doors,
- max visibility depth,
- skip triangles outside visible portals.

This would make the renderer faster and allow bigger worlds.

## 27. Recommendations: Optimization

### 1. Keep The Logical Framebuffer Small

The 160 x 120 internal buffer is a good target. Higher resolution gets expensive quickly. Add adaptive resolution:

- raise resolution when still,
- lower resolution during fast motion,
- lower resolution during heavy scenes,
- lock high resolution for screenshots/documents if desired.

### 2. Pre-Bin Triangles By Screen Tile

Instead of testing/drawing every active triangle against the whole screen area, bin triangles into coarse screen tiles:

- divide screen into maybe 20 x 15 tiles,
- assign triangle bounding boxes to tiles,
- process only relevant spans per tile.

In Scratch this must be simple, but even rough binning can reduce work.

### 3. Region Culling Before Projection

Cull by region/subregion before projecting vertices:

- bounding boxes behind camera,
- boxes outside FOV,
- boxes beyond fog distance,
- closed-door rooms not visible.

Projection is cheaper than fill, but still expensive when done for many vertices.

### 4. Backface Culling

If not already fully used, add aggressive backface culling before the filler:

- compute triangle facing in camera/screen space,
- skip triangles facing away,
- optionally disable for two-sided materials.

This can nearly halve triangle work in closed meshes.

### 5. Near-Plane Clipping Before Expensive Fill

Near clipping exists. Make it early and explicit:

- reject triangles fully behind zclip,
- clip triangles crossing zclip,
- clamp insane projected coordinates,
- skip triangles with too-small screen area.

This avoids giant off-screen spans.

### 6. Material/Texture Row Cache

The `texture` 256-entry list suggests row or sample caching. Make this formal:

- cache current texture row,
- only rebuild row cache when `v` changes enough,
- cache common nearest-neighbor sample results,
- store packed color directly.

Texture lookup is list-heavy. Any cache helps.

### 7. Replace Per-Pixel Work With Span Work

Pen can draw horizontal lines. Use that wherever possible:

- if a scanline segment samples the same texture/color for several pixels, draw one line;
- quantize texture samples into small runs;
- accept lower horizontal texture precision for speed.

This trades texture sharpness for fewer pen operations.

### 8. Use Coarse Fog Bands

Fog can be a speed feature. If far triangles are heavily fogged, draw them with fewer samples:

- near: textured normally,
- mid: half-resolution sampling,
- far: flat fog-tinted material color,
- very far: skip entirely.

Fog can hide culling and low-detail transitions.

### 9. Sort Or Bucket By Depth For Early Rejection

Even with a z-buffer, drawing far triangles first or near triangles first changes cost.

Near-first can reject far pixels earlier if the depth test happens before color/texture lookup. Far-first can reduce overdraw artifacts if depth testing is coarse. The best choice depends on where Scratch cost lands.

Recommendation: test both with a debug counter for texture lookups and pen operations.

### 10. Compress Active Triangle Records

The active `tris` list mixes strings and numbers. For runtime, strings are expensive. Use directory markers only outside the hot loop and keep active render triangles numeric:

- vertex indices,
- uv indices or packed uv,
- material index,
- normal/light index,
- flags.

A separate material table can map numeric material ids back to names.

### 11. Precompute Sine/Cosine Tables

Camera and projection math uses rotations. Trig is expensive in Scratch/TurboWarp compared to list lookup.

Use lookup tables for:

- sin/cos by degree,
- maybe FOV scale values,
- maybe common inverse-depth bands.

### 12. Split Static And Dynamic Geometry

Static geometry can keep projected/culling state cached when the camera is not changing much. Dynamic geometry has to update, but most of the world does not move.

At minimum:

- keep dynamic subobjects in separate lists,
- process them after static region geometry,
- skip dynamic update when game state value has not changed.

### 13. Better Asset Preprocessing

The project currently contains huge lists and compressed strings. A rebuild should use an offline preprocessor to emit:

- packed region geometry,
- material table,
- texture atlas,
- collision data,
- bounding volume hierarchy,
- tag data,
- audio emitter data.

Scratch should load optimized data, not parse raw OBJ every time unless editing/debugging.

### 14. Dedicated Performance Counters

Add counters for:

- projected vertices,
- candidate triangles,
- clipped triangles,
- filled triangles,
- scanlines drawn,
- texture samples,
- depth passes,
- depth rejects,
- pen strokes,
- time spent by pass.

The original already has `FPS`, `dt`, and `rendered tris`. Expand that. Optimization without counters will be guesswork.

## 28. Recommended Rebuild Architecture

If rebuilding from ground zero while keeping the spirit but making it cleaner:

1. Asset compiler outside Scratch
   - Read OBJ/glTF.
   - Split into regions.
   - Build material table.
   - Bake texture atlases.
   - Emit compact Scratch-list payloads.

2. Scratch runtime data
   - Global camera state.
   - Active region vertex list.
   - Active triangle list.
   - Active material/texture metadata.
   - Depth/time buffers.
   - Collision helpers.
   - Tag/audio/document lists.

3. Runtime passes
   - Input and camera.
   - Region streaming.
   - Dynamic state update.
   - Vertex projection.
   - Triangle culling/clipping.
   - Background/fog/sky.
   - Textured fill.
   - Tags/documents/overlays.
   - Audio.

4. Debug modes
   - Wireframe.
   - Vertex cloud.
   - UV checker.
   - Texture atlas preview.
   - Z-buffer view.
   - Fog factor view.
   - Collision boundaries.
   - Region/portal view.

## 29. Final Takeaway

The Mast [3D] works because it uses Scratch as a data-driven software renderer, not as a normal sprite animation tool. It treats Scratch lists as memory, broadcasts as pass scheduling, custom blocks as render kernels, costumes as asset containers, and Pen as a programmable display.

Its most important ideas are:

- active region loading from a large OBJ-like database,
- real projected mesh geometry,
- custom texture intake and decompression,
- scanline triangle filling,
- depth/time framebuffer,
- low internal resolution,
- baked atmosphere and lighting,
- separate collision/interaction/audio systems,
- debug render modes.

For a rebuild, the biggest improvement would be to keep this architecture but make the render contract cleaner:

- explicit material table,
- explicit fog,
- optional per-triangle lighting,
- stronger culling,
- region/portal visibility,
- better asset preprocessing,
- better counters.

Do not start by adding more geometry. Start by making the pipeline easier to reason about, then add fog and lighting as first-class systems. That will make the new version feel richer while also making it faster.

## 30. Second-Pass Verification Notes

I made a second pass over the SB3 after writing the first version of this paper. The main conclusions held up, but a few claims deserve clearer confidence labels.

### Directly Verified

The project is a Pen-extension software renderer. The SB3 declares only the `pen` extension, and the rendering targets use Pen blocks as the final output path.

The engine is split across 21 targets and 187 monitors. The important render/engine targets are `main`, `processor`, `obj loader`, `img loader`, `TextImage`, `player`, `render debug 3d`, `TexturedFiller`, `background`, `tags`, `PTE`, `documents`, and `overlay`.

The active region really is list-backed. In the captured state, the Stage has `verts`, `tris`, `floor tris`, `verts projected`, `verts cam space`, `boundaries`, `bounding boxes`, `loaded textures`, `loaded textures metadata`, and TextImage channel lists.

The OBJ source is real. The `obj loader` target contains a 40070-entry `WORLD.obj` list with Blender/OBJ-style records: `v`, `vt`, `vn`, `f`, `usemtl`, and object headers. It also contains parsed lists for `v.x`, `v.y`, `v.z`, `vt.u`, `vt.v`, `vn.x`, `vn.y`, `vn.z`, and `f`.

The current texture really is a 256 x 256 region texture. `loaded textures` has 65536 entries, while `loaded textures metadata` records `region_pod`, `0`, `256`, `256`.

`TexturedFiller` really owns the central triangle fill. Its recursive procedure graph confirms:

- `render textured scene` reads `tris`, `verts cam space`, `verts projected`, `clip coords`, `bounding boxes`, and `loaded textures metadata`.
- `3D: Fill Scanline Triangle ...` increments `rendered tris`, sorts/fills using `fill temp`, and calls `Inner Fill`.
- `Inner Fill ...` calls `Fill Tri Until target...` twice, which matches the usual top-half/bottom-half scanline triangle split.
- `Fill Tri Until target...` reads/writes `depth`, `time`, interpolated x/z/u/v values, and Pen color/size state.
- `INTERNAL: Internal Setup` rebuilds `depth`, `time`, `fill temp`, and `clip coords` when needed.

The depth/time buffer claim is direct. `TexturedFiller` has `depth` and `time` lists, both length 19200 in the captured state. The blocks read from both lists, replace entries in both lists, and write `3D: This Frame` into `time`.

Near-plane clipping is direct. The renderer writes `clip coords`, uses `clip count`, and captured clip coordinates sit at z values approximately equal to the Stage `zclip` value of `0.1`.

The image/texture intake system is real. `img loader` has scan procedures, dark lookup tables, ASCII lookup tables, compressed texture splitting, and 124 costumes including `data0` through `data22`. `TextImage` has decompress/read/write procedures for `RGB8` and `A8` payloads.

### Refined Or Lower-Confidence Claims

The `texture` list inside `TexturedFiller` is 256 entries and is definitely a render-time texture working list. I described it as probably a row/cache. That remains plausible, but the SB3 evidence alone does not prove the exact cache strategy. The safe statement is: it is a 256-entry working texture buffer used by the filler alongside the full 65536-entry `loaded textures` list.

The UV interpolation appears affine from exposed variable names and scanline structure. I did not prove the absence of perspective-correct interpolation by fully symbolically decompiling every expression. The safe statement is: the exposed data flow shows scanline interpolation of x/z/u/v; if perspective correction exists, it is not obvious as a clean reciprocal-depth pipeline.

Fog is not a named renderer subsystem. The first paper already said this, and the second pass reinforces it. There is no clean `fog` variable or `draw fog` procedure in the SB3 metadata. Atmosphere is produced by background art, sky/horizon assets, transparency, low resolution, and texture/color choices.

Lighting is not a conventional dynamic light system. Normals exist, and Pen color parameters are used in some targets, but there is no obvious point-light or per-pixel light accumulation pipeline. The safest statement is: lighting is mostly baked/material/art-driven, with some target-specific Pen color effects.

The engine's parse/load lifecycle is mixed. The project stores a full `WORLD.obj`, parsed source lists, and active region lists. Some loader procedures parse/cache the source data; the captured state already has parsed lists populated. For a rebuild, the important point is not whether the original parses every time, but that it carries more raw source data in Scratch than an optimized runtime strictly needs.

## 31. Architecture Choices That Are Good

### Region Streaming Is The Biggest Win

The original does not try to render the whole world. It keeps a master object database and activates a region such as `pod`. That is exactly the right instinct for Scratch. Region streaming keeps active `verts`, `tris`, `floor tris`, boundaries, and texture metadata small enough to work with.

For a rebuild, keep this. Make it even more formal: each region should have one compact packet containing render triangles, collision helpers, tags, audio emitters, texture atlas metadata, and neighbor/portal metadata.

### The OBJ Directory Is A Good Authoring Bridge

The `obj directory` lets a Blender-style world become Scratch data. Region labels such as `pod,VZ`, `pod,FL`, and `...,BB` are practical because artists/designers can organize the world in meaningful chunks, then the Scratch engine can load those chunks.

For a rebuild, keep the authoring idea but move the expensive parsing outside Scratch. Let Blender or an external converter emit pre-packed numeric lists.

### The Depth/Time Buffer Is Excellent

The paired `depth` and `time` lists are one of the smartest choices in the project. A normal clear of 19200 depth entries every frame would be wasteful. Writing the frame id into `time` lets old values remain in the list without counting as current.

For a rebuild, preserve this exact idea. It is one of the rare optimizations that is both simple and powerful in Scratch.

### Low Internal Resolution Is The Correct Compromise

At `DISPLAY: Resolution = 3`, the logical buffer is 160 x 120, scaled to 480 x 360. That is the right kind of compromise: it makes per-pixel-ish rendering possible while giving a recognizable full-stage image.

For a rebuild, treat resolution as a quality setting and a dynamic performance lever.

### Systems Are Separated Well

The original separates concerns better than most Scratch 3D projects:

- `processor` handles projection and dynamic geometry.
- `TexturedFiller` handles triangle filling.
- `obj loader` handles world data.
- `player` handles collision and floor height.
- `background` handles sky/atmosphere.
- `tags`, `PTE`, `documents`, and `overlay` handle UI/interaction.
- audio targets handle sound.

This is good architecture. It is easier to improve than a single giant sprite containing everything.

### Debug Renderers Are A Real Strength

The `render debug 3d` target is a sign of mature engineering. It can render vertices, triangles, floor triangles, and bounding boxes. For a Scratch renderer, debug visibility is not optional. Without it, every projection or clipping bug becomes guesswork.

For a rebuild, debug modes should exist before the final art pass.

### TextImage Is Weird But Clever

The custom `txtimg`/TextImage system is an impressive answer to a Scratch-specific problem: how do you get texture data into lists without depending on normal file IO? It uses compressed text/image payloads, decompression procedures, and channel lists.

For a rebuild, the exact format can be replaced, but the principle is good: import or decompress once, then render from numeric texture lists.

### World-Space Tags And Audio Are Good Design

Tags and audio emitters appear to live in world space and project/mix relative to the camera. That makes the low-res world feel interactive and spatial. It also avoids putting every prompt or sound into the visible mesh.

For a rebuild, keep tags, prompts, and sound emitters as data attached to regions.

### Art-Driven Atmosphere Is Pragmatic

The original uses background costumes, horizon assets, glare, skyboxes, and baked texture mood instead of trying to compute everything. That is smart. In Scratch, atmosphere should be partly art-directed.

For a rebuild, keep art-driven atmosphere but add explicit fog/lighting controls on top.

## 32. Architecture Choices That Hurt Or Limit It

### Too Much Raw Source Data Lives In Scratch

Keeping a full 40070-entry OBJ and parsed lists inside the project is flexible, but expensive and awkward. Scratch lists are slow and visually noisy as a database.

Improvement: use an offline asset compiler, but be precise about what that means in Scratch. Scratch still needs the compiled data embedded into the project somehow: lists, costumes, compressed text, or generated `project.json` data inside the SB3. The avoidable part is not "data inside Scratch"; that part is real. The avoidable part is storing raw OBJ/glTF text and making Scratch parse it during gameplay. Keep raw authoring files outside the runtime, then bake compact Scratch-native region packets into the SB3.

### String Markers Appear In Runtime Lists

Lists like `tris` contain markers such as `VZ ###` and `region_pod`. That is readable, but strings in hot data structures are risky. They make loops branchier and make accidental type confusion easier.

Improvement: keep human-readable markers in source/build data, but runtime render lists should be numeric. Use material/region ids instead of names in hot loops.

### The Material Contract Is Too Implicit

The current renderer knows about textures and region names, but the material system is not explicit enough. There should be a single table that says what every material means.

Improvement: add a material table with numeric material id, texture atlas id, UV transform, light response, fog response, emissive strength, alpha/cutout mode, collision surface type, and footstep sound id.

### Render State Is Very Global

Scratch encourages global variables, and this project uses many of them: camera, texture metadata, internal filler variables, render mode, region, game states. That works, but it makes debugging harder because many targets can depend on the same mutable state.

Improvement: define a small "frame context" contract. Only certain variables should be written during a frame pass, and each pass should have a known owner.

### Broadcast Coupling Is Hard To Trace

Broadcasts are useful, but a render frame built from many broadcasts can become invisible control flow. It is hard to answer "what exactly happens this frame?" without tooling.

Improvement: create a single scheduler target or clear frame-order table. Broadcasts can remain, but the pass order should be documented and ideally counted.

### Scanline Pen Rendering Is The Main Bottleneck

The Pen path is clever, but every Pen color/size/move/down/up operation has cost. Textured scanline rendering in Scratch is always fighting this.

Improvement: reduce Pen operations before reducing math. Draw longer spans where acceptable, quantize color/fog bands, skip tiny triangles, and use lower detail for distant surfaces.

### No Formal Fog/Lighting Layer

The original mood is strong, but fog and lighting are mostly implicit. That makes it harder to tune and harder to extend.

Improvement: add fog and lighting as explicit material/region inputs, but keep them banded and cheap.

### Collision And Render Geometry Are Parallel But Not Unified By Metadata

The original has separate render triangles, floor triangles, boundaries, and bounding boxes. That separation is good. The missing piece is a shared region/material metadata contract that ties them together.

Improvement: every region packet should include render data, collision data, tags, audio emitters, and material metadata generated from one source.

### Clipping Is Sophisticated But Probably Narrow

Near-plane clipping is present and good. Full screen-edge clipping and portal clipping are less obvious. Without them, the filler can still waste time walking spans that are mostly off-screen or not visible through the current room.

Improvement: add cheap bounding tests before fine clipping: triangle screen bbox reject, region bbox reject, portal/room reject, and minimum-area reject.

## 33. Expanded Recommendations With Implementation Direction

### A. Build An Offline Asset Compiler

Do this first. It will make every later renderer improvement easier.

Important Scratch-specific clarification: this does not mean the Scratch project can freely load OBJ or glTF files from disk at runtime. A Scratch/SB3 project is essentially self-contained. The offline compiler would run outside Scratch, read the raw authoring files, then write the converted data back into the SB3 as Scratch-native assets.

Input:

- OBJ or glTF from Blender.
- Texture atlas images.
- Region definitions.
- Door/lift/dynamic object names.
- Collision helper meshes.
- Tag/audio/document markers.

Output:

- `regions`: one compact list packet per region.
- `materials`: numeric material table.
- `textures`: compressed atlas payloads.
- `collision`: floor triangles, boundary lines, bounding boxes.
- `portals`: region-to-region visibility links.
- `entities`: tags, documents, triggers, audio emitters, dynamic objects.

Implementation in Scratch:

- Scratch should not parse raw OBJ/glTF in normal gameplay.
- Scratch should receive already-packed numeric lists, compressed text payloads, or costume-backed data that was generated before the project runs.
- The compiler can patch `project.json` directly, create/update Scratch lists, add data costumes, and package the final `.sb3`.
- The project may still include some ugly-looking embedded data because Scratch needs the data locally. The win is that the embedded data is already in the shape the renderer wants.
- Keep a debug/import mode that can read raw-ish data if you still want in-project experimentation.

Why it matters:

- Faster startup.
- Smaller hot lists.
- Easier render loops.
- Cleaner material/texture handling.
- Less chance of string/number mixups.

### B. Define A Runtime Triangle Format

Create one numeric triangle record. Do not let the hot renderer infer structure from mixed list markers.

Suggested fields:

- vertex index A, B, C,
- uv index A, B, C or packed UV values,
- material id,
- normal id or packed normal,
- flags.

Optional fields:

- region local id,
- dynamic object id,
- precomputed area or plane side,
- light group id.

Implementation:

- Store triangles in a flat list.
- Store `triStride` as a constant.
- Store material names in a separate table for debug only.
- When debugging, show material names by looking up ids after the frame, not inside the fill loop.

### C. Make Materials First-Class

Add a material table. This is the single biggest feature unlock after the asset compiler.

Suggested material fields:

- material id,
- display name,
- texture atlas id,
- atlas x/y/w/h,
- UV scale and offset,
- base tint,
- brightness multiplier,
- fog mode,
- fog strength,
- emissive amount,
- alpha/cutout mode,
- two-sided flag,
- collision surface type,
- footstep/audio id.

Implementation in Scratch:

- Keep separate parallel lists for material fields, or one flat material list with a fixed stride.
- During triangle setup, resolve material id once.
- During fill, use numeric material id to fetch only the few fields needed for that pass.

Payoff:

- Fog becomes easy.
- Lighting becomes controlled.
- Emissive screens/signs become cheap.
- Footsteps and collision can match the visible surface.

### D. Add Explicit Fog In Three Tiers

Do not begin with full per-pixel volumetric fog. Build it in tiers.

Tier 1: region fog

- Each region has `fog color`, `fog near`, `fog far`, and `fog max`.
- The renderer computes a coarse fog band from depth.
- Apply the fog band per triangle or per scanline.

Tier 2: material fog response

- Some materials fog strongly: rock, distant metal, ground.
- Some fog weakly: screens, lamps, stars, UI.
- Material table field: `fog response`.

Tier 3: local fog volumes

- Add simple boxes or spheres as fog zones.
- A fog volume can override region fog color/density.
- Use it for steam, dust, smoke, cryo rooms, or exterior haze.

Scratch implementation:

- Use 4, 6, or 8 fog bands.
- Precompute fog-tinted palettes for common material colors if possible.
- For full texture samples, blend by coarse band, not arbitrary floating math every pixel.
- For far triangles, stop sampling texture and draw a fog-tinted flat span.

Optimization benefit:

- Far detail can be skipped.
- Tiny distant triangles can be culled.
- Lower texture precision becomes visually acceptable.

### E. Add Cheap Lighting In Four Steps

Step 1: ambient region light

- Every region defines base brightness and tint.
- Apply this to texture samples or material colors.

Step 2: per-material emissive

- Screens, lamps, signs, stars, and terminals ignore darkness.
- Emissive materials can also render in front of fog slightly.

Step 3: per-triangle directional light

- Use stored normals.
- Dot normal with sun/moon/light direction.
- Quantize to maybe 5 brightness bands.
- Apply one brightness per triangle.

Step 4: local colored light volumes

- Do not loop over every point light per pixel.
- Define boxes/spheres with color and radius.
- Apply local light per triangle center or per object, not per pixel.

Scratch implementation:

- Keep light bands numeric.
- Precompute common tint/brightness combinations.
- Do not let lighting call multiple list lookups inside every inner pixel unless the scene is very low resolution.

Good first lights:

- red alarm light,
- blue moonlight,
- green terminal glow,
- orange industrial lamp,
- white flashlight cone as a limited overlay or triangle filter.

### F. Add Portal Or Room Visibility

The current region system is close to this already. Formalize it.

Data needed:

- rooms/subregions,
- portal rectangles or doorways,
- neighbor region ids,
- door open/closed state,
- max visible portal depth.

Runtime:

- Start from the current room.
- Add connected rooms visible through open portals.
- Reject triangles outside visible room set.
- For closed doors, render door geometry but skip the room behind it.

Scratch-friendly version:

- Do not do polygon portal clipping at first.
- Just use room ids and door states.
- Add screen-space portal rectangles later if needed.

Payoff:

- Big triangle-count reduction.
- Better horror/adventure pacing.
- More reliable occlusion than pure distance fog.

### G. Add Backface And Small-Triangle Culling

Before calling the filler:

- Reject triangles whose projected area is too small.
- Reject backfaces unless material is two-sided.
- Reject triangles outside screen bbox.
- Reject triangles fully behind zclip.

Implementation:

- Use projected x/y values already in `verts projected`.
- Compute signed area in screen space.
- Compare absolute area to a threshold based on resolution.
- For far triangles, raise the threshold.

This is cheap and high impact.

### H. Improve Texture Sampling Without Going Full GPU

Keep nearest-neighbor texture sampling first. Add smart compromises:

- Use texture row/working-buffer cache intentionally.
- Use lower mip-like versions for distant geometry.
- Quantize UVs for far spans.
- Draw flat material color beyond fog distance.
- Precompute `u` and `v` increments per scanline.

If you add mipmaps:

- Store 256 x 256, 128 x 128, 64 x 64, maybe 32 x 32.
- Pick mip level by depth band.
- This reduces shimmer and can reduce list lookup cost.

### I. Improve Depth Buffer Strategy

Keep the time buffer. Add two refinements:

- Track dirty screen bounds for the current frame.
- Track per-tile nearest depth for coarse rejection.

Per-tile depth:

- Divide the logical screen into maybe 20 x 15 tiles.
- Store nearest depth per tile.
- If a far triangle's bbox tile is already filled by nearer geometry, skip or reduce detail.

This does not need to be perfect. Even imperfect coarse rejection can save work.

### J. Add Adaptive Quality

Use performance counters to change quality automatically.

Inputs:

- `FPS`
- `dt`
- `rendered tris`
- texture sample count
- pen stroke count

Quality knobs:

- `DISPLAY: Resolution`
- far texture detail,
- fog distance,
- max portal depth,
- tiny triangle threshold,
- background detail,
- tag update frequency.

Behavior:

- During fast movement, lower resolution slightly.
- When still, raise quality.
- In heavy regions, reduce distant detail.
- During menus/documents, pause world fill.

### K. Formalize The Frame Scheduler

Create a documented frame order:

1. input,
2. game states,
3. region streaming,
4. dynamic geometry,
5. camera constraints,
6. projection,
7. background,
8. world fill,
9. tags,
10. documents/UI,
11. overlay,
12. audio.

Implementation:

- One owner target should trigger passes in order.
- Keep broadcasts, but make pass names consistent.
- Add a frame counter and pass timing/counter variables.

This will make debugging much easier than relying on scattered broadcast behavior.

### L. Add A Render Contract Document For Yourself

Before rebuilding, write a small spec that answers:

- What coordinate system is world space?
- Which axis is up?
- Which units are meters/blocks?
- What is the camera near plane?
- What is the internal screen size at each resolution?
- What is a triangle record?
- What is a material record?
- What is a region packet?
- Who owns each global variable?
- Which lists are hot-path and must be numeric-only?

The original engine is impressive, but a rebuild can be cleaner if the data contracts are written down first.

## 34. Additions I Would Prioritize In Order

1. Offline asset compiler and numeric region packets.
2. Material table.
3. Verified clean triangle format.
4. Pass scheduler and counters.
5. Backface/small-triangle/screen-bbox culling.
6. Explicit region fog.
7. Per-triangle directional lighting.
8. Emissive materials.
9. Portal/room visibility.
10. Mip/far-detail texture sampling.
11. Local colored light volumes.
12. Adaptive quality.

This order matters. Fog and colored lights are more fun, but the data model and counters should come first. Otherwise every feature becomes another special case in the hot loop.

## 35. What To Keep From The Original

Keep the ambition: a real mesh renderer in Scratch, not a fake hallway raycaster.

Keep the region approach. It is the reason the world can be large.

Keep the low-res chunky aesthetic. It is not merely a limitation; it is part of the style and performance strategy.

Keep the depth/time buffer. It is one of the strongest technical choices in the project.

Keep debug render modes. They will save the rebuild.

Keep world-space tags, documents, and spatial audio. They make the renderer feel like a game engine rather than a graphics demo.

Keep the art-driven atmosphere. Add explicit fog and lighting, but do not replace all mood with math.

Keep the separation between render geometry and collision helpers. Just connect them with cleaner metadata.

Keep texture compression/import as a pipeline concept, even if the exact TextImage format gets replaced.

## 36. What To Change First

The first real rewrite should not be "make prettier triangles." It should be "make every render input explicit."

Start with these contracts:

- `RegionPacket`
- `MaterialTable`
- `TextureAtlas`
- `TriangleBuffer`
- `CollisionBuffer`
- `FrameContext`
- `RendererStats`

Once those exist, new features become controlled additions:

- Fog reads `MaterialTable` and `FrameContext`.
- Lighting reads normals/materials and writes brightness bands.
- Portal culling reads `RegionPacket`.
- Audio reads region entity data.
- Debug views read the same buffers as the renderer.

That is how the rebuild becomes "a tad different" in the good way: less mysterious, more extensible, and probably much faster.
