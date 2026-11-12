#!/usr/bin/env python3
"""Image prompts for the rare-DNA video: one image per trigger word.

The voiceover is cut on its trigger words, the nouns and turns of phrase that
justify a fresh picture, so a new image lands every two or three seconds:

    There's a [version] of you that you've [never] seen.
    You know your [height], your [eye] color, but [beneath] all of that's a
    [microscopic] instruction manual containing roughly [three billion] letters.

BEATS lists every image in order as (time, trigger, kind, cast, headline, scene):

  time     the transcript line (dna_transcript.txt) the beat belongs to
  trigger  the word or phrase in that line the image cuts in on; "" = the
           first word of the line
  kind     "lead"  the sentence's main scene; CAMERA[time] is prepended
           "scene" a standalone cut-away: a new place or a close-up
           "next"  the previous image one beat later; generated FROM the
                   previous image, so the scene only says what changed
           "hook"  a "next" that also lands a headline
  cast     "ym" = the Yellow Man, "grey" = grey people only, "both", "" = no people
  headline the headline text ("" for none); only leads and hooks carry one
  scene    the scene, or for next/hook the change since the previous image

Running the file checks every trigger against the transcript and writes
scripts/video/dna-prompts/dna-prompts.md (copy-paste prompts, grouped by
sentence), dna-prompts.json (for dna_gemini.py and dna_build.py) and
dna-triggers.txt (the transcript with the image number after each trigger).
"""

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "dna-prompts"
TRANSCRIPT = HERE / "dna_transcript.txt"

STYLE = (
    "Hand-drawn YouTube video frame, 16:9. Flat-color cartoon like a confident hand-drawn TV animation: "
    "thick, slightly uneven near-black outlines; solid flat color fills with no gradients, no soft shading, "
    "no textures; simple rounded shapes; slightly awkward anatomy; dry, understated expressions. Every frame "
    "is a fully drawn PLACE with depth: a foreground, a midground and a background, a horizon or walls, "
    "furniture, props, signs, weather, other people going about their business, drawn with real perspective "
    "and a deliberate camera angle. A flat dark navy or forest green backdrop is allowed now and then, but "
    "only when it is made interesting: silhouettes of a skyline or trees, a horizon line, a pattern of props, "
    "long flat shadows, a moon, a doorway of light. Never an empty featureless field of color. Palette built from near-black "
    "#080A08, warm off-white #F7F6F0, forest greens #146B32 and #20813D, dark navy #101929, browns #75482D "
    "and #A56E45, warm grey #A7AAA7, golden yellow #FFD928, fire orange #F49A24, muted red #C94C3F, muted "
    "blue #367AB5, plus darker and lighter flat versions of those for depth. Golden yellow is reserved for "
    "the main character and the single most important object in the frame. Detail is pristine: crisp closed "
    "outlines, clean shapes, no smudges, no stray marks, and any lettering perfectly formed. Characters are alive: "
    "each one has a specific readable expression and a pose that tells you what they are thinking. No "
    "photorealism, no 3D, no anime, no thin lines, no watermark, no logo."
)

YELLOW_MAN = (
    "THE YELLOW MAN (recurring character, never redesign him): a cartoon man with flat golden-yellow skin, a "
    "messy shaggy mop of golden-orange hair, two large round white eyes with tiny black pupils, a small flat "
    "mouth, a faint worried brow line, a mustard-yellow long-sleeve sweater, dark grey trousers and dark grey "
    "shoes. Simpsons-like proportions, thick black outlines, no shading. His resting face is dry and "
    "understated, but he reacts fully when the moment calls for it: wide-eyed alarm, narrowed suspicion, a "
    "small proud smile, deadpan boredom, quiet wonder. Eyebrow line, pupil size and mouth shape do the acting."
)

GREY_PEOPLE = (
    "GREY PEOPLE (everyone else): cartoon people with flat warm-grey skin, shaggy dark grey hair, the same "
    "round white eyes with tiny pupils and small flat mouths, wearing simple flat-colored clothes in muted "
    "greys, browns and navy, drawn in the same thick-outline style."
)

TYPO = (
    "Headline lettering: bold, tall, condensed uppercase letters, warm off-white with a thick black outline, "
    "slightly uneven as if hand-lettered, in the spirit of a rough Impact or Anton font. Keep it restrained: "
    "it sits in the upper quarter of the frame, spans about half the width, and the scene stays the main "
    "subject. Spell the headline exactly and add no other text anywhere in the image."
)

# (timestamp, cast, headline or "", scene). Headlines only on the handful of beats that carry a

BEATS = [
    # 0:00  There's a version of you that you've never seen.
    ("0:00", "", "lead", "ym", "",
     "A cramped apartment bathroom at night, low camera angle from the level of the chequered floor tiles. The "
     "Yellow Man stands at a chipped sink in front of a medicine-cabinet mirror, toothbrush in hand. Behind "
     "him a half-open door shows a dark hallway with a coat on a hook and a strip of light from another room. "
     "In the mirror his reflection is solid near-black with two golden-yellow almond eyes staring out. A "
     "dripping tap, a towel on a rail, a bare bulb."),
    ("0:00", "version", "next", "ym", "",
     "Same framing through the mirror. The Yellow Man has turned a quarter toward the glass and lowered the "
     "toothbrush to his side, brow line lifting, a fleck of foam still on his lip. The dark reflection has not "
     "moved; its golden almond eyes stay fixed straight ahead exactly as before. One more drop has fallen from "
     "the tap."),
    ("0:00", "never", "hook", "", "NEVER SEEN",
     "The Yellow Man has turned to look straight at the mirror, toothbrush lowered. The dark reflection has "
     "not turned, but its yellow eyes now look directly at him."),
    # 0:04  You know your height, your eye color, but beneath all of that's a microscopic instruction manual containing roughly three billion letters.
    ("0:04", "height", "scene", "both", "",
     "A family kitchen in morning light, camera at eye level across a table set with cereal bowls. The Yellow "
     "Man stands stiff as a plank against the doorframe to the hallway, heels together, chin up, holding his "
     "breath. The doorframe is covered with a ladder of pencil marks rising from knee height, and a grey "
     "parent presses a hardback book flat on his hair and reaches to add a fresh mark with the pencil from "
     "behind their ear. A kettle on the stove, a calendar with no writing, a window over the sink onto a fence "
     "and a tree, a cat watching from the top of the fridge."),
    ("0:04", "eye", "scene", "ym", "",
     "Extreme close-up: one of the Yellow Man's huge round white eyes fills most of the frame, the tiny black "
     "pupil near the centre, flat golden-yellow skin at the edges and a few strands of golden-orange hair "
     "falling in from the top. Reflected in the white of the eye as a small flat shape is the bathroom window "
     "with a crescent moon and a rooftop water tank beyond it. The faint worried brow line runs across the top "
     "of the frame. The pupil has drifted a little to one side, as if it has noticed something it cannot name."),
    ("0:04", "beneath", "scene", "ym", "",
     "The apartment bathroom again, camera at chest height facing him. The Yellow Man has lifted the hem of "
     "his mustard sweater with both hands like a stage curtain and looks down at what is under it. Where his "
     "belly should be there is a flat off-white wall of tiny grey letters A, C, G and T in neat rows, running "
     "from his belt to the lifted hem. His face is calm, mildly interested, as if reading a notice. Behind him "
     "the chipped sink, the medicine cabinet, the towel on its rail and the dark hallway through the half-open "
     "door."),
    ("0:04", "microscopic", "lead", "ym", "",
     "A cavernous old library, camera low and tilted up. Wooden shelves rise out of frame like cliff faces, "
     "joined by rolling ladders and iron walkways; green-shaded reading lamps glow on long tables below. The "
     "Yellow Man stands at the foot of one shelf hauling out a single book as tall as he is, its spine blank "
     "grey. Identical volumes recede down the aisle into the distance. A grey librarian on a ladder looks "
     "down."),
    ("0:04", "three billion", "hook", "", "3 BILLION LETTERS",
     "The book has come free and thudded onto the floor, open, a strip of tiny grey letters visible. The "
     "Yellow Man has stepped back, one foot lifted, two motion lines behind his heel. The librarian leans "
     "further over the ladder."),
    # 0:15  And somewhere inside it could be a single change that makes your body behave unlike almost anyone else's on earth.
    ("0:15", "", "lead", "ym", "",
     "Bird's-eye view down onto the open pages of the giant book, which spread like a landscape: rows of grey "
     "letters A, C, G and T stand up like fence posts in fields, with a page fold running like a ridge down "
     "the middle. The Yellow Man walks along one row as if on a path, tiny, casting no shadow. Far ahead of "
     "him a single letter is golden yellow. The far edge of the page meets a dark navy horizon."),
    ("0:15", "single", "next", "ym", "",
     "Camera pushed in 40% toward the golden letter, still straight down. The Yellow Man has reached it and "
     "crouched on his heels beside it, one hand held out toward it and stopped just short of touching, head "
     "cocked. The golden letter is a lone G, leaning slightly, as if it has been set down in the wrong row. "
     "The grey letters around him stand in their rows exactly as before and the page-fold ridge runs past on "
     "the left."),
    ("0:15", "body", "scene", "ym", "",
     "A doctor's consulting room with the lights off, camera frontal at eye level. The Yellow Man stands like "
     "a paper cut-out in solid near-black against a wall-mounted lightbox that glows off-white behind him, "
     "only the shaggy outline of his hair and one raised hand identifying him. Inside the chest of the "
     "silhouette a single golden-yellow dot glows with six thin straight lines radiating from it. On the desk "
     "in the foreground a stethoscope, a jar of tongue depressors and a folder; a skeleton model stands in the "
     "corner, an eye chart with no letters hangs by the door, blinds over a window onto a dark street."),
    ("0:15", "anyone", "scene", "both", "",
     "A football stadium seen from the very top of the stands at night, camera tilted down over a bowl of grey "
     "heads that fills the frame to the far rim and the floodlights. Every seat is taken by a grey person "
     "facing the pitch, tens of thousands of identical shaggy dark heads drawn as a dense pattern. Near the "
     "middle of the crowd one head is golden yellow, the Yellow Man, looking back up over his shoulder toward "
     "the camera. A sliver of green pitch shows at the bottom edge, a scoreboard with no numbers, a flag on a "
     "pole, a strip of navy sky."),
    # 0:26  Maybe your bones are unusually difficult to break.
    ("0:26", "", "lead", "both", "",
     "A concrete skate park at dusk, camera at ground level. The Yellow Man lies flat on his back at the "
     "bottom of a ramp after a hard fall, arms out, perfectly calm, eyes open, sweater dusty. His skateboard "
     "rolls away with motion lines. Three grey teenagers sit along the ramp's top edge staring down in "
     "disbelief. Behind them a graffiti wall of flat colored shapes, a chain-link fence, streetlights coming "
     "on, a city skyline."),
    ("0:26", "break", "next", "both", "",
     "Same ground-level framing along the concrete. The Yellow Man has sat up in the bottom of the ramp, "
     "entirely unhurt, sweater still dusty, and has retrieved the skateboard, which has snapped clean in two "
     "across the middle; he holds one half in each hand, the jagged black break between them, and examines "
     "them with a flat mouth. The three grey teenagers on the ramp's edge have leaned further forward, one "
     "with a hand over their mouth. Graffiti wall, fence and streetlights unchanged."),
    # 0:30  Maybe four hours of sleep leaves you feeling the way everyone else feels after eight.
    ("0:30", "", "lead", "both", "",
     "A university dorm room at 4:00, camera high in a ceiling corner looking down. Two bunk beds with grey "
     "students asleep, limbs hanging over the edges; posters, a pizza box, laundry on a chair. At a small desk "
     "under a lamp the Yellow Man sits typing, alert and content, mug beside him. A digital alarm clock glows "
     "on the shelf; through the window a crescent moon over dark rooftops."),
    ("0:30", "everyone", "next", "grey", "",
     "Camera swung across the room to the two bunk beds, still high in the ceiling corner. The grey students "
     "are dead asleep exactly as before, limbs over the edges; the one on the lower bunk now drools a thin "
     "line onto the pillow and a large round snore bubble hangs over the top bunk. The pizza box, the laundry "
     "chair and the posters have not moved. The glow of the Yellow Man's desk lamp shows at the edge of the "
     "frame."),
    ("0:30", "eight", "scene", "grey", "",
     "A dorm bedroom in the morning, camera at pillow height on the bedside table. A grey student lies "
     "face-down with a pillow clamped over their head with both arms, one leg hanging off the mattress. In the "
     "foreground a boxy grey alarm clock with both hands pointing straight up at eight rattles with three "
     "short motion lines, and one grey hand gropes blindly toward it from under the pillow, an inch short. "
     "Morning light comes through venetian blinds as flat stripes across the bed and the wall; a textbook, a "
     "mug, a poster, clothes on the floor, a bicycle helmet on the doorknob."),
    # 0:37  Maybe you can see differences between colors that are literally indistinguishable to the people around you.
    ("0:37", "", "lead", "both", "",
     "A farmers' market stall under a striped awning, late afternoon. Crates of apples, pears and lemons "
     "stacked in perspective toward a busy street of grey shoppers. The Yellow Man holds up two identical "
     "muted-red apples, squinting, seeing nothing. The grey vendor in an apron leans over the crates and taps "
     "the left apple with certainty. A hanging brass scale, a chalkboard sign with no writing, a dog under the "
     "table."),
    ("0:37", "colors", "next", "ym", "",
     "Camera pushed in 50% on the Yellow Man's two hands holding up the two apples, eye level across the "
     "crates. Both apples are the same flat muted red, the same size, the same stem, the same single leaf; his "
     "eyes have narrowed to slits above them. The crates of pears and lemons, the striped awning edge and the "
     "vendor's grey hand still extended toward the left apple at the edge of the frame have not changed."),
    ("0:37", "indistinguishable", "scene", "ym", "",
     "The Yellow Man's own point of view, close. His two golden-yellow hands rise from the bottom of the frame "
     "holding the two muted-red apples side by side so they fill the middle of the picture, identical to the "
     "stem and the leaf, not a mark on either. Behind them the market is flattened into simple shapes with no "
     "detail: the striped awning, stacked crates, the grey vendor's apron and the grey shoppers as plain "
     "rounded silhouettes on a warm afternoon street. The hanging brass scale at the top edge. Nothing at all "
     "tells the two apples apart."),
    ("0:37", "people", "next", "both", "",
     "Camera pulled back out of his point of view to the eye-level two-shot across the crates. The grey vendor "
     "still taps the left apple, and two grey shoppers have stepped in from the street on either side of the "
     "stall, each pointing at the same left apple with the same certain flat face. The Yellow Man's eyes have "
     "swung from one pointer to the next, his mouth a small flat line. The dog under the table has lifted its "
     "head to look too."),
    # 0:46  And the strangest part is, you could carry one of these traits for your entire life without ever realizing it.
    ("0:46", "", "lead", "both", "",
     "A subway platform, camera at the far end looking down its length. Tiled walls, pillars, a train pulling "
     "in with motion lines. A crowd of grey commuters faces the tracks. The Yellow Man stands among them "
     "reading a folded newspaper, unaware that on the back of his sweater is a small golden-yellow star mark "
     "with a black outline. Two commuters directly behind him stare at it."),
    ("0:46", "carry", "next", "both", "",
     "Camera moved to directly behind the Yellow Man at hip height, the length of the platform now ahead of "
     "him. The small golden-yellow star on the back of his sweater sits at the centre of the frame; he is "
     "still reading, head down. The two grey commuters have leaned in from either side toward the star, hands "
     "on knees, noses almost touching the wool. The train has stopped with its doors still closed; pillars and "
     "tiles recede toward the tunnel."),
    ("0:46", "entire", "scene", "ym", "",
     "A living-room mantelpiece, camera straight on at eye level, a coal fire glowing orange below it. Three "
     "framed photographs stand in a row: a yellow baby in a high chair, a yellow boy on a bicycle, a yellow "
     "man at an office desk, each photographed from behind so only the shaggy hair and the back of the clothes "
     "show, and on the back of each garment sits the same small golden-yellow star with a black outline. On "
     "the mantel a clock with no numerals, a vase of dried grass, a bowl of keys. Around it a floral armchair, "
     "a standard lamp, curtains, a patterned rug, a cat asleep on the hearth. Nobody in the room."),
    ("0:46", "realizing", "next", "both", "",
     "Camera back on the subway platform, in the low angle from behind the Yellow Man two frames earlier. The "
     "train doors have slid open and he has stepped up into the lit carriage, still reading the folded "
     "newspaper, the golden star riding away on his back. The two grey commuters are left on the platform "
     "turned to face each other, shoulders up in a shrug, palms out. Other grey passengers push past them into "
     "the doors."),
    # 0:55  Any two people share roughly 99.9% of their DNA sequence.
    ("0:55", "", "lead", "both", "",
     "An airport passport hall, wide shot with converging lanes. The Yellow Man and a grey stranger stand in "
     "neighbouring queues, same height, same posture, both holding passports. Above each lane a long "
     "flip-board display runs the full width showing rows of tiny off-white letters A C G T; the two boards "
     "are identical except one letter on the stranger's board is golden yellow. Glass booths, luggage, grey "
     "officers."),
    ("0:55", "99.9%", "hook", "", "99.9%",
     "Both men have turned their heads to look up at the boards. On the stranger's board the single yellow "
     "letter is slightly larger, as if pulsing. A grey officer waves the Yellow Man forward."),
    # 1:01  The stranger beside you and an astronaut orbiting above the planet are built from almost the same biological text.
    ("1:01", "", "lead", "both", "",
     "A park bench on a hill above a city at night, camera behind and slightly above the bench. The Yellow Man "
     "and a grey stranger sit a polite distance apart, looking out over a sea of tiny lit windows. High in the "
     "navy sky a tiny grey astronaut in an off-white helmet floats beside the curve of a satellite. A thin "
     "thread of off-white letters A C G T runs from the bench up through the sky to the astronaut. Trees, a "
     "lamppost, a bin, a cat."),
    ("1:01", "astronaut", "next", "both", "",
     "Camera tilted up 40 degrees so the navy sky fills most of the frame and the bench sits small at the "
     "bottom edge. The grey astronaut in the off-white helmet and the curve of the satellite are now large in "
     "the upper half, the astronaut's arms spread in slow drift, and the thin thread of off-white letters A C "
     "G T runs the full height of the frame between the bench and the glove. The Yellow Man and the grey "
     "stranger have both tipped their heads back to look up. The city's tiny windows and the lamppost show "
     "along the bottom."),
    ("1:01", "built", "scene", "both", "",
     "Close on the thread of off-white letters A C G T running diagonally across a flat dark-navy night sky, "
     "drawn as a single string of letters like beads on a line. At the lower left a golden-yellow hand holds "
     "one end pinched between finger and thumb; at the upper right a padded grey space glove holds the other "
     "end, the edge of the satellite's solar panel behind it. Two small stars, the tip of a tree and the glow "
     "of the lamppost at the bottom corner, a thin wisp of cloud. Nothing else in the sky."),
    ("1:01", "biological", "next", "both", "",
     "Camera pulled back to the framing behind the bench. The Yellow Man and the grey stranger are now drawn "
     "as if built from tiny letters A C G T packed inside their outlines, his in golden yellow and the "
     "stranger's in grey, sweater and coat and hair alike. Far above, the astronaut has become a small figure "
     "of off-white letters inside the helmet. The thread of letters still runs from the bench up to the sky; "
     "the city lights, the trees, the bin and the cat have not changed."),
    # 1:10  Almost, but that tiny fraction still represents millions of differences.
    ("1:10", "", "lead", "ym", "",
     "A natural history museum hall with marble columns and a vaulted ceiling. A vast off-white disc hangs on "
     "the wall like an exhibit, with one hairline golden-yellow wedge cut from it. The Yellow Man kneels on "
     "the polished floor holding a huge magnifying glass toward the wedge; inside the lens the sliver becomes "
     "a dense crowd of tiny grey letters. A grey guard and two grey schoolchildren watch from a velvet rope."),
    ("1:10", "fraction", "next", "ym", "",
     "Camera pushed in 40% on the hairline golden-yellow wedge cut from the vast off-white disc, still over "
     "the Yellow Man's shoulder. The huge magnifying glass has risen in his hands to a hand's width from the "
     "wedge, its round lens catching a flat pale reflection of the marble hall. His face has gone still, "
     "pupils tiny. The velvet rope and the grey guard's cap show at the edge of the frame."),
    ("1:10", "millions", "next", "ym", "",
     "Camera pushed in again so the round lens fills most of the frame. Inside the glass the golden sliver has "
     "become a dense crowd of tiny grey letters A, C, G and T standing shoulder to shoulder, thousands of "
     "them, in rows that recede as if the wedge were a valley. Behind the lens, huge and bent by the glass, "
     "the Yellow Man's one enormous round eye stares in. The brass rim of the magnifying glass and his golden "
     "fingers frame the view."),
    # 1:16  Most do very little.
    ("1:16", "", "lead", "ym", "",
     "A vast open-plan office seen from a high corner, fluorescent panels receding to a vanishing point. At "
     "every desk sits a grey letter A, C, G or T with a tiny face, doing nothing: staring at blank monitors, "
     "one asleep. The Yellow Man walks down the central aisle with a coffee, glancing left and right. Potted "
     "plants, a water cooler, a wall clock."),
    # 1:19  A very small number alter the body so dramatically that they sound less like biology and more like someone quietly changed the rules.
    ("1:19", "", "lead", "ym", "",
     "A dim records archive: rows of wooden card-index cabinets, a brass lamp, a spiral stair. On a lectern "
     "lies an open ledger; one line has been struck through in black and rewritten in golden yellow, the "
     "fountain pen still rolling on the page with two motion lines. A chair is pushed back, and at the far end "
     "a door swings shut on someone's heel. The Yellow Man peeks in from the near doorway."),
    ("1:19", "dramatically", "scene", "ym", "",
     "The vast open-plan office again, camera at desk height down the central aisle, fluorescent panels "
     "receding. At one desk halfway down, the grey letter T has turned golden yellow and doubled in size, "
     "bursting up out of its chair, which lies toppled behind it; its mug hangs in the air with a brown arc of "
     "coffee and three motion lines. The grey letters at the neighbouring desks have ducked under theirs or "
     "flung up their arms, and a sheaf of papers floats above the partition. At the far end of the aisle the "
     "Yellow Man stands with his coffee, mouth a small open o. Potted plants, the water cooler, the wall "
     "clock."),
    ("1:19", "biology", "scene", "both", "",
     "A school biology classroom in afternoon light, camera from the front corner by the teacher's desk "
     "looking down the rows. Desks in perspective toward the back wall, where a large grey anatomy poster of a "
     "human figure hangs beside a skeleton model on a stand and a window onto a playing field. At the back-row "
     "desk sits the Yellow Man, chin on his hand, looking at the poster with a flat mouth, the only pupil "
     "paying attention. A grey teacher at the board holds a piece of chalk mid-word, the board covered in "
     "scribble lines. Microscopes on a side bench, a globe, specimen jars, a grey student asleep on folded "
     "arms, a paper plane on the floor."),
    ("1:19", "quietly", "next", "ym", "",
     "Camera back in the dim records archive, the oblique angle from the near doorway. The far door has swung "
     "fully shut. On the lectern, beside the open ledger with its golden-yellow rewritten line, someone has "
     "left a single grey hat, brim toward the camera; the fountain pen has come to rest at the edge of the "
     "page. The Yellow Man has stepped one pace into the room, eyes narrowed at the hat. The card-index "
     "cabinets, the brass lamp and the spiral stair are unchanged."),
    # 1:30  But here's what people get wrong about rare DNA.
    ("1:30", "", "lead", "ym", "",
     "An empty movie theatre, camera from the back row. The Yellow Man sits alone in the middle with popcorn, "
     "looking up. On the huge screen a grey cartoon superhero flexes, and a giant muted-red X has been drawn "
     "across the whole screen. Red velvet seats, aisle lights, a projector beam as a flat pale wedge."),
    ("1:30", "rare", "next", "ym", "",
     "Camera pushed in 50% on the huge screen from the back of the theatre. The grey cartoon superhero fills "
     "the frame flexing with a proud flat smile, and the giant muted-red X across him has grown thicker and "
     "brighter, its strokes drawn with ragged edges. At the bottom corner the Yellow Man's shaggy hair and his "
     "popcorn bucket poke up from the seats, one kernel lifted halfway. The flat pale wedge of the projector "
     "beam cuts across the top."),
    # 1:33  A mutation isn't automatically a gift, and it isn't automatically a defect.
    ("1:33", "", "lead", "both", "",
     "A cluttered pawn shop counter: guitars on the wall, clocks, a cash register, a caged ceiling lamp. The "
     "Yellow Man holds out both hands to a grey pawnbroker with a jeweller's loupe in one eye: a small "
     "golden-yellow gift box with a black bow in one, a broken grey cog with a chunk missing in the other. The "
     "pawnbroker shrugs. Shelves of oddities recede behind them."),
    ("1:33", "gift", "next", "both", "",
     "Camera pushed in 50% on the Yellow Man's left hand and the small golden-yellow gift box with its black "
     "bow, the pawnbroker's grey face and jeweller's loupe swung in close over it from the right. The loupe "
     "has tilted toward the box and one grey finger has lifted a corner of the bow. The broken cog in his "
     "other hand is a grey shape at the edge of the frame. Behind them the guitars, the clocks and the caged "
     "lamp."),
    ("1:33", "automatically a defect", "next", "both", "",
     "Same close framing, but the pawnbroker's loupe has swung the other way and now hovers over the Yellow "
     "Man's right hand, where the broken grey cog sits with its missing chunk toward the camera. A grey finger "
     "probes the gap in the teeth. The gift box in his left hand is now the shape at the edge of the frame, "
     "bow still lifted. The pawnbroker's mouth is a flat line; the Yellow Man's brow has knotted further."),
    # 1:39  Nature doesn't hand out clean superpowers.
    ("1:39", "", "lead", "both", "",
     "A costume shop with racks of capes, masks and boots in perspective toward a fitting-room curtain. The "
     "Yellow Man stands holding up an empty hanger, the hook of a rack above him bare, face flat and "
     "disappointed. A grey shopkeeper behind the counter spreads their hands. A mannequin in a grey cape "
     "watches."),
    ("1:39", "superpowers", "next", "both", "",
     "Same eye-level three-quarter framing. The grey cape has slid off the mannequin and lies in a heap on the "
     "floor at its feet, the mannequin's bare shoulders now exposed. The grey shopkeeper has come around the "
     "counter and bends to reach for it. The Yellow Man still holds the empty hanger up under the bare rack "
     "hook, face flat, and has turned only his eyes toward the fallen cape. The racks of masks and boots "
     "recede toward the fitting-room curtain as before."),
    # 1:43  It makes trades.
    ("1:43", "", "lead", "both", "IT MAKES TRADES",
     "A covered bazaar at dusk: rugs, hanging lanterns, awnings, alleys receding into shadow. At a merchant's "
     "stall a large brass balance scale dominates the counter. On the left pan a golden-yellow lightning bolt; "
     "on the right pan a blank grey price tag; the beam tips toward the yellow side. The Yellow Man leans on "
     "the counter; the grey merchant adds a tiny weight to the tag side."),
    # 1:45  So today we're looking at some of the rarest and most fascinating human traits ever documented, what they actually do inside the body, and the hidden price attached to each one.
    ("1:45", "", "lead", "ym", "",
     "Same bazaar stall, tight over-the-shoulder shot from behind the grey merchant. The Yellow Man's wrist is "
     "extended across the counter with a grey paper price tag tied to it by black string; the merchant's "
     "fingers are turning it over. The side toward the camera is blank. Lantern light, coins, a brass lamp."),
    ("1:45", "rarest", "scene", "both", "",
     "A museum gallery at night, camera low at floor level along a marble floor that recedes to a distant "
     "doorway. Four pedestals stand in a row down the gallery, each under its own flat cone of spotlight: a "
     "single off-white bone, a small off-white crescent moon, a fat muted-red drop of blood, and a round "
     "cartoon eye with a muted-blue iris. The Yellow Man walks past them in the midground with his hands "
     "behind his back, glancing at the blood drop with a raised brow line. Velvet ropes on brass posts, a "
     "bench, a fire extinguisher, tall windows with the moon outside, a grey guard yawning at the far end."),
    ("1:45", "documented", "scene", "both", "",
     "A government records room, camera at counter height. In the foreground the Yellow Man waits at a wooden "
     "counter with a numbered ticket in his hand, elbows resting, patient. Beyond the counter a grey clerk in "
     "sleeve garters stands on a stool hauling a thick brown file out of a wall of tall steel cabinets, dust "
     "puffing off it, the file's cover stamped with four flat muted-red shapes and tied with black string. "
     "Rows of cabinets recede into the gloom; a caged ceiling fan, a brass lamp, a rubber stamp and ink pad on "
     "the counter, a second grey clerk asleep at a desk under a pile of folders."),
    ("1:45", "inside", "scene", "both", "",
     "A workshop hangar, camera straight on at eye level. In the centre stands a huge cutaway model of the "
     "Yellow Man with the front wall removed like a dollhouse, his calm yellow face on top unaware of the "
     "traffic below. Each room is staffed by tiny grey workers in overalls: in the head, a control room where "
     "a worker in a headset watches a wall of screens; in the chest, a boiler-room heart where a worker "
     "shovels coal into a furnace and pipes run out along the arms; down one leg, a long bone corridor where "
     "two workers carry an off-white beam; in the stomach, a kitchen with a grey cook stirring a pot. Wooden "
     "stairs and ladders connect the floors and a small lift runs up the spine. A grey engineer with a "
     "clipboard looks up at it from the hangar floor; toolboxes, a crane hook, a coffee urn."),
    ("1:45", "hidden", "next", "both", "",
     "Camera back on the bazaar stall, the macro framing on the Yellow Man's wrist and the grey paper price "
     "tag. The merchant's fingers have flipped the tag fully over: the side now toward the camera is blank "
     "grey too, not a mark on it. The Yellow Man's eyes at the edge of the frame have narrowed to slits. "
     "Lantern light, the coins and the brass lamp on the counter as before."),
    # 1:59  And the first began with an X-ray doctors could barely read.
    ("1:59", "", "lead", "grey", "",
     "A hospital radiology room at night: a long wall of lightboxes, filing cabinets, a cold coffee, blinds "
     "over a window onto a dark corridor. A grey doctor holds a large X-ray sheet up to a lightbox; the sheet "
     "is almost entirely blazing off-white with only faint grey edges, nothing readable. The doctor squints, "
     "nose close. A second doctor is a silhouette in the doorway."),
    ("1:59", "barely", "next", "grey", "",
     "Same silhouette framing against the lightbox. The grey doctor has pulled back from the sheet and raised "
     "one hand flat in front of their eyes to shield them from the blazing off-white glare, mouth pulled to "
     "one side. The second doctor has stepped in from the doorway and leans in beside them, squinting hard at "
     "the sheet, nose almost on it. The cold coffee, the filing cabinets and the blinds are unchanged."),
    # 2:04  Imagine surviving a serious car crash, arriving at the hospital, and watching the doctors become more interested in your X-rays than in the accident.
    ("2:04", "", "scene", "both", "",
     "A country road at night, camera low across the wet tarmac. A boxy grey car has gone nose-down into a "
     "ditch, rear wheels in the air, one door hanging open, steam rising from the bonnet in flat puffs. The "
     "Yellow Man stands on the verge beside it dusting the sleeve of his sweater, perfectly calm, not a "
     "scratch on him. Flat red and blue light shapes from an ambulance parked at the right paint the road and "
     "a fence, and a grey paramedic stands beside it holding one end of an empty stretcher, staring at him. "
     "Telephone poles, a field, a farmhouse light, a warning triangle, the moon."),
    ("2:04", "crash", "next", "both", "",
     "Same low framing. One of the car's rear wheels has come off and rolled past the Yellow Man's feet toward "
     "the camera, motion lines behind it and a hubcap wobbling after. He watches it go with a flat mouth, "
     "still brushing his sleeve. The grey paramedic's jaw has dropped and the stretcher has slipped from their "
     "hand. A little more steam rises from the bonnet."),
    ("2:04", "hospital", "lead", "both", "",
     "An emergency room bay, camera low beside the bed. The Yellow Man sits on the edge of a gurney completely "
     "unhurt except a small bandage on one finger, looking at the camera confused. Across the room three grey "
     "doctors crowd around a wall monitor with their backs to him, heads together, pointing at a blazing white "
     "X-ray. Curtain rails, an IV stand, a wall clock, a vending machine in the corridor beyond."),
    ("2:04", "doctors", "next", "both", "",
     "Same low angle beside the gurney. All three grey doctors have turned their backs on the Yellow Man "
     "completely and pressed together at the wall monitor, shoulders overlapping, one on tiptoe. He has raised "
     "one finger, the bandaged one, and opened his mouth a little to speak, and nobody has noticed. The IV "
     "stand, the curtain rails and the vending machine in the corridor are unchanged."),
    ("2:04", "X-rays", "next", "both", "",
     "Camera pushed in over the three doctors' shoulders onto the wall monitor, their grey heads framing the "
     "screen from below. The X-ray fills it: a blazing off-white skeleton shape, ribs and skull and long bones "
     "drawn so thick that almost no dark shows between them, glowing against a dark navy screen. One doctor's "
     "finger points at a femur. The Yellow Man's raised finger is a small yellow shape at the edge of the "
     "frame."),
    # 2:16  Not because they found a fracture, because they could barely see through your bones.
    ("2:16", "", "lead", "grey", "",
     "Over-the-shoulder shot of a grey doctor pressing an X-ray sheet against a lightbox. The bones inside the "
     "sheet are drawn far thicker than normal, so solid they block the light entirely, a dark skeleton on a "
     "glowing panel. The doctor shields their eyes with one hand. Reflections of venetian blinds on the panel, "
     "a coffee mug, a clipboard."),
    ("2:16", "fracture", "next", "grey", "",
     "Same over-the-shoulder framing on the sheet. The grey doctor has dropped the shielding hand and now runs "
     "one fingertip slowly along the thick black bone of the forearm inside the sheet, tracing it from wrist "
     "to elbow, hunting for a crack and finding none. Their brow line has drawn together. The coffee mug, the "
     "clipboard and the blind reflections are as before."),
    ("2:16", "barely", "scene", "grey", "",
     "A hospital corridor in daylight, camera at eye level. Two grey hands hold an X-ray sheet up flat against "
     "a tall bright window in the foreground, and the bones inside the sheet are a solid off-white silhouette "
     "with no detail at all, a skeleton cut from a single piece, the joints unreadable. Behind the sheet the "
     "corridor recedes: doors, a floor stripe, a grey nurse pushing a trolley, a grey patient on a bench with "
     "a cast on one leg. A radiator, a noticeboard with no writing, a potted plant, a fire door."),
    # 2:23  In the late 1990s, a man involved in a traffic accident was found to have an extraordinarily dense skeleton.
    ("2:23", "", "lead", "ym", "",
     "A rain-wet roadside at night in the late 1990s: a boxy grey sedan crumpled against a lamppost, one "
     "headlight dangling. The Yellow Man stands beside it brushing dust off his sweater, entirely fine. Flat "
     "red and blue light shapes from an ambulance out of frame paint the wet road. A tow truck's hook swings "
     "in from the right. Diner sign, telephone wires, a grey onlooker with an umbrella."),
    ("2:23", "traffic", "next", "both", "",
     "Same dutch-tilted framing across the wet road. A grey police officer in a cap has arrived beside the "
     "Yellow Man and stands with a notepad and pencil, looking him up and down with a raised brow. The tow "
     "truck has backed up to the crumpled sedan, its hook now on the bumper and its amber light painting a "
     "flat wedge on the road. The Yellow Man has finished dusting his sweater and shrugs slightly. The "
     "onlooker's umbrella and the diner sign are unchanged."),
    ("2:23", "dense", "scene", "grey", "",
     "A radiology reading room, camera low from the doorway. A lightbox the size of a wall fills the back of "
     "the room, and on it hangs one huge X-ray: the man's full skeleton drawn with thick heavy off-white bones "
     "like steel girders, ribs like the beams of a bridge, the skull a solid dome, glowing against dark navy. "
     "A grey radiologist stands tiny beside it with a clipboard, head tipped all the way back. A desk with a "
     "lamp and a cold coffee in the foreground, filing drawers, a rolling chair, blinds over a window onto a "
     "dark corridor."),
    # 2:32  Doctors traced the same pattern through members of his family.
    ("2:32", "", "lead", "both", "",
     "A hallway in a family home lined with framed photographs going back generations. Every framed portrait "
     "is drawn as an X-ray: glowing thick off-white skulls with the family's shaggy hair silhouette. A grey "
     "doctor with a clipboard leans in close to one frame. Carpet runner, a side table with keys, a staircase "
     "rising to the right."),
    # 2:36  Many had never broken a bone.
    ("2:36", "", "lead", "ym", "",
     "A backyard barbecue at dusk with string lights. A yellow grandfather with the family's shaggy hair has "
     "just fallen from a stepladder while hanging lights and lies flat on the lawn, arms out, calm, impact "
     "lines around him. The rest of the yellow family barely reacts: one flips burgers, one pours lemonade, a "
     "yellow child keeps kicking a ball. A wooden fence, a grill, a neighbour's roof."),
    ("2:36", "broken", "next", "both", "",
     "Same high angle from the roof. The stepladder has clattered onto the lawn beside the grandfather, one "
     "leg bent. He is back on his feet exactly where he landed, brushing his sleeve with one hand, calm, the "
     "string of lights still looped over his other arm. The rest of the yellow family have not looked up: the "
     "burgers, the lemonade, the child's ball still in the air. A grey neighbour's face has appeared over the "
     "fence."),
    # 2:39  Some even described having difficulty floating in water.
    ("2:39", "", "lead", "both", "",
     "An underwater view of a public pool, camera near the tiled floor looking up. Above, three grey swimmers "
     "float on their backs at the surface, silhouetted against the pale ceiling lights. Standing upright on "
     "the pool floor, fully submerged and completely calm, are the Yellow Man and two yellow relatives with "
     "towels still over their shoulders, small bubbles rising. Lane ropes, a ladder, a drain."),
    ("2:39", "floating", "next", "both", "",
     "Same underwater angle looking up. The Yellow Man and his two yellow relatives have sunk further and now "
     "stand flat-footed on the tiled floor with the towels sagging on their shoulders, three trails of small "
     "bubbles rising from their mouths. Above them the three grey swimmers still float easily on their backs "
     "at the surface, one now with hands folded behind their head. The lane ropes and the ladder are "
     "unchanged."),
    # 2:43  The clue was a gene called LRP5.
    ("2:43", "", "lead", "both", "",
     "The inside of a bone imagined as an industrial control room: riveted walls, pipes, gauges, a catwalk. On "
     "a wide panel of identical grey gauges sits one small brass dial with a golden-yellow mark, its pointer "
     "turned most of the way toward it. The Yellow Man in a brown hard hat reaches for the dial. Grey workers "
     "in the background haul off-white blocks along a conveyor."),
    ("2:43", "gene", "next", "both", "",
     "Camera pushed in 30% toward the panel so the small brass dial with its golden-yellow mark sits at the "
     "centre of the frame. The Yellow Man's hand has moved to a finger's width from the dial, fingers open to "
     "grip it, his tongue tip showing at the corner of his mouth. The identical grey gauges around it, the "
     "riveted wall and the pipes are unchanged; the grey workers on the conveyor behind are smaller now at the "
     "edge."),
    ("2:43", "LRP5", "hook", "", "LRP5",
     "The Yellow Man's hand is on the dial and it has turned further toward the golden-yellow mark with two "
     "small motion lines. On the conveyor behind, the workers' blocks have piled higher."),
    # 2:49  Your skeleton isn't a finished structure.
    ("2:49", "", "lead", "both", "",
     "A construction site at dawn seen from across the street. Behind a fence a building shaped like a giant "
     "off-white skeleton rises inside dark-brown scaffolding, with cranes overhead and tiny grey workers on "
     "the walkways. The Yellow Man stands at the fence with a coffee, head tilted back. A hot-dog cart, "
     "pigeons, a pale sun between office towers."),
    ("2:49", "finished", "next", "both", "",
     "Same eye-level framing from across the street. One of the cranes has swung a fresh off-white rib in on "
     "its cable and holds it just short of the ribcage, where a tiny grey worker on the scaffolding reaches up "
     "with both hands to guide it into the gap. The Yellow Man's head has tilted further back and his coffee "
     "has tipped, one brown drip falling. The hot-dog cart, the pigeons and the pale sun are as before."),
    # 2:52  Old bones continuously removed while new bones built.
    ("2:52", "", "lead", "grey", "",
     "Closer on the skeleton building's ribcage level, camera on a scaffold plank. On the left, grey workers "
     "with jackhammers and pickaxes break off old off-white bone, chunks tumbling into a skip. On the right, "
     "another crew pours and stacks new off-white blocks. Dust puffs, wheelbarrows, a swinging crane hook, the "
     "city far below."),
    ("2:52", "new", "next", "grey", "",
     "Same shoulder-level framing along the scaffold plank. Two grey workers now cross the plank toward the "
     "camera carrying a fresh, brilliant off-white bone between them on their shoulders, while on a rope "
     "behind them an old, greyed bone is lowered past the ribcage toward the skip. The jackhammer crew on the "
     "left has paused to let them pass; a chunk of old bone is still mid-fall. Dust, wheelbarrows and the "
     "crane hook unchanged."),
    # 2:57  LRP5 helps control signals that tell bone-forming cells when to keep building.
    ("2:57", "", "lead", "grey", "",
     "The site foreman's tower, camera looking up from the ground. A grey foreman in a brown hard hat leans "
     "over the rail with a megaphone, waving a golden-yellow flag. Below, a line of tiny grey workers carrying "
     "off-white blocks marches up a ramp toward the flag. Cranes, cables, the skeleton building's spine rising "
     "behind."),
    ("2:57", "signals", "next", "grey", "",
     "Same extreme low angle up at the foreman's tower. The grey foreman has raised the megaphone to his mouth "
     "and flat curved sound lines fan out from it across the sky. Below, the whole line of tiny grey workers "
     "has stopped on the ramp and turned their faces up toward the tower, blocks still on their shoulders. The "
     "golden-yellow flag has been planted in the rail beside him. The cranes and the skeleton's spine are "
     "unchanged."),
    ("2:57", "cells", "scene", "grey", "",
     "Ground level on the construction site, camera at the workers' height in the middle of the crowd. Tiny "
     "grey workers in brown hard hats fill the foreground and midground, each with an off-white bone block "
     "hoisted on one shoulder, every face turned up in the same direction. Above them the foreman's tower "
     "looms on its timber legs, its base huge in the frame, the foreman and the golden-yellow flag a speck at "
     "the top against the pale dawn sky. A cement mixer, a stack of blocks, a wheelbarrow, mud ruts, the "
     "skeleton building's ribs rising behind."),
    # 3:04  In most people, the system has a break.
    ("3:04", "", "lead", "grey", "",
     "The cab of an old cable tram descending a steep city street toward a harbor, camera behind the driver's "
     "shoulder. A grey driver grips a tall brass brake lever pulled firmly back. Through the windshield the "
     "street drops away between tall houses; grey passengers sit calmly holding poles. Everything is under "
     "control."),
    # 3:07  In this family, a gain-of-function mutation had weakened that break.
    ("3:07", "", "lead", "ym", "",
     "Same tram cab, but the Yellow Man is at the controls and the brake lever has snapped off at its base "
     "with a jagged black break, the broken handle in his hands, eyes wide. Through the windshield the street "
     "rushes past with motion lines; grey passengers grip the poles; a cyclist dives out of the way. Harbor "
     "and boats far below."),
    ("3:07", "mutation", "next", "both", "",
     "Same handheld POV in the tram cab. The tram has tilted into the curve so the horizon in the windshield "
     "now slopes, and the Yellow Man holds the broken brake handle up in both hands beside his face like "
     "evidence, eyes wider. Every grey passenger has grabbed a rail with both hands and leans the same way; a "
     "grey hat and a newspaper hang in the air. The harbour and the boats have slid up the windshield."),
    # 3:12  Their bodies were tipping the balance toward retaining far more bone than usual.
    ("3:12", "", "lead", "grey", "",
     "A playground at sunset, camera low. A see-saw: one end sits on the ground piled high with off-white "
     "bones, the other end high in the air holding a single small bone. Two grey children stand back with "
     "hands on hips looking at it. Swings, a slide, a dog, houses along the street behind."),
    ("3:12", "retaining", "next", "grey", "",
     "Same hip-level framing across the playground. The see-saw has tipped harder: the bone-piled end has "
     "slammed into the dirt with a ring of impact lines and a puff of dust, and several off-white bones have "
     "tumbled off the top of the pile. The high end has jerked up so fast that its single small bone has been "
     "thrown into the air, and one of the grey children, who had climbed onto that seat, has been bounced "
     "clear of it and hangs in the air with arms out. The other child has stepped back with hands still on "
     "hips. Swings, slide, dog and houses unchanged."),
    # 3:19  On an X-ray, that extra mineral appeared strikingly bright, and fractures appeared to be far less common.
    ("3:19", "", "lead", "both", "",
     "An airport security checkpoint, camera from the queue. The Yellow Man walks through the body scanner, "
     "and the monitor beside it shows his skeleton blazing solid off-white, far too bright, so that two grey "
     "guards shield their eyes. Trays, a conveyor, grey travelers in socks, departure boards with no text."),
    ("3:19", "extra", "next", "both", "",
     "Camera pushed in 50% on the monitor beside the body scanner, the queue and the trays now cropped away. "
     "On the screen the Yellow Man's skeleton stands inside the outline of his body, the bones drawn thick and "
     "glowing off-white, far brighter than the dim grey skeleton of a previous traveller still faint on a "
     "second screen beside it. The two grey guards' faces have turned toward it. The edge of the scanner arch "
     "and a tray of shoes at the frame's corner."),
    ("3:19", "bright", "next", "both", "",
     "Same close framing on the monitor. The skeleton has flared to a solid blazing off-white with flat rays "
     "coming off the screen, so bright the monitor's frame is barely visible. Both grey guards have thrown an "
     "arm across their eyes and leaned away. Beyond the scanner arch the Yellow Man has stepped out on the far "
     "side and shrugs at the camera with his palms up."),
    ("3:19", "less", "scene", "both", "",
     "A hospital fracture ward, camera at the far end looking down a long row of beds. Every bed holds a grey "
     "patient in some plaster: an arm in a sling, a leg hoisted on a pulley, a neck brace, one entirely in "
     "casts with only the eyes showing. Halfway down the row one bed is empty and perfectly made, its blanket "
     "folded in a neat square at the foot, a blank clipboard hung on the rail, a single untouched bunch of "
     "flowers on the bedside table. The Yellow Man stands in the doorway at the end of the ward looking in "
     "with a flat mouth. A grey nurse with a trolley, tall windows, a wall clock."),
    # 3:28  This is where the comic book version takes over.
    ("3:28", "", "lead", "both", "",
     "A comic book shop: spinner racks, longboxes, posters, a neon shape in the window. The Yellow Man stands "
     "reading a comic whose cover shows himself in a golden-yellow cape flying over a city. A grey clerk "
     "behind the counter raises an eyebrow line. Shelves recede toward a back room."),
    ("3:28", "takes", "next", "both", "",
     "Same over-the-shoulder framing into the comic. The drawing of the Yellow Man in the golden-yellow cape "
     "has grown to fill the whole cover, chest out, both fists on hips, a proud flat smile, the city now tiny "
     "under his boots. Beside the comic the real Yellow Man has puffed his chest out to match and lifted his "
     "chin, smug. The grey clerk's eyebrow line has gone a notch higher. Spinner racks and longboxes "
     "unchanged."),
    # 3:31  But dense bones still bone.
    ("3:31", "", "lead", "both", "",
     "A natural history museum, low angle. A towering dinosaur skeleton fills the hall. The Yellow Man knocks "
     "his knuckle against a femur the size of a car, and a small off-white chip pops off with two motion "
     "lines. A grey guard in a cap frowns from beside a velvet rope. Grey visitors and a school group in the "
     "background."),
    # 3:34  A powerful enough force can damage it, and the brain and organs don't become indestructible.
    ("3:34", "", "lead", "grey", "",
     "A university anatomy lecture theatre, camera from the back of steep tiered seats full of grey students. "
     "On the huge board a chalk cutaway of the Yellow Man in profile: bones drawn thick and brilliant "
     "off-white, but the brain and organs in soft muted red, ordinary and unprotected. A grey professor taps "
     "the brain with a pointer."),
    ("3:34", "brain", "scene", "both", "",
     "The lecture theatre from the front row, camera looking up at a tall anatomy poster on an easel beside "
     "the board. The poster shows the Yellow Man in profile wearing a small grey cape, cut away like a "
     "diagram: the skeleton drawn thick and brilliant off-white, but the brain inside the skull and the organs "
     "in the chest drawn as soft, ordinary shapes in muted red, nothing between them and the world. A grey "
     "professor in a coat taps the end of a long pointer against the brain. Tiered seats of grey students rise "
     "behind as steep rows, one taking notes, one asleep; a lectern, a jug of water, a skeleton model on a "
     "stand."),
    ("3:34", "indestructible", "next", "both", "",
     "Same framing on the poster. The professor has drawn a big flat muted-red X in marker across the small "
     "grey cape on the poster figure and stands back with the marker still uncapped, chin up. Across the "
     "tiered seats the grey students have all bent over their notes at once, pencils moving with tiny motion "
     "lines. The pointer leans against the easel; the brain and organs on the poster are unchanged."),
    # 3:41  The mutation appears to provide remarkable fracture resistance, not invincibility.
    ("3:41", "", "lead", "both", "",
     "A fairground at night: a ball-toss booth with striped canvas, a Ferris wheel and lights behind. The "
     "Yellow Man crouches inside the booth behind a shield shaped like a giant bone. Grey kids at the counter "
     "hurl balls; five have bounced off and lie on the sawdust, and one sails over the shield's edge frozen "
     "just before his shoulder. A grey barker points at it."),
    ("3:41", "resistance", "next", "both", "",
     "Same ground-level framing from the sawdust. The ball has struck the Yellow Man's shoulder with a small "
     "black impact burst and dropped to the sawdust, spinning, and he has not moved an inch, still crouched "
     "behind the bone shield with the same flinch on his face. The ricochet has knocked the grey barker's "
     "straw hat clean off his head; it hangs in the air with two motion lines. The grey kids at the counter "
     "have frozen mid-throw. Ferris wheel and lights unchanged."),
    ("3:41", "invincibility", "scene", "both", "",
     "A city plaza at midday, camera low at the base of a tall stone statue. The statue is a grey superhero in "
     "a cape, fists on hips, and it has cracked clean through at the ankles and leans several degrees to one "
     "side, chips of stone on the paving and a wedge of dark shadow under the tilt. The Yellow Man stands at "
     "its plinth holding the barker's straw hat against his chest, looking up with a flat mouth and a lifted "
     "brow line. Pigeons on the statue's head and shoulders, a grey child pointing, a café with umbrellas, a "
     "fountain, office buildings and a bus in the background."),
    # 3:48  And then there's the trade.
    ("3:48", "", "lead", "both", "THE TRADE",
     "An audiologist's office: soundproof booth, a console of dials, a window onto a grey city. The Yellow Man "
     "sits in the patient chair wearing big headphones, one hand cupped to his ear. On the wall a large chart "
     "shows a cutaway skull with thick off-white bone pressing down on a thin muted-red nerve, bending it. The "
     "grey audiologist watches a needle jump."),
    # 3:51  When bone grows where space is limited, especially in the skull, it can compress nerves and contribute to hearing problems or facial weakness.
    ("3:51", "", "lead", "grey", "",
     "Inside the skull imagined as a cave tunnel: thick off-white bone walls close in from both sides toward a "
     "narrow gap through which a muted-red nerve line runs like a river. Tiny grey workers with lanterns and "
     "hard hats stand at the pinch point looking up at the walls. Drips, stalactite shapes, a rope bridge."),
    ("3:51", "limited", "next", "grey", "",
     "Camera pushed in 20% toward the pinch point. The off-white bone walls have crept inward on both sides so "
     "the gap is now barely wider than the muted-red nerve river, and the rope bridge has sagged where the "
     "walls press on its anchors. The tiny grey workers, being bone builders, have carried on regardless: they "
     "are laying fresh off-white bricks onto the walls in the cramped space, which only narrows it further, "
     "one of them wedged sideways between two blocks with a trowel. The drips fall faster."),
    ("3:51", "skull", "next", "grey", "",
     "Same framing. The walls have closed in until they touch the workers' shoulders; the gap is a slot, and "
     "the red nerve river is squeezed to a thin line with small ripples where it forces through. The workers "
     "are turned sideways, hard hats scraping bone, one holding a lantern up at the ceiling where the "
     "stalactite shapes now meet the floor. The rope bridge has been pinched into a knot."),
    ("3:51", "nerves", "scene", "grey", "",
     "Inside the skull tunnel, camera at floor level beside the pinch point. A thick muted-red cable, the "
     "nerve, runs along the tunnel floor and is pinched flat under a massive off-white bone beam that has come "
     "down across it; tiny black spark shapes and three rough impact lines jump from the crushed section. Two "
     "tiny grey workers in hard hats strain under the beam's end with a crowbar and their backs, boots "
     "slipping on the wet floor, faces screwed up. Beyond them the tunnel continues with lanterns on hooks, a "
     "wheelbarrow of bone bricks, the sagging rope bridge and the red cable carrying on into the dark."),
    ("3:51", "hearing", "scene", "ym", "",
     "A small kitchen in the afternoon, camera at table height across the table. The Yellow Man sits with a "
     "mug and a newspaper with no text, one hand cupped behind his ear, brow line lifted, looking the wrong "
     "way toward the window. On the wall behind him an old golden-yellow telephone with a coiled cord is "
     "ringing, the receiver jiggling on its cradle with two motion lines and a fan of flat black sound lines "
     "filling the wall around it. A cat on top of the fridge has flattened its ears. A kettle on the stove, a "
     "calendar with no writing, a window onto a back garden with a washing line."),
    # 4:02  The same biological dial that protects one part of the body can create pressure somewhere else.
    ("4:02", "", "lead", "ym", "",
     "Back in the bone control room. The brass dial is now centered and two pipes lead away from it: one to "
     "the left ends at a glowing off-white bone in a display case; one to the right hisses into a skull-shaped "
     "tank with a muted-red pressure gauge in the red zone. The Yellow Man stands between them, hand on the "
     "dial, looking at the gauge."),
    ("4:02", "protects", "next", "ym", "",
     "Camera pushed in 20% on the left half of the console. The left pipe has begun to glow with a pale "
     "off-white line along its length and the bone in the display case is brighter, its glass catching a flat "
     "highlight; a small round gauge on the case now has its needle resting squarely in a green band. The "
     "Yellow Man has turned his head to the left to look at it, hand still on the dial, brow line eased by a "
     "fraction."),
    ("4:02", "pressure", "next", "ym", "",
     "Camera swung to the right half of the console. The right pipe has bulged like a swallowed egg and two "
     "rivets have popped off it, drawn in mid-air with short motion lines; the skull-shaped tank's muted-red "
     "gauge needle has pushed past the end of its red band and bent against the stop, and a thin jet of steam "
     "escapes from a seam. The Yellow Man has snatched his hand off the dial and winces, one eye shut, "
     "shoulders up."),
    # 4:10  But this family gave medicine something far more valuable than a superhero story.
    ("4:10", "", "lead", "both", "",
     "A bright hospital lobby with tall windows, potted trees, a reception desk. The Yellow Man and two yellow "
     "relatives hand a small plain off-white box to two grey researchers in coats; a golden-yellow glow "
     "escapes under the lid. Grey patients on benches, a coffee kiosk, a wall clock."),
    ("4:10", "valuable", "next", "both", "",
     "Same framing. One grey researcher has lifted the lid off the box and holds up a small glass tube of "
     "golden-yellow liquid to the light, the glow now on their face and coat; the other researcher has both "
     "hands pressed to their cheeks. The Yellow Man and his two relatives have shuffled half a step back and "
     "look at their shoes, the smaller relative peeking. Every grey patient on the benches has turned to look "
     "at the tube."),
    ("4:10", "superhero", "scene", "grey", "",
     "Camera low beside a wire wastepaper bin on a laboratory floor, the bin filling the left foreground. A "
     "comic book whose cover shows a grey cartoon superhero in a cape, drawn as flat shapes with no lettering, "
     "is dropping into the bin with two motion lines, a grey researcher's hand still open above it at the top "
     "of the frame. Behind, a lab bench runs away in perspective with a microscope, racks of small tubes, a "
     "notebook with no writing, and a second grey researcher at the far end bent over an instrument. Bundled "
     "cables, a fridge with a glass door, a window onto a campus lawn."),
    # 4:17  It revealed a control switch.
    ("4:17", "", "lead", "both", "",
     "A laboratory basement: pipes, cables in bundles, steam, a caged bulb. A wall-sized off-white electrical "
     "switch plate with a single black toggle, currently down, fills the back wall. The Yellow Man stands "
     "small at its base; two grey scientists carry a tall ladder toward it. A third watches from a mezzanine."),
    ("4:17", "switch", "next", "both", "",
     "Same extreme low angle. The ladder now leans against the switch plate and the Yellow Man has climbed it "
     "and thrown the giant black toggle up with both arms, motion lines along its arc; a flat off-white glow "
     "floods out from the plate over the pipes and cables, and every caged bulb in the basement has come on. "
     "The two scientists at the foot of the ladder shield their eyes; the third on the mezzanine has stood up."),
    # 4:20  Understanding this signaling helped researchers pursue treatments that encourage bone formation in people with osteoporosis.
    ("4:20", "", "lead", "both", "",
     "A clinic treatment room. A grey elderly patient sits on a bed while a grey nurse gives an injection. On "
     "the wall a poster shows a bone: left half thin and full of holes, right half thick and solid. Through "
     "the window behind them the Yellow Man walks past in the corridor, glancing in. Cabinets, a scale, a "
     "plant."),
    ("4:20", "researchers", "next", "both", "",
     "Same framing through the corridor window. Two grey researchers in white coats have entered the corridor "
     "behind the Yellow Man, walking briskly with clipboards, one pointing through the window at the bone "
     "poster. The Yellow Man has flattened himself against the corridor wall to let them pass, hands raised "
     "out of the way. Inside the room the nurse has withdrawn the syringe and presses a small cotton pad to "
     "the patient's arm; the patient smiles."),
    ("4:20", "bone", "scene", "grey", "",
     "Camera low on a dark navy backdrop with the flat silhouette of a city skyline along the bottom edge and "
     "a pale moon. A single enormous off-white bone stands upright in the centre like a tower under "
     "construction, its shaft wrapped in dark-brown scaffolding with ladders and planks, lit by a flat wedge "
     "of spotlight from a lamp on the ground at the left. Tiny grey workers in hard hats on the planks bolt "
     "fresh off-white beams onto the bone with spanners, one hauling a beam up on a rope, another studying a "
     "plan with no writing. A crane hook hangs from above; a wheelbarrow and a stack of beams sit at the base "
     "casting long flat shadows."),
    ("4:20", "osteoporosis", "scene", "both", "",
     "A park path in autumn, camera at knee height looking along the path as it curves between benches. A grey "
     "elderly person with a cane walks slowly toward the camera, and through their coat the hip and thigh bone "
     "are drawn as a faint off-white lace full of holes, thin as a doily. The Yellow Man walks beside them "
     "offering a crooked arm with a small careful smile. Fallen leaves in fire orange and brown, a lamppost, a "
     "pond with ducks, bare trees against a pale sky; a grey jogger passes in the background."),
    # 4:28  A mutation found in a tiny family pointed toward a way to strengthen the bones of millions.
    ("4:28", "", "lead", "both", "",
     "A city plaza seen straight down from a rooftop. The Yellow Man is a small yellow figure at one edge; "
     "from him three thin off-white rays spread across a plaza packed with grey people, fountains, cafe tables "
     "and buses. In the grey people nearest the rays, off-white bone lines glow inside their arms and legs."),
    ("4:28", "tiny", "next", "both", "",
     "Camera pushed in 40% toward the Yellow Man's edge of the plaza. Two small yellow relatives have stepped "
     "up beside him, the three of them a tight little group against the kerb no bigger than the cafe tables; "
     "the three off-white rays now clearly start at their feet. Grey people at the nearest tables have turned "
     "their heads toward the group."),
    ("4:28", "strengthen", "next", "both", "",
     "Same framing. The three rays have lengthened right across the plaza to the far buildings, and every grey "
     "person they cross now has glowing off-white bone lines inside their arms and legs. The grey people are "
     "standing straighter: an old man's cane has been dropped on the flagstones, a woman has let go of a "
     "railing, a boy has picked up a large box. The buses and fountains are unchanged."),
    # 4:35  And this is going to become a pattern.
    ("4:35", "", "lead", "ym", "",
     "An architect's studio at night: a drafting table, rolled plans, a window onto lit towers. A muted-blue "
     "blueprint of the human body is spread on the table. The Yellow Man leans over it with a desk lamp, "
     "lighting a circle around the skeleton drawing. Pencils, a coffee, a cat asleep on a stool."),
    # 4:38  The rare person isn't merely an exception to human biology.
    ("4:38", "", "lead", "both", "",
     "A school gym set up for a class photo: rows of grey students on bleachers, a grey photographer behind a "
     "camera on a tripod. The Yellow Man steps down off the bleachers toward the camera, calm, while everyone "
     "else holds the pose. Banners with no text, a basketball hoop, high windows."),
    ("4:38", "exception", "next", "both", "",
     "Same framing. The Yellow Man has walked past the tripod and is now large in the right foreground, calm, "
     "eyes ahead, one hand in his pocket. Behind him every grey student on the bleachers still holds the pose, "
     "but one in the front row has broken it to point at him with an open mouth; the photographer has lifted "
     "their head from the camera and stares after him."),
    # 4:43  Sometimes they're the person who shows us how the system works.
    ("4:43", "", "lead", "ym", "",
     "Inside a clock tower: enormous gears and a pendulum fill a dusty room, pigeons on the beams. The Yellow "
     "Man holds up a lantern with a golden-yellow flame, and in its circle of light the gear teeth are visible "
     "turning. A ladder, a rope, the back of the clock face glowing pale."),
    ("4:43", "system", "next", "ym", "",
     "Same low angle. The Yellow Man has raised the lantern high above his head and its circle of light has "
     "widened to take in the whole gear train: a chain of six great wheels, the escapement, the pendulum rod "
     "and the shaft running up to the pale clock face, all now visible and turning together with small motion "
     "lines at their teeth. His face is lit from above, mouth a small open circle of quiet wonder. The pigeons "
     "on the beam have shuffled away from the light."),
    # 4:47  The next group may have revealed something even more tempting.
    ("4:47", "", "lead", "both", "",
     "A grand theatre, camera from the stalls. A tall muted-red curtain fills the stage with a strip of "
     "golden-yellow light spilling from beneath it across the boards. The Yellow Man sits alone in the front "
     "row leaning forward. A grey usher with a torch stands at the aisle. Gilt boxes, a chandelier."),
    ("4:47", "revealed", "next", "both", "",
     "Camera pushed in 20% on the curtain. The two halves of the muted-red curtain have parted by a hand's "
     "width in the centre, and a tall thin strip of golden-yellow light now runs from the boards to the top of "
     "the proscenium with the edge of a stage prop just visible inside it. The Yellow Man has risen halfway "
     "off his seat, hands on the seat-back in front. The usher's torch has swung toward the stage."),
    # 4:52  How to buy back years of waking life.
    ("4:52", "", "lead", "both", "BUY BACK YEARS",
     "A grand railway station concourse under an arched glass roof. A huge off-white clock face hangs over the "
     "platforms. The Yellow Man stands on a tall ladder gripping the minute hand with both hands and dragging "
     "it backward, motion lines along the arc. Below, grey commuters stop and stare up; a grey guard waves his "
     "arms. Trains, departure boards with no text, pigeons."),
    # 4:56  You know the person who says, I only need four hours of sleep while holding their third coffee and forgetting why they walked into the room?
    ("4:56", "", "lead", "both", "",
     "An office kitchen, camera at counter height. A grey coworker stands at the coffee machine with heavy "
     "bags under their eyes, a full mug in hand and two empty ones beside them, staring blankly at the "
     "microwave with a small black question mark above their head. The Yellow Man leans in the doorway "
     "watching. Sticky notes on the fridge, a sad plant, a window onto a car park."),
    ("4:56", "four", "next", "both", "",
     "Same framing. The grey coworker has turned to face the Yellow Man and holds up four fingers of their "
     "free hand, the mug tilting in the other, eyes rimmed in muted red with the lids drooping, the black "
     "question mark still hanging above their head. The Yellow Man's brow line has lifted one notch."),
    ("4:56", "third", "next", "both", "",
     "Camera pushed in 40% on the counter beside the coffee machine. The two empty mugs stand there with brown "
     "rings inside them and the third, full, is held in the coworker's hand at the edge of the frame; a fourth "
     "brown ring stains the counter where a mug used to be. The machine's small light glows. Sticky notes on "
     "the fridge edge, a sugar bowl, the microwave door's flat reflection."),
    ("4:56", "walked", "scene", "both", "",
     "Camera in the corridor at eye level, looking past the Yellow Man's shoulder toward the break-room "
     "doorway. The grey coworker stands frozen exactly on the threshold, mug in hand, mouth a small flat line, "
     "eyes unfocused, a black question mark above their head, one foot still lifted mid-step. Beyond them the "
     "break room shows the fridge with its sticky notes, the microwave, a round wall clock with hands at ten "
     "past ten, the sad plant. The Yellow Man leans against the corridor wall with folded arms, watching, brow "
     "flat. A grey colleague further down the corridor carries a box of files."),
    # 5:06  Yeah, that person probably needs more sleep.
    ("5:06", "", "lead", "both", "",
     "Same office kitchen. The grey coworker has fallen asleep standing up against the counter, eyes closed, "
     "while the coffee machine overflows their mug in a brown stream across the counter and onto the floor. "
     "The Yellow Man reaches past them to press the off button."),
    ("5:06", "more", "next", "both", "",
     "Camera pushed in 15%. A small round snore bubble has formed at the coworker's nose and their head has "
     "tipped further back against the cabinet. The mug in their hand has tilted and pours its own brown stream "
     "onto their shoes to join the puddle. The Yellow Man's finger is on the off button and the machine's "
     "light has gone dark."),
    # 5:10  For most people, cutting sleep comes with a bill.
    ("5:10", "", "lead", "grey", "",
     "A roadside diner at night, camera from the doorway. A grey customer is asleep face-down on the counter "
     "beside a plate. From the cash register a long off-white receipt covered in grey scribble lines unspools "
     "along the counter, down onto the floor, out through the door and past the camera. A grey waitress with a "
     "coffee pot watches it go. Neon shapes, stools, rain on the window."),
    ("5:10", "cutting", "next", "grey", "",
     "Same ground-level angle. The waitress has slid the plate aside and pushed the head of the receipt right "
     "up against the sleeping customer, whose hand now rests on it; the roll has slipped off the counter's "
     "edge and spilled down in a loose coil onto the floor, adding a fresh loop that rushes toward the lens. "
     "The coffee pot in her other hand has tilted and drips. The customer has not moved."),
    # 5:14  Attention gets worse, mood becomes less stable, reaction time slows, and you can feel adapted while your performance quietly says otherwise.
    ("5:14", "", "lead", "grey", "",
     "A workstation in an open office. A grey worker gives the camera a confident thumbs up with a flat smile "
     "and dark bags under their eyes. Behind them their monitor shows a thick black line plunging off a chart, "
     "a plant has fallen over, and coffee rings cover the desk. Colleagues in the background glance over."),
    ("5:14", "mood", "next", "grey", "",
     "Same choker framing. The worker's flat smile has cracked: one corner of the mouth has dropped, the left "
     "eye has narrowed to a twitching slit with two tiny motion lines at its corner, and the thumb has drooped "
     "a few degrees. Behind, the chart line on the monitor has dropped another step, and a colleague has "
     "leaned in a little closer."),
    ("5:14", "reaction", "scene", "grey", "",
     "A city crosswalk, camera low at kerb height from across the street. The grey worker with the bags under "
     "their eyes stands frozen at the kerb, briefcase in hand, staring at the pedestrian signal, which shows a "
     "flat green walking figure; the road in front of them is empty. A grey driver in a muted-blue car stopped "
     "at the crossing, waiting for them, leans on the horn with a fan of flat black sound lines. Other grey "
     "pedestrians have long since crossed and stand on the far pavement looking back. Shopfronts, a bus stop, "
     "a pigeon on the kerb, telephone wires."),
    ("5:14", "adapted", "next", "grey", "",
     "Same framing. The worker has turned to the camera and gives a thumbs up with a wide flat grin, hair now "
     "sticking straight up in three tufts, still standing on the kerb. The pedestrian signal has changed to a "
     "flat muted-red standing figure. The driver has thrown both hands up off the wheel; a second car has "
     "stopped behind."),
    ("5:14", "otherwise", "scene", "grey", "",
     "An office meeting room, camera at eye level from the doorway. The grey worker stands in front of a "
     "wall-sized chart giving a thumbs up and a flat grin, bags under the eyes; the chart is a plain off-white "
     "board with a single thick black line that climbs briefly and then dives to the bottom corner, with no "
     "labels or numbers. Behind them a grey manager in a navy jacket stands with folded arms and a lowered "
     "brow, holding a pointer. A long table with grey coworkers, coffee cups, a projector on the ceiling, a "
     "window onto a car park."),
    # 5:26  But a tiny number of people appear to be genuinely different.
    ("5:26", "", "lead", "both", "",
     "An airport departure gate at 5am, camera down the row of seats. Grey travelers slump asleep in every "
     "chair, heads back, one on their suitcase. In the middle the Yellow Man sits upright reading a paperback, "
     "fresh and calm, no coffee. Through the glass a plane at the jet bridge, tarmac lights, a pale horizon."),
    ("5:26", "different", "next", "both", "",
     "Camera pushed in 30% on the Yellow Man's seat. He has turned a page of the paperback and sits with the "
     "same easy posture, eyes clear, mouth flat and content. Through the glass behind him a slice of pale sun "
     "has risen over the tarmac and lays a flat wedge of light across his row. The sleepers on either side "
     "have slumped further, one head now resting on his shoulder; he has not noticed."),
    # 5:31  Researchers call them natural short sleepers.
    ("5:31", "", "lead", "both", "",
     "A sleep research lab: a bed in a glass-walled room, electrodes on the Yellow Man's head as he sits up "
     "reading a book, awake and content. On the other side of the glass two grey scientists yawn over monitors "
     "and coffee. A clock reads 4:00. Cables, a whiteboard with no writing, a dim corridor."),
    ("5:31", "short", "next", "both", "",
     "Same framing through the glass. One scientist has straightened and points a pen at the Yellow Man "
     "through the window, mouth open mid-sentence, while the other yawns wider. The Yellow Man has looked up "
     "from his book and gives them a small two-finger wave. The clock's hands have moved on five minutes."),
    # 5:35  They naturally sleep for roughly four to six hours, wake without much effort, and function well without spending the weekend recovering.
    ("5:35", "", "lead", "ym", "",
     "A small apartment at sunrise, camera from the bedroom door. The Yellow Man is mid-jumping-jack by the "
     "window, arms up, both feet off the floor, motion lines. On the bedside table a grey alarm clock sits "
     "with its cord unplugged and trailing to the floor. The bed is already made. Rooftops and a pale sun "
     "outside."),
    ("5:35", "four", "scene", "ym", "",
     "The Yellow Man's bedroom before dawn, camera at floor level beside the bed with the bedside table in the "
     "near foreground. A small round grey alarm clock on the table shows four o'clock by its hands, hour hand "
     "at four and minute hand straight up, its cord plugged into the wall socket behind. The bed is so neatly "
     "made that the blanket lies smooth and tucked with only the Yellow Man's head on the pillow, eyes closed, "
     "mouth flat. A pair of dark grey slippers sits side by side on the rug, toes aligned. The curtains are "
     "drawn and dark; a bookshelf, a jacket on a chair, the door ajar to a dark hall."),
    ("5:35", "wake", "next", "ym", "",
     "Same floor-level framing. The Yellow Man has thrown back the blanket and swung his legs out of the bed "
     "in one movement, feet landing exactly in the slippers, arms stretched high with three small spring lines "
     "around him, eyes open and clear, mouth flat and content. The clock's hands have not moved and it has not "
     "rung. A first grey line of light shows at the curtain's edge."),
    ("5:35", "function", "scene", "ym", "",
     "A bright kitchen at dawn, camera at counter height across the chopping board. The Yellow Man chops a row "
     "of carrots and a green pepper with a steady knife, eyes half closed in contentment, a single black "
     "musical note shape floating from his pursed mouth. The kettle on the stove steams; a cat on the "
     "windowsill watches the knife; through the window a pale orange sunrise over rooftops with one lit "
     "window. A frying pan, a bowl of eggs, a radio, a calendar with no writing, a chair with a folded "
     "newspaper."),
    ("5:35", "weekend", "scene", "both", "",
     "A suburban street on a Saturday morning, camera at the height of a garden fence looking down the row of "
     "front lawns. In every yard a grey neighbour is asleep: one in a lawn chair with a newspaper over their "
     "face, one in a hammock between two trees, one face-down on a picnic blanket, one slumped against a "
     "mailbox with the garden hose still running. In the nearest yard the Yellow Man pushes a muted-red "
     "lawnmower in a neat stripe, motion lines behind the wheels, a black note shape at his mouth, entirely "
     "awake. Parked cars, a sprinkler arc, a dog watching from a porch, a pale sun."),
    # 5:46  In one family studied by scientists, the pattern was linked to a mutation in a gene known as DEC2.
    ("5:46", "", "lead", "both", "",
     "A backyard at 4:00 under string lights and a crescent moon. Three generations of the yellow family sit "
     "around a picnic table playing cards, all wide awake: grandparents with off-white hair, parents, kids, "
     "all with the same shaggy hairstyle. Over the fence a grey neighbour in pajamas peeks out, baffled. Lawn "
     "chairs, a kettle, a sleeping dog."),
    ("5:46", "scientists", "next", "both", "",
     "Same high angle. Two grey scientists in white coats have appeared at the fence beside the neighbour, one "
     "on tiptoe with a clipboard, the other holding up a small torch, both peering at the card game. The grey "
     "neighbour has shifted along the fence to make room. At the table the family plays on, one grandparent "
     "fanning cards, the small child reaching for a biscuit."),
    ("5:46", "linked", "next", "both", "",
     "Camera pushed in 30% toward the fence. The scientist with the clipboard has lifted it and turned it "
     "toward the table so it fills the lower right of the frame: on it a hand-drawn family tree of stick "
     "figures in three rows joined by lines, with a golden-yellow dot on the chest of five of them. The second "
     "scientist points from the dots to the people at the table. The neighbour has leaned over to look too."),
    ("5:46", "DEC2", "hook", "", "DEC2",
     "One grandparent has slapped a winning card on the table and the whole family leans in. The grey "
     "neighbour has climbed one rung higher on the fence."),
    # 5:56  Natural short sleep isn't one magic switch.
    ("5:56", "", "lead", "ym", "",
     "An old power station switch room: walls of identical grey switches, brass fittings, a caged lamp. One "
     "large switch at eye level has a huge muted-red X taped across it. The Yellow Man stands in front of it, "
     "hand raised toward the toggle and stopped short. His shadow is a flat dark shape on the floor."),
    ("5:56", "magic", "next", "ym", "",
     "Same framing. The Yellow Man has flipped the switch after all: the toggle points up beneath the taped "
     "red X, his hand still on it, and a single small grey puff of smoke hangs above the switch with two short "
     "motion lines. Nothing else has happened: every other switch, lamp and pipe in the room is exactly as "
     "before. His mouth has gone flat and his brow line has dropped to deadpan."),
    # 6:00  Sleep's controlled by multiple systems, and rare variants may alter different parts of that machinery.
    ("6:00", "", "lead", "ym", "",
     "The same switch room from a high corner, a maze of levers, dials and pipes receding into gloom. Far down "
     "one row a single lever is golden yellow. The Yellow Man, small, walks toward it between the rows with a "
     "lantern."),
    ("6:00", "multiple", "next", "ym", "",
     "Camera pushed in 30% along the row the Yellow Man is walking. Five distinct machines now stand out along "
     "it, each a different shape: a tall cylinder with a round gauge, a squat box with three small dials, a "
     "wheel valve on a pipe, a cabinet of levers, a drum with a needle gauge, every gauge pointing somewhere "
     "different. The Yellow Man has stopped at the first and holds his lantern up to its gauge. The golden "
     "lever waits further down the row."),
    ("6:00", "variants", "scene", "grey", "",
     "The same switch room, camera at eye level along a row of identical grey machines receding into gloom, "
     "each with a grey lever on its side. On the third machine the lever is golden yellow, otherwise the same "
     "shape as all the rest. A grey mechanic in overalls and a brown cap stands in front of it scratching the "
     "back of their head with one hand and holding a spanner in the other, a small black question mark above "
     "them. A toolbox open on the floor, a hanging caged lamp, pipes overhead, a clipboard on a hook."),
    ("6:00", "parts", "next", "grey", "",
     "Same framing. The mechanic has crouched and opened a panel on the front of the golden-levered machine; "
     "the panel door hangs from one hinge and inside are three gears, a drive belt and a small flywheel drawn "
     "in flat browns and greys, one gear a shade lighter than the others. The spanner lies on the floor. The "
     "mechanic's brow line has lifted."),
    # 6:08  The result looks almost unfair.
    ("6:08", "", "lead", "both", "",
     "An open-plan office at sunset, orange light across the desks. Grey coworkers slump asleep at their desks "
     "amid piles of paper. The Yellow Man stands at the end desk zipping a bag, work finished in one neat "
     "stack, glancing at the sleepers with a flat face. City towers in the windows."),
    ("6:08", "unfair", "next", "both", "",
     "Same framing. Three of the grey coworkers have woken and glare at the Yellow Man over the tops of their "
     "cubicle walls, only eyes and hair showing, brows lowered. He has the bag over his shoulder and one hand "
     "raised in a small apologetic wave, mouth flat. The neat stack on his desk is unchanged; the piles on "
     "theirs have grown."),
    # 6:11  While most of us lose a third of our lives to sleep, a natural short sleeper may gain several extra waking hours every day without appearing to pay the usual price.
    ("6:11", "", "lead", "both", "",
     "A pizza parlor counter, camera low. A large pizza on a wooden board: two thirds normal with "
     "golden-yellow cheese, one third solid dark navy. The Yellow Man has a pizza cutter set on the boundary "
     "of the navy slice. A grey pizzaiolo in a paper hat watches with folded arms. Ovens, a menu board with no "
     "text, checkered tiles."),
    ("6:11", "sleep", "next", "both", "",
     "Same low angle. The pizzaiolo has taken the cutter and sliced the navy third clean away, sliding it onto "
     "a grey plate at the edge of the counter, three small round snore bubbles rising from it. The two thirds "
     "with golden cheese remain on the board. The Yellow Man's hands are up and empty, his brow lifted."),
    ("6:11", "sleeper", "next", "both", "",
     "Same framing. A second pizza has been set on the counter beside the first, this one with golden cheese "
     "across almost all of it and only a thin navy sliver at one edge; the Yellow Man is lifting that sliver "
     "away with the cutter and holds it up between finger and thumb. The grey plate with the first pizza's "
     "navy third sits behind. The pizzaiolo stares, mouth open, arms unfolded."),
    ("6:11", "waking", "scene", "both", "",
     "The pizzeria's dining room, camera low from a booth. A big round wall clock dominates the back wall "
     "above the tiled counter; its face is divided into wedges, the wedge between the four o'clock and seven "
     "o'clock positions filled golden yellow and the rest warm grey, hands at a quarter past four and no "
     "numerals. The Yellow Man stands beneath it holding a paper coffee cup with the pizza box under his arm, "
     "looking up, mouth flat and pleased. The grey pizzaiolo watches from behind the counter; grey diners at "
     "two tables, checkered tablecloths, a ceiling fan, a window onto a dark street."),
    ("6:11", "pay", "next", "both", "",
     "Camera swung toward the door. The Yellow Man has turned from the clock and walks to the door with the "
     "box under his arm and the coffee in hand, one foot on the step, motion lines behind him. Behind the "
     "counter the pizzaiolo has pulled out the till drawer and holds it toward him, completely empty, with a "
     "raised brow. The clock and the diners are unchanged."),
    # 6:23  Save three hours a night and across one year, that's more than 45 additional waking days, not hours, days.
    ("6:23", "", "lead", "ym", "",
     "A kitchen wall in morning light, close on a large off-white calendar held by a magnet on the fridge. A "
     "block of 45 squares is filled golden yellow. The Yellow Man stands beside it capping a golden-yellow "
     "marker. Fridge magnets, a shopping list with no text, a window with a tree, a kettle steaming."),
    ("6:23", "across", "next", "ym", "",
     "Camera pushed in 30% on the calendar. The full grid is visible now: the golden block is a column three "
     "squares wide and fifteen rows tall, three golden squares in every row, marching down the page. The "
     "marker is uncapped again in the Yellow Man's hand and touches the last square. His tongue tip shows at "
     "the corner of his mouth."),
    ("6:23", "45", "hook", "", "45 DAYS",
     "The Yellow Man has stepped back to look at the yellow block, marker capped. The kettle whistles with two "
     "motion lines."),
    ("6:23", "not", "next", "ym", "",
     "Same framing. The Yellow Man has stepped forward again and uncapped the marker; two thick golden-yellow "
     "lines now run beneath the golden block, the second still being drawn with a motion line. The kettle on "
     "the stove behind him whistles harder, its steam a taller plume with three motion lines. His brow line is "
     "firm."),
    # 6:33  But here's the part every productivity channel skips.
    ("6:33", "", "lead", "both", "",
     "A small video studio: ring light, microphone on a boom, a camera on a tripod pointed at a grey presenter "
     "beside a flip chart. The chart's pages are numbered scribble lines and one page in the middle has been "
     "torn out, leaving a jagged gap. The presenter points at the next page with a flat smile. The Yellow Man "
     "stands off to the side by the tripod, watching."),
    ("6:33", "productivity", "next", "both", "",
     "Same framing. The presenter's smile has widened to show a row of flat off-white teeth and both thumbs "
     "are up. A teleprompter screen has come into view mounted below the camera lens in the foreground, its "
     "lines drawn as blank scribble strokes. The Yellow Man has folded his arms."),
    # 6:37  You can't train yourself into having this mutation.
    ("6:37", "", "lead", "both", "",
     "A gym at 5am, mirrored wall, rows of treadmills. A grey person runs on one treadmill with heavy bags "
     "under their eyes, copying poses from a poster on the wall showing a rough checklist and a tiny "
     "golden-yellow dollar sign. Beside them the Yellow Man stretches calmly. Rubber floor, dumbbells, dark "
     "windows."),
    ("6:37", "having", "next", "both", "",
     "Same reflection angle. The grey runner has collapsed face-down on the treadmill belt, which is still "
     "moving and carrying them slowly toward the back edge, limbs trailing, motion lines. Beside them the "
     "Yellow Man has moved onto the next treadmill and jogs at an easy pace, mouth flat, eyes forward. Both "
     "are doubled in the mirror. The poster is unchanged."),
    # 6:41  Sleeping four hours because your body naturally needs less is one thing.
    ("6:41", "", "lead", "ym", "",
     "The Yellow Man's bedroom at 4:00, camera at floor level. He sits on the edge of a neatly made bed tying "
     "his dark grey shoes, fresh, mouth flat and content. A round wall clock, a crescent moon in the window, a "
     "bookshelf, a jacket on a chair."),
    ("6:41", "naturally", "next", "ym", "",
     "Same floor-level angle. The Yellow Man has finished tying the second shoe and stands beside the bed "
     "mid-stretch, arms up, mouth flat and content. He has set a small grey alarm clock face-down on the "
     "bedside table with its cord unplugged and trailing to the floor, the plug in view. The wall clock and "
     "the crescent moon are unchanged."),
    # 6:47  Sleeping four hours because you copied a billionaire's morning routine means sleep deprivation with better branding.
    ("6:47", "", "lead", "both", "",
     "A boutique wellness store: pale shelves of jars and gadgets, a small grey ice-bath tub in the centre. A "
     "grey person stands exhausted beside it with heavy bags under their eyes, wearing a wide golden-yellow "
     "sash and holding a green smoothie, smile forced. The Yellow Man reads the price tag on the tub with a "
     "raised brow."),
    ("6:47", "billionaire's", "scene", "both", "",
     "A city street newsstand, camera at eye level across the counter. The focal point is a magazine propped "
     "in the centre of the rack: its cover shows a grey billionaire in a navy suit caught mid-yawn, eyes "
     "screwed shut, mouth wide, a fist in front of it, drawn as a flat picture with no lettering anywhere. "
     "Three grey people reach for copies at once, one of them the exhausted person in the wide golden-yellow "
     "sash, smoothie still in hand. The Yellow Man stands at the end of the rack with a raised brow. Rows of "
     "other magazines with blank covers, a grey vendor in a cap, a coffee cart, taxis and a bus, a striped "
     "awning."),
    ("6:47", "deprivation", "next", "both", "",
     "Same framing. The sash-wearer has bought the magazine and holds it under one arm, and has begun to sway "
     "on the spot, one knee bent, eyelids at half mast, the bags under their eyes drawn heavier, the smoothie "
     "tilting. The Yellow Man has stepped over and lifts the end of the golden sash between finger and thumb "
     "to read the small blank label sewn to it, brow line up. The vendor counts coins."),
    # 6:55  There's no simple at-home test.
    ("6:55", "", "lead", "both", "",
     "A pharmacy aisle in perspective, shelves of small boxes. The Yellow Man holds one open box, completely "
     "empty inside, a black question mark floating above it. A grey pharmacist in a white coat at the far "
     "counter shrugs. Fluorescent panels, a blood pressure machine, a queue."),
    # 6:58  Caffeine and stress can hide tiredness, and insufficient sleep doesn't always announce its effects clearly.
    ("6:58", "", "lead", "grey", "",
     "A café by a rainy window. A grey customer holds a huge off-white coffee cup up in front of their face so "
     "only tired eyes with dark bags show above the rim. Steam curls up. Other grey customers on laptops, a "
     "pastry case, a barista, rain streaks on the glass."),
    ("6:58", "hide", "next", "grey", "",
     "Same choker framing. The huge cup has been lowered to the table and the customer's whole face shows: a "
     "wide forced flat smile under the same tired eyes with dark bags, eyelids drooping, one brow lifted with "
     "effort. Steam still curls from the cup. The rain on the glass behind has thickened into longer streaks."),
    ("6:58", "insufficient", "scene", "ym", "",
     "Inside a car, camera from the passenger seat looking across the dashboard. The Yellow Man's golden hands "
     "rest on the wheel at ten and two and he looks ahead, mouth flat, calm. The dashboard's round fuel gauge "
     "is the focal point: its needle rests a quarter of the way along the arc from the empty end, a small flat "
     "pump symbol at the low end, no lettering; the warning lamp beside it is dark. Through the windshield a "
     "straight two-lane road runs to the horizon between flat fields under a clear sky, a distant grey truck, "
     "telephone poles. A coffee in the cup holder, a folded map with no writing on the seat, a tree-shaped air "
     "freshener."),
    ("6:58", "announce", "next", "ym", "",
     "Camera pushed in 60% on the fuel gauge. The needle has slipped below the quarter mark, a hair closer to "
     "empty, and the small round warning lamp beside it remains dark and unlit. The Yellow Man's hand at the "
     "edge of the frame has not moved; his eyes are still on the road. The pump symbol and the flat reflection "
     "of the road in the dial glass are unchanged."),
    # 7:06  True natural short sleepers tend to show a lifelong pattern.
    ("7:06", "", "lead", "ym", "",
     "A long gallery corridor lined with portraits, camera looking down its length. The paintings show the "
     "Yellow Man at every age from baby to old man with off-white hair, all with the same shaggy hairstyle and "
     "all wide awake. A grey curator with a clipboard stands at the far end. Parquet floor, a skylight."),
    ("7:06", "tend", "next", "ym", "",
     "Camera moved 30% along the corridor and turned toward the left wall, so the nearest three portraits fill "
     "the frame in a steep receding row: a toddler, a schoolboy and a young man, each with the same shaggy "
     "hair and wide open eyes, each in an identical gilt frame. The grey curator has started walking toward "
     "the camera with the clipboard. Parquet, skylight light in flat panels."),
    ("7:06", "lifelong", "next", "ym", "",
     "Camera swung back to the corridor's full length, now from the far end beside the curator, looking back "
     "down the whole row. The portraits run from a baby in a cot at the near end to an old man with off-white "
     "hair at the far end, every one wide awake with the same tiny pupils; the old man's portrait has a small "
     "bedside clock painted beside him with the hands at four. The curator holds up the clipboard to compare. "
     "A grey visitor has entered at the far end."),
    # 7:12  They sleep less even when given the chance to sleep longer, don't need heroic alarms or recovery days, and often have relatives who do the same.
    ("7:12", "", "lead", "ym", "",
     "A family kitchen at 4:00, warm lamp light, camera across the table. The Yellow Man, his father with "
     "off-white shaggy hair, and a small yellow child sit with mugs, all wide awake, playing a card game. A "
     "kettle on the stove, a radio, a cat on the windowsill, a crescent moon outside, a round wall clock."),
    ("7:12", "chance", "scene", "ym", "",
     "A hotel room in darkness, camera from the foot of the bed. Heavy dark-navy blackout curtains are fully "
     "drawn across the wall behind the bed with not a line of light showing. The Yellow Man sits up against "
     "the pillows reading a paperback by the single warm cone of a bedside lamp, eyes clear, mouth flat, "
     "entirely awake. On the bedside table a folding travel clock's hands stand at four o'clock. A wheeled "
     "suitcase open on a rack, a room-service tray with a dome and a cold coffee on the desk, a folded card "
     "with no writing, a jacket over a chair, the bathroom door ajar with a strip of light."),
    ("7:12", "heroic", "scene", "grey", "",
     "A grey person's bedroom in the morning, camera low beside the bedside table so the table fills the "
     "foreground. On it, crowded edge to edge, stand five alarm clocks of different shapes: a twin-bell brass "
     "one, a boxy one, a round one, a tall one, a tiny one, all with their hands at seven, and beside them a "
     "muted-red air horn on a stand pointed at the pillow. The grey person is deep asleep face-down under a "
     "rumpled blanket, one arm hanging to the floor, a snore bubble at their nose. Morning light in flat "
     "stripes through a blind, clothes on a chair, a poster with no text, and beyond the window a narrow yard "
     "and the wall of the next house."),
    ("7:12", "relatives", "next", "both", "",
     "Camera swung to the window over the sleeper's bed, the air horn and the tallest alarm clock now in the "
     "near foreground. The blind has been drawn up, and across the narrow yard the lit kitchen window of the "
     "next house has come into view: the Yellow Man's grandmother with off-white shaggy hair pours coffee from "
     "a pot for a small yellow child at the table, both wide awake and mid-conversation, a cat on the sill "
     "between them. The grey sleeper has not moved; the snore bubble has grown."),
    # 7:23  The dream isn't to teach everyone to ignore sleep.
    ("7:23", "", "lead", "grey", "",
     "A crowded subway car at rush hour, camera down the aisle. Every grey passenger is yawning, eyes closed, "
     "mouths open, swaying with the motion. On the wall a poster of an alarm clock has a huge muted-red X "
     "through it. Straps, a route map with no text, the tunnel rushing past the windows."),
    # 7:27  It's to understand what these rare bodies are doing during five hours that the rest of us need eight to accomplish.
    ("7:27", "", "lead", "both", "",
     "The sleep lab at night. The Yellow Man lies asleep, wires from his head to a bank of monitors. Two grey "
     "scientists lean toward the main screen, where a wavy line suddenly becomes a dense golden-yellow zigzag. "
     "One scientist has knocked over a coffee. A wall clock, a dim corridor beyond the glass."),
    ("7:27", "five", "scene", "both", "",
     "A corridor wall of the sleep lab, camera at eye level facing the wall. A huge round wall clock the "
     "height of a person hangs there, its face divided into two wedges: from the twelve o'clock position round "
     "to five o'clock the face is filled golden yellow, and from five round to eight it is warm grey; the rest "
     "is off-white and the hands point at five, no numerals. The Yellow Man stands beneath it on the left "
     "holding a paper cup of water, fresh, mouth flat; on the right a grey scientist in a coat holds a "
     "clipboard and yawns with eyes shut. A trolley of wires, a fire extinguisher, a notice board with blank "
     "pinned sheets, and behind them the glass wall of the sleep room with its bed empty."),
    ("7:27", "eight", "next", "both", "",
     "Same framing. The grey wedge from five to eight has been outlined with a thick black ring so it stands "
     "out from the face, and the hands have swung round to eight. The scientist has fallen asleep standing up, "
     "leaning on the clipboard against the wall, mouth open, a snore bubble at the nose. The Yellow Man has "
     "turned his head to look at them, cup halfway to his mouth."),
    # 7:34  But at least a short sleeper can live normally without ever discovering their mutation.
    ("7:34", "", "lead", "both", "",
     "A sunny street market mid-morning. The Yellow Man strolls along with a brown grocery bag, relaxed, mouth "
     "flat, unaware. All around him grey people doze: on benches, against a lamppost, a vendor asleep on their "
     "crates. Awnings, bicycles, a fountain."),
    ("7:34", "normally", "next", "both", "",
     "Same framing. The Yellow Man has stopped at a bread stall and holds out a coin to the grey baker, who is "
     "asleep with their cheek on a loaf; a paper bag with two baguettes is already tucked under his arm beside "
     "the grocery bag. He waits with the coin held out, mouth flat, patient. At the neighbouring stalls the "
     "other vendors doze on their crates; the fountain and the bicycles are unchanged."),
    ("7:34", "discovering", "scene", "ym", "",
     "A front path in afternoon sun, camera low beside a grey mailbox on a post at the gate, its open flap in "
     "the near foreground. Inside it a single golden-yellow envelope with a black wax-seal shape lies "
     "unopened, a cobweb strung across the mouth of the box with a small grey spider at its centre and a dry "
     "leaf caught in it. Behind, the path runs up to the Yellow Man's small house with its muted-blue door, "
     "and he is walking up the path away from the camera with his grocery bag, key already in hand, without a "
     "glance at the box. A hedge, a bicycle against the wall, a cat on the step, neighbouring rooftops."),
    # 7:42  The owner of the next trait can't afford that uncertainty, because if they ever need blood, almost the entire human population's incompatible.
    ("7:42", "", "lead", "both", "",
     "A hospital room, camera from the foot of the bed. The Yellow Man lies propped up looking worried toward "
     "a tall grey blood-bank fridge with its door open: rows of muted-red bags, every one marked with a thick "
     "black X. A grey nurse stands between them with palms up in a shrug. Monitors, a window onto a car park "
     "at dusk."),
    ("7:42", "afford", "next", "both", "",
     "Same framing from the foot of the bed. The grey nurse has pulled one muted-red bag from the fridge and "
     "holds it up toward the Yellow Man, and it is drawn completely flat and empty, its black X sagging with "
     "the plastic. The Yellow Man's eyes have gone wide, pupils tiny, and both hands have gripped the edge of "
     "the blanket. The fridge door still stands open behind them, the rest of the X-marked bags in their rows."),
    ("7:42", "blood", "scene", "grey", "",
     "A hospital blood-bank fridge, camera at shoulder height straight in front of its open glass door, which "
     "swings toward the lens. Inside, wire shelves recede in perspective packed with muted-red bags, each "
     "marked with a thick black X, hanging in neat rows under a flat cold off-white strip light. A grey "
     "nurse's hand and coat sleeve hold the door's edge from the right; the rest of the nurse is cut off by "
     "the frame. In the foreground a steel trolley carries an empty tray and a clipboard with no writing. "
     "Beyond the fridge a tiled corridor, a wall clock and a fire extinguisher. There is not a single golden "
     "label anywhere in the fridge."),
    ("7:42", "entire", "scene", "ym", "",
     "A globe seen from space, camera wide, against a dark navy backdrop with a scatter of tiny off-white star "
     "dots and the edge of a grey moon in the top corner. The continents are forest green and the seas muted "
     "blue, and every landmass is crowded with tiny grey people standing shoulder to shoulder, each with a "
     "small muted-red X on the chest, so dense that the coastlines are made of them. Near the equator, on a "
     "small patch of green, one tiny Yellow Man stands on his own inside a clear ring of empty ground the grey "
     "figures have left around him, looking up at the camera with a flat mouth. A tiny grey satellite drifts "
     "past the globe's rim."),
    ("7:42", "incompatible", "next", "ym", "",
     "Camera pushed in 40% on the globe so the Yellow Man's patch of green sits centre frame. The grey figures "
     "nearest him have turned to face him, and the muted-red X on every chest has grown larger and thicker. "
     "The empty ring of ground around him has widened; he has folded his arms and his brow line has dropped. "
     "The stars and the moon's edge remain at the corners of the frame."),
    # 7:53  Imagine carrying blood so medically valuable that it may be frozen for years, transported across borders, and reserved for a person you've never met.
    ("7:53", "", "lead", "grey", "",
     "An airport cargo apron at night, jet engines and a fuel truck behind. A grey courier in a heavy coat "
     "carries a small grey insulated case toward the camera, lid open, revealing a single muted-red blood bag "
     "with a golden-yellow label, frost marks around it. Runway lights recede, a grey pilot watches from the "
     "stairs."),
    ("7:53", "valuable", "next", "grey", "",
     "Same low angle from the tarmac. The courier has tilted the case forward toward the lens, and a flat "
     "golden-yellow glow now spills out of it over the frost marks and lights the underside of the courier's "
     "jaw and the rim of the lid. The courier's eyes have dropped to the bag; the pilot on the stairs has "
     "straightened up to see. Engines, fuel truck and runway lights are unchanged."),
    ("7:53", "frozen", "scene", "grey", "",
     "A freezer vault deep in a blood bank, camera low in the doorway looking down a narrow aisle between "
     "steel shelving that recedes into flat pale fog. Every surface carries thick off-white frost drawn as "
     "jagged flat shapes; icicles hang from the shelf edges and from the ceiling pipes. The shelves hold rows "
     "of dull grey bags stiff with cold, and on one shelf at the midpoint, level with the camera, a single bag "
     "with a golden-yellow label glows against the frost with a small flat halo around it. A grey technician "
     "in a brown parka with the hood up stands beside it holding a clipboard in mittens, breath drawn as a "
     "small off-white puff. A wall thermometer with no numbers, a heavy steel door with a wheel, a coiled hose "
     "in the foreground."),
    ("7:53", "borders", "next", "grey", "",
     "Camera swung to the far end of the vault aisle, where the steel door now stands open on a small border "
     "post: a striped barrier arm across the doorway and a booth with a grey guard in a peaked cap. The "
     "technician has handed the golden-labeled bag into the grey courier's insulated case, and the courier "
     "walks out under the raised barrier, coat collar up. The guard in the booth and a second guard by the arm "
     "have snapped to attention and salute. Frost, icicles and the shelves of grey bags remain along the aisle "
     "behind them."),
    ("7:53", "person", "scene", "grey", "",
     "A hospital room in another country, camera from the doorway. A grey stranger lies in a bed near the "
     "window, eyes open and patient, hands folded on the blanket, a drip stand beside the bed with nothing "
     "hanging from it. An empty visitor's chair faces the bed with a coat over its back. Through the tall "
     "window a different city: domed roofs, a slender tower, palm trees along a river, a pale evening sky in "
     "flat orange. A wall clock, a jug of water, a small plant on the sill. Nothing in the room is golden yet."),
    # 8:05  Now imagine being in an accident and learning that none of the blood in the nearest hospital can safely be given back to you.
    ("8:05", "", "lead", "both", "",
     "A long hospital corridor in perspective. The Yellow Man lies on a gurney pushed fast by a grey nurse, "
     "motion lines behind the wheels. They pass a glass-fronted wall of muted-red blood bags, every bag marked "
     "with a thick black X. His eyes are fixed on the wall. Doors, a floor stripe, a distant exit sign shape."),
    ("8:05", "learning", "next", "both", "",
     "Same low tracking angle beside the wheels, but the gurney has stopped with a short skid line. A grey "
     "doctor in a white coat has stepped out of a door on the right holding a clipboard and is shaking their "
     "head, two short motion arcs beside it, mouth a flat line. The nurse has thrown up one hand. The Yellow "
     "Man has lifted his head off the pillow to look at the doctor. The glass wall of X-marked bags stretches "
     "on behind."),
    ("8:05", "hospital", "scene", "ym", "",
     "The hospital's glass-fronted blood wall, camera straight on so the glass fills the frame like a shop "
     "window. Behind the glass, shelves of muted-red bags recede in rows, every one marked with a thick black "
     "X, lit by a flat cold off-white strip light. Reflected in the glass as a flat pale shape, the Yellow Man "
     "lies on his gurney in the corridor behind the camera, head turned toward the wall, brow line raised; the "
     "reflection of a grey nurse's hands grips the gurney rail. A floor stripe, a fire extinguisher and a "
     "doorway reflect faintly beside him. A small grey handle and lock on the glass door, and a taped paper "
     "notice with no writing."),
    ("8:05", "back", "next", "both", "",
     "Camera swung round to the gurney itself, low and close, the X-marked glass wall now running along the "
     "top edge of the frame. The Yellow Man lies flat, eyes fixed on the ceiling tiles, mouth a small flat "
     "line, hands folded on his chest. The grey nurse pushes from behind, leaning into it, and the gurney "
     "rolls on with fresh motion lines at the wheels. Ceiling lights pass overhead as a row of flat "
     "rectangles."),
    # 8:14  That's the reality of golden blood called Rh null.
    ("8:14", "", "lead", "ym", "",
     "A blood-bank vault: steel walls, rows of ordinary muted-red bags in shelves receding into shadow. In the "
     "centre, a single bag with a golden-yellow label sits inside a glass case under a spotlight. The Yellow "
     "Man stands close to the glass, hands behind his back. A grey technician in the doorway holds a "
     "clipboard."),
    ("8:14", "Rh", "hook", "", "RH NULL",
     "Camera pushed in 10% on the case. A single drop has formed at the bag's tube. The Yellow Man's eyes "
     "follow it; the technician has stepped into the room."),
    # 8:19  Your red blood cells have tiny markers on them called antigens.
    ("8:19", "", "lead", "grey", "",
     "Inside a blood vessel imagined as a highway tunnel, camera at road level. Muted-red cells shaped like "
     "round cars roll toward a toll booth, each carrying several small dark-grey flags on short poles. A grey "
     "guard in a brown cap leans out of the booth with a clipboard. Tunnel lights recede, an overhead sign "
     "with no text."),
    ("8:19", "markers", "next", "grey", "",
     "Camera pushed in 30% on the lane in front of the toll booth. The first red cell has rolled level with "
     "the booth window, and its small dark-grey flags have lifted and flutter as it moves, three short motion "
     "lines behind it. The guard has leaned further out with the clipboard and follows the flags with their "
     "eyes. The cells behind have closed up into a line; tunnel lights recede."),
    # 8:24  Your immune system uses these markers to recognize your own blood.
    ("8:24", "", "lead", "grey", "",
     "Close on the toll booth. The grey guard holds a small grey ID card up beside a red cell's flags, "
     "comparing them, one brow raised. Behind, a queue of red cells waits with tiny impatient faces. Booth "
     "window, a mug, a barrier arm."),
    ("8:24", "recognize", "next", "grey", "",
     "Same framing on the booth window. The guard has slid the ID card into a pocket and brought a rubber "
     "stamp down onto the top of the red cell, leaving a small flat dark-grey stamp mark with two impact "
     "lines. The guard nods with a closed contented mouth; the barrier arm has begun to rise. The cell's tiny "
     "face has relaxed into a flat smile, and the queue behind edges forward."),
    # 8:29  If you get a blood transfusion with the wrong markers, your body will attack it.
    ("8:29", "", "lead", "grey", "",
     "Further down the tunnel. A cell painted muted blue with the wrong flags has been stopped, and four grey "
     "guards charge it with raised batons, motion lines behind them, its flags flying off. Red cells swerve "
     "around with motion lines. A flat red warning light spins on the ceiling."),
    ("8:29", "wrong", "next", "grey", "",
     "Same dutch tilt. The lead guard has halted mid-charge, baton lowered, and holds a flashlight whose flat "
     "pale beam lands on one of the blue cell's remaining flags, a flag of a pointed shape unlike the rounded "
     "flags on every red cell. The three guards behind have stopped short in a pile-up. The blue cell's tiny "
     "eyes have gone wide in the beam. The red warning light still spins on the ceiling."),
    ("8:29", "attack", "next", "grey", "",
     "Same angle. The flashlight has been dropped and all four guards charge again with batons raised, long "
     "motion lines behind them. The blue cell has spun round and flees down the tunnel with its last flags "
     "streaming and a flat dust puff behind it. The red cells have pulled in tight against the tunnel walls to "
     "let the chase through."),
    # 8:34  Most people have at least some markers from the Rh family.
    ("8:34", "", "lead", "grey", "",
     "A row of five red cells lined up at the barrier, each carrying at least one dark-grey flag of the same "
     "rounded shape among their others. The guard waves them through with one arm; the barrier rises. Tunnel, "
     "lights, cones."),
    ("8:34", "Rh", "next", "grey", "",
     "Camera pushed in 50% on the five cells' flags. Every cell carries one dark-grey flag of the same rounded "
     "shape, each with a small off-white dot at its centre, and they now line up in a neat row across the "
     "frame. The guard's arm still waves them on at the edge of the frame; the barrier is up. Cones and tunnel "
     "lights behind."),
    # 8:39  If you're Rh positive, you have a specific marker called D.
    ("8:39", "", "lead", "grey", "",
     "One large red cell at the booth carries a big dark-grey flag bearing a single black letter D. The guard "
     "points at it and nods. A green flat light shape glows above the barrier. Cells queue behind."),
    ("8:39", "specific", "next", "grey", "",
     "Same macro framing on the D flag. The guard's fingertip has come down and tapped the flag so that it "
     "ripples with two small curved motion lines and the black D bends with the cloth. The large red cell "
     "beneath has a small proud smile. The green light shape above the barrier is brighter; a cell behind "
     "peers round to see what is so special."),
    # 8:45  If you're Rh negative, you lack it.
    ("8:45", "", "lead", "grey", "",
     "One large red cell carries several flags, but one pole stands bare. The guard points at the empty pole "
     "and shrugs slightly, half-raising the barrier. Tunnel lights, a wet road reflection as a flat shape."),
    # 8:49  A Rh null is completely different.
    ("8:49", "", "lead", "grey", "",
     "A completely smooth red cell with no flags at all, drawn with a golden-yellow outline instead of black, "
     "rolls up to the booth. The grey guard stares, clipboard lowered, shoulders raised. Cells behind crane to "
     "look. Tunnel, signs with no text."),
    ("8:49", "completely", "next", "grey", "",
     "Same two-shot. The guard's jaw has dropped further, mouth a tall black oval, and the brown cap has "
     "tipped forward over one eye. The clipboard has slipped and hangs from one finger. The smooth "
     "golden-outlined cell sits exactly where it was, tiny flat mouth, waiting politely. The cells behind have "
     "leaned further out of line to look."),
    # 8:52  People with this blood type have zero Rh markers.
    ("8:52", "", "lead", "grey", "",
     "The guard has stepped out of the booth and walks all the way around the smooth golden-outlined cell, "
     "holding up a closed fist, counting nothing. A large black zero is drawn on the clipboard. A second guard "
     "scratches their head."),
    ("8:52", "zero", "next", "grey", "",
     "Same high angle. The guard has stopped circling and holds up a hand with finger and thumb joined in a "
     "ring toward the second guard, the other hand pointing at the smooth cell. The clipboard with its black "
     "zero now rests on top of the cell. The second guard's hand has moved from their head to their mouth. The "
     "cell's surface remains blank, not one flag."),
    # 8:56  Their blood cells are totally blank in the Rh system.
    ("8:56", "", "lead", "grey", "",
     "Extreme close-up: the golden-outlined cell fills the frame, perfectly smooth. The guard's magnifying "
     "glass and one huge wide eye enter from the right edge. Tunnel lights reflect as small flat shapes on the "
     "cell."),
    ("8:56", "blank", "next", "grey", "",
     "Same extreme macro. The magnifying glass has moved to the centre of the frame over the cell, and inside "
     "its lens the surface is drawn even larger and just as smooth, not a single pole or seam. The huge eye "
     "behind the glass has narrowed, pupil shrunk to a dot. The tunnel lights' flat reflections have slid "
     "along the golden outline."),
    # 9:00  Because it's so rare and valuable for saving lives, it's often called golden blood.
    ("9:00", "", "lead", "", "",
     "The blood-bank vault, camera low. The golden-labeled bag on its pedestal inside the glass case, a beam "
     "of flat golden-yellow spotlight from above, small black sparkle marks. Shelves of ordinary bags fade "
     "into shadow around it. No people."),
    ("9:00", "saving", "scene", "grey", "",
     "A hospital room at dawn, camera low beside the bed with the IV stand rising at the left edge of the "
     "frame. A muted-red bag with a golden-yellow label hangs from the stand, a thin line running down to a "
     "grey patient's arm, one golden drop drawn in the drip chamber. The patient, pale and thin against the "
     "pillow, has just opened their eyes, lids half raised, mouth a small flat line. A grey nurse stands at "
     "the foot of the bed with hands clasped, leaning in. On the floor by the wall three ordinary red bags "
     "with black X marks lie in a heap. Blinds cast flat pale stripes across the blanket; a monitor with a "
     "flat green line, a chair, a jug."),
    ("9:00", "golden", "next", "grey", "",
     "Same low angle beside the bed. A flat golden-yellow spotlight beam now falls from the ceiling straight "
     "onto the hanging bag, brighter than the dawn stripes, with small black sparkle marks around the label. "
     "The nurse has set two brass posts with a muted-red velvet rope around the base of the IV stand and "
     "stands back from it with folded hands. The patient's eyes have opened fully and turned up to the bag."),
    # 9:06  Because Rh null blood has no Rh markers, the immune systems of other people usually won't reject it.
    ("9:06", "", "lead", "grey", "",
     "The tunnel widens into a checkpoint plaza with six booths. The golden-outlined cell rolls down the "
     "centre lane while every grey guard steps back from their booth and raises an arm to wave it through. All "
     "barriers are up. Overhead lights, cones, cells watching from the side lanes."),
    ("9:06", "no", "next", "grey", "",
     "Same wide high angle over the plaza. The smooth golden-outlined cell has rolled past the six booths and "
     "is halfway to the far exit, motion lines behind it. Every grey guard's raised arm has become a stiff "
     "salute to the cap, all six in the same pose. The cells in the side lanes have raised their tiny flags to "
     "wave it off. All barriers still up."),
    ("9:06", "immune", "scene", "grey", "",
     "A long row of border gates running diagonally across the frame toward a vanishing point, camera at road "
     "level, drawn like a line of checkpoints between different countries: each booth a different colour and "
     "shape, brown, navy, forest green, muted blue, muted red, with a different roof and its own striped "
     "barrier arm. A grey guard stands at each gate in a different uniform, peaked caps, a helmet, a fur hat, "
     "a sun hat, and every single one waves the same arm in the same welcoming arc as the smooth "
     "golden-outlined cell rolls along the lane past them, its tiny face flat and unbothered. Every barrier is "
     "raised. Red cells with flags wait in side lanes at each gate with tiny envious faces. Cones, a flat wet "
     "reflection of the booths on the road, flagpoles with blank grey flags."),
    ("9:06", "won't", "next", "grey", "",
     "Same road-level angle. The smooth cell has passed the last gate and its guard has lowered the barrier "
     "arm behind it with a short downward motion arc, then turned to give the camera a thumbs up with a flat "
     "satisfied mouth. The other guards down the row have lowered their waving arms and gone back into their "
     "booths. The red cells in the side lanes have been let through their own gates and roll forward with "
     "fluttering flags."),
    # 9:15  If someone with a highly unusual, rare blood type needs a transfusion, Rh null blood can act as a universal backup when normal donor blood fails.
    ("9:15", "", "lead", "grey", "",
     "A hospital room at night. A grey patient lies pale in a bed beside a shelf of muted-red bags all marked "
     "with black X marks. Through the door a grey nurse runs in, motion lines behind, holding one blood bag "
     "with a golden-yellow label high. A monitor, a chair with a coat, a window with a moon."),
    ("9:15", "rare", "next", "grey", "",
     "Same angle from beside the bed. The nurse has stopped at the foot of the bed, the golden-labeled bag "
     "still held high in one hand, and points with the other at a chart on the wall beside the shelf: a big "
     "muted-red drop shape with a small hollow off-white ring drawn inside it, unlike the marks on any "
     "ordinary bag. The pale patient's eyes have turned to the chart. The X-marked shelf and the moon in the "
     "window are unchanged."),
    ("9:15", "transfusion", "next", "grey", "",
     "Same framing. The nurse has spun round and dashed back out through the door with the golden bag, only "
     "one heel and a cluster of motion lines left in the doorway. The chart on the wall swings on its nail. "
     "The patient has half sat up with one hand raised after the nurse, mouth open. The shelf of X-marked bags "
     "stays where it is."),
    ("9:15", "Rh", "next", "grey", "",
     "Same framing. The nurse is back through the door, wheeling an IV stand with the golden-labeled bag now "
     "hung from its hook and a clear line coiled ready, two motion lines at the stand's wheels. The patient "
     "has sunk back onto the pillow with a small relieved flat smile. The X-marked bags on the shelf sit "
     "behind, ignored."),
    ("9:15", "universal", "scene", "ym", "",
     "A hospital corridor at night, camera close on a ring of keys the Yellow Man holds up to a ceiling light, "
     "his face in three-quarter behind it, one eye narrowed through the ring. A dozen grey keys of ordinary "
     "shapes hang on the ring, and one key in the middle is golden yellow with a large round bow, drawn "
     "slightly bigger than the rest. The flat pale light makes a halo behind it. The corridor recedes past his "
     "shoulder: doors with blank name plates, a gurney against the wall, a grey nurse pushing a cart at the "
     "far end, a floor stripe. His mouth is a small flat line of consideration."),
    # 9:27  So why call it golden?
    ("9:27", "", "lead", "ym", "",
     "The blood-bank vault. The Yellow Man leans in close to the glass case, nose almost touching, a small "
     "black question mark above his head. His reflection in the glass as a flat shape. A grey technician "
     "behind him checks a list."),
    # 9:29  Not because hospitals buy it for the price of gold.
    ("9:29", "", "lead", "both", "",
     "A bank vault interior with a heavy round door open behind. On a table at left a brown sack overflowing "
     "with golden-yellow coins has a huge black X painted over it. On a table at right sits the muted-red "
     "blood bag with its golden label, untouched. The Yellow Man stands between them pointing at the bag; a "
     "grey banker in a suit looks puzzled."),
    ("9:29", "price", "next", "both", "",
     "Same symmetrical frontal angle. The grey banker has produced a golden-yellow bar from under the table "
     "and slid it across toward the Yellow Man, one hand still on it. The Yellow Man has turned his head away "
     "from it in a firm shake, two short motion arcs at his hair, his finger still pointing at the blood bag "
     "on the right. The X-marked coin sack and the heavy round door are unchanged."),
    # 9:33  The name's a metaphor for its rarity and life-saving value to patients for whom normal blood's useless.
    ("9:33", "", "lead", "grey", "",
     "The hospital room. The grey patient reaches one arm up toward the golden-labeled bag as the nurse hangs "
     "it on the IV stand. On the floor beside the bed, ordinary red bags lie discarded with black X marks. "
     "Morning light through blinds as flat stripes."),
    ("9:33", "rarity", "next", "grey", "",
     "Camera pushed in 50% on the bag hanging from the IV stand, the nurse's hand leaving the hook at the top "
     "of the frame. In the clear drip chamber below the bag a single golden-yellow drop has formed and hangs "
     "about to fall, drawn round and heavy. The patient's raised hand is now a small shape at the bottom edge "
     "of the frame. Flat blind stripes cross the bag's label."),
    ("9:33", "patients", "scene", "grey", "",
     "A long hospital ward, camera high in a corner so two rows of beds recede toward a tall window at the far "
     "end. Grey patients lie in every bed, pale, propped on pillows, each with an ordinary IV stand and a "
     "muted-red bag with a black X hanging useless beside them. At the third bed on the left a grey nurse "
     "hangs a bag with a golden-yellow label on the stand, the only golden thing in the ward, and the patient "
     "in that bed looks up at it. Every other patient has turned their head toward that bed, some sitting up, "
     "one with a hand on a neighbour's shoulder. A trolley, a folding screen on wheels, a mop bucket, morning "
     "light in flat stripes on the floor."),
    # 9:42  It's like being born with a key that opens no doors for you, but can open doors for others around you.
    ("9:42", "", "lead", "both", "",
     "A hotel corridor in perspective, patterned carpet, wall lamps. The Yellow Man stands at the middle door "
     "holding up a large golden-yellow key; his door is shut. Every other door along the corridor stands open, "
     "warm off-white light spilling out, grey guests walking in with suitcases. A grey porter pushes a cart."),
    ("9:42", "key", "next", "ym", "",
     "Camera pushed in 40% so the Yellow Man's hand and the golden key fill the foreground, the key held up "
     "nearly to the lens with its teeth sharp and clean. Behind it his face has softened into a slight flat "
     "frown as he looks at it. The hotel corridor stretches on behind him, the open doors on either side "
     "spilling light, the grey porter's cart a little closer than before."),
    ("9:42", "doors", "next", "both", "",
     "Same one-point perspective down the corridor. The Yellow Man has bent to his own door's lock and pushed "
     "the golden key in; his wrist is twisted and three small strain lines mark the effort, but the key has "
     "not turned and the door stays shut. Grey guests at the neighbouring open doors glance over. The porter's "
     "cart has stopped."),
    ("9:42", "others", "next", "both", "",
     "Same framing. The Yellow Man has stepped to the neighbouring door, turned the golden key in its lock and "
     "swung it wide: warm off-white light pours out and a stream of grey guests with suitcases hurry in past "
     "him with arms raised and flat happy mouths. He stands aside holding the door with a small polite flat "
     "smile, his own door still shut behind him. The porter applauds beside the cart."),
    # 9:51  And rare DNA doesn't only change what your body can survive.
    ("9:51", "", "lead", "both", "",
     "A city street in heavy rain drawn as straight black lines, camera low near a puddle. Grey people hunch "
     "under grey umbrellas and run for shelter. The Yellow Man walks calmly down the middle of the pavement, "
     "completely dry, no umbrella. Shop awnings, a bus, reflections as flat shapes."),
    ("9:51", "change", "next", "both", "",
     "Same ground-level angle through the puddle. A jagged off-white lightning bolt shape has split the navy "
     "sky above the rooftops and lit the wet pavement pale. The grey people have crouched lower under their "
     "umbrellas, shoulders up, eyes shut; one umbrella has blown inside out. The Yellow Man stands where he "
     "was, dry, and has tilted his head up to look at the bolt with a mild flat mouth. The bus has stopped "
     "with its lights on."),
    # 9:57  Sometimes it changes the reality your brain receives before you're even aware there's more to see.
    ("9:57", "", "lead", "ym", "",
     "A diner booth, camera from the aisle. The Yellow Man sits in profile with a coffee. A rectangular "
     "cutaway window in the side of his head shows a tiny version of the same diner, but drawn in dark navy "
     "and golden yellow instead of off-white and brown. Jukebox, a pie case, a grey waitress passing."),
    ("9:57", "reality", "next", "ym", "",
     "Camera pushed in 60% on the cutaway window in the Yellow Man's head. Inside it the tiny navy-and-golden "
     "diner has become a tiny theatre: rows of small dark seats face a pale screen on which the diner scene is "
     "now shown, and a tiny projector beam runs across as a flat pale wedge. The edge of his real eye and the "
     "rim of the coffee cup sit at the frame's edges. The jukebox glows behind in the real diner."),
    ("9:57", "aware", "next", "ym", "",
     "Same tight framing on the head window. The Yellow Man's eye at the edge of the frame has closed in a "
     "blink, drawn as a single curved line. Inside the window a small muted-red curtain has lifted halfway up "
     "over the tiny screen, its lower edge scalloped, and the tiny seats remain empty. Nothing else in the "
     "diner has moved."),
    # 10:05  Pick two red objects in the room and place them beside each other.
    ("10:05", "", "lead", "ym", "",
     "A kitchen table in morning light, camera at table level. The Yellow Man sets a second muted-red apple "
     "down beside an identical first one, hand still on it. A fruit bowl, a newspaper with no text, a window "
     "over the sink, a radio."),
    ("10:05", "place", "next", "ym", "",
     "Same table-level angle. The Yellow Man has slid the two apples together so they touch, one hand still "
     "cupped behind them, and the tip of his tongue shows at the corner of his small flat mouth in "
     "concentration. Two short motion lines trail from the moved apple. The fruit bowl, newspaper, radio and "
     "the window over the sink are unchanged."),
    # 10:11  To you, they may look identical.
    ("10:11", "", "lead", "ym", "",
     "Same kitchen table, extreme close-up. The Yellow Man's face fills the left of the frame, nose nearly "
     "touching the two apples, eyes narrowed, seeing no difference. His breath fogs nothing; the apples are "
     "identical."),
    # 10:13  To someone else, the difference might be immediate, so obvious that they can't understand how you're missing it.
    ("10:13", "", "lead", "both", "",
     "Same kitchen. A grey visitor in a coat holds up the right apple and points at it firmly with a certain "
     "flat face. The Yellow Man leans back in his chair with a small shrug, brow lowered. Coats on a hook, a "
     "door open to a hallway."),
    ("10:13", "immediate", "next", "both", "",
     "Same reverse angle from the visitor's side. The visitor has set the right apple back down on the table "
     "and tapped it with one fingertip without even looking at it, three short motion lines at the tap, eyes "
     "on the Yellow Man, mouth a certain flat line. The Yellow Man's brow line has risen and his shrug has "
     "stalled halfway."),
    ("10:13", "understand", "next", "both", "",
     "Same angle. The visitor has thrown both hands up above their head, coat sleeves fallen back, mouth a "
     "wide flat oval of disbelief. The Yellow Man has completed the shrug, palms up, brow low, mouth a tiny "
     "flat line. The two apples sit on the table between them, still identical; the door to the hallway stands "
     "open behind."),
    # 10:21  That's the strange promise of tetrachromacy.
    ("10:21", "", "lead", "both", "",
     "An optometrist's exam room. Where the eye chart should be, a huge poster of a cartoon eye fills the "
     "wall: off-white eyeball, black outline, round flat muted-blue iris. The Yellow Man sits in the exam "
     "chair with a phoropter swung aside, looking up at it. A grey optometrist in a coat holds a pointer. Lens "
     "trays, a desk lamp."),
    ("10:21", "tetrachromacy", "hook", "", "TETRACHROMACY",
     "The huge eye on the poster has shifted its pupil to look down at the Yellow Man. He has pressed back "
     "into the chair, eyes wide. The optometrist lowers the pointer."),
    # 10:25  Most humans are trichromats.
    ("10:25", "", "lead", "", "",
     "Inside the eye imagined as a small theatre: rows of dark seats, a glowing pale screen where the lens is. "
     "In the back row three cone-shaped ushers stand in a line, all warm grey, each holding a tiny torch. No "
     "people."),
    # 10:28  We usually have three types of cone photoreceptors.
    ("10:28", "", "lead", "", "",
     "Close on the three grey cone ushers in the back row, each with a thin black cable running from its base "
     "along the floor toward a door marked with a small brain-shaped sign. Seat backs, a carpet pattern."),
    ("10:28", "cone", "next", "", "",
     "Camera pushed in 30% along the floor toward the door with the brain-shaped sign. The three thin cables "
     "from the cone ushers have each taken on a colour, one muted red, one forest green, one muted blue, and "
     "have converged into a single grey junction box bolted beside the door frame. The ushers, the seat backs "
     "and the carpet pattern are unchanged."),
    # 10:33  Your brain compares their responses and constructs the enormous range of colors you experience.
    ("10:33", "", "lead", "ym", "",
     "A paint factory floor. Three grey hoppers pour into a giant off-white brain-shaped mixing vat that the "
     "Yellow Man operates from a platform with a lever. Out of the vat's far side a conveyor carries a wide "
     "band of flat color stripes in muted red, golden yellow, forest green and muted blue toward loading "
     "doors. Pipes, gauges, grey workers."),
    ("10:33", "constructs", "next", "ym", "",
     "Camera pushed in 30% on the brain-shaped vat. The Yellow Man has pulled the lever down and the three "
     "grey hoppers have tipped open, pouring three flat streams into the vat, muted red, forest green and "
     "muted blue, small splash lines at the surface. From the spout on the far side the first band of stripes "
     "has begun to spill onto the conveyor. His mouth is flat and satisfied."),
    ("10:33", "colors", "next", "ym", "",
     "Camera swung to the far end of the conveyor by the loading doors. The striped band has been chopped into "
     "hundreds of small square swatches in every flat shade the factory can make, sliding past in neat rows. "
     "The Yellow Man has climbed down from the platform and holds one swatch up to the caged light, one eye "
     "closed, inspecting it; two grey workers stack the rest into crates."),
    # 10:40  Genes for two-cone pigments sit on the X chromosome, where inherited variations can sometimes produce a fourth cone type.
    ("10:40", "", "lead", "ym", "",
     "A genetics lab at night. A large sculpture of an X-shaped chromosome in off-white stands on a plinth "
     "between benches of glassware. One arm is banded in golden yellow. The Yellow Man stands beside it "
     "looking at the band. Microscopes, a fridge with glass doors, a window onto a campus lawn."),
    ("10:40", "pigments", "next", "ym", "",
     "Camera pushed in 40% on the golden-banded arm of the chromosome sculpture. Two small round paint pots "
     "have appeared set into the band like inlaid stones, lids off, one filled flat muted red and one forest "
     "green. The Yellow Man's hand has come up to touch the rim of the nearer pot; his brow has lifted "
     "slightly."),
    ("10:40", "inherited", "scene", "both", "",
     "Camera at eye level looking down a long portrait gallery in a manor house, parquet floor, a rope on "
     "brass posts, a tall window at the far end. Every framed portrait shows a grey ancestor in old-fashioned "
     "collars and shawls, and each one holds a small off-white X shape in their lap like a family jewel; in "
     "the portrait nearest the camera the X carries a single golden-yellow band. The Yellow Man stands close "
     "to that frame with his hands behind his back, chin up, reading the painted face for a resemblance. A "
     "grey guide with an umbrella waits by the door; dust motes as small flat dots."),
    ("10:40", "fourth", "scene", "ym", "",
     "Camera low and close in the backstage of the eye theatre, looking up at a wall-mounted patch board of "
     "dark brown wood with four round sockets in a row. Three sockets already hold black plugs whose cables "
     "loop away along the floor toward the three grey cone ushers visible through a gap in the curtain. The "
     "Yellow Man's hand fills the right of the frame pushing a golden-yellow plug toward the fourth, empty "
     "socket, a hair from touching; the golden cable trails back toward a fourth cone shape half hidden under "
     "a dust sheet. Ropes, sandbags, a ladder, a caged work light."),
    # 10:50  Because women usually have two X chromosomes, this possibility occurs mainly in women.
    ("10:50", "", "lead", "grey", "",
     "The same lab. A grey woman scientist with longer shaggy dark-grey hair stands centered holding two "
     "off-white X-shaped chromosome models, one in each hand; one X has a golden-yellow band. A grey colleague "
     "at a bench turns to look. Benches recede, a whiteboard with no writing."),
    ("10:50", "two", "next", "grey", "",
     "Camera pushed in 20% on the grey woman scientist. She has raised both chromosome models up level with "
     "her face, one either side of her head like a pair of badges, and turned her eyes toward the one with the "
     "golden-yellow band. The grey colleague has stood up from the bench stool, mouth a small o. Benches and "
     "whiteboard unchanged."),
    ("10:50", "possibility", "scene", "both", "",
     "Camera at hip height side-on to a bus shelter on a grey city street, wet pavement drawn with flat "
     "reflections, shop fronts and a parked van behind. A queue of eight grey women with shaggy hair wait in "
     "profile with bags and umbrellas, all looking down the road for the bus. One woman in the middle has "
     "golden-yellow irises in her round eyes, and she alone is looking at the poster on the shelter wall, a "
     "painted bowl of fruit, with her head tilted. The Yellow Man stands at the very end of the queue leaning "
     "out to look at her, brow up. A pigeon, a bin, a bus far down the street."),
    # 10:58  Here's where the internet tends to skip an important step.
    ("10:58", "", "lead", "grey", "",
     "A busy café. A grey person sits at a laptop. Floating above the screen is a large off-white web page "
     "drawn as rough scribble lines with one paragraph torn out, leaving a jagged gap. Other grey customers, a "
     "counter, a chalkboard with no text."),
    ("10:58", "skip", "next", "grey", "",
     "Camera pushed in 30% over the grey reader's shoulder into the laptop. Their finger has flicked the "
     "trackpad, and the floating web page has streaked upward with long motion lines, its scribble lines "
     "smeared into blurred stripes; the torn gap has slid up past the top edge of the frame unread. The "
     "reader's eyes are half closed with boredom. Coffee cups and the chalkboard behind unchanged."),
    # 11:02  Possessing four-cone variants doesn't guarantee enhanced vision.
    ("11:02", "", "lead", "", "",
     "Inside the eye theatre again. Four cone ushers stand in the back row: three warm grey and one golden "
     "yellow. The yellow one has a small black question mark above it and no torch. Empty seats, a pale "
     "screen."),
    ("11:02", "guarantee", "next", "", "",
     "Same framing inside the eye theatre. The neighbouring grey usher has handed the golden-yellow usher a "
     "torch, and it now points at the pale screen like the others, but nothing comes out of it: its head is "
     "drawn solid black where the three grey torches throw pale off-white wedges of light. The black question "
     "mark still floats above the yellow usher. Seats and screen unchanged."),
    # 11:07  The extra cone must respond differently, connect usefully into the visual system, and be interpreted by the brain.
    ("11:07", "", "lead", "ym", "",
     "Backstage of the eye theatre: a wall of cables and a fuse box shaped like a brain. Three black cables "
     "from three grey cones are plugged into the box. The cable from a golden-yellow cone ends in a loose plug "
     "on the floor. The Yellow Man holds the plug, looking at the box. A ladder, a toolbox."),
    ("11:07", "differently", "next", "ym", "",
     "Camera pushed in 30% on the brain-shaped fuse box. The three plugged cables have lit along their whole "
     "length, one muted red, one forest green, one muted blue, a small flat glow line beside each. The loose "
     "cable in the Yellow Man's hand has lit too, a golden yellow none of the others carries, and he has "
     "looked down at it with his brow raised. The ladder and toolbox unchanged."),
    ("11:07", "connect", "next", "ym", "",
     "Same framing. The Yellow Man has pushed the golden-yellow plug into the one empty socket on the "
     "brain-shaped fuse box, and a small flat spark shape has jumped from the socket. The four cables now run "
     "side by side into the box. He has taken a half step back, hand still on the plug, mouth a small flat "
     "line of hope."),
    ("11:07", "interpreted", "scene", "both", "",
     "Camera low inside the projection booth at the back of the eye theatre, looking up past the projector "
     "toward the little window. A grey projectionist in a waistcoat holds a strip of film up to the lamp with "
     "both hands, squinting hard at it, nose almost touching; the small frames on the strip are golden yellow, "
     "the only bright thing in the booth. Through the window below, the pale screen and the rows of dark "
     "seats, and the four tiny cone ushers in the back row with their torches. The Yellow Man stands in the "
     "booth doorway holding the end of a black cable, waiting for a verdict. Film cans, a stool, a thermos, a "
     "brain-shaped sign on the door."),
    # 11:16  But researchers have identified rare people whose color discrimination's consistent with functional tetrachromacy.
    ("11:16", "", "lead", "both", "",
     "A vision-science lab. Two grey scientists in coats hold up a fan of small color chips, all nearly the "
     "same muted red. The Yellow Man, seated at a table, points instantly at one chip. One scientist's eyes go "
     "wide; the other writes fast. A light booth, charts, a window."),
    ("11:16", "rare", "next", "ym", "",
     "Camera pushed in 40% on the Yellow Man at the table. He has been handed a round test card divided into a "
     "dozen wedges, all drawn in nearly the same muted red, and holds it in both hands; his finger rests "
     "firmly on one wedge without hesitation, his mouth flat and casual. The two scientists' coat sleeves "
     "enter at the frame edges. Charts and the light booth behind unchanged."),
    ("11:16", "color", "next", "ym", "",
     "Camera swung to a high angle over the table. The round card has been set aside, and a heap of small "
     "muted-red chips has been sorted by the Yellow Man's hands into one long neat row from darkest to "
     "lightest, motion lines around both hands. The two grey scientists have leaned in from either side with "
     "their faces close to the row. A pencil has rolled off the table."),
    ("11:16", "functional", "next", "both", "",
     "Same high angle. Both grey scientists have snatched up clipboards and scribble with motion lines, loose "
     "sheets flying up around them, one pen dropped on the floor. The Yellow Man has sat back with his arms "
     "folded, eyes half closed, entirely unbothered. The sorted row of red chips lies untouched in the middle."),
    # 11:25  What would their world look like?
    ("11:25", "", "lead", "ym", "",
     "An art gallery, camera behind the Yellow Man. He stands before a very large blank off-white canvas on "
     "which the only thing painted is a black question mark. Other framed works along the wall, a bench, a "
     "grey visitor with an audio guide, a skylight."),
    # 11:27  We can't display it to you.
    ("11:27", "", "lead", "ym", "",
     "An electronics store: a wall of televisions of every size receding in perspective. Every screen shows "
     "the same three tall vertical bars in muted red, forest green and muted blue, plus a fourth bar that is "
     "solid black with a small off-white question mark. The Yellow Man stands small in front of the wall, seen "
     "from behind. A grey salesperson approaches."),
    # 11:30  Your screen uses three color channels, and your own visual system's still doing the viewing.
    ("11:30", "", "lead", "ym", "",
     "Close on one television screen with its three color bars and the black fourth bar. Reflected faintly in "
     "the glass as a flat shape is the outline of the Yellow Man's large round eye, watching. Bevelled frame, "
     "a price tag with no text."),
    ("11:30", "channels", "next", "ym", "",
     "Camera pushed in 50% on the television screen. The three colour bars have resolved into a grid of large "
     "flat square cells in only muted red, forest green and muted blue, repeating in strict order across the "
     "glass; the black fourth bar has become a column of empty black squares. The Yellow Man's reflected eye "
     "at the edge has grown larger, pupil tiny. The bevelled frame unchanged."),
    ("11:30", "visual", "next", "ym", "",
     "Same framing. The reflected eye in the glass has closed to a single curved line mid-blink, and a faint "
     "outline of the Yellow Man's brow and hair has become visible around it in the reflection. The grid of "
     "three-colour cells is unchanged, the black column still empty."),
    # 11:37  It's like trying to play a note through a speaker that can't produce its frequency.
    ("11:37", "", "lead", "ym", "",
     "A recording studio: mixing desk, foam-panelled walls, a glass window to a booth. A large dark-brown "
     "loudspeaker faces the room. A single black musical note has bounced off the speaker cone and hangs in "
     "the air with three rough impact lines. The Yellow Man at the desk watches with a flat mouth; a grey "
     "engineer lifts one headphone."),
    ("11:37", "speaker", "next", "both", "",
     "Camera pushed in 40% on the mixing desk. A small dark-brown desk speaker sits beside the faders, and the "
     "bounced black note has drifted down and pressed itself flat against its grille, unable to get in, two "
     "small strain lines around it. The Yellow Man's chin has come down onto his hand as he watches it; the "
     "grey engineer has lowered the headphone and leans in."),
    # 11:44  We can measure that they distinguish mixtures that look identical to other people, but we can't borrow their nervous system and see it ourselves.
    ("11:44", "", "lead", "both", "",
     "The vision lab. A grey scientist holds out two swatches drawn in the same muted red; the Yellow Man "
     "points at the left one. Between them on the table sits a small locked grey box with a keyhole and a tiny "
     "drawing of an eye on its lid. A second scientist tugs at the lid. Lab shelves behind."),
    ("11:44", "mixtures", "next", "both", "",
     "Same framing on the locked box. The grey scientist has swapped in a fresh pair of swatches, both again "
     "in the same muted red, held a little higher, and the Yellow Man's finger has already moved to the "
     "right-hand one with a short motion line. The second scientist still tugs at the lid of the box with the "
     "eye drawn on it."),
    ("11:44", "other", "next", "both", "",
     "Same framing. Both grey scientists have turned the two red swatches toward their own faces and shrug "
     "with palms up, brows knotted, seeing nothing. The Yellow Man waits with his hands folded on the table, "
     "mouth flat. The locked box between them has not opened."),
    ("11:44", "borrow", "next", "both", "",
     "Same framing. The second scientist has reached across the table with both hands toward the Yellow Man's "
     "head as if to lift it off and take it away. He has leaned back hard in his chair, eyes wide, one hand up "
     "flat between them, chair legs tipping. The locked box and the two red swatches sit untouched on the "
     "table."),
    # 11:54  Color feels as though it exists directly on objects.
    ("11:54", "", "lead", "", "",
     "A kitchen counter, close. A large muted-red apple sits in a bowl. Its color is drawn as a flat red "
     "sticker peeling up at one corner, revealing plain off-white apple underneath. A knife, a chopping board, "
     "a window. No people."),
    ("11:54", "directly", "next", "", "",
     "Camera pushed in 30% on the apple. The flat red sticker has peeled back further and now curls off half "
     "the apple like a page, the bare patch underneath plain off-white with a black outline and a small stem "
     "shadow. The knife, chopping board and window unchanged. No people."),
    # 11:58  The apple's red, the sky's blue, but colors and experience your brain constructs from the wavelengths your receptors can detect.
    ("11:58", "", "lead", "ym", "",
     "An artist's studio. On a huge canvas at left, an apple: right half solid muted red, left half only a "
     "black outline with bare canvas inside. A black paintbrush with a red tip paints the boundary, and its "
     "long handle leads back to a small off-white brain drawn inside the Yellow Man's head in profile at "
     "right. Paint pots, an easel, north light."),
    ("11:58", "sky's", "next", "ym", "",
     "Same framing in the studio. Above the half-painted apple a single broad muted-blue stroke has appeared "
     "across the canvas where a sky would be, the brush tip now blue and caught mid-stroke with one motion "
     "line; the long handle still leads back to the small brain inside the Yellow Man's head. The apple is "
     "unchanged, half red and half bare outline."),
    ("11:58", "constructs", "scene", "both", "",
     "Camera at eye level inside the Yellow Man's head drawn as a cross-section workshop: the ceiling is the "
     "underside of his golden-orange hair, the left wall is the back of his round eye, a wide black funnel set "
     "into it. Thin black wavy lines arrive through the funnel and drop into a trough, where a crew of four "
     "tiny grey workers in overalls shovel them into a large round mixing tub and stir with paddles; the tub "
     "is the brightest object in the room, its rim golden yellow. From the tub a grey worker carries a full "
     "bucket toward a small canvas at the back. Ladders, buckets, a coil of cable leading off toward a "
     "brain-shaped door."),
    ("11:58", "receptors", "next", "grey", "",
     "Camera pushed in 40% on the black funnel in the eye wall. Two wavy lines of different widths have "
     "arrived at the funnel mouth and slide down it into the trough, but a third, much wider wave has struck "
     "the rim and bounced off with three flat impact lines, going nowhere. The nearest grey worker has looked "
     "up from the shovel. The mixing tub's golden rim is just visible at the frame edge."),
    # 12:09  Change the receptors, and you may change the world.
    ("12:09", "", "lead", "ym", "",
     "A hillside landscape split down the middle by a thick black line, camera wide. The left half is forest "
     "green meadow, off-white sun, a farmhouse and a cow. The right half is the identical scene in dark navy "
     "with a golden-yellow sun and off-white farmhouse. The Yellow Man stands exactly on the line, one foot in "
     "each half, looking left and right."),
    ("12:09", "change the world", "next", "ym", "",
     "Same wide framing. The thick black line has vanished and the dark navy palette has swept across the "
     "whole hillside: the meadow, the farmhouse, the cow and the sky are all now navy and off-white, and one "
     "golden-yellow sun hangs over everything. The Yellow Man has spun on one heel with a ring of motion lines "
     "around him, arms out, mouth open in a small o."),
    # 12:14  Taste works similarly.
    ("12:14", "", "lead", "ym", "",
     "A dentist's office. In the chair a giant open cartoon mouth; on the huge muted-red tongue stand a row of "
     "small cone shapes like the eye's ushers, warm grey with one golden yellow. The Yellow Man in a dental "
     "coat leans in with a tiny mirror. Tray of tools, a lamp, a window."),
    # 12:16  Some people experience bitter compounds far more intensely.
    ("12:16", "", "lead", "both", "",
     "A café table by the window. Two identical off-white coffee cups. At left the Yellow Man sips calmly, "
     "eyes half closed. At right a grey person has jerked back from their cup, eyes squeezed shut, mouth "
     "puckered, tongue out, motion lines behind their head, chair tipping. A grey barista glances over."),
    # 12:20  Variants in the bitter receptor gene contribute, but genes aren't the whole story.
    ("12:20", "", "lead", "", "",
     "A jigsaw puzzle half-finished on a table, camera above. The puzzle picture is a long strip of off-white "
     "letters A C G T. One piece is missing, leaving a jigsaw-shaped gap; the missing piece lies on the "
     "tablecloth in golden yellow. A lamp, a mug, a cat's paw reaching for the piece."),
    ("12:20", "contribute", "next", "", "",
     "Same bird's-eye framing. The cat's paw has pushed the golden-yellow piece into the jigsaw gap, where it "
     "sits slightly proud of the surface, one corner not yet flat. The lamp, mug and tablecloth unchanged."),
    ("12:20", "whole", "next", "", "",
     "Camera pulled back 30% to show more of the table. Further along the strip of letters the puzzle has "
     "three more jigsaw-shaped gaps with nothing to fill them, and the cat has climbed onto the table and sits "
     "inside the largest gap, tail curled around it, looking straight up at the camera. The golden piece stays "
     "in place."),
    # 12:25  Taste, papilla density, and other factors also matter.
    ("12:25", "", "lead", "", "",
     "A biology classroom poster on a wall. Two large muted-red tongue diagrams side by side: the left covered "
     "in dozens of small round bumps, the right with only a few, a black arrow pointing at each. Desks, a "
     "globe, a window. No people."),
    ("12:25", "factors", "next", "ym", "",
     "Same frontal framing on the classroom wall. The Yellow Man has stepped in from the right and pinned a "
     "second sheet beside the two tongue diagrams: a simple drawing of a cartoon nose, a mouth, and a small "
     "round clock face with no numbers, each with a black arrow. His hand is still on the pin, his mouth flat "
     "and practical. Desks, globe and window unchanged."),
    # 12:29  To one person, black coffee's pleasantly sharp.
    ("12:29", "", "lead", "ym", "",
     "The café. Close on the Yellow Man holding an off-white cup to his lips with both hands, eyes half "
     "closed, mouth flat and content, grey steam curling. Rain on the window behind him, a pastry on a plate."),
    # 12:33  To another, it's an assault.
    ("12:33", "", "lead", "grey", "",
     "The café, wide. A giant off-white coffee cup swings in from the left like a fist and strikes a grey "
     "person who is knocked back off their chair with eyes squeezed shut and tongue out, a rough black impact "
     "burst at the contact. Other grey customers duck. Cups rattle on the counter."),
    # 12:37  The same broccoli, dark chocolate, or chili can produce a genuinely different experience.
    ("12:37", "", "lead", "both", "",
     "A dinner table under a hanging lamp. A single large plate holds a green broccoli floret, a dark-brown "
     "chocolate square and a muted-red chili. The Yellow Man leans in from the left with a pleased flat mouth; "
     "a grey guest leans in from the right with a lowered brow and small grimace. Glasses, a candle, a window "
     "with night."),
    ("12:37", "dark", "next", "both", "",
     "Same bird's-eye framing over the plate. The Yellow Man's hand has lifted the dark-brown chocolate square "
     "off the plate toward his mouth, and his mouth has curved into a small proud smile; the grey guest's brow "
     "has dropped lower and their lip has curled. The broccoli and the chili sit where they were."),
    ("12:37", "genuinely", "next", "both", "",
     "Same framing. The chili has gone from the plate: the grey guest has bitten it, eyes squeezed shut, and a "
     "flat fire-orange flame shape bursts from their mouth, their glass knocked over across the tablecloth. "
     "The Yellow Man chews the chocolate with eyes half closed and a small content smile, unbothered by the "
     "flame beside him."),
    # 12:44  We call one person picky, and another adventurous, as though it's entirely character.
    ("12:44", "", "lead", "both", "",
     "A restaurant, camera from across the room. The Yellow Man and a grey person stand side by side by the "
     "host stand. From each of their necks hangs a large blank off-white paper label on a black string like a "
     "price tag. Both look at the camera with flat mouths. Tables, a grey waiter, a specials board with no "
     "text."),
    ("12:44", "picky", "next", "both", "",
     "Same framing at the host stand. A grey waiter has set down two plates of the same dish, a muted-red "
     "chili and greens, one in front of each of them. The grey person has pushed theirs away with one flat "
     "hand and turned their chin up, blank label swinging. The Yellow Man glances sideways at the rejected "
     "plate."),
    ("12:44", "adventurous", "next", "both", "",
     "Same framing. The Yellow Man has picked the whole muted-red chili off his plate and put it in his mouth, "
     "only the green stem showing between his lips, eyes calm and half closed. The grey person has turned to "
     "stare, and the grey waiter's brow has gone up. Both labels still hang blank."),
    ("12:44", "character", "scene", "both", "",
     "Camera at rack height in a clothing shop, a long rail of grey and brown coats receding toward a mirror "
     "and a fitting-room curtain, folded sweaters on a table, a round rug. Front and centre two identical "
     "coats hang side by side, each with a large blank grey paper hang tag on black string. The Yellow Man "
     "holds one tag up between two fingers and reads nothing on it, brow lowered, the other tag swinging "
     "beside it. A grey assistant folds a sweater without looking up; a grey customer tries on a hat in the "
     "mirror. Hangers, a price gun with no label, a potted plant."),
    # 12:52  Sometimes it's hardware.
    ("12:52", "", "lead", "both", "",
     "An electronics repair shop, camera at bench level. On the workbench a huge muted-red tongue lies like a "
     "device opened for repair, a circuit-board pattern of thick black lines and small square nodes drawn on "
     "it; three nodes are golden yellow. The Yellow Man holds a screwdriver to one; a grey technician with a "
     "loupe leans in. Drawers of parts, a soldering iron, a lamp."),
    ("12:52", "hardware", "hook", "", "SOMETIMES IT'S HARDWARE",
     "The Yellow Man's screwdriver touches a yellow node and a tiny golden spark shape jumps from it. The "
     "technician has pulled back with the loupe raised."),
    # 12:55  Your senses don't give you reality exactly as it is.
    ("12:55", "", "lead", "ym", "",
     "A living room with a brown table and a green plant. The Yellow Man holds up a small off-white photograph "
     "of the same room; in the photograph the plant is muted blue and the table is navy. He looks from photo "
     "to room, brow lowered. Bookshelf, a rug, a window."),
    ("12:55", "reality", "next", "ym", "",
     "Camera pushed in 30% over the Yellow Man's shoulder. He has raised the photograph to arm's length so "
     "that it lines up exactly with the real table and plant behind it, one eye closed to compare; the "
     "muted-blue plant in the photo sits directly over the green real one, the navy table over the brown. His "
     "brow has lowered further. Bookshelf and rug unchanged."),
    # 13:00  They give you the version of reality your body's equipped to translate.
    ("13:00", "", "lead", "ym", "",
     "A hilltop at midday, camera wide. The Yellow Man stands centered wearing large round goggles with thick "
     "black rims. Through the goggle lenses the same forest-green landscape appears in dark navy with a "
     "golden-yellow sun. Sheep, a fence, a distant town."),
    ("13:00", "body's", "next", "ym", "",
     "Same wide framing on the hilltop. The Yellow Man has pushed the goggles up onto his hair, and without "
     "them the landscape in front of him is drawn in washed pale greens and warm greys with an off-white sun, "
     "sheep and fence and town all a shade duller. The two lenses above his brow still hold the dark navy "
     "field and the golden-yellow sun. His mouth has dropped open a little."),
    # 13:06  And somewhere beside you may be a person living in a slightly different world, both of you assuming the other sees and tastes exactly what you do.
    ("13:06", "", "lead", "both", "",
     "A park bench at dusk by a pond, camera facing the bench. The Yellow Man and a grey person sit side by "
     "side looking out. Above each head a large off-white thought bubble shows the same small tree and sun: in "
     "his, forest green tree and golden-yellow sun; in theirs, muted blue tree and off-white sun. Ducks, a "
     "lamppost, joggers."),
    ("13:06", "person", "next", "both", "",
     "Camera pushed in 40% on the grey person's thought bubble. Inside it the muted-blue tree and off-white "
     "sun have grown to fill the bubble, and a muted-blue bench and a dark navy pond have appeared around "
     "them, the same view as the real park but in the other palette. The grey person's calm face sits beneath "
     "it, mouth flat. The edge of the Yellow Man's bubble shows at the frame edge, still forest green and "
     "golden."),
    ("13:06", "different", "scene", "both", "",
     "Camera wide at eye level facing the pond, the whole frame split down the centre by a thick black line. "
     "The left half is the park in forest green trees, a brown bench, off-white ducks, a lamppost and a "
     "golden-yellow sun; the right half is the identical park in muted blue trees, a dark navy bench, grey "
     "ducks and an off-white sun, every prop matched to the inch. The Yellow Man sits on the left end of the "
     "bench and a grey person on the right end, the bench joining across the line, both looking out at the "
     "water with flat mouths. Two grey joggers pass, one on each side, mid-stride at the same point."),
    ("13:06", "assuming", "next", "both", "",
     "Same split framing. Both have turned their heads to smile at each other across the black line, small "
     "polite flat smiles. Above each head a thought bubble has appeared showing the same small tree and sun, "
     "and the two bubbles are exactly identical, both drawn in plain off-white with black outlines. The two "
     "park halves keep their two palettes beneath them."),
    ("13:06", "tastes", "next", "both", "",
     "Same framing. The thought bubbles have gone; a sandwich on off-white paper sits cut in two on the bench "
     "between them, and each holds a half with a bite taken out. The Yellow Man's eyes have half closed over a "
     "small content smile; the grey person's eyes have squeezed shut and their tongue is out, grimacing. The "
     "ducks on both sides have waddled closer."),
    # 13:18  At first, these people seem like biological accidents.
    ("13:18", "", "lead", "both", "",
     "A bus stop queue on a grey street, camera side-on. Nine grey people stand in profile in a neat line "
     "facing the road. In the middle the Yellow Man has turned to face the camera, worried brow line, small "
     "flat mouth, a tiny black question mark above his head. A bus approaching, shop fronts, a bin."),
    ("13:18", "accidents", "next", "both", "",
     "Same profile framing along the queue. The Yellow Man has stepped one pace forward out of the line toward "
     "the kerb, leaving a gap in the neat row, and every grey head has turned toward him at once. The tiny "
     "black question mark still hangs above him. The bus has drawn closer with two motion lines."),
    # 13:23  If this made you see the human body a little differently, subscribe.
    ("13:23", "", "lead", "ym", "",
     "The Yellow Man's living room at night. He sits on a couch pointing at a television that shows a large "
     "muted-red rounded button with a thick black outline. He looks at the camera with a flat expectant mouth. "
     "A lamp, a bowl of popcorn, the cat, the headline written inside the button on the screen."),
    ("13:23", "differently", "next", "ym", "",
     "Camera pushed in 20% on the couch. The Yellow Man has leaned forward off the cushion and raised a small "
     "grey remote toward the television, thumb resting on one button, brow up. The muted-red button on the "
     "screen is unchanged and unpressed. The cat has lifted its head from beside the popcorn bowl."),
    ("13:23", "subscribe", "hook", "", "SUBSCRIBE",
     "The button on the screen has been pressed: drawn slightly smaller and darker with three small off-white "
     "burst lines around it. The Yellow Man gives a small thumbs up; the cat looks at the TV."),
    # 13:28  Thanks for watching.
    ("13:28", "", "lead", "ym", "",
     "The Yellow Man's apartment front door from the hallway. He stands in the open doorway raising one hand "
     "in a small calm wave, mouth flat, eyes on the camera. Warm light behind him, a doormat, a coat hook, a "
     "bicycle leaning in the hall."),
    # 13:29  I'll see you in the next one.
    ("13:29", "", "lead", "ym", "",
     "The same hallway from behind the Yellow Man. He walks away toward a door at the far end that stands open "
     "on flat golden-yellow light spilling across the floorboards, glancing back over his shoulder. Framed "
     "pictures along the wall, a rug, the cat following."),
]

# Camera angle and acting direction per timestamp. Consecutive beats in one location are shot as
# zooms, reverse angles or the next second of the same scene, so the edit feels like one film.
CAMERA = {
    "0:00": "Reflection angle: shot through the mirror so we see both his real face (uneasy, brow up) and the black reflection.",
    "0:04": "Extreme low angle from the floor, worm's-eye, shelves converging overhead. His mouth is a small open o of awe.",
    "0:15": "Bird's-eye view straight down, tilt-shift feel. He is tiny and curious, head cocked.",
    "0:26": "Ground-level angle along the concrete, his face in the foreground, deadpan and unbothered, one eyebrow raised.",
    "0:30": "High angle from the ceiling corner. He is bright-eyed and quietly pleased with himself.",
    "0:37": "Eye-level two-shot across the crates. He squints hard; the vendor is smug and certain.",
    "0:46": "Low-slung tracking angle down the platform at hip height. He is absorbed in his paper; the two watchers are nosy.",
    "0:55": "Wide symmetrical frontal angle, the two men mirrored. Both look faintly bored, identical.",
    "1:01": "Full back angle from behind the bench, slow zoom out to show the sky. Quiet, contemplative.",
    "1:10": "Over-the-shoulder from behind the kneeling Yellow Man into the lens. He is fascinated, pupils tiny.",
    "1:16": "High aerial angle, deep focus, rows to a vanishing point. He is deadpan, sipping.",
    "1:19": "Oblique angle from the doorway, dutch tilt. He is suspicious, eyes narrowed at the pen.",
    "1:30": "Reverse angle from the screen looking back at him in the seats, popcorn halfway to his mouth, unimpressed.",
    "1:33": "Over-the-hip shot from behind the counter, both objects in the foreground. He is torn, brow knotted.",
    "1:39": "Eye-level three-quarter angle. He is deflated, shoulders down, the shopkeeper apologetic.",
    "1:43": "Low angle from the counter surface so the scale looms. He is wary; the merchant is sly.",
    "1:45": "Macro zoom on the tag and wrist, choker framing. His eyes at the edge of frame, worried.",
    "1:59": "Silhouette angle: the doctor dark against the blazing lightbox, brow furrowed in confusion.",
    "2:04": "Low angle beside the bed. He is puzzled and a little offended at being ignored.",
    "2:16": "Snap zoom in on the sheet, over the shoulder. The doctor winces.",
    "2:23": "Dutch tilt from across the wet road. He is faintly embarrassed, dusting himself off.",
    "2:32": "Slow dolly along the hallway, frames receding. The doctor is astonished.",
    "2:36": "High angle from the roof of the house. Grandfather serene, family bored, kid gleeful.",
    "2:39": "Underwater angle looking up. The family looks up calmly, cheeks puffed, faintly annoyed.",
    "2:43": "Knee-level angle so the dial is at eye height. He is intent, tongue-tip concentration.",
    "2:49": "Eye-level from across the street, deep focus. He is impressed, mug forgotten.",
    "2:52": "Shoulder-level tracking along the scaffold. Workers grim and busy.",
    "2:57": "Extreme low angle up at the foreman tower. The foreman barks, cheeks puffed.",
    "3:04": "POV over the driver's shoulder. The driver is calm and professional.",
    "3:07": "Same POV, next second, handheld shake. He is wide-eyed, mouth a tight line; passengers alarmed.",
    "3:12": "Hip-level angle across the playground. The kids are unimpressed.",
    "3:19": "Eye-level from the queue, rack focus from the scanner to the monitor. Guards wince; he shrugs.",
    "3:28": "Over-the-shoulder into the comic, then the real him beside it. He is smug for once.",
    "3:31": "Extreme low angle up the dinosaur leg. He winces; the guard is livid.",
    "3:34": "High angle from the back of the lecture theatre. The professor is stern.",
    "3:41": "Ground-level angle from the sawdust, the incoming ball in sharp foreground. He flinches.",
    "3:48": "Profile angle in the chair, the chart behind. He is uncomfortable, one eye closed.",
    "3:51": "Internal POV inside the skull tunnel, worm's-eye. The tiny workers are nervous.",
    "4:02": "Eye-level frontal with the two pipes symmetrical. He is grim, weighing it.",
    "4:10": "Wide group shot at eye level. Family proud and shy; researchers delighted.",
    "4:17": "Extreme low angle up at the giant switch. He is tiny and hopeful.",
    "4:20": "Shot through the corridor window, the frame within a frame. Patient relieved; he glances in curious.",
    "4:28": "Aerial angle straight down, the whole plaza. He is a dot.",
    "4:35": "High angle over the drafting table. He is absorbed, lips pressed.",
    "4:38": "Eye-level from the camera's position, so he walks toward us. He is calm and certain.",
    "4:43": "Low angle among the gears, the lantern the brightest thing. Quiet wonder.",
    "4:47": "Eye-level from the stalls, slow zoom toward the curtain. He leans in, eager.",
    "4:52": "Extreme low angle from the concourse floor up at the clock. He strains, teeth gritted; commuters gape.",
    "4:56": "Eye-level from the doorway past his shoulder. The coworker is hollow-eyed; he is skeptical.",
    "5:06": "Same angle, next second, micro zoom in. The coworker is dead asleep; he is deadpan.",
    "5:10": "Ground-level angle along the diner floor, receipt in foreground rushing at the lens. Waitress weary.",
    "5:14": "Choker frontal on the thumbs-up, background in deep focus. Forced grin.",
    "5:26": "Low-slung tracking angle down the row of seats. He is serene; the sleepers are wrecked.",
    "5:31": "Shot through the glass, reflection angle: the scientists' yawning faces faint in the glass over him. He is content.",
    "5:35": "Eye-level from the doorway, motion frozen mid-jump. He is beaming for once.",
    "5:46": "High angle over the picnic table. The family is animated; the neighbour boggles.",
    "5:56": "Frontal eye-level, dutch tilt. He is hesitant, hand hovering.",
    "6:00": "High angle from a gantry, deep focus down the rows. He is small and determined.",
    "6:08": "Eye-level from the far end of the office. He is dry, faintly guilty.",
    "6:11": "Low angle from the counter. He is decisive; the pizzaiolo is offended.",
    "6:23": "Eye-level close on the calendar, three-quarter on him. He is quietly proud.",
    "6:33": "Over-the-shoulder from behind the camera operator, frame within a frame. The presenter is glossy and false.",
    "6:37": "Reflection angle in the mirrored wall: both figures doubled. The runner is desperate; he is calm.",
    "6:41": "Floor-level angle by the bed. He is peaceful.",
    "6:47": "Eye-level two-shot. The sash-wearer is hollow; he is incredulous at the tag.",
    "6:55": "Eye-level down the aisle, slow zoom in on the empty box. He is baffled.",
    "6:58": "Choker angle on the cup and eyes. Exhausted.",
    "7:06": "Eye-level down the gallery, deep focus. Every portrait wide awake.",
    "7:12": "Eye-level across the table, warm. All three alert and cheerful.",
    "7:23": "Eye-level down the carriage aisle, dutch tilt with the sway. Everyone yawning.",
    "7:27": "High angle over the monitors, the zigzag the brightest thing. Scientists stunned.",
    "7:34": "Eye-level tracking with him through the market. He is content, others slack-jawed asleep.",
    "7:42": "Eye-level from the foot of the bed. He is scared; the nurse helpless.",
    "7:53": "Low angle from the tarmac, the case toward the lens. The courier is careful, jaw set.",
    "8:05": "Low-slung tracking angle beside the gurney wheels. He is alarmed, eyes on the wall.",
    "8:14": "Eye-level frontal through the glass case, reflection angle catching his face in the glass. Awe.",
    "8:19": "Ground-level angle at the tunnel road surface. Guard officious.",
    "8:24": "Snap zoom in on the booth window. Guard squinting.",
    "8:29": "Dutch tilt, low angle, action. Guards fierce; the blue cell terrified.",
    "8:34": "Eye-level frontal, cells in a neat line. Guard satisfied.",
    "8:39": "Macro zoom on the D flag. Guard approving.",
    "8:45": "Same framing, next second, the bare pole. Guard puzzled.",
    "8:49": "Eye-level two-shot of the guard and the smooth cell. Guard slack-jawed.",
    "8:52": "High angle looking down on the guard circling the cell. Guard bewildered, second guard amused.",
    "8:56": "Extreme macro on the cell surface, the eye at the edge. Intense scrutiny.",
    "9:00": "Low angle up at the pedestal, spotlight from above. Reverent.",
    "9:06": "Wide high angle over the checkpoint plaza. Guards respectful.",
    "9:15": "Eye-level from beside the bed, the nurse mid-stride. Patient hopeful; nurse urgent.",
    "9:27": "Reflection angle: his puzzled face in the glass over the bag.",
    "9:29": "Eye-level frontal, symmetrical. He is firm; the banker confused.",
    "9:33": "Low angle from the bedside, the bag above. Patient grateful.",
    "9:42": "Eye-level down the corridor, one-point perspective. He is shut out and sad; guests cheerful.",
    "9:51": "Ground-level angle through a puddle. He is serene; everyone else miserable.",
    "9:57": "Profile angle across the booth, then a micro zoom on the head window. He is thoughtful.",
    "10:05": "Eye-level at table height. He is careful, tongue between lips.",
    "10:11": "Crash zoom in on the same frame: his squinting face huge, apples in foreground.",
    "10:13": "Reverse angle from the visitor's side. Visitor certain; he is defeated.",
    "10:21": "Low angle from the chair up at the poster eye. He is uneasy; the optometrist enthusiastic.",
    "10:25": "Internal POV inside the eye theatre, from the screen looking back at the ushers.",
    "10:28": "Floor-level angle along the cables. Quiet.",
    "10:33": "High angle over the factory floor. He works the lever, satisfied.",
    "10:40": "Eye-level three-quarter on the sculpture. He is curious.",
    "10:50": "Eye-level frontal on the woman scientist. She is matter-of-fact; the colleague surprised.",
    "10:58": "Over-the-shoulder into the laptop. The reader is puzzled.",
    "11:02": "Internal POV inside the eye theatre, the yellow usher isolated by a slow zoom.",
    "11:07": "Low angle backstage, cables looming. He is thoughtful.",
    "11:16": "Eye-level two-shot across the table. He is instant and casual; scientists thunderstruck.",
    "11:25": "Full back angle, slow zoom toward the canvas. Stillness.",
    "11:27": "Wide reverse angle from the wall of TVs so all screens face the lens; he is a small back. Unsettled.",
    "11:30": "Macro zoom on one screen, his eye reflected. Searching.",
    "11:37": "Eye-level from the desk, the note in sharp foreground. He is amused.",
    "11:44": "Eye-level frontal on the locked box between them. Scientist frustrated; he shrugs.",
    "11:54": "Macro zoom on the peeling sticker corner. Still life.",
    "11:58": "Eye-level profile, the brush handle leading the eye. He is focused.",
    "12:09": "Wide eye-level, tilted horizon. He looks left and right, delighted.",
    "12:14": "Low angle from inside the mouth toward the dentist's light. He is professional, peering.",
    "12:16": "Eye-level two-shot. He is blissful; the other is in agony.",
    "12:20": "Bird's-eye over the puzzle. Domestic calm, the cat mischievous.",
    "12:25": "Eye-level frontal on the poster, straight and clean.",
    "12:29": "Choker on the cup and his half-closed eyes. Bliss.",
    "12:33": "Dutch tilt, the cup-fist frozen at impact. Cartoon violence, everyone ducking.",
    "12:37": "Bird's-eye over the plate, the two heads entering from the edges. Pleased versus grimace.",
    "12:44": "Eye-level frontal two-shot. Both deadpan, tags swinging.",
    "12:52": "Bench-level angle, the tongue in foreground. He is intent; the technician startled.",
    "12:55": "Over-the-shoulder into the photo, then the real room. He is suspicious.",
    "13:00": "Eye-level frontal, split-diopter feel between goggle view and the field. He is astonished.",
    "13:06": "Eye-level frontal two-shot, the bubbles symmetrical. Both content.",
    "13:18": "Profile angle side-on, the queue in one line, snap zoom on his turned face. Anxious.",
    "13:23": "Eye-level from the TV's position looking back at him on the couch. Expectant, brow up.",
    "13:28": "Eye-level from the hallway. Warm, a small genuine smile.",
    "13:29": "Full back angle down the hallway, slow zoom out. Calm, glancing back.",
}


CONTINUE = (
    "Use the attached image as the previous frame of the same hand-drawn animation. Keep the exact same "
    "character designs, colors, outline thickness, setting, camera framing and object placement unless the "
    "description says the camera has moved. This is the next moment, one beat later: "
)

CLEAN_TAIL = (
    "Keep the upper quarter of the frame relatively uncluttered (sky, ceiling or plain wall) so a headline can "
    "sit there in a later frame. No text anywhere in the image."
)

NO_TEXT = "No text anywhere in the image."


# ----------------------------------------------------------------------------- transcript

def load_transcript():
    """[(time, sentence)] in transcript order."""
    out = []
    for line in TRANSCRIPT.read_text().splitlines():
        if line.strip():
            ts, sentence = line.split("\t", 1)
            out.append((ts.strip(), sentence.strip()))
    return out


SENTENCES = load_transcript()
SENTENCE = dict(SENTENCES)
ORDER = [t for t, _ in SENTENCES]


def seconds(ts):
    m, s = ts.split(":")
    return int(m) * 60 + int(s)


def norm_token(tok):
    """'X-rays,' -> 'xrays', so transcript, trigger and Whisper spellings compare equal."""
    return re.sub(r"[^a-z0-9%']", "", tok.lower().replace("’", "'"))


def tokens(text):
    return [t for t in (norm_token(x) for x in text.split()) if t]


def trigger_index(time, trigger):
    """Index of the trigger's first word in its sentence (0 for an empty trigger); None if absent."""
    if not trigger:
        return 0
    toks, want = tokens(SENTENCE[time]), tokens(trigger)
    n = len(want)
    for k in range(len(toks) - n + 1):
        if toks[k:k + n] == want:
            return k
    return None


def estimate_start(time, trigger):
    """When the trigger is spoken, guessed from the transcript alone: the line's timestamp plus the
    trigger's share of the line's words. dna_align.py replaces this with the time heard in the audio."""
    i = ORDER.index(time)
    t0 = seconds(time)
    t1 = seconds(ORDER[i + 1]) if i + 1 < len(ORDER) else t0 + 4
    k = trigger_index(time, trigger) or 0
    return t0 + (t1 - t0) * k / max(1, len(tokens(SENTENCE[time])))


# ----------------------------------------------------------------------------- prompts

def strip_headline(scene):
    """Drop layout sentences that only make sense when a headline is present."""
    parts = re.split(r"(?<=[.!?])\s+", scene.strip())
    keep = [x for x in parts if "eadline" not in x and x.strip() != "No text."]
    return " ".join(keep)


def cast_block(cast):
    return {"ym": YELLOW_MAN, "grey": GREY_PEOPLE, "both": YELLOW_MAN + " " + GREY_PEOPLE}.get(cast, "")


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "_", text.lower().replace("%", "pct")).strip("_")
    return s or "lead"


def validate():
    """Every trigger must exist in its sentence and beats must follow the transcript order."""
    errors = []
    pos = -1
    for i, (time, trigger, kind, cast, text, scene) in enumerate(BEATS, 1):
        if time not in SENTENCE:
            errors.append(f"beat {i:03d}: no transcript line at {time}")
            continue
        if trigger_index(time, trigger) is None:
            errors.append(f'beat {i:03d}: trigger "{trigger}" is not in the {time} line: {SENTENCE[time]}')
        if ORDER.index(time) < pos:
            errors.append(f"beat {i:03d}: {time} is out of transcript order")
        pos = ORDER.index(time)
        if kind == "lead" and time not in CAMERA:
            errors.append(f"beat {i:03d}: no CAMERA direction for {time}")
        if kind == "hook" and not text:
            errors.append(f"beat {i:03d}: hook without a headline")
        if kind in ("next", "hook") and i == 1:
            errors.append("beat 001 cannot continue a previous image")
    if errors:
        raise ValueError("\n".join(errors))


def leads_into_hook(i):
    """True when beat i is in the chain of images a headline frame is generated from: the rest of its
    sentence is continuation frames ending in a hook, so its upper quarter should stay clear."""
    for time, trigger, kind, *_ in BEATS[i + 1:]:
        if time != BEATS[i][0] or kind in ("lead", "scene"):
            return False
        if kind == "hook":
            return True
    return False


def beats():
    """Expand BEATS into complete prompts: [{n, time, trigger, kind, text, name, estimate, prompt, ref?}]."""
    validate()
    out, prev = [], None
    for i, (time, trigger, kind, cast, text, scene) in enumerate(BEATS, 1):
        hook_follows = leads_into_hook(i - 1)
        label = text if kind == "hook" else trigger
        name = f"{i:03d}_{time.replace(':', '')}_{slug(label)}"
        if kind in ("lead", "scene"):
            body = scene if kind == "scene" else f"Camera and acting: {CAMERA[time]} " + strip_headline(scene)
            parts = [STYLE, cast_block(cast), "Scene: " + body]
            if text:
                parts.append(f'Text: the headline "{text}". {TYPO}')
            else:
                parts.append(CLEAN_TAIL if hook_follows else NO_TEXT)
            prompt, ref = " ".join(p for p in parts if p), None
        else:
            prompt = CONTINUE + scene.strip()
            if text:
                prompt += f' Then add the headline "{text}" in the uncluttered upper quarter of the frame. {TYPO}'
            else:
                prompt += " " + (CLEAN_TAIL if hook_follows else NO_TEXT)
            ref = prev["name"]
        b = {"n": f"{i:03d}", "time": time, "trigger": trigger, "kind": kind, "text": text or "no text",
             "name": name, "estimate": round(estimate_start(time, trigger), 2), "prompt": prompt}
        if ref:
            b["ref"] = ref
        out.append(b)
        prev = b
    return out


def marked_transcript(bs):
    """The transcript with [n] after every trigger word: 'There's a version [002] of you...'."""
    lines = []
    for time, sentence in SENTENCES:
        words = sentence.split()
        marks = {}
        for b in bs:
            if b["time"] != time:
                continue
            k = trigger_index(time, b["trigger"])
            k = k + len(tokens(b["trigger"])) - 1 if b["trigger"] else -1
            marks.setdefault(k, []).append(b["n"])
        out = [" ".join(f"[{n}]" for n in marks[-1])] if -1 in marks else []
        # map token index back to the word carrying it (words that are only punctuation carry no token)
        ti = -1
        for w in words:
            piece = w
            if norm_token(w):
                ti += 1
                if ti in marks:
                    piece += " " + " ".join(f"[{n}]" for n in marks[ti])
            out.append(piece)
        lines.append(f"{time:>5}  " + " ".join(out))
    return "\n".join(lines) + "\n"


def main():
    OUT_DIR.mkdir(exist_ok=True)
    bs = beats()
    (OUT_DIR / "dna-prompts.json").write_text(json.dumps(bs, indent=2))
    (OUT_DIR / "dna-triggers.txt").write_text(marked_transcript(bs))
    kinds = {k: sum(1 for b in bs if b["kind"] == k) for k in ("lead", "scene", "next", "hook")}
    gaps = [b["estimate"] - a["estimate"] for a, b in zip(bs, bs[1:])]
    md = ["# Rare DNA video: image prompts", "",
          f"{len(bs)} images over {len(SENTENCES)} transcript lines: {kinds['lead']} sentence scenes, "
          f"{kinds['scene']} cut-aways, {kinds['next']} continuation frames and {kinds['hook']} headline frames. "
          f"A new image about every {sum(gaps) / len(gaps):.1f} s.", "",
          "Each image cuts in on the word in brackets. Prompts marked *attach* are continuation frames: generate "
          "them FROM the image named, with that image attached, so the scene carries over and only the described "
          "change happens. Standalone prompts are complete on their own. `dna-triggers.txt` has the whole "
          "transcript with the image numbers in place; `python3 scripts/video/dna_align.py` finds the exact "
          "second each trigger is spoken.", "",
          "## Locked character", "", YELLOW_MAN, "", GREY_PEOPLE, ""]
    for time, sentence in SENTENCES:
        group = [b for b in bs if b["time"] == time]
        if not group:
            continue
        md += [f"## {time}  {sentence}", ""]
        for b in group:
            at = f'on "{b["trigger"]}"' if b["trigger"] else "at the start of the line"
            head = f"### {b['n']}  {at}"
            if b["kind"] == "lead":
                head += "  (sentence scene)"
            elif b["kind"] == "scene":
                head += "  (cut-away)"
            elif b["kind"] == "hook":
                head += f"  headline {b['text']}  (attach image {b['ref'][:3]})"
            else:
                head += f"  (attach image {b['ref'][:3]})"
            md += [head, "", "```", b["prompt"], "```", ""]
    (OUT_DIR / "dna-prompts.md").write_text("\n".join(md))
    print(f"{OUT_DIR / 'dna-prompts.md'}: {len(bs)} images, {kinds}, mean gap {sum(gaps) / len(gaps):.2f}s")


if __name__ == "__main__":
    main()
