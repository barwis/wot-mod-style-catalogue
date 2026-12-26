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
      shop.py                         prices on the customization screen, from the game's client
      store.py                        opens the game's built-in Store (an address, no requests)
      preview_screen.py               drives the game's style preview screen; builds the details
      preview.py                      fallback preview: dresses the garage tank directly
      heading.py                      the tank's heading shown over the preview screen
      menu_button.py                  the hexagon in the garage that opens the panel
      ui_bridge.py                    the panel's window, its view model, the Esc key
      greeting.py                     the one message in the garage's message list
      updates.py                      asks GitHub whether a newer release is out (web request)
      settings.py                     _seen.json: the chosen view, the favourites
  gui/gameface/style_catalogue/
    index.html, styles.css, app.js    the panel
    heading.html, heading.css, heading.js   the heading
    button.html, button.css, button.js      the hexagon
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

**Everything reaches the page through the view model**, as three JSON
strings. The page reads no file of its own.

- `catalogue` is the style list, about 1,500 of them: the facts that do not
  change while the client runs, which is to say id, name, description, icon,
  seasons, vehicle limits. `_CATALOGUE_KEYS` in `ui_bridge` is the list.
  It is set before the view is built, so it is there in the page's first
  callback, and it is sent again only if it ever differs.
- `payload` is the state for the selected tank: which styles fit, which are
  owned, which are rented, and the customization screen's prices.
  `applyState` in `app.js` lays it over the catalogue, so anything the state
  carries must not also be in `_CATALOGUE_KEYS`.
- `detail` describes the style on the preview screen, including what the
  footer button may do.

The catalogue used to be a file, `_data.js`, written into `res_mods` and
pulled in by a script tag. That is why it is not one any more: **the client
builds its `coui://` index at startup**, and the mod cannot write the file
until it is running, so on the first start after an install the file was on
disk and not in the index. The panel came up empty and fixed itself on the
second start. Writing the file again during the session does not help; an
index built once is built once.

**The page talks back** through four view model commands: `onPreview`,
`onApply`, `onClose` and `onView`, the last of which reports which of the two
views the player switched to. The hexagon is a separate page with two of its
own, `onClick` and `onHover`.

**Preview.** `preview_screen.open_preview` opens the game's own style preview
screen (`event_dispatcher.showStylePreview`), or swaps the style in place when
that screen is already open. A short timer notices when the player leaves the
screen.

**The hexagon** (`menu_button.py`) sits at the end of the garage's row of
crew / vehicle / customization buttons and opens the panel. It cannot join
that row: the three are a closed set in the client's compiled hangar bundle,
which looks each id up in a fixed table and asserts on one it does not know.
So it is a small window of our own, placed from measurements of the row and
drawn with the game's own plate art. Three things about it are easy to get
wrong:

- **The window is the hexagon, and no bigger.** A Wulf window takes the
  mouse over its whole rectangle whatever the page asks for with
  `pointer-events`, so every spare pixel is a pixel of garage the player
  cannot click, drag or rotate. The plate art is a hexagon filling 0.5333 by
  0.6000 of a square canvas, so the window is that visible hexagon and the
  art overflows it invisibly.
- **The hover explanation is the game's own tooltip**, not one of ours:
  `DecoratedTooltipWindow` around `SimpleTooltipContent`, which takes a
  header and a body. Python opens it after the 400 ms the game itself waits.
  Reimplementing it is not worth it - the panel, the type and the fade are
  all details to get wrong.
- **It follows the lobby's visible state.** The hangar view stays loaded
  under every other screen, so asking whether it exists always says yes.
  What tells the screens apart is `LobbyStateMachine.visibleState`: the
  garage is `subScope/subLayer/hangar/{root}` and everything else has its
  own. The hexagon subscribes to `onVisibleRouteChanged` to follow it.

**Apply and Buy** never complete anything. Both open the customization screen
with the style fitted or picked, and the player confirms there.

**The Store.** `store.py` builds the address of a page in the client's
built-in Store and hands it to the client's own `showIngameShop()`. That is
the whole module: no token, no sign-in, no request, no cache. The panel's
Store button is the one caller.

Up to 0.1.7 it was a price lookup instead: it read `config.js` at the Store
page's address for the server's address, signed in with the token the client
gives its own Store page (`IWebController.getAccessTokenData`) and read three
product lists. That was removed in 0.1.8, because the interface is not public
and where the token travels cannot be stated for every region. Rules to keep:

- **No module may make a request to the Store, signed in or not.** The only
  network call in the mod is the GitHub version check in `updates.py`: one
  `BigWorld.fetchURL` in the whole of `mod/`. Keep it that way:
  `grep -rn fetchURL mod/`.
- The mod never asks the client for a web access token.
- Prices come from the game's client, through `shop.py`. A price the client
  does not give is a price the panel does not show.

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

## Where the mod reaches into the client

Three things are monkey-patched. They are the first to break when the client
changes, so they are collected here; each is installed late, removed again,
and wrapped so that a failure costs one feature rather than the garage.

| What | Where | Why |
| --- | --- | --- |
| `HangarVehicleAppearance._getActiveOutfit` | `preview.py` | Dresses the garage tank in a style without buying it. The fallback preview, for when the game's preview screen is not used. |
| `_StylePreviewStateProto.getNavigationDescription` | `preview_screen.py` | Puts the mod's name in the breadcrumb over the preview screen instead of "Style Preview". Returns the game's own text whenever the screen on display is not ours, so the game's own preview flows are untouched. |
| `game.handleKeyEvent` | `ui_bridge.py` | Esc closes the panel and the preview screen together. Installed while the garage is up and taken out again for battle; if another mod has put its handler in front since, ours stays and passes every key on. |

Note that older key hooks from earlier hot reloads stay chained in front
until the client restarts, so a key you have just removed can appear to
still work.

Nothing is patched to follow the screen. The client recreates the graphics
device for a new resolution or a switch between full screen and window, then
calls everything in `gui.g_guiResetters`; `core.py` adds itself to that set,
which is how the game's own views hear about it. The interface scale is the
exception, because changing it recreates nothing, so `core.py` also listens
to the client's `interfaceScale.onScaleExactlyChanged`. Both end in
`relayout()` on each of the three windows. It runs three times, a moment
apart: the client reports the new sizes over the moment that follows rather
than at once, and the set is unordered, so the client's own scale manager
may not have run yet when ours does. Registration sweeps out any resetter
left behind by an earlier load of the module, which a hot reload would
otherwise leave calling into dead code for ever.

## The hangar's breakpoints

The mod puts three windows on the screen and places all of them by hand, so
it has to know where the garage puts its own furniture. The garage does not
scale smoothly with the screen. It steps through five breakpoints and its
stylesheet gives the same element a different size in each, in `rem`; at
interface scale 1 one rem is one pixel, and the interface scale is the
multiplier. `ui_bridge.breakpoint_name()` works out which one the screen is
in, following `calculateMedia` in the client's hangar bundle.

| breakpoint | needs | button box | plate art | centre to centre |
| --- | --- | --- | --- | --- |
| extraSmall | 1280x768 | 56 | 96 | 56 |
| small | 1366x768 | 56 | 96 | 56 |
| medium | 1600x900 | 56 | 96 | 56 |
| large | 1920x1080 | 64 | 120 | 74 |
| extraLarge | 2560x1440 | 64 | 120 | 74 |

Two details are easy to get wrong. The client counts the breakpoints the
screen's width reaches and those its height reaches, and lays the hangar out
by whichever side reaches fewer, so a wide but short screen is laid out as a
short one. But parts of the chrome ignore that and follow the width alone,
through the client's `mediaLargeWidth` and `mediaExtraLargeWidth` classes;
the top and bottom bars are among them, which is why `width_breakpoint()`
exists beside `breakpoint_name()`.

Numbers taken from the client's own stylesheets carry the rule they came
from in a comment, so they can be checked against the client again after a
patch. The one number that is measured rather than read is how high the
button row sits above the foot of the screen: the row sits on top of the
loadout panel, the carousel and the footer, each with breakpoint sizes of
its own, so reconstructing it would mean reconstructing the whole bottom of
the garage.

Nothing is placed once. A new resolution, a switch between full screen and
window, and a new interface scale all move everything the mod measured
itself against; see the relayout note under "Where the mod reaches into the
client".

## Sizes, the interface scale, and rem

Every stylesheet the mod ships is written in `rem`, and one rem is one pixel
of the design. The renderer sets the page's root font size to the interface
scale -- it reports `1px` at scale 1 -- and the mod sets it too, from the
scale carried in the published state, so a page never depends on the
renderer having got there first.

Write new CSS in `rem`, not `px`. A fixed pixel size does not grow with the
lobby, and the panel spent five versions with text that stayed 13 pixels
tall however large the screen got.

Two places still work in pixels, correctly:

* the view's own box (`resizeViewPx`, and the inline width and height on
  `html`, `body` and the panel), which the mod has already scaled;
* anything worked out from `getBoundingClientRect`, which is in the page's
  pixels. A design constant added to one of those -- the scrollbar's
  padding, the tooltip's margin from the edge -- has to be scaled to match,
  which is what `px()` in `app.js` is for. Constants that only meet other
  design units, like the grid's gaps, stay unscaled and are turned into rem
  at the end.

### Which scale to believe

`ISettingsCore.interfaceScale` is asked first, because something has to
answer before the page exists, but it is not the last word. On a 4K screen a
player reported the panel sitting short of the right edge with a band of
empty screen beside it: the mod had sized the window from the settings and
the renderer drew the page about a third narrower inside it. The page now
measures its own scale and reports it through the `onGeometry` command, and
`_ui_scale` returns that from then on. It is the renderer's own number, so
it cannot disagree with what the player sees.

The state carries that scale to the page as well, so the box and what is
drawn inside it are always worked out from the same number.

## The garage, and screens that stand where it stands

The hexagon is shown only on a garage. The client's own `isHangarState` is
not enough on its own: it tests `state.getFlags() & LobbyStateFlags.HANGAR`
(128), and that flag marks a screen standing *where* the garage stands. Of
the 302 states the lobby registers, 21 carry it and only 14 are garages. The
Winter Raid board (`grinchMode/gameBoard`), Holiday Ops, Story Mode, the
vehicle hub, maps training and the legacy hangar all carry it too, and the
hexagon was drawn over every one of them.

What tells them apart is in `menu_button._stands_where_the_row_is`:

* the garage with nothing on top of it is the state the client generates
  with `{root}` at the end of its id -- `subScope/subLayer/hangar/{root}`,
  and one each for Frontline, Last Stand, Ranked, Ranked Light and Fun
  Random. The loadout screens are siblings of it, which is the distinction
  the 0.1.2 fix turned on;
* the garages with no `{root}` of their own, Steel Hunter's and the legacy
  one, have a view key whose name ends in `hangar`. The impostors do not:
  the Winter Raid board's is `gameBoard`, Holiday Ops' is `holidayOps`,
  Story Mode's is a number, maps training has none.

To check the list again in a running client, walk
`getLobbyStateMachine().getRecursiveChildrenStates()` and print each state's
`getStateID()`, `getFlags()` and `getViewKey()`.

## Gameface notes

Gameface is not a browser. The gaps are not a matter of the engine being
old: it is a game UI renderer, and what it carries is roughly the layout
model of CSS 2.1 and flexbox, plus the parts of CSS 3 that make interfaces
move -- transitions, transforms, animations and keyframes, all of which the
client's own pages lean on heavily. What it leaves out is mostly the newer
layout work, grid above all. So "too old a CSS" is the wrong way to guess at
a failure, and the right question is whether the client's own pages use the
thing: `gui-part1` to `gui-part4` hold 532 stylesheets and they settle most
of these arguments in a single grep.

What this mod ran into:

- No scrollbar is drawn for a scrolling element; the panel draws its own.
  It does still keep part of a row back for the scrollbar it will not draw,
  about 15px of it, and a percentage width is resolved against the box
  before that is taken out. A row of three tiles at 31% each therefore
  measured as fitting and then wrapped to two. The grid's tiles are sized in
  whole pixels for that reason, in `applyGrid()`, and the margin that covers
  the reserve is `SCROLL_MARGIN`.
- `display: grid` is not honoured: a grid container lays out as a single
  column. `display: flex` with `flex-wrap: wrap` and `gap` does work, and
  that is what the grid view is built from. The client agrees: `display:
  grid` appears zero times in all 532 stylesheets of `gui-part1` to
  `gui-part4`. Treat it as absent.
- The `flex` shorthand is ignored. `flex: 0 0 48%` left the cards free to
  shrink and a row of forty hairlines is what that looked like. The
  longhands (`flex-grow`, `flex-shrink`, `flex-basis`) and `width` with
  `min-width` and `max-width` are all honoured, so the grid writes the
  width several ways over and one surviving is enough.
- A size set on an element is not readable back in the same turn. Setting
  the panel's width and then measuring it returns the width it had before,
  which once put a 255px tile in a 420px panel. Work from the number you
  are about to set, not from the page.
- **Transitions and transforms are supported**, whatever a failure may
  suggest. The client's own Gameface pages use `transition:` 2,323 times,
  `transform:` 10,570 times and `@keyframes` 4,500 times, including
  `transition: opacity .3s ease-in, transform .3s ease-in`; its JavaScript
  sets `style.transform` inline 185 times. So a transition that does not run
  is this mod's bug, not a missing feature.

  The favourites re-sort refused to animate twice, and neither time was the
  renderer's doing. Both versions measured each card's **new** position with
  `getBoundingClientRect()` in the same turn as the DOM reorder that caused
  it. By the rule two bullets down, the answer was still the old position,
  so every card came out as having moved zero pixels, the list of things to
  animate was empty, and the cards simply appeared in their new places. The
  first version was blamed on `transition`, the second on `top`/`left`.
  Neither was at fault.

  Those two wrong diagnoses cost more than the bug. What ended it was
  measuring instead of guessing: see "Finding out what the renderer
  honours" below.

  The fix is not to measure. Reordering a list does not move the places a
  card can sit; it changes which card sits in which. So a card's
  destination is where the card that held that place was, which was
  measured before anything moved. `slideFrom()` in `app.js` works that out,
  offsets each card back to where it was with `top` and `left` -- the cards
  are already `position: relative` -- and walks them home with its own
  `requestAnimationFrame` loop.
- Mouse wheel `deltaY` has the opposite sign from browsers.
- **The stale-geometry rule bites hardest right after a DOM change**, not
  only after setting a size. Move, insert or remove an element and every
  measurement of what that did is a frame or two behind. If code needs to
  know where things ended up, it either waits two frames -- by which time
  the player has seen them arrive -- or works it out without asking.
- Element sizes are only right a frame or two after the page changes, so
  measuring is deferred with two `requestAnimationFrame` calls.
- View model string properties can arrive wrapped as `{ value: ... }`.
- The view sizes itself: the page calls `viewEnv.resizeViewPx`, and scales by
  `viewEnv.getScale()` for the interface scale setting. `getScale` is the
  interface scale and nothing more: for the mod's views one rem is one pixel
  at scale 1, whatever the resolution. The garage's own sizes change with
  the resolution because its stylesheet says so, not because the engine
  scales it; see "The hangar's breakpoints".
- Game images are addressed as `img://gui/maps/icons/...`, the mod's own
  files as `coui://gui/gameface/style_catalogue/...`.

## Finding out what the renderer honours

The page cannot tell anyone anything. Gameface's console does not reach
`game.log`, and this client opens no devtools port -- the only listening
port the game process has is the development REPL's own 2222. So a question
about the renderer gets answered by guessing, and guessing about this
renderer has a poor record: the favourites slide was diagnosed wrongly twice
and shipped broken twice before anyone measured anything.

Two ways to measure, both cheap:

- **Ask the client's own pages.** `gui-part1` to `gui-part4` hold 532
  stylesheets and a great deal of JavaScript, and a `zipfile` script over
  them settles most questions in a minute. `display: grid`: zero uses, so it
  really is absent. `transition:`: 2,323 uses, `transform:`: 10,570,
  `@keyframes`: 4,500, and 185 places where the client's own JavaScript sets
  `style.transform` inline. Features WG leans on are not the ones missing.
- **Ask the running client.** Add a sixth command to the view model whose
  handler does nothing but `BigWorld.logInfo` what the page hands it, add a
  function to `app.js` that measures something and calls it, deploy, and
  read `game.log`. Build it, use it, take it out again, and put `commands=`
  back to 5 -- that number is kept in step by hand and nothing checks it.

  It is perhaps thirty lines and twenty minutes, and on 2026-12-12 it
  settled in one run what two rounds of guessing had got wrong:

      relative top:40px moved 40px | inline transform translateY(40px) moved 40px
      stylesheet transition: midway 48px, settled 284px
      requestAnimationFrame fired 44 times

  Everything worked. The bug was in the mod. Build the probe before the
  first guess, not after the second.

## The greeting, the version check, and what they may not say

`greeting.py` puts one message into the garage's service channel
(`gui.SystemMessages.pushMessage`) once per login. `settings.py` owns
`_seen.json` under `mods/configs/style_catalogue/`, which is where the
player's choice of list or grid is kept and the styles they have starred,
which is why every write merges rather than overwrites: the keys are written
at different moments by different code.

**Once per login, not once per version.** Until 0.1.5 the greeting was once
per version, gated on a `greeted` key in that file. The owner asked for every
login instead, so that word of a new release is not seen once and missed. What
holds it to one message is the module-level `_said` in `greeting.py`, which
lives as long as the client's Python does; coming back to the garage from a
battle re-enters the lobby and does not clear it. `greeted` is still written
to the file by nothing and read by nothing -- it is left there so an older
build downgraded onto still behaves as it did.

**The version check.** `updates.py` asks
`https://api.github.com/repos/<repo>/releases/latest` and compares `tag_name`
to `VERSION`. The greeting waits for that answer and then pushes one message,
rather than pushing a greeting and correcting it a second later; a backstop
`BigWorld.callback` pushes the message anyway if the fetch never calls back.
Three things about the endpoint, each of which silently breaks the check:

- **GitHub answers 403 to a request with no `User-Agent` header.** Confirmed
  from the command line: 200 with one, 403 with none.
- `/releases/latest` is the newest **full** release and skips prereleases,
  which is wanted: a prerelease is not something to push at every player.
- That path does not redirect, and whether `fetchURL` follows a redirect has
  never been tested here. Keep the URL exact.
- **`fetchURL` caches, and a revalidated answer arrives as 304 with the body
  still in it.** In the live client the first call of a session answered 200
  and every call after it answered 304 with the full 4925-byte release in
  `body`, parsing to `tag_name=u'v0.1.4'`. The first version of the check
  treated anything but 200 as a failure, so it worked once per client run and
  then quietly did nothing; the log said
  `GitHub did not answer the version question (HTTP 304)` and nothing else
  was wrong. 200 and 304 are both answers. `Cache-Control: no-cache` was
  tried and does not stop it.

A tag is a string from the internet and is pasted into the client's markup,
so `_tag()` admits only `[0-9A-Za-z.-_]`, at most 24 characters, and the
update line's link is built from the mod's own constant rather than from the
`html_url` in the answer. The comparison is number by number, so 0.1.10 beats
0.1.9, and anything unparseable counts as zero and therefore as not newer:
the mod stays quiet rather than sending a player after something that may not
exist. Both of those, and the message in all four of its shapes, can be
checked outside the game by stubbing `BigWorld` -- which is how they were
checked before the client ever ran them.

It lives under `mods/` rather than `res_mods/<client version>/`, where it was
until 0.1.4, because that path has the client version in it and a patch
leaves the file behind. Losing a view preference that way costs nothing;
losing a list of favourites the player built by hand does. `settings.ensure()`
runs once at `core.start()`, carries the old file across if it finds one, and
otherwise creates an empty one, so that the file exists from a player's first
launch rather than from whenever something first writes to it.

It names the project's page and asks for nothing, and that line is drawn
deliberately.
Wargaming's mod rules, <https://wgmods.net/pages/terms_of_use_en>, say that a
mod which "contains advertising or enables advertising in the game client" is
to be stopped and reported, with the consequence falling on the players rather
than the author, and separately that "Mods shall be distributed for free" and
not "against other material and (or) non-material remuneration". Those terms
bind anyone developing a mod for the game, not only those publishing on the
Hub.

So no donation link and no appeal for money goes in the client, ever. The
repository URL does go in, because where a mod came from and where to report a
problem with it is information about the mod rather than a promotion of
anything, and a player who cannot tell where their mod came from is worse off.
It is plain text: nothing in the mod opens a browser. The support links live
on that page, outside the client. Keep that line where it is.

The version comes from `VERSION` in the package's `__init__.py`, which is the
one place it is written down: `tools/build_wotmod.py` reads it from there to
name the package and fill in `meta.xml`.

Two things about that message were settled by pushing candidates into a
running client and looking at them, not by reading the client's source:

- **A link only works written `<a href="event:https://...">`.** A plain
  `<a href="https://...">` is drawn underlined, exactly like a link, and then
  does nothing at all when it is clicked; `target="_blank"` behaves the same
  way. All three were pushed side by side and clicked. Rendering is not
  working, and the underline will lie to you.
- **The text styles come from `gui.shared.formatters.text_styles`**, so the
  message is dressed like the game's own: `middleTitle` for the name,
  `neutral` for the version, `standard` for the lead-in. The next size up,
  `highTitle`, starts to dominate the panel, and `promoTitle` looks like a mod
  shouting. If those helpers ever move, `_styles()` falls back to plain text
  rather than raising.

## Conventions

- **Icons come from the game.** Every icon in the panel is a file from the
  client's `gui/maps/icons`, addressed at run time. The repository contains no
  game assets, and should not gain any.
- **Every icon explains itself** on hover. Inside the panel that is a
  `data-tip` attribute; the garage hexagon uses the game's own tooltip
  window instead, so that it matches the buttons beside it.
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

**Test the package on a client with no development install.** A development
install differs from a package in ways that are invisible until you look: it
has loose `.py` files beside the `.pyc` ones, it may have leftovers from an
older layout, and for a long time it had a `_data.js` that a fresh install
would not. The first-start empty panel lived in that gap for weeks and was
found only by moving the development install aside and starting the game.

After writing the package, the build script checks it against those lists and
stops if it finds an extra file, a missing file, a compressed entry or a
development file.

## Publishing a release

1. Set `VERSION` in `mod/scripts/client/gui/mods/style_catalogue/__init__.py`,
   which the build script reads. `WOT_VERSION` in `tools/build_wotmod.py` is
   the client the build is made for; bump that only when the mod has been
   tested on a newer one.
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
