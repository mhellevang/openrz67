# Case in SolidCraft

The case script moved from build123d to SolidCraft (December 2026). The geometry, parameters
and checks are the same; the old script is in git history before this change.

What differs from the build123d version:

- **Text size** is SolidCraft's capital height, not build123d's font size. 4.35 / 3.0 give
  the same text width as 5.8 / 4.0 did (OpenRZ67 about 33.0 mm wide).
- **Glyph growth** (`lid_text_bold`) is a sketch offset of the text curves, with the original
  curves turned into construction. Growing the cut tool instead (Combine's `offset`) failed on
  the glyph surfaces. The stroke check works the same way: the raw text shrunk by the offset
  must give one body per glyph.
- **Inlay volume** came out about 1 % smaller (100.6 vs 101.6 mm³): the two text engines lay
  out the glyphs slightly differently. Base, lid and light pipe match to within tessellation.
- **R and Z touch** in the grown text, about 0.1 mm apart raw in both engines. The build123d
  version kept them as separate solids by a few microns; at print resolution they were
  touching there too.
- **Geometric checks** are `inspect.interference` volumes between the parts and probe bodies
  instead of boolean intersections. The probes are deleted from the timeline before saving.
