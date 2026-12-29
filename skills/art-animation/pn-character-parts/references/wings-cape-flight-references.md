<!-- 2026-11-21 웹 조사 원문(관찰만, 다운로드·프레임 추출 없음). 사용처: wings-flight-pipeline.md, cape-pattern-pipeline.md, Docs/VisualTarget/PNSwordswomanFlightV001.md. [S] 표시 속성명은 5.8에서 런타임 덤프(Docs/Tools/PNFlight/PNCapeInteractorDump.py)로 확인한 것만 신뢰한다. -->
# Flight reference notes: golden feathered wings and Chaos Cloth cape (2026-11-21)

Scope: web research only (WebSearch/WebFetch). Nothing downloaded, no frames extracted.
Verification levels used below:
- [V] read on the page itself (WebFetch) or confirmed by YouTube oEmbed (title + channel).
- [S] only seen in search-engine snippets of the official page. dev.epicgames.com node and API pages render through JavaScript, so WebFetch returned only "Table of Contents". Property names and defaults marked [S] came from indexed snippets. Check them in the 5.8 editor before relying on them.
- [I] my own inference or calculation, not stated by any source.
- [U] could not verify.

---------------------------------------------------------------------------------------------------

## A. Feathered wings

### A1. Anatomy that drives silhouette and layering

#### Feather tracts and counts
| Tract | Typical count | Notes / source |
|---|---|---|
| Primaries (on the hand / manus) | Most birds have 10 [V Feather Atlas]. Non-passerines have 9-11. Grebes, storks and flamingos have 12 [V Wikipedia]. Golden eagle has 10 full-length primaries [S BOW]. Mute swan has 11, with p11 minute and p9/p8 longest [S NZ Birds Online]. | Longest and narrowest remiges, and each can rotate individually. They make most of the thrust on the downstroke [V Wikipedia "Flight feather"]. |
| Secondaries (on the ulna / forearm) | 6 (hummingbird) up to about 40 (albatross). Longer wings have more [V Wikipedia]. Golden eagle has 14-15 [S BOW, S Trail 2014: "approximately 14"]. Swan count not found [U]. | Shorter and broader than primaries, with blunt tips. In flight they stay closed together and form the airfoil [V Wikipedia]. Eagles and hawks are "diastataxic": the 5th secondary is missing, which leaves a small gap in the covert pattern [V Wikipedia]. |
| Tertials (on the humerus) | Usually 3-4 [V Feather Atlas glossary]. Golden eagle has 3 [S BOW]. | Not true remiges. They cover the folded primaries and secondaries at rest [V Wikipedia]. |
| Alula ("bastard wing", on the thumb) | About 3 feathers [S Patuxent glossary] | Lies flush along the leading edge at the wrist. It is raised at low speed and on landing as an anti-stall slat [V Wikipedia]. On a landing eagle it "peels" passively from the tip, then is actively protracted [S Carruthers 2007]. |
| Upper-wing coverts | Greater, median and lesser rows over both the secondaries and the primaries. Covert rows "vary from one to six, or even more" by species [S]. | They overlap "like roof tiles". The greater coverts lie under the median coverts, which lie under the lesser coverts [S Wikipedia Covert feather]. |
| Marginal coverts | Many small feathers | Cover the leading edge of the arm-wing (the patagium) [S]. |
| Under-wing coverts | Same row structure on the ventral side | Dorsal and ventral covert extents correlate strongly (r² = 0.89) [V Wang & Clarke 2015]. In eagles they pop up automatically at high angle of attack during perching [S Carruthers 2007]. |
| Scapulars | Body feathers over the shoulder | Hide the wing root and lesser coverts on a closed wing [S]. |

Sources:
- USFWS Feather Atlas, position ID: https://www.fws.gov/lab/featheratlas/id-position.html [V]
- USFWS Feather Atlas, glossary: https://www.fws.gov/lab/featheratlas/glossary.html
- Wikipedia, Flight feather: https://en.wikipedia.org/wiki/Flight_feather [V]
- Wikipedia, Covert feather: https://en.wikipedia.org/wiki/Covert_feather
- Birds of the World, Golden Eagle (paywalled; counts from snippet only): https://birdsoftheworld.org/bow/species/goleag/cur/appearance [S]
- Trail 2014, Identification of bald and golden eagle feathers: https://www.originalwisdom.com/wp-content/uploads/bsk-pdf-manager/2019/03/Trail_2014_Identification-of-bald-and-golden-eagle-feathers.pdf [S]
- NZ Birds Online, mute swan: https://www.nzbirdsonline.org.nz/assets/95597/1691919632-013_mute-20swan.pdf [S]
- Wang & Clarke 2015, "The evolution of avian wing shape and previously unrecognized trends in covert feathering", Proc R Soc B 282:20151935: https://pmc.ncbi.nlm.nih.gov/articles/PMC4614784 [V]
  - Covert landmarks account for most wing-shape variation: 67% ventral, 61% dorsal. Greater primary coverts alone account for about 40% / 31%.
  - Waterbirds (including Anseriformes) have longer primary coverts and shorter secondaries. Some taxa have coverts that run "nearly the length of the flight feathers".

#### Silhouette rules: raptor versus swan
- Raptor or eagle (broad, slotted "soaring" wing). The outer primaries carry a notch on the inner (trailing) vane and an emargination on the outer vane. This gives "elongate, finger-like tips" [V Feather Atlas]. In the golden eagle p6/p7 are longest, and the outer webs of p4-p8 are emarginated [S BOW]. The result is about 6-7 separated "fingers" at the tip when the wing is spread [S eBird/BOW; exact count per species U]. Slots matter most during take-off, landing and manoeuvring [S Umimpact emarginate paper]. Spreading the tip feathers reduces tip vortices and drag [V Wikipedia].
  - Emarginate primaries: https://umimpact.umt.edu/en/publications/phylogenetics-and-ecomorphology-of-emarginate-primary-feathers/
- Swan (high aspect ratio, pointed tip, no slots). P9/P8 are longest, P11 is tiny, and the tip is closed and pointed [S]. Use it if you want a "swan-like" read. It is less dramatic in silhouette than eagle fingers.
- Juvenile versus adult raptors: juveniles have shorter, broader wings with even-length feathers. Adults have a more ragged, varied trailing edge [V Wikipedia].
- Owls: serrated leading edges on the remiges give silent flight, and the wing is very broad and soft [V Wikipedia]. Useful if a "soft" variant is ever wanted.

#### Feather shape and vane structure (for texture authoring)
- Flight feathers are asymmetric. The leading (outer) vane is narrow and the trailing (inner) vane is wide, so the rachis sits toward the leading edge [V Feather Atlas; S PMC4345455]. Asymmetry is strongest in the outer primaries. Secondaries are only slightly asymmetric, with curved shafts and rounded or square tips. Primaries have pointed tips [V Feather Atlas].
- Barb length (not barb angle) determines vane asymmetry. Barb angle varies with vane function [S Feo/Field/Prum, PMC4345455: https://pmc.ncbi.nlm.nih.gov/articles/PMC4345455].
- Tail feathers: the outermost is highly asymmetric and the central pair is symmetric. The commonest count is 12 [V Feather Atlas].

#### Overlap / shingling rules
- [S] Upper-wing coverts shingle like roof tiles from the leading edge toward the trailing edge. Lesser overlies median, median overlies greater, and greater overlies the bases of the remiges. Free edges always point downstream (toward the trailing edge or tip).
- [I, consistent with how a wing folds] Among the remiges, the more proximal feather lies on top. Its outer (leading) vane overlies the inner (trailing) vane of the next distal feather. This is why the folded stack shows tertials on top, then secondaries, then primaries. It is also why feathers press shut on the downstroke and can open on the upstroke (see A2). Confirm on specimen photos before locking the card draw order.
- Proportions [I, scaled from eagle data, not measured]:
  - Golden eagle wing chord (wrist to tip of longest primary) is 52-72 cm [S iNaturalist/Wikipedia].
  - Longest primaries are about 75% of that chord.
  - Secondaries are about half the chord.
  - Greater coverts cover roughly the basal third to half of the secondaries. Median and lesser coverts are progressively shorter rows.
  - For a 3.6 m span (about 1.6-1.7 m per wing from the body), scaling an eagle gives a hand-wing of about 1.0-1.1 m. Longest primaries come out around 0.75-0.85 m and secondaries around 0.45-0.55 m.
- Card budget [I]: about 128 cards per side is roughly the size of a real eagle's visible dorsal set. One possible split:
  - 10 primaries
  - 14-16 secondaries
  - 3-4 tertials
  - 3 alula
  - 10 greater primary coverts
  - about 14 greater secondary coverts
  - 2-3 median/lesser rows of about 15-20 each
  - a strip of marginal coverts
  - about 20-30 cards for under-wing coverts and scapular blend

  Missing under-wing coverts and scapulars are the commonest reasons a wing reads as "flat cards" from below or at the root.

### A2. Flight motion (slow motion and kinematics)

#### Facts with sources
- Downstroke and upstroke. The downstroke makes lift and thrust, and the wing is folded or flexed inward on the upstroke [V Wikipedia Bird flight].
  - "The rotation occurs in the up motion of the wing": the primaries rotate and open so air passes through, then re-form a closed surface on the downstroke [V Wikipedia Bird flight].
  - An older study notes the webs of the primaries can separate to let air through [S].
  - Emarginated primaries "bend and twist relatively independently from the proximal wing" [S].
- Two upstroke styles in slow flight [S Crandell & Tobalske 2015, JEB 218:2518]:
  - Flexed-wing upstroke: the whole wing is pulled toward the body. Typical of rounded, low-aspect-ratio wings.
  - Tip-reversal upstroke: the hand wing is flipped and swept back, as in pigeons and doves. Typical of pointed, high-aspect-ratio wings.
  - Paper: https://cob.silverchair.com/jeb/article/218/16/2518/14222/Kinematics-and-aerodynamics-of-avian-upstrokes
  - Supplementary video (observation only): https://movie.biologists.com/video/10.1242/jeb.116228/video-3
- Take-off and landing amplitude (pigeon) [S Berg & Biewener 2010]:
  - Downstroke amplitude, frequency and downstroke velocity are greatest at take-off.
  - During take-off the stroke plane tilts steeply downward (about -60° to -47°), pushing air rearward.
  - On landing, body, tail and wing-plane angles all move toward near-vertical, and the stroke plane tilts up, pushing air forward to brake.
  - Paper: https://biewenerlab.oeb.harvard.edu/publications/wing-and-body-kinematics-takeoff-and-landing-flight-pigeon-columba-livia
- Large birds need a running start or a drop (swans run on water), and take off into the wind [V Wikipedia Bird flight].
- Raptor perching sequence: glide, then a rapid pitch-up, then a deep stall that acts like a "cross-parachute" [S Carruthers et al. 2007; S Nature 2022].
  - The body ends nearly vertical, with wings outstretched as the feet reach the perch.
  - Under-wing coverts deploy as passive flaps timed with wing sweep. The alula peels, then protracts.
  - Carruthers, Thomas & Taylor 2007, "Automatic aeroelastic devices in the wings of a steppe eagle", JEB 210:4136: https://cob.silverchair.com/jeb/article/210/23/4136/17202/Automatic-aeroelastic-devices-in-the-wings-of-a
  - Harris's hawk perching, Nature 2022: https://www.nature.com/articles/s41586-022-04861-4
- Wingbeat frequency:
  - Golden eagle is about 2.5 Hz. Bald and golden eagles together range 2.2-2.8 Hz. Golden eagles flap only about 2% of flight time and bald eagles about 38% [S Gupta & Bewley, arXiv 2412.00231: https://arxiv.org/abs/2412.00231].
  - Pennycuick 1990 predictor: f = 1.08 · m^(1/3) · g^(1/2) · b^(-1) · S^(-1/4) · ρ^(-1/3) [S].
    - JEB 150:171: https://cob.silverchair.com/jeb/article/150/1/171/5695/Predicting-Wingbeat-Frequency-and-Wavelength-of
    - Improved 1996 version, JEB 199:1613: https://research-information.bris.ac.uk/en/publications/wingbeat-frequency-of-birds-in-steady-cruising-flight-new-data-an/
  - [I] Plugging in a golden eagle (4.5 kg, 2.1 m, 0.65 m²) gives about 2.8 Hz, which matches the measurements.
  - [I] Plugging in this character (about 60 kg, b = 3.6 m, S of about 2.2 m² at aspect ratio 6) gives about 2.8 Hz.
    - "Physically correct" for the character's span and mass is therefore about 2.5-3 Hz in cruise.
    - Our flight is fantasy, with a wing loading about 4x an eagle's. For a heavy, majestic read, many artists go slower (about 1-2 Hz) with long glides.
    - Treat 2.5-3 Hz as the upper bound, used for take-off bursts.
- Flap-gliding: bursts of flaps alternate with intervals of folded or held wings [V Wikipedia]. Eagles mostly soar, holding the wings still with spread fingers.

#### Motion checklist for the swordswoman's wing animation [I, derived from the above]
1. Take-off unfold. The wing unfolds wrist-first.
   - Order: humerus raise, then elbow extension, then wrist extension, then the primaries fan last.
   - The first 2-3 strokes have the largest amplitude: wrist up near vertical, hand above the head, and the downstroke ends well below the body line.
   - The stroke plane is tilted forward and down, and the alula and tail are spread.
   - Reference: Bald Eagle Take-off (SassePhoto) and Pigeon Stretching & Taking Off (SloMo Ref).
2. Downstroke.
   - The arm and hand are fully extended with the leading edge slightly pronated (tilted down).
   - The feathers form a closed surface, and the primaries bend upward at the tips under load. Flex tip bones up 5-15° [I].
3. Upstroke.
   - The elbow and wrist flex. The hand sweeps back and up behind the wrist, and the wing span shrinks noticeably.
   - The primaries supinate (rotate about the rachis) and separate into slots. The tips trail and lag.
   - The upstroke usually takes a bit longer than the downstroke (downstroke ratio about 0.5-0.6 is common in birds) [U for exact numbers].
4. Glide or soar.
   - The wing is held slightly forward and slightly raised (dihedral). The fingers are spread and curled up at the tips.
   - The secondaries form a straight or slightly S-shaped trailing edge.
   - There is a small continuous flutter on the covert and tertial tips.
5. Landing.
   - Pitch the body up and sweep the wings forward and high to a large angle of attack.
   - The alula pops, the upper and under coverts lift, and the tail fans and drops.
   - 1-3 braking flaps push air forward, then the wings fold or hold as the feet touch.
6. Fold.
   - The hand folds back alongside the forearm and the primaries slide under the secondaries.
   - Tertials and scapulars cover the stack, and the last motion is a small settle or "shake".

#### Slow-motion reference clips (all confirmed via YouTube oEmbed [V] unless marked)
I could not watch the clips, so I give no timestamps [U]. The SassePhoto clips are each about one second of real time at 1000 fps, so the whole clip is the event.

| Clip | Channel | Use |
|---|---|---|
| Eagle Flight Dynamics (1050fps). Slomo - amazing details. https://www.youtube.com/watch?v=rkJyqum0avo | SassePhoto | Downstroke "tight feathers, straight wings", upstroke relaxing (from the description) |
| Amazing Eagle Wings - Super Slow motion - 1000fps. https://www.youtube.com/watch?v=3gOAz_s0OGo | SassePhoto | Primary feather bending and steering |
| Bald Eagle Take-off in Slow Motion - Super Detailed. https://www.youtube.com/watch?v=VcwEVn8SJCk | SassePhoto | Take-off unfold and first strokes ("compresses like a spring") |
| Bald Eagle Landing sequence - full details in #slomo 1000fps (real time 1 sec). https://www.youtube.com/watch?v=h8GgH1plf2E | SassePhoto | Landing flare, wing flexibility, primary steering |
| The Eagle has Landed - Super Slow Motion - 1000fps. https://www.youtube.com/watch?v=j4ZTYjGIsDo | SassePhoto | Landing |
| Gliding Eagle Super #slowmotion 1000fps. https://www.youtube.com/watch?v=mGxJwQhlExg | SassePhoto | Glide in high wind: feather flex and secondary motion |
| Eagle Hovering in Wind - Slow Motion. https://www.youtube.com/watch?v=PU6NwmutUbo | SassePhoto | Hover / wind-hang (a good stand-in for "hover" pose) |
| Eagle Flight (Slow Motion Animation Reference). https://www.youtube.com/watch?v=DnrQYZPHqkE | SloMo Ref | Clean animator reference |
| Pigeon Stretching & Taking Off (Slow Motion Animation Reference). https://www.youtube.com/watch?v=IBbXx2vCwuE | SloMo Ref | Unfold, take-off, tip-reversal upstroke |
| Golden Eagle in Slow Motion. https://www.youtube.com/watch?v=aM0JMoGABgk | The Travel Edit (BBC, ex-Earth Unplugged) | Large-raptor cruise flaps |
| Golden Eagle Flying In Slow Motion! https://www.youtube.com/watch?v=0Be8rKwmink | The Travel Edit | Same |
| Birds in Slow Motion. https://www.youtube.com/watch?v=8lkU6gDr-60 | The Travel Edit | Compilation |
| Slow Motion Pigeon Clap. https://www.youtube.com/watch?v=UFiYSHFh4qM | The Travel Edit | Take-off wing clap |
| Swans Slow Motion taking off from water shot on Phantom HD Gold. https://www.youtube.com/watch?v=b6Buj_cgQvw | Birdsinslowmotion | Swan running take-off, big slow strokes |
| Experiment! How Does An Owl Fly So Silently? (Super Powered Owls, BBC). https://www.youtube.com/watch?v=d_FEaFgJyfA | BBC Earth | Soft, broad-wing strokes |
| The silent flight of an owl (Natural World: Super Powered Owls Preview, BBC). https://www.youtube.com/watch?v=-WigEGNnuTE | BBC | Same |
| Eagle Owl landing in slow motion close-up. https://www.youtube.com/watch?v=rUkytRPIJNs | DawnProductionsLLC | Landing flare, coverts lifting |

Search-only clips (not oEmbed-checked) [U]:
- Trumpeter Swan Taking Off - Slow Motion: https://www.youtube.com/watch?v=F6AhQkLD2OM
- White Mute Swans Landing & Take off (Slow Mo): https://www.youtube.com/watch?v=QYt6y0ZNK00 (oEmbed returned 401)
- Beautiful eagle takes off in 0.2 seconds: https://www.youtube.com/watch?v=pW2vjNqIfMI

Longer documentary: BBC Natural World "Super Powered Eagles" (2020) had a 360 camera on the eagle to study wing movement [S]. It is not on YouTube as a single clip.

### A3. Production techniques for real-time feather wings

#### Geometry and cards
- Owl Harpy (UE 5.5 character, 80.lv) [V]: https://80.lv/articles/how-to-create-hair-and-feathers-for-an-owl-harpy-character/
  - Each feather type was modelled from its own reference, because "using procedural modifiers alone isn't sufficient".
  - Each card was given a bend along the shaft for volume.
  - Stiff/shiny (outer wing) and soft/fluffy (inner wing and body) feathers sit on one UV sheet.
  - Card width in UV was set by the final strand size.
  - The shader has two specular/roughness sets selected by mask.
  - TwoSidedSign gives the back face a different colour.
- Fan Valkyrie (80.lv) [S]: https://80.lv/articles/001agt-004adk-making-a-valkyrie-armor-feathers-materials
  - The artist studied eagles first and used three feather types.
  - The wing base was laid out with Maya MASH along a curve, then feathers were duplicated, overlaid and posed in ZBrush.
- Official God of War Valkyrie design intent (cookandbecker) [S]: https://www.cookandbecker.com/en/article/155/god-of-war-creating-the-valkyries.html
- Geometry-Nodes feather layering and attachment of cover feathers (Blender), the closest match to the user's pipeline [S]: https://www.youtube.com/watch?v=jPHEXWGDLrw (Duncan Rudd, from the 80.lv wing tutorial digest https://80.lv/articles/80-level-digest-great-youtube-tutorials-on-creating-animating-wings)
- The Last Guardian (Trico) [S]:
  - Feather density was the hardest part to tune: https://www.gendesign.co.jp/qa_01/interview05en.html
  - Special care went into light shining through the wings, most visible from below: https://gamingbolt.com/the-last-guardian-developers-putting-extra-care-into-how-light-shines-through-tricos-wings

#### Shading (UE 5.8)
- Two Sided Foliage shading model [S UE docs: https://dev.epicgames.com/documentation/unreal-engine/shading-models-in-unreal-engine]
  - Transmits light through thin surfaces, which suits thin feather vanes better than Subsurface.
  - Use the Masked blend mode, not Translucent (Epic-staff forum advice).
  - Needs a Subsurface Color, or it goes grey.
- Gold look. UE's measured PBR base colour for gold is (1.000, 0.766, 0.336) with Metallic = 1 [S]: https://dev.epicgames.com/documentation/unreal-engine/physically-based-materials-in-unreal-engine
  - [I] Metal does not transmit light. For "golden but feathery", keep the vane metallic-gold and add thin non-metal edges or barb gaps that use foliage transmission.
  - [I] An alternative is a Substrate vertical/horizontal mix: a metallic slab plus a thin dielectric slab.
- Anisotropic sheen along the barbs. Substrate Slab has Anisotropy and Tangent inputs [S]: https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionSubstrateSlab-
  - Legacy anisotropy explanation (4.25 tech blog): https://www.unrealengine.com/tech-blog/improved-shading-models-in-unreal-engine-4-25-and-beyond
  - [I] Feed the tangent from a barb-direction flow map, so highlights run perpendicular to the barbs and slide as the wing rotates. This reads as "feather" more than plain gold.
  - Caution: a forum report says Substrate anisotropy is lost when translucency is enabled in 5.7/5.8 [S]: https://forums.unrealengine.com/t/substrate-anisotropy-lost-when-enabling-translucency/2768700. Keep the feathers Masked or opaque.
- Alpha. Falcon Age uses alpha-to-coverage cutout, with damage states stored as different alpha levels (50%/25% cutoff) [V]: https://gamedeveloper.com/design/game-design-deep-dive-creating-i-falcon-age-s-i-feathered-companion
- Texture content per card [I from anatomy]:
  - rachis line offset toward the leading edge
  - asymmetric vanes
  - barb streaks in the normal map and roughness
  - a few splits or gaps in the vane (alpha)
  - darker or more saturated tips
  - a slight cupping normal
  - an AO gradient where the next feather overlaps
  - Feather Atlas scans are good shape references for observation only.

#### Secondary motion
- Falcon Age [V]: https://gamedeveloper.com/design/game-design-deep-dive-creating-i-falcon-age-s-i-feathered-companion
  - Flutter is a vertex-shader WPO made from overlapping sine waves.
  - A per-feather random phase sits in vertex colour, and a vertex-colour amplitude mask runs from 0 at the base to 1 at the tip, so longer feathers move more.
  - The direction comes from each feather's own normal and tangent, which works on a skinned mesh.
  - [I] This is the cheapest add-on for the 256 cards. Drive amplitude by airspeed and stroke phase through a material parameter.
- Pivot Painter 2 [S]: https://dev.epicgames.com/documentation/unreal-engine/pivot-painter-tool-2.0-in-unreal-engine
  - Engine-native, per-element pivot, axis and random value baked to textures, used with RotateAboutAxis.
  - [I] It gives a proper per-feather hinge rotation instead of a vertex wobble. It needs a bake outside Blender, or a third-party Blender/UE baker.
- Bone springs. The wing skeleton already has primary and secondary feather bones.
  - AnimDynamics: a lightweight per-bone spring/pendulum with angular limits. Chains are much more expensive [S]: https://dev.epicgames.com/documentation/unreal-engine/animation-blueprint-animdynamics-in-unreal-engine
  - [I] Use single-body AnimDynamics or a Control Rig spring on the 10 primaries plus a few secondaries for stroke-reversal lag and tip overshoot. Leave the coverts to WPO.
- Film reference: DreamWorks' feather system tracks feather root points and runs a custom spring sim on them rather than full feather simulation [S]: https://research.dreamworks.com/wp-content/uploads/2019/10/talk_hummingbird_abstract.pdf
- Rigging [S]:
  - Pluralsight wing-rig courses outline primary bones, extra fold joints, two fanning levels and an automated fold.
  - A SideFX user reports the "lead flight feather flips when folding", so flight feathers need their own spread controls.
  - Mansur-Rig wing module has feather springs and a global wave: https://80.lv/articles/mansur-rig-gets-a-new-tool-for-rigging-feathered-wings
  - TAMU thesis, "Group Based Rigging of Realistically Feathered Wings": https://tdl-ir.tdl.org/handle/1969.1/ETD-TAMU-2011-12-10635
- Not found [U]:
  - A GDC talk dedicated to game feathers. A "Fur and Feathers: A Procedural Approach" GDC 2026 listing on gamedev.net could not be opened (403).
  - Any official studio breakdown of game wings with per-feather dynamics.

---------------------------------------------------------------------------------------------------

## B. Cape in flight (Chaos Cloth / Panel Cloth, UE 5.4-5.8)

The node reference root is https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/<NodeName>. These pages are JS-rendered, so all property names below are [S] unless noted.

### B1. Parameters that govern the reaction to fast character motion

**SimulationVelocityScaleConfig** (FChaosClothAssetSimulationVelocityScaleConfigNode)
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationVelocityScaleConfig
- API: https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChaosClothAssetDataflowNodes/FChaosClothAsset-_33
- `VelocityScaleSpace` (EChaosSoftsSimulationSpace, default ReferenceBoneSpace). All vector properties are evaluated in this space.
- `LinearVelocityScale` (vector, default 0.75 per axis): the amount of reference-bone linear velocity passed into local cloth space. A value above 1 amplifies.
- `bEnableLinearVelocityClamping` (default false) and `MaxLinearVelocity` (vector).
- `MaxLinearAcceleration` (vector, with its own enable flag [U exact flag name]).
- `AngularVelocityScale` (UI 0-1, clamp 0-100; Python default 0.75).
- `bEnableAngularVelocityClamping` and `MaxAngularVelocity` (and an angular acceleration clamp [U exact name]).
- `MaxVelocityScale` (default 1.0): clamps the linear and angular scale, including Blueprint contributions.
- `FictitiousAngularScale` (UI 0-1, clamp 0-2; Python default 1.0): the portion of angular velocity used for fictitious forces (centrifugal etc.).
- Fictitious forces model enum: None / Legacy / AppliedScale / FullScale. Legacy is marked legacy and the docs say "use FullScale instead". In FullScale, FictitiousAngularScale acts even when angular velocity is simulated fully in world space, and is not affected by AngularVelocityScale.
- Reference bone: by default the bone closest to the root that has weights. It can be set with the `ReferenceBone` node: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/ReferenceBone
- UEFN worked example values [S]: LinearVelocityScale (0.3, 0.7, 0.7), AngularVelocityScale 0.5, MaxVelocityScale 1.0, FictitiousAngularScale 1.1. https://dev.epicgames.com/documentation/en-us/fortnite/configure-the-clothing-asset-parameters-in-unreal-editor-for-fortnite
- Bug UE-213595: FictitiousAngularScale still acted after teleport and at velocity scale 1. Reported fixed in 5.5 [S]. https://issues.unrealengine.com/issue/UE-213595

**SimulationAerodynamicsConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationAerodynamicsConfig
- `Drag` and `Lift` (weighted per particle, Low/High plus weight map). They are the "inner" values when Outer values are enabled.
- `OuterDrag` and `OuterLift`: used when air hits the back side. Example weight-map default Low 0.035, High 1.0.
- `FluidDensity` (kg/m³; air is 1.225).
- `WindVelocity` (m/s, fixed per asset).
- `bUsePointBasedWindModel`: legacy, avoid.
- `bUseWithWaterBodies`.
- Turbulent forces scale with v², laminar forces linearly.
- Runtime: the ChaosClothingInteractor SetWind is preferred over the deprecated SetAerodynamics.
- [U] I could not confirm how much of the character's own flight speed the drag/lift model sees when LinearVelocityScale < 1. Test it: fly at constant speed with no wind and compare the trailing angle at scale 0.75 versus 0.3.

**SimulationDampingConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationDampingConfig
- `DampingCoefficientWeighted` (default 0.01): global "point" damping. It adds stability but slows everything down, so keep it small.
- `LocalDampingCoefficient` (default 0): damps only deviations from the global motion. Too much causes "synchronisation" artifacts.
- `LocalDampingSpace` (default Center of Mass).

**SimulationLongRangeAttachmentConfig** (_v2)
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationLongRangeAttachmentConfig
- `TetherStiffness`: connects each particle to its closest fixed point. Overuse gives a "pull-string puppet" look.
- `TetherScale`: default 1.0, UI 1.0-1.1.
- `bUseGeodesicTethers`: default true; more accurate, fewer artifacts.

**SimulationMaxDistanceConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationMaxDistanceConfig
- `MaxDistance` (weighted, weight map "MaxDistance", Low 0, High 100 cm). 0 means kinematic.
- An `InKinematic` selection forces vertices to be kinematic.
- The UEFN example uses High = 70.

**SimulationBackstopConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationBackstopConfig
- `BackstopDistance` and `BackstopRadius` (weighted, 0-100).
- `BackstopMeshName` (optional; otherwise the animated mesh).
- Spheres are placed along the mesh normal, which stops cloth passing to the body side.

**SimulationAnimDriveConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationAnimDriveConfig
- `AnimDriveStiffness` and `AnimDriveDamping` (weighted, Low 0, High 1). They pull the sim toward the animated skinned or goal mesh.
- Blueprint: SetAnimDrive.

**SimulationCollisionConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationCollisionConfig
- `CollisionThickness` (weighted).
- `FrictionCoefficient`.
- `bUseCCD`: continuous collision for fast particles or colliders.
- `ProximityStiffness`: force-based solver only.
- Inner collision thickness: experimental, and disabled when CCD is on.

**SimulationSelfCollisionConfig** (_v2)
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationSelfCollisionConfig
- `SelfCollisionThickness` (per side, so total thickness is 2x; weighted, default 0.5).
- `SelfCollisionStiffness` (default 0.5).
- `bUseSelfIntersections` (default true): resolves existing intersections. Expensive.
- `bUseGlobalIntersectionAnalysis`.

**SimulationSolverConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationSolverConfig
- `NumIterations` (default 1, tuned for 60 fps) and `MaxNumIterations` (default 6, used below 60 fps).
- `NumSubsteps`.
- Dynamic substepping (target ms, clamped to 1..NumSubsteps).
- `NumSelfCollisionSubsteps`.
- The UEFN jacket example uses 2 / 2 / 13 substeps, with self-collision substeps 2 [V]: https://dev.epicgames.com/documentation/en-us/fortnite/configure-the-simulation-settings-in-unreal-editor-for-fortnite

**SimulationMassConfig**
- Docs: https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/SimulationMassConfig
- `MassMode` (UniformMass, TotalMass, or Density). Density is preferred; UniformMass is to be avoided with irregular meshes.
- `DensityWeighted` (kg/m², default 0.35).
- `TotalMass` (default 0.5).
- `MinPerParticleMass` (default 0.0001; the UEFN example uses 0.001).

**SimulationBendingConfig**
- `BendingStiffness` (XPBD isotropic, UI 0-10000).
- `BucklingRatio` (0-1): past this fold ratio the solver switches to `BucklingStiffness`.
- Bending damping.
- Warp/weft/bias variants exist.
- SimulationXPBDBendingElementConfig is deprecated in 5.4.

**SimulationStretchConfig**
- Warp, weft and bias stiffness.
- `SolverType` (default PBD).
- Rest length from 3D drape or 2D pattern.

**Render-side nodes**
- `ProxyDeformer` (v1-v3): https://dev.epicgames.com/documentation/unreal-engine/node-reference/Dataflow/ProxyDeformer
  - `bUseMultipleInfluences` uses several sim triangles per render vertex, which smooths the deformation.
  - `InfluenceRadius` (also called SkinningKernelRadius).
  - Selection filters pair render regions with sim regions.
  - Without the node, default proxy data are generated automatically.
- `SkinningBlend`: initialises the RenderDeformerSkinningBlend weight map from the proxy data.
- `CopySimulationToRenderMesh`.
- A reverse-normals node exists [S].

**Runtime overrides**
- `UChaosClothAssetInteractor::SetFloatPropertyValue(FName, LODIndex, Value)`. LOD -1 means all LODs. SetFloatValue is deprecated.
  - https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChaosClothAssetEngine/UChaosClothAssetInteractor
- Legacy interactor SetVelocityScale(Linear, Angular, FictitiousAngular): https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/ClothingSimulation/SetVelocityScale
- [I] Use these to switch the cape to a "flight profile" when the movement mode changes, instead of compromising one set of values for both ground and air.

**CVars**
- `p.ChaosCloth.Solver.MaxVelocity`: caps particle velocity relative to the animated positions. Default 0 (off).
  - https://indxzero.github.io/ue544cvarwiki/articles/p.chaoscloth.solver.maxvelocity (unofficial wiki, labelled 5.4)
- `p.ChaosCloth.Solver.UseVelocityScale` (default true): compensates for clamping on hitches.
- Teleport [S unofficial]: `p.Cloth.TeleportDistanceThreshold` (300), `p.Cloth.TeleportRotationThreshold` (0 = off), `p.Cloth.ResetAfterTeleport`, `p.Cloth.TeleportOverride`.
  - https://indxzero.github.io/ue544cvarwiki/articles/p.cloth.teleportdistancethreshold
  - [I] A dash or boost that moves the root by more than 300 cm in one frame may teleport or reset the cape. Check it on fast flight bursts.

**Collision with other components**
- AddCollisionSource / RemoveCollisionSource / ResetCollisionSources apply to the whole cloth asset, not per layer (5.8 thread).
- One 5.6.1 report says convex colliders from an external source don't follow bones.
- [I] So put capsules for wing_root and wing_upper into the cape's own physics asset (PNPHYS) rather than relying on the wing mesh as a source.
- https://forums.unrealengine.com/t/tutorial-chaos-cloth-updates-5-8/2729420
- https://forums.unrealengine.com/t/chaos-cloth-issues-with-convex-collision-transformation-and-ccd-logic-ue-5-6-1/2705862
- 5.8 notes [V forum]: the Dataflow Cloth Editor is production-ready and is now the default editor. There is also an update to the tapered capsule cloth collision primitive. Tutorial: https://dev.epicgames.com/community/learning/tutorials/Wb2V/unreal-engine-chaos-cloth-updates-5-8

### B2. Causes and fixes: flipping, lining showing, erratic flapping

1. Inertial and aerodynamic overload at flight speed [S + I].
   - With LinearVelocityScale 0.75 by default, the cape receives 75% of the root's velocity changes.
   - Light density (0.35 kg/m² default) plus drag makes high-frequency, large-amplitude flapping.
   - Flag physics points the same way:
     - Flutter is a travelling wave that grows toward the free edge.
     - Lighter and less stiff sheets flutter in higher modes at higher frequency.
     - Within a mode, frequency rises roughly linearly with flow speed.
     - Amplitude grows about with the square root of mass in the light regime and saturates near the sheet length.
     - Sources: https://arxiv.org/pdf/2106.14988, https://math.nyu.edu/aml/wetlab/papers/annrevFluid2011.pdf
   - Fix direction [I]. Flight profile:
     - Lower LinearVelocityScale, especially along the forward axis in reference-bone space.
     - Or enable bEnableLinearVelocityClamping with a modest MaxLinearVelocity so the cape "sees" a bounded airspeed.
     - Set MaxLinearAcceleration for take-off and dash bursts.
     - Lower FictitiousAngularScale (0-0.5) to stop banking turns from flinging the hem outward.
     - Raise density (heavier wool or brocade, 0.5-0.8 kg/m² [I]) and bending stiffness to get fewer, longer waves.
     - Add a little damping: DampingCoefficient 0.01 to 0.02-0.05, and some LocalDamping.
     - A 5.1 forum user with an unstable cape fixed it by raising both "Damping Coefficient" and "local Damping Coefficient". Setting FictitiousAngularScale 0 alone "helped a little" [V]: https://forums.unrealengine.com/t/issue-with-cloth-sim-on-very-large-objects-ue-5-1/1217572
     - Raise NumSubsteps in flight.
2. The cape flips over, so the inner face shows.
   - Constrain the upper third:
     - MaxDistance ramp (0 at the yoke, increasing toward the hem).
     - Backstop on the shoulder-blade area.
     - LRA tethers (TetherScale about 1.0-1.05).
     - AnimDrive weight map strongest near the yoke and 0 at the hem.
     - Capsules for the wing roots and upper back so the cape can't pass between body and wings.
   - Arkham City used a "driving shape" pose that the runtime sim follows (see B3).
3. Lining poking through the outer layer (render or sim layers) [V forum + I].
   - Chaos does not know two separately simulated layers belong together, so "the inner layer drifts through the outer one".
   - Recommended fix: simulate one zero-thickness proxy and let the thick render mesh follow it.
   - Other options: set the inner layer's MaxDistance to 0 (skinned), or self-collision with a higher thickness ("still not fully reliable for thick meshes").
   - Source: https://forums.unrealengine.com/t/cloth-simulations-with-chaos-cloth/2837177
   - [I] For this asset (separate _Sim and _Render skeletal meshes plus a lining layer), likely failure points:
     - (a) the proxy deformer extrapolates the offset lining layer across tight folds;
     - (b) the sim mesh folds through itself because self-collision is off or thin;
     - (c) flipped normals on one layer.
   - [I] Fixes in order of robustness:
     - (i) Render a single surface with a two-sided material. Front is the outer fabric and back is the lining, chosen with TwoSidedSign (saturate, then lerp) per the UEFN guide: https://dev.epicgames.com/documentation/en-us/fortnite/create-twosided-materials-in-unreal-editor-for-fortnite. The lining can then never appear outside unless the cape truly flips. Caveat: on Nanite meshes TwoSidedSign is reported inverted.
     - (ii) Keep two layers but shrink the gap.
     - (iii) Turn on ProxyDeformer `bUseMultipleInfluences` with a suitable `InfluenceRadius`.
     - (iv) Raise `BendingStiffness` and `BucklingStiffness` so the sim mesh can't crease tighter than the layer gap.
     - (v) Enable self-collision with SelfCollisionThickness at least half the layer gap.
4. Hitches and teleports. Check the teleport thresholds above and FictitiousAngularScale after teleport (UE-213595, fixed in 5.5).

### B3. How a cape should look in flight (references and principles)
- Man of Steel (MPC) [S]:
  - The team signed off on what the cape would do before cloth simulation.
  - Animators designed cape shapes that convey speed, and the approved animation was used as a keyframe base layer that drove the final sim.
  - The stylised silhouette was referenced from Alex Ross illustrations.
  - https://www.awn.com/print/vfxworld/making-superman-fly-again-man-steel (403 to fetch; snippet only)
  - https://artofvfx.com/?p=4641
- Superman Returns (Imageworks) [S]: "the physics don't work at that velocity". The cape shape was sculpted with parameters and forces in Syflex. https://www.awn.com/vfxworld/superman-returns-passion-vfx-part-1
- Batman: Arkham City cape (CGW, Dec 2011) [V]: https://www.cgw.com/Publications/CGW/2011/Volume-34-Issue-9-Dec-Jan-2012-/Mean-Streets.aspx
  - It is a hybrid: real-time cloth drives a skeletal rig, blended with hand-keyed animation.
  - Sometimes "animation is used for the overall shape while the sim adds physics detail at the edges".
  - The cape rig was rebuilt mid-production so animators could pose it, and "this pose would then form the driving shape for the final physics simulation at run time".
  - During the glide/dive the cape unfurls, then pleats and settles on slowing.
  - Wind volumes drive ripples.
- Target look [I, from the above plus flag physics]:
  - The cape trails behind and slightly below the body line, by gravity plus drag. It stays mostly in one sheet.
  - It carries 1-1.5 long travelling waves from yoke to hem, at roughly 1-2 Hz for a heavy cape [I]. Amplitude is small at the shoulders and grows toward the hem, and the hem corners flick last.
  - The shoulders and yoke stay calm, with no flipping over the head or between the wings.
  - In banks it swings outward modestly. In a dive it streams straight back. At hover or landing it falls and wraps the legs.
  - Implementation: an authored "flight cape pose" (in the flight anim set or an additive) plus AnimDrive near the top and free sim at the hem. This is the Arkham / Man of Steel recipe.
- Animator tips (secondary sources) [S]:
  - Vary gust strength and timing so the motion doesn't loop mechanically.
  - Lighter fabric reacts faster and further.
  - Disney's Frozen wind paper uses velocity-field (relative airflow) quadratic drag/lift for capes: https://media.disneyanimation.com/uploads/production/publication_asset/115/asset/cloth_hair_wind.pdf

### Could not verify
- Exact 5.8 defaults and flag names for the acceleration clamps and the Fictitious Forces Model default. Docs are JS-rendered; read them in the editor's Details panel.
- Whether Chaos aerodynamics uses the scaled or the full world velocity (B1 test suggested).
- Exact swan secondary count and per-feather lengths for eagles. Proportions in A1 are scaled estimates.
- Timestamps inside the YouTube clips (not watched).
- GDC 2026 "Fur and Feathers: A Procedural Approach" content (page 403).
