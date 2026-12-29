"""MON_002 wolf on a stage inside the running game: runs in UnrealEditor -game through `py <this> <spec.json>`, saves no content.
Spec: {"out": folder, "res": "1280x720", "map": "/Game/...", "boot": 45, "shots": ["size", "walk", ...], "every": 1}. Start the game with -UseFixedTimeStep -FPS=30, so one frame is 1/30 s.
New wolves wear the Groom fur when it is there (spec "fur": false switches it off; walk, facebare and lods are always without).
size: new wolf, player and today's wolf. face, idle, walk, run, bite, leap, howl, death: one clip. lods: the four levels. levels, levelsfar: the accepted fur beside the levels of the game fur. zoom: the camera backs away through all levels. mane: the same dash with the mane still and moving. perf: frame times of five wolves per kind of fur (csv). fight: five real monsters (M_WOLF, game code as it is) that wear the new wolf only for this run; fightold: the same with today's wolf."""
import json, math, os, sys, time, traceback, unreal
SPEC = json.load(open(sys.argv[1], encoding='utf-8')); OUT, RES = SPEC['out'], SPEC.get('res', '1280x720'); WP = SPEC['map'] + '.' + SPEC['map'].rsplit('/', 1)[1]; os.makedirs(OUT, exist_ok=True)
W = '/Game/Characters/Monsters/PNWolf/'; V = unreal.Vector; GS = unreal.GameplayStatics; AT = SPEC.get('at', [0, 0, 0]); FLOOR = AT[2]
S = {'t0': time.monotonic(), 'ready': None, 'shot': -1, 'k': 0, 'actors': [], 'cam': None, 'log': [], 'handle': None, 'state': {}}
world = lambda: unreal.find_object(None, WP); pc = lambda: GS.get_player_controller(world(), 0); run = lambda c: unreal.SystemLibrary.execute_console_command(world(), c, pc()); clip = lambda n: unreal.load_asset(W + 'Animations/PNAS_Wolf_' + n)
rot = lambda yaw, pitch=0.: unreal.Rotator(roll=0., pitch=pitch, yaw=yaw)
def spawn(cls, loc, yaw=0., before=None):
    t = unreal.Transform(location=loc, rotation=rot(yaw)); g = unreal.get_default_object(GS); a = g.call_method('BeginDeferredActorSpawnFromClass', args=(world(), cls, t, unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None))      # not offered by name, but there
    if before: before(a)
    g.call_method('FinishSpawningActor', args=(a, t)); return a
def put(o, name, value):      # in a running game Python only knows the C++ name of what blueprints cannot touch
    c = ''.join(q.title() for q in name.split('_'))
    for n in (name, c, 'b' + c):
        try: o.set_editor_property(n, value); return
        except Exception as e: err = str(e)
    raise RuntimeError(err)
SIM = '(bOverrideSettings=True,SimulationSetup=(bLocalSimulation=True,LinearVelocityScale=%(lin)g,AngularVelocityScale=%(ang)g,LocalBone="%(bone)s",TeleportDistance=150.0),SolverSettings=(bEnableSimulation=%(on)s),ExternalForces=(GravityVector=(X=0,Y=0,Z=%(grav)g),AirDrag=%(drag)g),MaterialConstraints=(BendDamping=%(damp)g,BendStiffness=%(stiff)g,StretchDamping=0.05,StretchStiffness=1.0,StaticFriction=0.1,KineticFriction=0.1,StrandsViscosity=1.0,CollisionRadius=0.1))'
GAME = 'PNGA_WolfFurGame'; ACC = 'PNGA_WolfFur'; SKINS = dict.fromkeys(('PNMI_Wolf_Body', 'PNMI_Wolf_Head', 'PNMI_Wolf_HeadBoss'), 'FurShade')
def fur(actor, mesh, name=None, sim=None, shade=None):      # name: groom asset; sim: numbers for the mane's movement, None = it lies still; shade: strength of the shade stored with the strands (asset: 1)
    name = name or SPEC.get('groom', GAME); skin = 0. if name == ACC else 1.; [mesh.create_dynamic_material_instance(i, mesh.get_material(i)).set_scalar_parameter_value('FurShadeAmount', 0.) for i in range(mesh.get_num_materials()) if not skin and 'FurShade' in SKINS.get(str(mesh.get_material(i).get_name()), '')]      # the accepted fur throws its own shadow on the skin
    if not SPEC.get('fur', True) or not unreal.load_asset(W + 'Fur/' + name + '_Binding'): return None
    t = unreal.Transform(); g = actor.call_method('AddComponentByClass', args=(unreal.GroomComponent, True, t, True)); g.set_editor_property('groom_asset', unreal.load_asset(W + 'Fur/' + name)); g.set_editor_property('binding_asset', unreal.load_asset(W + 'Fur/' + name + '_Binding'))
    q = g.get_editor_property('simulation_settings'); q.import_text(SIM % dict(dict(on=bool(sim), lin=.4, ang=.6, bone='spine_03', drag=.15, damp=.1, stiff=.35, grav=0.), **(sim or {}))); g.set_editor_property('simulation_settings', q)
    K = unreal.AttachmentRule.SNAP_TO_TARGET; g.attach_to_component(mesh, '', K, K, K, False); actor.call_method('FinishAddComponent', args=(g, True, t))
    if shade is not None: d = unreal.MaterialLibrary.create_dynamic_material_instance(world(), unreal.load_asset(W + 'Fur/PNM_WolfFurGame')); d.set_scalar_parameter_value('Shade', shade); g.set_material(0, d)
    return g
def wolf(x, y, yaw, anim, loop=True, old=False, start=0., bare=False, **wear):
    a = spawn(unreal.SkeletalMeshActor, V(AT[0] + x, AT[1] + y, FLOOR), yaw); c = a.get_component_by_class(unreal.SkeletalMeshComponent); m = unreal.load_asset('/Game/Characters/AnimalVarietyPack/Wolf/Meshes/SK_Wolf' if old else W + 'PNSK_Wolf'); c.set_skeletal_mesh_asset(m)
    if old: b = m.get_imported_bounds(); a.set_actor_scale3d(V(1, 1, 1) * (45. / b.box_extent.z))      # as the game does it: 90 cm from sole to ear
    c.play_animation(anim, loop); c.set_position(start, False); S['actors'].append(a); old or bare or fur(a, c, **wear); return a, c
def eye(loc, look, fov=40.):
    if not S['cam']: S['cam'] = spawn(unreal.CameraActor, V(*loc)); S['cam'].get_component_by_class(unreal.CameraComponent).set_editor_property('constrain_aspect_ratio', False)
    a, b = V(AT[0] + loc[0], AT[1] + loc[1], FLOOR + loc[2]), V(AT[0] + look[0], AT[1] + look[1], FLOOR + look[2]); S['cam'].set_actor_location_and_rotation(a, unreal.MathLibrary.find_look_at_rotation(a, b), False, True); S['cam'].get_component_by_class(unreal.CameraComponent).set_field_of_view(fov)
    if GS.get_player_controller(world(), 0).get_view_target() != S['cam']: pc().set_view_target_with_blend(S['cam'], 0.)
def hide(v):
    p = pc().get_controlled_pawn()
    if p: p.set_actor_hidden_in_game(v)
def single(name, frames, loop, cam, speed=0., bare=False):
    def f(k):
        st = S['state']
        if k == 0: hide(True); st['a'], st['c'] = wolf(0, 0, 0, clip(name), loop, bare=bare)
        x = speed * k / 30.
        if speed: st['a'].set_actor_location(V(AT[0] + x, AT[1], FLOOR), False, False)      # never teleport a wolf with fur: the strands lose their velocity and the ground shows through as pale specks
        e, l, fov = cam(k, x); eye(e, l, fov)
    return frames, f
side = lambda d, h, cx=-55, look=45, fov=40: (lambda k, x: ((x + cx, -d, h), (x + cx, 0, look), fov)); quarter = lambda d, h, a=35, look=50, cx=-30, fov=40: (lambda k, x: ((x + cx + d * math.cos(math.radians(a)), -d * math.sin(math.radians(a)), h), (x + cx, 0, look), fov))
def size(k):
    if k == 0:
        hide(False); wolf(0, -110, -20, clip('Idle')); wolf(0, 120, -20, unreal.load_asset('/Game/ACE/M01/Art/Wolf/AS_PNWolf_Idle'), old=True); p = pc().get_controlled_pawn(); p and p.set_actor_location(V(AT[0] - 20, AT[1], FLOOR + 92), False, True); p and p.set_actor_rotation(rot(0), False)
    eye((430, -170, 120), (-20, 5, 72), 42)
LOOK = [(1., 1.), (1., .7), (.85, .8), (1.2, 1.2)]      # (Lift, Tint) of the fur, eight frames each
def furlook(k):
    st = S['state']
    if k == 0: hide(True); a, c = wolf(0, 0, 0, clip('Howl'), False, start=3.2); c.set_play_rate(0.); st['f'] = a.get_component_by_class(unreal.GroomComponent); st['d'] = unreal.MaterialLibrary.create_dynamic_material_instance(world(), unreal.load_asset(W + 'Fur/PNM_WolfFur')); st['f'].set_material(0, st['d']); S['log'].append({'furlook': str(st['f'].get_material(0))})
    if k % 8 == 0 and st['d']: l, t = LOOK[k // 8]; st['d'].set_scalar_parameter_value('Lift', l); st['d'].set_vector_parameter_value('Tint', unreal.LinearColor(t, t, t, 1))
    eye((300, -330, 90), (-45, 0, 55), 30)
def lods(k):
    if k == 0:
        hide(True)
        for i in range(4): a, c = wolf(0, -240 + 160 * i, -35, clip('LookL'), bare=True); c.set_forced_lod(i + 1)
    eye((520, 0, 110), (-20, 0, 45), 60)
MON = {'mesh_asset': 'PNSK_Wolf', 'idle_asset': 'Animations/PNAS_Wolf_IdleGame', 'walk_asset': 'Animations/PNAS_Wolf_Walk', 'run_asset': 'Animations/PNAS_Wolf_Run', 'attack_asset': 'Animations/PNAS_Wolf_Bite', 'hit_asset': 'Animations/PNAS_Wolf_HitGame', 'death_asset': 'Animations/PNAS_Wolf_DeathGame'}
def nav():      # the lab ships without navigation: make it for this run (the game start sets RuntimeGeneration=Dynamic), or no monster can walk
    if S.get('nav'): return
    v = spawn(unreal.NavMeshBoundsVolume, V(1000, 1000, 100)); t = unreal.Transform(); b = v.call_method('AddComponentByClass', args=(unreal.BoxComponent, False, t, True)); b.set_box_extent(V(1500, 1500, 300)); b.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    v.call_method('FinishAddComponent', args=(b, False, t)); unreal.NavigationSystemV1.get_navigation_system(world()).on_navigation_bounds_updated(v); S['nav'] = v
def fightold(k): fight(k, None)
C = (1500, -300)      # middle of the fight from AT: a free corner of the lab floor, away from the ramp and the training targets
def fight(k, wear=MON):
    st = S['state']; p = pc().get_controlled_pawn()
    if k == 0:
        hide(False); p.set_actor_location(V(AT[0] + C[0], AT[1] + C[1], FLOOR + 92), False, True); p.set_actor_rotation(rot(0), False); st['m'] = []
        for i in range(5):
            r = math.radians(-60 + 30 * i); d = 470 + 70 * (i % 2);      # they notice the player from 600 cm
            x, y = d * math.cos(r), d * math.sin(r)
            def dress(a, i=i):
                put(a.get_component_by_class(unreal.BoxComponent), 'can_ever_affect_navigation', False)      # else the wolf cuts a hole into the ground it stands on (navigation made while running; the baked one of GV_Main does not change)
                put(a, 'monster_id', 'M_WOLF'); put(a, 'spawn_id', 'PN_STAGE_WOLF_%d' % i); v = a.get_component_by_class(unreal.PNM01MonsterVisualComponent)
                for q, n in (wear or {}).items(): put(v, q, unreal.load_asset(W + n))
            a = spawn(unreal.PNM01MonsterActor, V(AT[0] + C[0] + x, AT[1] + C[1] + y, FLOOR + 47), math.degrees(r) + 180, dress); st['m'].append(a); S['actors'].append(a); wear and fur(a, a.get_component_by_class(unreal.SkeletalMeshComponent), sim=MOVE)
    if k % 15 == 0:
        row = [[round(q) for q in a.get_actor_location().to_tuple()] + [str(a.get_component_by_class(unreal.SkeletalMeshComponent).get_editor_property('visible')), str(a.get_component_by_class(unreal.SkeletalMeshComponent).get_skeletal_mesh_asset() and a.get_component_by_class(unreal.SkeletalMeshComponent).get_skeletal_mesh_asset().get_name())] for a in st['m'] if unreal.SystemLibrary.is_valid(a)]; S['log'].append({'fight': k, 'wolves': row, 'player': [round(q) for q in p.get_actor_location().to_tuple()]})
    eye((C[0] + 190, C[1] - 560, 185), (C[0] + 130, C[1], 50), 56)
def voxel(cm=.3): run('r.HairStrands.Voxelization.Virtual.VoxelWorldSize %g' % cm)      # engine: 0.3; global, so it also changes the players' hair
LEVELS = [(ACC, 0, .3, None), (GAME, 0, .3, 1.), (GAME, 0, .3, 1.7), (GAME, 0, .3, 2.5), (GAME, 0, .3, 3.5), (GAME, 1, .3, 1.7), (GAME, 1, .3, 2.5), (GAME, 2, .3, 2.5), (GAME, 3, .3, None)]      # (groom, coarsest level allowed, voxel cm, shade): the accepted fur; the game fur (no voxels) with its stored shade weak to strong; 50 % twice, 25 %, cards
def levels(cam, n=1):
    def f(k):
        g, l, vox, sh = LEVELS[k // 10]
        if k % 10 == 0:
            hide(True); [a.destroy_actor() for a in S['actors']]; S['actors'] = []; run('r.HairStrands.MinLOD %d' % l); voxel(vox)
            for i in range(n): _, c = wolf(-90 * (i % 2), 150 * (i - n // 2), -20 * (i - n // 2), clip('Howl'), False, start=3.2, name=g, shade=sh); c.set_play_rate(0.)
        eye(*cam)
    return 10 * len(LEVELS), f
MOVE = dict(lin=.4); SIMS = [None, MOVE]; DASH = 110      # movement of the mane
def mane(k):      # the same dash again and again: stand, run, stop, settle; 50 % strands, the mane still and moving
    st = S['state']; j = k % DASH
    if j == 0: hide(True); [a.destroy_actor() for a in S['actors']]; S['actors'] = []; run('r.HairStrands.MinLOD 1'); st['a'], st['c'] = wolf(0, 0, 0, clip('Idle'), name=GAME, sim=SIMS[k // DASH]); st['x'] = 0.; st['v'] = 0.
    if j == 20: st['c'].play_animation(clip('Run'), True)
    if j == 58: st['c'].play_animation(clip('Idle'), True)
    st['v'] = min(380., st['v'] + 95.) if 20 <= j < 58 else max(0., st['v'] - 95.); st['x'] += st['v'] / 30.; st['a'].set_actor_location(V(AT[0] + st['x'], AT[1], FLOOR), False, False); eye((st['x'] - 35, -260, 75), (st['x'] - 35, 0, 52), 40)
g = lambda sim=None: dict(name=GAME, sim=sim)
PERF = [q for q in [('old', dict(old=True), 0, .3), ('acc', dict(name=ACC), 0, .3), ('auto', g(MOVE), 0, .3), ('autostill', g(), 0, .3), ('g50sim', g(MOVE), 1, .3), ('g25sim', g(MOVE), 2, .3), ('cards', g(), 3, .3), ('Hold', dict(old=True), 0, .3), ('Hauto', g(MOVE), 0, .3)] if q[0] in SPEC.get('perf', q[0])]      # (variant, wolf, coarsest level allowed, voxel cm); auto: the levels as the game picks them; H: one more wolf in the accepted strands stands in for a player whose hair is strands (mage, berserker)
def zoom(k):      # the camera backs away from a walking wolf, 2.5 to 50 m: the change from level to level must not show
    if k == 0: hide(True); wolf(0, 0, 0, clip('Walk'), name=GAME, sim=MOVE)
    d = 250 * (50 / 2.5) ** (k / 199); eye((d * .55, -d * .8, 55 + d * .22), (-45, 0, 50), 70)
ROUNDS, SETTLE, TAKE = SPEC.get('rounds', 3), 36, 60
def perf(k):      # five running wolves around the player, one variant after the other, all of it several times; one csv per block
    b, j = divmod(k, SETTLE + TAKE); name, kw, lod, vox = PERF[b % len(PERF)]; f = '%s_%d' % (name, b // len(PERF))
    if j == 0:
        hide(False); p = pc().get_controlled_pawn(); p.set_actor_location(V(AT[0] + C[0], AT[1] + C[1], FLOOR + 92), False, True); [a.destroy_actor() for a in S['actors']]; S['actors'] = []; run('r.HairStrands.MinLOD %d' % lod); voxel(vox); name[0] == 'H' and wolf(C[0] - 60, C[1] + 130, 0, clip('Idle'), name=ACC)
        for i in range(5): r = math.radians(-72 + 36 * i); wolf(C[0] + 230 * math.cos(r), C[1] + 230 * math.sin(r), math.degrees(r) + 180, unreal.load_asset('/Game/ACE/M01/Art/Wolf/AS_PNWolf_Run') if kw.get('old') else clip('Run'), start=.17 * i, **kw)
    if j == 24 and b < len(PERF): run('Shot -nosuffix filename=%s/perf_%s.png' % (OUT.replace('\\', '/'), name))
    if j == SETTLE - 1: run('CsvProfile STARTFILE=%s.csv' % f); run('CsvProfile START')
    if j == SETTLE + TAKE - 1: run('CsvProfile STOP')
    eye((C[0] + 190, C[1] - 560, 185), (C[0] + 130, C[1], 50), 56)
def boss(k):      # the pack leader beside a wolf of the pack: same model and fur, 1.15 times the size, white muzzle; whole, then the face
    if k == 0:
        hide(True); wolf(0, -75, -25, clip('Idle')); a, c = wolf(-10, 85, -25, clip('Idle'), start=1.); a.set_actor_scale3d(V(1.15, 1.15, 1.15)); c.set_material_by_name('PNWolf_HeadSkin', unreal.load_asset(W + 'Materials/PNMI_Wolf_HeadBoss'))
    eye(*(((430, -160, 100), (-40, 5, 50), 40) if k < 10 else ((150, -5, 95), (-15, 92, 82), 30)))
SHOTS = {'boss': (20, boss), 'levels': levels(((250, -275, 80), (-45, 0, 55), 30)), 'levelsfar': levels(((560, -160, 150), (-60, 0, 45), 60), 5), 'mane': (DASH * len(SIMS), mane), 'zoom': (200, zoom), 'perf': (len(PERF) * ROUNDS * (SETTLE + TAKE), perf), 'furlook': (32, furlook), 'size': (75, size), 'face': single('Idle', 120, True, lambda k, x: ((170, -80, 84), (-12, 0, 73), 24)), 'idle': single('Idle', 180, True, quarter(300, 95)), 'facebare': single('Idle', 30, True, lambda k, x: ((170, -80, 84), (-12, 0, 73), 24), 0., True), 'walk': single('Walk', 75, True, side(330, 70), 100., True), 'run': single('Run', 60, True, side(380, 75), 380.), 'bite': single('Bite', 60, False, quarter(300, 85, 48)),
         'bitef': single('Bite', 60, False, lambda k, x: ((210, -60, 62), (-10, 0, 58), 40)), 'leap': single('Leap', 69, False, lambda k, x: ((130, -620, 95), (130, 0, 55), 46)), 'howl': single('Howl', 210, False, side(330, 85, -30, 75, 45)), 'death': single('DeathL', 64, False, quarter(330, 130, 60, 30)), 'lods': (4, lods), 'fight': (300, fight), 'fightold': (300, fightold)}
def done(status, err=None):
    unreal.unregister_slate_post_tick_callback(S['handle']); json.dump({'status': status, 'error': err, 'log': S['log'], 'seconds': round(time.monotonic() - S['t0'], 1)}, open(OUT + '/Stage.json', 'w'), indent=1); unreal.log('[PNWOLF] stage ' + status + ' ' + str(err or '')); run('quit')
def tick(dt):
    try:
        now = time.monotonic()
        if S['ready'] is None:
            if world() is None or pc() is None or pc().get_controlled_pawn() is None: return
            S['ready'] = now; S['log'].append({'ready': round(now - S['t0'], 1)})
            for c in ['DisableAllScreenMessages', 'pa.CheatPanel 0', 'r.DynamicRes.OperationMode 0', 't.IdleWhenNotForeground 0', 'r.MotionBlurQuality 0'] + SPEC.get('exec', []): run(c)
            if SPEC.get('sky', True):
                spawn(unreal.SkyAtmosphere, V(0, 0, 0)); spawn(unreal.SkyLight, V(0, 0, 500), 0., lambda a: [a.get_component_by_class(unreal.SkyLightComponent).set_editor_property(q, v) for q, v in (('mobility', unreal.ComponentMobility.MOVABLE), ('real_time_capture', True))])
            h = pc().get_hud(); h and h.set_editor_property('show_hud', False)
            nav(); S['keep'] = [wolf(-60, 60 * i - 90, 0, clip('Walk'), True, name=g, sim=MOVE if g == GAME else None) for i, g in enumerate((ACC, GAME, GAME, GAME, GAME))]; [c.set_forced_lod(i) for i, (_, c) in enumerate(S['keep'])]; S['hold'] = [unreal.load_asset(W + 'Fur/' + q + e) for q in (ACC, GAME) for e in ('', '_Binding')]; run('r.HairStrands.MinLOD 3'); eye((300, -150, 90), (0, 30, 45)); return      # load, compile and stream before the first picture. The fur's hold on the skin is stored per mesh level and read when a level is first used, and until then the engine draws no fur at all: one wolf per mesh level fetches all four (SPEC warm: false to see the fault)
        if now - S['ready'] > SPEC.get('boot', 45) * .5 and SPEC.get('warm', True) and not S.get('warm'): S['warm'] = True; run('r.HairStrands.MinLOD 0')      # first the cards, then the strands
        if now - S['ready'] < SPEC.get('boot', 45): return
        if S['shot'] < 0 or S['k'] >= SHOTS[SPEC['shots'][S['shot']]][0]:
            for a in S['actors'] + [x[0] for x in S.pop('keep', [])]:
                if unreal.SystemLibrary.is_valid(a): a.destroy_actor()
            S['actors'], S['state'], S['k'] = [], {}, 0; S['shot'] += 1; run('r.HairStrands.MinLOD 0'); voxel()
            if S['shot'] >= len(SPEC['shots']): done('finished'); return
        name = SPEC['shots'][S['shot']]; n, f = SHOTS[name]
        try:
            if S['k'] == 0: S['log'].append({'shot': name, 'at': round(now - S['t0'], 1)})
            f(S['k']); S['k'] += 1
        except Exception: S['log'].append({'shot': name, 'frame': S['k'], 'error': traceback.format_exc()}); unreal.log_error('[PNWOLF] ' + name + ' ' + traceback.format_exc()); S['k'] = 10 ** 6; return      # the other shots still get their turn
        if name != 'perf' and (S['k'] - 1) % (5 if name.startswith('levels') or name == 'boss' else 1 if name in ('fight', 'zoom') else SPEC.get('every', 1)) == 0: run('Shot -nosuffix filename=%s/%s_%03d.png' % (OUT.replace('\\', '/'), name, S['k'] - 1))      # HighResShot renders several frames for each picture: 1 s each
    except Exception: done('failed', traceback.format_exc())
S['handle'] = unreal.register_slate_post_tick_callback(tick); unreal.log('[PNWOLF] stage started ' + ','.join(SPEC['shots']))
