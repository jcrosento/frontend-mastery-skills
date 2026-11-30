# Reading Pinterest through its API

`fe-inspire` reads Pinterest one way only: the official API v5, with a token that belongs to the user. This page is how to get that token, what the script asks Pinterest for, and what it is not allowed to keep.

## What is read

| Call | Why |
|------|-----|
| `GET /v5/user_account` | `doctor` checks that the token works. The account name is shown in the terminal and not saved. |
| `GET /v5/boards` | `boards` lists what the token can read: boards the account owns, and group boards it has joined. |
| `GET /v5/boards/{id}/sections` | Only when `--section` is given. |
| `GET /v5/boards/{id}/pins` or `/sections/{id}/pins` | The pins of the board being collected, 250 a page at most, up to `--max` (60 unless you say otherwise). |
| The picture address a pin returns | Only with Pillow installed. Each picture is read into memory at a small size, measured and dropped. Only `i.pinimg.com` is allowed. |

Nothing is written to Pinterest. The script sends `GET` requests only, apart from the two token calls below.

Permissions asked for: `boards:read` and `pins:read`. Secret boards need `boards:read_secret` and `pins:read_secret` on the token as well; without them a secret board is simply not listed.

## What is kept, and why so little

Pinterest's developer guidelines say: "Except for campaign analytics information accessed about your account, you may not store any information accessed through any Pinterest Materials including the API. Instead, call the API each time you need to access information." (https://policy.pinterest.com/en/developer-guidelines)

So the script holds what Pinterest returns in memory for one run, and writes only what it measured across the whole set:

- kept: the merged palette, the proposed tokens, how many pins were read and how many had colour;
- not kept: any pin id, title, description, link, picture address, picture, board id or account name.

The selftest checks this on every run: it collects a board from the stand-in and fails if a pin id, title, link or picture address is in what would be written.

Pin titles and the pins that do not fit the look are printed in the terminal ("shown here only") so you can prune the board on Pinterest. To see them again, run `collect` again. That is the guideline's "call the API each time".

The board's name appears in `inspiration.json` because you typed it on the command line.

## Getting a token

You need a Pinterest account and a registered app. Access for a new app starts as Trial.

1. Register an app at https://developers.pinterest.com/apps/ and wait for it to be approved. Add a redirect link to the app; it must match exactly, to the last slash, what you pass below. Pinterest's own example uses `http://localhost/`.
2. In the terminal you will run the script from, set the app's id and secret. They are read from the environment so they never sit in a file or a prompt:

```bash
export PINTEREST_APP_ID=<app id>
export PINTEREST_APP_SECRET=<app secret>
```

3. Print the approval link, open it in your own browser, and approve:

```bash
python3 skills/fe-inspire/scripts/inspire.py token url --redirect http://localhost/
```

   The browser lands on your redirect link with `?code=...` in the address. The page itself may fail to load; only the address matters. Copy the code. It works once and expires within minutes.
4. Trade the code for a token:

```bash
python3 skills/fe-inspire/scripts/inspire.py token exchange --code <code> --redirect http://localhost/
python3 skills/fe-inspire/scripts/inspire.py token status
```

Already have an access token (from Pinterest's Postman collection, or one your team issued)? `inspire.py token save` asks for it without showing it. Or set `PINTEREST_ACCESS_TOKEN` for one terminal session; the environment wins over the saved file.

## Where the token lives

`~/.config/fe-inspire/pinterest.json`, readable by you only (mode 0600), outside every project so it cannot be committed. `FE_INSPIRE_TOKEN_FILE` moves it. The script never prints a token, removes it from any error text, and sends it to `api.pinterest.com` only: not to the picture host, and not along a redirect (redirects are refused).

An access token lasts 30 days. The refresh token lasts 60 days and can be renewed for as long as you keep renewing it. `inspire.py token refresh` does it; `token status` says how many days are left. (https://developers.pinterest.com/docs/getting-started/set-up-authentication-and-authorization/)

Never paste a token, an app secret or a code into a chat with a model. If one leaks, reset the app secret on Pinterest's "My apps" page; that ends every token the app issued.

## Limits

Trial access allows 1,000 requests a day in total. Standard access allows 1,000 a minute for reading. Pinterest reports what is left in `x-ratelimit-remaining` and when it resets in `x-ratelimit-reset`. (https://developers.pinterest.com/docs/reference/rate-limits/)

One `collect` of a 60-pin board is one to three API calls plus one picture each. The script will not send more than 40 calls plus `--max` in one run, waits when Pinterest answers 429 or a server error (three tries, never more than 30 seconds a wait), and stops with a plain message rather than hammering.

## When it fails

| It prints | Means | Do |
|-----------|-------|----|
| `No Pinterest token found` | Nothing in the environment or the file | The steps above |
| `401` | The token expired or was withdrawn | `inspire.py token refresh`, or the steps above |
| `403` | The token lacks a permission, or the app is not approved | Check the app's status; ask for the read permissions again |
| `No board named ...` | The name does not match, or the board belongs to someone else | `inspire.py boards` and copy the name. Another person's board cannot be read through the API: ask them to add you, or save the pins as images and use `fe-pinterest` |
| `429` after three tries | The day's or the minute's allowance is used | Wait for the time it prints |

## Not verified here

This client was written from Pinterest's published API description, version 5.32.0 (https://github.com/pinterest/api-description), and tested against a stand-in that answers in that shape. It had not been run against a live account when this page was written, because no token was available to the author. The first `doctor` and `boards` on a real token are the real test; if either fails, the message it prints is the bug report.
