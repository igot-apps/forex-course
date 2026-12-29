# Kabu's Journey — The Forex Course Book

The text content of the Forex course (narrations, demo plans, foundation rules), published as a book-style website with GitHub Pages.

- **Read it:** the GitHub Pages site (Contents, one page per lesson, `/all` for the whole course, `/course.md` and `/llms.txt` as plain text for ChatGPT).
- **Edit it:** every lesson page has an **✏️ Edit this lesson on GitHub** button. Edit, commit, and the site rebuilds automatically in about a minute.
- **On the PC:** run `git pull` to bring web edits down.

## Build locally
```bash
python site/build.py      # outputs _site/
python -m http.server 8765 --directory _site
```

## Content rules
See `00_COURSE_FOUNDATION/` (story bible, teaching methodology, strategy rules) and `AGENTS.md`.

Audio and video files are kept locally and are not in this repo (see `.gitignore`).
