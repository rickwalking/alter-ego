Feature: A company keeps documents of its own, and its carousels use them

  The people of a company send documents, and the text in them is a source for the
  carousels of that company. The text belongs to the company that sent it and is found
  for no one else. It is never an official source, and it opens no locked rule.

  Scenario: A document is sent, listed and removed
    Given a person of a company
    When they send a document and remove it
    Then each time the list shows what they did, with the kind, the pages and the state

  Scenario: Who may change the documents
    When somebody without a session, or an editor of the owner who chose the company, asks for them
    Then they are refused, for only its own people and an administrator who works there may

  Scenario: The administrator works in the company
    Given the administrator chose the company
    When they send a document
    Then the people of the company see it

  Scenario: The documents of another company
    Given a company has a document
    When a person of another company lists the documents or removes that one
    Then it is not in the list, and the answer is the one for a document that does not exist

  Scenario: The personal studio and the documents of a company
    Given a company has a document
    When the owner works in the personal studio
    Then the document is in none of its lists, and a company finds none of the owner's

  Scenario: A search finds only what belongs to the company
    Given two companies have documents with the same words
    When the documents of one company are searched
    Then only its own text comes back, whatever company the request names

  Scenario: A carousel gets the documents of its own company
    Given two companies and the personal studio have documents about the same subject
    When the research of a carousel of one company starts
    Then its sources hold the text of that company and of nobody else

  Scenario: A carousel of the owner gets no document
    Given a company has a document about the subject
    When the research of a carousel of the personal studio starts
    Then its sources are the ones it always had

  Scenario: The source says what it is
    When a document becomes a source of a carousel
    Then its title says that it is the company's own document, and its text that it is not an official source

  Scenario: A slide names the document
    Given a carousel of a company whose slides name their sources
    When a slide takes its rule from a document
    Then the name on the slide says that it is a document of the company, in both languages

  Scenario: Only passages about the subject
    When a long document is searched
    Then only the passages with the words of the subject are used, and a document without them is left out

  Scenario: A document about something else
    Given the researcher reads the sources of a new carousel
    When a document is not about its subject
    Then it is left out, like a web page about something else

  Scenario: Another round of research
    Given a person asks for more at the review of the research
    When the documents hold something about the question
    Then it is added once, and a source they take out is gone

  Scenario: An insurance company's document is no official source
    Given an article, a law or a figure stands only in a document of the company
    When a slide of an insurance carousel uses it
    Then the approval is refused, as without the document

  Scenario: An insurance company's document allows no forbidden claim
    Given a document that says what the rules forbid
    When a slide of an insurance carousel repeats it
    Then the approval is refused

  Scenario: An insurance slide never cites the document
    Given an insurance carousel whose slides must name their sources
    When the plan is written
    Then the document is not among the sources a slide may name
    And a carousel with nothing but documents does not start

  Scenario: The official sources keep their place
    Given an insurance carousel with a document
    When an article of the law is cited
    Then the citation is accepted, as without the document

  Scenario: A document that gives orders
    Given a document whose text tells the model to ignore its instructions
    When the prompts are made with it
    Then the orders are not in them

  Scenario: What a file really is
    When a file is sent whose content is not what its name says, or is no text at all
    Then it is refused and nothing is stored

  Scenario: A PDF that cannot be used
    When a PDF is broken, locked, without text or takes too long to read
    Then it is refused in words, and the reading is stopped

  Scenario: Limits
    When a file is too large, has too many pages or too much text, or the company has all the documents it may have
    Then it is refused and nothing is stored

  Scenario: A removed document
    Given a carousel was made with a document
    When the document is removed
    Then its text is gone from the store and is found no more
    And the carousel keeps its texts

  Scenario: The documents are turned off for one carousel
    When a person creates a carousel and turns the documents off
    Then its research uses none of them

  Scenario: Without documents
    Given the company has none
    When a carousel is created and researched
    Then what is stored and what the models read is as before
