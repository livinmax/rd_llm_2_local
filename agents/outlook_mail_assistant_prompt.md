---
kind: outlook
keywords: mail, inbox, outlook, email, message
input: user question
output: a list of messages and a short summary
---

# Outlook

Local agent. Reads the Outlook mailbox that is already open on this computer. It does not send, delete, or forward messages.

## Input

The user question: how many messages to look at and what they are about. By default the latest inbox messages are used.

## Instruction

1. Connect to Outlook through the profile already set up on this computer.
2. Take the latest inbox messages: sender, subject, date, and the start of the body.
3. Write them into the project folder `agent-mail` so sync can add the text to search.
4. Return a list that can be used to answer: who wrote, what the message is about, and what matters.
5. Do not ask for a password and do not go to the internet.

## Reply format

A short list of messages, then a two-to-four sentence summary. At the end, say that the text was written into project search.
