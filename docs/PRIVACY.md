# What the mod reads and sends

A mod that touches the Store should say plainly what it does.

**From the game**, it reads the style list, which styles you own, your gold,
credits and bonds (only to work out whether a price is red), and what the
customization screen has on sale.

**From the Store server**, it reads three product lists: 2D styles, 3D styles
and customization for bonds. The game's Store is a web page inside the client,
and the mod asks that same server for the same lists. To do that it signs in
the way the page does, using the short-lived token the client gives its own
Store page. The exact requests, and nothing else:

- `GET <store page host>/config.js`, to find the Store server address
- `POST <store server>/auth/login`, with the token
- `GET <store server>/api/products/styles_2d`, `/styles_3d` and
  `/customization4bons`

The lists are kept for 15 minutes. All of this lives in one file,
[`store.py`](../mod/scripts/client/gui/mods/style_catalogue/store.py).

## The Store token

For anyone reviewing the mod, here is the short version, with line numbers in
[`store.py`](../mod/scripts/client/gui/mods/style_catalogue/store.py).

**Which token.** The client's own web access token, from
`IWebController.getAccessTokenData()` (line 220). That is the same credential
the client hands to its built-in Store page. The mod asks for it through the
client's public interface and nothing else.

**Where it goes.** To the game's own in-game Store API. On EU that is
`https://ingameshop.worldoftanks.eu`, and each region has its own. The mod
works the address out the same way the Store page does, by reading `API_URL`
from `<getShopURL()>/config.js` (line 246). It never goes to anyone else. This
project has no server of its own.

**What it is for.** Three read-only requests after `POST /auth/login` (line
283): `GET /api/products/styles_2d`, `/styles_3d` and `/customization4bons`
(line 322). The mod reads the title, price, discount, bundle contents and
expiry date so it can show a price next to a style. That is all.

**It never buys.** No purchase, cart, checkout or order endpoint is called
anywhere. `BigWorld.fetchURL` shows up four times in the whole codebase:
lines 254, 283 and 322 here, plus one GitHub version check in `updates.py`.
You can check with `grep -rn fetchURL mod/`. Buy just calls the client's own
`showIngameShop()` (line 98), which opens the built-in Store on that product.
The player confirms the purchase there. The mod cannot spend anyone's gold,
credits or bonds.

**It is never saved.** The token is held in one attribute for the length of a
request and thrown away with it. It is not written to disk, not put in the
settings file, and never logged. The logging prints status and error text only
(line 43), never the header.

These Store requests are **not a documented, public interface**, and Wargaming
has not reviewed or approved this mod. Whether a mod is allowed to read the
Store's lists this way is up to Wargaming. If you publish a build of this mod,
submit it for review first. If the Store does not answer, the mod still works:
the Shop tab then only lists styles from the customization screen, and says so.

## The version check

**From GitHub**, once per login, the mod asks which release is newest:

- `GET https://api.github.com/repos/barwis/wot-mod-style-catalogue/releases/latest`

It takes one thing out of the answer, the version number, and tells you in the
garage message list if yours is older. Nothing about you, your account or your
PC is sent. GitHub just sees that some address asked about this repo, same as
if you opened the releases page in a browser. No token, no second request, and
no downloading. If GitHub cannot be reached, the check gives up quietly. It is
all in [`updates.py`](../mod/scripts/client/gui/mods/style_catalogue/updates.py).

## What it writes

One file, `_seen.json`, in `mods/configs/style_catalogue/` in your game
folder. It holds whether you last used list or grid view and which styles you
starred. That is it, and it stays on your PC. It sits under `mods/` instead of
`res_mods/<client version>/` so a game update does not wipe your favourites.

If you ever ran 0.1.3 or older, there is also an old `style_catalogue` folder
under `<game folder>/res_mods/<client version>/gui/gameface/` left behind,
which you can delete.

Other than Wargaming's own Store and GitHub, the mod sends nothing anywhere.
