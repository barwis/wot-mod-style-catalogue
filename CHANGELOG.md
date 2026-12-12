# Changelog

Every released version, newest first. Each one is built for a named World of
Tanks client; the client version is in the package's file name.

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
