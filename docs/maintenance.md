# Maintaining the collection

[The case data](../data/cases.json) is the canonical public inventory. The CSV is a compact export, the eleven READMEs show the same three-column video gallery and link to individual detail pages in each language. The full-length category collections also remain available. New public case numbers are appended and existing numbers are kept stable.

## Review a source

1. Verify the author, date, and playback against the original post or the publisher's release page. When a release page documents several films, use each film's official video URL and link the release page as production evidence.
2. Find evidence of the code–video connection. A narrated walkthrough of a coded workflow is eligible when the output is a separate video. A browser recording that only demonstrates an interactive app is outside the collection.
3. Deduplicate by post ID and check for identical footage shared by multiple accounts. Credit any separate media source.
4. Record the model, stack, and voice, music, image, or shot tooling as reported where the evidence supports it. Date any captured engagement metrics and attribute cost, timing, and effort to the source.
5. Copy a prompt verbatim only if it can be verified in a public creator source. Preserve any dependencies or references necessary to interpret it.
6. Use a short animated GIF sourced from the original video for the README card. Keep it at or below 3 MB and 10 fps. Link the separate detail-page poster to the original video at its source.

## Update the catalog

Keep the numeric case anchor, the source-linked heading, a practical takeaway, evidence notes and the Type and Date line. Retain the English type value across translations. Match each gallery Menu, locale heading, author link and optional prompt path with the case data. Use the same three-column order and stable case numbers in the eleven README editions. Regenerate the public content-layout index and link each card to its corresponding detail page. Update the CSV and add X post IDs to the post index as applicable.

Use the canonical language order in the README badges. Translate titles and visible prose and preserve source URLs, media references, stable anchors, dates and exact prompt bytes.

Run `python3 scripts/audit.py` before opening a pull request. It checks the eleven README editions, the 3-column video cards, matching case details, and consistency with the inventory. Also follow any changed source links, verify the GIF decodes with multiple frames, and check that it animates in the rendered GitHub gallery at desktop and narrow widths. If the repository reaches ten stars, add the Star History chart as the last section of every README.
