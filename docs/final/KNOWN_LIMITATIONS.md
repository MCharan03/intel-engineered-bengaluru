# Known limitations

## Scientific

- The flood model is a game-scale prototype. Drainage, infiltration and transfer
  fractions are assumptions, not measured values.
- The surrogate learned from the solver. Agreement with the solver is not
  evidence of real forecast skill.
- No observed Bengaluru flood depth, extent or gauge series is used anywhere in
  this build.
- The district is Bengaluru-inspired. It is not a geographic digital twin, and
  its streets, lake and buildings do not correspond to a real survey.
- Interventions act on a few cells, so real improvements are often a few
  centimetres. The interface reports them unchanged, including when they are
  small.

## Rendering

- Converted vehicle source GLBs are single static meshes. The bus and
  auto-rickshaw therefore use readable runtime meshes rather than the imported
  bodies, whose materials render almost black on the tested Intel path.
- Character art is functional, not detailed. Skin and clothing use solid
  authored colours.
- Visual dressing, foliage and landscaping are artistic and carry no scientific
  meaning.

## Product

- Only one district and three missions exist.
- The technology demonstration and the sandbox are presentation features; they
  do not change the story save.
- The opening is a fixed 20-second cinematic and can be skipped with Space.

## Verification gaps

- The hands-on feel of the camera, mouse capture and fullscreen presentation on
  the venue monitor has not been checked by a human in this session.
- Audio was verified as loadable and playing, not measured for loudness.
- The official Intel Safe Bengaluru submission guide was not available in the
  workspace, so guide-specific requirements could not be checked.
