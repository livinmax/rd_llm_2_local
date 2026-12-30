---
kind: browser
keywords: browser, edge, chrome, tab, open page, open pages
input: user question
output: address, title, and text of open pages
---

# Browser

Local agent. Reads pages that are already open in Microsoft Edge and Google Chrome on this computer.

## Input

The user question about what is currently open in the browser.

## Instruction

1. Find visible Edge and Chrome windows.
2. For each window, take the title, address bar, and visible page text.
3. Do not read passwords, cookies, or saved sign-in data.
4. Return the page text so the question can be answered from it.

## Reply format

For each page: program, title, address, then a text excerpt. If the address or text is unavailable, return at least the window title.
