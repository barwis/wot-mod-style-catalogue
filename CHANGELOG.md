# Changelog

Every released version, newest first. Each one is built for a named World of
Tanks client; the client version is in the package's file name.

## 0.1.8 - 2026-12-26, for client 2.4.2.2

Removed:

- **The signed-in Store price lookup is gone.** Up to 0.1.7 the mod signed in
  to Wargaming's in-game Store web interface with the short-lived access
  token the client gives its own Store page, and read three product lists
  from it (2D styles, 3D styles, customization for bonds) so the panel could
  show Store and bond-store prices, discounts and bundles beside a style. It
  never bought anything and never saved or logged the token.

  It is removed because that interface is not documented or public and there
  is no way to tell a player, region by region, where the client's token
  travels when a mod uses it. `store.py` is now one short file that builds a
  Store page address and calls the client's own `showIngameShop()`: no token,
  no sign-in, no request, no cache.

- With it go the Store and bond-store prices, bundle prices and contents,
  discounts and offer end dates. The Shop tab's note about the Store's offers
  failing to load is gone too, because there is nothing left to load.

Changed:

- **The Shop tab is now the customization screen's own list.** It shows the
  styles that screen sells for the tank in the garage and that you do not
  own, with the prices the game's client gives, in gold and credits. A style
  sold only in the game's Store is no longer listed there: the mod cannot see
  its price and does not pretend to.

- **Buy always opens the customization screen**, with the style picked, and a
  style sold in two currencies still opens a short list to choose from.
  Nothing is bought until you confirm there.

Added:

- **An "Open the Store" button at the top of the Shop tab.** It opens the
  game's built-in Store on its styles section -- 3D styles when the selected
  style is a 3D one, 2D styles otherwise -- so the styles the panel can no
  longer price are still one click away, with the Store's own prices on the
  Store's own page. The mod reads nothing from it.

- The README, [docs/PRIVACY.md](docs/PRIVACY.md) and
  [docs/SHOPPING.md](docs/SHOPPING.md) say all of this, and the mod is down
  to a single network call in the whole of `mod/`: the GitHub version
  check.

## 0.1.7 - 2026-12-24, for client 2.4.2.2

Added:

- **The hexagon can now sit in the garage's own button row**, beside Crew,
  Vehicle and Customization, instead of floating over the screen beside them.
  It is a copy of one of the game's own buttons with the open-book icon in
  it, handed to the row as a child, so the game's stylesheet paints it and
  the row's own layout places it. Nothing is measured and nothing is guessed,
  which is what the old placement did and what it kept getting slightly wrong
  at some screen sizes and interface scales.

  This needs [OpenWG GameFace](https://gitlab.com/openwg/wot.gameface)
  installed -- a third-party mod, not a Wargaming one, that many mods already
  use and that the release zip now ships a copy of. Without it the mod falls
  back to the old floating hexagon and everything else works exactly as
  before. *Run only on the EU client 2.4.2.2 at 3440x1440 with interface
  scale 1.*

  The icon inside the hexagon is asked for only once the button is in the
  page, and asked for again if it has not been drawn. The address of a
  picture is resolved when the element is drawn, and an element that is not
  in the page yet is never drawn, so the first attempt could be dropped and
  never repeated -- an empty hexagon after logging in or after a battle,
  where the row is rebuilt while the client is still busy.

Changed:

- Built for client **2.4.2.2**. Nothing in the micropatch broke the mod.
- The README says which Store API receives the game's web access token, which
  calls are made with it, and that the mod never buys anything and never
  stores or logs the token.

## 0.1.6 - 2026-12-15, for client 2.4.2.1

Fixed:

- **The hexagon no longer sits on top of screens that are not the garage.**
  It was showing over the Winter Raid board, Holiday Ops, Story Mode, the
  vehicle hub, maps training and the legacy hangar. The test was the
  client's own `HANGAR` flag, which turns out to mark a screen that stands
  *where* the garage stands rather than a garage: of the 302 states the
  lobby registers, 21 carry it, and only 14 of those are garages. The test
  now also asks whether the screen is the garage's own -- the `{root}` state
  the client generates for it, or a view whose name ends in `hangar` -- which
  keeps the hexagon on every real garage, Frontline, Ranked, Last Stand,
  Steel Hunter and Fun Random included.
- **The panel's text now grows with the panel.** Every size in the
  stylesheets was a fixed pixel count, so on a screen with the interface
  scale above 1 the panel grew and the text inside it stayed where it was --
  small, and smaller the bigger the screen. The stylesheets are now written
  in rem, like the client's own, and the root font size is the interface
  scale, so text, padding and boxes grow together.
- **The panel sat short of the right edge of the screen on a 4K monitor**,
  with a band of empty screen beside it. The mod worked its width out from
  the interface scale the settings reported, and the renderer drew the page
  at a different scale, so the window was flush right and the panel was not
  flush with the window. The page now measures its own scale and reports it,
  and that is what the mod lays everything out from. *Reported by a player
  on a screen the mod has never run on; the arithmetic is verified at scale
  2, the look is not.*

## 0.1.5 - 2026-12-14, for client 2.4.2.1

Added:

- **It tells you when there is a newer version.** On logging in, the mod asks
  GitHub which release is the newest and says so in the garage's message
  list: either where the project lives, as before, or that a newer version is
  out. The new version's number is a link straight to the releases page, in
  bright green so that it is the thing you see. It does not download or
  install anything; fetching the file and copying it in stays your decision.
  If GitHub cannot be reached the message simply appears without that line,
  and never an error.
- The one request the mod makes goes to `api.github.com` and asks for this
  project's latest release. Nothing about you, your account or your machine
  is sent with it.

Fixed:

- **A tank that takes progression decals only no longer looks like an empty
  collection.** A few vehicles -- the Super Hellcat among them -- accept
  nothing but progression decals, and the game refuses every style in the
  catalogue on them. The panel used to answer that with "You own no styles
  that fit this tank", which reads as a fault in your collection when it is
  nothing of the kind. It now says what is actually true: this tank takes
  progression decals only, and no style can be applied to it.

Changed:

- **The message in the garage now appears at every login**, instead of once
  after each new version was installed, so that word of a new release does
  not go by in a single glance. Coming back from a battle is not a login and
  stays quiet; signing out and back in is one, and greets you again.
- **The hexagon goes grey with the garage's own three.** When the tank is
  away -- out in a battle you have left, or no tank in the garage at all --
  the game dims its crew, vehicle and customization buttons, and the
  catalogue's fourth hexagon now dims with them. It stops lighting up under
  the cursor, stops explaining itself and stops opening the panel, exactly as
  its three neighbours do. It comes back the moment the tank does.

## 0.1.4 - 2026-12-12, for client 2.4.2.1

**If you are coming from v0.1.1, this brings three versions at once.** 0.1.2
and 0.1.3 were written but never published, so everything in their entries
below arrives with this one: the fix for the empty panel on a first start,
the grid view, the wider panel, and the panel remembering which view you
left it on.

Added:

- **Favourites.** Every style you own carries a star in its bottom right
  corner, in the list and on a grid tile alike. Click it and the style is
  kept; click it again and it is not. A starred style rises to the top of
  whichever group it is already in -- the ones made for the tank you are in,
  or the rest -- so that the styles you keep coming back to are the first
  you see. There is no separate Favourites group: a heading would only
  repeat what the gold stars already say, and it would list the same style
  twice.
- **Styles in the Shop have no star.** Favourites are a shortlist of what
  you can put on a tank today, and the Shop tab is already a list of what
  you have not bought. The star above the list goes out with that tab for
  the same reason. A style bought later can be starred then, on the Owned
  tab where it lands.
- **It moves as you watch.** Starring a style slides it to its new place and
  slides the cards it passes down to theirs, leaving a dashed outline for a
  moment in the spot it set off from. Nothing is rebuilt and the scroll
  position is kept.
- **A star above the list**, beside the View buttons, cuts the panel down to
  the starred styles alone. It starts unlit every time the client does: it is
  a way of looking at the list for a moment rather than a way of keeping it.
- The star is the client's own, in the two tints the garage uses for a
  benefit a tank has and one it has not. Nothing is drawn here. An unstarred
  style wears a faint one that brightens as the cursor crosses its card, so
  that a panel of 174 pictures is not also a panel of 174 stars.

Changed:

- **`_seen.json` moved** from `res_mods/<client version>/` to
  `mods/configs/style_catalogue/`, and the mod carries the old file across the
  first time 0.1.4 runs. The old path has the client version in it, so every
  patch left the file behind. That cost nothing while it held a greeting note
  and a view preference; it is not acceptable for a list of favourites the
  player built by hand, one star at a time.
- **The file is created at startup** rather than at the first write, so that
  it exists from a player's first launch instead of depending on whether the
  greeting got through.

Known:

- The applied style keeps the head of its group, above the starred ones:
  what is on the tank right now is a fact about the tank, where a star is a
  preference.
- Unstarring a style sends it back to where the catalogue has it, which is
  usually far enough down the list that it leaves the screen. If it belongs
  past the end of what has been built, it is simply taken out, and arrives in
  its proper place as you scroll on.
- Under the star filter, a style that loses its star leaves the list there
  and then, fading where it stood while the cards below close the gap: a
  list of starred styles has no place for one that is not.
- **Each opening of the panel starts plain**, on the Owned tab with the star
  filter off. The tab and the filter are both ways of looking at the list for
  a moment. The one thing an opening does inherit is List or Grid, which is a
  settled preference rather than a passing one.
- Favourites are kept per game installation, not per account.

## 0.1.3 - 2026-12-12, for client 2.4.2.1

Added:

- **A grid view.** Two buttons at the right of the filter row switch the
  panel between the list it has always had and a grid of pictures. The grid
  shows four styles to a row on a screen that can spare the width and three
  where it cannot, which comes to about a quarter of the scrolling the list
  needs for the same styles. Each tile keeps its name, its badges and its
  price; hovering one brings back its season and the rest of its line.
  Asked for by a player who said the scrolling was the worst part of the
  game's own customization screen.
- **The panel is wider on a wide screen**: 560px from the `large`
  breakpoint up, 420 below it, which is what it was before. The game works
  out both the width and the column count from the lobby's own breakpoints
  and tells the page; the page never guesses.
- **The panel opens the way you left it.** List or Grid, whichever you chose
  last, is kept in `_seen.json` beside the greeting's note and sent to the
  page with everything else. It is written the moment you switch rather than
  when the panel closes, because a battle or a client that stops takes the
  panel away without closing it.

Changed:

- **The View buttons are icons** rather than the words List and Grid: three
  stacked rules and a block of four squares. The client has no list or grid
  icon of its own -- every icon in `gui-part1` to `gui-part4` was searched --
  so these two are drawn in CSS from plain boxes. Each button still says
  which view it is in its hover explanation.
- **The cards line up with the search box above them at both edges.** The
  list reserved 18px at its right against the header's 16, and the grid gave
  up 22, so neither ended where the buttons did. Both now stop 17px from the
  panel's border, and the grid spends whatever the division leaves over on
  the gaps between tiles rather than letting the row fall short.
- The grid does not say which vehicles a style fits, hover included. That
  line can run to a dozen tank names, which is the list view's job.

## 0.1.2 - 2026-12-11, for client 2.4.2.1

Fixed:

- **The panel came up empty on the first start after installing.** It filled
  itself on the second start and stayed filled, so it only ever bit a new
  installation once, which is also why it took so long to find. The style
  list used to be written into `res_mods` as a file and read back by the page
  as a `coui://` resource. The client builds that index when it starts, and
  the mod cannot write the file until it is already running, so on a fresh
  install the file was on disk and not in the index. The list now travels
  through the view model, like everything else the page is shown, and no file
  is written for it at all.
- **The hexagon stayed on screen over the equipment and loadout screens**,
  sitting on top of them. It decided whether the garage was in front by
  matching the lobby's state id against the prefix `subScope/subLayer/hangar`,
  and the loadout screens are under that same branch. It now asks the client
  for the flag that marks the garage's own state.

Changed:

- The mod writes one file now instead of two. `_data.js` is gone;
  `_seen.json` stays.

## 0.1.1 - 2026-12-11, for client 2.4.2.1

Fixed:

- **A style you own but cannot fit on the selected tank said "You do not own
  this style"**, contradicting the badge in the same row that said you own
  two. The badge counts every copy you own, wherever it is. Apply asks the
  narrower question of whether one is free for this tank, and a style bound
  to or worn by another tank answers no. The tooltip now says what is true,
  and names the tank wearing it when the client will say which.

## 0.1.0 - 2026-12-11, for client 2.4.2.1

First release.

- **Owned**: the styles you own that fit the selected tank, the ones made for
  that very tank first.
- **Shop**: the styles on sale that fit the tank and that you do not own yet,
  with their prices, across the three places the game sells styles: the
  customization screen, the Store and the bond store.
- **Preview**: clicking a style opens the game's own style preview screen with
  it on your tank, and shows what the game's style tooltip says beside it.
- **Search** by name or description, forgiving a typo or two.
- One message in the garage's message list the first time a new version runs:
  the mod's name, its version, and a link to the project page.
