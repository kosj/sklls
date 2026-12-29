"""Which actor does a strange surface in the picture belong to? Hides every actor whose label, name or static mesh starts with one of the given words and shows again what an earlier call hid.

In the running game or the editor (Python plugin on):   py "<path>/hide_by_name.py" Rock_ SM_Cliff_2        without words: shows all again
Take one picture as it is, then one with each suspect hidden, all from the same camera. The suspect is the one whose picture lacks the surface.
Labels exist only in editor builds. Nothing is saved: do not save the map while something is hidden."""
import sys
import unreal


def world():
    for w in unreal.ObjectIterator(unreal.World):
        if w.get_path_name().startswith('/Game/') and unreal.GameplayStatics.get_player_controller(w, 0):
            return w                                                                                            # the running game first
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


kept = unreal.__dict__.setdefault('_hidden_by_name', [])
for actor in kept:
    actor.set_actor_hidden_in_game(False)
kept.clear()
for actor in unreal.GameplayStatics.get_all_actors_of_class(world(), unreal.Actor) if sys.argv[1:] else []:
    part = actor.get_component_by_class(unreal.StaticMeshComponent)
    mesh = part.static_mesh.get_name() if part and part.static_mesh else ''
    label = actor.get_actor_label() if hasattr(actor, 'get_actor_label') else ''
    if any(n.startswith(w) for w in sys.argv[1:] for n in (label, actor.get_name(), mesh) if n):
        actor.set_actor_hidden_in_game(True)
        kept.append(actor)
unreal.log('HIDE_BY_NAME %s: %d %s' % (sys.argv[1:], len(kept), [a.get_name() for a in kept][:12]))
