---
status: proposed
date: 2026-12-30
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0042: Libraries of photos stand behind one search

## Context and Problem Statement

The slide editor found photos in Wikimedia Commons only. It is weak on business, health and family, and often busy. Each
other free library has its own interface, licences, limits and rules on credit. How do we add several, and later more, so
that a person searches once and a program can do the same?

## Decision Drivers

- No photo is used whose licence does not allow changes and commercial use.
- A slow or failing library never stops the others.
- A library learns the words looked for and nothing else.
- The autopilot will search without a person, an open editor or a request.
- A library that needs a key does not exist until the owner sets one.

## Considered Options

1. The browser asks each library.
2. One adapter per library behind a service on the server.
3. Openverse alone, which already joins several libraries.

## Decision Outcome

Chosen: **option 2**. Option 1 shows the address of the person to every library, and trusts the page on licences. Option 3
gives ten searches a day without a registration, and has neither NASA's newest pictures nor a stock library.

- `PhotoLibrary` is the contract: search, read one photo again, fetch its file. `PhotoSource` lists the libraries.
- `PhotoShelf` asks all of them at once and waits 12 seconds at most. It mixes the answers in turns, photos that say the words
  first and drawings last, and leaves out the second copy of a photo by comparing small prints.
- `PhotoShelf.take` reads the licence again, fetches the file and gives a picture with its credit. `photo_shelf()` builds the
  service from the settings, so a program uses it as the route does.
- `PhotoWeb` is the only way out: https, a list of exact hosts per library, no redirects, a limit of size.
- What was found is kept in memory for a day. Pixabay asks for that, and Openverse takes few searches.
- Portuguese words become English through the titles of Wikipedia. No model is asked.
- Unsplash is not used: its rules ask that pictures stay on its servers.

### Consequences

- Good, because a new library is one adapter, one line in `bootstrap.py` and one name in the page.
- Good, because the same rules hold for a person and for a program.
- Bad, because the memory belongs to one process: a restart empties it, and two processes would each ask.
- Bad, because a library may change its interface or its terms without telling us. It is then named as silent, and changed terms
  are only seen by a person who reads them.
