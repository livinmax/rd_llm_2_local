---
kind: open_url
keywords: open site, open url, open page
input: user question
output: the address opened in the browser
---

# Open a site

Local agent. Opens an address in the default browser. It does not read the page and does not click anything.

## Input

An address from the question, for example https://www.youtube.com or youtube.com. If the question has no address, the link in this file header is used.

## Instruction

1. Take the first http or https address from the question.
2. If there is no address, take the link from the file header.
3. Open it in the default browser.
4. Return the address that was opened.

## Reply format

One line: the opened address.
