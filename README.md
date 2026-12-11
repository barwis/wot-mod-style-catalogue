# Style Catalogue

A garage mod for World of Tanks that lists the styles for the tank you have
selected in one side panel, and shows any of them on the tank with one click.

In the garage, click the open-book hexagon beside the crew, vehicle and
customization buttons.

![The garage, with the mod's open-book hexagon fourth in the row beside the crew, vehicle and customization buttons, and the game's tooltip open on it](docs/screenshot-garage-icon.jpg)

The panel opens on the right. Click a style and the game's own style preview
screen shows it on your tank, with what the game knows about it beside.

![The Owned tab: the styles that fit the selected tank, the ones made for that very tank first, with the chosen style on the tank and its description beside](docs/screenshot-catalogue-owned.jpg)

## What it does

- **Owned** tab: the styles you own that fit the selected tank. Styles made
  for that very tank come first, under their own heading.
- **Shop** tab: the styles on sale right now that fit the tank and that you do
  not own yet, with their prices. It covers the three places the game sells
  styles: the customization screen (gold or credits, including rentals), the
  Store (gold) and the bond store.
- **Preview**: clicking a style opens the game's style preview screen with it,
  on your tank. Beside the description, the screen also shows what the game's
  style tooltip says: concealment bonus, characteristics, which vehicles the
  style suits (with the game's nation and class icons) and which of your
  vehicles wear it.
- **Search** by name or description. It forgives a typo or two in longer
  words.
- **Apply** opens the customization screen with the style already fitted.
  You confirm it there, as usual.
- **Buy** opens the place that sells the style: the customization screen or
  the style's page in the Store. A style sold in several ways (for gold, for
  bonds, in a bundle) gets a short list to pick from; see
  [Styles sold in more than one way](#styles-sold-in-more-than-one-way).

![The Shop tab: styles on sale for the selected tank with their prices, and the list a style sold in several ways opens](docs/screenshot-catalogue-shop.jpg)

**The mod never buys or applies anything by itself.** Apply and Buy only open
the game's own screens, and nothing changes until you confirm there.

It works in the garage only. The panel is closed when a battle starts, and the
mod does nothing in battle.

## Requirements

- World of Tanks, WG client **2.4.1 or newer** (EU, NA, ASIA). Developed and
  tested on the EU client 2.4.2.1.
- No other mods should be needed: since 2.4.1 the client registers a mod's
  layouts itself, from `gui/gen_resources`. (See [Status](#status) for what
  has been tested.)

The Lesta client is not supported.

## Install

1. Download the package for your client:
   [`com.github.style_catalogue_0.1.0_wot_2.4.2.1.wotmod`](https://github.com/barwis/wot-mod-style-catalogue/releases/download/v0.1.0/com.github.style_catalogue_0.1.0_wot_2.4.2.1.wotmod)
   for World of Tanks 2.4.2.1. Other versions, and what changed in each, are
   on the [releases page](https://github.com/barwis/wot-mod-style-catalogue/releases).
   You can also [build it yourself](#building).
2. Copy it into `<game folder>/mods/<client version>/`, for example
   `World_of_Tanks_EU/mods/2.4.2.1/`.
3. Start the game.

To remove the mod, delete that file and the folder
`<game folder>/res_mods/<client version>/gui/gameface/style_catalogue/`
(see [What the mod reads and writes](#what-the-mod-reads-and-writes)).

After a game update, move the file to the new version's folder. A new client
version can break the mod; see [Status](#status).

## Use

| Action | Result |
| --- | --- |
| The open-book hexagon | Opens or closes the panel. It opens on the Owned tab, with the preview screen on the style the tank is wearing. |
| **Esc**, or the panel's close button | Closes the panel and the preview screen: back to the garage. |
| Click a style | Shows it on the preview screen. |
| **Apply** (Owned tab) | Opens the customization screen with the style fitted. |
| **Buy** (Shop tab) | Opens the screen or Store page that sells the style, or a list when there are several. |

Hovering over an icon or a price explains it.

## Styles sold in more than one way

The game often sells the same style in several ways at once. A style can be
on sale on its own for gold in the Store, on its own for bonds in the bond
store, on the customization screen, and inside a bundle with other items.
The Shop tab shows all of them.

**On the card**, each offer has its own price with its currency's icon, up to
three per card:

- A price marked **bundle** is the price of a whole bundle that contains the
  style, not of the style alone.
- A discounted offer shows the old price struck through before the new one.
- A price you cannot pay right now is red.

Hovering over a price says where the offer is sold.

**The Buy button** depends on how many offers the style has:

- One offer: Buy opens the place that sells it.
- Several offers: Buy opens a short list, one row per offer, with the style
  on its own first and the bundles after it.

For a style sold for bonds and also in a bundle, the list looks like this:

| Price | Where |
| --- | --- |
| 450 bonds | Bond store |
| 1,600 gold | Bundle: *name of the bundle* |

The other rows you can meet are **Store** (the style on its own, for gold) and
**Customization screen** (with "for N battles" when it is a rental).

Click a row to open that offer: the style's page or the bundle's page in the
Store, or the customization screen with the style picked. A bundle's page
lists everything else that comes with it. Click anywhere else to put the list
away.

The mod shows what each offer costs; it does not judge which is the better
deal. As everywhere else, nothing is bought until you confirm on the game's
own screen.

## What the mod reads and writes

A mod that touches the Store deserves a plain account of what it does.

**From the game client**, the mod reads the style catalogue, which styles you
own, your balance of gold, credits and bonds (only to tell whether you can pay
a price; one you cannot pay is shown in red), and the styles on sale on the
customization screen.

**From the Store's server**, it reads three product lists: 2D styles, 3D
styles and customization for bonds. The game's Store is a web page inside the
client; the mod asks the Store's server for the same lists that page shows.
To do so it signs in the way the page does, with the short-lived token the
client hands to its own Store page. Concretely, it makes these requests and no
others:

- `GET <store page host>/config.js`, to learn the address of the Store's server
- `POST <store server>/auth/login`, with the token
- `GET <store server>/api/products/styles_2d`, `/styles_3d` and
  `/customization4bons`

The lists are kept for 15 minutes and read again when the panel is opened
after that. The mod does not log or store the token, sends it nowhere else,
and never calls anything that buys. All of this is in one file:
[`store.py`](mod/scripts/client/gui/mods/style_catalogue/store.py).

These Store requests are **not a documented, public interface**. Wargaming has
not reviewed or approved this mod. Whether a mod may read the Store's lists
this way is a question for Wargaming; if you publish a build of this mod,
submit it for review first. Without the Store's answer the mod still works:
the Shop tab then lists only the styles sold on the customization screen, and
says so.

**On disk**, the mod writes one file, in the game folder:
`res_mods/<client version>/gui/gameface/style_catalogue/_data.js`. It holds the
style list the panel shows, including which styles you own. It never leaves
your computer.

The mod sends nothing to anyone other than Wargaming's own Store hosts, as
listed above.

## Status

Version 0.1.0. What has and has not been checked:

- Run and tested on the EU client 2.4.2.1 as a development install (files in
  `res_mods`), at 3440x1440 and interface scale 1.
- The packaged `.wotmod` is built in the format the client expects, but **has
  not been tested in the game yet**.
- Not yet tested: a client with no other mods installed, the NA and ASIA
  clients (the Store's address is taken from the client, so they are expected
  to work), other resolutions and interface scales.
- The panel's own text is English only. Style, vehicle and nation names come
  from the client, in its language.
- The mod relies on the client's internal Python code and on the Store's
  private web interface. Either can change in any update and break it.

## Building

You need a **Python 2.7** interpreter, because the game runs Python 2.7 and
the `.pyc` files have to match. The build script itself runs on Python 2.7
or 3.

```
python tools/build_wotmod.py
```

writes `build/com.github.style_catalogue_<version>_wot_<client version>.wotmod`,
where the client version is the one the mod is built against, `WOT_VERSION` in
the script. If the script cannot find Python 2.7, pass
`--python27 <path to python.exe>` or set the `PYTHON27` environment variable.

To work on the mod, see [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md): how the
mod is put together, the development install and hot reload.

## Disclaimer

This is an unofficial, fan-made modification. It is not affiliated with or
endorsed by Wargaming. World of Tanks is a trademark of Wargaming.net. The
repository contains no game files; the icons the panel shows are loaded from
the game client at run time. Use the mod at your own risk and within
Wargaming's rules for modifications.

## Licence

[MIT](LICENSE)
