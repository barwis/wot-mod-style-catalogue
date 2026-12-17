# Style Catalogue

A garage mod for World of Tanks that lists the styles for the tank you have
selected in one side panel, and shows any of them on the tank with one click.

[![Download](https://img.shields.io/badge/Download-0.1.7%20for%20WoT%202.4.2.2-2ea44f?style=for-the-badge)](https://github.com/barwis/wot-mod-style-catalogue/releases/download/v0.1.7/com.github.style_catalogue_0.1.7_wot_2.4.2.2.wotmod)
[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-ffdd00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/barwis)

In the garage, click the open-book hexagon beside the crew, vehicle and
customization buttons.

![The garage, with the mod's open-book hexagon fourth in the row beside the crew, vehicle and customization buttons, and the game's tooltip open on it](docs/screenshot-garage-icon.jpg)

The panel opens on the right. Click a style and the game's own style preview
screen shows it on your tank, with what the game knows about it beside.

![The Owned tab: the styles that fit the selected tank, the ones made for that very tank first, each row carrying a star in its corner, with the chosen style on the tank and its description beside](docs/screenshot-catalogue-owned.jpg)

The same tank and the same tab, in the grid view:

![The Owned tab in the grid view: four columns of style pictures, each tile carrying the style's name, its badges and its star](docs/screenshot-catalogue-owned-grid.jpg)

Star the styles you keep coming back to, and the star above the list narrows
the panel to those alone:

![The Owned tab with the star filter on: five starred styles, each tile marked with a gold star, and the count reading five of 1470](docs/screenshot-catalogue-owned-favourites.jpg)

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
- **List or Grid.** The list gives a style a row apiece, with its prices and
  details. The grid drops all that and shows the pictures three or four to a
  row, by how much width the screen can spare, which fits roughly three times
  as many styles on screen. The name stays readable on every tile, and
  hovering one brings its season and badges back.
- **Favourites.** A star in the corner of every style you own keeps it:
  starred styles rise to the top of whichever list they are already in, so
  the ones you keep coming back to are the first you see. The list reorders
  as you watch, so you can see where a style went. The star above the list
  narrows the panel to those alone. Styles in the Shop have no star, because
  a favourite is a style you can put on a tank today. They are remembered
  between sessions and survive a client update.
- **Search** by name or description. It forgives a typo or two in longer
  words.
- **One message at login, and it tells you when there is a newer version.**
  The garage's message list gets two lines: the mod's name and version, and
  either a link to this page or, when a newer release is out, which version
  that is and a link to fetch it. It asks you for nothing, it installs
  nothing, and it is one message a login.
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
  tested on the EU client 2.4.2.2.
- The mod works on its own: since 2.4.1 the client registers a mod's layouts
  itself, from `gui/gen_resources`. (See [Status](#status) for what has been
  tested.)
- **Optional, and recommended:** [OpenWG GameFace](https://gitlab.com/openwg/wot.gameface)
  (`net.openwg.gameface`, MIT). With it installed, the open-book hexagon sits
  in the garage's own button row, next to Crew, Vehicle and Customization,
  and the game places it. Without it the hexagon is drawn as a small window
  of its own, positioned by measurement, which can sit slightly off at some
  screen sizes and interface scales. Nothing else changes: the panel and
  everything in it work the same either way.

  OpenWG GameFace is a third-party mod, not a Wargaming one. It is a single
  `.wotmod` file that goes in the same `mods/<client version>/` folder; many
  mods use it, and if you already run one of those, you have it. The release
  zip on the [releases page](https://github.com/barwis/wot-mod-style-catalogue/releases)
  ships an unmodified copy alongside the mod so you do not have to hunt for it.

The Lesta client is not supported.

## Install

1. Download the package for your client:
   [`com.github.style_catalogue_0.1.7_wot_2.4.2.2.wotmod`](https://github.com/barwis/wot-mod-style-catalogue/releases/download/v0.1.7/com.github.style_catalogue_0.1.7_wot_2.4.2.2.wotmod)
   for World of Tanks 2.4.2.2. Other versions, and what changed in each, are
   on the [releases page](https://github.com/barwis/wot-mod-style-catalogue/releases).
   You can also [build it yourself](#building).
2. Copy it into `<game folder>/mods/<client version>/`, for example
   `World_of_Tanks_EU/mods/2.4.2.2/`.
3. Start the game.

To remove the mod, delete that file and the folder
`<game folder>/mods/configs/style_catalogue/`, which is where it keeps your
favourites and the rest of what it remembers. If you ran 0.1.3 or older,
there is a leftover `style_catalogue` folder under
`<game folder>/res_mods/<client version>/gui/gameface/` to delete too (see
[What the mod reads and writes](#what-the-mod-reads-and-writes)).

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

### The Store token

For anyone reviewing the mod, the short version, with line numbers in
[`store.py`](mod/scripts/client/gui/mods/style_catalogue/store.py):

**Which token.** The client's own web access token, from
`IWebController.getAccessTokenData()` (line 220) -- the same credential the
client gives its built-in Store page. The mod asks for it through the client's
public interface and nothing else.

**Which server gets it.** The game's own in-game Store API. On EU that is
`https://ingameshop.worldoftanks.eu`; each realm has its own. The mod resolves
it exactly as the Store page does, by reading `API_URL` from
`<getShopURL()>/config.js` (line 246). It is never sent to a third party: this
project has no server of its own.

**What it is used for.** Three read-only requests, after `POST /auth/login`
(line 283): `GET /api/products/styles_2d`, `/styles_3d` and
`/customization4bons` (line 322). The mod reads title, price, discount, bundle
contents and expiry so the catalogue can show a style's price beside it. That
is the whole purpose.

**It never buys.** No purchase, cart, checkout or order endpoint is called
anywhere in the mod. `BigWorld.fetchURL` appears four times in the entire
codebase -- lines 254, 283 and 322 here, plus one unauthenticated GitHub
version check in `updates.py` -- which `grep -rn fetchURL mod/` confirms in one
command. Buy calls the client's own `showIngameShop()` (line 98), which opens
the built-in Store on that product's page; the player confirms the purchase
there, in the game's UI. The mod cannot spend anyone's gold, credits or bonds.

**It is never stored.** The token is held in one instance attribute for the
duration of a request chain and discarded with it. It is not written to disk,
not put in the mod's settings file, and never logged -- the logging prints
status and error text only (line 43), never the header.

These Store requests are **not a documented, public interface**. Wargaming has
not reviewed or approved this mod. Whether a mod may read the Store's lists
this way is a question for Wargaming; if you publish a build of this mod,
submit it for review first. Without the Store's answer the mod still works:
the Shop tab then lists only the styles sold on the customization screen, and
says so.

**From GitHub**, once each time you log in, it asks which release of this
project is the newest:

- `GET https://api.github.com/repos/barwis/wot-mod-style-catalogue/releases/latest`

It reads one thing out of the answer, the version number, and says in the
garage's message list whether yours is behind. Nothing about you, your
account or your machine is sent with the request; GitHub sees that an address
asked about this repository, as it would if you opened the releases page in a
browser. There is no token and no second request. The mod never downloads or
installs anything: fetching the file and copying it in stays your decision.
If GitHub cannot be reached -- a firewall, no connection, an outage -- the
check gives up quietly and the message appears without that line. It is in
one file:
[`updates.py`](mod/scripts/client/gui/mods/style_catalogue/updates.py).

**On disk**, the mod writes one file: `_seen.json`, in the game folder under
`mods/configs/style_catalogue/`. It holds whether you last had the panel on
List or Grid, so that it opens the way you left it, and the styles you have
starred. (It also still holds `greeted`, the version that last introduced
itself; nothing reads it since the message became one a login.)
Nothing else, and it does not leave your computer. It sits under `mods/`
rather than `res_mods/<client version>/`, where it used to, so that a client
update does not take your favourites with it; the first run after updating
the mod carries the old file across by itself.

The mod sends nothing to anyone other than Wargaming's own Store hosts and
GitHub, as listed above.

## Status

Version 0.1.7. Every release is listed in [CHANGELOG.md](CHANGELOG.md).
What has and has not been checked:

- Run and tested on the EU client 2.4.2.2 as a development install (files in
  `res_mods`), at interface scale 1 and at 1280x768, 1920x1080 and 3440x1440,
  which between them cover three of the garage's five layout breakpoints.
- The hexagon in the garage's button row is new, and has been run only on the
  EU client 2.4.2.2 at 3440x1440 with interface scale 1. The window fallback
  it replaces is the older, more widely tested path.
- The packaged `.wotmod` is built in the format the client expects, but **has
  not been tested in the game yet**.
- Not yet tested: a client with no other mods installed, the NA and ASIA
  clients (the Store's address is taken from the client, so they are expected
  to work), the 1366x768 and 1600x900 breakpoints, and any interface scale
  other than 1.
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

## Contributing

Issues and pull requests are welcome. There is one maintainer, who reviews and
merges, so a reply can take a while.

### Reporting a problem

Open an issue and say:

- which client and version, and the region (EU, NA, ASIA);
- the resolution and the interface scale. The garage changes its own layout at
  five breakpoints and most placement problems belong to one of them, so this
  is the single most useful thing in the report;
- what you did, and what happened instead;
- the last lines of `<game folder>/game.log`. The mod's own lines there are
  tagged `[StyleCatalogue]`.

For anything about placement or appearance, a screenshot settles in one look
what a paragraph cannot.

### Sending a change

1. Read [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) first: the layout of the
   repository, how the mod works, the development install, hot reload, and
   every place the mod reaches into the client's own code.
2. Fork, branch, and open a pull request against `main`.
3. Run it in a real client before sending it. There are no automated tests,
   because nothing the mod does means anything outside the game. Say in the
   pull request which client version, resolution and interface scale you
   tried.
4. Build the package once with `python tools/build_wotmod.py`. The script
   refuses a package that has gained a stray file, lost an expected one, or
   picked up anything from `dev/`.

What a change should keep to:

- **Client code is Python 2.7**, because the game is. No f-strings, no type
  hints, and `str` and `unicode` are different things.
- **The mod does not act for the player.** Nothing is bought and nothing is
  put on a tank except on one of the game's own screens, with the player
  confirming it there. No new Store call may spend anything.
- **Icons come from the game.** Every icon is a client file, addressed at run
  time. The repository holds no game assets and should not gain any.
- **Every icon explains itself** on hover.
- **Calls into the client are wrapped**, so that a change in the game costs
  one feature and a line in the log rather than the whole garage.
- **Only characters a UK or US keyboard can type**, in code and in prose
  alike. No typographic dashes or curly quotes anywhere in the repository.

By opening a pull request you agree that your change is published under the
[MIT licence](LICENSE), like the rest of the repository.

## Support

The mod is free and stays free. The package on the
[releases page](https://github.com/barwis/wot-mod-style-catalogue/releases) is
the whole of it, with nothing held back and nothing behind a payment, and that
is not going to change.

If it has saved you some time and you feel like buying a coffee, the button
below is there for it, and so is the **Sponsor** button at the top of this
page. It is a tip and nothing more: no feature, no support and no place in a
queue comes with it, and not using it costs you nothing.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-ffdd00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/barwis)
[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-ea4aaa?style=for-the-badge&logo=githubsponsors&logoColor=white)](https://github.com/sponsors/barwis)

## Disclaimer

This is an unofficial, fan-made modification. It is not affiliated with or
endorsed by Wargaming. World of Tanks is a trademark of Wargaming.net. The
repository contains no game files; the icons the panel shows are loaded from
the game client at run time. Use the mod at your own risk and within
Wargaming's rules for modifications.

## Licence

[MIT](LICENSE)

The release zip also contains [OpenWG GameFace](https://gitlab.com/openwg/wot.gameface),
an unmodified third-party `.wotmod` by Andrii Andruschyshyn, under its own
[MIT licence](https://gitlab.com/openwg/wot.gameface/-/blob/master/LICENSE).
