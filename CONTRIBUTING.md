# Contributing

Issues and pull requests are welcome. There is one maintainer, so a reply can
take a while.

## Reporting a problem

Open an issue and include:

- which client, version and region (EU, NA, ASIA);
- your resolution and interface scale. The garage changes its layout at five
  sizes and most placement bugs belong to one of them, so this is the most
  useful thing you can give;
- what you did and what happened instead;
- the last lines of `<game folder>/game.log`. The mod's lines are tagged
  `[StyleCatalogue]`.

For anything about where something sits or how it looks, a screenshot settles
it faster than a paragraph.

## Sending a change

1. Read [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) first.
2. Fork, branch, open a pull request against `main`.
3. Run it in a real client before sending. There are no automated tests,
   because nothing the mod does means anything outside the game. Say in the
   pull request which client version, resolution and scale you tried.
4. Build the package once with `python tools/build_wotmod.py`. The script
   refuses a package that gained a stray file, lost one, or picked anything up
   from `dev/`.

## Rules a change should stick to

- **Client code is Python 2.7**, because the game is. No f-strings, no type
  hints, and `str` and `unicode` are not the same thing.
- **The mod does not act for the player.** Nothing is bought and nothing is
  put on a tank except on one of the game's screens, with the player
  confirming.
- **The mod makes no request to the Store.** It holds no sign-in token and
  reads no price from any server; the one network call in the whole mod is
  the GitHub version check. A change that adds a Store request, or asks the
  client for a web access token, will not be taken.
- **Icons come from the game**, loaded at run time. The repo holds no game
  files and should not gain any.
- **Every icon explains itself** on hover.
- **Calls into the client are wrapped**, so a change in the game costs one
  feature and a log line instead of the whole garage.
- **Only characters a UK or US keyboard can type**, in code and in text. No
  fancy dashes or curly quotes anywhere in the repo.

Opening a pull request means your change is published under the
[MIT licence](LICENSE), like everything else here.
