"""Names the one static mesh behind a stray shape when there is no suspect: 13 pictures tell one of 8192 parts.

In the running game, same camera for all pictures:   py "<path>/find_by_bits.py" <folder> <k>      then a picture, for k = 0, 1, 2 ... ; <folder> off shows all again
Every single static mesh part gets a number; picture k hides all parts whose number has bit k. Shape gone in picture k: bit k is 1. Shape still there: 0.
The first call writes <folder>/bits.json, a list: entry <number> is [part, mesh, place]. Instanced meshes, landscape and particles are not among them: shape there in every picture = look there (hide_by_name.py)."""
import json, os, sys
import unreal

folder, k = sys.argv[1], sys.argv[2]
if not hasattr(unreal, '_find_bits'):
    world = next(w for w in unreal.ObjectIterator(unreal.World) if w.get_path_name().startswith('/Game/') and unreal.GameplayStatics.get_player_controller(w, 0))
    parts = [c for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor) for c in a.get_components_by_class(unreal.StaticMeshComponent) if not isinstance(c, unreal.InstancedStaticMeshComponent) and c.is_visible()]
    unreal._find_bits = sorted(parts, key=lambda c: c.get_path_name())
    rows = [[c.get_path_name().split('PersistentLevel.')[-1], c.static_mesh.get_path_name().split('.')[0] if c.static_mesh else '', [round(v) for v in c.get_world_location().to_tuple()]] for c in unreal._find_bits]
    json.dump(rows, open(os.path.join(folder, 'bits.json'), 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
for i, c in enumerate(unreal._find_bits):
    c.set_visibility(k == 'off' or not (i >> int(k)) & 1, False)
unreal.log('FIND_BY_BITS %s of %d parts, %d pictures needed' % (k, len(unreal._find_bits), max(1, (len(unreal._find_bits) - 1).bit_length())))
