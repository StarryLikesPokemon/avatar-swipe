# Avatar-Swipe

Pokémon Showdown has around 1500 trainer avatars, and scrolling through all of them to pick one gets old fast. Avatar-Swipe shows them to you one at a time. Swipe right to keep an avatar, left to skip it.

When you're done, the avatars you kept are saved as a new list, which is just a folder of PNG files. You can open that list and swipe through it again, and keep narrowing it down until you're left with your favorites.

Each card shows the `/avatar` command for that avatar. Click it, paste it into the Showdown chat, and you're wearing it.

You can filter by gender, generation, main color, number of characters on the sprite, whether the avatar is in Showdown's avatar menu or only available by command, and a few more things. There is also a search box and a word filter (`-word` excludes). Every filter option shows how many avatars are left if you pick it.

This is a free fan project. It is not affiliated with or endorsed by Nintendo, Game Freak, The Pokémon Company, Smogon or Pokémon Showdown.

## Download and start

1. Download `Avatar-Swipe.exe` from the [Releases page](../../releases).
2. Put it in its own folder and double-click it. Your lists end up in a `Lists` folder next to the exe.

The exe isn't code-signed, so Windows SmartScreen will probably warn you the first time. Click "More info", then "Run anyway". It runs on Windows 10 and 11 and uses the WebView2 runtime that comes with Windows.

## Keys

← skip · → keep · Backspace or ↑ undo · Esc back to the start screen

## Run from source

Install Python 3.10 or newer, run `pip install pywebview`, then `python app.py`. To build the exe yourself, run `build.ps1` (needs PyInstaller).

## Images and credits

The repository and the exe don't include any avatar images. The app downloads them from `play.pokemonshowdown.com` the first time you see them and keeps a copy in a local `cache` folder.

- The original game sprites are © Nintendo / Creatures / Game Freak.
- The fan-made avatars are credited in the app, the same way Showdown credits them: kyledove, Brumirage, Beliot419, ZacWeavile, Gnomowladny, Horo, Grapo, hyo-oppa, Selena, wisteriapurple, Flamibane, RADU and Fifty Shades of Rez.

The filter data in `meta.json` comes from `build_meta.py` (needs Pillow). Gender and generation were sorted by hand, and colors and character counts are estimated from the image, so some of them will be wrong.

## Privacy

The app runs entirely on your PC. The only server it contacts is Pokémon Showdown, to get the avatar list and images. It has no accounts, tracking or analytics. Your swipes are stored in `app-data` and your lists in `Lists`, both next to the exe.

## License

The code is under the MIT license (see [LICENSE](LICENSE)). The avatar images are not covered by it.

## Accessibility

See [ACCESSIBILITY.md](ACCESSIBILITY.md).
