# The Preacher's Storehouse

A free, searchable, printable library of sermon illustrations and sermons gathered by Pastor David Holwick (the Kerux Database), put online by Gene Kissinger so pastors anywhere can use them.

## What it does

- Search **Everything** (subject, title, preacher, passage), or narrow to one kind of search:
  - **Words in the text**: every item whose full text contains all of your words (common small words are skipped).
  - **Bible passage**: a chapter like *John 3* or a whole book like *Ruth*.
  - **Topic**: only the topics and key ideas listed with each item.
  - **Preacher or author**: only the name.
- Choose Illustrations, Sermons, or Both.
- **Series**: browse whole sermon series, either the ones a preacher labeled (*part 3*, *sermon 2 of 10*) or ones found automatically (three or more sermons by the same preacher working through one book). Filter by book of the Bible or subject.
- **Clip Basket**: add items as you read, then *Copy all* to paste their full text into a document or email. The basket is kept in your own browser.
- Open any item to read it in full, and print just that item with the **Print** button.
- Every page can be linked to and shared.

The library holds 37,493 illustrations and 27,301 sermons.

## How it is put together

- `index.html` is the whole website: one page, no special software needed.
- `data/` holds the collection. The `index-*.json` files are the search catalog; `data/text/` holds the full text in small pieces, so only what a reader opens gets downloaded.
- `data/words/` is the full-text word index (split into 128 small files so a search only downloads what it needs); `data/words.json` describes it.
- `data/series.json` lists the sermon series.
- `tools/parse.py` rebuilt the catalog and text from the original Kerux export files, and `tools/build_search.py` builds the word index and series. They only need running again if the source files change.

## Changing things

- **Site name:** near the top of the script in `index.html`, edit `SITE.title` and `SITE.tagline`.
- **Gene's introduction:** in `index.html`, between the `GENE'S INTRODUCTION` comments.

## Credit

The illustrations and sermons in this collection were gathered by Pastor David Holwick and made freely available to fellow preachers. Each one remains credited to the author or preacher named with it. This site simply makes them easier to search and print.

## Publishing

This folder is ready for GitHub Pages: in the repository's **Settings → Pages**, publish from the `main` branch, root folder.


## RTTBROS Devotions (`/rttbros/`)

An archive of the Redeeming The Time Brothers (RTTBROS) daily devotions by Gene and Norman Kissinger, 2020–2026, built from the public Blogger feed of rttbros1.blogspot.com. Only Gene and Norman's own writing and readings from public-domain classic writers (Spurgeon, Meyer, Simpson, Jowett and others) are included; devotions by modern, copyrighted writers are left out. Browse by year, filter by topic or writer, search titles, Scripture and full text, print any devotion. Rebuild the data with `tools/build_rttbros.py`.
