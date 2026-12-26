# What the mod reads and sends

A mod that shows prices should say plainly where it got them.

**From the game**, it reads the style list, which styles you own, your gold
and credits (only to work out whether a price is red), and what the
customization screen has on sale, with its prices. All of that comes from the
game's own client code on your PC. Nothing is asked of any server.

**From the Store server, nothing.** The mod makes no request to Wargaming's
Store, holds no sign-in token, and shows no Store price. The Store button
hands the client an address and the client opens its own built-in Store on it,
the same way the game's own buttons do. What a style costs in the Store is
read in the Store.

The only request the mod makes anywhere is the GitHub version check below.
There is exactly one call to `BigWorld.fetchURL`, the client's own network
call, in the whole mod, and it is that check, in
[`updates.py`](../mod/scripts/client/gui/mods/style_catalogue/updates.py). You
can see for yourself with `grep -rn fetchURL mod/`: the only other hits are
lines of commentary in the same file.

## The Store token: removed in 0.1.8

Up to 0.1.7 the mod signed in to the Store's web interface with the
short-lived token the client gives its own Store page, and read three product
lists from it (2D styles, 3D styles and customization for bonds) so it could
show Store and bond-store prices beside a style. It never bought anything and
never saved or logged the token.

That is gone. The Store's web interface is not a documented, public interface,
and there is no way to tell a player, for every region, where the client's
token travels when the mod uses it. So the mod no longer uses it at all:
[`store.py`](../mod/scripts/client/gui/mods/style_catalogue/store.py) is now
one short file that builds a Store page address and calls the client's own
`showIngameShop()`. There is no token, no sign-in, no price lookup and no
caching left in it.

What that costs you: the Shop tab lists the styles the **customization
screen** sells, which are the only prices the mod can read. A style sold only
in the game's Store is not listed there, and the mod cannot tell you what it
costs. The Store button at the top of the Shop tab opens the Store, where its
own prices are shown.

**It still never buys.** Apply and Buy open the customization screen, and the
Store button opens the Store. The player confirms everything on the game's own
screens. The mod cannot spend anyone's gold, credits or bonds.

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

Other than that one GitHub version check, the mod sends nothing anywhere.
