# Style Catalogue

A garage mod for World of Tanks. It lists every style that fits the tank you
have picked, in a panel on the right, and shows any of them on your tank with
one click.

[![Download](https://img.shields.io/badge/Download-0.1.7%20for%20WoT%202.4.2.2-2ea44f?style=for-the-badge)](https://github.com/barwis/wot-mod-style-catalogue/releases/download/v0.1.7/com.github.style_catalogue_0.1.7_wot_2.4.2.2.wotmod)
[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-ffdd00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/barwis)

In the garage, click the open-book hexagon next to the crew, vehicle and
customization buttons.

![The garage, with the mod's open-book hexagon fourth in the row beside the crew, vehicle and customization buttons, and the game's tooltip open on it](docs/screenshot-garage-icon.jpg)

The panel opens on the right. Click a style and the game's own preview screen
shows it on your tank.

![The Owned tab: the styles that fit the selected tank, the ones made for that very tank first, each row carrying a star in its corner, with the chosen style on the tank and its description beside](docs/screenshot-catalogue-owned.jpg)

There is a grid view too, and you can star the ones you like so they jump to
the top:

![The Owned tab with the star filter on: five starred styles, each tile marked with a gold star, and the count reading five of 1470](docs/screenshot-catalogue-owned-favourites.jpg)

## What it does

- **Owned tab.** The styles you own that fit this tank, ones made for that
  exact tank first.
- **Shop tab.** Styles on sale that fit the tank and that you do not own, with
  prices. It covers all three places the game sells styles: the customization
  screen, the Store and the bond store. A style sold more than one way shows
  every price, and Buy gives you a list to pick from. See
  [docs/SHOPPING.md](docs/SHOPPING.md).
- **Preview.** Click a style and the game's preview screen opens with it on
  your tank, along with its stats, concealment bonus and which tanks it suits.
- **List or grid view.** The grid shows about three times as many at once.
- **Favourites.** Star a style you own and it moves to the top. The star above
  the list hides everything else. Stars survive a game update.
- **Search** by name or description. A typo or two is fine.
- **Apply** opens the customization screen with the style already on.
- **Buy** opens whatever sells it.
- **A version check at login**, once, in the garage message list. It downloads
  nothing.

![The Shop tab: styles on sale for the selected tank with their prices, and the list a style sold in several ways opens](docs/screenshot-catalogue-shop.jpg)

**The mod never buys or applies anything on its own.** Apply and Buy just open
the game's screens. Nothing happens until you confirm it there. It only works
in the garage and does nothing in battle.

## Requirements

- World of Tanks client **2.4.2 or newer** (EU, NA, ASIA). Built and tested on
  the EU client 2.4.2.2. The Lesta client is not supported.
- **Optional but recommended:** [OpenWG GameFace](https://gitlab.com/openwg/wot.gameface),
  a `.wotmod` by someone else that lots of mods already use. With it, the
  hexagon sits inside the garage's own button row and the game places it.
  Without it, the mod draws the hexagon itself and it can end up slightly off
  at some resolutions. Nothing else changes. The release zip includes an
  unchanged copy so you do not have to go looking.

## Install

1. Download from the
   [releases page](https://github.com/barwis/wot-mod-style-catalogue/releases):
   the **zip** for the mod plus OpenWG GameFace, or just the
   [`.wotmod`](https://github.com/barwis/wot-mod-style-catalogue/releases/download/v0.1.7/com.github.style_catalogue_0.1.7_wot_2.4.2.2.wotmod)
   if you already have OpenWG or do not want it.
2. Copy the `.wotmod` file or files into `<game folder>/mods/<client version>/`,
   for example `World_of_Tanks_EU/mods/2.4.2.2/`.
3. Start the game.

After a game update, move the file to the new version's folder.

To uninstall, delete the file and the folder
`<game folder>/mods/configs/style_catalogue/`, which holds your favourites.

## How to use it

| Action | What happens |
| --- | --- |
| Click the open-book hexagon | Opens or closes the panel |
| **Esc**, or the close button | Back to the garage |
| Click a style | Shows it on the preview screen |
| **Apply** (Owned tab) | Opens the customization screen with the style on |
| **Buy** (Shop tab) | Opens whatever sells it, or a list if there are several |

Hover over any icon or price and it tells you what it is.

## What the mod reads and sends

It reads your style list and balances from the game, and reads the Store's
price lists from Wargaming's own Store server, signing in with the short-lived
token the client gives its built-in Store page. It saves one small file with
your favourites and view setting. Nothing goes anywhere except Wargaming's
Store and a version check on GitHub.

### The Store token

The mod uses the client's own web access token for three read-only price
lookups against Wargaming's in-game Store API. It never buys anything, never
saves the token and never logs it. Buy opens the game's built-in Store, where
you confirm the purchase yourself.

Full detail, with line numbers for anyone reviewing the mod:
[docs/PRIVACY.md](docs/PRIVACY.md).

## Status

Version 0.1.7. Every release is in [CHANGELOG.md](CHANGELOG.md).

Tested on the EU client 2.4.2.2 at interface scale 1, at 1280x768, 1920x1080
and 3440x1440. Not tested on NA or ASIA, on a client with no other mods, or at
any other interface scale. The panel's text is English only.

The mod leans on the client's internal code and on the Store's private web
interface. Either can change in any update and break it.

## Building

You need **Python 2.7**, because the game does and the `.pyc` files have to
match.

```
python tools/build_wotmod.py
```

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) to work on the mod, and
[CONTRIBUTING.md](CONTRIBUTING.md) to send a change or report a problem.

## Support

The mod is free and stays free. What is on the releases page is all of it,
with nothing behind a payment.

If it saved you some time and you feel like buying a coffee, the button is
below. It is a tip, nothing more.

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-ffdd00?style=for-the-badge&logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/barwis)
[![Sponsor on GitHub](https://img.shields.io/badge/Sponsor-ea4aaa?style=for-the-badge&logo=githubsponsors&logoColor=white)](https://github.com/sponsors/barwis)

## Disclaimer

This is an unofficial, fan-made mod. It is not affiliated with or endorsed by
Wargaming. World of Tanks is a trademark of Wargaming.net. The repo contains
no game files. The icons the panel shows are loaded from the game at run time.
Use it at your own risk and within Wargaming's rules for mods.

## Licence

[MIT](LICENSE)

The release zip also contains [OpenWG GameFace](https://gitlab.com/openwg/wot.gameface),
an unchanged third-party `.wotmod` by Andrii Andruschyshyn, under its own
[MIT licence](https://gitlab.com/openwg/wot.gameface/-/blob/master/LICENSE).
