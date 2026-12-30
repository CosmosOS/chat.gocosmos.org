#!/usr/bin/env python3
"""Builds the village page from Valour's source and the files of this directory.

    build.py <valour checkout> <out dir> [<art dir>]

The village is Valour's (github.com/Valour-Software/Valour, AGPL-3.0): a 2D
world drawn on a canvas by a script that knows nothing of Valour's servers.
It is given a scene and an object to call back, and that object is the only
thing that was Blazor. This build takes the script as published, at the commit
named below, with three changes:

  - its seven helper modules are TypeScript upstream: their types are taken
    out (Node's own stripper, which only blanks them: same lines, same code)
  - the places that name files of Valour's site
  - three things it did that showed on the page: a member on the porch of a
    house was drawn behind the house, a browser that only claims touch
    points got the joystick of a touch screen, and a click on a piece of
    furniture could mean the tree whose leaves come near it
  - seven things it does not do: a picture the atlas has frames of is drawn
    from the frame of the moment, so the fountain's water moves; trees and
    bushes lean with the wind (web/wind.js); whoever speaks in the room of a
    map without standing on it flies over it as a ghost, with what they say
    above them (web/ghosts.js); a picture sent there shows in the bubble of
    whoever sent it (web/bubbles.js); what was furnished on a map one
    does not stand on is put there too; and a click on a piece of furniture
    tells the page, which walks the member up to it and sits them down
    (web/objects.js, web/seats.js); and a parcel says whose it is, who alone
    may furnish it (web/parcels.js), and takes a house from them
    (web/houses.js); and one paints the ground and builds walls where the page
    says (web/paint.js); and one walks, and places a piece, by quarters of a
    tile, where Valour goes by whole ones, and a piece blocks its base alone
    (web/bases.js); and the page can have a whole map drawn, for the small one
    in its corner (web/minimap.js) (all in RULES)

and adds what replaces Valour around it: the page and its scripts (web/), the
scene of the bundled world (scene.py) with a quarter of parcels beside it
(quarter.py), the houses members may put there (houses.py), the forest
around it all (forest.py), the cinema (cinema.py) and the abandoned castle
(castle.py), the tileset's definitions, the
tiles the live server lets a member stand on (walk.json, for live.py), and
the name of the build (build.txt, for the pages left open: web/update.js).

The artwork is not in Valour's repository and is not Valour's to give: it
draws with two packs bought from LimeZu (Modern Interiors and Modern
Exteriors), and the page around it with a third (Modern User Interface),
which may be used in a project and not handed on. Without an art dir the
manifest is written without its picture, and the engine draws every object as
a plain shape, as it does while a picture loads; the page has plain borders.

An art dir holds the atlas packed from packs bought for this site:

    castle-atlas.png      the atlas, laid out as this commit's manifest says,
                          and under it the pictures of the forest
    castle-atlas.json     {"commit": the Valour commit it was packed for,
                           "sha256": that of the png,
                           "frames": the pictures that move, when art.py
                           put their frames in the atlas: for each, where
                           the first is, how many, how far apart (in
                           tiles) and how long each is shown (ms),
                           "forest": where each picture of the forest is,
                           "cinema": and each of the cinema's, where there
                           was room left,
                           "castle": and of the castle's, in the rows added
                           under all that and wherever there was room}
    gui/                  the frames, buttons and icons of the page, cut by
                          gui.py, and gui.json, which says what they are

It stays out of the repository. The build serves the atlas as Valour does, as
a `.vtex.bin` the engine decodes, so the readable picture is not a file of the
site.

Each rule states how many places it must change. When a newer commit no longer
matches, the build stops and nothing is written: read the place in the new
source, then fix the rule.
"""
import hashlib
import importlib.util
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile

COMMIT = "fe3d137dc421d69f2f718712e92340b6c0f0cbf5"   # 11 December 2026
HERE = pathlib.Path(__file__).resolve().parent

# scene.py, quarter.py, houses.py, sayings.py, items.py, body.py, the forest's, cinema.py, castle.py and gui.py, by their path: run with `python3 -I`, this directory is not searched
def _beside(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


scene, quarter, houses = _beside("scene"), _beside("quarter"), _beside("houses")
forest, forest_pictures = _beside("forest"), _beside("forest_pictures")
sayings, gui, items, sky, animals, body = _beside("sayings"), _beside("gui"), _beside("items"), _beside("sky"), _beside("animals"), _beside("body")
cinema, castle = _beside("cinema"), _beside("castle")

ENGINE = "Valour/Client/Components/Windows/Villages/VillageWindowComponent.razor.js"
MODULES = "Valour/Client/wwwroot/ts"
MODULE_NAMES = ("AtlasProtection", "ChatBubbles", "HandheldControls", "SpatialAudio",
                "TileRendering", "TilesetPacking", "WallRendering")
TILESET = "Valour/Client/wwwroot/tilesets/exterior-tileset-0.json"
WORLD = "Valour/Database/Seeds/Villages/default-world-v1.json"
LICENSE = "LICENSE"
# What the manifest calls its picture, on Valour's site
ATLAS = re.compile(r"/_content/Valour\.Client/media/villages/library-atlas\.vtex\.bin\?v=[0-9a-f]+")
# The atlas in the build, named from the build's root (see the third rule)
PICTURE = "media/library-atlas.vtex.bin"
PNG = bytes([137, 80, 78, 71, 13, 10, 26, 10])
# Where the page says which build it is of
BUILD_SLOT = b'data-build=""'

# name -> (pattern, replacement, places), each on the engine's script
RULES = {
    # The helper modules sit three directories up in Valour's tree, beside
    # the engine here
    "helper modules beside the engine": (
        r'from "\.\./\.\./\.\./ts/(?P<file>Village\w+\.js)"',
        r'from "./\g<file>"', 7),
    # loadTilesetsForScene: the definitions of a tileset, asked from the root
    # of Valour's site. From the engine's own address here, so the page works
    # under any path
    "address of a tileset's definitions": (
        r"fetch\(`/_content/Valour\.Client/tilesets/\$\{encodeURIComponent\(key\)\}\.json`,",
        r"fetch(new URL(`../tilesets/${encodeURIComponent(key)}.json`, import.meta.url),", 1),
    # loadTilesetsForScene: the manifest names its picture, on Valour's site
    # from the root. Here from the root of the build, one directory above the
    # engine, whatever page shows the village. host.js does the same for the
    # pictures the scene names, so both ask for one address
    "address of a tileset's picture": (
        r"(?P<parse>const parsed = await response\.json\(\);)",
        r'\g<parse> if (parsed.image) parsed.image = new URL(parsed.image, new URL("../", import.meta.url)).href;', 1),
    # drawWorldSorted: whatever stands is drawn in the order of the bottom of
    # its ground, a building included. A house with a porch has ground one
    # can stand on, and whoever stood there was drawn before the house, under
    # it. The scene says from which row a building's ground is stood on
    # (scene.py, front_row); a scene that does not is drawn as upstream
    "a building is drawn behind who stands on its ground": (
        r"sort: building\.y \+ building\.height,",
        r"sort: building.frontY ?? (building.y + building.height),", 1),
    # init and setTouchControlMode: the resting joystick is drawn on a phone,
    # or when the browser says it has touch points. LibreWolf says five on a
    # desktop, against fingerprinting, and got the joystick. The page decides
    # instead (web/host.js) and says so through `isMobile`. A real touch still
    # turns the joystick on, as upstream
    "the page says what a touch screen is, not a count of touch points": (
        r" \|\| \(navigator\.maxTouchPoints \?\? 0\) > 0", "", 2),
    # loadTilesetsForScene: what the engine keeps of a manifest. Ours may say
    # which pictures have frames in the atlas (`frames`, written below from
    # the art dir), which sway (`sway`, from SWAYING and sky.py), and which
    # give light at night (`lamps`, `panes`). Valour's has none of them:
    # nothing of its village moves, and it is always noon
    "a tileset keeps what its manifest says of pictures that move": (
        r"imageUrl: parsed\.image \?\? null,",
        "imageUrl: parsed.image ?? null, frames: parsed.frames ?? null, sway: parsed.sway ?? null,\n"
        "            lamps: parsed.lamps ?? null, panes: parsed.panes ?? null,", 1),
    # drawDecoration: an object is drawn from the rectangle of its
    # definition. One that has frames is drawn from the frame of the moment
    # instead: they lie in a row, `step` tiles apart, each shown `ms`
    "an object that has frames is drawn from the one of the moment": (
        r"(?P<bounds>const bounds = getDecorationSpriteBounds\(item, sprite, map\);\n)"
        r"(?P<draw> +ctx\.drawImage\(sprite\.image, sprite\.sx, sprite\.sy,)",
        r"\g<bounds>"
        "        const frames = state.tilesets.get(map.tilesetKey)?.frames?.[item.definitionKey];\n"
        "        if (frames) {\n"
        "            const tile = sprite.sw / sprite.tilesWide;\n"
        "            sprite.sx = (frames.x + Math.floor(performance.now() / frames.ms) % frames.count * frames.step) * tile;\n"
        "            sprite.sy = frames.y * tile;\n"
        "        }\n"
        r"\g<draw>", 1),
    # The wind is the page's (web/wind.js), which sits one directory above
    # the engine in the build
    "the engine asks the page's script for the wind": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawSwaying, wind } from "../wind.js";\n', 1),
    # drawDecoration: a picture the manifest says sways is drawn leaning, as
    # far as the wind pushes on its tile at this moment. When nothing leans,
    # drawSwaying draws nothing and the line after it runs, as upstream. No
    # wind blows in a room, nor on a map the page has drawn whole
    "a plant that sways is drawn leaning with the wind": (
        r"(?P<still> +ctx\.drawImage\(sprite\.image, sprite\.sx, sprite\.sy, sprite\.sw, sprite\.sh,\n"
        r" +bounds\.x \* px - state\.renderCameraX, bounds\.y \* px - state\.renderCameraY,\n)",
        "        const sway = state.tilesets.get(map.tilesetKey)?.sway?.[item.definitionKey];\n"
        "        if (sway && drawSwaying(ctx, sprite, bounds.x * px - state.renderCameraX, bounds.y * px - state.renderCameraY,\n"
        "            bounds.width * px, bounds.height * px, sway,\n"
        "            state.currentMapId === map.id && map.mapKind !== \"Interior\" ? wind(performance.now(), item.x, item.y) : 0)) return;\n"
        r"\g<still>", 1),
    # The sky is the page's too (web/weather.js): the hour, and the weather
    "the engine asks the page's script for the weather": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawPanes, drawSky, drawWet } from "../weather.js";\n', 1),
    # drawBuilding, and drawDecoration for the pieces one lives in: the
    # windows are lit over the picture, in its place among what stands. On the
    # map shown alone: the small one keeps its houses as by day
    "the windows of a house are lit at night": (
        r"(?P<house>        drawSpriteAtBase\(ctx, state, px, sprite, building\.x, building\.y, building\.height\);\n)",
        r"\g<house>"
        "        drawPanes(ctx, state.currentMapId === map.id ? state.tilesets.get(map.tilesetKey)?.panes?.[building.spriteKey] : null, building.id, sprite,\n"
        "            x, (building.y + building.height - sprite.tilesHigh) * px - state.renderCameraY, px, state.renderCameraX, state.renderCameraY);\n", 1),
    "so are those of a piece one lives in": (
        r"(?P<drawn>            bounds\.x \* px - state\.renderCameraX, bounds\.y \* px - state\.renderCameraY,\n"
        r"            bounds\.width \* px, bounds\.height \* px\);\n)(?P<done>        return;\n)",
        r"\g<drawn>"
        "        drawPanes(ctx, state.currentMapId === map.id ? state.tilesets.get(map.tilesetKey)?.panes?.[item.definitionKey] : null, item.id + item.x + item.y, sprite,\n"
        "            bounds.x * px - state.renderCameraX, bounds.y * px - state.renderCameraY, px, state.renderCameraX, state.renderCameraY);\n"
        r"\g<done>", 1),
    # draw: what is wet goes over the ground and under whatever stands, and
    # the light and the rain over all of it, under what is said. Neither in a
    # room, nor while one builds
    "it rains on the ground": (
        r"(?P<world>    drawWorldSorted\(ctx, map, state, px\);\n)",
        r"    drawWet(ctx, map, px, state.renderCameraX, state.renderCameraY, state.viewportWidth, state.viewportHeight, state.build.enabled, performance.now());\n"
        r"\g<world>"
        r"    drawSky(ctx, map, px, state.renderCameraX, state.renderCameraY, state.viewportWidth, state.viewportHeight,\n"
        r"        [ensureLocalPlayerPosition(state, state.currentMapId), ...state.remotes.values()].filter(Boolean),\n"
        r"        state.tilesets.get(map.tilesetKey)?.lamps, performance.now());\n", 1),
    # draw: what somebody got better at (web/body.js) is read by night too
    "a level somebody reached is over the night": (
        r"(?P<sky>        state\.tilesets\.get\(map\.tilesetKey\)\?\.lamps, performance\.now\(\)\);\n)",
        r"\g<sky>    drawRisen(ctx);\n", 1),
    # applyBuildResult: what was furnished, put on the map one stands on. In
    # Valour a page is told of its own map only. Here it is told of every map
    # (live.py), since it keeps them all: the change names the one it is of.
    # The engine then forgets where one could stand there, as upstream
    "what was furnished is put on the map it was furnished on": (
        r"(?P<undo>            restoreOptimisticTerrain\(state\);\n)            const map = getCurrentMap\(state\);\n(?P<none>            if \(!map \|\| !result\) \{)",
        r"\g<undo>            const map = result?.mapId\n"
        "                ? state.scene.maps?.find((item) => item.id === result.mapId)\n"
        "                : getCurrentMap(state);\n"
        r"\g<none>", 1),
    # findBuildObjectAt: which piece a click means, to move it or remove it.
    # Upstream it is the one drawn over the others whose picture covers the
    # tile, the empty corners of the picture included: a click on a chair
    # took away the tree whose leaves come near it. A piece that stands on
    # that very tile comes first; the leaves are still the tree's elsewhere
    "a click means the piece that stands there before one drawn over it": (
        r"(?P<sorted>    const decorations = \[\.\.\.\(map\.decorations \?\? \[\]\)\]\.sort\(\(a, b\) => "
        r"getDecorationDepth\(b, map\) - getDecorationDepth\(a, map\)\);\n)(?P<each>    for \(const item of decorations\) \{\n)",
        r"\g<sorted>"
        "    const standing = decorations.find((item) => rectContains(item, tileX, tileY));\n"
        "    if (standing) return standing;\n"
        r"\g<each>", 1),
    # The ghosts are the page's too (web/ghosts.js)
    "the engine asks the page's script for the ghosts": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawGhosts, drawHaunted, ghostAt } from "../ghosts.js";\n', 1),
    # draw: the world, then what is said. The ghosts come between the two:
    # they fly over the houses and the trees, and their bubbles are drawn
    # with the others, after them. Their pictures are loaded and kept as
    # those of the members are. They keep off the bottom of the window,
    # which the page's boxes cover: the engine measures it for its
    # joystick. With no ghost about, drawGhosts draws and asks nothing
    "ghosts are drawn over the world, under what is said": (
        r"(?P<over>    drawBuildOverlay\(ctx, map, state, px\);\n)(?P<said>    drawBubbles\(ctx, state, px\);\n)",
        r"\g<over>"
        "    drawGhosts(ctx, (address) => loadTexture(state, address), map, px, state.renderCameraX, state.renderCameraY,\n"
        "        state.viewportWidth, state.viewportHeight, () => getBottomHudInset(state), performance.now());\n"
        r"\g<said>", 1),
    # resolveBubbleAnchor: a bubble is put above its speaker, the player or
    # one of the others, and is not drawn for anyone else. A ghost is
    # someone else: the page says where it flies
    "what a ghost says is shown above it": (
        r"(?P<others>        return \{ x: remote\.renderX, y: remote\.renderY \};\n    \}\n\n)    return null;\n",
        r"\g<others>    return ghostAt(userId, state.currentMapId, performance.now());\n", 1),
    # And the pieces that answer (web/voices.js, sayings.py): their bubble is
    # over them, and drawn by the page, which draws nothing and answers null
    # for anyone else's
    "the engine asks the page's script for the pieces that speak": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawSaid, voiceAt } from "../voices.js";\n', 1),
    "what a piece says is shown above it": (
        r"(?P<ghost>    return ghostAt\(userId, state\.currentMapId, performance\.now\(\)\));\n",
        r"\g<ghost> ?? voiceAt(userId, state.currentMapId);\n", 1),
    # The lights of the club are the page's too (web/club.js)
    "the engine asks the page's script for the lights of the club": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawClubFloor, drawClubLights } from "../club.js";\n', 1),
    # draw: the floor that lights up goes over the ground and under whatever
    # stands, and the light over all of it, under what is said. On a map
    # where no music plays, both draw nothing
    "the club is lit where music plays": (
        r"(?P<world>    drawWorldSorted\(ctx, map, state, px\);\n)",
        r"    drawClubFloor(ctx, map, px, state.renderCameraX, state.renderCameraY, performance.now());\n"
        r"\g<world>"
        r"    drawClubLights(ctx, map, px, state.renderCameraX, state.renderCameraY,\n"
        r"        state.viewportWidth, state.viewportHeight,\n"
        r"        [ensureLocalPlayerPosition(state, state.currentMapId), ...state.remotes.values()].filter(Boolean), performance.now());\n", 1),
    # So is the cinema (web/cinema.js)
    "the engine asks the page's script for the cinema": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawCanopy, drawCurtain, drawHall, frameHall } from "../cinema.js";\n', 1),
    # drawBuilding: one that has frames is drawn from the one of the moment, as
    # an object is, and the canopy of the cinema says what plays
    "a building that has frames is drawn from the one of the moment": (
        r"(?P<house>        drawSpriteAtBase\(ctx, state, px, sprite, building\.x, building\.y, building\.height\);\n)",
        "        const frames = state.tilesets.get(map.tilesetKey)?.frames?.[building.spriteKey];\n"
        "        if (frames) sprite.sx = (frames.x + Math.floor(performance.now() / frames.ms) % frames.count * frames.step) * sprite.sw / sprite.tilesWide;\n"
        r"\g<house>", 1),
    "the canopy of the cinema says what plays": (
        r"(?P<panes>            x, \(building\.y \+ building\.height - sprite\.tilesHigh\) \* px - state\.renderCameraY, px, state\.renderCameraX, state\.renderCameraY\);\n)",
        r"\g<panes>"
        "        if (state.currentMapId === map.id) drawCanopy(ctx, building.spriteKey, x, (building.y + building.height - sprite.tilesHigh) * px - state.renderCameraY, px, performance.now());\n", 1),
    # drawDecoration: the curtain hangs right before the screen, behind the
    # drapes and the boards, which are pictures of their own
    "the curtain of the cinema hangs before its screen": (
        r"(?P<panes>            bounds\.x \* px - state\.renderCameraX, bounds\.y \* px - state\.renderCameraY, px, state\.renderCameraX, state\.renderCameraY\);\n)",
        r"\g<panes>"
        "        if (state.currentMapId === map.id) drawCurtain(ctx, item.definitionKey, bounds.x * px - state.renderCameraX, bounds.y * px - state.renderCameraY, px, performance.now());\n", 1),
    # draw: the dark of the hall and the light of the film go over all that
    # stands, under what is said. On any other map drawHall draws nothing
    "the cinema is dark while a film plays": (
        r"(?P<club>    drawClubLights\(ctx, map, px, state\.renderCameraX, state\.renderCameraY,\n"
        r"        state\.viewportWidth, state\.viewportHeight,\n.+?, performance\.now\(\)\);\n)",
        r"\g<club>"
        "    drawHall(ctx, map, px, state.renderCameraX, state.renderCameraY, state.viewportWidth, state.viewportHeight,\n"
        "        [{ ...ensureLocalPlayerPosition(state, state.currentMapId), userId: state.localAppearance.userId }, ...state.remotes.values()], performance.now());\n", 1),
    # The castle is the page's too (web/castle.js). drawBuilding: its door is
    # drawn over it, open to whoever comes near
    "the engine asks the page's script for the castle": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawDoor, drawMist, drawMoonlight } from "../castle.js";\n', 1),
    "the door of the castle opens to whoever comes": (
        r"(?P<canopy>        if \(state\.currentMapId === map\.id\) drawCanopy\(ctx, building\.spriteKey, .+\n)",
        r"\g<canopy>"
        "        if (state.currentMapId === map.id) drawDoor(ctx, building, state.tilesets.get(map.tilesetKey)?.frames, sprite, x,\n"
        "            (building.y + building.height - sprite.tilesHigh) * px - state.renderCameraY, px, ensureLocalPlayerPosition(state, state.currentMapId), performance.now());\n", 1),
    # draw: its mist and its moon go over the light, under what is said
    "there is mist around the castle, and the moon in it": (
        r"(?P<risen>    drawRisen\(ctx\);\n)",
        "    drawMist(ctx, map, px, state.renderCameraX, state.renderCameraY, state.viewportWidth, state.viewportHeight, state.build.enabled, performance.now());\n"
        "    drawMoonlight(ctx, map, px, state.renderCameraX, state.renderCameraY, state.viewportWidth, state.viewportHeight, performance.now());\n"
        r"\g<risen>", 1),
    # updateCamera: whoever sits in the cinema sees its screen whole
    "who sits in the cinema sees its screen": (
        r"(?P<camera>    state\.cameraX = camera\.x \+ \(state\.build\.enabled)",
        "    if (!state.build.enabled) frameHall(map, px, camera, state.viewportWidth, state.viewportHeight,\n"
        "        seatedAt(state.localAppearance.userId, map.id, player.renderX, player.renderY), player);\n"
        r"\g<camera>", 1),
    # The pictures in the bubbles are the page's too (web/bubbles.js)
    "the engine asks the page's script for the pictures in bubbles": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawPictured } from "../bubbles.js";\n', 1),
    # drawBubbles: each bubble is a text, drawn by drawBubble, which says how
    # high it was. One whose message carries a picture the page holds is
    # drawn by the page, at the same place, and says the same. For any other
    # drawPictured draws nothing and answers null, and upstream's line runs
    "a bubble shows the picture its message carries": (
        r"(?P<height>            const boxHeight = )(?P<words>drawBubble\(\n +ctx,\n +state,\n +px,\n +position\.x,\n +position\.y,\n"
        r" +bubble\.text,\n +alpha,\n +verticalOffset,\n +index === visible\.length - 1\);\n)",
        r"\g<height>drawPictured(ctx, bubble.messageId, px, (position.x + 0.5) * px - state.renderCameraX,\n"
        "                (position.y + 0.35) * px - state.renderCameraY - px * 0.42 - verticalOffset, alpha,\n"
        "                index === visible.length - 1, wrapBubbleText) ?? "
        r"\g<words>", 1),
    "and what a piece says is drawn whole": (
        r"(?P<pictured>                index === visible\.length - 1, wrapBubbleText\) \?\? )(?P<words>drawBubble\()",
        r"\g<pictured>drawSaid(ctx, userId, bubble.text, px, (position.x + 0.5) * px - state.renderCameraX,\n"
        "                (position.y + 0.35) * px - state.renderCameraY - px * 0.42 - verticalOffset, state.viewportWidth, alpha,\n"
        "                index === visible.length - 1) ?? "
        r"\g<words>", 1),
    # onClick: a click means the house it is on, or the parcel. Here it may
    # mean a piece of furniture as well, found as build mode finds it: the
    # page then says what one can do with it (web/objects.js). The place of
    # the click goes with it, on the canvas and on the map, in tiles, and how
    # large a tile is drawn
    "a click says which piece it is on": (
        r"(?P<told>        await notifySelection\(state\);\n)(?P<drawn>        draw\(state\);\n    \};\n)",
        r"\g<told>"
        "        await invokeDotNet(state, \"OnObjectSelected\", building ? null : findBuildObjectAt(state, map, tileX, tileY)?.id ?? null,\n"
        "            map.id, event.clientX - rect.left, event.clientY - rect.top, worldX / px, worldY / px, px);\n"
        r"\g<drawn>", 1),
    # setBuildMode: a piece is taken in hand by a click on it, the tool
    # chosen before. The page may hand it over instead, chosen already
    "the page can put a piece in hand": (
        r"(?P<moving>            state\.build\.movingObject = )null;(?P<next>\n            state\.build\.selectionKey = )",
        r"\g<moving>config?.moving ?? null;\g<next>", 1),
    # The runtime: a step as a key makes it, for the page to walk the member
    # up to what they clicked, where one may stand, and the player put
    # elsewhere on the map: before the door of a house built where they stood
    "the page can walk the player": (
        r"(?P<before>            \}\n        \},\n)(?P<interact>        async interact\(\) \{\n)",
        r"\g<before>"
        "        walkable(x, y) {\n"
        "            const map = getCurrentMap(state);\n"
        "            return !!map && isWalkableTile(state, map, x, y);\n"
        "        },\n"
        "        step(direction) {\n"
        "            if (state.destroyed || state.admin.enabled || state.build.enabled) return false;\n"
        "            state.lastDirectionKey = direction;\n"
        "            return queueMovement(state, direction);\n"
        "        },\n"
        "        put(x, y) {\n"
        "            teleportPlayer(ensureLocalPlayerPosition(state, state.currentMapId), x, y);\n"
        "            reportLocalPosition(state);\n"
        "            draw(state);\n"
        "        },\n"
        r"\g<interact>", 1),
    # The runtime: a map as the engine draws it, whole, with nobody on it and
    # nothing lying about, for the small one of the page (web/minimap.js). On
    # a copy of the state that has no player: the camera and the ground kept
    # for the screen stay as they are. True once the pictures are there
    "the page can have a whole map drawn": (
        r"(?P<before>            \}\n        \},\n)(?P<walkable>        walkable\(x, y\) \{\n)",
        r"\g<before>"
        "        drawWhole(ctx, mapId, px) {\n"
        "            const map = state.scene.maps.find((item) => item.id === mapId);\n"
        "            if (!map) return false;\n"
        "            const still = {\n"
        "                ...state, currentMapId: null, localPlayerByMap: new Map([[null, null]]), remotes: new Map(), selectedBuildingId: null,\n"
        "                renderCameraX: 0, renderCameraY: 0, viewportWidth: map.width * px, viewportHeight: map.height * px,\n"
        "            };\n"
        "            const drawn = !!resolveSprite(state, map, map.baseTileDefinitionKey);\n"
        "            const ground = drawn && ensureStaticLayer(still, map, px);\n"
        "            if (ground) ctx.drawImage(ground.canvas, 0, 0, map.width * px, map.height * px);\n"
        "            else drawMapBase(ctx, map, still, px);\n"
        "            drawInteriorBoundaryMask(ctx, map, still, px);\n"
        "            drawWorldSorted(ctx, map, still, px);\n"
        "            return drawn;\n"
        "        },\n"
        r"\g<walkable>", 1),
    # The forest is the page's too (web/forest.js)
    "the engine asks the page's script for the forest": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawFloor, floorSize, standing } from "../forest.js";\n', 1),
    # draw: the ground of a map is painted once, as large as it shows, unless
    # that takes too large a picture. A map with a forest is that large at
    # most zooms: its ground is painted in the artwork's own pixels, and the
    # line that puts it on the screen stretches it, as it does while one zooms
    "the ground of a map with a forest is painted once, small": (
        r"const layer = ensureStaticLayer\(state, map, px\);",
        r"const layer = ensureStaticLayer(state, map, floorSize(map, px));", 1),
    # ensureStaticLayer: the ground of the forest goes over the grass every
    # map has and under the ground laid tile by tile
    "the ground of the forest is painted over the grass": (
        r"(?P<grass>                layerCtx\.drawImage\(baseSprite\.image, baseSprite\.sx, baseSprite\.sy, baseSprite\.sw, baseSprite\.sh,\n"
        r" +x \* px, y \* px, px, px\);\n    \}\n\n)",
        r"\g<grass>    drawFloor(layerCtx, map, px, (key) => resolveStaticSprite(state, map, key, invalidate));\n\n", 1),
    # drawWorldSorted: what stands is the furniture, and the trees of the
    # forest that are near the window, past the edge of the map as well
    "the trees of the forest stand among the rest": (
        r"for \(const item of map\.decorations \?\? \[\]\) \{(?P<seen>\n        if \(!isDecorationVisible\(state, map, item, px\)\) \{)",
        r"for (const item of standing(map, state.renderCameraX / px, state.renderCameraY / px,\n"
        r"        (state.renderCameraX + state.viewportWidth) / px, (state.renderCameraY + state.viewportHeight) / px)) {\g<seen>", 1),
    # drawPlots: a parcel is a dashed line, whoever has it. Whose it is, on a
    # sign before it, is the page's to draw (web/parcels.js), under all that
    # stands
    "the engine asks the page's script for the signs of the parcels": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawParcels } from "../parcels.js";\n', 1),
    "a parcel has a sign that says whose it is": (
        r"(?P<lines>    drawPlots\(ctx, map\.plots, state\.selectedPlotId, state, px\);\n)",
        r"\g<lines>    drawParcels(ctx, map, px, state.renderCameraX, state.renderCameraY,\n"
        "        state.viewportWidth, state.viewportHeight, state.build.enabled);\n", 1),
    # isEditableBuildBounds: on a map one may edit, everywhere. Here one may
    # not on the parcel of another, which the page marks (`kept`)
    "nobody furnishes the parcel of another": (
        r"(?P<inside>        return x >= 0 && y >= 0 && x \+ width <= map\.width && y \+ height <= map\.height);\n",
        r"\g<inside>\n"
        "            && !(map.plots ?? []).some((plot) => plot.kept && rectanglesOverlap(x, y, width, height, plot.x, plot.y, plot.width, plot.height));\n", 1),
    # isValidBuildPlacement: nor puts anything on one nobody has. What was
    # left there may be taken away: that asks isEditableBuildBounds alone
    "nothing is put on a parcel nobody has": (
        r"(?P<bounds>function isValidBuildPlacement\(state, map, x, y, width, height\) \{\n    if \(!isEditableBuildBounds\(map, x, y, width, height\))\) \{\n",
        r"\g<bounds>\n"
        "        || (map.plots ?? []).some((plot) => plot.forSale && rectanglesOverlap(x, y, width, height, plot.x, plot.y, plot.width, plot.height))) {\n", 1),
    # A house is placed as a piece of furniture is, but goes on one's own
    # parcel alone, over what stands there, and is held by its middle: on the
    # parcel it stays inside it, wherever the pointer is. Where it goes and
    # whether it may is the page's to say (web/houses.js). For anything else
    # its functions answer what they were given, and null
    "the engine asks the page's script where a house goes": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { houseFits, housePlace } from "../houses.js";\n', 1),
    "a house is shown where it goes": (
        r"(?P<hover>    state\.build\.hoverY = Math\.floor\(\(event\.clientY - rect\.top \+ state\.renderCameraY\) / px\);\n)(?P<drawn>    draw\(state\);\n\}\n)",
        r"\g<hover>"
        "    ({ x: state.build.hoverX, y: state.build.hoverY } =\n"
        "        housePlace(getCurrentMap(state), state.build.definition, state.build.hoverX, state.build.hoverY));\n"
        r"\g<drawn>", 1),
    "a house is put where it is shown": (
        r"(?P<head>async function submitBuildSelection\(state, map, tileX, tileY\) \{\n    if \(state\.build\.tool === \"Pan\"\) return;\n)",
        r"\g<head>    ({ x: tileX, y: tileY } = housePlace(map, state.build.definition, tileX, tileY));\n", 1),
    "a house goes on one's own parcel, over what stands there": (
        r"(?P<head>function isValidBuildPlacement\(state, map, x, y, width, height\) \{\n)",
        r"\g<head>"
        "    const house = houseFits(map, state.build.definition, x, y, [...(state.remotes?.values() ?? [])]);\n"
        "    if (house !== null) return house;\n", 1),
    # The ground and the walls are painted in strokes, wherever one may edit
    # the map. Here a member paints their own land alone, and a manager what
    # is on no parcel: the page's to say (web/paint.js). For any other tool
    # its functions answer true, and null
    "the engine asks the page's script where one paints": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { paintAreas, paintFits } from "../paint.js";\n', 1),
    "one paints on one's own land": (
        r"(?P<head>function isValidBuildPlacement\(state, map, x, y, width, height\) \{\n)",
        r"\g<head>    if (!paintFits(map, state.build.tool, x, y)) return false;\n", 1),
    "the land one may paint is the one that shows": (
        r"    const editableAreas = (?P<areas>map\.canEdit\n        \? \[\{ x: 0, y: 0, width: map\.width, height: map\.height \}\]\n"
        r"        : \(map\.plots \?\? \[\]\)\.filter\(plot => plot\.canEdit\));\n",
        r"    const editableAreas = paintAreas(map, state.build.tool) ?? (\g<areas>);\n", 1),
    # Nobody sits in Valour's village. Who sits here, and where, is the
    # page's to say (web/seats.js)
    "the engine asks the page's script who sits": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawSeated, seatedAt } from "../seats.js";\n', 1),
    # drawWorldSorted: the others, then the player. Whoever sits is drawn on
    # the seat, before it or after it, and not on the tile they came from.
    # For anyone else drawSeated draws nothing, and upstream's lines run
    "a member who sits is drawn on the seat": (
        r"(?P<each>    for \(const remote of state\.remotes\.values\(\)\) \{\n)(?P<stands>        drawables\.push\(\{\n            sort: remote\.renderY \+ 1,\n)",
        r"\g<each>"
        "        if (drawSeated(drawables, remote.userId, state.currentMapId, remote.renderX, remote.renderY, false,\n"
        "            (x, y) => drawCharacter(ctx, state, px, x, y, remote, false),\n"
        "            (x, y) => drawCharacterName(ctx, state, px, (x + 0.5) * px - state.renderCameraX,\n"
        "                (y + 0.71) * px - state.renderCameraY, remote))) continue;\n"
        r"\g<stands>", 1),
    "the player who sits is drawn on the seat": (
        r"    if \(player\) \{\n(?P<stands>        drawables\.push\(\{\n            sort: player\.renderY \+ 1,\n)",
        "    if (player && !drawSeated(drawables, state.localAppearance.userId, state.currentMapId, player.renderX, player.renderY, player.moving,\n"
        "        (x, y) => drawCharacter(ctx, state, px, x, y, state.localAppearance, true),\n"
        "        (x, y) => drawCharacterName(ctx, state, px, (x + 0.5) * px - state.renderCameraX,\n"
        "            (y + 0.71) * px - state.renderCameraY, state.localAppearance))) {\n"
        r"\g<stands>", 1),
    # resolveBubbleAnchor: what they say is shown above the seat
    "what a seated member says is shown above the seat": (
        r"return player \? \{ x: player\.renderX, y: player\.renderY \} : null;",
        "return player ? seatedAt(localId, state.currentMapId, player.renderX, player.renderY) : null;", 1),
    "what the others say on a seat, too": (
        r"return \{ x: remote\.renderX, y: remote\.renderY \};",
        "return seatedAt(remote.userId, state.currentMapId, remote.renderX, remote.renderY);", 1),
    # Nobody carries anything in Valour's village. What lies about, and what a
    # member holds and wears, is the page's to draw (web/items.js)
    "the engine asks the page's script for what one carries": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { drawRisen, drawWorn, layThings, leastZoom, sizeOf } from "../items.js";\n', 1),
    # drawWorldSorted: what lies about is drawn among what stands, a moment
    # before whoever stands on it
    "what lies about is drawn among the rest": (
        r"(?P<sorted>    drawables\.sort\(\(a, b\) => a\.sort - b\.sort\);\n)",
        "    layThings(drawables, ctx, state.currentMapId, px, state.renderCameraX, state.renderCameraY,\n"
        "        state.viewportWidth, state.viewportHeight, player, map.mapKind !== \"Interior\");\n"
        r"\g<sorted>", 1),
    # The animals too are the page's (web/animals.js): among what stands, and
    # over all of it while they fly
    "the engine asks the page's script for the animals": (
        r'(?P<last>import \{ isCanonicalTilesetManifest \} from "\./VillageTilesetPacking\.js";\n)',
        r'\g<last>import { layAnimals } from "../animals.js";\n', 1),
    "the animals are drawn among the rest": (
        r"(?P<sorted>    drawables\.sort\(\(a, b\) => a\.sort - b\.sort\);\n)",
        "    layAnimals(drawables, ctx, state.currentMapId, px, state.renderCameraX, state.renderCameraY,\n"
        "        state.viewportWidth, state.viewportHeight, player);\n"
        r"\g<sorted>", 1),
    # drawCharacter: over their token, and under their name. Their hand is of
    # the colour of their ring
    "what a member has on is drawn on them": (
        r'(?P<ring>    ctx\.strokeStyle = isLocalPlayer \? "#ffffff" : accent;\n    ctx\.lineWidth = [^\n]+\n    ctx\.stroke\(\);\n\n)'
        r"(?P<name>    drawCharacterName\(ctx, state, px, centerX, centerY \+ radius, character\);\n)",
        r'\g<ring>    drawWorn(ctx, character.userId, px * size, centerX, centerY, isLocalPlayer ? "#ffffff" : accent);\n\n\g<name>', 1),
    # The same function: whoever ate a red mushroom is small, and stands
    # where they stood
    "a member may be small": (
        r"    const centerY = \(y \+ 0\.35\) \* px - state\.renderCameraY;\n    const radius = 0\.36 \* px;\n",
        "    const size = sizeOf(character.userId);\n"
        "    const centerY = (y + 0.35 + 0.36 * (1 - size)) * px - state.renderCameraY;\n"
        "    const radius = 0.36 * px * size;\n", 1),
    # The same function: a member who has no heart left is a ghost (body.py),
    # drawn where they stand in the place of their token, its ring and its
    # shadow. What they have on and their name stay
    "a member without a heart is a ghost": (
        r"(?P<accent>    const accent = character\.accentColor \|\| \"#4780d9\";\n)",
        r"\g<accent>"
        "    if (drawHaunted(ctx, character.userId, character.avatarUrl ? loadTexture(state, character.avatarUrl) : null, x, centerX, centerY, px * size)) {\n"
        "        drawWorn(ctx, character.userId, px * size, centerX, centerY, isLocalPlayer ? \"#ffffff\" : accent);\n"
        "        drawCharacterName(ctx, state, px, centerX, centerY + radius, character);\n"
        "        return;\n    }\n", 1),
    # setTargetZoom, for the wheel, the fingers and the buttons alike: one
    # sees farther with binoculars in the hand. The button steps by quarters
    # and stops at a half: from less than that it goes no nearer
    "one sees farther with binoculars": (
        r"    state\.targetZoom = clamp\(zoom, 0\.5, 2\);\n",
        "    state.targetZoom = clamp(zoom, leastZoom(), 2);\n", 1),
    "the page may set how near one looks": (
        r"(?P<out>        zoomOut\(\) \{\n            setTargetZoom\(state, )adjustVillageZoom\(state\.targetZoom, -1\)\);\n        \},\n",
        r"\g<out>state.targetZoom <= 0.5 ? leastZoom() : adjustVillageZoom(state.targetZoom, -1));\n        },\n"
        "        zoomTo(zoom) {\n            setTargetZoom(state, zoom);\n        },\n"
        "        targetZoom: () => state.targetZoom,\n", 1),
    # Valour's village goes by whole tiles. Here a member walks, and a piece is
    # placed, by quarters of a tile, and a piece blocks its base alone
    # (scene.py, BASES): the page's to say (web/bases.js). What has no base, a
    # wall or a building, blocks its tiles as upstream
    "the engine asks the page's script what a piece stands on": (
        re.escape("import { isCanonicalTilesetManifest } from \"./VillageTilesetPacking.js\";\n"),
        "import { isCanonicalTilesetManifest } from \"./VillageTilesetPacking.js\";\n"
        "import { basesAt, basesOf, blockedBy, depthOf, feetAt, heldAt, holdersOf, pieceFits, tileAt } from \"../bases.js\";\n"
        "import { isFar, stepFrom, stepMs, wayOfFinger, wayOfKeys } from \"../stride.js\";\n", 1),
    # queueMovement: a step, in a line or aslant, along what is in the way
    # when there is something, and how long it takes (web/stride.js)
    "a step is a quarter of a tile, one of eight ways": (
        re.escape("    const direction = directionToVector(directionKey);\n"
                  "    if (!direction) {\n"
                  "        return false;\n"
                  "    }\n"
                  "\n"
                  "    const nextX = player.tileX + direction.x;\n"
                  "    const nextY = player.tileY + direction.y;\n"
                  "\n"
                  "    if (!isWalkableTile(state, map, nextX, nextY)) {\n"
                  "        return false;\n"
                  "    }\n"),
        "    const next = stepFrom(directionKey, player.tileX, player.tileY, (x, y) => isWalkableTile(state, map, x, y));\n"
        "    if (!next) return false;\n"
        "    const { x: nextX, y: nextY } = next;\n"
        "    player.stepMs = stepMs(state.stepDurationMs, { x: player.tileX, y: player.tileY }, next,\n"
        "        state.touch.direction ? state.touch.far : state.sprints);\n", 1),
    # getActiveDirectionKey: the keys held together, not the last one alone
    "two keys held make a slant": (
        re.escape("    if (state.lastDirectionKey && state.keys.has(state.lastDirectionKey)) {\n"
                  "        return state.lastDirectionKey;\n"
                  "    }\n"
                  "\n"
                  "    for (const key of [\"up\", \"down\", \"left\", \"right\"]) {\n"
                  "        if (state.keys.has(key)) {\n"
                  "            return key;\n"
                  "        }\n"
                  "    }\n"
                  "\n"
                  "    return null;\n"),
        "    return wayOfKeys(state.keys, state.lastDirectionKey);\n", 1),
    # onKeyDown: the first step goes the way of all the keys held. And Shift,
    # read at every key: one pressed or let go while a line is written, or in
    # another window, is known at the next
    "a key pressed goes with those held": (
        re.escape("            queueMovement(state, normalizedKey);\n"),
        "            queueMovement(state, getActiveDirectionKey(state));\n", 1),
    "Shift held sprints": (
        r"(?P<key>    state\.onKey(?:Down|Up) = \(event\) => \{\n)",
        r"\g<key>        state.sprints = event.shiftKey;\n", 2),
    "a window left lets go of Shift": (
        r"(?P<blur>    state\.onBlur = \(\) => \{\n)",
        r"\g<blur>        state.sprints = false;\n", 1),
    # onPointerMove: the joystick
    "a finger leads one of eight ways, and further to sprint": (
        re.escape("        const next = Math.abs(state.touch.dx) > Math.abs(state.touch.dy)\n"
                  "            ? (state.touch.dx > 0 ? \"right\" : \"left\")\n"
                  "            : (state.touch.dy > 0 ? \"down\" : \"up\");\n"),
        "        const next = wayOfFinger(state.touch.dx, state.touch.dy);\n"
        "        state.touch.far = isFar(state.touch.dx, state.touch.dy);\n", 1),
    # A tile took 130 ms, then a rest until 300 had gone by, measured. It takes
    # the 300 now, a quarter after the other without a stop
    "a step takes a quarter of the time": (
        re.escape("        stepDurationMs: 130,\n"),
        "        stepDurationMs: 75,\n", 1),
    "no rest between two steps": (
        re.escape("    if (state.moveAccumulatorMs < state.repeatDelayMs) {\n"
                  "        return;\n"
                  "    }\n"),
        "", 1),
    "a step takes its own time": (
        re.escape("const t = clamp(player.progressMs / state.stepDurationMs, 0, 1);"),
        "const t = clamp(player.progressMs / player.stepMs, 0, 1);", 1),
    "a step goes at one pace": (
        re.escape("        const eased = easeInOutQuad(t);\n"
                  "        player.renderX"),
        "        const eased = t;\n"
        "        player.renderX", 1),
    # updatePlayer, at the end of a step: a door or a mat is walked onto once,
    # when the feet come on its tile, and not at each quarter on it, or the
    # first step of whoever comes in would lead them out. And the next step
    # begins with what is left of this moment
    "one step runs into the next": (
        re.escape("            player.moving = false;\n"
                  "            player.tileX = player.targetX;\n"
                  "            player.tileY = player.targetY;\n"
                  "            player.renderX = player.tileX;\n"
                  "            player.renderY = player.tileY;\n"
                  "            reportLocalPosition(state);\n"
                  "            void checkPortalTransition(state);\n"),
        "            const left = player.progressMs - player.stepMs;\n"
        "            const from = tileAt(player.tileX, player.tileY), onto = tileAt(player.targetX, player.targetY);\n"
        "            player.moving = false;\n"
        "            player.tileX = player.targetX;\n"
        "            player.tileY = player.targetY;\n"
        "            player.renderX = player.tileX;\n"
        "            player.renderY = player.tileY;\n"
        "            reportLocalPosition(state);\n"
        "            if (from.x !== onto.x || from.y !== onto.y) void checkPortalTransition(state);\n"
        "            const held = state.admin.enabled || state.build.enabled ? null : getActiveDirectionKey(state);\n"
        "            if (held && !player.moving) queueMovement(state, held);\n"
        "            if (player.moving) {\n"
        "                player.progressMs = Math.min(left, player.stepMs);\n"
        "                player.renderX = lerp(player.startX, player.targetX, player.progressMs / player.stepMs);\n"
        "                player.renderY = lerp(player.startY, player.targetY, player.progressMs / player.stepMs);\n"
        "            }\n", 1),
    # updateRemotes: they are said at each quarter, and glide there as fast as
    # they walk, faster when they are further behind
    "the others go at that pace too": (
        re.escape("        remote.renderX += Math.sign(dx) * Math.min(Math.abs(dx), rate);\n"
                  "        remote.renderY += Math.sign(dy) * Math.min(Math.abs(dy), rate);\n"),
        "        const far = Math.hypot(dx, dy), part = Math.min(1, rate / 3.5 * Math.max(1, 1.5 * far) / far);\n"
        "        remote.renderX += dx * part;\n"
        "        remote.renderY += dy * part;\n", 1),
    # isWalkableTile, getCollisionSet: the set is of quarters
    "one stands where nothing blocks under one's feet": (
        re.escape("    if (tileX < 0 || tileY < 0 || tileX >= map.width || tileY >= map.height) {\n"
                  "        return false;\n"
                  "    }\n"
                  "\n"
                  "    return !getCollisionSet(state, map).has(tileKey(tileX, tileY));\n"),
        "    const feet = feetAt(tileX, tileY), blocked = getCollisionSet(state, map);\n"
        "    if (feet.x < 0 || feet.y < 0 || feet.x + feet.width > map.width || feet.y + feet.height > map.height) return false;\n"
        "    for (let y = feet.y * 4; y < (feet.y + feet.height) * 4; y++) {\n"
        "        for (let x = feet.x * 4; x < (feet.x + feet.width) * 4; x++) if (blocked.has(tileKey(x, y))) return false;\n"
        "    }\n"
        "    return true;\n", 1),
    "what blocks is kept by quarters": (
        re.escape("        for (let y = rect.y; y < rect.y + rect.height; y++) {\n"
                  "            for (let x = rect.x; x < rect.x + rect.width; x++) {\n"
                  "                blocked.add(tileKey(x, y));\n"
                  "            }\n"
                  "        }\n"
                  "    };\n"),
        "        for (let y = rect.y * 4; y < (rect.y + rect.height) * 4; y++) {\n"
        "            for (let x = rect.x * 4; x < (rect.x + rect.width) * 4; x++) {\n"
        "                blocked.add(tileKey(x, y));\n"
        "            }\n"
        "        }\n"
        "    };\n"
        "    const free = (tile) => {\n"
        "        for (let n = 0; n < 16; n++) blocked.delete(tileKey(tile.x * 4 + n % 4, tile.y * 4 + (n >> 2)));\n"
        "    };\n", 1),
    "a building of the ground blocks its tiles": (
        re.escape("                    if (rectContains(decoration, cell.x, cell.y)) blocked.add(tileKey(cell.x, cell.y));\n"),
        "                    if (rectContains(decoration, cell.x, cell.y)) addRect({ ...cell, width: 1, height: 1 });\n", 1),
    "a piece blocks its base": (
        re.escape("        } else if (definition?.collision?.some(Boolean)) {\n"
                  "            for (const cell of getBottomAnchoredCollisionCells(\n"
                  "                decoration.x,\n"
                  "                decoration.y,\n"
                  "                decoration.height,\n"
                  "                definition)) {\n"
                  "                blocked.add(tileKey(cell.x, cell.y));\n"
                  "            }\n"),
        "        } else if (blockedBy(decoration)) {\n"
        "            blockedBy(decoration).forEach(addRect);\n"
        "        } else if (definition?.collision?.some(Boolean)) {\n"
        "            for (const cell of getBottomAnchoredCollisionCells(\n"
        "                decoration.x,\n"
        "                decoration.y,\n"
        "                decoration.height,\n"
        "                definition)) {\n"
        "                addRect({ ...cell, width: 1, height: 1 });\n"
        "            }\n", 1),
    "a door is free by quarters": (
        re.escape("            blocked.delete(tileKey(entrance.x, entrance.y));\n"),
        "            free(entrance);\n", 1),
    "so is a mat": (
        re.escape("        blocked.delete(tileKey(portal.x, portal.y));\n"),
        "        free(portal);\n", 1),
    # checkPortalTransition
    "one is at a door when one's feet are": (
        re.escape("            entrance.x === player.tileX && entrance.y === player.tileY));\n"
                  "    const portal = entranceBuilding\n"
                  "        ? null\n"
                  "        : (map.portals ?? []).find((item) => item.x === player.tileX && item.y === player.tileY);\n"),
        "            entrance.x === tileAt(player.tileX, player.tileY).x && entrance.y === tileAt(player.tileX, player.tileY).y));\n"
        "    const portal = entranceBuilding\n"
        "        ? null\n"
        "        : (map.portals ?? []).find((item) => item.x === tileAt(player.tileX, player.tileY).x && item.y === tileAt(player.tileX, player.tileY).y);\n", 1),
    # getDecorationDepth: at the bottom of its base, and what is on a desk at
    # that of the desk that holds it, not of all whose ground comes near
    "a piece is drawn over whoever is behind its base": (
        re.escape("    if (item.zIndex !== 5) return item.y + item.height;\n"
                  "    const supports = (map.decorations ?? []).filter(other => other.zIndex === 0 &&\n"
                  "        rectanglesOverlap(item.x, item.y, item.width, item.height, other.x, other.y, other.width, other.height));\n"
                  "    return Math.max(item.y + item.height, ...supports.map(other => other.y + other.height)) + 0.01;\n"),
        "    if (item.zIndex !== 5) return depthOf(item);\n"
        "    return Math.max(item.y + item.height, ...holdersOf(map, item).map(depthOf)) + 0.01;\n", 1),
    # onClick
    "a click is where the pointer is, not its tile": (
        re.escape("                await submitBuildSelection(state, map, tileX, tileY);\n"),
        "                await submitBuildSelection(state, map, worldX / px, worldY / px);\n", 1),
    "so is one on a piece": (
        re.escape("building ? null : findBuildObjectAt(state, map, tileX, tileY)?.id ?? null,\n"),
        "building ? null : findBuildObjectAt(state, map, worldX / px, worldY / px)?.id ?? null,\n", 1),
    # findBuildObjectAt
    "a click means the piece whose base is there first": (
        re.escape("    const standing = decorations.find((item) => rectContains(item, tileX, tileY));\n"),
        "    const standing = decorations.find((item) => basesOf(item).some((box) => rectContains(box, tileX, tileY)));\n", 1),
    # submitBuildSelection, updateBuildHover: a house still goes by tiles
    "what one holds is put by quarters": (
        re.escape("    ({ x: tileX, y: tileY } = housePlace(map, state.build.definition, tileX, tileY));\n"),
        "    ({ x: tileX, y: tileY } = heldAt(state.build, isStrokeBuildTool(state.build.tool), tileX, tileY)\n"
        "        ?? housePlace(map, state.build.definition, Math.floor(tileX), Math.floor(tileY)));\n", 1),
    "what one holds is shown by quarters": (
        re.escape("    state.build.hoverX = Math.floor((event.clientX - rect.left + state.renderCameraX) / px);\n"
                  "    state.build.hoverY = Math.floor((event.clientY - rect.top + state.renderCameraY) / px);\n"
                  "    ({ x: state.build.hoverX, y: state.build.hoverY } =\n"
                  "        housePlace(getCurrentMap(state), state.build.definition, state.build.hoverX, state.build.hoverY));\n"),
        "    const x = (event.clientX - rect.left + state.renderCameraX) / px, y = (event.clientY - rect.top + state.renderCameraY) / px;\n"
        "    ({ x: state.build.hoverX, y: state.build.hoverY } = heldAt(state.build, isStrokeBuildTool(state.build.tool), x, y)\n"
        "        ?? housePlace(getCurrentMap(state), state.build.definition, Math.floor(x), Math.floor(y)));\n", 1),
    # drawBuildOverlay: the piece a click would take, to move it as to remove
    # it, and nothing where there is none: there is no tile to show
    "a piece to pick is shown by its base": (
        re.escape("    const object = state.build.tool === \"Erase\"\n"
                  "        ? findBuildObjectAt(state, map, state.build.hoverX, state.build.hoverY)\n"
                  "        : null;\n"),
        "    const picks = state.build.tool === \"Erase\" || (state.build.tool === \"Move\" && !state.build.movingObject);\n"
        "    const object = picks\n"
        "        ? findBuildObjectAt(state, map, state.build.hoverX, state.build.hoverY)\n"
        "        : null;\n"
        "    if (picks && !object) {\n"
        "        ctx.restore();\n"
        "        return;\n"
        "    }\n", 1),
    "the box shown is the base": (
        re.escape("    ctx.fillRect(screenX, screenY, width * px, height * px);\n"
                  "    ctx.strokeRect(screenX + 1.5, screenY + 1.5, width * px - 3, height * px - 3);\n"
                  "    ctx.restore();\n"
                  "}\n"
                  "\n"
                  "function isValidBuildPlacement("),
        "    for (const box of basesAt(object?.definitionKey ?? definition?.key, tileX, tileY, width, height)) {\n"
        "        const left = screenX + (box.x - tileX) * px, top = screenY + (box.y - tileY) * px;\n"
        "        ctx.fillRect(left, top, box.width * px, box.height * px);\n"
        "        ctx.strokeRect(left + 1.5, top + 1.5, box.width * px - 3, box.height * px - 3);\n"
        "    }\n"
        "    ctx.restore();\n"
        "}\n"
        "\n"
        "function isValidBuildPlacement(", 1),
    # isValidBuildPlacement, for a piece and for a wall
    "a piece is held to its base": (
        re.escape("    if (house !== null) return house;\n"),
        "    if (house !== null) return house;\n"
        "    const fits = pieceFits(map, state.build, x, y, width, height,\n"
        "        [...(state.remotes?.values() ?? []), state.localPlayerByMap?.get(map.id)].filter(Boolean),\n"
        "        (box) => isEditableBuildBounds(map, box.x, box.y, box.width, box.height));\n"
        "    if (fits !== null) return fits;\n", 1),
    # submitBuildSelection, drawBuildOverlay: a picture may hang over the edge
    # of the map, or over the parcel of another
    "one picks a piece by its base": (
        re.escape("            !isEditableBuildBounds(map, selected.x, selected.y, selected.width, selected.height)) return;\n"),
        "            !basesOf(selected).every((box) => isEditableBuildBounds(map, box.x, box.y, box.width, box.height))) return;\n", 1),
    "one removes a piece by its base": (
        re.escape("        ? isEditableBuildBounds(map, targetX, targetY, width, height)\n"),
        "        ? basesOf(object).every((box) => isEditableBuildBounds(map, box.x, box.y, box.width, box.height))\n", 1),
    "a piece to remove is green by its base": (
        re.escape("        ? isEditableBuildBounds(map, tileX, tileY, width, height)\n"),
        "        ? basesOf(object).every((box) => isEditableBuildBounds(map, box.x, box.y, box.width, box.height))\n", 1),
}
# Plants that lean with the wind: picture -> (tiles wide, tiles high, top,
# rows, reach), as sky.py says and explains
SWAYING = dict(sky.PLANTS)
# Pieces that stand on less ground than Valour gives them: picture -> (tiles
# wide, tiles high, rows of ground). Its double beds stood on all three rows of
# their picture, and the first holds nothing but the top of the headboard, six
# pixels of it: no bed went against a wall. That row is now drawn over what is
# behind, as the top of a wardrobe is, and does not block
GROUNDS = dict.fromkeys(("bedroom.bed.green", "bedroom.bed.blue", "bedroom.bed.slate", "bedroom.bed.double.rose",
                         "bedroom.bed.double.gold"), (2, 3, 2))
# Those of the forest lean too: as far as forest_pictures.py says, from the top
# of the picture down to the foot of the trunk, its last rows
for _item in forest_pictures.PICTURES:
    if _item["sway"]:
        _high = _item["height"] * forest_pictures.TILE
        SWAYING[_item["key"]] = (_item["width"], _item["height"], 0, _high - (14 if _item["height"] > 2 else 8), _item["sway"])
# What the note of an art dir says of a picture that moves, all whole numbers
FRAME = ("x", "y", "count", "step", "ms")
# What must not be left in any script of the build: a path of Valour's site
FOREIGN = re.compile(r"/_content/|\.\./\.\./")

STRIP = """
const { stripTypeScriptTypes } = require("node:module");
const fs = require("node:fs");
const [source, target] = process.argv.slice(1);
fs.writeFileSync(target, stripTypeScriptTypes(fs.readFileSync(source, "utf8"), { mode: "strip" }));
"""
DECODE = """
const { pathToFileURL } = require("node:url");
const fs = require("node:fs");
const [module, encoded, decoded] = process.argv.slice(1);
import(pathToFileURL(module).href).then(({ decodeVillageAtlas }) =>
    fs.writeFileSync(decoded, decodeVillageAtlas(new Uint8Array(fs.readFileSync(encoded)))));
"""

problems = []


def check(ok, what, detail=""):
    print(f"  {'ok ' if ok else 'BAD'} {what}{': ' + str(detail) if detail != '' else ''}")
    if not ok:
        problems.append(f"{what}: {detail}" if detail != "" else what)


def drawn_from(manifest):
    """The cells of the atlas a manifest draws from, as (x, y) in tiles: the
    rectangle of each definition and the block of each wall set."""
    tile = manifest["tileSize"]
    cells = set()
    for d in manifest["definitions"]:
        cells.update((x, y) for y in range(d["Y"], d["Y"] + max(1, d["Height"]))
                     for x in range(d["X"], d["X"] + max(1, d["Width"])))
    for w in manifest["wallSets"]:
        right, bottom = w["OriginX"] + w["Columns"] * w["TileSize"], w["OriginY"] + w["Rows"] * w["TileSize"]
        cells.update((x, y) for y in range(w["OriginY"] // tile, -(-bottom // tile))
                     for x in range(w["OriginX"] // tile, -(-right // tile)))
    return cells


def frame_cells(frames, width, height):
    """The cells the frames of one picture take: `count` rectangles of
    `width` x `height` tiles in a row, each `step` tiles after the one before."""
    return {(frames["x"] + n * frames["step"] + dx, frames["y"] + dy)
            for n in range(frames["count"]) for dx in range(width) for dy in range(height)}


def frames_refused(manifest, key, frames, taken):
    """Why the frames an art dir gives a picture cannot be drawn from, or
    nothing. `taken` is the cells of the atlas something else is drawn from."""
    definition = next((d for d in manifest["definitions"] if d.get("Key") == key), None)
    if definition is None or definition.get("Kind") != "Sprite":
        return "not an object of this manifest"
    if not (isinstance(frames, dict) and all(type(frames.get(name)) is int for name in FRAME)):
        return "not five whole numbers (" + ", ".join(FRAME) + ")"
    width, height = max(1, definition["Width"]), max(1, definition["Height"])
    if frames["count"] < 2:
        return f"{frames['count']} frame: nothing moves"
    if frames["step"] < width:
        return f"frames {frames['step']} tiles apart, of a picture {width} wide: one over the other"
    if not 20 <= frames["ms"] <= 60000:
        return f"each shown {frames['ms']} ms: not between 20 ms and a minute"
    cells = frame_cells(frames, width, height)
    tile = manifest["tileSize"]
    across, down = manifest["atlas"]["width"] // tile, manifest["atlas"]["height"] // tile
    if any(not (0 <= x < across and 0 <= y < down) for x, y in cells):
        return f"outside the atlas of {across} x {down} tiles"
    if cells & taken:
        x, y = min(cells & taken)
        return f"over what the atlas is already drawn from, at ({x}, {y})"
    return ""


def forest_frames(places):
    """The pictures of the forest that move, as `frames` of the manifest."""
    return {item["key"]: {"x": places[item["key"]][0], "y": places[item["key"]][1], "count": item["count"], "step": item["width"] + 1, "ms": item["ms"]}
            for item in forest_pictures.PICTURES if item["count"] > 1}


def forest_refused(manifest, places, taken):
    """Why the pictures of the forest cannot be drawn from where an art dir
    has them, or nothing. `taken`: the cells of the atlas that are Valour's."""
    if not isinstance(places, dict) or set(places) != set(forest_pictures.SIZE):
        return "an art dir packed without them, or with others: pack it again (art.py)"
    if any(not (isinstance(at, list) and len(at) == 2 and all(type(n) is int for n in at)) for at in places.values()):
        return "a place that is not two whole numbers"
    tile, taken, counts = manifest["tileSize"], set(taken), {item["key"]: item["count"] for item in forest_pictures.PICTURES}
    across, down = manifest["atlas"]["width"] // tile, manifest["atlas"]["height"] // tile
    for key, (x, y) in places.items():
        width, height = forest_pictures.SIZE[key]
        cells = frame_cells({"x": x, "y": y, "count": counts.get(key, 1), "step": width + 1}, width, height)
        if any(not (0 <= cx < across and 0 <= cy < down) for cx, cy in cells):
            return f"{key} is outside the atlas of {across} x {down} tiles"
        if cells & taken:
            return f"{key} is over another picture"
        taken |= cells
    return ""


def forest_cells(places):
    """The cells of the atlas the pictures of the forest are drawn from."""
    counts = {item["key"]: item["count"] for item in forest_pictures.PICTURES}
    return {cell for key, (x, y) in places.items() for cell in
            frame_cells({"x": x, "y": y, "count": counts.get(key, 1), "step": forest_pictures.SIZE[key][0] + 1}, *forest_pictures.SIZE[key])}


def sway_refused(manifest, key, said):
    """Why a picture cannot lean as SWAYING says, or nothing."""
    definition = next((d for d in manifest["definitions"] if d.get("Key") == key), None)
    if definition is None or definition.get("Kind") != "Sprite":
        return "not an object of this manifest"
    if not (isinstance(said, tuple) and len(said) == 5 and all(type(n) is int for n in said[:4])
            and type(said[4]) in (int, float)):
        return "not four whole numbers and a reach"
    wide, high, top, rows, reach = said
    if (definition["Width"], definition["Height"]) != (wide, high):
        return (f"a picture of {definition['Width']} x {definition['Height']} tiles, "
                f"its rows were read on one of {wide} x {high}")
    if not 0 <= top < rows <= high * manifest["tileSize"]:
        return f"rows {top} to {rows} of a picture {high * manifest['tileSize']} high"
    if not 0.5 <= reach <= 3:
        return f"its top goes {reach} pixels: not between half a pixel, under which nothing moves, and three"
    return ""


def ground_refused(manifest, key, said):
    """Why a piece cannot stand on the ground GROUNDS gives it, or nothing."""
    definition = next((d for d in manifest["definitions"] if d.get("Key") == key), None)
    if definition is None or definition.get("Kind") != "Sprite":
        return "not an object of this manifest"
    wide, high, rows = said
    ground = (definition.get("FootprintWidth"), definition.get("FootprintHeight"))
    if (definition["Width"], definition["Height"]) != (wide, high) or ground != (wide, high):
        return (f"a picture of {definition['Width']} x {definition['Height']} tiles on a ground of {ground[0]} x {ground[1]}, "
                f"not of {wide} x {high} on all of it")
    if len(definition["Collision"]) != wide * high:
        return f"{len(definition['Collision'])} cells for {wide} x {high} tiles"
    if not 0 < rows < high:
        return f"{rows} rows of ground for a picture of {high}"
    return ""


def strip_types(source, work):
    """A TypeScript module as the JavaScript it is once its types are gone."""
    target = work / (source.stem + ".js")
    done = subprocess.run(["node", "--no-warnings", "-e", STRIP, str(source), str(target)],
                          cwd=work, capture_output=True, text=True)
    if done.returncode != 0:
        # Node says what it refused in the line that names the error
        said = [line.strip() for line in done.stderr.splitlines() if "Error" in line]
        return None, said[0] if said else "node failed"
    return target.read_text(encoding="utf-8").replace("\r\n", "\n"), ""


def envelope(png):
    """The atlas as the engine's VillageAtlasProtection reads it (Valour's
    AtlasEnvelope.Encode): a header, then the PNG under a running mask. It
    keeps the picture from being a file anyone saves; it is not encryption."""
    checksum = 2166136261
    for value in png:
        checksum = ((checksum ^ value) * 16777619) & 0xFFFFFFFF
    seed = (checksum ^ 0x9E3779B9) or 1
    out = bytearray(b"VLTEX001" + struct.pack("<III", len(png), checksum, seed))
    for value in png:
        seed ^= (seed << 13) & 0xFFFFFFFF
        seed ^= seed >> 17
        seed ^= (seed << 5) & 0xFFFFFFFF
        out.append(value ^ (seed & 255))
    return bytes(out)


def decoded_by_engine(encoded, module):
    """What the engine's own decoder makes of an envelope, or why it refused."""
    with tempfile.TemporaryDirectory() as work:
        work = pathlib.Path(work)
        (work / "atlas.mjs").write_text(module, encoding="utf-8")
        (work / "atlas.bin").write_bytes(encoded)
        done = subprocess.run(["node", "--no-warnings", "-e", DECODE, str(work / "atlas.mjs"),
                               str(work / "atlas.bin"), str(work / "atlas.png")],
                              cwd=work, capture_output=True, text=True)
        if done.returncode != 0 or not (work / "atlas.png").is_file():
            said = [line.strip() for line in done.stderr.splitlines() if "Error" in line]
            return None, said[0] if said else "node failed"
        return (work / "atlas.png").read_bytes(), ""


def main():
    args = sys.argv[1:]
    if len(args) not in (2, 3):
        sys.exit(__doc__)
    upstream, out = pathlib.Path(args[0]).resolve(), pathlib.Path(args[1]).resolve()
    art = pathlib.Path(args[2]).resolve() if len(args) == 3 else None
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty: the build writes a new directory")
    plan = json.loads((HERE / "forest.json").read_text(encoding="utf-8"))
    needed = [ENGINE, TILESET, WORLD, LICENSE] + [f"{MODULES}/Village{n}.ts" for n in MODULE_NAMES]
    missing = [path for path in needed if not (upstream / path).is_file()]
    if missing:
        sys.exit(f"{upstream} is not a Valour checkout, it has no {missing[0]}")
    head = subprocess.run(["git", "-C", str(upstream), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.stdout.strip() != COMMIT:
        sys.exit(f"{upstream} is at {head.stdout.strip() or 'no commit'}, the rules are for {COMMIT}")
    if art:
        for name in ("castle-atlas.png", "castle-atlas.json"):
            if not (art / name).is_file():
                sys.exit(f"{art} is not an art dir with the forest, it has no {name}: pack it with art.py")

    files = {}      # path in the build -> text
    binaries = {}   # path in the build -> bytes

    print("engine")
    text = (upstream / ENGINE).read_text(encoding="utf-8").replace("\r\n", "\n")
    for what, (pattern, replacement, places) in RULES.items():
        text, count = re.subn(pattern, replacement, text)
        check(count == places, what, count)
    check("maxTouchPoints" not in text, "the engine asks for no count of touch points")
    # What these rules call is the engine's own: a name changed upstream
    # would fit the rule and fail on the page, at the first ghost or picture
    for whose, names in (("ghosts'", ("loadTexture(state, url", "getBottomHudInset(state)")),
                         ("club's", ("ensureLocalPlayerPosition(state, mapId)",)),
                         ("pictures'", ("wrapBubbleText(ctx, text, maxWidth)",)),
                         ("seats'", ("drawCharacter(ctx, state, px, x, y, character, isLocalPlayer)",
                                     "drawCharacterName(ctx, state, px, centerX, bottomY, character)",
                                     "queueMovement(state, directionKey)", "isWalkableTile(state, map, tileX, tileY)",
                                     "findBuildObjectAt(state, map, tileX, tileY)")),
                         ("houses'", ("teleportPlayer(player, x, y)", "reportLocalPosition(state)",
                                      "ensureLocalPlayerPosition(state, mapId)", "getCurrentMap(state)")),
                         ("bases'", ("isStrokeBuildTool(tool)", "getActiveDirectionKey(state)", "queueMovement(state, directionKey)",
                                     "isEditableBuildBounds(map, x, y, width, height)", "findBuildObjectAt(state, map, tileX, tileY)",
                                     "lerp(a, b, t)"))):
        called = [name for name in names if f"\nfunction {name}" not in text]
        check(not called, f"the engine has what the {whose} rule calls", ", ".join(called))
    files["engine/village.js"] = text
    # The names the rules above make the engine ask of the page's scripts
    for script, asked in (("wind.js", {"drawSwaying", "wind"}), ("weather.js", {"drawPanes", "drawSky", "drawWet"}), ("club.js", {"drawClubFloor", "drawClubLights"}), ("cinema.js", {"drawCanopy", "drawCurtain", "drawHall", "frameHall"}),
                          ("castle.js", {"drawDoor", "drawMist", "drawMoonlight"}), ("ghosts.js", {"drawGhosts", "drawHaunted", "ghostAt"}),
                          ("bubbles.js", {"drawPictured"}), ("voices.js", {"drawSaid", "voiceAt"}), ("seats.js", {"drawSeated", "seatedAt"}),
                          ("parcels.js", {"drawParcels"}), ("houses.js", {"houseFits", "housePlace"}),
                          ("paint.js", {"paintAreas", "paintFits"}), ("forest.js", {"drawFloor", "inThicket", "standing"}),
                          ("bases.js", {"basesAt", "basesOf", "blockedBy", "depthOf", "feetAt", "heldAt", "holdersOf", "pieceFits", "tileAt"}),
                          ("items.js", {"drawRisen", "drawWorn", "layThings", "leastZoom", "sizeOf"}), ("animals.js", {"layAnimals"}),
                          ("stride.js", {"isFar", "stepFrom", "stepMs", "wayOfFinger", "wayOfKeys"})):
        page = HERE / "web" / script
        has = set(re.findall(r"^export function (\w+)\(", page.read_text(encoding="utf-8"), re.M)) if page.is_file() else set()
        check(asked <= has, f"web/{script} has what the engine asks of it", ", ".join(sorted(has)))
    slots = (HERE / "web" / "index.html").read_bytes().count(BUILD_SLOT)
    check(slots == 1, "the page has a place for the name of its build", slots)
    with tempfile.TemporaryDirectory() as work:
        for name in MODULE_NAMES:
            module, error = strip_types(upstream / MODULES / f"Village{name}.ts", pathlib.Path(work))
            check(module is not None, f"Village{name}.ts without its types", error)
            files[f"engine/Village{name}.js"] = module or ""
    for path, module in files.items():
        left = sorted(set(FOREIGN.findall(module)))
        check(not left, f"{path} names no path of Valour's site", ", ".join(left))
    imported = set(re.findall(r'from "\./(Village\w+)\.js"', "".join(files.values())))
    check(imported == {"Village" + n for n in MODULE_NAMES}, "every module asked for is in the build",
          ", ".join(sorted(imported ^ {"Village" + n for n in MODULE_NAMES})))

    print("tileset")
    manifest = json.loads((upstream / TILESET).read_text(encoding="utf-8"))
    pictures = [manifest.get("image")] + [w.get("Image") for w in manifest.get("wallSets", [])]
    known = [p for p in pictures if isinstance(p, str) and ATLAS.fullmatch(p)]
    check(len(known) == len(pictures) == 7, "pictures the manifest names, all Valour's atlas", len(known))
    # The pictures of the forest, after Valour's: on the second half of the
    # atlas, where an art dir says. Without one they are plain shapes too
    valours = drawn_from(manifest)
    note = {}
    if art:
        try:
            note = json.loads((art / "castle-atlas.json").read_text(encoding="utf-8"))
        except ValueError:
            pass
        note = note if isinstance(note, dict) else {}
        manifest["atlas"]["height"] = 2 * manifest["atlas"]["height"] + castle.ROWS * manifest["tileSize"]
        reason = forest_refused(manifest, note.get("forest"), valours)
        check(not reason, "the pictures of the forest are in the atlas, where nothing else is drawn from", reason or len(forest_pictures.SIZE))
        if reason:
            note.pop("forest", None)
    # What members carry: on the second half too. It is no part of the
    # manifest, whose definitions are what stands: the scene says where it is
    wrong = items.refused()
    if art and not wrong:
        tile = manifest["tileSize"]
        wrong = items.refused(note.get("items", {}), valours | forest_cells(note.get("forest") or {}),
                              manifest["atlas"]["width"] // tile, manifest["atlas"]["height"] // tile)
    check(not wrong, "what members carry has its pictures, where nothing else is drawn from", "; ".join(wrong[:4]) or len(items.KINDS))
    things = note.get("items") if art and not wrong else None
    manifest["definitions"] += forest_pictures.definitions(note.get("forest") or {})
    # The cinema's, where an art dir found room for them, and its walls
    if art:
        tile, living = manifest["tileSize"], note.get("animals") or {}
        others = valours | forest_cells(note.get("forest") or {}) | {tuple(at) for at in (things or {}).values()}
        others |= {cell for name, one in living.items() if name in animals.SHEETS for cell in animals.cells(name, one["at"])}
        reason = cinema.art_refused(note.get("cinema"), others, manifest["atlas"]["width"] // tile, manifest["atlas"]["height"] // tile)
        check(not reason, "the pictures of the cinema are in the atlas, where nothing else is drawn from", reason or len(cinema.SIZES))
        if reason:
            note.pop("cinema", None)
        others |= cinema.cells(note.get("cinema") or {})
        reason = castle.art_refused(note.get("castle"), others, manifest["atlas"]["width"] // tile, manifest["atlas"]["height"] // tile)
        check(not reason, "so are those of the castle", reason or len(castle.SIZES))
        if reason:
            note.pop("castle", None)
    manifest["definitions"] += cinema.definitions(note.get("cinema") or {}) + castle.definitions(note.get("castle") or {})
    walls = manifest["wallSets"][0]
    manifest["wallSets"] += [cinema.wall_set(walls, note.get("cinema") or {}), *castle.wall_sets(walls, note.get("castle") or {})]
    # Pieces that stand on less ground: before anything reads the manifest, so
    # that the engine, the page and the live server are all told the same
    given_up = {}   # picture -> how many rows
    for key, said in GROUNDS.items():
        reason = ground_refused(manifest, key, said)
        check(not reason, f"{key} is the piece its ground was read on", reason)
        if not reason:
            definition = next(d for d in manifest["definitions"] if d["Key"] == key)
            given_up[key] = said[1] - said[2]
            free = said[0] * given_up[key]
            definition["FootprintHeight"] = said[2]
            definition["Collision"] = ["empty"] * free + definition["Collision"][free:]
    # Pictures that sway: said of this commit's manifest, with or without art
    swaying = {}
    for key, said in SWAYING.items():
        reason = sway_refused(manifest, key, said)
        check(not reason, f"{key} is the picture its swaying rows were read on", reason)
        if not reason:
            swaying[key] = {"top": said[2], "rows": said[3], "reach": said[4]}
    # And what else a storm moves, what gives light at night, and the windows
    wrong = sky.refused(manifest["definitions"])
    check(not wrong, "what the sky moves and lights is of pictures of this manifest", "; ".join(wrong[:4])
          or f"{len(sky.moved(manifest['definitions']))} moved, {len(sky.lamps(manifest['definitions']))} lamps, {len(sky.PANES)} with windows")
    # So are the seats, and what one does with the other pieces
    wrong = scene.uses_refused(scene.Tileset(manifest))
    check(not wrong, "the seats and what one does are of pieces of this manifest", "; ".join(wrong))
    # And what some of them answer
    wrong = sayings.refused(scene, scene.Tileset(manifest))
    check(not wrong, "what the pieces say is said by pieces, and fits a bubble", "; ".join(wrong[:4]) or sum(map(len, sayings.SAYINGS.values())))
    # Every piece that blocks stands on a base, under its picture
    wrong = scene.bases_refused(scene.Tileset(manifest))
    check(not wrong, "every piece that blocks has a base under its picture", "; ".join(wrong[:4]) or len(scene.BASES))
    # Every ground one paints is only a picture: the server lets anyone walk
    # on it, and the page finds its tiles by the engine's own rule
    wrong = scene.paint_refused(scene.Tileset(manifest))
    check(not wrong, "every ground one paints has its tiles, and can be walked on", "; ".join(wrong[:4]) or len(scene.Tileset(manifest).terrains))
    asked = {"buildTerrainIndex", "normalizeTerrainDefinitions", "normalizeTileDefinitions", "resolveTerrainCell"}
    has = set(re.findall(r"^export function (\w+)\(", files["engine/VillageTileRendering.js"], re.M))
    walls_asked = {"getWallNeighborMask", "makeWallDefinitionKey", "parseWallDefinitionKey", "renderRoomWall", "resolveWallFrame"}
    has |= set(re.findall(r"^export function (\w+)\(", files["engine/VillageWallRendering.js"], re.M))
    check(asked | walls_asked <= has, "the engine's modules have what the page paints with", ", ".join(sorted((asked | walls_asked) - has)))
    # A picture the page asks for and nothing cuts is a frame that is not there
    asked = set(re.findall(r'url\("gui/([\w-]+)\.png"\)', (HERE / "web" / "village.css").read_text(encoding="utf-8")))
    check(asked == set(gui.NAMES), "village.css draws with the pictures gui.py cuts, all of them", ", ".join(sorted(asked ^ set(gui.NAMES))) or len(asked))
    picture = None   # the address of the atlas in the build, when there is art
    if art:
        print("art")
        png = (art / "castle-atlas.png").read_bytes()
        check(note.get("commit") == COMMIT, "the atlas was packed for this commit", note.get("commit"))
        sha = hashlib.sha256(png).hexdigest()
        check(note.get("sha256") == sha, "the atlas is the file its note describes", sha[:16])
        size = struct.unpack(">II", png[16:24]) if png[:8] == PNG and len(png) >= 24 else None
        wanted = (manifest.get("atlas", {}).get("width"), manifest.get("atlas", {}).get("height"))
        check(size == wanted, "a PNG of the size the manifest gives its atlas",
              "x".join(map(str, size)) if size else "not a PNG")
        # art.py notes the sheets it packed from, and which of them are the
        # ones Valour packed. That claim is about the manifest of a checkout:
        # it must hold for this one
        recorded = {s.get("fileName"): s.get("sha256") for s in manifest.get("source", {}).get("sheets", [])}
        claimed = [s for s in note.get("sheets", []) if isinstance(s, dict) and s.get("asValour")]
        wrong = [s.get("fileName") for s in claimed if recorded.get(s.get("fileName")) != s.get("sha256")]
        check(not wrong, "the sheets its note calls Valour's are those of this manifest", ", ".join(map(str, wrong)))
        # Pictures that move: art.py puts their frames in cells of the atlas
        # nothing else is drawn from, and its note says where. An art dir
        # packed before art.py did so has none, and nothing moves
        given = note.get("frames", {})
        check(isinstance(given, dict), "what its note says of pictures that move is a table",
              "" if isinstance(given, dict) else type(given).__name__)
        taken, moving = drawn_from(manifest), forest_frames(note["forest"]) if note.get("forest") else {}
        moving.update(cinema.frames(note["cinema"]) if note.get("cinema") else {})
        moving.update(castle.frames(note["castle"]) if note.get("castle") else {})
        for key, frames in sorted(given.items()) if isinstance(given, dict) else []:
            reason = frames_refused(manifest, key, frames, taken)
            check(not reason, f"the frames of {key} are in the atlas, where nothing else is drawn from",
                  reason or f"{frames['count']} at ({frames['x']}, {frames['y']}), {frames['ms']} ms each")
            if not reason:
                moving[key] = {name: frames[name] for name in FRAME}
                definition = next(d for d in manifest["definitions"] if d["Key"] == key)
                taken |= frame_cells(frames, max(1, definition["Width"]), max(1, definition["Height"]))
        if moving:
            manifest["frames"] = moving
        if swaying:
            manifest["sway"] = {**swaying, **sky.moved(manifest["definitions"])}
        manifest["lamps"], manifest["panes"] = sky.lamps(manifest["definitions"]), sky.panes()
        encoded = envelope(png)
        back, error = decoded_by_engine(encoded, files["engine/VillageAtlasProtection.js"])
        check(back == png, "the engine's own decoder gives the picture back", error)
        binaries[PICTURE] = encoded
        picture = f"{PICTURE}?v={sha[:16]}"
        manifest["imageSha256"] = sha
        # What the page around the canvas is drawn with (gui.py)
        reason = gui.refused(art / "gui")
        check(not reason, "the frames and buttons of the page are those gui.py cut", reason or len(gui.NAMES))
        if not reason:
            binaries.update({f"gui/{name}.png": (art / "gui" / f"{name}.png").read_bytes() for name in gui.NAMES})
    manifest["image"] = picture
    for wall_set in manifest.get("wallSets", []):
        wall_set["Image"] = picture or ""
    tileset = json.dumps(manifest, separators=(",", ":"))
    check("_content" not in tileset, "the manifest names no path of Valour's site")
    files["tilesets/exterior-tileset-0.json"] = tileset

    print("world")
    world = json.loads((upstream / WORLD).read_text(encoding="utf-8"))
    # A piece is drawn up from the bottom of its ground. With fewer rows of it,
    # those of Valour's world start lower, and are drawn where they were
    for item in world["Objects"]:
        item["Y"] += given_up.get(item["DefinitionKey"], 0)
    try:
        wider = quarter.extend(world)
        wrong = quarter.refused(world, wider, scene, scene.Tileset(manifest))
        world = wider
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        wrong = [f"{type(error).__name__}: {error}"]
    parcels = [p for p in world["Plots"] if p.get("ForSale")]
    quartered = world
    try:
        world = forest.extend(world, plan, scene, scene.Tileset(manifest))
        lost = forest.refused(quartered, world, plan, scene, scene.Tileset(manifest))
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        lost = [f"{type(error).__name__}: {error}"]
    check(not wrong, "the quarter fits beside Valour's world, a house on each parcel", "; ".join(wrong[:4]) or f"{len(parcels)} parcels")
    check(not lost, "the forest fits around the village, and nobody walks to its edge", "; ".join(lost[:4]) or f"{plan['width']} by {plan['height']}")
    before = world
    try:
        world = cinema.extend(world, scene.Tileset(manifest), houses.frame)
        wrong = cinema.refused(before, world, scene, scene.Tileset(manifest))
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        wrong = [f"{type(error).__name__}: {error}"]
    check(not wrong, "the cinema stands where nothing did, and one walks to each of its seats", "; ".join(wrong[:4]) or f"{len(cinema.seats())} seats")
    before = world
    try:
        world = castle.extend(world, scene.Tileset(manifest), houses.frame)
        wrong = castle.refused(before, world, scene, scene.Tileset(manifest))
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        wrong = [f"{type(error).__name__}: {error}"]
    check(not wrong, "the castle stands past the ruins, " + ("and one walks to whoever waits in it" if castle.OPEN else "and nobody passes the barrier before it"),
          "; ".join(wrong[:4]) or f"{len(castle.WHO)} wait in it")
    try:
        wrong = houses.refused(scene, scene.Tileset(manifest), world)
    except (ValueError, KeyError, TypeError, StopIteration) as error:
        wrong = [f"{type(error).__name__}: {error}"]
    check(not wrong, "a member may put any house on any parcel, and walk in", "; ".join(wrong[:4]) or f"{len(houses.LOOKS)} houses")
    lodging = None if wrong else houses.drawn(scene, scene.Tileset(manifest), world)
    try:
        built = scene.build_scene(world, scene.Tileset(manifest),
                                  {"id": "@guest:localhost", "name": "Guest"})
    except Exception as error:   # the world is not in the shape scene.py knows
        built, reason = None, f"{type(error).__name__}: {error}"
    check(built is not None, "scene of the bundled world", "" if built else reason)
    if built:
        check(len(built["maps"]) == len(world["Maps"]), "maps", len(built["maps"]))
        placed = sum(len(m["groundTiles"]) + len(m["decorations"]) for m in built["maps"])
        check(placed == len(world["Objects"]), "objects placed", placed)
        exits = sum(len(m["portals"]) for m in built["maps"])
        inside = sum(1 for m in built["maps"] if m["mapKind"] == "Interior")
        check(exits == inside, "an exit for each interior", exits)
        shut = scene.unreachable(world, scene.Tileset(manifest))
        check(not shut, "every door can be walked to, no map is walled in", ", ".join(shut))
        hidden = scene.hidden_ground(world, scene.Tileset(manifest))
        porches = sum(1 for m in built["maps"] for b in m["buildings"] if b["frontY"] < b["y"] + b["height"])
        walls = sum(len(m["blockedTiles"]) for m in built["maps"])
        check(not hidden, "who stands on a building's ground is seen, in front of it",
              ", ".join(hidden) or f"{porches} buildings have some, {walls} cells inside their walls block")
        # What one may furnish with: the engine is handed these to place, and
        # live.py takes no other. A piece has its picture in the atlas
        across, down = manifest["atlas"]["width"] // manifest["tileSize"], manifest["atlas"]["height"] // manifest["tileSize"]
        off = [i["key"] for i in built["buildCatalog"]
               if not (0 <= i["x"] and i["x"] + i["width"] <= across and 0 <= i["y"] and i["y"] + i["height"] <= down)]
        check(built["buildCatalog"] and not off, "pieces to furnish with, each drawn from the atlas",
              ", ".join(off) or len(built["buildCatalog"]))
        # Art that is shown is credited, as its licence asks
        check(bool(built["artCredits"]) == bool(art), "the artist is named when there is art, and only then",
              len(built["artCredits"]))
        # Not the engine's either: the houses members may build, and the room
        # inside (web/houses.js)
        built["houses"] = lodging
        # Nor what members carry (web/items.js)
        built["items"] = items.drawn(things)
        # Nor how members are (web/body.js)
        wrong = body.refused(items.KINDS, items.DEEDS)
        check(not wrong, "every food feeds, and every skill is taught by something", "; ".join(wrong) or f"{len(body.FEEDS)} and {len(body.SKILLS)}")
        built["body"] = body.drawn()
        # Nor the animals (web/animals.js)
        built["animals"] = animals.drawn(note.get("animals") if art else None)
        files["scene.json"] = json.dumps(built, separators=(",", ":"))

        # What the live server holds members to (live.py). Where the engine
        # puts a member by itself must be a tile that server takes: where a
        # map is entered, where a door leads back to, and the doors, but for
        # that of a map nobody goes to
        print("live")
        walk = scene.walk(world, scene.Tileset(manifest))
        walk["sayings"] = sayings.walk(scene, scene.Tileset(manifest))
        stand = lambda map_id, tile: (0 <= tile["y"] < len(walk["maps"][map_id]["rows"])
                                      and walk["maps"][map_id]["rows"][tile["y"]][tile["x"]:tile["x"] + 1] == ".")
        barred = {map_id for map_id, m in walk["maps"].items() if m.get("barred")}
        put = ([(m["id"], m["spawnTile"]) for m in built["maps"]]
               + [(p["targetMapId"], {"x": p["targetX"], "y": p["targetY"]}) for m in built["maps"] for p in m["portals"]]
               + [(m["id"], door) for m in built["maps"] for b in m["buildings"] if b["interiorMapId"] not in barred for door in b["entranceTiles"]])
        shut = [f"{map_id} ({tile['x']}, {tile['y']})" for map_id, tile in put if not stand(map_id, tile)]
        check(not shut, "the server takes every tile the engine puts a member on", ", ".join(shut) or len(put))
        # The same furniture on both sides, by the same ids: a piece only one
        # of them knows could be seen and not moved, or moved and not seen
        known = {item["key"] for item in built["buildCatalog"]}
        seen = {m["id"]: {o["id"] for o in m["groundTiles"] + m["decorations"]
                          if o["definitionKey"] in known and o["zIndex"] in scene.LAYERS.values()} for m in built["maps"]}
        apart = sorted(known ^ set(walk["catalog"])) + [m for m in seen if seen[m] != set(walk["maps"][m]["pieces"])]
        check(not apart, "the page and the server know the same furniture",
              ", ".join(apart) or sum(len(m["pieces"]) for m in walk["maps"].values()))
        # The same parcels too, and nothing of the world on them: what stands
        # there would be of whoever claims it
        claimable = {p["id"] for m in built["maps"] for p in m["plots"] if p["claimable"]}
        kept = {parcel_id for m in walk["maps"].values() for parcel_id in m["parcels"]}
        check(claimable == kept == {str(p["Id"]) for p in parcels}, "the page and the server know the same parcels", len(kept))
        # And the same houses: a wall only one of them knows is walked
        # through on one side
        if lodging:
            walk["houses"] = houses.walk(scene, scene.Tileset(manifest), world)
            apart = [key for key in walk["houses"]["looks"].keys() ^ {item["key"] for item in lodging["looks"]}]
            apart += [item["key"] for item in lodging["looks"] if walk["houses"]["looks"].get(item["key"]) != item["house"]]
            apart += ["the room"] if {o["id"] for o in lodging["inside"]["groundTiles"] + lodging["inside"]["decorations"]
                                      if o["definitionKey"] in known and o["zIndex"] in scene.LAYERS.values()} != set(walk["houses"]["inside"]["pieces"]) else []
            apart += ["the parcels"] if not walk["houses"]["parcels"] == lodging["parcels"] or set(lodging["parcels"]) != kept else []
            taken = {p["inside"] for p in lodging["parcels"].values()}
            apart += ["the ids of the rooms"] if len(taken) != len(kept) or taken & set(walk["maps"]) else []
            check(not apart, "the page and the server know the same houses", ", ".join(apart) or len(lodging["looks"]))
        # And the same grounds and walls: the page sends their names
        apart = sorted({ground["key"] for ground in built["paint"]["grounds"]} ^ set(walk["paint"]["grounds"]))
        apart += sorted({wall["key"] for wall in built["buildWallSets"]} ^ set(walk["paint"]["walls"]))
        styles = {style for m in [*walk["maps"].values(), *([walk["houses"]["inside"]] if lodging else [])] for _, _, style in m["walls"]}
        apart += sorted(styles - set(walk["paint"]["walls"]))
        check(walk["paint"]["grounds"] and walk["paint"]["walls"] and not apart, "the page and the server know the same grounds and walls",
              ", ".join(apart) or f"{len(walk['paint']['grounds'])} and {len(walk['paint']['walls'])}")
        # What members carry, and where it lies about by itself: each place
        # has room for all of its own, many times over
        walk["items"] = items.walk(built, scene.Tileset(manifest), plan["village"], lambda map_id, x, y: not stand(map_id, {"x": x, "y": y}),
                                   walk["paint"]["grounds"])
        walk["body"] = body.walk()
        # A deed is done at pieces there are, and a book read from a list there is
        apart = [f"nothing is called {start}" for start in sorted({start for deed in items.DEEDS.values() for start in deed[0] or ()})
                 if not any(key.startswith(start) for key in walk["catalog"])]
        apart += [f"no list of sayings.py is called {items.READ}"] if items.READ not in walk["sayings"]["lines"] else []
        apart += [f"there is no {start} to begin with" for deed in ("fish", "open", "grill") for start in items.DEEDS[deed][0]
                  if not any(piece[0].startswith(start) for m in walk["maps"].values() for piece in m["pieces"].values())]
        check(not apart, "what one does with things has where to be done", "; ".join(apart) or len(items.DEEDS))
        room = {place: sum(sum(rows[2::3]) for rows in maps.values()) for place, maps in walk["items"]["spots"].items()}
        lie = {place: sum(many for found, many in walk["items"]["found"].values() if found == place) for place in room}
        check(all(room[place] >= 5 * lie[place] for place in room), "there is ground for what lies about by itself",
              ", ".join(f"{lie[place]} on the {room[place]} tiles of the {place}" for place in room))
        # The animals, each where it can live and go, by quarters of a tile
        def shut(map_id, x, y):
            rows, (left, top, wide, high) = walk["maps"][map_id]["quarters"], scene.FEET
            under = [(int(4 * y) + top + dy, int(4 * x) + left + dx) for dx in range(wide) for dy in range(high)]
            return any(not (0 <= row < len(rows) and 0 <= column < len(rows[0])) or rows[row][column] != "." for row, column in under)
        tile = manifest["tileSize"]
        wrong = animals.refused(built, shut, {item["key"] for item in items.KINDS}, note.get("animals", {}) if art else None,
                                valours | forest_cells(note.get("forest") or {}) | {tuple(at) for at in (things or {}).values()},
                                manifest["atlas"]["width"] // tile, manifest["atlas"]["height"] // tile)
        check(not wrong, "every animal has its pictures, and a place to live that it can go about", "; ".join(wrong[:6]) or f"{len(animals.animals())} of {len(animals.FAUNA)} kinds")
        without = [key for key in animals.FAUNA if not (HERE / "web" / f"fauna-{key}.js").is_file()]
        check(not without, "every kind of them has its script", ", ".join(without))
        walk["animals"] = animals.walk()
        files["walk.json"] = json.dumps(walk, separators=(",", ":"))
        # rooms.json: the Matrix room said on each map. Its maps are this
        # world's: a newer world with other ids must not open the wrong room
        try:
            rooms = json.loads((HERE / "rooms.json").read_text(encoding="utf-8"))["maps"]
            strange = sorted(set(rooms) - set(walk["maps"])) + sorted(
                key for key, room in rooms.items()
                if not (isinstance(room, dict) and re.fullmatch(r"![^\s:]+:[^\s]+", str(room.get("room")))))
        except (OSError, ValueError, KeyError, TypeError) as error:
            rooms, strange = {}, [f"{type(error).__name__}: {error}"]
        check(not strange, "rooms.json names a room for maps of this world only", ", ".join(strange) or len(rooms))

    if problems:
        print(f"\nNO build: {len(problems)} problem(s)", file=sys.stderr)
        for problem in problems:
            print("  - " + problem, file=sys.stderr)
        sys.exit(1)

    # Only now: a source the rules do not fit leaves nothing behind
    out.mkdir(parents=True, exist_ok=True)
    for path, text in files.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    for path, data in binaries.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    shutil.copyfile(upstream / LICENSE, out / "engine" / "LICENSE")
    (out / "engine" / "SOURCE").write_text(
        "The scripts of this directory are the village runtime of Valour\n"
        f"(https://github.com/Valour-Software/Valour, commit {COMMIT}),\n"
        "under the GNU Affero General Public License version 3 (LICENSE), as\n"
        "changed by village/build.py of https://github.com/CosmosOS/chat.gocosmos.org.\n", encoding="utf-8")
    for page in sorted((HERE / "web").iterdir()):
        shutil.copyfile(page, out / page.name)
    # What this build is called, by all that a page loads of it: a page left
    # open asks whether the site still has the one it is of (web/update.js).
    # walk.json is the live server's, and changes nothing for a page
    told = hashlib.sha256()
    for path in sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()):
        if path != "walk.json":
            data = (out / path).read_bytes()
            told.update(f"{path}\0{len(data)}\0".encode() + data)
    build = told.hexdigest()[:12]
    page = out / "index.html"
    page.write_bytes(page.read_bytes().replace(BUILD_SLOT, b'data-build="%s"' % build.encode()))
    (out / "build.txt").write_text(build + "\n", encoding="utf-8")
    alive = ([f"{len(manifest['frames'])} picture{'s' if len(manifest['frames']) > 1 else ''} that "
              f"move{'' if len(manifest['frames']) > 1 else 's'}"] if manifest.get("frames") else []) \
        + ([f"{len(manifest['sway'])} that sway"] if manifest.get("sway") else [])
    print(f"{len(files) + len(binaries) + 3} files made and {len(list((HERE / 'web').iterdir()))} of web/ in {out}, "
          + ("with the atlas of " + str(art) if art else "without artwork")
          + (f" ({', '.join(alive)})" if alive else ""))


if __name__ == "__main__":
    main()
