# CrateDigger logos

Logos, names and colors of festivals and venues, for [CrateDigger](https://github.com/Rouzax/CrateDigger).

[See everything](OVERVIEW.md)

## Use the names and colors

CrateDigger names folders and files after the places in its `places.json`, and draws posters in their colors. [`places.json`](places.json) in this repository is a ready-made one.

**Read this before you replace your own file.** A place that has another name here than in your library gets new folder and file names the next time you run `cratedigger organize`. Compare the two files first, and keep a copy of yours. To take over a single festival, copy only its entry.

Where the file belongs is described in the [CrateDigger manual](https://rouzax.github.io/CrateDigger/docs/places/#file-location).

How names and colors are chosen:

- **Name:** the short name people use, such as Awakenings and not Awakenings Festival. Longer and older names are in `aliases`. A venue has its city in the name only when it is known that way.
- **Edition:** an event with its own place or season, such as Tomorrowland Winter. Never a year.
- **Color:** the main color of the logo, or of the official website when the logo is black and white. It must be readable on black. Places without a color of their own get light gray, `#D9D9D9`.

## Rights

The logos and names belong to the festivals and venues they stand for. They are here only to identify those events in a personal video library. This project is not connected to any of them, and **the images are not covered by an open licence**.

Do you own a logo and want it changed or removed? [Open a removal request](https://github.com/Rouzax/CrateDigger-logos/issues/new?template=remove-logo.yml).

The scripts and data files are under the [MIT licence](LICENSE.md).

## Suggest a logo

[Open a suggestion](https://github.com/Rouzax/CrateDigger-logos/issues/new?template=suggest-logo.yml) with the name of the festival or venue and the page where its logo can be found. You do not need to know anything about the files below.

A good logo is:

- the festival's or venue's own logo, not a line-up poster, a photo or an artist's artwork
- not tied to one year, when a timeless version exists
- readable at a small size
- taken from an official source

## Add a logo yourself

You need Python 3.11 or later, and Pillow: `pip install -r requirements.txt`.

1. Make a folder `places/<short-name>`, in lower case with hyphens, such as `places/we-belong-here`.
2. Put the logo in it as `logo.png`, `logo.jpg` or `logo.webp`. It must be 550 x 550 pixels without transparency, because CrateDigger treats larger images as photos. This makes such a square from any PNG, JPG or WebP:

   ```
   python scripts/make_tile.py my-logo.png places/we-belong-here/logo.png --background "#000000"
   ```

3. Add `place.json`:

   ```json
   {
     "name": "Example Festival",
     "kind": "festival",
     "aliases": ["Example Fest"],
     "color": "#1A2B3C",
     "source": "https://www.example.com/press"
   }
   ```

4. Run `python scripts/build_index.py`. It checks everything and updates `index.json`, `places.json` and `OVERVIEW.md`. When something is wrong it says what, and writes nothing.
5. Open a pull request with all changed files.

### Fields

| Field | Meaning |
|---|---|
| `name` | The name to show |
| `kind` | `festival`, `venue` or `event` |
| `aliases` | Other names for the same place. A name can belong to one place only; upper and lower case count as the same |
| `color` | Optional. As `#RRGGBB`, see above |
| `source` | Where the logo came from. Required with a logo; `not recorded` when that is unknown |
| `editions` | Optional. Editions such as Tomorrowland Winter, see below |

### Editions

An edition is a version of a festival with its own place or season. Its key is a short name, and its full name is the festival's name followed by its own: this is Tomorrowland Winter.

```json
"editions": {
  "winter": { "name": "Winter", "aliases": [], "color": "#5B9BD5" }
}
```

An edition uses the festival's logo. If it has its own, put that in `places/tomorrowland/winter/logo.png` and give the edition a `source`.

## For programs

Read `index.json`. It lists every place with its names, color, editions, and per logo the path, size and SHA-256. `schema` goes up only when existing fields change; ignore fields you do not know.
