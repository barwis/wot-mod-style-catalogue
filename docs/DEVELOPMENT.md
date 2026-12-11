# Developing Style Catalogue

How the mod is put together, and how to change it without restarting the
client for every edit.

## Layout

```
mod/                                  what ships, laid out as the game's res/ folder
  scripts/client/gui/mods/
    mod_style_catalogue.py             entry point: init() and fini(), nothing else
    style_catalogue/
      core.py                         lifecycle, events, what Apply and Buy do
      styles_data.py                  the style list, from the game's item caches
      shop.py                         offers on the customization screen; merges in the Store's
      store.py                        offers in the Store and the bond store (web requests)
      preview_screen.py               drives the game's style preview screen; builds the details
      preview.py                      fallback preview: dresses the garage tank directly
      heading.py                      the tank's heading shown over the preview screen
      menu_button.py                  the hexagon in the garage that opens the panel
      ui_bridge.py                    the panel's window, its view model, the Esc key
  gui/gameface/style_catalogue/
    index.html, styles.css, app.js    the panel
    heading.html, heading.css, heading.js   the heading
    button.html, button.css, button.js      the hexagon
    _data.js                          placeholder; the running game writes the real one
  gui/gen_resources/style_catalogue.json   registers the three layouts with the client
dev/                                  never shipped; same layout as mod/
  scripts/client/gui/mods/
    mod_debug_repl.py                 a REPL inside the game, for development
    style_catalogue/hot_reload.py      reloads the whole mod in a running client
tools/
  build_wotmod.py                     builds the .wotmod, or installs into res_mods
  repl_connect.py                     sends code to the REPL; --reload hot-reloads the mod
```

## How it works

The game loads every `scripts/client/gui/mods/mod_*.pyc` at start and calls
its `init()`. The entry point hands over to `core`, which waits for the garage.

**The panel** is a Gameface (HTML, CSS, JS) view in its own Wulf window.
`gui/gen_resources/style_catalogue.json` gives the three pages layout ids,
which Python reads as `R.mods.style_catalogue.views.main()`, `.heading()` and
`.button()`. The client has done this natively since 2.4.1. Layout ids are
only read when the client starts, so a new one needs a restart, not a reload.

**Data reaches the page in two ways:**

- The style catalogue (about 1,500 styles) is too big to push through the
  view model on every change. `ui_bridge` writes it as
  `res_mods/<version>/gui/gameface/style_catalogue/_data.js`, which
  `index.html` loads with a script tag. The page reads it once, when its
  window is created.
- Everything that changes is sent through the view model as two JSON strings.
  `payload` is the state for the selected tank: which styles fit, which are
  owned, the offers, whether the Store's lists are in. `detail` describes the
  style on the preview screen, including what the footer button may do.

**The page talks back** through three view model commands: `onPreview`,
`onApply` and `onClose`.

**Preview.** `preview_screen.open_preview` opens the game's own style preview
screen (`event_dispatcher.showStylePreview`), or swaps the style in place when
that screen is already open. A short timer notices when the player leaves the
screen.

**Apply and Buy** never complete anything. Apply opens the customization
screen with the style fitted. Buy opens that screen, or the product's page in
the Store (`store.open_product`). The player confirms there.

**The Store.** `store.py` is the only module that makes web requests. It takes
the Store page's address from the client, reads `config.js` there for the
server's address, signs in with the token the client gives its own Store page
(`IWebController.getAccessTokenData`), and reads three product lists. `parse()`
is a pure function from one list to offers, which makes it the easy part to
test outside the game. Rules to keep:

- Read only. Nothing in the mod may call a Store endpoint that buys.
- The token is never logged, stored, or sent to any other host.
- This interface is private and undocumented. Expect it to change, and fail
  soft: without it the Shop tab still lists the customization screen's offers.

## Development install

You need the game, and a Python 2.7 interpreter for compiling.

```
python tools/build_wotmod.py --dev --repl --wot-path "D:\Games\World_of_Tanks_EU"
```

This copies the mod into `<game>/res_mods/<client version>/` as `.py` plus
`.pyc`, together with `hot_reload.py` from `dev/`. Files in `res_mods` take precedence over packages, so remove any
installed `.wotmod` of the mod first. Start the game; the mod writes lines
tagged `[StyleCatalogue]` to `<game>/game.log`.

`--repl` also installs `mod_debug_repl`. **It runs any Python code sent to
127.0.0.1:2222, with no authentication.** It is for your own development
machine only. Never package it, never give it to players, and delete
`res_mods/<version>/scripts/client/gui/mods/mod_debug_repl.py` and `.pyc`
when you are done. `build_wotmod.py` refuses to put it in a package.

## Hot reload

After changing Python or the page:

```
python tools/build_wotmod.py --dev --wot-path "D:\Games\World_of_Tanks_EU"
python tools/repl_connect.py --reload
```

`hot_reload.reload_all()` stops the mod, reloads its modules, starts it again
and builds the panel anew. If the panel was open, it reopens on the same
style a few seconds later.

Things worth knowing:

- Gameface reads the HTML, CSS and JS only when the window is created.
  Copying new files is not enough; reload.
- New entries in `gen_resources` need a client restart.
- The REPL runs code on its own thread. Anything that touches the UI belongs
  on the main thread: `BigWorld.callback(0.0, function)`.
- `repl_connect.py --exec "echo(...)"` runs one-off code; `echo` answers to
  the terminal and to `game.log`.

## Gameface notes

Gameface is not a browser. What this mod ran into:

- No scrollbar is drawn for a scrolling element; the panel draws its own.
- Mouse wheel `deltaY` has the opposite sign from browsers.
- Element sizes are only right a frame or two after the page changes, so
  measuring is deferred with two `requestAnimationFrame` calls.
- View model string properties can arrive wrapped as `{ value: ... }`.
- The view sizes itself: the page calls `viewEnv.resizeViewPx`, and scales by
  `viewEnv.getScale()` for the interface scale setting.
- Game images are addressed as `img://gui/maps/icons/...`, the mod's own
  files as `coui://gui/gameface/style_catalogue/...`.

## Conventions

- **Icons come from the game.** Every icon in the panel is a file from the
  client's `gui/maps/icons`, addressed at run time. The repository contains no
  game assets, and should not gain any.
- **Every icon explains itself** on hover, through a `data-tip` attribute.
- **The mod does not act for the player.** No purchase, and no change to a
  tank, without the player confirming on one of the game's own screens.
- **Client code is Python 2.7.** No f-strings, no type hints, `unicode` and
  `str` are different things.
- Calls into the client are wrapped so that a change in the client breaks one
  feature and logs a line, rather than breaking the garage.

## What goes into a release

Players get one file, the `.wotmod` package. It is built, not committed:
`build/` is ignored by git, and the package is attached to a release instead.

The package holds only what the game needs: `meta.xml`, the compiled modules
from `mod/scripts` and the panel's files from `mod/gui`. The lists are
`PYTHON_FILES` and `RESOURCE_FILES` in `tools/build_wotmod.py`. Left out:

- `tools/` and `docs/`, the README and the licence
- everything in `dev/`: the REPL and hot reload
- the `.py` sources (the game loads the `.pyc` files)

After writing the package, the build script checks it against those lists and
stops if it finds an extra file, a missing file, a compressed entry or a
development file.

## Publishing a release

1. Set `MOD_VERSION` in `tools/build_wotmod.py`.
2. Build:

   ```
   python tools/build_wotmod.py
   ```

   A `.wotmod` is a ZIP archive stored without compression, with `meta.xml`
   at its root and the files under `res/`. Each `.py` is compiled with Python
   2.7, and the path recorded in the `.pyc` is relative to `res/`, so no
   folder names from your machine end up in the package. The script prints
   the package's SHA-256 for the release notes.
3. Test the package itself. On a client with **no development install** of
   the mod in `res_mods` (delete `scripts/client/gui/mods/mod_style_catalogue.*`,
   `mod_debug_repl.*`, the `style_catalogue` folders and
   `gui/gen_resources/style_catalogue.json` there), copy the package into
   `<game>/mods/<client version>/`, start the game and go through the panel:
   both tabs, a preview, Apply, Buy.
4. Commit, tag the commit `v<version>`, and create a release from the tag
   with the `.wotmod` attached.
