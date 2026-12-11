# Changelog

Every released version, newest first. Each one is built for a named World of
Tanks client; the client version is in the package's file name.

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
