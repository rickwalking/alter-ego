Feature: More free libraries of photos in the slide editor
  A person looks for a subject once and sees the photos of every library that may be used.

  Scenario: One search asks every library
    When a person looks for a subject
    Then the photos of every library come mixed, those that say the words first
    And each names its library, its author and its licence

  Scenario: One library does not answer
    Given a library that is slow or fails
    When a person looks for a subject
    Then the photos of the others come
    And the library that gave nothing is named
    And it is asked again with the next photos

  Scenario: A slow library is asked again
    Given a library whose answer came too late
    When it is asked again
    Then that answer is shown at once

  Scenario: No library answers
    When every library fails
    Then the person is told

  Scenario: A library takes no more searches
    Given a library that says it had enough searches
    Then it is named with that reason and rests for an hour

  Scenario: The same photo in two libraries
    When two libraries have the same photo in other sizes
    Then it is shown once

  Scenario: Many photos of one series
    When a library has many photos with one name
    Then two of them are shown

  Scenario: Drawings among the photos
    When a library has a chart, a sign or a drawing for the subject
    Then it comes after the photos

  Scenario: Only one library
    When a person chooses one library
    Then only that one is asked

  Scenario: More photos
    When a person asks for more
    Then each library goes on where it stopped
    And one without more photos is not asked again

  Scenario: The same search on the same day
    When a subject is looked for again within a day
    Then no library is asked again

  Scenario: Portuguese words in an English library
    When a person writes in Portuguese
    Then a library in English is asked in English
    And a name of a place or person keeps its words where photos have many languages

  Scenario: What may be used
    Then only photos that may be changed, used by a company and need no same licence come
    And a photo with an unknown licence, of a partner, unsafe or too small is left out

  Scenario: The photo is taken
    When a person takes a photo of a library
    Then its licence is read there again, and it is refused when it may no longer be used

  Scenario: The credit of a library
    When a free photo has no author
    Then the slide names the library it is from

  Scenario: A library that needs a key
    Given no key in the settings of the server
    Then nobody sees that library and no photo of it can be taken

  Scenario: What a library learns
    Then the new libraries learn the words and the name of the program only
    And a key goes with a question and never with the address of a file
    And files come over https from the hosts of the library, without following it elsewhere

  Scenario: A program takes a photo
    Given no open editor and no request
    When a program searches and takes a photo
    Then it gets the picture with its credit, ready to keep for a carousel
