# place_template — findings (work in progress, saved early)

Sources: S=/tmp/claude-0/s/964308353904/scratchpad
- vanilla (official names): $S/labsrv/libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar  ("SRG")
- NeoForge-patched classes that REPLACE the vanilla ones at runtime: $S/labsrv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar ("NF")
  (1613 classes, 1181 of them also in SRG; e.g. StructureTemplate, Level, ServerLevel, ServerChunkCache, ChunkMap, DistanceManager, Block are NF; PlaceCommand, StructureTemplateManager, StructurePlaceSettings, ChunkPos are vanilla only)
- mod mixins really applied in the lab: lines "Mixing X from Y into Z" of $S/labsrv/logs/debug.log (the log of lab run 1, 07:39-07:41)
- javap outputs kept in $S/wf/place_template/out/javap/

## PRELIMINARY (see final sections below once written)
- PlaceCommand.placeTemplate (SRG, only mixin = Moonlight into placeStructure): checkLoaded(level, new ChunkPos(pos), new ChunkPos(pos.offset(template.getSize()))) -> unrotated size.
- transform CLOCKWISE_90 pivot ZERO: (x,y,z) -> (-z, y, x), then + pos. Generator mapping is right.
- file: size [457,35,164] List<Int>, DataVersion Int 3955, palette 66, blocks 69762 (no nbt, no air), entities 0.
