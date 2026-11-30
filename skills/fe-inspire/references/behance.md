# Reading Behance from saved pages

`fe-inspire` does not visit behance.net. It reads project pages you saved from your own browser. This page says why, how to save one, and what is read from it.

## Why saved pages

- Adobe's General Terms of Use, which cover Behance, forbid "any data mining or similar data gathering and extraction methods in connection with the Services and Software, including data scraping for machine learning or other purposes" (6.18), and reaching the service "by any means other than the interface we provide or authorize" (6.6). (https://www.adobe.com/legal/terms.html)
- Behance's `robots.txt` shuts out automated agents and its `/v2/` and `/v3/` addresses. (https://www.behance.net/robots.txt)
- The Behance API that older tutorials use takes no new apps.
- A script that asks for a project page usually gets a sign-in or bot-check page, not the project.

You looking at a project in your browser and saving the page is the interface Adobe provides. A script fetching it is not. So the script only reads files already on your disk, and that also makes a run repeatable: the same files give the same guide.

Never point a browser tool, a headless browser or a download script at behance.net to get these files, and never ask an agent to. If that is the only way a file could have been made, do not use it.

## How to save a project

1. Open the project in Chrome, Edge, Brave or Firefox. Sign in if Behance asks.
2. Scroll to the very end and wait until the pictures have loaded. Pictures that never loaded are not saved.
3. File > Save Page As (Ctrl+S, or Cmd+S on a Mac). Choose **Webpage, Complete**.
4. Save into `design/saved/` in the project. You get `<name>.html` and a folder `<name>_files/` beside it. Keep them together.
5. Repeat for 6 to 20 projects of one look, by at least three different designers.

`design/saved/` stays out of git: the pages contain other people's work. Add it to `.gitignore` if it is not there.

Not supported: Safari's `.webarchive`, a single-file `.mhtml`, "Webpage, HTML Only" (works for the words, gives no pictures to measure), a PDF or a screenshot. The script says which one it was given and what to do.

## Check one page first

```bash
python3 skills/fe-inspire/scripts/inspire.py behance design/saved/<name>.html
```

It prints one block per file and exits 0 when the page can be used, 1 when it is thin, 2 when it is not a project page.

| Status | Means | Do |
|--------|-------|----|
| `ok` | Title, designer, and pictures or listed colours were found | Use it |
| `thin` | The project was found but something is missing, named in the `NOTE` line | Usually: scroll to the end and save again as "Webpage, Complete" |
| `shell` | Behance's sign-in or check page was saved, not the project | Open the project, wait for it, save again |
| `not-behance` | The file is not a Behance project page | Wrong file |

## What is read

Each fact prints where it came from, in this order of trust:

1. `state`: the block of data Behance puts in the page for its own use (`beconfig-store_state`). The fullest source.
2. `json-ld`: the description for search engines.
3. `meta`: the page's title, description and preview tags.
4. `dom`: the visible page.

| Fact | Used for |
|------|----------|
| Title, link, designer names, date | The credit line in the guide. Nothing else about a person is read. |
| Creative fields ("Branding", "Web Design") | Evidence of what kind of work the look comes from |
| Tags | Evidence for mood words, counted across projects |
| Tools | Evidence only |
| Blocks: picture, picture grid, text, embed | The page make-up: how much is picture, how much is words |
| Picture width and height | Tall, wide or square, counted |
| Fonts a designer set in a text block | A lead for type. Fonts inside pictures are not read. |
| Colours the project lists, background colour | Used for colour only when no picture can be measured |
| The saved pictures in `<name>_files/` | Colour, measured with Pillow, at most 24 a project, all folded into one vote |

Not read: comments, follower counts, e-mail addresses, anyone's profile. View and appreciation counts are not printed, not saved and not used to rank work.

## Unverified keys

Four things are marked `unverified key` wherever they print: `tools`, `stats`, listed `colours` and the background colour. Their names in Behance's page data were inferred, not seen in a real page by the author. If they are absent on your pages the guide still builds; those lines are just empty.

The parts that three public parsers agree on, and that this reader relies on, are the project's `id`, `name`, `url`, `owners`, `fields`, `tags` and `modules` inside `project.project`.

## Using the pictures

A saved page holds a designer's work. The script measures it and credits it. It is never copied into the site, the guide or the repo, and `inspiration.json` records the credit (title, designer, link), not the pictures.

## Not verified here

The reader was tested on pages made up to match that structure, in the current shape, an older shape and a moved shape, not on a page saved from the live site. Behance changes its pages without notice. Run `inspire.py behance` on your first saved page before collecting twenty: if it prints `thin` on a page that looks complete in the browser, the page shape has changed and the reader needs a fix, not the page.
