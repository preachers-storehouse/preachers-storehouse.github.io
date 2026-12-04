# The Preacher's Storehouse

A free, searchable, printable library of sermon illustrations and sermons gathered by Pastor David Holwick (the Kerux Database), put online by Gene Kissinger so pastors anywhere can use them.

## What it does

- Search by subject, title, preacher or author, or Bible passage (for example *forgiveness*, *Spurgeon*, *John 3*, *1 Cor 13*).
- Choose Illustrations, Sermons, or Both.
- Open any item to read it in full, and print just that item with the **Print** button.
- Every page can be linked to and shared.

The library holds 37,493 illustrations and 27,301 sermons.

## How it is put together

- `index.html` is the whole website: one page, no special software needed.
- `data/` holds the collection. The `index-*.json` files are the search catalog; `data/text/` holds the full text in small pieces, so only what a reader opens gets downloaded.
- `tools/parse.py` rebuilt `data/` from the original Kerux export files. It only needs running again if the source files change.

## Changing things

- **Site name:** near the top of the script in `index.html`, edit `SITE.title` and `SITE.tagline`.
- **Gene's introduction:** in `index.html`, replace the dashed placeholder box between the `GENE'S INTRODUCTION` comments.

## Credit

The illustrations and sermons in this collection were gathered by Pastor David Holwick and made freely available to fellow preachers. Each one remains credited to the author or preacher named with it. This site simply makes them easier to search and print.

## Publishing

This folder is ready for GitHub Pages: in the repository's **Settings → Pages**, publish from the `main` branch, root folder.
