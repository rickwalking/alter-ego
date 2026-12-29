Feature: A source a carousel shows is a real one
  Slides said "Fonte: conteúdo fornecido" with the date of the day.

  Scenario: The address of a page the owner gave is kept
    Given the owner gives the address of a page
    When the research reads it
    Then the source has the page's text and its address

  Scenario: A page says who published it, who wrote it and when
    Given a page with a publisher, an author and a day in its data
    When the research reads it
    Then the source and its finding have the three facts

  Scenario: A fact the page does not give stays unknown
    Given a page without author and day
    When the research reads it
    Then no author and no day are kept

  Scenario: A page that cannot be read keeps only its address
    Given a page that the address guard refuses
    When the research reads it
    Then the source has its address and no other fact
    And the research goes on

  Scenario: A known source is written with what is known
    Given a page of OpenAI of 5 March 2026
    When a slide says "Fonte: OpenAI, 28/12/2026"
    Then the slide says "Fonte: OpenAI, 05/03/2026, openai.com"

  Scenario: Text the author wrote is never a source
    Given a carousel made from typed text only
    When a slide says "Fonte: conteúdo fornecido, 28/12/2026"
    Then the slide has no source line

  Scenario: A name the author's text mentions may stay
    Given a typed text that names Gartner and 2025
    When a slide says "Fonte: Gartner, 2025"
    Then the line stays as it is

  Scenario: A date nobody gave is taken out
    Given a typed text that names Gartner
    When a slide says "Fonte: Gartner, 28/12/2026"
    Then the slide says "Fonte: Gartner"

  Scenario: Two pages of one site are not mixed up
    Given two pages of one site with other days
    When a slide names only the site
    Then no day is written

  Scenario: The writer knows which pages it may name
    Given a carousel with a page and a typed text
    When a slide is written
    Then the prompt lists the page with its facts
    And the outline is told that the typed text is not a source

  Scenario: The caption and the blog give the whole address
    Given a carousel with a page
    When the caption and the blog are written
    Then their source has the whole address

  Scenario: Nothing is said about a date or an author nobody knows
    Given a text that says "sem data no material" or "author unknown" after a source
    When a slide, its caption or the blog is written
    Then the source stays and the remark is gone

  Scenario: A sentence about a missing date is kept
    Given a text whose subject is a contract without a date
    When it is written
    Then it is not touched

  Scenario: A company's citations are left to its own contract
    Given a carousel of a company
    When its slides are written
    Then its source lines are not touched

  Scenario: A mode that draws its source from the citation gets no second one
    Given an educational, story or curiosities carousel with a page as its source
    When it is planned and its slides are written
    Then the plan reads each text under its origin
    And the writer is not asked for a source line, which older modes still are

  Scenario: A text a person asks to change keeps true sources
    Given a carousel made from typed text only
    When a person asks for a change and the writer adds "Fonte: conteúdo fornecido, 28/12/2026"
    Then the changed text has no source line

  Scenario: A source a person wrote on the slide stays when its text is changed
    Given a slide on which a person wrote "Fonte: IBGE"
    When a person asks for a change of that text and the writer keeps the line
    Then the line stays as it is

  Scenario: A text corrected by the story check has true sources
    Given a carousel made from typed text only
    When the check rewrites a text and adds "Fonte: conteúdo fornecido, 28/12/2026"
    Then the text has no source line
