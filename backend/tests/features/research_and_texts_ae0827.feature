Feature: Research, openings and photos that fit a Brazilian company

  Scenario: The searches of a company are in the language of its readers
    Given a company whose profile names Brazilian Portuguese first
    When the researcher reads the sources and asks for more
    Then it is told the country and the language of the readers
    And it is not asked for a search in English

  Scenario: Pages in English come last for a company
    Given a second search that finds pages in English and in Portuguese
    When more pages are about the topic than the research takes
    Then the pages in Portuguese are taken first

  Scenario: What a person asks of a company's research stays at home
    Given a company's carousel at the research review
    When a person asks for more sources
    Then the wish and the new pages are read for the country of the company

  Scenario: The personal studio reads the whole world
    Given a carousel of the personal studio
    Then the researcher is asked as before

  Scenario: A query in Portuguese is searched from Brazil
    When the web is searched in Portuguese
    Then the search engines are told that the person is in Brazil

  Scenario: Only openings within the limits are offered
    Given openings of which some have more than 10 words or 60 characters
    When enough of them fit
    Then only those are offered, and the first one is chosen

  Scenario: Openings that are too long are shortened
    Given fewer than three openings within the limits
    When they are read
    Then the long ones go back to be shortened
    And those that fitted before are kept

  Scenario: No opening fits
    When no opening fits, not even after it was sent back
    Then none is offered, and the plan keeps its own first title

  Scenario: A Portuguese word on a page in English
    Given the studio's page in English
    When a person looks for photos of "casa"
    Then the libraries are asked for houses

  Scenario: An English word on a page in English
    When a person looks for photos of "house" there
    Then the libraries are asked for it as it is

  Scenario: Things before namesakes
    When photos of a thing are looked for in Portuguese
    Then the photos found with its English word come before the others
    And a name of a person or place keeps both in turn

  Scenario: A library of one field in the search over all libraries
    Given a library about space and one about art beside the general ones
    When photos are looked for in all libraries at once
    Then a photo of theirs comes among the first only when its title or one of its keywords is the subject
    And the ones that merely have the word come after those of the general libraries

  Scenario: A library of one field chosen by hand
    When photos are looked for in the library about space alone
    Then all it found is shown, in its own order

  Scenario: Photos with only the Portuguese word
    Given a word that English calls otherwise
    When photos are looked for in all libraries at once
    Then those with only the Portuguese word come after all those with the English one
    And a name of a person or place is found under either

  Scenario: Many photos of one numbered series
    Given a library that finds many photos whose names differ only by a number
    When photos are looked for in all libraries at once
    Then the first two come in their turn and the rest after the others that fit as well

  Scenario: A picture that somebody imagined
    When a library says that a picture is the concept of an artist
    Then it comes after the photos

  Scenario: A Portuguese word with several meanings
    Given a word whose article only lists its meanings
    When the articles of two meanings have the same English word
    Then that word is used
    And without such a word the Portuguese one is used alone
